"""Kiểm tra bộ đọc C# bằng dữ liệu tổng hợp và chuyển bản cài trong thư mục tạm."""
import json
import os
from pathlib import Path
import subprocess

import pytest

from content_catalog import write_catalog
import mod
import patch_fonts
import ui_install


def test_content_runtime_preserves_raw_json_and_skips_foreign_files(tmp_path):
    compiler = Path(os.environ.get("WINDIR", "C:/Windows")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    if not compiler.exists():
        pytest.skip("Cần trình biên dịch C# Windows")
    harness = tmp_path / "Test.cs"
    harness.write_text(r"""
using System;
using System.IO;
using VietHoa;
class Test {
    static int Main() {
        var catalog = new ContentMap("content.bin");
        catalog.VerifySources(".");
        string src = File.ReadAllText("entities/events.json");
        string output = catalog.Translate(@"ENTITIES\events.json", src);
        File.WriteAllText("actual.json", output);
        if (catalog.Translate("addon/other/entities/events.json", src) != src) return 1;
        if (catalog.Translate("saves/events.json", src) != src) return 2;
        try { catalog.Translate("entities/events.json", src + " "); return 3; }
        catch (InvalidDataException) { }
        try { new ContentMap("bad.bin"); return 4; }
        catch (IOException) { }
        catch (InvalidDataException) { }
        return 0;
    }
}
""", encoding="utf-8")
    original = '[ { "Id": 2, "Name": "Đảo ⛵", "nested": ["a", "a", "c"], "x": 1.000 } ]\r\n'
    before = json.loads(original)
    after = json.loads(original)
    after[0]["nested"][1:] = ['Đêm "đen"\r\n', "Đường \\ tàu"]
    raw = original.encode("utf-8-sig")
    path = tmp_path / "entities/events.json"
    path.parent.mkdir()
    path.write_bytes(raw)
    catalog = tmp_path / "content.bin"
    write_catalog(catalog, {"entities/events.json": raw}, {path.name: before}, {path.name: after})
    (tmp_path / "bad.bin").write_bytes(catalog.read_bytes()[:-3])
    subprocess.run([compiler, "/nologo", "/codepage:65001", "/out:Test.exe",
                    mod.ROOT / "tools/ui/ContentMap.cs", harness], cwd=tmp_path, check=True)
    subprocess.run([tmp_path / "Test.exe"], cwd=tmp_path, check=True)
    result = (tmp_path / "actual.json").read_bytes()
    assert json.loads(result) == after
    assert b'"x": 1.000 } ]\r\n' in result
    assert path.read_bytes() == raw


@pytest.fixture
def previous(tmp_path, monkeypatch):
    game, data, source = (tmp_path / name for name in ("game", "data", "source"))
    source.mkdir()
    for name in mod.FILES:
        (source / name).write_bytes(name.encode())
    (source / mod.MANIFEST).write_text(json.dumps(mod.hashes(source)), encoding="utf-8")
    monkeypatch.setattr(ui_install, "game_running", lambda: False)
    monkeypatch.setattr(ui_install, "check_version", lambda _: None)
    monkeypatch.setattr(patch_fonts, "STOCK", patch_fonts.digest(b"stock"))
    for rel in ui_install.REQUIRED:
        path = game / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"old")
    ui_install.seal(game)
    resource = game / patch_fonts.RESOURCE
    resource.parent.mkdir()
    resource.write_bytes(b"patched")
    (game / patch_fonts.BACKUP).write_bytes(b"stock")
    (game / patch_fonts.STATE).write_text(patch_fonts.digest(b"patched"), encoding="ascii")
    (data / "entities").mkdir(parents=True)
    (data / "addon/zz_VietHoa").mkdir(parents=True)
    (data / "addon/zz_VietHoa/test").write_bytes(b"old")
    (data / "addon/other").mkdir()
    (game / mod.PLUGIN.parent / "Other.dll").write_bytes(b"foreign")
    return game, data, source


def test_migration_update_and_backup(previous):
    game, data, source = previous
    for _ in range(2):
        mod.apply(game, data, source)
        mod.verify(game, data, source)
    assert (game / mod.PLUGIN.parent / "Other.dll").read_bytes() == b"foreign"
    assert (data / "addon/other").is_dir()
    assert next(data.glob(".vi-previous-*/test")).read_bytes() == b"old"
    assert next(game.glob(".vi-previous-*/resources.assets")).read_bytes() == b"patched"
    assert (game / "BepInEx/core/BepInEx.dll").read_bytes() == b"old"
    (game / mod.PLUGIN / "display.tsv").write_bytes(b"edited")
    with pytest.raises(ValueError):
        mod.apply(game, data, source)
    assert (game / mod.PLUGIN / "display.tsv").read_bytes() == b"edited"


@pytest.mark.parametrize("failure", ["busy", "backup", "legacy", "verify"])
def test_migration_on_failure_preserves_active_files(previous, monkeypatch, failure):
    game, data, source = previous
    if failure == "busy":
        monkeypatch.setattr(ui_install, "game_running", lambda: True)
    elif failure == "backup":
        (game / patch_fonts.BACKUP).write_bytes(b"wrong")
    elif failure == "legacy":
        (game / mod.PLUGIN / "VietHoa.dll").write_bytes(b"unmanaged")
    else:
        def fail(*args):
            raise ValueError("Kiểm tra sau cài thất bại")
        monkeypatch.setattr(mod, "verify", fail)
    paths = [p for root in (game, data) for p in root.rglob("*") if p.is_file()]
    original = {p: p.read_bytes() for p in paths}
    with pytest.raises(ValueError):
        mod.apply(game, data, source)
    assert {p: p.read_bytes() for p in paths} == original
    assert not (game / mod.PLUGIN / "content.bin").exists()
    assert not (game / mod.PLUGIN / mod.MANIFEST).exists()
