"""Đọc/ghi file dịch (`translations/vi/**/*.jsonl`).

Mỗi dòng là một JSON `{"key","hash","vi","status","note"}`. File dịch không chứa chữ gốc tiếng
Anh (chữ gốc chỉ nằm trong `work/`), nên mọi trường lạ – nhất là `src` – bị từ chối khi đọc.
Mọi lỗi dữ liệu đều là `ValueError` có tên file (và số dòng nếu có) để người sửa tìm được ngay.
"""
import json
import os
from dataclasses import dataclass
from pathlib import Path

STATUSES = ("draft", "reviewed", "final")
FIELDS = ("key", "hash", "vi", "status", "note")
REQUIRED_FIELDS = FIELDS[:4]


@dataclass
class Entry:
    key: str
    hash: str
    vi: str
    status: str
    note: str = ""


def _check_status(status: str, where: str) -> None:
    if status not in STATUSES:
        raise ValueError(f"{where}: status '{status}' không hợp lệ (chỉ nhận {', '.join(STATUSES)})")


def _parse_line(raw: str, where: str) -> Entry:
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{where}: JSON hỏng ({exc.msg})") from exc
    if not isinstance(obj, dict):
        raise ValueError(f"{where}: mỗi dòng phải là một object JSON")
    missing = [name for name in REQUIRED_FIELDS if name not in obj]
    if missing:
        raise ValueError(f"{where}: thiếu trường {', '.join(missing)}")
    extra = [name for name in obj if name not in FIELDS]
    if extra:
        raise ValueError(f"{where}: trường lạ {', '.join(extra)} (chỉ nhận {', '.join(FIELDS)})")
    for name, value in obj.items():
        if not isinstance(value, str):
            raise ValueError(f"{where}: trường {name} phải là chuỗi")
    _check_status(obj["status"], where)
    return Entry(obj["key"], obj["hash"], obj["vi"], obj["status"], obj.get("note", ""))


def _read_file(path: Path):
    """Sinh `(số dòng, Entry)`; bỏ dòng trống, chấp nhận BOM và CRLF."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path}: không phải UTF-8 ({exc.reason})") from exc
    # Chỉ tách theo "\n": splitlines() còn tách cả U+2028/U+0085... có thể nằm trong chữ dịch.
    for line_no, raw in enumerate(text.split("\n"), 1):
        if raw.strip():
            yield line_no, _parse_line(raw, f"{path}:{line_no}")


def load_store(root: Path, *, final_batches: set[str] | None = None,
               exclude_batches: set[str] | None = None) -> dict[str, Entry]:
    """Đọc kho và bắt khoá trùng. Chỉ loại được tệp lô ở ngay thư mục gốc."""
    entries: dict[str, Entry] = {}
    origin: dict[str, str] = {}
    required = set(final_batches or ())
    excluded = exclude_batches or set()
    if required & excluded:
        raise ValueError("Không được bỏ qua lô đã chốt")
    for path in sorted(Path(root).rglob("*.jsonl")):
        if path.parent == Path(root) and path.stem in excluded:
            continue
        if not path.is_file():
            continue
        closed = path.parent == Path(root) and path.stem in required
        for line_no, entry in _read_file(path):
            where = f"{path}:{line_no}"
            if closed:
                if entry.status != "final" or not entry.vi.strip() or "TERM?" in entry.note:
                    raise ValueError(f"{where}: lô đã chốt nhưng mục {entry.key} chưa hoàn tất")
                required.discard(path.stem)
            if entry.key in entries:
                raise ValueError(f"khoá '{entry.key}' trùng: {origin[entry.key]} và {where}")
            entries[entry.key] = entry
            origin[entry.key] = where
    if required:
        raise ValueError("Thiếu tệp hoặc tệp trống ở lô đã chốt: " + ", ".join(sorted(required)))
    return entries


def load_file(path: Path) -> dict[str, Entry]:
    """Đọc một file `.jsonl` thành `{key: Entry}`; khoá trùng trong file → ValueError."""
    path = Path(path)
    entries: dict[str, Entry] = {}
    first_line: dict[str, int] = {}
    for line_no, entry in _read_file(path):
        if entry.key in entries:
            raise ValueError(f"khoá '{entry.key}' trùng: {path}:{first_line[entry.key]} và {path}:{line_no}")
        entries[entry.key] = entry
        first_line[entry.key] = line_no
    return entries


def save_batch(path: Path, entries: list[Entry]) -> None:
    """Ghi `entries` ra `path`: sắp theo `key`, một JSON một dòng, UTF-8 không BOM, kết thúc bằng "\\n".

    Kiểm tra và mã hoá xong mới ghi (qua file tạm rồi thay thế) nên lỗi không làm hỏng file cũ.
    """
    path = Path(path)
    seen: set[str] = set()
    for entry in entries:
        _check_status(entry.status, f"khoá '{entry.key}'")
        if entry.key in seen:
            raise ValueError(f"khoá '{entry.key}' xuất hiện hai lần trong cùng batch")
        seen.add(entry.key)
    lines = [
        json.dumps({name: getattr(entry, name) for name in FIELDS}, ensure_ascii=False) + "\n"
        for entry in sorted(entries, key=lambda e: e.key)
    ]
    data = "".join(lines).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
