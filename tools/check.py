"""Kiểm tra bản dịch (`translations/vi`) so với chữ gốc của game và glossary.

Mỗi vấn đề là một `Issue(key, level, code, msg)`; `level` là "error" (chặn build/duyệt) hoặc
"warn" (nên xem lại). `check_entry` kiểm một mục; `check_all` thêm `UNKNOWN_KEY` và các kiểm tra
toàn cục: trùng tên quality sau dịch (`DUP_QUALITY_NAME`), quality dịch thành tên gốc của quality
khác (`QUALITY_NAME_COLLISION`), quality chung tên gốc mà dịch khác nhau, cùng câu gốc nhưng dịch
khác nhau. Kiểm từng mục còn có `PLAYER_INIT_RENAME` (đổi tên persona dùng để khởi tạo nhân vật
hoặc dùng tên dành riêng đó cho persona khác),
`BAD_QUALITY_NAME` (tên quality chứa `[`/`]` hoặc thừa khoảng trắng
đầu/cuối), `LEVEL_FORMAT` (`LevelDescriptionText`/`ChangeDescriptionText` phải giữ dạng `N|chữ~N|chữ…`)
và cảnh báo `TOKEN_NOT_BUILDABLE` (token trỏ tới tên quality chưa reviewed/final, `build` sẽ bỏ mục).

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
from typing import Collection, Iterable, Mapping

from batches import load_batch_context
from glossary import Term, load_glossary, terms_in
from runtime_names import retains_runtime_name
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
# Chỉ nhắc người rà ở các cụm có nguy cơ rút cụt "may mắn".
# "gặp may", "lấy làm may", "đem may áo" và "trong cái rủi có cái may" đều hợp lệ.
_CLIPPED_LUCK = re.compile(
    r"\b(?:(?:đem|mang)(?:\s+lại)?\s+may\b(?=\s*(?:đến\b|tới\b|cho\b|[.,!?…:;]|$))"
    r"|(?:chút|kém|số)\s+may\b(?!\s+(?:mắn|rủi)\b))"
)
_QUALITY_NAME_KEY = re.compile(r"qualities/root:[^/]+/Name")
_ROOT_PERSONA_NAME_KEY = re.compile(r"personas/root:[^/]+/Name(?:~[0-9]+)?")
LEVEL_FIELDS = frozenset({"LevelDescriptionText", "ChangeDescriptionText"})  # dạng `N|chữ~N|chữ…`
_LEVEL_NUMBER = re.compile(r"\d+")

DEFAULT_STATUSES = frozenset(STATUSES)
BUILD_STATUSES = frozenset({"reviewed", "final"})  # status mà `build` áp mặc định (draft chỉ để xem thử)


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


def _level_segments(text: str) -> list[tuple[str, str]] | None:
    """Tách `N|chữ~N|chữ…` thành `[(N, chữ)]`; None nếu có đoạn không có `|` hoặc `N` không toàn chữ số."""
    segments = []
    for part in text.split("~"):
        number, bar, body = part.partition("|")
        if not bar or not _LEVEL_NUMBER.fullmatch(number):
            return None
        segments.append((number, body))
    return segments


def _level_format_problem(src: str, vi: str) -> str | None:
    """Lý do `vi` không giữ cấu trúc `N|chữ~N|chữ…` của `src`, hoặc None nếu ổn (hoặc `src` không có cấu trúc)."""
    expected = _level_segments(src)
    if expected is None:
        return None
    actual = _level_segments(vi)
    if actual is None:
        return "không đúng dạng N|chữ~N|chữ (mỗi đoạn là số, dấu |, rồi chữ; các đoạn cách nhau bằng ~)"
    numbers_src, numbers_vi = [n for n, _ in expected], [n for n, _ in actual]
    if numbers_src != numbers_vi:
        return f"dãy số cấp khác câu gốc: gốc {'~'.join(numbers_src)}, dịch {'~'.join(numbers_vi)}"
    blank = [n for (n, body_src), (_, body_vi) in zip(expected, actual) if body_src.strip() and not body_vi.strip()]
    if blank:
        return "đoạn trống ở cấp " + ", ".join(blank)
    return None


def listed(keys: Iterable[str]) -> str:
    """Tối đa `LISTED_KEYS` khoá đầu, kèm `… (+N)` nếu còn nữa."""
    keys = list(keys)
    shown = ", ".join(keys[:LISTED_KEYS])
    return shown if len(keys) <= LISTED_KEYS else f"{shown} … (+{len(keys) - LISTED_KEYS})"


# ---------------------------------------------------------------- kiểm từng mục

def _approved(terms: Iterable[Term]) -> list[Term]:
    return [term for term in terms if term.trang_thai == "approved"]


def player_init_name_problem(unit: Unit, vi: str) -> str | None:
    """Kiểm tên persona mà game tra theo InitialPersona trong config.json."""
    if vi == unit.src or not _ROOT_PERSONA_NAME_KEY.fullmatch(unit.key):
        return None
    if unit.src == "PlayerInit":
        return "phải giữ nguyên tên PlayerInit vì InitialPersona trong config.json dùng tên này để tạo nhân vật"
    if vi == "PlayerInit":
        return "PlayerInit là tên dành riêng cho persona mà InitialPersona trong config.json dùng để tạo nhân vật"
    return None


def check_entry(unit: Unit, entry: Entry, terms: list[Term], name_map: dict[str, str],
                draft_names: Mapping[str, list[str]] | None = None) -> list[Issue]:
    """Kiểm một mục dịch so với `unit` (cùng khoá).

    Mục stale (hash cũ) chỉ báo `STALE`: bản dịch ứng với câu gốc cũ nên so sánh với câu gốc mới
    chẳng có nghĩa. Mục trống hoặc chưa dịch dừng sớm vì các kiểm tra còn lại chỉ lặp lại cùng
    một nguyên nhân. `terms` được lọc lấy thuật ngữ `approved` trước khi dò trong câu gốc.
    `draft_names` (tên quality dịch → khoá Name) là các tên quality đã dịch nhưng chưa đủ status để
    build (xem `_unbuildable_names`); None coi như không có.
    """
    return _check_entry(unit, entry, _approved(terms), name_map, draft_names or {})


def _check_entry(unit: Unit, entry: Entry, approved: list[Term], name_map: dict[str, str],
                 draft_names: Mapping[str, list[str]]) -> list[Issue]:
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
    problem = player_init_name_problem(unit, vi)
    if problem:
        add(ERROR, "PLAYER_INIT_RENAME", problem)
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
    if unit.field in LEVEL_FIELDS:
        problem = _level_format_problem(src, vi)
        if problem:
            add(ERROR, "LEVEL_FORMAT", problem)
    if _QUALITY_NAME_KEY.fullmatch(unit.key) and (re.search(r"[\[\]]", vi) or vi != vi.strip()):
        add(ERROR, "BAD_QUALITY_NAME",
            "tên quality không được chứa '[' hoặc ']' và không được có khoảng trắng ở đầu/cuối "
            "(token [q:Tên] không tra được tên đó)")
    pending = sorted(token for token in token_counts(vi, {}) if token[0] != "d" and token[1] in draft_names)
    if pending:
        add(WARN, "TOKEN_NOT_BUILDABLE",
            "build sẽ bỏ qua mục này vì token trỏ tới tên quality chưa reviewed/final: "
            + ", ".join(f"{_show_token(token)} (duyệt {listed(draft_names[token[1]])})" for token in pending))

    folded = _fold(_prose(vi))
    if _CLIPPED_LUCK.search(folded):
        add(WARN, "CLIPPED_LUCK", "đọc lại cụm có “may” theo ngữ cảnh, cân nhắc “vận may”, “điềm lành” hoặc “may mắn”")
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


def _quality_rename(unit: Unit, entry: Entry | None, statuses: Collection[str] = DEFAULT_STATUSES) -> str | None:
    """Tên dịch có thể dùng làm định danh quality trong JSON của addon."""
    if retains_runtime_name(unit):
        return None
    return current_vi(unit, entry, statuses)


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
    return {_quality_rename(unit, store.get(unit.key), statuses) for unit in members}


def quality_name_map(units: dict[str, Unit], store: dict[str, Entry],
                     statuses: frozenset[str] = DEFAULT_STATUSES) -> dict[str, str]:
    """Tên quality Anh → Việt, từ các mục `qualities/root:<Id>/Name` có hash khớp và status thuộc `statuses`.

    Vài quality gốc có chung một tên Anh (có thật trong dữ liệu game). Khi `check_all` không báo
    `AMBIGUOUS_QUALITY_NAME`, mọi quality trong nhóm đó cùng một bản dịch (hoặc đều chưa dịch)
    nên tên Anh ứng với đúng một tên Việt; nếu không, map giữ bản dịch của quality đứng trước.
    """
    names: dict[str, str] = {}
    for unit in quality_name_units(units):
        vi = _quality_rename(unit, store.get(unit.key), statuses)
        if vi is not None:
            names.setdefault(unit.src, vi)
    # Không viết lại tham chiếu nếu một thành viên cùng tên phải giữ tên gốc.
    for unit in quality_name_units(units):
        if retains_runtime_name(unit):
            names.pop(unit.src, None)
    return names


def _unbuildable_names(units: dict[str, Unit], store: dict[str, Entry]) -> dict[str, list[str]]:
    """Tên quality đã dịch (mọi status) mà sau build chưa là tên của quality nào: `{tên dịch: [khoá Name]}`.

    Nguyên nhân là Name chưa reviewed/final nên `build` chưa đổi tên; câu dịch dùng `[q:<tên đó>]` sẽ
    bị loại (`dropped_token`) cho tới khi quality được duyệt.
    """
    built = quality_name_map(units, store, BUILD_STATUSES)
    after_build = {built.get(unit.src, unit.src) for unit in quality_name_units(units)}
    pending: dict[str, list[str]] = {}
    for unit in quality_name_units(units):
        vi = _quality_rename(unit, store.get(unit.key))
        if vi is not None and vi not in after_build:
            pending.setdefault(vi, []).append(unit.key)
    return pending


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
        vi = _quality_rename(unit, store.get(unit.key))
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


def _quality_name_collisions(units: dict[str, Unit], store: dict[str, Entry],
                             only: Collection[str] | None) -> list[Issue]:
    """Quality dịch thành đúng tên gốc của một quality *khác* (mọi status, hash còn khớp).

    Token `[q:Tên]` chỉ có tên: khi A đổi thành tên gốc của B, `[q:Tên]` trong bản dịch hay trong
    logic có thể hiểu thành A hoặc B tuỳ lúc build đã đổi tên B chưa. Quality đã chung tên gốc với
    nhau (dữ liệu game có thật) không tính là va nhau.
    """
    by_src: dict[str, list[Unit]] = defaultdict(list)
    translated: dict[str, list[Unit]] = defaultdict(list)
    for unit in quality_name_units(units):
        by_src[unit.src].append(unit)
        vi = _quality_rename(unit, store.get(unit.key))
        if vi is not None and vi != unit.src:
            translated[vi].append(unit)
    issues = []
    for name, sources in sorted(translated.items(), key=lambda item: min(u.key for u in item[1])):
        victims = by_src.get(name, [])
        if not victims:
            continue
        keys = sorted(u.key for u in sources + victims)
        scope = _in_scope(keys, only)
        if scope:
            issues.append(Issue(scope[0], ERROR, "QUALITY_NAME_COLLISION",
                                f"dịch thành '{name}' trùng tên gốc của quality khác: "
                                f"{listed(sorted(u.key for u in victims))} (dịch ở {listed(sorted(u.key for u in sources))})"))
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
    draft_names = _unbuildable_names(units, store)
    approved = _approved(terms)
    issues: list[Issue] = []
    for key in sorted(_in_scope(store, only)):
        unit = units.get(key)
        if unit is None:
            issues.append(Issue(key, ERROR, "UNKNOWN_KEY", "khoá không có trong dữ liệu game"))
        else:
            issues.extend(_check_entry(unit, store[key], approved, name_map, draft_names))
    issues.extend(_duplicate_quality_names(units, store, only))
    issues.extend(_quality_name_collisions(units, store, only))
    issues.extend(_ambiguous_quality_names(units, store, only))
    issues.extend(_inconsistent_tm(units, store, only))
    return issues


# ---------------------------------------------------------------- CLI

def _run(batch: Path | None, *, closed_context: bool = False) -> list[Issue]:
    """Đọc dữ liệu vào theo đường dẫn mặc định rồi kiểm; lỗi dữ liệu vào là ValueError/OSError."""
    if not STORE_ROOT.is_dir():
        raise FileNotFoundError(f"không có thư mục bản dịch: {STORE_ROOT}")
    if batch is not None and not batch.is_file():
        raise FileNotFoundError(f"không có file batch: {batch}")
    if closed_context and batch is None:
        raise ValueError("--closed-context cần --batch để không thu hẹp kiểm tra toàn kho")
    terms = load_glossary(GLOSSARY_PATH)
    store = load_batch_context(STORE_ROOT, batch) if closed_context else load_store(STORE_ROOT)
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
    parser.add_argument("--closed-context", action="store_true",
                        help="khi kiểm một lô, loại nháp của các lô khác trong bảng tiến độ")
    parser.add_argument("--json", action="store_true", help="in danh sách vấn đề dạng JSON")
    args = parser.parse_args(argv)
    try:
        issues = _run(args.batch, closed_context=args.closed_context)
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
