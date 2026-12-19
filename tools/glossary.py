"""Đọc glossary (`glossary/thuat-ngu.tsv`) và tìm thuật ngữ trong một câu chữ gốc."""
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

COLUMNS = ("en", "vi", "loai", "ghi_chu", "trang_thai", "cam")
MIN_COLUMNS = 5  # cột `cam` cuối có thể vắng nếu trình soạn thảo cắt tab thừa ở cuối dòng


@dataclass(frozen=True)
class Term:
    en: str
    vi: str
    loai: str
    ghi_chu: str
    trang_thai: str
    cam: tuple[str, ...]


def load_glossary(path: Path) -> list[Term]:
    """Đọc TSV UTF-8 (chấp nhận BOM, CRLF, dòng trống); `cam` tách bằng `|`."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path}: không phải UTF-8 ({exc.reason})") from exc
    lines = text.split("\n")
    header = tuple(cell.strip() for cell in lines[0].split("\t"))
    if header != COLUMNS:
        raise ValueError(f"{path}:1: dòng tiêu đề phải là {' '.join(COLUMNS)} (cách nhau bằng tab)")
    terms = []
    for line_no, raw in enumerate(lines[1:], 2):
        if not raw.strip():
            continue
        cells = [cell.strip() for cell in raw.split("\t")]
        if not MIN_COLUMNS <= len(cells) <= len(COLUMNS):
            raise ValueError(f"{path}:{line_no}: cần {MIN_COLUMNS}–{len(COLUMNS)} cột, có {len(cells)}")
        cells += [""] * (len(COLUMNS) - len(cells))
        en, vi, loai, ghi_chu, trang_thai, cam = cells
        if not en:
            raise ValueError(f"{path}:{line_no}: thiếu cột en")
        terms.append(Term(en, vi, loai, ghi_chu, trang_thai,
                          tuple(piece.strip() for piece in cam.split("|") if piece.strip())))
    return terms


def _squash(text: str) -> str:
    """Mỗi chuỗi khoảng trắng (kể cả xuống dòng) thành một dấu cách."""
    return " ".join(text.split())


@lru_cache(maxsize=None)
def _matcher(en: str) -> tuple[str, re.Pattern]:
    """`(en viết thường, regex)`: regex khớp nguyên cụm `en`, không phân biệt hoa thường; khoảng trắng
    giữa các từ của cụm khớp mọi chuỗi khoảng trắng (cụm bị ngắt dòng vẫn khớp). Chỉ đòi ranh giới từ
    ở đầu/cuối cụm khi ký tự đó là ký tự chữ; cuối cụm chữ còn nhận thêm `s` (số nhiều) hoặc `'s`/`’s`
    (sở hữu): `Snuffer` khớp `Snuffers`, `Snuffer's`."""
    en = en.strip()
    head = r"(?<!\w)" if re.match(r"\w", en[0]) else ""
    tail = r"(?:['’]?s)?(?!\w)" if re.match(r"\w", en[-1]) else ""
    body = r"\s+".join(re.escape(word) for word in en.split())
    return _squash(en).lower(), re.compile(head + body + tail, re.IGNORECASE)


def terms_in(src: str, terms: list[Term]) -> list[Term]:
    """Các thuật ngữ có trong `src`, mỗi thuật ngữ một lần, theo thứ tự xuất hiện đầu tiên.

    Cụm dài khớp trước; một chỗ khớp nằm trọn trong chỗ đã khớp của cụm dài hơn thì bị bỏ
    (vd. "London" trong "Fallen London"), nhưng "London" đứng riêng ở chỗ khác vẫn tính.
    Xem `_matcher` về dạng số nhiều/sở hữu và cụm bị ngắt dòng.
    """
    taken: list[tuple[int, int]] = []
    found: list[tuple[int, Term]] = []
    lowered = _squash(src.lower())
    for term in sorted((t for t in terms if t.en.strip()), key=lambda t: -len(t.en)):
        en_lower, pattern = _matcher(term.en)
        if en_lower not in lowered:  # lọc nhanh: glossary có hàng trăm cụm, hầu hết không có trong câu
            continue
        first = None
        for match in pattern.finditer(src):
            start, end = match.span()
            if any(s <= start and end <= e for s, e in taken):
                continue
            taken.append((start, end))
            if first is None:
                first = start
        if first is not None:
            found.append((first, term))
    found.sort(key=lambda item: item[0])
    return [term for _, term in found]
