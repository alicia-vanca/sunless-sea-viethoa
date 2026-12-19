"""Gom ứng viên thuật ngữ từ chữ gốc của game, làm đầu vào cho việc soạn glossary.

Sinh `work/terms/candidates.tsv` (không đưa vào repo) gồm các cột `en freq nguon vi_du`, sắp theo
`freq` giảm dần. Nguồn ứng viên (`nguon`):

- `quality`, `area`, `persona`, `exchange`: tên quality hiện thấy (`Visible`), area, persona và shop
  trong exchanges (bỏ tên rỗng hoặc bắt đầu `_`); `freq` là số lần tên đó xuất hiện nguyên cụm
  (theo từ, phân biệt hoa thường) trong chữ gốc của mọi mục dịch, kể cả chính mục `Name` của nó;
- `tu-z`: từ cố ý viết lệch khớp `\\b[Zz](ee|ail|ub)\\w*` (`zee`, `zailor`, `zubmarine`…), gộp không
  phân biệt hoa thường và gộp dạng số nhiều `-s` vào số ít, trong mọi mục dịch;
- `gach-noi`: từ ghép gạch nối viết hoa không đứng đầu câu (`Snuffer-mask`), `freq >= 3`, trong mọi
  mục dịch;
- `ten-rieng`: cụm 1–4 từ viết hoa liên tiếp không đứng đầu câu trong `Description`/`Teaser`/`Name`
  của events, `freq >= 5`. Bỏ từ viết hoa toàn bộ, chữ cái đơn, `I'm`…; `'s` cuối cụm được gộp vào tên.

Một `en` chỉ thành một ứng viên (không phân biệt hoa thường); khi trùng, nguồn đứng trước trong
`NGUON` thắng. `vi_du` là khoá của một mục dịch chứa ứng viên đó.
"""
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from common import iter_content_files, load_json
from units import Unit, iter_units, merge_units

REPO_DIR = Path(__file__).resolve().parent.parent
OUT_PATH = REPO_DIR / "work" / "terms" / "candidates.tsv"
COLUMNS = ("en", "freq", "nguon", "vi_du")

# Thứ tự ưu tiên khi cùng một `en` đến từ nhiều nguồn.
NGUON = ("tu-z", "quality", "area", "persona", "exchange", "gach-noi", "ten-rieng")

MIN_FREQ_PHRASE = 5
MIN_FREQ_HYPHEN = 3
MAX_PHRASE_WORDS = 4
PHRASE_FIELDS = {"Description", "Teaser", "Name"}  # trong events.json

_TAG = re.compile(r"</?[A-Za-z][^>]*>")
_TOKEN_MARKUP = re.compile(r"\[[A-Za-z]{1,4}:[^\]]*\]|\{[^}]*\}")  # [q:Tên], {x}: giá trị chèn lúc chạy
_HOLE = "\x00"  # chỗ của token chèn: không phải chữ, không phải dấu kết câu
_SPACES = re.compile(r"[ \t]+")
_WORD = re.compile(r"[^\W\d_](?:\w|['’-](?=\w))*")
_Z_WORD = re.compile(r"\b[Zz](?:ee|ail|ub)\w*")
_POSSESSIVE = re.compile(r"['’]s$")
_OPENERS = " \t\r\n\"'“”‘’()[]*_"
_DASHES = "-—–"
_QUOTES = "\"'“”‘’"


@dataclass(frozen=True)
class Candidate:
    en: str
    freq: int
    nguon: str
    vi_du: str


# ------------------------------------------------------------------ quét chữ

def _clean(src: str) -> str:
    """Bỏ thẻ `<i>…`, thay token chèn (`[q:Tên]`, `{x}`) bằng `_HOLE`."""
    return _TOKEN_MARKUP.sub(_HOLE, _TAG.sub("", src))


def _sentence_initial(text: str, start: int) -> bool:
    """Từ bắt đầu ở `start` đứng đầu câu: đầu chuỗi, sau dấu kết câu, dấu hai chấm (nhãn lời thoại
    `DOCTOR: …`) hoặc xuống dòng, hay mở câu thoại sau dấu phẩy/gạch (`said, "Come…`)."""
    head = text[:start].rstrip(_OPENERS)
    if not head.strip(_DASHES):
        return True
    gap = text[len(head):start]
    if head[-1] in ".!?…:" or "\n" in gap:
        return True
    return head[-1] in ",;" + _DASHES and any(q in gap for q in _QUOTES)


def _is_capitalised(word: str) -> bool:
    """Chữ hoa đầu, dài từ 2 ký tự, không phải CHỮ HOA TOÀN BỘ và không phải `I'm`, `I'll`…"""
    if len(word) < 2 or not word[0].isupper() or word.isupper():
        return False
    return not word.startswith(("I'", "I’"))


def _scan(text: str):
    """Sinh các từ chữ hoa liên tiếp: `(từ, đầu_câu, liền_trước)` theo thứ tự trong `text`.

    `liền_trước` cho biết từ trước đó cũng viết hoa và chỉ cách bằng khoảng trắng (không xuống dòng).
    """
    previous_end = None  # vị trí cuối của từ viết hoa liền trước, None nếu từ trước không viết hoa
    for match in _WORD.finditer(text):
        word, start = match.group(), match.start()
        if not _is_capitalised(word):
            previous_end = None
            continue
        joined = previous_end is not None and _SPACES.fullmatch(text, previous_end, start) is not None
        yield word, _sentence_initial(text, start), joined
        previous_end = match.end()


def _runs(text: str):
    """Sinh `(các từ, đầu_câu)` cho mỗi chuỗi từ viết hoa liên tiếp; `đầu_câu` xét theo từ đầu chuỗi."""
    run: list[str] = []
    initial = False
    for word, word_initial, joined in _scan(text):
        if joined:
            run.append(word)
            continue
        if run:
            yield run, initial
        run, initial = [word], word_initial
    if run:
        yield run, initial


# ------------------------------------------------------------------ tên có sẵn trong dữ liệu

_NAME_FILE = {"quality": "qualities.json", "area": "areas.json", "persona": "personas.json",
              "exchange": "exchanges.json"}


def _names(data: dict[str, list]) -> Iterable[tuple[str, str]]:
    """Sinh `(nguon, tên)` từ quality hiện thấy, area, persona và shop trong exchanges."""
    for obj in data.get("qualities.json", ()):
        if obj.get("Visible"):
            yield "quality", obj.get("Name")
    for obj in data.get("areas.json", ()):
        yield "area", obj.get("Name")
    for obj in data.get("personas.json", ()):
        yield "persona", obj.get("Name")
    for exchange in data.get("exchanges.json", ()):
        for shop in exchange.get("Shops") or ():
            yield "exchange", shop.get("Name")


def _count_names(names: Iterable[str], units: list[Unit]) -> Counter:
    """Số lần mỗi tên xuất hiện nguyên cụm (theo từ, phân biệt hoa thường) trong chữ gốc của `units`."""
    trie: dict = {}
    for name in names:
        node = trie
        for token in re.findall(r"\w+", name):
            node = node.setdefault(token, {})
        if node is not trie:
            node.setdefault(None, []).append(name)
    counts: Counter = Counter()
    for unit in units:
        tokens = re.findall(r"\w+", unit.src)
        for i in range(len(tokens)):
            node = trie
            for j in range(i, len(tokens)):
                node = node.get(tokens[j])
                if node is None:
                    break
                for name in node.get(None, ()):
                    counts[name] += 1
    return counts


def _named_candidates(units: list[Unit], data: dict[str, list]) -> list[Candidate]:
    found: dict[str, str] = {}  # tên -> nguon đầu tiên
    for nguon, name in _names(data):
        if isinstance(name, str) and name.strip() and not name.startswith("_"):
            found.setdefault(name, nguon)
    key_of: dict[tuple[str, str], str] = {}  # (file, tên) -> khoá của mục `Name`
    for unit in units:
        if unit.field == "Name":
            key_of.setdefault((unit.file, unit.src), unit.key)
    counts = _count_names(found, units)
    return [Candidate(name, counts[name], nguon, key_of.get((_NAME_FILE[nguon], name), ""))
            for name, nguon in found.items()]


# ------------------------------------------------------------------ từ viết lệch `z`

def _z_candidates(units: list[Unit]) -> list[Candidate]:
    forms: dict[str, Counter] = {}
    first_key: dict[str, str] = {}
    for unit in units:
        for word in _Z_WORD.findall(unit.src):
            group = word.lower()
            forms.setdefault(group, Counter())[word] += 1
            first_key.setdefault(group, unit.key)
    totals = {group: sum(counter.values()) for group, counter in forms.items()}
    for group in sorted(forms, key=len, reverse=True):  # gộp số nhiều `-s` vào số ít
        single = group[:-1]
        if group.endswith("s") and single in forms:
            totals[single] += totals.pop(group)
            first_key.setdefault(single, first_key[group])
            del forms[group]
    def shown(counter: Counter) -> str:  # dạng hay gặp nhất, đồng hạng thì ưu tiên chữ thường
        return min(counter, key=lambda form: (-counter[form], form != form.lower(), form))

    return [Candidate(shown(counter), totals[group], "tu-z", first_key[group]) for group, counter in forms.items()]


# ------------------------------------------------------------------ cụm viết hoa, từ ghép gạch nối

def _phrase_candidates(units: list[Unit]) -> list[Candidate]:
    """`ten-rieng` (cụm viết hoa trong events) và `gach-noi` (từ ghép gạch nối viết hoa, ở bất cứ đâu)."""
    phrases: Counter = Counter()
    hyphens: Counter = Counter()
    first_key: dict[tuple[str, str], str] = {}
    for unit in units:
        in_events = unit.file == "events.json" and unit.field in PHRASE_FIELDS
        for words, initial in _runs(_clean(unit.src)):
            if initial:
                continue
            for word in words:
                word = _POSSESSIVE.sub("", word)
                if "-" in word:
                    hyphens[word] += 1
                    first_key.setdefault(("gach-noi", word), unit.key)
            phrase = " ".join(words[:-1] + [_POSSESSIVE.sub("", words[-1])])
            single_z = len(words) == 1 and _Z_WORD.fullmatch(phrase)  # đã thuộc nhóm `tu-z`
            if in_events and len(words) <= MAX_PHRASE_WORDS and not single_z:
                phrases[phrase] += 1
                first_key.setdefault(("ten-rieng", phrase), unit.key)
    result = [Candidate(w, n, "gach-noi", first_key[("gach-noi", w)])
              for w, n in hyphens.items() if n >= MIN_FREQ_HYPHEN]
    result += [Candidate(p, n, "ten-rieng", first_key[("ten-rieng", p)])
               for p, n in phrases.items() if n >= MIN_FREQ_PHRASE]
    return result


# ------------------------------------------------------------------ giao diện chính

def collect_candidates(units: list[Unit], data: dict[str, list]) -> list[Candidate]:
    """Gom ứng viên thuật ngữ, sắp theo `freq` giảm dần (đồng hạng: theo `NGUON` rồi theo `en`).

    `units`: các mục dịch đã trích (`iter_units`/`merge_units`); `data`: JSON đã đọc của các file nội dung,
    khoá là tên file như `iter_content_files` trả (`"qualities.json"`, `"areas.json"`, `"personas.json"`,
    `"exchanges.json"`); khoá vắng thì bỏ qua nguồn đó. Cụm viết hoa chỉ xét `Description`/`Teaser`/`Name`
    của `events.json`; từ `z` và từ ghép gạch nối xét mọi mục dịch.
    """
    units = list(units)
    pool = (_named_candidates(units, data) + _z_candidates(units) + _phrase_candidates(units))
    pool.sort(key=lambda c: NGUON.index(c.nguon))  # ổn định: nguồn ưu tiên đứng trước
    unique: dict[str, Candidate] = {}
    for candidate in pool:
        unique.setdefault(candidate.en.lower(), candidate)
    return sorted(unique.values(), key=lambda c: (-c.freq, NGUON.index(c.nguon), c.en))


def _cell(text: str) -> str:
    return " ".join(str(text).split())


def write_candidates(candidates: list[Candidate], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\t".join(COLUMNS) + "\n")
        for c in candidates:
            fh.write("\t".join((_cell(c.en), str(c.freq), c.nguon, _cell(c.vi_du))) + "\n")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    data = {name: load_json(path) for _, name, path in iter_content_files()}
    if not data:
        print("Không tìm thấy dữ liệu game (kiểm tra SUNLESS_DATA_DIR).", file=sys.stderr)
        return 1
    units = list(merge_units(iter_units(name, rows) for name, rows in data.items()).values())
    candidates = collect_candidates(units, data)
    write_candidates(candidates, OUT_PATH)
    print(f"{len(candidates)} ứng viên -> {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
