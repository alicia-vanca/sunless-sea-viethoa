"""Kiểm tra bộ đọc C# bằng dữ liệu tổng hợp và cập nhật plugin trong thư mục tạm."""
import json
import os
from pathlib import Path
import subprocess

import pytest

from content_catalog import write_catalog
import mod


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


def package(folder, content):
    folder.mkdir(parents=True, exist_ok=True)
    for name in mod.FILES:
        (folder / name).write_bytes(content + name.encode())
    mod.write_manifest(folder)


@pytest.fixture
def installed(tmp_path, monkeypatch):
    game, data, source = (tmp_path / name for name in ("game", "data", "source"))
    monkeypatch.setattr(mod, "game_running", lambda: False)
    monkeypatch.setattr(mod, "check_version", lambda _: None)
    for relative, content in (("BepInEx/core/BepInEx.dll", b"loader"), (mod.RESOURCE, b"stock"),
                              (mod.PLUGIN.parent / "Other.dll", b"foreign")):
        path = game / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    monkeypatch.setattr(mod, "STOCK", mod.digest(game / mod.RESOURCE))
    (data / "entities").mkdir(parents=True)
    (data / "addon/other").mkdir(parents=True)
    package(source, b"old")
    mod.apply(game, data, source)
    package(source, b"new")
    return game, data, source


def snapshot(*roots):
    return {p: p.read_bytes() for root in roots for p in root.rglob("*") if p.is_file()}


def test_update_replaces_only_the_plugin(installed):
    game, data, source = installed
    before = snapshot(game, data)
    for _ in range(2):
        mod.apply(game, data, source)
        mod.verify(game, data, source)
    after = snapshot(game, data)
    assert after.keys() == before.keys()
    assert {p.name for p in after if after[p] != before[p]} == {*mod.FILES, mod.MANIFEST}


@pytest.mark.parametrize("failure", ["busy", "starts", "edited", "unmanaged", "source", "loader", "addon", "verify"])
def test_failed_update_keeps_every_file(installed, monkeypatch, failure):
    game, data, source = installed
    if failure == "busy":
        monkeypatch.setattr(mod, "game_running", lambda: True)
    elif failure == "starts":
        running = iter([False, True])
        monkeypatch.setattr(mod, "game_running", lambda: next(running))
    elif failure == "edited":
        (game / mod.PLUGIN / "display.tsv").write_bytes(b"edited")
    elif failure == "unmanaged":
        (game / mod.PLUGIN / mod.MANIFEST).unlink()
    elif failure == "source":
        (source / "content.bin").write_bytes(b"damaged")
    elif failure == "loader":
        (game / "BepInEx/core/BepInEx.dll").unlink()
    elif failure == "addon":
        (data / "addon/zz_VietHoa").mkdir()
    else:
        def fail(*args):
            raise ValueError("Kiểm tra sau cài thất bại")
        monkeypatch.setattr(mod, "verify", fail)
    before = snapshot(game, data)
    with pytest.raises(ValueError):
        mod.apply(game, data, source)
    assert {p: p.read_bytes() for p in before} == before


@pytest.mark.parametrize("damage", ["changed", "missing"])
def test_only_the_supported_game_version(tmp_path, monkeypatch, damage):
    exe = tmp_path / "Sunless Sea.exe"
    exe.write_bytes(b"game")
    monkeypatch.setattr(mod, "TARGETS", {exe.name: mod.digest(exe)})
    mod.check_version(tmp_path)
    exe.write_bytes(b"updated") if damage == "changed" else exe.unlink()
    with pytest.raises(ValueError):
        mod.check_version(tmp_path)
