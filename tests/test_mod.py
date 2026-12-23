"""Kiểm tra bộ đọc C# của plugin và cập nhật plugin trong thư mục tạm."""
import json
import os
from pathlib import Path
import subprocess

import pytest

import build
from common import iter_content_files, load_json
import frame
import mod
from store import Entry
from units import unit_hash


HARNESS = r"""
using System;
using System.IO;
using System.Text;
using VietHoa;
class Test {
    static int Main(string[] args) {
        Console.OutputEncoding = new UTF8Encoding(false);
        var content = new ContentMap("content.tsv");
        foreach (var name in args) {
            var source = File.ReadAllText(Path.Combine("in", name));
            var output = content.Translate(name.Replace('/', '\\').ToUpperInvariant(), source, Console.WriteLine);
            var target = Path.Combine("out", name);
            Directory.CreateDirectory(Path.GetDirectoryName(target));
            File.WriteAllText(target, output, new UTF8Encoding(false));
            foreach (var other in new [] { null, "", "events.json", "saves/events.json", "addon/other/" + name })
                if (content.Translate(other, source, Console.WriteLine) != source) return 1;
            if (content.Translate(name, "", Console.WriteLine) != "" || content.Translate(name, null, null) != null) return 2;
        }
        return 0;
    }
}
"""


@pytest.fixture(scope="module")
def reader(tmp_path_factory):
    """Chạy đúng mã C# của plugin trên các tệp JSON: trả về (kết quả theo tên, dòng báo cáo)."""
    compiler = Path(os.environ.get("WINDIR", "C:/Windows")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    if not compiler.exists():
        pytest.skip("Cần trình biên dịch C# Windows")
    program = tmp_path_factory.mktemp("reader")
    (program / "Test.cs").write_text(HARNESS, encoding="utf-8")
    subprocess.run([compiler, "/nologo", "/optimize+", "/codepage:65001", "/out:Test.exe",
                    mod.ROOT / "tools/ui/ContentMap.cs", "Test.cs"], cwd=program, check=True)

    def run(folder, sources):
        for name, data in sources.items():
            path = folder / "in" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        done = subprocess.run([program / "Test.exe", *sources], cwd=folder, check=True, capture_output=True)
        return {name: (folder / "out" / name).read_bytes() for name in sources}, done.stdout.decode().splitlines()
    return run


QUALITIES = [{"Name": "Rum", "Description": "A cask.\r\nFull.", "Id": 1},
             {"Description": 'Uses [q:Rum] "twice" \\ ⛵.', "Name": "Luck", "Id": 432}]
EVENTS = [{"Name": "Isle", "DateTimeCreated": "2026-12-19T15:28:35.608Z", "Rule": "[q:Rum]>1 [qb:Rum] [q:Luck]",
           "Child": {"Name": "Isle", "QualityName": "Rum", "Tags": ["Isle", "[q:Rum]"], "Id": 8}, "x": 1.000, "Id": 7},
          {"Name": "@none", "Description": "Isle"}]


def built(tmp_path, qualities=QUALITIES, events=EVENTS):
    base = {"qualities.json": qualities, "events.json": events}
    texts = {"qualities/root:1/Name": ("Rum", "Rượu Rum"),
             "qualities/root:1/Description": ("A cask.\r\nFull.", "Một thùng.\nĐầy ắp."),
             "qualities/root:432/Description": ('Uses [q:Rum] "twice" \\ ⛵.', 'Dùng [q:Rượu Rum] "hai lần" \\ ⛵.'),
             "events/root:7/Name": ("Isle", "Đảo"),
             "events/Child:8/Name": ("Isle", "Hòn đảo")}
    store = {key: Entry(key, unit_hash(src), vi, "final") for key, (src, vi) in texts.items()}
    content, _ = frame.content_frame(base, store)
    frame.content_from_frame(content, store, tmp_path / "content.tsv")
    return build.translate_content(base, store)[0]


def encoded(qualities=QUALITIES, events=EVENTS, **style):
    return {"entities/qualities.json": json.dumps(qualities, **style).encode("utf-8-sig"),
            "entities/events.json": json.dumps(events, **style).encode()}


@pytest.mark.parametrize("style", [{"separators": (",", ":")}, {"indent": 2, "ensure_ascii": False}])
def test_reader_gives_what_the_builder_approved(reader, tmp_path, style):
    expected = built(tmp_path)
    results, log = reader(tmp_path, encoded(**style))
    assert json.loads(results["entities/qualities.json"]) == expected["qualities.json"]
    assert json.loads(results["entities/events.json"]) == expected["events.json"]
    assert expected["events.json"][0]["Child"]["Name"] == "Hòn đảo"
    assert log == []


def test_only_changed_lines_fall_back_after_a_game_update(reader, tmp_path):
    expected = built(tmp_path)["events.json"]
    events = json.loads(json.dumps(EVENTS))
    events[0]["Child"]["Name"] = "Changed isle"
    events[0]["DateTimeCreated"] = "2030-01-01T00:00:00.0Z"
    events.insert(0, {"Id": 99, "Name": "Brand new", "Description": "Needs [q:Rum]."})
    results, log = reader(tmp_path, encoded(events=events))
    new, isle, last = json.loads(results["entities/events.json"])
    # Tên quality đã đổi thì mọi nơi nhắc tới nó phải đổi theo, kể cả trong câu chưa dịch.
    assert new == {"Id": 99, "Name": "Brand new", "Description": "Needs [q:Rượu Rum]."}
    assert isle["Name"] == "Đảo" and isle["Child"]["Name"] == "Changed isle"
    assert isle["Rule"] == expected[0]["Rule"] and last == expected[1]
    assert len(log) == 1 and "entities/events.json" in log[0] and "1" in log[0]


def test_reader_keeps_everything_else_byte_for_byte(reader, tmp_path):
    built(tmp_path)
    source = b' [ {"Id" : 5, "x": 1.000, "y": -2E+3, "z": "\\u0041\\/", "Name":"Other", "n": null, "e": {}, "l": [ ] } ]\r\n'
    results, _ = reader(tmp_path, {"entities/events.json": source})
    assert results["entities/events.json"] == source


@pytest.mark.parametrize("text", ['[{"Name": "Isle", "Id": 7}', '[{"Name": "Isle}]', "[1] x", '{"a" 1}'])
def test_broken_json_is_an_error_not_a_guess(reader, tmp_path, text):
    built(tmp_path)
    with pytest.raises(subprocess.CalledProcessError):
        reader(tmp_path, {"entities/events.json": text.encode()})


@pytest.mark.game
def test_reader_matches_the_builder_on_the_real_game(reader, tmp_path):
    files = {f"{folder}/{name}": path for folder, name, path in iter_content_files()}
    base = {name.split("/")[1]: load_json(path) for name, path in files.items()}
    store = build.load_build_store(build.STORE_ROOT)
    content, _ = frame.content_frame(base, store)
    frame.content_from_frame(content, store, tmp_path / "content.tsv")
    expected, _ = build.translate_content(base, store)
    results, log = reader(tmp_path, {name: path.read_bytes() for name, path in files.items()})
    assert log == []
    for name, data in results.items():
        assert json.loads(data) == expected[name.split("/")[1]], name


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


def test_update_removes_files_the_new_version_dropped(installed):
    game, data, source = installed
    target = game / mod.PLUGIN
    (target / "content.bin").write_bytes(b"old")
    names = {**mod.read_manifest(target), "content.bin": mod.digest(target / "content.bin")}
    (target / mod.MANIFEST).write_text(json.dumps(names), encoding="utf-8")
    (target / "ghi-chu.txt").write_bytes(b"cua nguoi choi")
    mod.apply(game, data, source)
    assert not (target / "content.bin").exists()
    assert (target / "ghi-chu.txt").exists()


@pytest.mark.parametrize("failure", ["busy", "starts", "edited", "unmanaged", "source", "loader", "addon", "verify", "outside"])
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
        (source / "content.tsv").write_bytes(b"damaged")
    elif failure == "loader":
        (game / "BepInEx/core/BepInEx.dll").unlink()
    elif failure == "outside":
        other = mod.digest(game / mod.PLUGIN.parent / "Other.dll")
        (game / mod.PLUGIN / mod.MANIFEST).write_text(json.dumps({"../Other.dll": other}), encoding="utf-8")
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
