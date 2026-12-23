"""Đóng gói addon `zz_VietHoa` từ JSON gốc của game và các file dịch.

Game nạp `addon/<thư mục>/<nhóm>/<file>.json`, đặt object của addon lên trước rồi giữ object đầu
tiên gặp theo khoá (`Id`, hoặc `Name` với các file trong `NAME_KEYED`): object của addon thay cả
object gốc, không gộp từng trường. Vì vậy mỗi object root được xuất **nguyên vẹn** (mọi trường,
đúng thứ tự khoá, kể cả nhánh/event con chưa dịch), và `Name` ở mọi cấp của file `NAME_KEYED` –
gốc là khoá tra cứu, lồng bên trong là định danh nội bộ – không bao giờ được đổi.

Thuật toán `build_addon`:
1. Chọn mục dịch dùng được: hash khớp câu gốc hiện tại, status thuộc `statuses`, không trống.
   Mục có token `[q:X]`/`[qb:X]` mà `X` không phải tên quality sau build và cũng không có sẵn trong
   token của câu gốc (so như `check`: multiset, tên của câu gốc đi qua bảng đổi tên) thì loại
   (`dropped_token`). Token vốn đã sai trong câu gốc mà bản dịch giữ nguyên vẫn được áp.
2. Đổi tên quality trên bản sao còn nguyên chữ gốc: thay `[q:EN]`/`[qb:EN]` thành `[q:VI]`/`[qb:VI]`
   trong mọi chuỗi, và trường `QualityName` bằng đúng `EN` thành `VI`. Quality chung một tên gốc chỉ
   đổi tên khi mọi thành viên có cùng một bản dịch dùng được (token chỉ có tên nên không phân biệt
   được chúng). Từ chối build (`ValueError`) nếu hai quality khác tên gốc có cùng tên sau build.
3. *Sau đó* áp `vi` vào mọi vị trí chuỗi có cùng khoá (kể cả bản sao nhúng): chuỗi đã dịch không bị
   viết lại tên quality lần nữa (token của nó đã mang tên sau build, như `check` đã kiểm).
4. Chỉ xuất object root có chuỗi bị đổi; xoá `zz_VietHoa` cũ rồi mới ghi.

CLI: `python tools/build.py [--include-draft]` → `build/addon/zz_VietHoa/<nhóm>/<file>.json`.
"""
import argparse
import copy
import json
import re
import shutil
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from batches import closed_batch_ids
from check import (BUILD_STATUSES, group_translations, listed, player_init_name_problem, quality_name_map,
                   shared_name_groups, token_counts)
from common import CONTENT_FILES, NAME_KEYED, iter_content_files, load_json
from runtime_names import retains_runtime_name
from store import STATUSES, Entry, load_store
from units import Unit, iter_string_slots, iter_units, merge_units

REPO_DIR = Path(__file__).resolve().parent.parent
STORE_ROOT = REPO_DIR / "translations" / "vi"
OUT_DIR = REPO_DIR / "build" / "addon"
ADDON_NAME = "zz_VietHoa"

QUALITIES_FILE = "qualities.json"

_QUALITY_TOKEN = re.compile(r"\[(qb|q):([^\]]+)\]")
_LONE_LF = re.compile(r"(?<!\r)\n")


@dataclass
class BuildReport:
    """Kết quả một lần build; mọi số đếm tính theo mục dịch (khoá), không theo vị trí chuỗi.

    - `emitted`: số object root xuất ra, theo tên file (file nào trong `base` cũng có mặt, kể cả 0);
    - `applied`: số mục dịch được áp (một mục áp cho mọi bản sao nhúng);
    - `retained_runtime_names`: khoá Name đủ điều kiện dịch nhưng game cần tra bằng tên gốc;
    - `stale`: mục có hash cũ (câu gốc đã đổi);
    - `skipped_status`: mục còn khớp hash nhưng status không thuộc `statuses`;
    - `dropped_token`: khoá mục bị loại vì có token tới quality không tồn tại sau build;
    - `skipped_group`: khoá mục tên quality dùng được nhưng bị giữ lại vì nhóm quality chung tên gốc
      chưa cùng một bản dịch dùng được.
    Mục trống, mục có khoá lạ (không có trong `base`) bị bỏ qua, không đếm: `check` báo chúng.
    """
    emitted: dict[str, int]
    applied: int
    stale: int
    skipped_status: int
    dropped_token: list[str]
    skipped_group: list[str] = field(default_factory=list)
    retained_runtime_names: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- chọn mục dịch

def _blocked_quality_names(units: dict[str, Unit], store: dict[str, Entry],
                           statuses: frozenset[str]) -> dict[str, list[str]]:
    """Nhóm quality chung tên gốc chưa đổi tên được: `{tên gốc: [khoá Name của các thành viên]}`.

    Nhóm (định nghĩa chung với `check`) đổi tên được khi mọi thành viên có bản dịch dùng được và
    các bản dịch giống hệt nhau, tức `group_translations` đúng một chuỗi, không có `None`.
    """
    blocked = {}
    for members in shared_name_groups(units):
        translations = group_translations(members, store, statuses)
        if None in translations or len(translations) > 1:
            blocked[members[0].src] = [unit.key for unit in members]
    return blocked


def _quality_names_after_build(base: dict[str, list], name_map: dict[str, str]) -> set[str] | None:
    """Tên mọi quality sau build (tên Việt nếu đổi, tên gốc nếu không); None nếu `base` không có quality."""
    qualities = base.get(QUALITIES_FILE)
    if qualities is None:
        return None
    return {name_map.get(q["Name"], q["Name"]) for q in qualities if isinstance(q.get("Name"), str)}


def _assert_unique_quality_names(base: dict[str, list], name_map: dict[str, str]) -> None:
    """Từ chối build nếu hai quality khác tên gốc có cùng tên sau build (game dùng `SingleOrDefault`).

    Nhóm trùng mà mọi thành viên vốn cùng một tên gốc (dữ liệu game có thật) thì bỏ qua. `check` báo
    `QUALITY_NAME_COLLISION` / `DUP_QUALITY_NAME` ở bước duyệt; đây là chốt chặn cuối của build, vì
    build chỉ đổi tên quality ở status đủ điều kiện nên có thể trùng dù `check` (mọi status) xanh.
    """
    qualities = base.get(QUALITIES_FILE)
    if qualities is None:
        return
    groups: dict[str, list[tuple[str, str]]] = {}
    for quality in qualities:
        name = quality.get("Name")
        if isinstance(name, str):
            groups.setdefault(name_map.get(name, name), []).append((name, f"qualities/root:{quality.get('Id')}/Name"))
    clashes = [(final, members) for final, members in groups.items()
               if len({original for original, _ in members}) > 1]
    if clashes:
        detail = "; ".join(f"'{final}' ← {listed(sorted({key for _, key in members}))}" for final, members in clashes)
        raise ValueError(f"tên quality trùng nhau sau build (game dùng SingleOrDefault): {detail}")


def _foreign_tokens(unit: Unit, vi: str, name_map: dict[str, str], valid_names: set[str]) -> Counter:
    """Token `q`/`qb` của `vi` trỏ tới tên không phải quality sau build và không có sẵn trong câu gốc.

    So như `TOKEN_MISMATCH` của `check`: multiset `(loại, tên)`, tên của câu gốc đi qua `name_map`.
    Token vốn sai trong câu gốc (vd. tên có dấu `:` thừa) mà bản dịch giữ nguyên thì không tính.
    """
    unknown = Counter({token: count for token, count in token_counts(vi, {}).items()
                       if token[0] != "d" and token[1] not in valid_names})
    return unknown - token_counts(unit.src, name_map)


def _fit_newlines(src: str, vi: str) -> str:
    """Câu gốc dùng `\\r\\n` thì `\\n` lẻ trong bản dịch thành `\\r\\n` (game dùng `\\r\\n`; `check` chỉ đếm `\\n`)."""
    return _LONE_LF.sub("\r\n", vi) if "\r\n" in src else vi


# ---------------------------------------------------------------- áp bản dịch và viết lại tên quality

def _rename_in_place(root, name_map: dict[str, str]) -> None:
    """Thay tên quality trong mọi chuỗi dưới `root`: một lượt (không đổi dây chuyền A→B→C)."""
    def replace(match: re.Match) -> str:
        return f"[{match.group(1)}:{name_map.get(match.group(2), match.group(2))}]"

    stack = [root]
    while stack:
        node = stack.pop()
        for key, value in list(enumerate(node) if isinstance(node, list) else node.items()):
            if isinstance(value, str):
                if key == "QualityName":
                    renamed = name_map.get(value, value)
                else:
                    renamed = _QUALITY_TOKEN.sub(replace, value) if "[q" in value else value
                if renamed != value:
                    node[key] = renamed
            elif isinstance(value, (dict, list)):
                stack.append(value)


def _name_values(node) -> list[str]:
    """Mọi giá trị chuỗi của trường `Name` ở mọi cấp dưới `node`, theo thứ tự duyệt."""
    found: list[str] = []
    stack = [node]
    while stack:
        current = stack.pop()
        for key, value in (enumerate(current) if isinstance(current, list) else current.items()):
            if isinstance(value, (dict, list)):
                stack.append(value)
            elif key == "Name" and isinstance(value, str):
                found.append(value)
    return found


def _translate_file(file_name: str, data: list, applicable: dict[str, str], name_map: dict[str, str]) -> list:
    """Bản sao đầy đủ của `data` sau khi áp `applicable` (khoá → vi) và đổi tên quality; không đụng `data`.

    Vị trí chuỗi phải lấy trên cả file một lượt (khoá hậu tố `~2` phụ thuộc thứ tự duyệt cả file)
    và lấy ra hết trước khi sửa, để khoá tính theo câu gốc. Viết lại tên quality chạy trên bản sao
    còn nguyên chữ gốc, *rồi mới* áp `vi`: chuỗi đã dịch giữ đúng như `check` đã kiểm (token của nó
    đã mang tên quality sau build), không bị viết lại lần nữa.
    """
    work = copy.deepcopy(data)
    slots = list(iter_string_slots(file_name, work))
    if name_map:
        _rename_in_place(work, name_map)
    for key, holder, field_name in slots:
        vi = applicable.get(key)
        if vi is not None:
            holder[field_name] = _fit_newlines(holder[field_name], vi)
    changed = [(new, old) for new, old in zip(work, data) if new != old]
    if file_name in NAME_KEYED:
        for index, (new, old) in enumerate(changed):
            if _name_values(new) != _name_values(old):
                raise AssertionError(
                    f"{file_name}: Name (ở một cấp nào đó) của object root thứ {index + 1} bị đổi "
                    "nhưng Name trong file NAME_KEYED là định danh nội bộ của game")
    return work


def _write_addon(out_dir: Path, subfolder: dict[str, str], emitted: dict[str, list]) -> None:
    """Xoá `out_dir/zz_VietHoa` cũ rồi ghi các file đã tính xong.

    Không có tính nguyên tử: một OSError sau khi đã xoá bản cũ (ổ đầy, file bị khoá...) có thể để lại
    `build/addon` ghi dở, không còn bản build cũ. Việc cài vào game là bước riêng (`install.py`), nên
    không có gì hỏng ở thư mục game; chỉ cần build lại.
    """
    addon = Path(out_dir) / ADDON_NAME
    if addon.exists():
        shutil.rmtree(addon)
    addon.mkdir(parents=True)
    for file_name, objects in emitted.items():
        if not objects:
            continue
        path = addon / subfolder[file_name] / file_name
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(objects, ensure_ascii=False, separators=(",", ":"))
        path.write_bytes(text.encode("utf-8"))  # UTF-8 không BOM, không đổi "\n" thành "\r\n"


def build_addon(base: dict[str, list], store: dict[str, Entry], out_dir: Path,
                statuses: frozenset[str] = BUILD_STATUSES) -> BuildReport:
    """Sinh `out_dir/zz_VietHoa/<nhóm>/<file>.json` từ `base` (khoá theo tên file) và `store`.

    Chỉ file có object được xuất mới được ghi; thư mục `zz_VietHoa` cũ bị xoá trước khi ghi, và chỉ
    sau khi mọi thứ đã tính xong (lỗi giữa chừng không làm mất bản build cũ). `statuses` quyết định
    cả mục dịch nào được áp lẫn quality nào được coi là đã đổi tên (để token luôn khớp tên đã đổi).
    Nếu `base` không có `qualities.json` thì không có gì để đối chiếu token, nên không mục nào bị
    loại vì token. Ném `AssertionError` nếu một `Name` (ở mọi cấp) của file `NAME_KEYED` bị đổi, và
    `ValueError` nếu bản dịch đổi tên `PlayerInit`, dùng tên đó cho persona khác, hoặc khiến hai quality
    khác tên gốc có cùng tên sau build. Các lỗi này đều xảy ra trước khi xoá bản cũ.
    """
    translated, report = translate_content(base, store, statuses)
    emitted = {name: [new for new, old in zip(rows, base[name]) if new != old]
               for name, rows in translated.items()}
    subfolder = {name: sub for sub, names in CONTENT_FILES.items() for name in names}
    _write_addon(out_dir, subfolder, emitted)
    return report


def select_entries(base: dict[str, list], store: dict[str, Entry], statuses: frozenset[str] = BUILD_STATUSES
                   ) -> tuple[dict[str, Unit], dict[str, str], dict[str, str], BuildReport]:
    """Chọn mục dịch dùng được: `(units, khoá → vi, tên quality gốc → tên dịch, báo cáo)`. `emitted` để trống."""
    subfolder = {name: sub for sub, names in CONTENT_FILES.items() for name in names}
    unknown = sorted(name for name in base if name not in subfolder)
    if unknown:
        raise ValueError(f"không phải file nội dung của game: {', '.join(unknown)}")

    units = merge_units(iter_units(name, data) for name, data in base.items())
    blocked = _blocked_quality_names(units, store, statuses)
    name_map = quality_name_map(units, store, statuses)
    for name in blocked:
        name_map.pop(name, None)  # nhóm chưa thống nhất: không đổi tên, không viết lại token
    blocked_keys = {key for keys in blocked.values() for key in keys}
    _assert_unique_quality_names(base, name_map)
    valid_names = _quality_names_after_build(base, name_map)

    stale = skipped_status = 0
    dropped_token: list[str] = []
    skipped_group: list[str] = []
    retained_runtime_names: list[str] = []
    applicable: dict[str, str] = {}
    for key in sorted(store):
        entry, unit = store[key], units.get(key)
        if unit is None:
            continue
        if entry.hash != unit.hash:
            stale += 1
        elif entry.status not in statuses:
            skipped_status += 1
        elif not entry.vi.strip():
            continue
        elif problem := player_init_name_problem(unit, entry.vi):
            raise ValueError(f"{key}: {problem}")
        elif retains_runtime_name(unit):
            retained_runtime_names.append(key)
        elif key in blocked_keys:
            skipped_group.append(key)
        elif valid_names is not None and _foreign_tokens(unit, entry.vi, name_map, valid_names):
            dropped_token.append(key)
        else:
            applicable[key] = entry.vi

    return units, applicable, name_map, BuildReport(
        emitted={}, applied=len(applicable), stale=stale, skipped_status=skipped_status,
        dropped_token=dropped_token, skipped_group=skipped_group, retained_runtime_names=retained_runtime_names)


def apply_entries(base: dict[str, list], applicable: dict[str, str], name_map: dict[str, str]) -> dict[str, list]:
    """Áp các mục đã chọn lên bản sao của `base`, giữ nguyên thứ tự dữ liệu gốc."""
    return {name: _translate_file(name, data, applicable, name_map) for name, data in base.items()}


def translate_content(base: dict[str, list], store: dict[str, Entry],
                      statuses: frozenset[str] = BUILD_STATUSES) -> tuple[dict[str, list], BuildReport]:
    """Áp cùng quy tắc cho plugin và bản addon đối chiếu, giữ nguyên thứ tự dữ liệu gốc."""
    _, applicable, name_map, report = select_entries(base, store, statuses)
    translated = apply_entries(base, applicable, name_map)
    report.emitted = {name: sum(a != b for a, b in zip(rows, base[name])) for name, rows in translated.items()}
    return translated, report


# ---------------------------------------------------------------- CLI

def _print_report(report: BuildReport, statuses: frozenset[str]) -> None:
    print(f"Addon: {OUT_DIR / ADDON_NAME}")
    for name, count in report.emitted.items():
        print(f"  {name}: {count} object")
    print(f"Tổng: {sum(report.emitted.values())} object; áp {report.applied} mục dịch "
          f"(status: {', '.join(s for s in STATUSES if s in statuses)})")
    print(f"Bỏ qua: {report.stale} STALE (hash cũ), {report.skipped_status} chưa đủ status")
    if report.retained_runtime_names:
        print(f"Giữ {len(report.retained_runtime_names)} tên gốc để game tra cứu: {listed(report.retained_runtime_names)}")
    if report.skipped_group:
        print(f"Cảnh báo: {len(report.skipped_group)} tên quality chung tên gốc chưa cùng một bản dịch "
              f"nên chưa đổi tên: {listed(report.skipped_group)}")
    if report.dropped_token:
        print(f"Cảnh báo: {len(report.dropped_token)} mục không áp vì token trỏ tới quality chưa có tên đó "
              f"sau build: {listed(report.dropped_token)}")
    if "draft" in statuses:
        print("Cảnh báo: build gồm cả bản dịch nháp (draft), chỉ để xem thử.")


def load_build_store(root: Path) -> dict[str, Entry]:
    """Chặn bản nháp ghi đè sau bàn giao trước khi thay gói đang dùng."""
    return load_store(root, final_batches=closed_batch_ids(root.parent / "batches.tsv"))


def _run(include_draft: bool) -> tuple[BuildReport, frozenset[str]]:
    """Đọc dữ liệu vào theo đường dẫn mặc định rồi build; lỗi dữ liệu vào là ValueError/OSError."""
    if not STORE_ROOT.is_dir():
        raise FileNotFoundError(f"không có thư mục bản dịch: {STORE_ROOT}")
    store = load_build_store(STORE_ROOT)
    base = {name: load_json(path) for _, name, path in iter_content_files()}
    if not base:
        raise FileNotFoundError("không tìm thấy dữ liệu game (kiểm tra SUNLESS_DATA_DIR)")
    statuses = frozenset(STATUSES) if include_draft else BUILD_STATUSES
    return build_addon(base, store, OUT_DIR, statuses), statuses


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # console cp1252 khi chuyển hướng đầu ra
    parser = argparse.ArgumentParser(prog="build.py", description="Đóng gói addon zz_VietHoa vào build/addon.")
    parser.add_argument("--include-draft", action="store_true",
                        help="áp cả mục dịch status draft (chỉ để xem thử, không dùng để phát hành)")
    args = parser.parse_args(argv)
    try:
        report, statuses = _run(args.include_draft)
    except (ValueError, OSError, AssertionError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    _print_report(report, statuses)
    return 0


if __name__ == "__main__":
    sys.exit(main())
