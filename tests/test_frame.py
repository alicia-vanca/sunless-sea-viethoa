"""Ghép mod từ khung phải cho đúng kết quả của bản dựng có game, và dừng khi khung không còn khớp."""
import json
import shutil

import pytest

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
    pairs = [("qualities/root:1/Name", "Rum", "Rượu Rum"),
             ("qualities/root:1/Description", "A cask.\r\nFull.", "Một thùng.\nĐầy ắp."),
             ("qualities/root:1/LevelDescriptionText", "1|One~5|Five", "1|Một~5|Năm"),
             ("qualities/root:2/Name", "Salt", "Muối"), ("qualities/root:3/Name", "Salt", "Muối"),
             ("qualities/root:2/Description", "Uses [q:Rum] twice.", "Dùng [q:Rượu Rum] hai lần."),
             ("qualities/root:432/Name", "Luck", "Vận May"),
             # Bản dịch trùng câu gốc: chưa có gì để thay, nhưng sửa sau này vẫn phải có tác dụng.
             ("events/root:9/Name", "Rum", "Rum")]
    return base, {key: entry(key, src, vi) for key, src, vi in pairs}


def both(game, tmp_path, change=lambda store: None):
    """Ghép từ khung cũ sau khi sửa bản dịch, và dựng lại từ đầu trên máy có game."""
    base, store = game
    saved = json.loads(json.dumps(frame.content_frame(base, store)[0]))
    change(store)
    results = []
    for content in (saved, frame.content_frame(base, store)[0]):
        frame.content_from_frame(content, store, tmp_path / "content.tsv")
        results.append((tmp_path / "content.tsv").read_bytes())
    return results


def test_later_edits_and_renames_match_a_real_build(game, tmp_path):
    def change(store):
        store["qualities/root:1/Name"].vi = "Rum Ngầm"
        store["qualities/root:2/Description"].vi = "Dùng [q:Rum Ngầm] những hai lần."
        store["qualities/root:1/Description"].vi = "Thùng gỗ.\nĐầy."
        store["events/root:9/Name"].vi = "Cơn Say"
    ours, theirs = both(game, tmp_path, change)
    assert ours == theirs
    assert '"Rum Ngầm"'.encode() in ours and "Cơn Say".encode() in ours and rb"\r\n" in ours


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
    with pytest.raises(ValueError, match="mod.py refresh"):
        both(game, tmp_path, lambda store: store.pop("events/root:9/Name"))


def test_frame_holds_no_text_from_the_game(game):
    base, store = game
    text = json.dumps(frame.content_frame(base, store)[0])
    assert not any(word in text for word in ("cask", "Salt", "Luck", "Uses", "Five"))


@pytest.fixture
def output(tmp_path):
    return shutil.copytree(mod.OUTPUT, tmp_path / "VietHoa")


@pytest.fixture
def base_frame(tmp_path):
    return shutil.copytree(frame.FRAME, tmp_path / "frame")


def test_the_repository_can_be_built_without_the_game(output, base_frame):
    frame.rebuild(output, base_frame)
    first = mod.checked(output)
    frame.rebuild(output, base_frame)
    assert mod.checked(output) == first
    assert frame.plugin_current(output, base_frame)


def test_changed_plugin_code_recompiles_once(output, base_frame, monkeypatch):
    updated = {**frame.pins(), "tools/ui/Moi.cs": "0"}
    monkeypatch.setattr(frame, "pins", lambda: updated)
    calls = []

    def compile_plugin(path):
        calls.append(path.name)
        path.write_bytes(b"new plugin")

    monkeypatch.setattr(frame, "compile_plugin", compile_plugin)
    assert not frame.plugin_current(output, base_frame)
    frame.rebuild(output, base_frame)
    assert frame.plugin_current(output, base_frame)
    assert (output / "VietHoa.dll").read_bytes() == b"new plugin"
    frame.rebuild(output, base_frame)
    assert calls == ["VietHoa.dll"]


def test_changed_font_still_requires_refresh(output, base_frame, monkeypatch):
    updated = {**frame.pins(), "build/fonts/new.ttf": "0"}
    monkeypatch.setattr(frame, "pins", lambda: updated)
    with pytest.raises(ValueError, match="new.ttf.*mod.py refresh"):
        frame.rebuild(output, base_frame)
