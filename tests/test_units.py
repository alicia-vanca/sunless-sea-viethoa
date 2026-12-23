import json

import pytest

import units as units_module
from common import iter_content_files, load_json
from extract import write_units
from units import Unit, iter_string_slots, iter_units, load_all_units, merge_units, unit_hash


def keys_of(file_name, data):
    return [u.key for u in iter_units(file_name, data)]


def test_keys_follow_owner_rule(load):
    keys = {u.key for u in iter_units("events.json", load("events_mini.json"))}
    assert "events/root:1/Name" in keys
    assert "events/ChildBranches:10/Description" in keys
    assert "events/DefaultEvent:100/Description" in keys
    assert "areas/root:5/Name" in keys


def test_embedded_copy_yields_one_unit_but_two_slots(load):
    data = load("events_mini.json")
    assert keys_of("events.json", data).count("areas/root:5/Name") == 1
    assert [k for k, _, _ in iter_string_slots("events.json", data)].count("areas/root:5/Name") == 2


def test_slots_point_at_the_string_to_replace(load):
    data = load("events_mini.json")
    slots = [(k, h, f) for k, h, f in iter_string_slots("events.json", data) if k == "areas/root:5/Name"]
    assert len(slots) == 2
    for _, holder, field in slots:
        assert field == "Name" and holder[field] == "Port A"
    assert slots[0][1] is not slots[1][1]
    slots[1][1][slots[1][2]] = "Cảng A"
    assert data[0]["MoveToArea"]["Name"] == "Port A"
    assert data[1]["MoveToArea"]["Name"] == "Cảng A"


def test_unit_fields(load):
    data = load("events_mini.json")
    unit = next(u for u in iter_units("events.json", data) if u.key == "events/DefaultEvent:100/Description")
    assert unit == Unit(
        key="events/DefaultEvent:100/Description", file="events.json", field="Description",
        src="The night keeps its counsel.", hash=unit_hash("The night keeps its counsel."),
        context="events/root:1")


def test_context_is_root_owner(load):
    contexts = {u.key: u.context for u in iter_units("events.json", load("events_mini.json"))}
    assert contexts["events/root:2/Description"] == "events/root:2"
    assert contexts["events/SuccessEvent:101/Description"] == "events/root:1"
    assert contexts["areas/root:5/Name"] == "events/root:1"  # bản sao đầu tiên


def test_tokens_kept_verbatim(load):
    src = {u.key: u.src for u in iter_units("events.json", load("events_mini.json"))}
    assert src["events/root:2/Description"] == "The clerk looks up. [q:Addressed as] {x} you, he says."
    assert src["events/SuccessEvent:101/Description"] == "Someone waves from a skiff.\r\n<b>Wave back.</b>"


def test_only_text_keys_are_extracted(load):
    fields = {u.field for u in iter_units("events.json", load("events_mini.json"))}
    assert fields == {"Name", "Description", "Teaser", "ButtonText", "MoveMessage"}


def test_qualities_fixture(load):
    keys = keys_of("qualities.json", load("qualities_mini.json"))
    assert keys == ["qualities/root:900/Name", "qualities/root:900/Description",
                    "qualities/root:901/Name", "qualities/root:901/Description"]


def test_skips_root_name_of_name_keyed_file():
    data = [{"Name": "ForwardSalvo", "Description": "Deals {x} damage."}]
    assert keys_of("CombatAttacks.json", data) == ["CombatAttacks/root:@ForwardSalvo/Description"]


def test_keeps_root_name_of_other_files():
    data = [{"Id": 3, "Name": "Tutorial step", "Description": "Read me."}]
    assert keys_of("Tutorials.json", data) == ["Tutorials/root:3/Name", "Tutorials/root:3/Description"]


def test_nested_name_in_name_keyed_file_is_skipped_but_still_owns_the_key():
    # R14: Name ở mọi cấp của file NAME_KEYED là định danh nội bộ; khoá chủ vẫn dùng @Name
    data = [{"Name": "Bay", "Spawns": [{"Name": "Bats", "Description": "Squeak."}]}]
    assert keys_of("Tiles.json", data) == ["Tiles/Spawns:@Bats/Description"]
    assert [k for k, _, _ in iter_string_slots("Tiles.json", data)] == ["Tiles/Spawns:@Bats/Description"]


def test_nested_name_is_skipped_at_every_depth_in_name_keyed_files():
    data = [{"Name": "Group", "Tiles": [{"Name": "T1", "HumanName": "Tile One",
                                         "TerrainData": [{"Name": "Shoal", "Teaser": "Shallow."}]}]}]
    assert keys_of("TileRules.json", data) == ["TileRules/Tiles:@T1/HumanName",
                                                "TileRules/TerrainData:@Shoal/Teaser"]


def test_nested_name_in_name_free_files_and_tutorials_is_kept():
    data = [{"Id": 3, "Name": "Step", "Steps": [{"Id": 4, "Name": "Sub step", "Description": "Read me."}]}]
    assert keys_of("Tutorials.json", data) == [
        "Tutorials/root:3/Name", "Tutorials/Steps:4/Name", "Tutorials/Steps:4/Description"]
    events = [{"Id": 1, "Name": "Evt", "ChildBranches": [{"Id": 10, "Name": "Branch"}]}]
    assert keys_of("events.json", events) == ["events/root:1/Name", "events/ChildBranches:10/Name"]


def test_skips_internal_and_empty():
    data = [{"Id": 7, "Name": "_REUSE 7", "Description": "  "}]
    assert list(iter_units("qualities.json", data)) == []


def test_skips_non_string_and_null_values():
    data = [{"Id": 7, "Name": None, "Description": 5, "Teaser": "", "ButtonText": "\r\n\t "}]
    assert list(iter_units("events.json", data)) == []
    assert list(iter_string_slots("events.json", data)) == []


def test_object_without_id_is_owned_by_name():
    data = [{"Id": 1, "Items": [{"Name": "Lamp", "Description": "Brass.", "Parts": [{"Teaser": "Wick."}]}]}]
    assert keys_of("events.json", data) == [
        "events/Items:@Lamp/Name", "events/Items:@Lamp/Description", "events/Items:@Lamp/Teaser"]


def test_object_without_id_or_name_inherits_owner():
    data = [{"Id": 1, "Wrapper": {"Description": "Plain."}, "Rows": [{"Id": None, "Teaser": "Row."}]}]
    assert keys_of("events.json", data) == ["events/root:1/Description", "events/root:1/Teaser"]


def test_id_takes_priority_over_name():
    data = [{"Id": 1, "Child": {"Id": 0, "Name": "Zero", "Description": "Id 0 still counts."}}]
    assert "events/Child:0/Description" in keys_of("events.json", data)


def test_root_without_id_or_name_is_an_error():
    with pytest.raises(ValueError):
        list(iter_units("events.json", [{"Description": "Orphan."}]))


def test_move_to_area_without_id_uses_normal_rule():
    data = [{"Id": 1, "MoveToArea": {"Name": "Nowhere", "Description": "Unnamed."}}]
    assert keys_of("events.json", data) == ["events/MoveToArea:@Nowhere/Name", "events/MoveToArea:@Nowhere/Description"]


def test_same_key_same_src_is_not_a_collision():
    data = [{"Id": 1, "Description": "Same."}, {"Id": 1, "Description": "Same."}]
    assert keys_of("events.json", data) == ["events/root:1/Description"]
    assert [k for k, _, _ in iter_string_slots("events.json", data)] == ["events/root:1/Description"] * 2


def test_same_key_different_src_gets_suffix():
    data = [
        {"Id": 1, "Description": "First."},
        {"Id": 1, "Description": "Second."},
        {"Id": 1, "Description": "First."},
        {"Id": 1, "Description": "Third."},
        {"Id": 1, "Description": "Second."},
    ]
    units = list(iter_units("events.json", data))
    assert [(u.key, u.src) for u in units] == [
        ("events/root:1/Description", "First."),
        ("events/root:1/Description~2", "Second."),
        ("events/root:1/Description~3", "Third."),
    ]
    assert [k for k, _, _ in iter_string_slots("events.json", data)] == [
        "events/root:1/Description", "events/root:1/Description~2", "events/root:1/Description",
        "events/root:1/Description~3", "events/root:1/Description~2"]


def test_hash_is_stable():
    assert unit_hash("abc") == "a9993e364706"


def test_hash_uses_utf8_of_exact_text():
    assert unit_hash("Cảng") != unit_hash("Cang")
    assert unit_hash("a\r\nb") != unit_hash("a\nb")
    assert len(unit_hash("")) == 12


def test_write_units_jsonl(load, tmp_path):
    data = load("qualities_mini.json")
    count = write_units("qualities.json", data, tmp_path)
    raw = (tmp_path / "qualities.jsonl").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
    assert count == len(rows) == 4
    assert set(rows[0]) == {"key", "src", "hash", "context"}
    assert rows[0] == {"key": "qualities/root:900/Name", "src": "Addressed as",
                       "hash": unit_hash("Addressed as"), "context": "qualities/root:900"}


@pytest.mark.game
def test_real_data_keys_unique_and_complete():
    per_file = {name: list(iter_units(name, load_json(path))) for _, name, path in iter_content_files()}
    for name, units in per_file.items():
        assert len({u.key for u in units}) == len(units), name
    # Khoá `areas/root:<Id>/...` có thể xuất hiện ở cả areas.json và events.json (bản sao nhúng):
    # khi đó phải cùng câu gốc.
    src_by_key = {}
    for units in per_file.values():
        for u in units:
            assert src_by_key.setdefault(u.key, u.src) == u.src, u.key
    assert len(src_by_key) >= 27500  # 27.785 sau R14 (bỏ 1.019 `Name` lồng trong file NAME_KEYED)
    assert [k for k in src_by_key if "~" in k] == ["Tiles/SpawnPoints:@GenericBats/Description~2"]


def test_write_units_dedups_keys_across_files(load, tmp_path):
    areas = [{"Id": 5, "Name": "Port A", "Description": "A small and sleepy port."}]
    seen = {}
    assert write_units("areas.json", areas, tmp_path, seen) == 2
    count = write_units("events.json", load("events_mini.json"), tmp_path, seen)
    lines = (tmp_path / "events.jsonl").read_text(encoding="utf-8").splitlines()
    keys = [json.loads(line)["key"] for line in lines]
    assert count == len(keys)
    assert "areas/root:5/Name" not in keys and "areas/root:5/Description" not in keys
    assert "events/root:1/Name" in keys


def test_write_units_rejects_conflicting_src_across_files(tmp_path):
    seen = {}
    write_units("areas.json", [{"Id": 5, "Name": "Port A"}], tmp_path, seen)
    with pytest.raises(ValueError):
        write_units("events.json", [{"Id": 1, "MoveToArea": {"Id": 5, "Name": "Port B"}}], tmp_path, seen)


@pytest.mark.game
def test_real_name_keyed_files_offer_no_name_units_at_any_depth():
    from common import NAME_KEYED
    seen_files = set()
    for _, name, path in iter_content_files():
        if name not in NAME_KEYED:
            continue
        seen_files.add(name)
        data = load_json(path)
        assert [u.key for u in iter_units(name, data) if u.field == "Name"] == [], name
        assert [k for k, _, f in iter_string_slots(name, data) if f == "Name"] == [], name
    assert seen_files == NAME_KEYED
    # Tutorials.json không thuộc NAME_KEYED: giữ Name
    tutorials = next(path for _, name, path in iter_content_files() if name == "Tutorials.json")
    assert any(u.field == "Name" for u in iter_units("Tutorials.json", load_json(tutorials)))


@pytest.mark.game
def test_real_data_slots_agree_with_units():
    for _, name, path in iter_content_files():
        data = load_json(path)
        src_by_key = {u.key: u.src for u in iter_units(name, data)}
        slot_keys = set()
        for key, holder, field in iter_string_slots(name, data):
            slot_keys.add(key)
            assert holder[field] == src_by_key[key], key
        assert slot_keys == set(src_by_key), name


def make_unit(key, src, file_name):
    return Unit(key=key, file=file_name, field=key.rsplit("/", 1)[-1], src=src,
                hash=unit_hash(src), context=key.rsplit("/", 1)[0])


def test_merge_units_first_file_wins_and_keeps_order():
    first = make_unit("areas/root:5/Name", "Port A", "areas.json")
    copy = make_unit("areas/root:5/Name", "Port A", "events.json")
    other = make_unit("events/root:1/Name", "Start", "events.json")
    merged = merge_units([[first], [copy, other]])
    assert list(merged) == ["areas/root:5/Name", "events/root:1/Name"]
    assert merged["areas/root:5/Name"] is first


def test_merge_units_rejects_conflicting_src_naming_the_key():
    first = make_unit("areas/root:5/Name", "Port A", "areas.json")
    clash = make_unit("areas/root:5/Name", "Port B", "events.json")
    with pytest.raises(ValueError, match="areas/root:5/Name"):
        merge_units([[first], [clash]])


def test_merge_units_accepts_lazy_iterables_and_empty_input():
    assert merge_units([]) == {}
    lazy = (iter([make_unit(f"events/root:{n}/Name", f"N{n}", "events.json")]) for n in range(3))
    assert list(merge_units(lazy)) == [f"events/root:{n}/Name" for n in range(3)]


def test_load_all_units_merges_content_files_in_order(monkeypatch, tmp_path):
    areas = tmp_path / "areas.json"
    events = tmp_path / "events.json"
    areas.write_text(json.dumps([{"Id": 5, "Name": "Port A"}]), encoding="utf-8")
    events.write_text(json.dumps([{"Id": 1, "Name": "Start", "MoveToArea": {"Id": 5, "Name": "Port A"}}]),
                      encoding="utf-8")
    monkeypatch.setattr(units_module, "iter_content_files", lambda: iter([
        ("entities", "areas.json", areas), ("entities", "events.json", events)]))
    merged = load_all_units()
    assert list(merged) == ["areas/root:5/Name", "events/root:1/Name"]
    assert merged["areas/root:5/Name"].file == "areas.json"  # areas.json đứng trước nên giữ khoá


def test_load_all_units_rejects_conflicting_copies(monkeypatch, tmp_path):
    areas = tmp_path / "areas.json"
    events = tmp_path / "events.json"
    areas.write_text(json.dumps([{"Id": 5, "Name": "Port A"}]), encoding="utf-8")
    events.write_text(json.dumps([{"Id": 1, "MoveToArea": {"Id": 5, "Name": "Port B"}}]), encoding="utf-8")
    monkeypatch.setattr(units_module, "iter_content_files", lambda: iter([
        ("entities", "areas.json", areas), ("entities", "events.json", events)]))
    with pytest.raises(ValueError, match="areas/root:5/Name"):
        load_all_units()


@pytest.mark.game
def test_real_load_all_units_matches_per_file_merge():
    expected = {}
    for _, name, path in iter_content_files():
        for unit in iter_units(name, load_json(path)):
            expected.setdefault(unit.key, unit)
    assert load_all_units() == expected
    assert len(expected) >= 27500
