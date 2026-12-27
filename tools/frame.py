"""Khung dựng: đủ để ghép bản dịch thành mod khi không có tệp game, ví dụ trên GitHub Actions.

`mod.py refresh` cần game và ghi khung vào `build/frame/`:
- `content.json`: mã nhận ra từng câu trong dữ liệu game, khoá dịch của câu đó, mã băm để đối chiếu.
- `display.json`: đường dẫn đối tượng của từng nhãn, mã băm của mã plugin, phông và bảng giao diện.

`frame.py` đọc khung và `translations/`, ghi lại `content.tsv`, `display.tsv` và `VietHoa.json`.
Tự biên dịch VietHoa.dll nếu C# thay đổi và giữ fonts.bundle đã có. Khi khung không còn khớp thì dừng với `ValueError`.
"""
import base64
from collections import Counter
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from build import BUILD_STATUSES, STORE_ROOT, load_build_store, select_entries, translate_content
from check import player_init_name_problem, quality_name_units, token_counts
from common import CONTENT_FILES, iter_content_files, load_json
import ui_catalog
from plugin_build import compile_plugin
from store import load_store
from units import Unit, iter_string_slots, unit_hash

ROOT = Path(__file__).resolve().parents[1]
FRAME = ROOT / "build/frame"
CONTENT, DISPLAY = "content.json", "display.json"
REBUILD = "Chạy tools/mod.py refresh trên máy có game rồi commit thư mục build."

SHAPE_TAG = re.compile(r"</?[A-Za-z][^>]*>|\{[^{}]*\}")
QUALITY_NAME = re.compile(r"qualities/root:[^/]+/Name")
LEVELS = re.compile(r"(?:\A|~)([^|~]*)\|")


def pins():
    """Mã băm của mã plugin, phông và bảng giao diện. Tính theo LF để như nhau trên mọi máy."""
    plugin = sorted((ROOT / "tools/ui").glob("*.cs"))
    fonts = sorted(p for p in (ROOT / "build/fonts").iterdir() if p.suffix in (".ttf", ".otf"))
    tables = [ui_catalog.BASELINE, ui_catalog.DLL_SITES]
    return {path.relative_to(ROOT).as_posix(): sha256(
        path.read_bytes() if path in fonts else path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for path in (*plugin, *fonts, *tables)}


def plugin_current(folder=None, frame=FRAME):
    """`VietHoa.dll` đang có được dựng từ đúng mã nguồn hiện tại."""
    import mod

    try:
        mod.checked(folder or mod.OUTPUT)
        old = json.loads((frame / DISPLAY).read_text(encoding="utf-8"))["pins"]
    except (OSError, ValueError, KeyError):
        return False
    new = pins()
    return {k: v for k, v in old.items() if k.endswith(".cs")} == {k: v for k, v in new.items() if k.endswith(".cs")}


def shape(key, text):
    """Phần kỹ thuật mà bản dịch không được đổi: số token, thẻ, xuống dòng và các mốc cấp độ."""
    parts = [sorted(Counter(kind for kind, _ in token_counts(text, {}).elements()).items()),
             sorted(SHAPE_TAG.findall(text)), text.count("\n")]
    if key.partition("~")[0].endswith(("LevelDescriptionText", "ChangeDescriptionText")):
        parts.append(LEVELS.findall(text))
    return unit_hash(json.dumps(parts))


def _tokens(text):
    return {name for kind, name in token_counts(text, {}) if kind != "d"}


def content_key(*parts):
    """Mã nhận ra một câu hoặc một tên. `ContentMap.Hash` trong plugin phải tính giống hệt."""
    return sha1("\n".join(parts).encode()).hexdigest()[:16]


def _owner(holder):
    """Id của đối tượng chứa câu, không có thì Name, đúng như plugin đọc từ JSON."""
    value = holder.get("Id", holder.get("Name", ""))
    return value if isinstance(value, str) else json.dumps(value)


def content_frame(base, store):
    """Khung của `base` (JSON đã đọc theo tên tệp) và báo cáo chọn mục dịch."""
    units, applicable, name_map, report = select_entries(base, store)
    keys = list(applicable)
    index = {key: i for i, key in enumerate(keys)}
    groups = {}
    for unit in quality_name_units(units):
        groups.setdefault(unit.src, []).append(unit.key)
    renamed = list(name_map)
    files = []
    for folder, names in CONTENT_FILES.items():
        for name in names:
            rows = {}
            for key, holder, field in iter_string_slots(name, base.get(name, [])):
                if key not in index:
                    continue
                src = holder[field]
                # 1: câu gốc xuống dòng bằng \r\n.
                row = [index[key], int("\r\n" in src)]
                other = rows.setdefault(content_key(_owner(holder), field, src), row)
                if other != row:
                    raise ValueError(f"Không phân biệt được {key} với {keys[other[0]]}.")
            if rows:
                files.append({"path": f"{folder}/{name}", "rows": [[code, *row] for code, row in rows.items()]})
    usable = [key for key, entry in store.items() if entry.status in BUILD_STATUSES and entry.vi.strip()]
    return {
        "files": files,
        "entries": [[key, store[key].hash, shape(key, store[key].vi)] for key in keys],
        # Mã của tên quality gốc và các mục dịch cho tên đó.
        "names": [[content_key(src), groups[src]] for src in renamed],
        # Quality giữ tên gốc. Tên dịch khác không được trùng với chúng.
        "fixed": sorted(unit_hash(src) for src in groups if src not in name_map),
        "unused": {key: store[key].hash for key in usable if key not in index},
        "foreign": {key: sorted(extra) for key in keys
                    if (extra := _tokens(store[key].vi) - set(name_map.values()))},
    }, report


def _fail(problem):
    raise ValueError(f"{problem} {REBUILD}")


def content_from_frame(frame, store, path):
    """Ghép `content.tsv` từ khung: tệp hoặc `quality`, mã nhận dạng, bản dịch dạng chuỗi JSON."""
    entries = {key: (digest, form) for key, digest, form in frame["entries"]}
    usable = {key for key, entry in store.items() if entry.status in BUILD_STATUSES and entry.vi.strip()}
    if changed := usable ^ (entries.keys() | frame["unused"].keys()):
        _fail(f"{len(changed)} mục mới, bị bỏ hoặc đổi trạng thái, bắt đầu ở {min(changed)}.")
    for key in sorted(usable):
        digest = entries[key][0] if key in entries else frame["unused"][key]
        if store[key].hash != digest:
            _fail(f"{key}: câu gốc đã đổi.")
        if key not in entries:
            continue
        vi = store[key].vi
        if shape(key, vi) != entries[key][1]:
            raise ValueError(f"{key}: số token, thẻ, xuống dòng hoặc mốc cấp độ khác bản đã kiểm.")
        source = "PlayerInit" if digest == unit_hash("PlayerInit") else ""
        if problem := player_init_name_problem(Unit(key, "", "Name", source, digest, ""), vi):
            raise ValueError(f"{key}: {problem}")
    names = []
    for _, members in frame["names"]:
        found = {store[key].vi for key in members}
        if len(found) != 1:
            raise ValueError(f"Các quality chung tên gốc phải chung tên dịch: {', '.join(members)}")
        names.append(found.pop())
    grouped = {key for _, members in frame["names"] for key in members}
    for key in entries:
        if QUALITY_NAME.fullmatch(key) and key not in grouped and unit_hash(store[key].vi) != entries[key][0]:
            _fail(f"{key}: quality này trước đây giữ tên gốc.")
    repeated = [name for name, count in Counter(names).items() if count > 1 or unit_hash(name) in frame["fixed"]]
    if repeated:
        raise ValueError(f"Tên quality trùng nhau: {', '.join(sorted(repeated))}")
    for key in entries:
        if unknown := _tokens(store[key].vi) - set(names) - set(frame["foreign"].get(key, ())):
            raise ValueError(f"{key}: token trỏ tới tên không có: {', '.join(sorted(unknown))}")

    keys = list(entries)
    lines = [("quality", code, name) for (code, _), name in zip(frame["names"], names, strict=True)]
    for file in frame["files"]:
        for code, entry, crlf in file["rows"]:
            vi = store[keys[entry]].vi
            lines.append((file["path"], code, re.sub(r"(?<!\r)\n", "\r\n", vi) if crlf else vi))
    Path(path).write_text("".join(f"{where}\t{code}\t{json.dumps(vi, ensure_ascii=False)}\n" for where, code, vi in lines),
                          encoding="utf-8", newline="\n")
    return len(keys)


def build_content(path, frame_path):
    """Dựng `content.tsv` và khung từ dữ liệu game trên máy này."""
    files = list(iter_content_files())
    if len(files) != sum(map(len, CONTENT_FILES.values())):
        raise ValueError("Thiếu dữ liệu gốc. Chạy game một lần rồi dựng lại mod.")
    base = {name: load_json(file) for _, name, file in files}
    store = load_build_store(STORE_ROOT)
    translate_content(base, store)  # chạy các chốt chặn trên kết quả đã áp bản dịch
    content, report = content_frame(base, store)
    write(frame_path, content)
    content_from_frame(content, store, path)
    return report


def display_frame(paths):
    return {"paths": {location: info["path"] for location, info in paths.items()}, "pins": pins()}


def display_sources(frame, table, store):
    """Dựng lại bảng câu gốc của giao diện từ bảng hiển thị đã có, đối chiếu bằng mã băm."""
    texts = {}
    for line in Path(table).read_text(encoding="ascii").splitlines():
        text = base64.b64decode(line.split("\t")[1]).decode()
        # Câu ghép từ nhiều mảnh: «s0» là phần biến, <b> thêm khi ghép.
        for part in (text, *(re.sub(r"\A<b>|</b>\Z", "", piece) for piece in text.split("«s0»"))):
            texts["ui/" + unit_hash(part)] = part
    for key, entry in store.items():
        if "GIU-NGUYEN" in entry.note.split("; ") and "ui/" + unit_hash(entry.vi) == key:
            texts[key] = entry.vi
    if lost := sorted(store.keys() - texts.keys()):
        _fail(f"{len(lost)} nhãn chưa có trong bản dựng, bắt đầu ở {lost[0]}.")
    baseline = json.loads(ui_catalog.BASELINE.read_text(encoding="utf-8"))
    sources = {}
    for location in (*frame["paths"], *(loc for loc in baseline if loc.startswith("dll/"))):
        key = baseline[location]
        sources.setdefault(key, ui_catalog.Source(texts.get(key, ""))).locations.append(location)
    return sources, {loc: {"key": baseline[loc], "path": path} for loc, path in frame["paths"].items()}


def rebuild(folder, frame):
    """Ghép lại bản dựng trong `folder` theo `translations/` hiện tại."""
    import mod

    folder, frame = Path(folder), Path(frame)
    mod.checked(folder)
    display = json.loads((frame / DISPLAY).read_text(encoding="utf-8"))
    current = pins()
    changed = {name for name in display["pins"].keys() | current.keys()
               if display["pins"].get(name) != current.get(name)}
    if stale := sorted(name for name in changed if not name.endswith(".cs")):
        _fail(f"Đã sửa {', '.join(stale)} mà chưa dựng lại.")
    store = load_store(ROOT / "translations/ui")
    sources, paths = display_sources(display, folder / "display.tsv", store)
    rows, _ = mod.display_rows(sources, store, paths)
    content = json.loads((frame / CONTENT).read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        stage = Path(tmp)
        count = content_from_frame(content, load_build_store(STORE_ROOT), stage / "content.tsv")
        ui_catalog.write_scoped_catalog(stage / "display.tsv", rows)
        if changed:
            compile_plugin(stage / "VietHoa.dll")
            display["pins"] = current
            write(stage / DISPLAY, display)
            os.replace(stage / "VietHoa.dll", folder / "VietHoa.dll")
        for name in ("content.tsv", "display.tsv"):
            os.replace(stage / name, folder / name)
        mod.write_manifest(folder)
        if changed:
            os.replace(stage / DISPLAY, frame / DISPLAY)
    return count, len(rows)


def write(path, data):
    """Mỗi mục một dòng để Git so sánh và nén tốt."""
    def lines(value, depth):
        nested = isinstance(value, dict) or isinstance(value, list) and any(isinstance(v, (dict, list)) for v in value)
        if depth and nested and value:
            pairs = ([json.dumps(k, ensure_ascii=False) + ":" + lines(v, depth - 1) for k, v in value.items()]
                     if isinstance(value, dict) else [lines(v, depth - 1) for v in value])
            return ("{\n%s\n}" if isinstance(value, dict) else "[\n%s\n]") % ",\n".join(pairs)
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(lines(data, 4) + "\n", encoding="utf-8", newline="\n")


def build_mod(folder):
    entries, labels = rebuild(folder, FRAME)
    print(f"Đã ghép {entries} mục nội dung và {labels} quy tắc giao diện vào {folder}")


if __name__ == "__main__":
    import mod
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        build_mod(mod.OUTPUT)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Lỗi: {error}")
