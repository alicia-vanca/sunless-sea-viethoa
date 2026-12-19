"""Trích mục dịch từ dữ liệu game vào `work/units/<stem>.jsonl` (không đưa vào repo)."""
import json
import sys
from pathlib import Path

from common import iter_content_files, load_json
from units import iter_units

REPO_DIR = Path(__file__).resolve().parent.parent
UNITS_DIR = REPO_DIR / "work" / "units"


def write_units(file_name: str, data: list, out_dir: Path, seen: dict[str, str] | None = None) -> int:
    """Ghi các mục dịch của một file ra `<out_dir>/<stem>.jsonl`; trả về số dòng.

    `seen` (khoá -> câu gốc) dùng chung giữa các file để mỗi khoá chỉ xuất hiện một lần:
    bản sao area nhúng trong events.json trùng khoá với areas.json. File nào đến trước giữ khoá.
    Cùng khoá mà khác câu gốc giữa hai file là dữ liệu bất thường nên báo lỗi.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    seen = {} if seen is None else seen
    count = 0
    with open(out_dir / f"{Path(file_name).stem}.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for unit in iter_units(file_name, data):
            if unit.key in seen:
                if seen[unit.key] != unit.src:
                    raise ValueError(f"{unit.key}: khác câu gốc giữa các file ({file_name})")
                continue
            seen[unit.key] = unit.src
            row = {"key": unit.key, "src": unit.src, "hash": unit.hash, "context": unit.context}
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            count += 1
    return count


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # console cp1252 khi chuyển hướng đầu ra
    total = 0
    seen: dict[str, str] = {}
    for _, name, path in iter_content_files():
        count = write_units(name, load_json(path), UNITS_DIR, seen)
        print(f"{name}: {count}")
        total += count
    if not total:
        print("Không tìm thấy dữ liệu game (kiểm tra SUNLESS_DATA_DIR).", file=sys.stderr)
        return 1
    print(f"Tổng: {total} mục -> {UNITS_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
