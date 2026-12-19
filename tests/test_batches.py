"""Tách nhóm, giữ cây truyện và không cấp lại mã lô đã chốt."""
import csv
import json
from collections import Counter

import pytest

from batches import group_of, make_batches, generate
from store import Entry, save_batch
from units import iter_units, merge_units, unit_hash


def event(i, words=1, *needs):
    return {"Id": i, "Description": " ".join(["fog"] * words),
            "QualitiesRequired": [{"AssociatedQualityId": q} for q in needs]}


def units(data):
    return merge_units(iter_units(name, rows) for name, rows in data.items())


def split(data, limit=6000, overrides=None):
    return make_batches(list(units(data).values()), data, limit, overrides)


def test_root_event_never_split():
    big = event(2, 6800)
    big["ChildBranches"] = [{"Id": 20, "Name": "Wait", "DefaultEvent": event(21, 200)}]
    data = {"events.json": [event(3, 100), big, event(1, 10)]}
    batches = split(data)
    assert [b.words for b in batches] == [10, 7001, 100]
    assert batches[1].contexts == ["events/root:2"]
    assert len(batches[1].keys) == 3


def test_same_tag_grouped_together():
    data = {"events.json": [event(500000, 5, 91), event(1, 5, 90)],
            "qualities.json": [{"Id": 90, "Tag": "Plot - X"}, {"Id": 91, "Tag": "Plot - X"}]}
    batch, = split(data, 10)
    assert batch.contexts == ["events/root:1", "events/root:500000"]
    assert batch.nhom == "Plot - X"


def test_override_wins_and_plurality_ignores_missing_tags():
    qs = {1: {"Tag": "A"}, 2: {"Tag": "B"}, 3: {"Tag": "B"}, 4: {"Tag": " "}}
    e = event(1234, 1, 99, 4, 1, 2, 3)
    assert group_of(e, qs) == "B"
    assert group_of(e, qs, {"events/root:1234": "cang-a"}) == "cang-a"
    assert group_of(event(1234, 1, 4, 99), qs) == "id-1"
    assert group_of({"Id": 77, "QualitiesRequired": None}, qs) == "id-0"


def test_batch_ids_stable_across_runs_and_slug_collisions():
    rows = [event(11, 3), event(2, 2), event(3, 2)]
    overrides = {"events/root:11": "Đá - Cảng", "events/root:2": "Da cang", "events/root:3": "Da cang"}
    batches = split({"events.json": rows}, 3, overrides)
    assert batches == split({"events.json": rows[::-1]}, 3, overrides)
    assert len({b.id for b in batches}) == 3
    assert [b.nhom for b in batches] == ["Da cang", "Da cang", "Đá - Cảng"]
    assert all("da-cang" in b.id and b.id.isascii() for b in batches)


def test_order_with_names_categories_and_numeric_ids():
    data = {"events.json": [event(4100), event(10, 4), event(2, 2)],
            "personas.json": [event(1)], "exchanges.json": [event(1)],
            "CombatAttacks.json": [{"Name": "Blue", "Description": "One"}],
            "areas.json": [event(4)], "Tutorials.json": [event(70)],
            "qualities.json": [dict(event(8), Category="Goods"), dict(event(22), Category="Story")]}
    result = split(data)
    assert [b.nhom for b in result] == [
        "Tutorials", "qualities-Goods", "qualities-Story", "CombatAttacks",
        "areas", "exchanges", "personas", "id-0", "id-4"]
    assert result[-2].contexts == ["events/root:2", "events/root:10"]
    assert Counter(k for b in result for k in b.keys) == Counter(units(data).keys())


def test_story_order_even_when_json_starts_with_children():
    data = {"events.json": [{"Id": 1, "ChildBranches": [
        {"Id": 87, "SuccessEvent": {"Id": 89, "Description": "Won", "Name": "Yes"},
         "DefaultEvent": {"Id": 88, "Name": "No"}, "Description": "Watch", "Name": "Try"},
        {"Id": 10, "RareSuccessEvent": {"Id": 90, "Name": "Surprise"}, "Name": "Go"}],
        "Description": "Dark", "Name": "Dusk"}]}
    batch, = split(data)
    assert [units(data)[key].src for key in batch.keys] == [
        "Dusk", "Dark", "Try", "Watch", "No", "Yes", "Won", "Go", "Surprise"]


def test_generate_skips_approved_and_preserves_status_and_future_ids(tmp_path):
    data = {"events.json": [event(1, 4), event(2, 4), event(3, 4)]}
    vi = tmp_path / "translations/vi"
    work = tmp_path / "work/batches"
    work.mkdir(parents=True)
    (work / "overrides.tsv").write_text("context\tnhom\nevents/root:1\tCảng\n", encoding="utf-8")
    save_batch(vi / "test.jsonl", [Entry("events/root:1/Description", unit_hash("fog fog fog fog"),
                                        "Sương", "final")])
    first, second = generate(data, tmp_path, max_words=4)
    tracker = tmp_path / "translations/batches.tsv"
    rows = list(csv.reader(tracker.read_text(encoding="utf-8").splitlines(), delimiter="\t"))
    assert rows[0] == ["id", "nhom", "words", "trang_thai", "diem", "ghi_chu"]
    assert first.contexts == ["events/root:2"]
    rows[1][3:] = ["xong", "5/5/5/5/5", "Đã xem"]
    tracker.write_text("".join("\t".join(row) + "\n" for row in rows), encoding="utf-8")
    save_batch(vi / (first.id + ".jsonl"), [Entry(first.keys[0], unit_hash("fog fog fog fog"),
                                                 "Sương", "final")])
    remaining = generate(data, tmp_path, max_words=4)
    assert remaining == [second]
    assert "\txong\t5/5/5/5/5\tĐã xem" in tracker.read_text(encoding="utf-8")
    assert json.loads((work / "index.json").read_text(encoding="utf-8"))[0]["id"] == second.id
    src = json.loads((work / f"{second.id}.src.jsonl").read_text(encoding="utf-8"))
    assert src == {"key": second.keys[0], "src": "fog fog fog fog",
                   "context": "events/root:3", "field": "Description"}


def test_original_overrides(tmp_path):
    data = {"events.json": [event(1), event(5000)]}
    base = tmp_path / "work/batches"
    base.mkdir(parents=True)
    (base / "overrides.tsv").write_text(
        "\ufeffcontext\tnhom\nevents/root:1\tCảng\nevents/root:5000\tCảng\n", encoding="utf-8")
    batch, = generate(data, tmp_path)
    assert batch.nhom == "Cảng"
    assert batch.words == 2
    assert batch.contexts == ["events/root:1", "events/root:5000"]


@pytest.mark.parametrize("last_status", ["cho-dich", "dang-dich"])
def test_finishing_middle_batch_keeps_assignments_even_without_local_index(tmp_path, last_status):
    data = {"events.json": [event(i, size) for i, size in enumerate([3, 3, 2, 2], 1)]}
    first, middle, last = generate(data, tmp_path, 5)
    tracker = tmp_path / "translations/batches.tsv"
    rows = tracker.read_text(encoding="utf-8").splitlines()
    rows[2] = rows[2].replace("cho-dich", "xong")
    rows[3] = rows[3].replace("cho-dich", last_status)
    tracker.write_text("\n".join(rows) + "\n", encoding="utf-8")
    save_batch(tmp_path / f"translations/vi/{middle.id}.jsonl",
               [Entry(k, units(data)[k].hash, "Sương", "final") for k in middle.keys])
    assert generate(data, tmp_path, 5) == [first, last]
    (tmp_path / "work/batches/index.json").unlink()
    assert generate(data, tmp_path, 5) == [first, last]


def test_partial_draft_keeps_the_rest_in_its_batch(tmp_path):
    data = {"events.json": [dict(event(1), Name="Morning"), event(2)]}
    full, = generate(data, tmp_path)
    save_batch(tmp_path / f"translations/vi/{full.id}.jsonl",
               [Entry(full.keys[0], unit_hash("Morning"), "Buổi sáng", "draft")])
    partial, = generate(data, tmp_path)
    assert partial.id == full.id
    assert partial.keys == full.keys[1:]
    assert partial.words == 2
    (tmp_path / "work/batches/index.json").unlink()
    assert generate(data, tmp_path) == [partial]


def test_unstarted_batches_follow_updated_group_and_word_limit(tmp_path):
    data = {"events.json": [event(1, 4, 12), event(2, 4, 12)],
            "qualities.json": [{"Id": 12, "Tag": "X"}]}
    both, = generate(data, tmp_path, 10)
    assert both.words == 8
    first, second = generate(data, tmp_path, 5)
    assert first.words == second.words == 4
    data["qualities.json"][0]["Tag"] = "Y"
    moved, = generate(data, tmp_path, 10)
    assert moved.nhom == "Y" and moved.words == 8


def test_quality_name_comes_before_description():
    data = {"qualities.json": [dict(event(33), Name="Test", Category="Goods")]}
    batch, = split(data)
    assert batch.keys == ["qualities/root:33/Name", "qualities/root:33/Description"]


def test_stale_pilot_keeps_owner_story_order_and_new_word_count(tmp_path):
    data = {"events.json": [dict(event(1, 6), Name="Harbour",
                                  ChildBranches=[{"Id": 3, "Name": "Come ashore"}])]}
    save_batch(tmp_path / "translations/vi/thu-01.jsonl",
               [Entry(k, unit_hash("Old"), "Bản cũ", "final") for k in units(data)])
    stale, = generate(data, tmp_path)
    assert stale.id == "thu-01"
    assert stale.words == 9
    assert stale.keys == ["events/root:1/Name", "events/root:1/Description",
                          "events/ChildBranches:3/Name"]
    tracker = tmp_path / "translations/batches.tsv"
    assert "\t9\tdang-dich\t" in tracker.read_text(encoding="utf-8")
    assert generate(data, tmp_path) == [stale]


def test_reopening_a_completed_batch_never_gives_it_new_roots(tmp_path):
    data = {"events.json": [event(1, 2)]}
    original, = generate(data, tmp_path)
    save_batch(tmp_path / f"translations/vi/{original.id}.jsonl",
               [Entry(original.keys[0], unit_hash("fog fog"), "Sương", "final")])
    tsv = tmp_path / "translations/batches.tsv"
    tsv.write_text(tsv.read_text(encoding="utf-8").replace("cho-dich", "xong"),
                   encoding="utf-8")
    updated = {"events.json": [event(1, 4), event(2)]}
    stale, new = generate(updated, tmp_path)
    assert stale.id == original.id and stale.words == 4
    assert stale.keys == original.keys
    assert new.id != stale.id and new.contexts == ["events/root:2"]
    assert "\t4\tdang-dich\t" in tsv.read_text(encoding="utf-8")
    assert generate(updated, tmp_path) == [stale, new]


def test_insert_and_growth_during_translation_do_not_reassign_new_roots_to_active_batch(tmp_path):
    tracker = tmp_path / "translations/batches.tsv"
    original, = generate({"events.json": [event(2, 2), event(3, 2)]}, tmp_path, 4)
    tracker.write_text(tracker.read_text(encoding="utf-8").replace("cho-dich", "dang-dich"),
                       encoding="utf-8")
    updated = {"events.json": [event(1, 2), event(2, 2), event(3, 4)]}
    result = generate(updated, tmp_path, 4)
    first = next(b for b in result if b.id == original.id)
    assert first.contexts == ["events/root:2"]
    assert all(b.words <= 4 for b in result)
    assert Counter(k for b in result for k in b.keys) == Counter(units(updated).keys())
    assert generate(updated, tmp_path, 4) == result


def test_rejects_invalid_limits_and_duplicate_overrides(tmp_path):
    with pytest.raises(ValueError):
        split({"events.json": [event(1)]}, 0)
    base = tmp_path / "work/batches"
    base.mkdir(parents=True)
    (base / "overrides.tsv").write_text("context\tnhom\nevents/root:1\tA\nevents/root:1\tB\n",
                                        encoding="utf-8")
    with pytest.raises(ValueError, match="events/root:1"):
        generate({"events.json": [event(1)]}, tmp_path)
