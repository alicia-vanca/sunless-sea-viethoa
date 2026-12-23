"""Ghép mod từ khung phải cho đúng kết quả của bản dựng có game, và dừng khi khung không còn khớp."""
import json
import shutil

import pytest

import build
import content_catalog
import frame
import mod
from store import Entry
from units import unit_hash


def entry(key, src, vi):
    return Entry(key, unit_hash(src), vi, "final")


@pytest.fixture
def game():
    base = {
        "qualities.json": [
            {"Id": 1, "Name": "Rum", "Description": "A cask.\r\nFull.", "LevelDescriptionText": "1|One~5|Five"},
            {"Id": 2, "Name": "Salt", "Description": "Uses [q:Rum] twice."},
            {"Id": 3, "Name": "Salt"},
            {"Id": 432, "Name": "Luck"}],
        "events.json": [{"Id": 9, "Name": "Rum", "QualityName": "Rum", "Rule": "[q:Rum]+[q:Salt]"}],
    }
    sources = {"entities/" + name: json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8-sig")
               for name, data in base.items()}
    pairs = [("qualities/root:1/Name", "Rum", "Rượu Rum"),
             ("qualities/root:1/Description", "A cask.\r\nFull.", "Một thùng.\nĐầy ắp."),
             ("qualities/root:1/LevelDescriptionText", "1|One~5|Five", "1|Một~5|Năm"),
             ("qualities/root:2/Name", "Salt", "Muối"), ("qualities/root:3/Name", "Salt", "Muối"),
             ("qualities/root:2/Description", "Uses [q:Rum] twice.", "Dùng [q:Rượu Rum] hai lần."),
             ("qualities/root:432/Name", "Luck", "Vận May"),
             # Bản dịch trùng câu gốc: chưa có gì để thay, nhưng sửa sau này vẫn phải có tác dụng.
             ("events/root:9/Name", "Rum", "Rum")]
    return base, sources, {key: entry(key, src, vi) for key, src, vi in pairs}


def both(game, tmp_path, change=lambda store: None):
    base, sources, store = game
    saved = json.loads(json.dumps(frame.content_frame(sources, base, store)))
    change(store)
    frame.content_from_frame(saved, store, tmp_path / "frame.bin")
    translated, _ = build.translate_content(base, store)
    content_catalog.write_catalog(tmp_path / "game.bin", sources, base, translated)
    return (tmp_path / "frame.bin").read_bytes(), (tmp_path / "game.bin").read_bytes()


def test_same_bytes_as_the_build_with_the_game(game, tmp_path):
    ours, theirs = both(game, tmp_path)
    assert ours == theirs


def test_later_edits_and_renames_match_too(game, tmp_path):
    def change(store):
        store["qualities/root:1/Name"].vi = "Rum Ngầm"
        store["qualities/root:2/Description"].vi = "Dùng [q:Rum Ngầm] những hai lần."
        store["qualities/root:1/Description"].vi = "Thùng gỗ.\nĐầy."
        store["events/root:9/Name"].vi = "Cơn Say"
    ours, theirs = both(game, tmp_path, change)
    assert ours == theirs
    assert "[q:Rum Ngầm]+[q:Muối]".encode() in ours and "Cơn Say".encode() in ours


@pytest.mark.parametrize("key, vi, problem", [
    ("qualities/root:1/Description", "Một thùng đầy ắp.", "xuống dòng"),
    ("qualities/root:1/LevelDescriptionText", "1|Một~6|Năm", "mốc cấp độ"),
    ("qualities/root:2/Description", "Dùng [q:Rom] hai lần.", "Rom"),
    ("qualities/root:3/Name", "Muối Biển", "chung tên dịch"),
    ("qualities/root:1/Name", "Muối", "trùng"),
    ("qualities/root:1/Name", "Luck", "trùng"),
])
def test_unsafe_edits_are_refused(game, tmp_path, key, vi, problem):
    with pytest.raises(ValueError, match=problem):
        both(game, tmp_path, lambda store: setattr(store[key], "vi", vi))


def test_new_or_removed_entries_need_a_real_build(game, tmp_path):
    with pytest.raises(ValueError, match="mod.py build"):
        both(game, tmp_path, lambda store: store.pop("events/root:9/Name"))


def test_frame_holds_no_text_from_the_game(game):
    base, sources, store = game
    text = json.dumps(frame.content_frame(sources, base, store))
    assert not any(word in text for word in ("cask", "Salt", "Luck", "Uses", "Five"))


@pytest.fixture
def output(tmp_path):
    return shutil.copytree(mod.OUTPUT, tmp_path / "VietHoa")


def test_the_repository_can_be_built_without_the_game(output):
    frame.rebuild(output)
    first = mod.checked(output)
    frame.rebuild(output)
    assert mod.checked(output) == first
    assert first["VietHoa.dll"] == mod.checked(mod.OUTPUT)["VietHoa.dll"]


def test_changed_plugin_code_needs_a_real_build(output, monkeypatch):
    monkeypatch.setattr(frame, "pins", lambda: {"tools/ui/Moi.cs": "0"})
    assert not frame.plugin_current(output)
    with pytest.raises(ValueError, match="tools/ui/Moi.cs"):
        frame.rebuild(output)
