"""Kiểm tra bản dịch (`translations/vi`) so với chữ gốc của game và glossary.

Mỗi vấn đề là một `Issue(key, level, code, msg)`; `level` là "error" (chặn build/duyệt) hoặc
"warn" (nên xem lại). `check_entry` kiểm một mục; `check_all` thêm `UNKNOWN_KEY` và các kiểm tra
toàn cục: trùng tên quality sau dịch, quality chung tên gốc mà dịch khác nhau, cùng câu gốc nhưng
dịch khác nhau.

Mọi thông báo chỉ nêu khoá, token, thẻ, thuật ngữ – không chép câu gốc ra đầu ra.

CLI: `python tools/check.py [--batch <file.jsonl>] [--json]`, thoát mã 1 nếu có `error`
hoặc không đọc được dữ liệu vào.

Quy ước: mục có hash cũ (`STALE`) chỉ báo `STALE`; mục có `GIU-NGUYEN` trong `note` được phép
giống hệt câu gốc; chỉ thuật ngữ `approved` được dùng để kiểm, và chỉ trên phần chữ nằm ngoài
token, thẻ, placeholder.
"""
import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Collection, Iterable

from glossary import Term, load_glossary, terms_in
from store import STATUSES, Entry, load_file, load_store
from units import Unit, load_all_units

REPO_DIR = Path(__file__).resolve().parent.parent
STORE_ROOT = REPO_DIR / "translations" / "vi"
GLOSSARY_PATH = REPO_DIR / "glossary" / "thuat-ngu.tsv"

ERROR = "error"
WARN = "warn"

TEASER_MAX = 70
ENGLISH_WORDS = ("the", "and", "you", "your", "of", "to", "with", "is", "are")
ENGLISH_MIN_HITS = 2
KEEP_MARKER = "GIU-NGUYEN"  # dấu trong `note`: giữ nguyên chữ gốc (tên riêng...), bỏ qua UNTRANSLATED
LISTED_KEYS = 6  # số khoá tối đa liệt kê trong một thông báo toàn cục

_TOKEN = re.compile(r"\[(qb|q|d):([^\]]*)\]")
_TAG = re.compile(r"<[^<>]*>")
_PLACEHOLDER = re.compile(r"\{[^{}]*\}")
_ENGLISH = re.compile(r"(?<!\w)(?:" + "|".join(ENGLISH_WORDS) + r")(?!\w)", re.IGNORECASE)
_QUALITY_NAME_KEY = re.compile(r"qualities/root:[^/]+/Name")

DEFAULT_STATUSES = frozenset(STATUSES)


@dataclass
class Issue:
    key: str
    level: str  # "error" | "warn"
    code: str
    msg: str


# ---------------------------------------------------------------- tiện ích so khớp

def _fold(text: str) -> str:
    """NFC rồi casefold: so sánh không phân biệt hoa/thường và dạng dựng sẵn/tổ hợp của dấu tiếng Việt."""
    return unicodedata.normalize("NFC", text).casefold()


def _has_word(text: str, phrase: str) -> bool:
    """`phrase` có trong `text` như một cụm nguyên vẹn (ranh giới từ ở đầu/cuối khi đó là ký tự chữ)."""
    head = r"(?<!\w)" if re.match(r"\w", phrase[0]) else ""
    tail = r"(?!\w)" if re.match(r"\w", phrase[-1]) else ""
    return re.search(head + re.escape(phrase) + tail, text) is not None


def _prose(text: str) -> str:
    """`text` bỏ token `[q|qb|d:…]`, thẻ `<…>` và placeholder `{…}`: chỉ còn phần chữ cần dịch."""
    return _PLACEHOLDER.sub(" ", _TAG.sub(" ", _TOKEN.sub(" ", text)))


def token_counts(text: str, name_map: dict[str, str]) -> Counter:
    """Multiset token `[q|qb|d:…]` theo `(loại, tên)`; tên của `q`/`qb` đi qua `name_map` (tên chưa có trong map giữ nguyên)."""
    found: Counter = Counter()
    for kind, name in _TOKEN.findall(text):
        if kind != "d":
            name = name_map.get(name, name)
        found[(kind, name)] += 1
    return found


def _delta(expected: Counter, actual: Counter, show=str) -> str:
    missing = sorted((expected - actual).elements())
    extra = sorted((actual - expected).elements())
    parts = []
    if missing:
        parts.append("thiếu " + ", ".join(show(item) for item in missing))
    if extra:
        parts.append("thừa " + ", ".join(show(item) for item in extra))
    return "; ".join(parts)


def _show_token(token: tuple[str, str]) -> str:
    return f"[{token[0]}:{token[1]}]"


def listed(keys: Iterable[str]) -> str:
    """Tối đa `LISTED_KEYS` khoá đầu, kèm `… (+N)` nếu còn nữa."""
    keys = list(keys)
    shown = ", ".join(keys[:LISTED_KEYS])
    return shown if len(keys) <= LISTED_KEYS else f"{shown} … (+{len(keys) - LISTED_KEYS})"


# ---------------------------------------------------------------- kiểm từng mục

def _approved(terms: Iterable[Term]) -> list[Term]:
    return [term for term in terms if term.trang_thai == "approved"]


def check_entry(unit: Unit, entry: Entry, terms: list[Term], name_map: dict[str, str]) -> list[Issue]:
    """Kiểm một mục dịch so với `unit` (cùng khoá).

    Mục stale (hash cũ) chỉ báo `STALE`: bản dịch ứng với câu gốc cũ nên so sánh với câu gốc mới
    chẳng có nghĩa. Mục trống hoặc chưa dịch dừng sớm vì các kiểm tra còn lại chỉ lặp lại cùng
    một nguyên nhân. `terms` được lọc lấy thuật ngữ `approved` trước khi dò trong câu gốc.
    """
    return _check_entry(unit, entry, _approved(terms), name_map)


def _check_entry(unit: Unit, entry: Entry, approved: list[Term], name_map: dict[str, str]) -> list[Issue]:
    issues: list[Issue] = []

    def add(level: str, code: str, msg: str) -> None:
        issues.append(Issue(unit.key, level, code, msg))

    src, vi = unit.src, entry.vi
    if entry.hash != unit.hash:
        add(WARN, "STALE", f"hash {entry.hash} khác hash hiện tại {unit.hash}: câu gốc đã đổi, cần soát lại")
        return issues
    if not vi.strip():
        add(ERROR, "EMPTY", "bản dịch trống")
        return issues
    if vi == src and any(ch.isalpha() for ch in _prose(src)) and KEEP_MARKER not in entry.note:
        add(ERROR, "UNTRANSLATED", f"bản dịch giống hệt câu gốc (nếu cố ý giữ nguyên, ghi {KEEP_MARKER} vào note)")
        return issues

    tags_src, tags_vi = Counter(_TAG.findall(src)), Counter(_TAG.findall(vi))
    if tags_src != tags_vi:
        add(ERROR, "TAG_MISMATCH", "thẻ <…> không khớp: " + _delta(tags_src, tags_vi))
    lines_src, lines_vi = src.count("\n"), vi.count("\n")
    if lines_src != lines_vi:
        add(ERROR, "NEWLINE_MISMATCH", f"số \\n khác: gốc {lines_src}, dịch {lines_vi}")
    toks_src, toks_vi = token_counts(src, name_map), token_counts(vi, {})
    if toks_src != toks_vi:
        add(ERROR, "TOKEN_MISMATCH", "token không khớp: " + _delta(toks_src, toks_vi, _show_token))
    holders_src, holders_vi = Counter(_PLACEHOLDER.findall(src)), Counter(_PLACEHOLDER.findall(vi))
    if holders_src != holders_vi:
        add(ERROR, "PLACEHOLDER_MISMATCH", "placeholder {…} không khớp: " + _delta(holders_src, holders_vi))

    folded = _fold(_prose(vi))
    for term in terms_in(_prose(src), approved):
        if term.vi and _fold(term.vi) not in folded:
            add(WARN, "GLOSSARY_MISS", f"thiếu thuật ngữ '{term.vi}' (en: '{term.en}')")
        for banned in term.cam:
            if _has_word(folded, _fold(banned)):
                add(ERROR, "FORBIDDEN_TERM", f"dùng từ cấm '{banned}' (thuật ngữ '{term.en}' → '{term.vi}')")

    english = [m.group(0).lower() for m in _ENGLISH.finditer(_prose(vi))]
    if len(english) >= ENGLISH_MIN_HITS:
        add(WARN, "ENGLISH_LEFTOVER", "còn từ tiếng Anh: " + ", ".join(sorted(set(english))))

    if unit.field == "Teaser":
        length = len(unicodedata.normalize("NFC", vi))
        if length > TEASER_MAX:
            add(WARN, "TEASER_LONG", f"Teaser dài {length} ký tự (tối đa {TEASER_MAX})")
    return issues


# ---------------------------------------------------------------- tên quality

def current_vi(unit: Unit, entry: Entry | None, statuses: Collection[str] = DEFAULT_STATUSES) -> str | None:
    """Bản dịch dùng được của `unit`: hash còn khớp, status thuộc `statuses`, không trống; ngược lại None."""
    if entry is None or entry.hash != unit.hash or entry.status not in statuses or not entry.vi.strip():
        return None
    return entry.vi


def quality_name_units(units: dict[str, Unit]) -> list[Unit]:
    """Mục tên của từng quality (`qualities/root:<Id>/Name`), theo thứ tự của `units`."""
    return [unit for key, unit in units.items() if _QUALITY_NAME_KEY.fullmatch(key)]


def shared_name_groups(units: dict[str, Unit]) -> list[list[Unit]]:
    """Nhóm quality chung một tên gốc (dữ liệu game có thật): chỉ nhóm từ hai thành viên.

    Thành viên xếp theo khoá, nhóm xếp theo khoá nhỏ nhất. Token `[q:Tên]` chỉ có tên nên không phân
    biệt được thành viên trong nhóm: cả `check` (`AMBIGUOUS_QUALITY_NAME`) lẫn `build` (đổi tên cả nhóm
    hoặc không đổi) đều dựa vào đây để cùng hiểu một nhóm là gì.
    """
    groups: dict[str, list[Unit]] = defaultdict(list)
    for unit in quality_name_units(units):
        groups[unit.src].append(unit)
    shared = [sorted(members, key=lambda u: u.key) for members in groups.values() if len(members) > 1]
    return sorted(shared, key=lambda members: members[0].key)


def group_translations(members: Iterable[Unit], store: dict[str, Entry],
                       statuses: Collection[str] = DEFAULT_STATUSES) -> set[str | None]:
    """Tập bản dịch dùng được (`current_vi`) của các thành viên một nhóm; `None` là thành viên chưa có.

    Nhóm đổi tên được khi tập này đúng một chuỗi; từ hai phần tử trở lên (kể cả `None`) là mơ hồ.
    """
    return {current_vi(unit, store.get(unit.key), statuses) for unit in members}


def quality_name_map(units: dict[str, Unit], store: dict[str, Entry],
                     statuses: frozenset[str] = DEFAULT_STATUSES) -> dict[str, str]:
    """Tên quality Anh → Việt, từ các mục `qualities/root:<Id>/Name` có hash khớp và status thuộc `statuses`.

    Vài quality gốc có chung một tên Anh (có thật trong dữ liệu game). Khi `check_all` không báo
    `AMBIGUOUS_QUALITY_NAME`, mọi quality trong nhóm đó cùng một bản dịch (hoặc đều chưa dịch)
    nên tên Anh ứng với đúng một tên Việt; nếu không, map giữ bản dịch của quality đứng trước.
    """
    names: dict[str, str] = {}
    for unit in quality_name_units(units):
        vi = current_vi(unit, store.get(unit.key), statuses)
        if vi is not None:
            names.setdefault(unit.src, vi)
    return names


# ---------------------------------------------------------------- kiểm tra toàn cục

def _in_scope(keys: Iterable[str], only: Collection[str] | None) -> list[str]:
    return [key for key in keys if only is None or key in only]


def _duplicate_quality_names(units: dict[str, Unit], store: dict[str, Entry],
                             only: Collection[str] | None) -> list[Issue]:
    """Quality trùng tên sau dịch (game dùng `SingleOrDefault`). Quality chưa dịch giữ tên Anh.

    Nhóm trùng mà mọi thành viên vốn cùng tên gốc là lỗi của dữ liệu gốc chứ không do bản dịch
    gây ra nên bỏ qua ở đây; việc dịch chúng khác nhau do `AMBIGUOUS_QUALITY_NAME` bắt.
    """
    groups: dict[str, list[Unit]] = defaultdict(list)
    for unit in quality_name_units(units):
        vi = current_vi(unit, store.get(unit.key))
        groups[unit.src if vi is None else vi].append(unit)
    issues = []
    for name, members in sorted(groups.items(), key=lambda item: min(u.key for u in item[1])):
        if len(members) < 2 or len({u.src for u in members}) == 1:
            continue
        keys = sorted(u.key for u in members)
        scope = _in_scope(keys, only)
        if scope:
            issues.append(Issue(scope[0], ERROR, "DUP_QUALITY_NAME",
                                f"{len(keys)} quality cùng tên '{name}' sau khi dịch: {listed(keys)}"))
    return issues


def _ambiguous_quality_names(units: dict[str, Unit], store: dict[str, Entry],
                             only: Collection[str] | None) -> list[Issue]:
    """Quality chung một tên Anh phải cùng một tên Việt, hoặc không quality nào được dịch.

    Token `[q:Tên]` chỉ có tên nên không phân biệt được các quality đó; bản dịch khác nhau (hoặc
    chỉ một phần được dịch, kể cả bản dịch stale hay trống coi như chưa dịch) làm `name_map` mơ hồ.
    """
    issues = []
    for members in shared_name_groups(units):
        if len(group_translations(members, store)) < 2:
            continue
        keys = [u.key for u in members]
        scope = _in_scope(keys, only)
        if scope:
            issues.append(Issue(scope[0], ERROR, "AMBIGUOUS_QUALITY_NAME",
                                f"{len(keys)} quality cùng tên gốc phải cùng một bản dịch hoặc đều chưa dịch: "
                                f"{listed(keys)}"))
    return issues


def _inconsistent_tm(units: dict[str, Unit], store: dict[str, Entry], only: Collection[str] | None) -> list[Issue]:
    """Cùng câu gốc mà có nhiều bản dịch khác nhau (chỉ tính mục còn khớp hash và không trống)."""
    groups: dict[str, dict[str, list[str]]] = defaultdict(dict)
    for key, entry in store.items():
        unit = units.get(key)
        if unit is not None and current_vi(unit, entry) is not None:
            groups[unit.src].setdefault(entry.vi, []).append(key)
    issues = []
    for variants in sorted((v for v in groups.values() if len(v) > 1),
                           key=lambda v: min(k for keys in v.values() for k in keys)):
        keys = sorted(k for ks in variants.values() for k in ks)
        scope = _in_scope(keys, only)
        if scope:
            issues.append(Issue(scope[0], WARN, "INCONSISTENT_TM",
                                f"cùng câu gốc nhưng có {len(variants)} bản dịch khác nhau ở: {listed(keys)}"))
    return issues


def check_all(units: dict[str, Unit], store: dict[str, Entry], terms: list[Term],
              only: Collection[str] | None = None) -> list[Issue]:
    """Kiểm mọi mục trong `store` (theo thứ tự khoá), rồi các kiểm tra toàn cục.

    `only` (tập khoá) giới hạn *kết quả* ở các mục đó; `name_map` và kiểm tra toàn cục vẫn tính trên
    toàn bộ `store`, và một vấn đề toàn cục chỉ được báo nếu nhóm của nó có khoá thuộc `only`
    (gắn vào khoá đầu tiên của nhóm nằm trong `only`).
    """
    name_map = quality_name_map(units, store)
    approved = _approved(terms)
    issues: list[Issue] = []
    for key in sorted(_in_scope(store, only)):
        unit = units.get(key)
        if unit is None:
            issues.append(Issue(key, ERROR, "UNKNOWN_KEY", "khoá không có trong dữ liệu game"))
        else:
            issues.extend(_check_entry(unit, store[key], approved, name_map))
    issues.extend(_duplicate_quality_names(units, store, only))
    issues.extend(_ambiguous_quality_names(units, store, only))
    issues.extend(_inconsistent_tm(units, store, only))
    return issues


# ---------------------------------------------------------------- CLI

def _run(batch: Path | None) -> list[Issue]:
    """Đọc dữ liệu vào theo đường dẫn mặc định rồi kiểm; lỗi dữ liệu vào là ValueError/OSError."""
    if not STORE_ROOT.is_dir():
        raise FileNotFoundError(f"không có thư mục bản dịch: {STORE_ROOT}")
    if batch is not None and not batch.is_file():
        raise FileNotFoundError(f"không có file batch: {batch}")
    terms = load_glossary(GLOSSARY_PATH)
    store = load_store(STORE_ROOT)
    only = None
    if batch is not None:
        batch_entries = load_file(batch)
        store = {**store, **batch_entries}  # nếu batch nằm trong store thì khoá trùng ghi đè bằng chính nó
        only = frozenset(batch_entries)
    units = load_all_units()
    if not units:
        raise FileNotFoundError("không tìm thấy dữ liệu game (kiểm tra SUNLESS_DATA_DIR)")
    return check_all(units, store, terms, only)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # console cp1252 khi chuyển hướng đầu ra
    parser = argparse.ArgumentParser(prog="check.py", description="Kiểm tra bản dịch trong translations/vi.")
    parser.add_argument("--batch", type=Path, metavar="FILE.jsonl",
                        help="chỉ báo các mục của file này (kiểm tra toàn cục vẫn tính trên cả kho dịch)")
    parser.add_argument("--json", action="store_true", help="in danh sách vấn đề dạng JSON")
    args = parser.parse_args(argv)
    try:
        issues = _run(args.batch)
    except (ValueError, OSError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    errors = sum(issue.level == ERROR for issue in issues)
    if args.json:
        print(json.dumps([asdict(issue) for issue in issues], ensure_ascii=False, indent=2))
    else:
        for issue in issues:
            print(f"{issue.level:<5} {issue.code} {issue.key}: {issue.msg}")
        print(f"Tổng: {errors} lỗi, {len(issues) - errors} cảnh báo")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
