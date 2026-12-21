"""Cài riêng lớp chữ Việt trên Windows. Chỉ thay các tệp đã được quản lý và còn nguyên vẹn."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from common import GAME_DIR

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "build" / "display"
STATE = "zz_VietHoa.ui.json"
TARGETS = {
    "Sunless Sea.exe": "203092458e2fc01e8b66d69b627c911d40145c0bf1c2fde65ddd977d932fa60d",
    "Sunless Sea_Data/Managed/Sunless.Game.dll": "e40189302338b9bdc879b8474107c5e08d66a706c6a0dcd89250106066d0fdf4",
    "Sunless Sea_Data/Managed/Failbetter.Core.dll": "38086ba0c8c86be0c9de596048fe64d19d2a3b987a4ed056300225dfa9010a24",
}
PLUGIN = "BepInEx/plugins/VietHoa/"
REQUIRED = {"winhttp.dll", "doorstop_config.ini", "BepInEx/core/BepInEx.dll",
            PLUGIN + "VietHoa.dll", PLUGIN + "display.tsv"}
CORE = {"0Harmony", "0Harmony20", "BepInEx", "BepInEx.Harmony", "BepInEx.Preloader",
        "HarmonyXInterop", "Mono.Cecil", "Mono.Cecil.Mdb", "Mono.Cecil.Pdb", "Mono.Cecil.Rocks",
        "MonoMod.RuntimeDetour", "MonoMod.Utils"}
ALLOWED = REQUIRED | {".doorstop_version"} | {
    f"BepInEx/core/{name}.{ext}" for name in CORE for ext in ("dll", "xml")
} | {PLUGIN + name for name in (
    "trace.enabled", "OFL-Text.txt", "OFL-Title.txt", "Text-Regular.ttf", "Text-Italic.ttf",
    "Text-Bold.ttf", "Text-BoldItalic.ttf", "Title-Regular.ttf", "Title-Bold.ttf", "NOTICE.txt",
    "LICENSE-loader.txt",
)}


def digest(file):
    with file.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def game_running():
    if os.name != "nt":
        raise ValueError("Bản giao diện này dành cho Windows.")
    task = subprocess.run(["tasklist.exe", "/fi", "IMAGENAME eq Sunless Sea.exe", "/fo", "csv", "/nh"],
                          check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return any(line and line[0].casefold() == "sunless sea.exe"
               for line in csv.reader(task.stdout.decode("mbcs", errors="replace").splitlines()))


def safe_path(root, relative):
    if relative not in ALLOWED and relative != STATE and relative not in TARGETS:
        raise ValueError(f"Đường dẫn nằm ngoài gói: {relative}")
    result = root / relative
    for path in (result, *result.parents):
        if path == root:
            break
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise ValueError(f"Không theo liên kết hoặc junction: {path}")
    if not result.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Đường dẫn thoát khỏi thư mục cài: {result}")
    return result


def validate(files):
    if (not isinstance(files, dict) or not REQUIRED.issubset(files) or not set(files).issubset(ALLOWED)
            or any(not isinstance(v, str) or not re.fullmatch("[0-9a-f]{64}", v) for v in files.values())):
        raise ValueError("Danh sách tệp giao diện thiếu hoặc không hợp lệ.")
    return files


def check_new_package(files):
    # Vẫn đọc hồ sơ cũ để gỡ phông thay thế khi nâng cấp.
    if any(rel.endswith(".ttf") for rel in files):
        raise ValueError("Gói giao diện phải dùng phông gốc nhúng trong trò chơi.")


def seal(package):
    files = {p.relative_to(package).as_posix(): digest(safe_path(package, p.relative_to(package).as_posix()))
             for p in sorted(package.rglob("*")) if p.is_file() and p != package / STATE}
    check_new_package(files)
    safe_path(package, STATE).write_text(
        json.dumps({"format": 1, "files": validate(files)}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return files


def read_manifest(root):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Khóa trùng: {key}")
            result[key] = value
        return result

    data = json.loads(safe_path(root, STATE).read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(data, dict) or data.get("format") != 1:
        raise ValueError("Phiên bản hồ sơ cài giao diện không hợp lệ.")
    return validate(data.get("files"))


def checked(root):
    files = read_manifest(root)
    for rel, expected in files.items():
        path = safe_path(root, rel)
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f"Tệp bị thiếu hoặc đã thay đổi: {path}")
    return files


def verify(game):
    return len(checked(game))


def check_version(game):
    for rel, expected in TARGETS.items():
        path = safe_path(game, rel)
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f"Không khớp bản Windows 3.0.0.31: {path}")


def change(game, package=None):
    game = Path(game).resolve(strict=True)
    if game_running():
        raise ValueError("Hãy đóng Sunless Sea trước khi cài hoặc gỡ.")
    old = checked(game) if safe_path(game, STATE).exists() else {}
    if package is None and not old:
        return 0
    fresh = {}
    if package is not None:
        check_version(game)
        package = Path(package).resolve(strict=True)
        if game.is_relative_to(package) or package.is_relative_to(game):
            raise ValueError("Không đặt gói cài trong thư mục trò chơi.")
        fresh = checked(package)
        check_new_package(fresh)
        if not old:
            for folder in ("BepInEx/core", "BepInEx/plugins", "BepInEx/patchers"):
                if any(p.is_file() for p in (game / folder).rglob("*.dll")):
                    raise ValueError(f"Đã có bộ nạp hoặc phần mở rộng khác trong {folder}.")
        for rel in fresh:
            path = safe_path(game, rel)
            if rel not in old and path.exists():
                raise ValueError(f"Không ghi đè tệp ngoài gói: {path}")
    # Cất từng tệp thuộc phiên cài trước trên chính ổ game để có thể đổi tên ngược lại.
    scratch = Path(tempfile.mkdtemp(prefix=".vi-display-", dir=game))
    originals, placed = [], []
    undo_failed = False
    try:
        if fresh:
            for rel in [*fresh, STATE]:
                dest = scratch / "next" / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(safe_path(package, rel), dest)
            if checked(scratch / "next") != fresh:
                raise ValueError("Gói cài đã đổi trong khi sao chép.")
        if game_running():
            raise ValueError("Sunless Sea đã mở trong lúc chuẩn bị.")
        if old:
            for rel in [*sorted(old, key=lambda s: s != "winhttp.dll"), STATE]:
                source = safe_path(game, rel)
                if rel in old and digest(source) != old[rel]:
                    raise ValueError(f"Tệp đã thay đổi trong khi chuẩn bị: {source}")
                dest = scratch / "old" / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.replace(source, dest)
                originals.append((dest, source))
        if fresh:
            for rel in [*sorted(set(fresh) - {"winhttp.dll"}), STATE, "winhttp.dll"]:
                dest = safe_path(game, rel)
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.exists():
                    raise ValueError(f"Tệp mới xuất hiện khi cài: {dest}")
                os.replace(scratch / "next" / rel, dest)
                placed.append(dest)
            if checked(game) != fresh:
                raise ValueError("Xác minh bản cài thất bại.")
    except BaseException:
        try:
            for dest in reversed(placed):
                dest.unlink()
            for origin, target in reversed(originals):
                if target.exists():
                    raise ValueError(f"Không thể tự phục hồi. Bản cũ còn tại {scratch}")
                os.replace(origin, target)
        except BaseException:
            undo_failed = True
            raise
        raise
    finally:
        if not undo_failed:
            shutil.rmtree(scratch)
    if not fresh:
        for folder in ("BepInEx/plugins/VietHoa", "BepInEx/plugins", "BepInEx/core", "BepInEx"):
            try:
                (game / folder).rmdir()
            except OSError:
                pass  # Chỉ dọn thư mục trống. Giữ nhật ký, thiết lập và tệp của người chơi.
    return len(fresh or old)


def install(game, package):
    return change(game, package)


def uninstall(game):
    return change(game)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["install", "verify", "uninstall"])
    parser.add_argument("--game", type=Path, default=GAME_DIR)
    parser.add_argument("--package", type=Path, default=PACKAGE)
    args = parser.parse_args()
    try:
        n = install(args.game, args.package) if args.command == "install" else (
            verify(args.game) if args.command == "verify" else uninstall(args.game))
        print(f"{args.command}: {n} tệp giao diện")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Lỗi: {exc}\n")
