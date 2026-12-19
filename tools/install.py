"""Cài và gỡ addon `zz_VietHoa` vào thư mục dữ liệu của game.

`install` sao chép `build/addon/zz_VietHoa` (do `build.py` sinh ra) sang
`DATA_DIR/addon/zz_VietHoa`, thay bản cũ nếu có. `uninstall` xoá đúng thư mục đó.
Không đụng thư mục addon khác và không ghi gì ngoài `DATA_DIR/addon/zz_VietHoa`.

CLI: `python tools/install.py install|uninstall`.
"""
import argparse
import shutil
import sys
from pathlib import Path

from common import DATA_DIR

REPO_DIR = Path(__file__).resolve().parent.parent
BUILD_DIR = REPO_DIR / "build" / "addon"
ADDON_NAME = "zz_VietHoa"


def _check_data_dir(data_dir):
    data_dir = Path(data_dir)
    if not (data_dir / "entities").is_dir():
        raise SystemExit(
            f"Không tìm thấy thư mục dữ liệu game hợp lệ: {data_dir} "
            "(thiếu thư mục con 'entities'). Kiểm tra SUNLESS_DATA_DIR.")
    return data_dir


def install(build_dir, data_dir):
    """Sao chép `build_dir/zz_VietHoa` sang `data_dir/addon/zz_VietHoa`; trả về đường dẫn đích."""
    build_dir = Path(build_dir)
    data_dir = _check_data_dir(data_dir)
    source = build_dir / ADDON_NAME
    if not source.is_dir():
        raise SystemExit(
            f"Chưa có addon đã build: {source}. Hãy chạy tools/build.py trước.")
    target = data_dir / "addon" / ADDON_NAME
    if target.exists():
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, target)
    return target


def uninstall(data_dir):
    """Xoá `data_dir/addon/zz_VietHoa`; trả về True nếu đã xoá, False nếu không có."""
    data_dir = _check_data_dir(data_dir)
    target = data_dir / "addon" / ADDON_NAME
    if not target.exists():
        return False
    shutil.rmtree(target)
    return True


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # console cp1252 khi chuyển hướng đầu ra
    parser = argparse.ArgumentParser(description="Cài hoặc gỡ addon zz_VietHoa.")
    parser.add_argument("command", choices=["install", "uninstall"])
    parser.add_argument("--build-dir", type=Path, default=BUILD_DIR,
                        help="thư mục chứa zz_VietHoa (mặc định: build/addon)")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR,
                        help="thư mục dữ liệu game (mặc định: DATA_DIR trong common.py)")
    args = parser.parse_args(argv)
    if args.command == "install":
        target = install(args.build_dir, args.data_dir)
        print(f"Đã cài addon vào: {target}")
    else:
        if uninstall(args.data_dir):
            print(f"Đã gỡ addon khỏi: {args.data_dir / 'addon' / ADDON_NAME}")
        else:
            print("Addon chưa được cài, không có gì để gỡ.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
