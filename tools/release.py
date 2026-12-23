"""Đóng gói bản dựng thành tệp zip để cài thủ công."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
import zipfile

import mod

DOCS = mod.ROOT / "docs/phat-hanh"
OUTPUT = mod.ROOT / "dist"


def contents(source=mod.OUTPUT, docs=DOCS):
    """Các tệp trong gói: tên → byte. Dừng nếu bản dựng khác mã băm đã ghi."""
    mod.checked(source)
    entries = [(source / name, f"{mod.PLUGIN.as_posix()}/{name}") for name in (*mod.FILES, mod.MANIFEST)]
    entries += [(path, path.name) for path in sorted(docs.glob("*.txt"))]
    result = {}
    for path, name in entries:
        data = path.read_bytes()
        if path.suffix == ".txt":
            # Notepad cũ cần BOM và CRLF để hiện đúng tiếng Việt.
            text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\n", "\r\n")
            data = text.encode("utf-8-sig")
        result[name] = data
    return result


def digest(files):
    """Mã của nội dung gói, không phụ thuộc thời điểm nén. Dùng để khỏi phát hành hai bản giống nhau."""
    total = sha256()
    for name, data in sorted(files.items()):
        total.update(name.encode() + b"\0" + sha256(data).digest())
    return total.hexdigest()


def pack(version, source=mod.OUTPUT, docs=DOCS, out=OUTPUT):
    """Trả về đường dẫn zip."""
    files = contents(source, docs)
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"SunlessSea-VietHoa-{version}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return target


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="ví dụ 1.0")
    try:
        path = pack(parser.parse_args().version)
        print(f"Gói phát hành: {path} ({path.stat().st_size / 1e6:.1f} MB)")
        print(f"Mã nội dung: {digest(contents())}")
    except (ValueError, OSError) as error:
        parser.exit(1, f"Lỗi: {error}\n")
