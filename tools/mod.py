"""Dựng và áp dụng một mod BepInEx trên bản Steam Windows 3.0.0.31."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from common import DATA_DIR, GAME_DIR
from content_catalog import build_content
from font_bundle import build_bundle
import frame
import patch_fonts
from store import load_store
import ui_catalog
import ui_install

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = Path(ui_install.PLUGIN)
OUTPUT = ROOT / "build" / PLUGIN
FILES = ("VietHoa.dll", "content.bin", "display.tsv", "fonts.bundle")
MANIFEST = "VietHoa.json"


def compile_plugin(game, out):
    compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    core = game / "BepInEx/core"
    managed = game / "Sunless Sea_Data/Managed"
    references = [core / "0Harmony.dll", core / "BepInEx.dll"]
    references.extend(managed / (name + ".dll") for name in (
        "netstandard", "UnityEngine", "UnityEngine.CoreModule", "UnityEngine.TextRenderingModule",
        "UnityEngine.UI", "UnityEngine.UIModule", "UnityEngine.AssetBundleModule"))
    for path in [compiler, *references]:
        if not path.is_file():
            raise FileNotFoundError(f"Thiếu thư viện hoặc trình biên dịch: {path}")
    subprocess.run([str(compiler), "/nologo", "/target:library", "/optimize+", "/codepage:65001",
                    f"/out:{out}", *(f"/r:{p}" for p in references),
                    *sorted((ROOT / "tools/ui").glob("*.cs"))], check=True)


def display_rows(sources, store, paths):
    """Mọi quy tắc giao diện, và số quy tắc cho chữ tạo từ mã."""
    ui_catalog.compile_catalog(sources, store)
    rows, _ = ui_catalog.compile_scoped_catalog(sources, store, paths, allow_unscoped=True)
    dynamic = ui_catalog.compile_dll_catalog(sources, store, ui_catalog.read_dll_sites())
    rows.extend(dynamic)
    # Bảng tên hiển thị đè đúng phạm vi đã nêu, ví dụ nhãn tab cần bản ngắn.
    table = {(scope, src): vi for scope, src, vi in rows}
    table.update(ui_catalog.read_shown_names())
    return [(scope, src, vi) for (scope, src), vi in table.items()], len(dynamic)


def build_display(game, out, frame_path):
    paths = {}
    sources = ui_catalog.index_sources(ui_catalog.extract_sources(game, paths))
    store = load_store(ROOT / "translations/ui")
    ui_catalog.verify_baseline(ui_catalog.BASELINE, sources, store)
    ui_catalog.verify_patch_targets(game, ui_catalog.read_dll_sites(), sources)
    rows, dynamic = display_rows(sources, store, paths)
    ui_catalog.write_scoped_catalog(out, rows)
    frame.write(frame_path, frame.display_frame(paths))
    print(f"Giao diện: {len(rows)} quy tắc, trong đó {dynamic} quy tắc cho chữ tạo từ mã.")


def hashes(folder):
    return {name: ui_install.digest(folder / name) for name in FILES}


def write_manifest(folder):
    (folder / MANIFEST).write_text(json.dumps(hashes(folder), indent=2) + "\n", encoding="utf-8", newline="\n")


def checked(folder):
    result = hashes(folder)
    if json.loads((folder / MANIFEST).read_text(encoding="utf-8")) != result:
        raise ValueError(f"Tệp mod đã thay đổi: {folder}")
    return result


def build(game=GAME_DIR):
    ui_install.check_version(game)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as temp:
        folder = Path(temp) / "VietHoa"
        folder.mkdir()
        base = Path(temp) / "frame"
        if frame.plugin_current():
            # Trình biên dịch ghi thời điểm vào DLL. Mã không đổi thì giữ tệp cũ để bản dựng không đổi theo.
            shutil.copyfile(OUTPUT / "VietHoa.dll", folder / "VietHoa.dll")
        else:
            compile_plugin(game, folder / "VietHoa.dll")
        report = build_content(folder / "content.bin", base / frame.CONTENT)
        print(f"Nội dung: {report.applied} mục, {report.stale} mục cũ, "
              f"{len(report.dropped_token)} mục bị loại do token.")
        build_display(game, folder / "display.tsv", base / frame.DISPLAY)
        (folder / "fonts.bundle").write_bytes(build_bundle(game))
        write_manifest(folder)
        expected = checked(folder)
        frame.rebuild(folder, base)
        if checked(folder) != expected:
            raise ValueError("Bản ghép từ khung khác bản dựng từ game.")
        old = Path(temp) / "previous"
        if OUTPUT.exists():
            if any(p.name not in (*FILES, MANIFEST) for p in OUTPUT.iterdir()):
                raise ValueError(f"Có tệp ngoài bản dựng tại {OUTPUT}")
            OUTPUT.rename(old)
        try:
            folder.rename(OUTPUT)
        except BaseException:
            if old.exists():
                old.rename(OUTPUT)
            raise
        frame.FRAME.mkdir(parents=True, exist_ok=True)
        for name in (frame.CONTENT, frame.DISPLAY):
            os.replace(base / name, frame.FRAME / name)
    print(f"Mod: {OUTPUT}")


def verify(game, data, source):
    ui_install.check_version(game)
    if not (game / "BepInEx/core/BepInEx.dll").is_file():
        raise ValueError("Thiếu BepInEx 5.")
    if checked(game / PLUGIN) != checked(source):
        raise ValueError("Bản cài khác bản dựng.")
    if (data / "addon/zz_VietHoa").exists():
        raise ValueError("Addon cũ vẫn hoạt động.")
    if ui_install.digest(game / patch_fonts.RESOURCE) != patch_fonts.STOCK:
        raise ValueError("resources.assets chưa về nguyên bản.")


def apply(game=GAME_DIR, data=DATA_DIR, source=OUTPUT):
    """Đổi từ addon + phông nhúng sang plugin. Giữ bản cũ ngoài đường nạp của game."""
    game, data = game.resolve(strict=True), data.resolve(strict=True)
    ui_install.check_version(game)
    if ui_install.game_running():
        raise ValueError("Hãy đóng Sunless Sea trước khi áp dụng.")
    if not (data / "entities").is_dir():
        raise ValueError(f"Thiếu dữ liệu trò chơi tại {data}")
    target = game / PLUGIN
    addon = data / "addon/zz_VietHoa"
    resource = game / patch_fonts.RESOURCE
    original = game / patch_fonts.BACKUP
    state = game / patch_fonts.STATE
    legacy = game / ui_install.STATE
    for root, path in [(data, addon), (game, target), (game, resource), (game, original),
                       (game, state), (game, legacy), *((game, target / name) for name in (*FILES, MANIFEST))]:
        if path.resolve() != path or not path.is_relative_to(root):
            raise ValueError(f"Không theo đường dẫn liên kết: {path}")
    expected = checked(source)
    if legacy.exists():
        ui_install.checked(game)
        if any((target / file).exists() for file in ("content.bin", "fonts.bundle", MANIFEST)):
            raise ValueError("Có tệp mod chưa được quản lý trong thư mục cũ.")
    elif (target / MANIFEST).exists():
        checked(target)
    elif any((target / file).exists() for file in FILES):
        raise ValueError(f"Đã có plugin chưa được quản lý tại {target}")
    current = ui_install.digest(resource)
    restore = current != patch_fonts.STOCK
    if restore and (current != state.read_text(encoding="ascii").strip()
                    or ui_install.digest(original) != patch_fonts.STOCK):
        raise ValueError("Không nhận ra bản vá phông hoặc bản sao gốc.")
    if not (game / "BepInEx/core/BepInEx.dll").is_file():
        raise ValueError("Cần BepInEx 5 trước khi áp dụng.")
    backup = Path(tempfile.mkdtemp(prefix=".vi-previous-", dir=game))
    migrating = legacy.exists() or restore or addon.exists()
    with ExitStack() as rollback:
        def save(path, saved):
            path.rename(saved)
            rollback.callback(saved.rename, path)

        target.mkdir(parents=True, exist_ok=True)
        for name in (*FILES, MANIFEST):
            shutil.copyfile(source / name, backup / ("new-" + name))
        if ui_install.game_running() or hashes(source) != expected:
            raise ValueError("Game đang chạy hoặc bản dựng đã thay đổi.")
        if addon.exists():
            saved_addon = data / backup.name
            save(addon, saved_addon)
            print(f"Addon cũ: {saved_addon}")
        if restore:
            if ui_install.digest(resource) != current:
                raise ValueError("Tài nguyên game đã thay đổi.")
            shutil.copyfile(original, backup / "stock")
            save(resource, backup / "resources.assets")
            save(state, backup / state.name)
            save(backup / "stock", resource)
        if legacy.exists():
            save(legacy, backup / legacy.name)
        for name in (*FILES, MANIFEST):
            path = target / name
            if path.exists():
                save(path, backup / name)
            save(backup / ("new-" + name), path)
        verify(game, data, source)
        rollback.pop_all()
    if migrating:
        print(f"Bản cài cũ: {backup}")
    else:
        shutil.rmtree(backup)
    print(f"Đã áp dụng và xác minh: {target}")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "apply", "verify"])
    args = parser.parse_args()
    try:
        if args.command == "verify":
            verify(GAME_DIR, DATA_DIR, OUTPUT)
            print("Bản cài khớp bản dựng, tài nguyên gốc còn nguyên và addon cũ đã tắt.")
        else:
            build()
            if args.command == "apply":
                apply()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Lỗi: {error}\n")
