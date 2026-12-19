"""Đầu-cuối trên fixture: file dịch -> check -> build -> tên quality duy nhất và mọi token trỏ đúng một quality."""
import json
import re
from pathlib import Path

import pytest

from build import build_addon
from check import check_all
from common import load_json, walk_strings
from store import Entry, load_store, save_batch
from units import iter_units, merge_units

FIXTURES = Path(__file__).resolve().parent / "fixtures"
TOKEN = re.compile(r"\[(?:qb|q):([^\]]*)\]")
SUB = {"qualities.json": "entities", "events.json": "entities", "Tiles.json": "geography"}


def final_world(base, out_dir):
    """Dữ liệu game như game thấy sau khi nạp addon: object addon thay object gốc cùng khoá (Id hoặc Name)."""
    world = {}
    for name, data in base.items():
        path = Path(out_dir) / "zz_VietHoa" / SUB[name] / name
        override = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        replaced = {obj.get("Id", obj.get("Name")): obj for obj in override}
        world[name] = [replaced.get(obj.get("Id", obj.get("Name")), obj) for obj in data]
    return world


def test_translations_file_to_addon_keeps_quality_names_unique_and_tokens_resolvable(tmp_path):
    base = {name: load_json(FIXTURES / fixture) for name, fixture in
            (("qualities.json", "qualities_mini.json"), ("events.json", "events_mini.json"),
             ("Tiles.json", "tiles_mini.json"))}
    units = merge_units(iter_units(name, data) for name, data in base.items())

    def entry(key, vi, status="reviewed"):
        return Entry(key, units[key].hash, vi, status, "")

    translated = [
        entry("qualities/root:900/Name", "Danh xưng"),
        entry("qualities/root:901/Name", "Điều bí mật"),
        entry("events/root:1/Description", "Đèn chập chờn dọc bến. Chẳng ai gọi [q:Danh xưng] của bạn."),
        entry("events/root:2/Description", "Viên thư ký ngẩng lên. [q:Danh xưng] {x} bạn, ông ta nói."),
        entry("events/DefaultEvent:100/Description", "Đêm giữ kín ý riêng."),
        entry("areas/root:5/Name", "Cảng A"),
    ]
    store_dir = tmp_path / "translations" / "vi"
    save_batch(store_dir / "e2e.jsonl", translated)
    store = load_store(store_dir)  # đi qua đúng đường đọc file dịch của CLI

    issues = check_all(units, store, [])
    assert [i for i in issues if i.level == "error"] == [], issues

    out = tmp_path / "addon"
    report = build_addon(base, store, out)
    assert report.dropped_token == [] and report.stale == 0 and report.skipped_status == 0

    world = final_world(base, out)
    names = [q["Name"] for q in world["qualities.json"]]
    assert sorted(names) == ["Danh xưng", "Điều bí mật"]
    assert len(set(names)) == len(names)  # tên quality duy nhất sau build

    for file_name, objects in world.items():
        for key, text in walk_strings(objects):
            referenced = [text] if key == "QualityName" else TOKEN.findall(text)
            for name in referenced:
                assert names.count(name) == 1, (file_name, key, name)  # đúng một quality (SingleOrDefault)
    compact = json.dumps(world, ensure_ascii=False, separators=(",", ":"))
    assert "Addressed as" not in compact and "Secret Thing" not in compact
    assert "[q:Danh xưng]" in compact and '"QualityName":"Điều bí mật"' in compact


def probe_world():
    """Quality A "Fuel" dịch thành "Supplies" (tên gốc của quality B); event nhắc A bằng token và bằng logic."""
    return {
        "qualities.json": [{"Id": 1, "Name": "Fuel"}, {"Id": 2, "Name": "Supplies"}],
        "events.json": [{"Id": 7, "Name": "Evt", "Description": "You have [q:Fuel] left.", "ChildBranches": [],
                         "QualitiesAffected": [{"Id": 1, "ChangeByAdvanced": "[q:Fuel]+1"}]}],
    }


def probe_store(base, status_b):
    units = merge_units(iter_units(name, data) for name, data in base.items())
    rows = [("qualities/root:1/Name", "Supplies", "reviewed"), ("qualities/root:2/Name", "Đồ tiếp tế", status_b),
            ("events/root:7/Description", "Bạn còn [q:Supplies].", "reviewed")]
    return units, {key: Entry(key, units[key].hash, vi, status, "") for key, vi, status in rows}


def test_probe_swap_all_reviewed_is_flagged_by_check_and_still_builds_unambiguously(tmp_path):
    base = probe_world()
    units, store = probe_store(base, "reviewed")
    assert [i.code for i in check_all(units, store, []) if i.level == "error"] == ["QUALITY_NAME_COLLISION"]
    build_addon(base, store, tmp_path)
    world = final_world(base, tmp_path)
    names = [q["Name"] for q in world["qualities.json"]]
    assert names == ["Supplies", "Đồ tiếp tế"]
    event = world["events.json"][0]
    assert event["Description"] == "Bạn còn [q:Supplies]."  # vẫn trỏ quality A (nay tên "Supplies")
    assert event["QualitiesAffected"][0]["ChangeByAdvanced"] == "[q:Supplies]+1"  # logic cùng trỏ A
    assert all(names.count(n) == 1 for n in TOKEN.findall(json.dumps(world, ensure_ascii=False)))


def test_probe_swap_with_draft_second_quality_is_flagged_by_check_and_refused_by_build(tmp_path):
    base = probe_world()
    units, store = probe_store(base, "draft")
    assert "QUALITY_NAME_COLLISION" in [i.code for i in check_all(units, store, [])]
    with pytest.raises(ValueError, match="trùng"):
        build_addon(base, store, tmp_path)
    assert not (tmp_path / "zz_VietHoa").exists()
