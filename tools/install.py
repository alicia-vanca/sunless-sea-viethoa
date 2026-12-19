"""Cài và gỡ addon `zz_VietHoa` vào thư mục dữ liệu của game.

`install` sao chép `build/addon/zz_VietHoa` (do `build.py` sinh ra) sang
`DATA_DIR/addon/zz_VietHoa`, thay bản cũ nếu có. `uninstall` xoá đúng thư mục đó.
Không đụng thư mục addon khác và không ghi gì ngoài `DATA_DIR/addon/zz_VietHoa` (và thư mục
tạm `DATA_DIR/.zz_VietHoa.staging` trong lúc cài).

Cài theo kiểu chép-vào-chỗ-tạm rồi đổi chỗ: bản mới được chép vào `DATA_DIR/.zz_VietHoa.staging`
(cùng ổ đĩa, nằm ngoài `addon/` nên game không nạp nhầm), chép xong mới xoá bản cũ và `os.replace`
vào chỗ. Chép hỏng giữa chừng thì xoá thư mục tạm và bản cũ còn nguyên. Từ chối khi nguồn và
đích trùng hoặc lồng nhau.

CLI: `python tools/install.py install|uninstall`; lỗi hệ thống (OSError) in một dòng và thoát mã 1.
"""
import argparse
import os
import shutil
import sys
from pathlib import Path

from common import DATA_DIR

REPO_DIR = Path(__file__).resolve().parent.parent
BUILD_DIR = REPO_DIR / "build" / "addon"
ADDON_NAME = "zz_VietHoa"
STAGING_NAME = ".zz_VietHoa.staging"


def _check_data_dir(data_dir):
    data_dir = Path(data_dir)
    if not data_dir.is_dir():
        raise SystemExit(
            f"Thư mục dữ liệu game không tồn tại: {data_dir}. Kiểm tra SUNLESS_DATA_DIR.")
    if not (data_dir / "entities").is_dir():
        raise SystemExit(
            f"Không tìm thấy thư mục dữ liệu game hợp lệ: {data_dir} "
            "(thiếu thư mục con 'entities'). Kiểm tra SUNLESS_DATA_DIR.")
    return data_dir


def _overlap(first, second):
    """Hai đường dẫn (đã resolve) trùng nhau hoặc cái này nằm trong cái kia."""
    first, second = Path(first).resolve(), Path(second).resolve()
    return first == second or first in second.parents or second in first.parents


def _copy_tree(source, destination):
    shutil.copytree(source, destination)


def install(build_dir, data_dir):
    """Sao chép `build_dir/zz_VietHoa` sang `data_dir/addon/zz_VietHoa`; trả về đường dẫn đích.

    Chép vào `data_dir/.zz_VietHoa.staging` trước; chỉ khi chép xong mới xoá bản cũ và đổi chỗ.
    """
    build_dir = Path(build_dir)
    data_dir = _check_data_dir(data_dir)
    source = build_dir / ADDON_NAME
    if not source.is_dir():
        raise SystemExit(
            f"Chưa có addon đã build: {source}. Hãy chạy tools/build.py trước.")
    target = data_dir / "addon" / ADDON_NAME
    staging = data_dir / STAGING_NAME
    for destination in (target, staging):
        if _overlap(source, destination):
            raise SystemExit(
                f"Nguồn {source} và đích {destination} chồng lên nhau (trùng hoặc lồng nhau): "
                "không cài để khỏi xoá mất addon. Kiểm tra --build-dir và --data-dir.")
    if staging.exists():
        shutil.rmtree(staging)  # còn sót từ lần cài bị ngắt
    try:
        _copy_tree(source, staging)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.rmtree(target)
    os.replace(staging, target)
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
    try:
        if args.command == "install":
            target = install(args.build_dir, args.data_dir)
            print(f"Đã cài addon vào: {target}")
        elif uninstall(args.data_dir):
            print(f"Đã gỡ addon khỏi: {args.data_dir / 'addon' / ADDON_NAME}")
        else:
            print("Addon chưa được cài, không có gì để gỡ.")
    except OSError as exc:
        print(f"Lỗi: {' '.join(str(exc).split())}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
