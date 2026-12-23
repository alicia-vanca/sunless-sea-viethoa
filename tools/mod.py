"""Dựng và áp dụng một mod BepInEx trên bản Steam Windows 3.0.0.31."""
import argparse
from contextlib import ExitStack
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from common import DATA_DIR, GAME_DIR
from font_bundle import RESOURCE, STOCK, build_bundle
import frame
from store import load_store
import ui_catalog

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = Path("BepInEx/plugins/VietHoa")
OUTPUT = ROOT / "build" / PLUGIN
FILES = ("VietHoa.dll", "content.tsv", "display.tsv", "fonts.bundle")
MANIFEST = "VietHoa.json"
TARGETS = {
    "Sunless Sea.exe": "203092458e2fc01e8b66d69b627c911d40145c0bf1c2fde65ddd977d932fa60d",
    "Sunless Sea_Data/Managed/Sunless.Game.dll": "e40189302338b9bdc879b8474107c5e08d66a706c6a0dcd89250106066d0fdf4",
    "Sunless Sea_Data/Managed/Failbetter.Core.dll": "38086ba0c8c86be0c9de596048fe64d19d2a3b987a4ed056300225dfa9010a24",
}


def digest(file):
    with file.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def game_running():
    if os.name != "nt":
        raise ValueError("Công cụ này dành cho Windows.")
    task = subprocess.run(["tasklist.exe", "/fi", "IMAGENAME eq Sunless Sea.exe", "/fo", "csv", "/nh"],
                          check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return any(line and line[0].casefold() == "sunless sea.exe"
               for line in csv.reader(task.stdout.decode("mbcs", errors="replace").splitlines()))


def check_version(game):
    for relative, expected in TARGETS.items():
        path = game / relative
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f"Không khớp bản Windows 3.0.0.31: {path}")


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


def hashes(folder, files=FILES):
    return {name: digest(folder / name) for name in files}


def write_manifest(folder):
    (folder / MANIFEST).write_text(json.dumps(hashes(folder), indent=2) + "\n", encoding="utf-8", newline="\n")


def read_manifest(folder):
    return json.loads((folder / MANIFEST).read_text(encoding="utf-8"))


def checked(folder, files=FILES):
    result = hashes(folder, files)
    if read_manifest(folder) != result:
        raise ValueError(f"Tệp mod đã thay đổi: {folder}")
    return result


def build(game=GAME_DIR):
    check_version(game)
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
        report = frame.build_content(folder / "content.tsv", base / frame.CONTENT)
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
    check_version(game)
    if not (game / "BepInEx/core/BepInEx.dll").is_file():
        raise ValueError("Thiếu BepInEx 5.")
    if checked(game / PLUGIN) != checked(source):
        raise ValueError("Bản cài khác bản dựng.")
    if (data / "addon/zz_VietHoa").exists():
        raise ValueError("Addon cũ vẫn hoạt động.")
    if digest(game / RESOURCE) != STOCK:
        raise ValueError("resources.assets chưa về nguyên bản.")


def apply(game=GAME_DIR, data=DATA_DIR, source=OUTPUT):
    """Thay plugin đang cài bằng bản dựng. Có lỗi thì trả lại đúng các tệp cũ."""
    game, data = game.resolve(strict=True), data.resolve(strict=True)
    check_version(game)
    if game_running():
        raise ValueError("Hãy đóng Sunless Sea trước khi áp dụng.")
    if not (data / "entities").is_dir():
        raise ValueError(f"Thiếu dữ liệu trò chơi tại {data}")
    if not (game / "BepInEx/core/BepInEx.dll").is_file():
        raise ValueError("Cần BepInEx 5 trước khi áp dụng.")
    target = game / PLUGIN
    # Bản cũ có thể gồm tệp mà bản mới không còn dùng, ví dụ content.bin.
    installed = tuple(read_manifest(target)) if (target / MANIFEST).exists() else ()
    if any(Path(name).name != name for name in installed):
        raise ValueError(f"Danh sách tệp không hợp lệ tại {target / MANIFEST}")
    for path in (target, *(target / name for name in (*installed, *FILES, MANIFEST))):
        if path.resolve() != path:
            raise ValueError(f"Không theo đường dẫn liên kết: {path}")
    expected = checked(source)
    if installed:
        checked(target, installed)
    elif any((target / name).exists() for name in FILES):
        raise ValueError(f"Đã có plugin chưa được quản lý tại {target}")
    backup = Path(tempfile.mkdtemp(prefix=".vi-previous-", dir=game))
    with ExitStack() as rollback:
        def save(path, saved):
            path.rename(saved)
            rollback.callback(saved.rename, path)

        target.mkdir(parents=True, exist_ok=True)
        for name in (*FILES, MANIFEST):
            shutil.copyfile(source / name, backup / ("new-" + name))
        if game_running() or hashes(source) != expected:
            raise ValueError("Game đang chạy hoặc bản dựng đã thay đổi.")
        for name in dict.fromkeys((*installed, *FILES, MANIFEST)):
            if (target / name).exists():
                save(target / name, backup / name)
        for name in (*FILES, MANIFEST):
            save(backup / ("new-" + name), target / name)
        verify(game, data, source)
        rollback.pop_all()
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
