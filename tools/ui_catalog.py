"""Trích chữ giao diện từ bản game cục bộ và biên dịch bảng hiển thị đã duyệt."""
import argparse
import base64
import csv
from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import re
import unicodedata
from typing import Iterable

from common import GAME_DIR, UNITY_VERSION
from store import Entry, load_store
from units import unit_hash

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "translations/metadata/ui-baseline-30031.json"
DLL_SITES = ROOT / "translations/metadata/ui-dll-30031.tsv"
SHOWN_NAMES = ROOT / "translations/metadata/ui-hien-thi-30031.tsv"
# Các hàm nhận chuỗi làm khoá: tìm đối tượng, nạp ảnh, tra phím. Không được dịch đối số.
KEY_CALLS = {"FindDescendant", "FindComponentInDescendant", "Find", "GetIconTexture", "GetTooltipValue",
             "GetKey", "GetKeyDown", "GetKeyUp", "Load", "CompareTag", "set_tag", "set_name"}
ASSETS = ("resources.assets", "level0", "level1", "level2", "level3")
ASSEMBLIES = ("Sunless.Game.dll", "Failbetter.Core.dll", "Assembly-CSharp.dll")
TAG_NAMES = "b|i|s|u|color|size|material|quad|strong|em|underline|br|a|div|p|h1|font|script|span|img|ul|li"
VOID_TAGS = {"br", "img", "quad"}
CONTACT_FIELDS = {"{email}", "{url}"}
URL = r"(?:https?|ftp)://[^\s<>{}]+"
EMAIL = r"[\w.+-]+@[\w.-]+\.\w+"
CONTACT = re.compile(rf"{URL}|{EMAIL}", re.I)
MARKUP = re.compile(
    rf"(?P<tag></?(?P<tag_name>{TAG_NAMES})(?:[=\s][^<>]*|/)?\s*>)"
    r"|(?P<escaped>\{\{|\}\})"
    r"|(?P<field>\{(?:\d+[ \t]*(?:,[ \t]*[+-]?\d+[ \t]*)?(?::[^{}\r\n]*)?|[^\W\d]\w*(?:\.\w+)*)\})"
    rf"|(?P<url>{URL})"
    rf"|(?P<email>{EMAIL})"
    r"|(?P<control>\r\n|[\r\n\t])",
    re.I,
)


@dataclass(frozen=True)
class Occurrence:
    location: str
    src: str


@dataclass
class Source:
    src: str
    locations: list[str] = field(default_factory=list)


def index_sources(occurrences: Iterable[Occurrence]) -> dict[str, Source]:
    result, seen = {}, set()
    for item in occurrences:
        if item.location in seen:
            raise ValueError(f"Vị trí trùng {item.location}")
        seen.add(item.location)
        key = "ui/" + unit_hash(item.src)
        group = result.setdefault(key, Source(item.src))
        if group.src != item.src:
            raise ValueError(f"Mã băm trùng {key}")
        group.locations.append(item.location)
    return result


def extract_sources(game: Path, prefab_paths: dict | None = None) -> Iterable[Occurrence]:
    import dnfile
    import UnityPy
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    from dump_user_strings import read_user_strings

    assets = game / "Sunless Sea_Data"
    managed = assets / "Managed"
    for path in [*(assets / name for name in ASSETS), *(managed / name for name in ASSEMBLIES)]:
        if not path.is_file():
            raise FileNotFoundError(f"Thiếu tệp trò chơi {path}. Chỉ định --game hoặc SUNLESS_GAME_DIR.")
    gen = TypeTreeGenerator(UNITY_VERSION)
    gen.load_local_dll_folder(str(managed))
    for name in ASSETS:
        env = UnityPy.load(str(assets / name))
        env.typetree_generator = gen
        names, transforms, parents, labels = {}, {}, {}, {}
        for obj in env.objects:
            if prefab_paths is not None:
                if obj.type.name == "GameObject":
                    names[obj.path_id] = obj.read_typetree()["m_Name"]
                elif obj.type.name in ("RectTransform", "Transform"):
                    tree = obj.read_typetree()
                    owner = tree["m_GameObject"]["m_PathID"]
                    transforms[obj.path_id] = owner
                    parents[owner] = tree["m_Father"]["m_PathID"]
            if obj.type.name != "MonoBehaviour":
                continue
            tree = obj.read_typetree()
            value = tree.get("m_Text") if isinstance(tree, dict) else None
            if isinstance(value, str) and value.strip():
                location = f"asset/{name}:{obj.path_id}"
                if prefab_paths is not None:
                    labels[location] = (tree["m_GameObject"]["m_PathID"], value)
                yield Occurrence(location, value)
        for location, (owner, value) in labels.items():
            parts = []
            while owner:
                parts.append(names[owner])
                owner = transforms.get(parents[owner])
            prefab_paths[location] = {"key": "ui/" + unit_hash(value),
                                      "path": "/".join(reversed(parts)).replace("(Clone)", "")}
    for name in ASSEMBLIES:
        pe = dnfile.dnPE(str(managed / name))
        try:
            # Ordinal trong #US dùng để nhận diện literal. Nơi gọi được rà riêng theo lệnh IL.
            for i, text in enumerate(read_user_strings(pe)):
                if text.strip():
                    yield Occurrence(f"dll/{name}:{i}", text)
        finally:
            pe.close()


def verify_baseline(path: Path, sources: dict[str, Source], selected_keys: Iterable[str]) -> None:
    def unique_locations(pairs):
        result = {}
        for location, key in pairs:
            if location in result:
                raise ValueError(f"Vị trí trùng trong mốc UI: {location}")
            result[location] = key
        return result

    expected = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_locations)
    if not isinstance(expected, dict) or not expected or any(
        not location.startswith(("asset/", "dll/")) or not isinstance(key, str)
        or re.fullmatch(r"ui/[0-9a-f]{12}", key) is None
        for location, key in expected.items()
    ):
        raise ValueError(f"Mốc UI không hợp lệ: {path}")
    actual = {loc: key for key, unit in sources.items() for loc in unit.locations}
    selected = set(selected_keys)
    changes = [
        location for location in sorted(expected.keys() | actual.keys())
        if (location.startswith("asset/") or expected.get(location) in selected
            or actual.get(location) in selected)
        and expected.get(location) != actual.get(location)
    ]
    if changes:
        first = changes[0]
        raise ValueError(f"Lệch mốc UI tại {len(changes)} vị trí. Bắt đầu ở {first} "
                         f"({expected.get(first, 'thiếu')} → {actual.get(first, 'thiếu')}).")


def _translate_tokens(src: str, vi: str, key: str, *, allow_partial: bool = False) -> str:
    def signature(text, allow_contacts):
        stack = []
        fields = Counter()
        parts = []
        contacts = defaultdict(deque)
        for match in MARKUP.finditer(text):
            token = match[0]
            kind = match.lastgroup
            if kind in ("email", "url"):
                if not allow_contacts:
                    raise ValueError(f"{key} phải dùng {{{kind}}} từ bản gốc")
                marker = "{" + kind + "}"
                contacts[marker].append(token)
                fields[marker] += 1
            elif kind == "field":
                if token in CONTACT_FIELDS:
                    contacts[token].append(token)
                fields[token] += 1
            else:
                if kind == "tag":
                    if CONTACT.search(token):
                        raise ValueError(f"{key} chưa hỗ trợ địa chỉ nằm trong thuộc tính thẻ")
                    name = match["tag_name"].lower()
                    if token.startswith("</"):
                        if not stack:
                            if allow_partial:
                                parts.extend((fields, token))
                                fields = Counter()
                                continue
                            raise ValueError(f"{key} thẻ đóng sai thứ tự: {token}")
                        if stack.pop() != name:
                            raise ValueError(f"{key} thẻ đóng sai thứ tự: {token}")
                    elif name not in VOID_TAGS and not token.endswith("/>"):
                        stack.append(name)
                parts.extend((fields, token))
                fields = Counter()
        if stack and not allow_partial:
            raise ValueError(f"{key} thiếu thẻ đóng: {stack[-1]}")
        parts.append(fields)
        return parts, contacts

    original, contacts = signature(src, allow_contacts=True)
    translated, _ = signature(vi, allow_contacts=False)
    original_blank = [not line.strip() for line in re.split(r"\r\n|[\r\n]", src)]
    translated_blank = [not line.strip() for line in re.split(r"\r\n|[\r\n]", vi)]
    if original != translated or original_blank != translated_blank:
        raise ValueError(f"{key} thay đổi thẻ, tham số hoặc vị trí dòng trống")
    return MARKUP.sub(
        lambda match: contacts[match[0]].popleft() if match[0] in CONTACT_FIELDS else match[0], vi
    )


def translate_tokens(src: str, vi: str, key: str) -> str:
    return _translate_tokens(src, vi, key)


def translate_partial_tokens(src: str, vi: str, key: str) -> str:
    """Validate a fragment whose markup is closed by an adjacent UI literal."""
    return _translate_tokens(src, vi, key, allow_partial=True)


def compile_catalog(sources: dict[str, Source], store: dict[str, Entry]) -> dict[str, str]:
    """Mọi chuỗi prefab phải có quyết định. Chỉ đưa literal được chọn vào bảng chữ."""
    result = {}
    for key, e in store.items():
        unit = sources.get(key)
        if unit is None or unit_hash(unit.src) != e.hash or key != e.key:
            raise ValueError(f"{key} thiếu nguồn hoặc sai mã băm")
        if e.status not in {"reviewed", "final"} or "TERM?" in e.note:
            raise ValueError(f"{key} chưa duyệt")
        if not e.vi.strip() or unicodedata.normalize("NFC", e.vi) != e.vi:
            raise ValueError(f"{key} trống hoặc chưa chuẩn hoá NFC")
        if e.vi == unit.src:
            if "GIU-NGUYEN" not in e.note.split("; "):
                raise ValueError(f"{key} chưa dịch")
            continue
        validator = translate_partial_tokens if "UI-PART" in e.note.split("; ") else translate_tokens
        result[unit.src] = validator(unit.src, e.vi, key)
    missing = [key for key, unit in sources.items() if key not in store
               and any(loc.startswith("asset/") for loc in unit.locations)]
    if missing:
        raise ValueError(f"Prefab thiếu {len(missing)} mục, bắt đầu ở {missing[0]}")
    return result


def write_catalog(path: Path, mapping: dict[str, str]) -> None:
    path.parent.mkdir(exist_ok=True, parents=True)
    def encode(text):
        return base64.b64encode(text.encode("utf-8"))
    data = b"".join(encode(src) + b"\t" + encode(vi) + b"\n" for src, vi in sorted(mapping.items()))
    path.write_bytes(data)


def compile_scoped_catalog(sources: dict[str, Source], store: dict[str, Entry],
                           prefab_paths: dict[str, dict], *, allow_unscoped: bool = False
                           ) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Biên dịch bảng ba cột có phạm vi đường dẫn cho từng vị trí prefab.

    Chuỗi chỉ xuất hiện trong DLL chưa có đường dẫn đối tượng giao diện thì không được
    đưa vào bảng. Mặc định báo lỗi để gói phát hành không vô tình thay chữ toàn cục.
    ``allow_unscoped`` chỉ dành cho bản khảo sát và trả về danh sách khóa bị bỏ qua.
    """
    rows = []
    missing = []
    for key, entry in store.items():
        unit = sources.get(key)
        if unit is None or unit_hash(unit.src) != entry.hash or key != entry.key:
            raise ValueError(f"{key} thiếu nguồn hoặc sai mã băm")
        if entry.status not in {"reviewed", "final"} or "TERM?" in entry.note:
            raise ValueError(f"{key} chưa duyệt")
        if not entry.vi.strip() or unicodedata.normalize("NFC", entry.vi) != entry.vi:
            raise ValueError(f"{key} trống hoặc chưa chuẩn hoá NFC")
        if entry.vi == unit.src:
            if "GIU-NGUYEN" not in entry.note.split("; "):
                raise ValueError(f"{key} chưa dịch")
            continue
        locations = [loc for loc in unit.locations if loc.startswith("asset/")]
        if not locations:
            missing.append(key)
            continue
        validator = translate_partial_tokens if "UI-PART" in entry.note.split("; ") else translate_tokens
        for location in locations:
            info = prefab_paths.get(location)
            if not info or info.get("key") != key or not info.get("path"):
                raise ValueError(f"{key} thiếu phạm vi prefab tại {location}")
            rows.append((info["path"], unit.src, validator(unit.src, entry.vi, key)))
    if missing and not allow_unscoped:
        raise ValueError(f"{len(missing)} khóa DLL chưa có phạm vi runtime, bắt đầu ở {missing[0]}")
    return rows, missing


def read_dll_sites(path: Path = DLL_SITES) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != ["location", "key", "mode", "methods", "ghi_chu"]:
            raise ValueError(f"Sai cột bảng vị trí DLL: {path}")
        return list(reader)


def read_shown_names(path: Path = SHOWN_NAMES) -> dict[tuple[str, str], str]:
    """Tên đổi lúc hiển thị và nhãn cần bản dịch riêng theo nơi dùng. Đè lên bảng chung."""
    result = {}
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
        if reader.fieldnames != ["scope", "en", "vi", "ghi_chu"]:
            raise ValueError(f"Sai cột bảng tên hiển thị: {path}")
        for row in reader:
            scope, en, vi = row["scope"], row["en"], row["vi"]
            if (not scope or not en or not vi or en == vi or (scope, en) in result
                    or unicodedata.normalize("NFC", vi) != vi):
                raise ValueError(f"Tên hiển thị trống, trùng hoặc chưa chuẩn hoá: {scope} {en}")
            result[scope, en] = vi
    return result


def _key_arguments(pe, method) -> Iterable[tuple[str, str]]:
    """Các hằng chuỗi được nạp ngay trước lời gọi trong KEY_CALLS."""
    head = pe.get_data(method.Rva, 12)
    tiny = head[0] & 3 == 2
    size = head[0] >> 2 if tiny else int.from_bytes(head[4:8], "little")
    code = pe.get_data(method.Rva + (1 if tiny else 12), size)
    tables = pe.net.mdtables
    for match in re.finditer(rb"((?:\x72...\x70)+)[\x28\x6f](...[\x06\x0a\x2b])", code, re.S):
        token = int.from_bytes(match[2], "little")
        table, row = token >> 24, token & 0xFFFFFF
        source = {0x06: tables.MethodDef, 0x0A: tables.MemberRef, 0x2B: tables.MethodSpec}[table]
        if not source or not 0 < row <= len(source.rows):
            continue
        target = source.rows[row - 1]
        name = str((target.Method.row if table == 0x2B else target).Name)
        if name in KEY_CALLS:
            for start in range(0, len(match[1]), 5):
                offset = int.from_bytes(match[1][start + 1:start + 4], "little")
                yield name, pe.net.user_strings.get(offset).value


def verify_patch_targets(game: Path, sites: Iterable[dict], sources: dict[str, Source] | None = None) -> None:
    """Chỉ nhận phương thức Harmony vá được, và không dịch chuỗi đang dùng làm khoá trong đó."""
    import dnfile

    sites = list(sites)
    texts = defaultdict(set)
    for site in sites:
        if sources and site["mode"] == "literal":
            for token in site["methods"].split(","):
                texts[site["location"][4:].split(":")[0], int(token[2:], 16)].add(sources[site["key"]].src)
    wanted = defaultdict(set)
    for site in sites:
        if site["mode"] == "literal":
            library = site["location"][4:].split(":")[0]
            wanted[library].update(int(token[2:], 16) for token in site["methods"].split(","))
    for library, rows in wanted.items():
        pe = dnfile.dnPE(str(game / "Sunless Sea_Data/Managed" / library))
        try:
            tables = pe.net.mdtables
            owners = {m.row_index: i for i, t in enumerate(tables.TypeDef.rows, 1) for m in t.MethodList}
            generic = {(g.Owner.table.name, g.Owner.row_index)
                       for g in (tables.GenericParam.rows if tables.GenericParam else ())}
            for row in sorted(rows):
                method = tables.MethodDef.rows[row - 1] if row <= len(tables.MethodDef.rows) else None
                if (method is None or not method.Rva or str(method.Name) == ".cctor"
                        or ("MethodDef", row) in generic or ("TypeDef", owners.get(row)) in generic):
                    raise ValueError(f"Không thể vá phương thức {library} 06{row:06X}")
                for call, text in _key_arguments(pe, method):
                    if text in texts[library, row]:
                        raise ValueError(f"{library} 06{row:06X} dùng {text!r} làm khoá cho {call}")
        finally:
            pe.close()


def _composed_message(location: str, sources: dict[str, Source], store: dict[str, Entry],
                      by_location: dict[str, str]) -> tuple[str, str] | None:
    """Ba cách ghép đã xác nhận trên bản Steam 3.0.0.31. Phần biến luôn được giữ nguyên."""
    def pair(index):
        key = by_location[f"dll/Sunless.Game.dll:{index}"]
        return sources[key].src, store[key].vi

    if not location.startswith("dll/Sunless.Game.dll:"):
        raise ValueError(f"Không có mẫu ghép cho {location}")
    number = int(location.rsplit(":", 1)[1])
    if number == 1446:
        start, _ = pair(123)
        end, vi = pair(1446)
        return start + "«s0»" + end, "«s0»" + vi
    if number == 1469:
        start, lead = pair(1469)
        end, tail = pair(1470)
        return start + "«s0»" + end, lead + "«s0»" + tail
    if number == 1470:
        return None  # Đã dùng chung với 1469.
    if number in range(1379, 1400, 2):
        src, vi = pair(number)
        return "<b>" + src + "«s0»</b>", "<b>" + vi + "«s0»</b>"
    raise ValueError(f"Không có mẫu ghép cho {location}")


def compile_dll_catalog(sources: dict[str, Source], store: dict[str, Entry],
                        sites: Iterable[dict]) -> list[tuple[str, str, str]]:
    """Ràng buộc câu dịch với đúng vị trí đã duyệt ở bản 3.0.0.31."""
    expected = {loc: key for key, unit in sources.items() for loc in unit.locations
                if loc.startswith("dll/")}
    seen, rows, applied, joins = set(), {}, set(), set()
    for site in sites:
        loc, key = site["location"], site["key"]
        if loc in seen or expected.get(loc) != key:
            raise ValueError(f"Vị trí DLL trùng hoặc lệch mốc: {loc} {key}")
        seen.add(loc)
        mode, methods = site["mode"], site["methods"]
        library = loc[4:].split(":")[0]
        if library not in ASSEMBLIES or mode not in {"literal", "render", "keep", "internal", "composed"}:
            raise ValueError(f"Phạm vi DLL không hợp lệ tại {loc}")
        if mode != "literal" and methods:
            raise ValueError(f"Thừa phương thức tại {loc}")
        if mode in {"internal", "keep"}:
            continue
        entry = store.get(key)
        unit = sources[key]
        if (not entry or entry.key != key or entry.hash != unit_hash(unit.src)
                or entry.status not in {"reviewed", "final"} or "TERM?" in entry.note
                or not entry.vi.strip() or entry.vi == unit.src
                or unicodedata.normalize("NFC", entry.vi) != entry.vi):
            raise ValueError(f"Bản dịch DLL chưa hợp lệ tại {loc} {key}")
        part = "UI-PART" in entry.note.split("; ")
        target = _translate_tokens(unit.src, entry.vi, key, allow_partial=part)
        if mode == "composed":
            joins.add(loc)
            applied.add(key)
            if not part:
                rows["@global", unit.src] = target
            continue
        if mode == "render":
            if part:
                raise ValueError(f"Mảnh ghép cần nơi dùng cụ thể: {loc}")
            if re.search(r"\{\d+", unit.src):
                raise ValueError(f"Câu định dạng phải dịch trước khi chèn tham số: {loc}")
            scopes = ["@global"]
        else:
            tokens = methods.split(",")
            if len(set(tokens)) != len(tokens) or any(
                    not re.fullmatch(r"06[0-9A-F]{6}", token) or token == "06000000"
                    for token in tokens):
                raise ValueError(f"Mã phương thức DLL không hợp lệ tại {loc}")
            scopes = [f"@il/{library[:-4]}/{token}" for token in tokens]
        for scope in scopes:
            rows[scope, unit.src] = target
        applied.add(key)
    missing = expected.keys() - seen
    if missing:
        raise ValueError(f"Chưa phân loại vị trí DLL: {min(missing)}")
    embedded = {f"dll/Sunless.Game.dll:{i}" for i in (1469, 1470)}
    if joins & embedded and not embedded <= joins:
        raise ValueError("Thiếu một vế thông báo dữ liệu tích hợp.")
    for location in sorted(joins):
        try:
            message = _composed_message(location, sources, store, expected)
        except KeyError as exc:
            raise ValueError(f"Thiếu mảnh ghép tại {location}") from exc
        if message is not None:
            src, vi = message
            rows["@global", src] = vi
    for key, entry in store.items():
        unit = sources[key]
        if (entry.vi != unit.src and key not in applied
                and all(loc.startswith("dll/") for loc in unit.locations)):
            raise ValueError(f"Bản dịch DLL thiếu nơi sử dụng: {key}")
    return [(scope, src, vi) for (scope, src), vi in sorted(rows.items())]


def write_scoped_catalog(path: Path, rows: Iterable[tuple[str, str, str]]) -> None:
    """Ghi scope, nguồn và đích, mỗi trường UTF-8 base64."""
    path.parent.mkdir(exist_ok=True, parents=True)
    def encode(text):
        return base64.b64encode(text.encode("utf-8"))
    data = b"".join(b"\t".join(encode(value) for value in row) + b"\n" for row in rows)
    path.write_bytes(data)


def compile_global_catalog(sources: dict[str, Source], store: dict[str, Entry],
                          classifications: Iterable[dict]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Select DLL literals proven to be display text at every observed use site.

    Global rows are deliberately limited to keys whose classification is exclusively
    ``ui`` and which have no prefab occurrence. Mixed or uncertain literals remain
    out of the release table until a concrete control path is recorded.
    """
    by_key = defaultdict(list)
    for row in classifications:
        by_key[row["key"]].append(row)
    rows, skipped = [], []
    for key, entry in store.items():
        unit = sources.get(key)
        if unit is None or unit_hash(unit.src) != entry.hash or key != entry.key:
            raise ValueError(f"{key} thiếu nguồn hoặc sai mã băm")
        if any(loc.startswith("asset/") for loc in unit.locations):
            continue
        sites = by_key.get(key, [])
        if not sites or any(site.get("category") != "ui" for site in sites):
            if sites: skipped.append(key)
            continue
        if entry.status not in {"reviewed", "final"} or "TERM?" in entry.note:
            raise ValueError(f"{key} chưa duyệt")
        if not entry.vi.strip() or unicodedata.normalize("NFC", entry.vi) != entry.vi:
            raise ValueError(f"{key} trống hoặc chưa chuẩn hoá NFC")
        if entry.vi == unit.src:
            if "GIU-NGUYEN" not in entry.note.split("; "):
                raise ValueError(f"{key} chưa dịch")
            continue
        validator = translate_partial_tokens if "UI-PART" in entry.note.split("; ") else translate_tokens
        rows.append(("@global", unit.src, validator(unit.src, entry.vi, key)))
    return rows, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["extract", "build"])
    parser.add_argument("--game", type=Path, default=GAME_DIR,
                        help="thư mục cài Sunless Sea, mặc định dùng SUNLESS_GAME_DIR nếu đã đặt")
    parser.add_argument("--baseline", type=Path, default=BASELINE, help="mốc mã băm UI theo vị trí")
    parser.add_argument("--store", type=Path, default=ROOT / "translations/ui")
    parser.add_argument("--work", type=Path, default=ROOT / "work/ui")
    parser.add_argument("--out", type=Path, default=ROOT / "build/ui/labels.tsv")
    parser.add_argument("--paths", type=Path, help="work/ui/prefab-paths.json cho lệnh build-scoped")
    parser.add_argument("--classification", type=Path,
                        help="work/ui-uses/classification.jsonl để thêm literal DLL chỉ dùng ở UI")
    parser.add_argument("--allow-unscoped", action="store_true",
                        help="bỏ qua khóa DLL chưa có phạm vi, chỉ dùng khi khảo sát")
    parser.add_argument("--scoped", action="store_true", help="ghi bảng ba cột có phạm vi")
    args = parser.parse_args()
    sources = index_sources(extract_sources(args.game))
    store = load_store(args.store)
    verify_baseline(args.baseline, sources, store)
    if args.command == "extract":
        args.work.mkdir(exist_ok=True, parents=True)
        entries = [{"key": key, **asdict(source)} for key, source in sources.items()]
        (args.work / "sources.jsonl").write_text(
            "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries), encoding="utf-8", newline="\n")
        print(f"{len(entries)} chuỗi, {sum(len(e['locations']) for e in entries)} vị trí")
    else:
        if args.scoped:
            if not args.paths:
                raise ValueError("build-scoped cần --paths")
            paths = json.loads(args.paths.read_text(encoding="utf-8"))
            rows, missing = compile_scoped_catalog(sources, store, paths,
                                                   allow_unscoped=args.allow_unscoped)
            if args.classification:
                classifications = [json.loads(line) for line in
                                   args.classification.read_text(encoding="utf-8").splitlines() if line]
                global_rows, skipped = compile_global_catalog(sources, store, classifications)
                rows.extend(global_rows)
                print(f"Thêm {len(global_rows)} literal UI dùng chung; bỏ qua {len(skipped)} khóa hỗn hợp/không chắc")
            write_scoped_catalog(args.out, rows)
            print(f"Đã ghi {len(rows)} dòng có phạm vi tại {args.out}; bỏ qua {len(missing)} khóa DLL")
        else:
            result = compile_catalog(sources, store)
            write_catalog(args.out, result)
            print(f"Đã ghi {len(result)} bản dịch tại {args.out}")


if __name__ == "__main__":
    main()
