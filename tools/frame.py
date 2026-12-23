"""Khung dựng: đủ để ghép bản dịch thành mod khi không có tệp game, ví dụ trên GitHub Actions.

`mod.py build` cần game và ghi khung vào `build/frame/`:
- `content.json`: vị trí byte cần thay trong từng tệp JSON gốc, khoá dịch ở vị trí đó, mã băm để đối chiếu.
- `display.json`: đường dẫn đối tượng của từng nhãn, mã băm các tệp mà sửa vào là phải dựng lại trên máy có game.

`frame.py` đọc khung và `translations/`, ghi lại `content.bin`, `display.tsv` và `VietHoa.json`.
`VietHoa.dll` và `fonts.bundle` lấy nguyên từ bản dựng đã có. Khi khung không còn khớp thì dừng với `ValueError`.
"""
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import pack
import sys

from build import BUILD_STATUSES, STORE_ROOT, apply_entries, load_build_store, select_entries
from check import player_init_name_problem, quality_name_units, token_counts
import ui_catalog
from store import load_store
from units import Unit, unit_hash

ROOT = Path(__file__).resolve().parents[1]
FRAME = ROOT / "build/frame"
CONTENT, DISPLAY = "content.json", "display.json"
REBUILD = "Chạy tools/mod.py build trên máy có game rồi commit thư mục build."

# Dấu đặt tạm vào chỗ của bản dịch để biết mỗi vị trí lấy chữ từ đâu. Hai mã này không có trong dữ liệu game.
MARK = re.compile("\ue000([kn])([0-9]+)\ue001")
SHAPE_TAG = re.compile(r"</?[A-Za-z][^>]*>|\{[^{}]*\}")
QUALITY_NAME = re.compile(r"qualities/root:[^/]+/Name")
LEVELS = re.compile(r"(?:\A|~)([^|~]*)\|")


def pins():
    """Mã băm nguồn của phần chỉ dựng được khi có game. Tính theo LF để như nhau trên mọi máy."""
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


def content_frame(sources, base, store):
    """`sources` là byte gốc theo đường dẫn, `base` là JSON đã đọc theo tên tệp."""
    from content_catalog import QUOTED, strings

    units, applicable, name_map, _ = select_entries(base, store)
    keys = list(applicable)
    index = {key: i for i, key in enumerate(keys)}
    groups = {}
    for unit in quality_name_units(units):
        groups.setdefault(unit.src, []).append(unit.key)
    renamed = list(name_map)
    marked = apply_entries(base, {key: f"\ue000k{i}\ue001" for key, i in index.items()},
                           {src: f"\ue000n{i}\ue001" for i, src in enumerate(renamed)})
    files = []
    for relative, raw in sources.items():
        name = relative.split("/")[1]
        source = raw.removeprefix(b"\xef\xbb\xbf")
        edits = []
        for match, old, new in zip(QUOTED.finditer(source), strings(base[name]), strings(marked[name]), strict=True):
            if new == old:
                continue
            if "\ue000" in old:
                raise ValueError(f"{relative}: dữ liệu gốc chứa ký tự dùng làm dấu.")
            place = [match.start(), len(match[0])]
            whole = MARK.fullmatch(new)
            if whole and whole[1] == "k":
                # 1: câu gốc xuống dòng bằng \r\n.
                edits.append([*place, int(whole[2]), int("\r\n" in old)])
                continue
            pieces, start = [], 0
            for mark in MARK.finditer(new):
                pieces += [new[start:mark.start()], int(mark[2])]
                start = mark.end()
            edits.append([*place, pieces + [new[start:]], unit_hash(old)])
        if edits:
            files.append({"path": relative, "sha256": sha256(source).hexdigest(), "edits": edits})
    usable = [key for key, entry in store.items() if entry.status in BUILD_STATUSES and entry.vi.strip()]
    return {
        "files": files,
        "entries": [[key, store[key].hash, shape(key, store[key].vi)] for key in keys],
        "names": [groups[src] for src in renamed],
        # Quality giữ tên gốc. Tên dịch khác không được trùng với chúng.
        "fixed": sorted(unit_hash(src) for src in groups if src not in name_map),
        "unused": {key: store[key].hash for key in usable if key not in index},
        "foreign": {key: sorted(extra) for key in keys
                    if (extra := _tokens(store[key].vi) - set(name_map.values()))},
    }


def _fail(problem):
    raise ValueError(f"{problem} {REBUILD}")


def content_from_frame(frame, store, path):
    """Ghép `content.bin` từ khung. Kết quả giống từng byte với bản dựng có game."""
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
    for members in frame["names"]:
        found = {store[key].vi for key in members}
        if len(found) != 1:
            raise ValueError(f"Các quality chung tên gốc phải chung tên dịch: {', '.join(members)}")
        names.append(found.pop())
    grouped = {key for members in frame["names"] for key in members}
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
    with Path(path).open("wb") as out:
        out.write(b"VI01")
        for file in frame["files"]:
            edits = []
            for start, length, what, extra in file["edits"]:
                if isinstance(what, int):
                    value, digest = store[keys[what]].vi, entries[keys[what]][0]
                    if extra:
                        value = re.sub(r"(?<!\r)\n", "\r\n", value)
                else:
                    value, digest = "".join(names[p] if isinstance(p, int) else p for p in what), extra
                if unit_hash(value) != digest:
                    edits.append((start, length, json.dumps(value, ensure_ascii=False).encode()))
            if edits:
                name = file["path"].encode()
                out.write(pack("<i", len(name)) + name + bytes.fromhex(file["sha256"]) + pack("<i", len(edits)))
                for start, length, value in edits:
                    out.write(pack("<iii", start, length, len(value)) + value)
    return len(keys)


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


def rebuild(folder, frame=FRAME):
    """Ghép lại bản dựng trong `folder` theo `translations/` hiện tại."""
    import mod

    folder, frame = Path(folder), Path(frame)
    mod.checked(folder)
    display = json.loads((frame / DISPLAY).read_text(encoding="utf-8"))
    current = pins()
    if changed := sorted(name for name in display["pins"].keys() | current.keys()
                         if display["pins"].get(name) != current.get(name)):
        _fail(f"Đã sửa {', '.join(changed)} mà chưa dựng lại.")
    store = load_store(ROOT / "translations/ui")
    sources, paths = display_sources(display, folder / "display.tsv", store)
    rows, _ = mod.display_rows(sources, store, paths)
    content = json.loads((frame / CONTENT).read_text(encoding="utf-8"))
    count = content_from_frame(content, load_build_store(STORE_ROOT), folder / "content.bin")
    ui_catalog.write_scoped_catalog(folder / "display.tsv", rows)
    mod.write_manifest(folder)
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


if __name__ == "__main__":
    import mod
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        entries, labels = rebuild(mod.OUTPUT)
        print(f"Đã ghép {entries} mục nội dung và {labels} quy tắc giao diện vào {mod.OUTPUT}")
    except (ValueError, OSError) as error:
        sys.exit(f"Lỗi: {error}")
