"""Test `tools/build.py` bằng fixture giả lập (không dùng chữ gốc của game) và, nếu có, dữ liệu thật."""
import copy
import json
import re
from pathlib import Path

import pytest

import build
from build import BuildReport, build_addon
from common import iter_content_files, load_json
from store import Entry
from units import iter_units, merge_units

FIXTURES = Path(__file__).resolve().parent / "fixtures"
DRAFT_TOO = frozenset({"draft", "reviewed", "final"})
DANH_XUNG = "Danh xưng"


@pytest.mark.parametrize("problem", ["missing", "empty", "draft", "reviewed", "term"])
def test_closed_batch_cannot_silently_disappear(tmp_path, problem):
    root = tmp_path / "vi"
    root.mkdir()
    (tmp_path / "batches.tsv").write_text(
        "id\tnhom\twords\ttrang_thai\tdiem\tghi_chu\n"
        "lo-80\tnhom\t2\txong\t4/4/4/4/5\t\n", encoding="utf-8")
    if problem != "missing":
        row = dict(key="a", hash="0", vi="Đã dịch", status="final", note="")
        if problem == "term":
            row["note"] = "TERM? Garden => Khu Vườn"
        elif problem in ("reviewed", "draft"):
            row["status"] = problem
        (root / "lo-80.jsonl").write_text(
            "" if problem == "empty" else json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="lo-80"):
        build.load_build_store(root)


def test_only_closed_batches_need_all_final_rows(tmp_path):
    root = tmp_path / "vi"
    root.mkdir()
    (tmp_path / "batches.tsv").write_text(
        "id\tnhom\twords\ttrang_thai\tdiem\tghi_chu\n"
        "chot\tA\t2\txong\t4/4/4/4/5\t\n"
        "mo\tB\t2\tdang-dich\t\t\n", encoding="utf-8")
    for key, status in [("chot", "final"), ("mo", "draft"), ("thu-01", "final")]:
        (root / (key + ".jsonl")).write_text(
            json.dumps(dict(key=key, hash="0", vi="Đã dịch", status=status)), encoding="utf-8")
    assert set(build.load_build_store(root)) == {"chot", "mo", "thu-01"}


def load(name):
    return load_json(FIXTURES / name)


def both_fixtures():
    return {"qualities.json": load("qualities_mini.json"), "events.json": load("events_mini.json")}


def units_of(base):
    return merge_units(iter_units(name, data) for name, data in base.items())


def store_of(base, translations, status="reviewed"):
    """Kho dịch giả lập: hash đúng với câu gốc hiện tại của `base`."""
    units = units_of(base)
    return {key: Entry(key, units[key].hash, vi, status) for key, vi in translations.items()}


def read(out, rel):
    return json.loads((out / "zz_VietHoa" / rel).read_text(encoding="utf-8"))


def written(out):
    """Mọi file JSON build đã ghi, theo đường dẫn tương đối với `zz_VietHoa`."""
    root = out / "zz_VietHoa"
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*.json"))


def event(base, event_id):
    return next(e for e in base["events.json"] if e["Id"] == event_id)


# ---------------------------------------------------------------- Review Focus của plan

def test_translated_child_emits_whole_root_event(tmp_path):
    base = {"events.json": load("events_mini.json")}
    rep = build_addon(base, store_of(base, {"events/DefaultEvent:100/Description": "Dịch"}), tmp_path)
    ev = read(tmp_path, "entities/events.json")
    assert [e["Id"] for e in ev] == [1]
    branch = ev[0]["ChildBranches"][0]
    assert branch["DefaultEvent"]["Description"] == "Dịch"
    original = load("events_mini.json")[0]["ChildBranches"][0]
    assert branch["SuccessEvent"]["Description"] == original["SuccessEvent"]["Description"]
    assert rep == BuildReport(emitted={"events.json": 1}, applied=1, stale=0, skipped_status=0, dropped_token=[])


def test_emitted_root_keeps_every_field_and_key_order(tmp_path):
    base = {"events.json": load("events_mini.json")}
    build_addon(base, store_of(base, {"events/DefaultEvent:100/Description": "Dịch"}), tmp_path)
    expected = copy.deepcopy(base["events.json"][0])
    expected["ChildBranches"][0]["DefaultEvent"]["Description"] = "Dịch"
    out = read(tmp_path, "entities/events.json")[0]
    assert json.dumps(out, ensure_ascii=False) == json.dumps(expected, ensure_ascii=False)


def test_embedded_area_copies_all_translated(tmp_path):
    base = {"events.json": load("events_mini.json")}
    rep = build_addon(base, store_of(base, {"areas/root:5/Name": "Cảng A"}), tmp_path)
    ev = read(tmp_path, "entities/events.json")
    assert [e["Id"] for e in ev] == [1, 2]
    assert {e["MoveToArea"]["Name"] for e in ev} == {"Cảng A"}
    assert rep.applied == 1  # một mục dịch, áp cho hai bản sao


def test_renamed_quality_rewrites_tokens_in_untranslated_event(tmp_path):
    base = both_fixtures()
    rep = build_addon(base, store_of(base, {"qualities/root:900/Name": DANH_XUNG}), tmp_path)
    ev = read(tmp_path, "entities/events.json")
    ev2 = [e for e in ev if e["Id"] == 2][0]
    assert ev2["QualitiesAffected"][0]["ChangeByAdvanced"] == f"[q:{DANH_XUNG}]+1"
    assert f"[q:{DANH_XUNG}]" in ev2["Description"]
    assert ev2["ChildBranches"] == [] and ev2["Name"] == event(base, 2)["Name"]  # chữ chưa dịch giữ nguyên
    assert "[q:Addressed as]" not in json.dumps(ev, ensure_ascii=False)
    quality = read(tmp_path, "entities/qualities.json")
    assert [(q["Id"], q["Name"]) for q in quality] == [(900, DANH_XUNG)]  # 901 không đổi nên không xuất
    assert rep.emitted == {"qualities.json": 1, "events.json": 2}


def test_qb_token_is_rewritten_too(tmp_path):
    base = both_fixtures()
    base["events.json"][1]["Description"] = "See [qb:Addressed as] and [d:Else]."
    build_addon(base, store_of(base, {"qualities/root:900/Name": DANH_XUNG}), tmp_path)
    ev2 = [e for e in read(tmp_path, "entities/events.json") if e["Id"] == 2][0]
    assert ev2["Description"] == f"See [qb:{DANH_XUNG}] and [d:Else]."


def test_token_rewrite_is_a_single_pass(tmp_path):
    base = {
        "qualities.json": [{"Id": 1, "Name": "A"}, {"Id": 2, "Name": "B"}],
        "events.json": [{"Id": 7, "Name": "Evt", "Description": "[q:A] and [q:B]", "ChildBranches": []}],
    }
    store = store_of(base, {"qualities/root:1/Name": "B", "qualities/root:2/Name": "C"})
    build_addon(base, store, tmp_path)
    assert read(tmp_path, "entities/events.json")[0]["Description"] == "[q:B] and [q:C]"


def test_tiles_quality_name_field_rewritten(tmp_path):
    base = {"qualities.json": load("qualities_mini.json"), "Tiles.json": load("tiles_mini.json")}
    rep = build_addon(base, store_of(base, {"qualities/root:900/Name": DANH_XUNG}), tmp_path)
    tiles = read(tmp_path, "geography/Tiles.json")
    assert [t["Name"] for t in tiles] == ["mini_tile_group"]  # root Name là khoá tra cứu: giữ nguyên
    terrain = tiles[0]["Tiles"][0]["TerrainData"][0]
    assert terrain["QEffectOnEnter"] == {"QualityName": DANH_XUNG, "Amount": 1}
    assert terrain["QEffectOnExit"] == {"QualityName": "Secret Thing", "Amount": -1}
    assert rep.emitted == {"qualities.json": 1, "Tiles.json": 1}


def test_translated_name_keyed_file_keeps_root_name(tmp_path):
    base = {"Tiles.json": load("tiles_mini.json")}
    key = "Tiles/TerrainData:@mini_shoal/Description"
    rep = build_addon(base, store_of(base, {key: "Bãi cạn kéo lê keo tàu."}), tmp_path)
    tiles = read(tmp_path, "geography/Tiles.json")
    assert [t["Name"] for t in tiles] == ["mini_tile_group"]
    assert tiles[0]["Tiles"][0]["TerrainData"][0]["Description"] == "Bãi cạn kéo lê keo tàu."
    assert rep.emitted == {"Tiles.json": 1}


def test_name_keyed_root_name_change_aborts_and_keeps_old_build(tmp_path):
    base = {"qualities.json": load("qualities_mini.json"), "Tiles.json": load("tiles_mini.json")}
    base["Tiles.json"][1]["Name"] = "[q:Addressed as]"  # khoá tra cứu trùng token: viết lại sẽ đổi khoá
    old = tmp_path / "zz_VietHoa" / "entities" / "old.json"
    old.parent.mkdir(parents=True)
    old.write_text("[]", encoding="utf-8")
    with pytest.raises(AssertionError, match="Tiles.json"):
        build_addon(base, store_of(base, {"qualities/root:900/Name": DANH_XUNG}), tmp_path)
    assert old.exists()  # lỗi xảy ra trước khi xoá bản cũ


def test_name_keyed_nested_name_change_aborts_and_keeps_old_build(tmp_path):
    # R14: Name ở mọi cấp của file NAME_KEYED là định danh nội bộ, build không được đổi
    base = {"qualities.json": load("qualities_mini.json"), "Tiles.json": load("tiles_mini.json")}
    base["Tiles.json"][0]["Tiles"][0]["TerrainData"][0]["Name"] = "[q:Addressed as]"
    old = tmp_path / "zz_VietHoa" / "entities" / "old.json"
    old.parent.mkdir(parents=True)
    old.write_text("[]", encoding="utf-8")
    with pytest.raises(AssertionError, match="Tiles.json"):
        build_addon(base, store_of(base, {"qualities/root:900/Name": DANH_XUNG}), tmp_path)
    assert old.exists()


# ---------------------------------------------------------------- hash, status, token bị loại

def test_stale_and_draft_entries_not_applied(tmp_path):
    base = {"events.json": load("events_mini.json")}
    store = store_of(base, {"events/DefaultEvent:100/Description": "Dịch cũ"})
    store["events/DefaultEvent:100/Description"].hash = "000000000000"  # câu gốc đã đổi
    store.update(store_of(base, {"events/SuccessEvent:101/Name": "Nháp"}, status="draft"))
    rep = build_addon(base, store, tmp_path)
    assert (rep.applied, rep.stale, rep.skipped_status) == (0, 1, 1)
    assert rep.emitted == {"events.json": 0}
    assert written(tmp_path) == []


def test_draft_entries_apply_when_statuses_include_draft(tmp_path):
    base = {"events.json": load("events_mini.json")}
    store = store_of(base, {"events/SuccessEvent:101/Name": "Nháp"}, status="draft")
    rep = build_addon(base, store, tmp_path, DRAFT_TOO)
    assert rep.applied == 1 and rep.skipped_status == 0
    assert read(tmp_path, "entities/events.json")[0]["ChildBranches"][0]["SuccessEvent"]["Name"] == "Nháp"


@pytest.mark.parametrize("status", ["reviewed", "draft"])
@pytest.mark.parametrize(("persona_id", "vi"), [(77, "Khởi tạo"), (78, "PlayerInit")])
def test_build_rejects_player_init_name_change_and_keeps_old_addon(tmp_path, status, persona_id, vi):
    base = {"personas.json": [{"Id": 77, "Name": "PlayerInit"}, {"Id": 78, "Name": "The Captain"}]}
    key = f"personas/root:{persona_id}/Name"
    store = store_of(base, {key: vi}, status)
    old = tmp_path / "zz_VietHoa" / "old.json"
    old.parent.mkdir()
    old.write_text("[]", encoding="utf-8")
    statuses = DRAFT_TOO if status == "draft" else build.BUILD_STATUSES
    with pytest.raises(ValueError, match=key + ".*PlayerInit"):
        build_addon(base, store, tmp_path, statuses)
    assert old.exists()


def test_build_allows_player_init_description_and_other_persona_names(tmp_path):
    base = {"personas.json": [
        {"Id": 77, "Name": "PlayerInit", "Description": "An old hand"},
        {"Id": 78, "Name": "The Captain"},
    ]}
    key = "personas/root:77/Name"
    store = store_of(base, {
        key: "PlayerInit",
        "personas/root:77/Description": "Một tay lão luyện",
        "personas/root:78/Name": "Thuyền trưởng",
    })
    store[key].note = "GIU-NGUYEN"
    build_addon(base, store, tmp_path)
    assert read(tmp_path, "entities/personas.json") == [
        {"Id": 77, "Name": "PlayerInit", "Description": "Một tay lão luyện"},
        {"Id": 78, "Name": "Thuyền trưởng"},
    ]


def test_build_skips_stale_and_excluded_draft_player_init_name_changes(tmp_path):
    base = {"personas.json": [{"Id": 77, "Name": "PlayerInit"}]}
    key = "personas/root:77/Name"
    store = store_of(base, {key: "Khởi tạo"}, "draft")
    draft = build_addon(base, store, tmp_path)
    assert (draft.skipped_status, draft.emitted) == (1, {"personas.json": 0})
    store[key].hash = "0" * 12
    stale = build_addon(base, store, tmp_path, DRAFT_TOO)
    assert (stale.stale, stale.emitted) == (1, {"personas.json": 0})


def test_entries_for_unknown_keys_and_blank_vi_are_ignored(tmp_path):
    base = {"events.json": load("events_mini.json")}
    store = store_of(base, {"events/DefaultEvent:100/Description": "  "})
    store["events/root:999/Name"] = Entry("events/root:999/Name", "0" * 12, "Lạ", "final")
    rep = build_addon(base, store, tmp_path)
    assert (rep.applied, rep.stale, rep.skipped_status) == (0, 0, 0)
    assert rep.emitted == {"events.json": 0}


def test_entry_with_token_to_unrenamed_quality_is_dropped(tmp_path):
    base = both_fixtures()
    store = store_of(base, {"events/root:2/Description": f"Thư ký nhìn lên. [q:{DANH_XUNG}] {{x}} ông."})
    store.update(store_of(base, {"qualities/root:900/Name": DANH_XUNG}, status="draft"))
    rep = build_addon(base, store, tmp_path)
    assert rep.dropped_token == ["events/root:2/Description"]
    assert rep.applied == 0 and rep.skipped_status == 1
    assert rep.emitted == {"qualities.json": 0, "events.json": 0}  # event giữ nguyên tiếng Anh, không xuất


def test_entry_with_token_to_renamed_or_unrenamed_quality_is_kept(tmp_path):
    base = both_fixtures()
    store = store_of(base, {
        "qualities/root:900/Name": DANH_XUNG,
        "events/root:2/Description": f"Thư ký nhìn lên. [q:{DANH_XUNG}] {{x}} ông.",
        "events/root:1/Description": "Đèn chập chờn. [q:Secret Thing] chưa gọi tên.",
    })
    rep = build_addon(base, store, tmp_path)
    assert rep.dropped_token == [] and rep.applied == 3
    ev = {e["Id"]: e for e in read(tmp_path, "entities/events.json")}
    assert ev[2]["Description"] == f"Thư ký nhìn lên. [q:{DANH_XUNG}] {{x}} ông."
    assert ev[1]["Description"] == "Đèn chập chờn. [q:Secret Thing] chưa gọi tên."


def test_entry_keeping_old_name_of_renamed_quality_is_dropped(tmp_path):
    # check.py coi [q:tên cũ] là TOKEN_MISMATCH khi quality đã đổi tên; build cũng không áp mục đó
    base = both_fixtures()
    store = store_of(base, {
        "qualities/root:900/Name": DANH_XUNG,
        "events/root:2/Description": "Thư ký nhìn lên. [q:Addressed as] {x} ông.",
    })
    rep = build_addon(base, store, tmp_path)
    assert rep.dropped_token == ["events/root:2/Description"]


def test_draft_quality_name_and_token_apply_together_when_draft_included(tmp_path):
    base = both_fixtures()
    store = store_of(base, {
        "qualities/root:900/Name": DANH_XUNG,
        "events/root:2/Description": f"Thư ký nhìn lên. [q:{DANH_XUNG}] {{x}} ông.",
    }, status="draft")
    rep = build_addon(base, store, tmp_path, DRAFT_TOO)
    assert rep.dropped_token == [] and rep.applied == 2
    out = json.dumps(read(tmp_path, "entities/events.json"), ensure_ascii=False)
    assert "[q:Addressed as]" not in out  # đổi tên và viết lại token đi cùng nhau


def test_token_check_needs_the_qualities_file(tmp_path):
    base = {"events.json": load("events_mini.json")}  # không có qualities.json: không có gì để đối chiếu
    store = store_of(base, {"events/root:2/Description": "Thư ký nhìn lên. [q:Addressed as] {x} ông."})
    rep = build_addon(base, store, tmp_path)
    assert rep.dropped_token == [] and rep.applied == 1


# ---------------------------------------------------------------- token vốn đã sai trong câu gốc (R12)

def base_with_bad_token():
    """Event 2 có `[q:Addressed as:]` (dấu hai chấm thừa, không phải tên quality) như vài câu trong game thật."""
    base = both_fixtures()
    base["events.json"][1]["Description"] = "The clerk looks up. [q:Addressed as:] {x} you, he says."
    return base


BAD_KEY = "events/root:2/Description"


def test_token_already_invalid_in_source_is_carried_over(tmp_path):
    base = base_with_bad_token()
    vi = "Thư ký nhìn lên. [q:Addressed as:] {x} ông."
    rep = build_addon(base, store_of(base, {BAD_KEY: vi}), tmp_path)
    assert rep.dropped_token == [] and rep.applied == 1
    ev2 = [e for e in read(tmp_path, "entities/events.json") if e["Id"] == 2][0]
    assert ev2["Description"] == vi


def test_token_invalid_in_source_survives_a_quality_rename(tmp_path):
    base = base_with_bad_token()
    vi = "Thư ký nhìn lên. [q:Addressed as:] {x} ông."
    store = store_of(base, {BAD_KEY: vi, "qualities/root:900/Name": DANH_XUNG})
    rep = build_addon(base, store, tmp_path)
    assert rep.dropped_token == [] and rep.applied == 2
    ev2 = [e for e in read(tmp_path, "entities/events.json") if e["Id"] == 2][0]
    assert ev2["Description"] == vi  # tên "Addressed as:" không phải quality nên không bị viết lại
    assert ev2["QualitiesAffected"][0]["ChangeByAdvanced"] == f"[q:{DANH_XUNG}]+1"


@pytest.mark.parametrize("vi", [
    "Thư ký nhìn lên. [q:Typo] {x} ông.",                                 # tên lạ không có trong câu gốc
    "Thư ký nhìn lên. [qb:Typo] {x} ông.",                                # như trên, với [qb:...]
    "Thư ký nhìn lên. [q:Addressed as;] {x} ông.",                        # gõ sai token vốn đã sai
    "Thư ký nhìn lên. [qb:Addressed as:] {x} ông.",                       # đổi loại token (q -> qb)
    "Thư ký [q:Addressed as:] nhìn lên. [q:Addressed as:] {x} ông.",      # nhiều hơn số lần có trong câu gốc
])
def test_token_not_in_source_and_not_a_quality_is_dropped(tmp_path, vi):
    base = base_with_bad_token()
    rep = build_addon(base, store_of(base, {BAD_KEY: vi}), tmp_path)
    assert rep.dropped_token == [BAD_KEY] and rep.applied == 0
    assert rep.emitted == {"qualities.json": 0, "events.json": 0}


@pytest.mark.parametrize("src, vi", [
    ("Look [q:Typo] here.", "Nhìn [q:Typo] đây."),
    ("Look [qb:Typo] here.", "Nhìn [qb:Typo] đây."),
])
def test_invalid_token_kept_as_is_is_not_dropped_for_q_and_qb(tmp_path, src, vi):
    base = both_fixtures()
    base["events.json"][1]["Description"] = src
    rep = build_addon(base, store_of(base, {BAD_KEY: vi}), tmp_path)
    assert rep.dropped_token == [] and rep.applied == 1


def test_unknown_token_added_next_to_a_carried_over_one_is_still_dropped(tmp_path):
    base = base_with_bad_token()
    vi = "Thư ký nhìn lên. [q:Addressed as:] {x} [qb:Typo] ông."
    rep = build_addon(base, store_of(base, {BAD_KEY: vi}), tmp_path)
    assert rep.dropped_token == [BAD_KEY]


# ---------------------------------------------------------------- quality trùng tên gốc (R10)

def twin_base():
    return {
        "qualities.json": [
            {"Id": 1, "Name": "Twin", "Description": "First."},
            {"Id": 2, "Name": "Twin", "Description": "Second."},
            {"Id": 3, "Name": "Solo", "Description": "Third."},
        ],
        "events.json": [{
            "Id": 7, "Name": "Evt", "Description": "See [q:Twin] here.", "ChildBranches": [],
            "QualitiesAffected": [{"Id": 1, "ChangeByAdvanced": "[q:Twin]+1"}],
        }],
    }


def test_twin_qualities_with_same_translation_are_renamed_together(tmp_path):
    base = twin_base()
    store = store_of(base, {"qualities/root:1/Name": "Đôi", "qualities/root:2/Name": "Đôi"})
    rep = build_addon(base, store, tmp_path)
    assert [(q["Id"], q["Name"]) for q in read(tmp_path, "entities/qualities.json")] == [(1, "Đôi"), (2, "Đôi")]
    ev = read(tmp_path, "entities/events.json")[0]
    assert ev["Description"] == "See [q:Đôi] here."
    assert ev["QualitiesAffected"][0]["ChangeByAdvanced"] == "[q:Đôi]+1"
    assert rep.skipped_group == []


@pytest.mark.parametrize("twin_two, status, skipped", [
    (None, "reviewed", ["qualities/root:1/Name"]),                                    # thiếu bản dịch của quality 2
    ("Cặp", "reviewed", ["qualities/root:1/Name", "qualities/root:2/Name"]),          # hai bản dịch khác nhau
    ("Đôi", "draft", ["qualities/root:1/Name"]),                                      # quality 2 mới ở nháp
    ("  ", "reviewed", ["qualities/root:1/Name"]),                                    # bản dịch trống coi như chưa dịch
])
def test_twin_qualities_not_uniform_are_not_renamed(tmp_path, twin_two, status, skipped):
    base = twin_base()
    store = store_of(base, {"qualities/root:1/Name": "Đôi", "qualities/root:3/Name": "Đơn",
                            "events/root:7/Description": "Xem [q:Twin] ở đây."})
    if twin_two is not None:
        store.update(store_of(base, {"qualities/root:2/Name": twin_two}, status=status))
    rep = build_addon(base, store, tmp_path)
    assert [(q["Id"], q["Name"]) for q in read(tmp_path, "entities/qualities.json")] == [(3, "Đơn")]
    ev = read(tmp_path, "entities/events.json")
    assert ev[0]["Description"] == "Xem [q:Twin] ở đây."  # tên Anh còn nguyên nên token hợp lệ
    assert ev[0]["QualitiesAffected"][0]["ChangeByAdvanced"] == "[q:Twin]+1"  # không viết lại token
    assert rep.skipped_group == skipped and rep.dropped_token == []


def test_twin_qualities_with_stale_second_entry_are_not_renamed(tmp_path):
    base = twin_base()
    store = store_of(base, {"qualities/root:1/Name": "Đôi", "qualities/root:2/Name": "Đôi"})
    store["qualities/root:2/Name"].hash = "000000000000"
    rep = build_addon(base, store, tmp_path)
    assert rep.stale == 1 and rep.skipped_group == ["qualities/root:1/Name"]
    assert rep.emitted == {"qualities.json": 0, "events.json": 0}


# ---------------------------------------------------------------- tên quality đảo/va nhau (S1, S2)

SUPPLIES_DESC = "events/root:7/Description"
KEY_A, KEY_B = "qualities/root:1/Name", "qualities/root:2/Name"


def swap_base():
    """Quality A "Fuel", quality B "Supplies"; event 7 nhắc A, event 8 nhắc B (câu gốc)."""
    return {
        "qualities.json": [{"Id": 1, "Name": "Fuel"}, {"Id": 2, "Name": "Supplies"}],
        "events.json": [
            {"Id": 7, "Name": "Evt", "Description": "You have [q:Fuel] left.", "ChildBranches": [],
             "QualitiesAffected": [{"Id": 1, "ChangeByAdvanced": "[q:Fuel]+1"}]},
            {"Id": 8, "Name": "Other", "Description": "Check [q:Supplies].", "ChildBranches": []},
        ],
    }


def test_translated_string_is_not_renamed_after_being_applied(tmp_path):
    # S2: A "Fuel" -> "Supplies", B "Supplies" -> "Đồ tiếp tế", bản dịch Description giữ [q:Supplies] (trỏ A)
    base = swap_base()
    store = store_of(base, {KEY_A: "Supplies", KEY_B: "Đồ tiếp tế", SUPPLIES_DESC: "Bạn còn [q:Supplies]."})
    rep = build_addon(base, store, tmp_path)
    assert rep.dropped_token == [] and rep.applied == 3
    ev = {e["Id"]: e for e in read(tmp_path, "entities/events.json")}
    assert ev[7]["Description"] == "Bạn còn [q:Supplies]."  # chuỗi dịch giữ nguyên, không bị viết lại thành B
    assert ev[7]["QualitiesAffected"][0]["ChangeByAdvanced"] == "[q:Supplies]+1"  # logic Fuel -> Supplies (A)
    assert ev[8]["Description"] == "Check [q:Đồ tiếp tế]."  # chuỗi gốc nhắc B được viết lại
    assert {q["Id"]: q["Name"] for q in read(tmp_path, "entities/qualities.json")} == {1: "Supplies", 2: "Đồ tiếp tế"}


def test_build_refuses_when_renamed_quality_collides_with_unrenamed_one(tmp_path):
    # S1: B mới ở nháp nên không đổi tên khi build; A đổi thành "Supplies" => hai quality cùng tên
    base = swap_base()
    store = store_of(base, {KEY_A: "Supplies", SUPPLIES_DESC: "Bạn còn [q:Supplies]."})
    store.update(store_of(base, {KEY_B: "Đồ tiếp tế"}, status="draft"))
    old = tmp_path / "zz_VietHoa" / "entities" / "old.json"
    old.parent.mkdir(parents=True)
    old.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="Supplies") as exc:
        build_addon(base, store, tmp_path)
    assert KEY_A in str(exc.value) and KEY_B in str(exc.value)
    assert old.exists()  # từ chối trước khi xoá bản build cũ


def test_build_guard_allows_twins_renamed_alike_and_distinct_names(tmp_path):
    base = twin_base()
    store = store_of(base, {"qualities/root:1/Name": "Đôi", "qualities/root:2/Name": "Đôi"})
    build_addon(base, store, tmp_path)  # không raise: cùng tên gốc từ đầu
    build_addon(base, store_of(base, {"qualities/root:3/Name": "Đơn"}), tmp_path)


# ---------------------------------------------------------------- xuống dòng (R9) và khoá hậu tố

NEWLINE_KEY = "events/SuccessEvent:101/Description"  # câu gốc dùng \r\n
PLAIN_KEY = "events/DefaultEvent:100/Description"    # câu gốc không có xuống dòng


def success_description(out):
    return read(out, "entities/events.json")[0]["ChildBranches"][0]["SuccessEvent"]["Description"]


@pytest.mark.parametrize("vi, expected", [
    ("Ai đó vẫy.\n<b>Vẫy lại.</b>", "Ai đó vẫy.\r\n<b>Vẫy lại.</b>"),          # \n lẻ -> \r\n
    ("Ai đó vẫy.\r\n<b>Vẫy lại.</b>", "Ai đó vẫy.\r\n<b>Vẫy lại.</b>"),        # đã đúng: không thành \r\r\n
    ("Một.\r\nHai.\nBa.", "Một.\r\nHai.\r\nBa."),                              # trộn: chỉ sửa \n lẻ
])
def test_lone_newlines_become_crlf_when_source_uses_crlf(tmp_path, vi, expected):
    base = {"events.json": load("events_mini.json")}
    build_addon(base, store_of(base, {NEWLINE_KEY: vi}), tmp_path)
    assert success_description(tmp_path) == expected


def test_lone_newline_is_kept_when_source_has_no_crlf(tmp_path):
    base = {"events.json": load("events_mini.json")}
    build_addon(base, store_of(base, {PLAIN_KEY: "Đêm.\nLặng."}), tmp_path)
    child = read(tmp_path, "entities/events.json")[0]["ChildBranches"][0]
    assert child["DefaultEvent"]["Description"] == "Đêm.\nLặng."


def test_suffixed_key_applies_only_to_the_variant_it_names(tmp_path):
    # cùng khoá areas/root:5/Description nhưng hai câu gốc khác nhau: câu thứ hai mang hậu tố ~2
    base = {"events.json": [
        {"Id": 1, "Name": "One", "MoveToArea": {"Id": 5, "Name": "Port A", "Description": "First text."}},
        {"Id": 2, "Name": "Two", "MoveToArea": {"Id": 5, "Name": "Port A", "Description": "Second text."}},
    ]}
    assert "areas/root:5/Description~2" in units_of(base)
    build_addon(base, store_of(base, {"areas/root:5/Description~2": "Văn bản hai."}), tmp_path)
    ev = read(tmp_path, "entities/events.json")
    assert [(e["Id"], e["MoveToArea"]["Description"]) for e in ev] == [(2, "Văn bản hai.")]


# ---------------------------------------------------------------- tệp xuất ra

def test_output_is_utf8_without_bom(tmp_path):
    base = {"events.json": load("events_mini.json")}
    build_addon(base, store_of(base, {PLAIN_KEY: "Đêm nay lặng gió."}), tmp_path)
    raw = (tmp_path / "zz_VietHoa/entities/events.json").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert "Đêm nay lặng gió.".encode("utf-8") in raw  # ensure_ascii=False
    assert b"\\u" not in raw
    raw.decode("utf-8")


def test_files_go_to_the_subfolder_of_their_content_group(tmp_path):
    base = {"qualities.json": load("qualities_mini.json"), "Tiles.json": load("tiles_mini.json"),
            "events.json": load("events_mini.json")}
    build_addon(base, store_of(base, {"qualities/root:900/Name": DANH_XUNG}), tmp_path)
    assert written(tmp_path) == ["entities/events.json", "entities/qualities.json", "geography/Tiles.json"]


def test_rebuild_removes_old_addon_but_not_other_folders(tmp_path):
    stale_file = tmp_path / "zz_VietHoa" / "entities" / "old.json"
    stale_file.parent.mkdir(parents=True)
    stale_file.write_text("[]", encoding="utf-8")
    other = tmp_path / "aa_Other" / "entities" / "events.json"
    other.parent.mkdir(parents=True)
    other.write_text("[]", encoding="utf-8")
    base = {"events.json": load("events_mini.json")}
    build_addon(base, store_of(base, {PLAIN_KEY: "Đêm."}), tmp_path)
    assert not stale_file.exists() and other.exists()
    assert written(tmp_path) == ["entities/events.json"]


def test_empty_store_emits_nothing_but_still_creates_the_addon_folder(tmp_path):
    base = both_fixtures()
    rep = build_addon(base, {}, tmp_path)
    assert rep == BuildReport(emitted={"qualities.json": 0, "events.json": 0}, applied=0, stale=0,
                              skipped_status=0, dropped_token=[])
    assert (tmp_path / "zz_VietHoa").is_dir() and written(tmp_path) == []


def test_base_is_not_modified(tmp_path):
    base = both_fixtures()
    snapshot = copy.deepcopy(base)
    store = store_of(base, {"qualities/root:900/Name": DANH_XUNG, "areas/root:5/Name": "Cảng A"})
    build_addon(base, store, tmp_path)
    assert base == snapshot


def test_unknown_content_file_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="Mystery.json"):
        build_addon({"Mystery.json": []}, {}, tmp_path)


# ---------------------------------------------------------------- CLI

@pytest.fixture
def cli(tmp_path, monkeypatch):
    """Dựng một 'game' và kho dịch nhỏ trong tmp_path rồi trỏ các hằng của CLI vào đó."""
    data = tmp_path / "data"
    files = {"entities": {"qualities.json": "qualities_mini.json", "events.json": "events_mini.json"}}
    for sub, names in files.items():
        for name, fixture in names.items():
            (data / sub).mkdir(parents=True, exist_ok=True)
            (data / sub / name).write_text(json.dumps(load(fixture)), encoding="utf-8")
    base = both_fixtures()
    units = units_of(base)
    rows = [
        {"key": "qualities/root:900/Name", "hash": units["qualities/root:900/Name"].hash,
         "vi": DANH_XUNG, "status": "reviewed", "note": ""},
        {"key": "areas/root:5/Name", "hash": units["areas/root:5/Name"].hash,
         "vi": "Cảng A", "status": "draft", "note": ""},
    ]
    store_root = tmp_path / "translations" / "vi"
    store_root.mkdir(parents=True)
    (store_root / "mini.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setattr(build, "iter_content_files", lambda: [
        (sub, name, data / sub / name) for sub, names in files.items() for name in names])
    monkeypatch.setattr(build, "STORE_ROOT", store_root)
    monkeypatch.setattr(build, "OUT_DIR", tmp_path / "out")
    return tmp_path


def test_cli_builds_into_out_dir_and_prints_report(cli, capsys):
    assert build.main([]) == 0
    out = capsys.readouterr().out
    assert "events.json" in out and "qualities.json" in out
    ev = read(cli / "out", "entities/events.json")
    assert [e["MoveToArea"]["Name"] for e in ev] == ["Port A", "Port A"]  # areas/root:5/Name còn ở nháp
    assert f"[q:{DANH_XUNG}]" in json.dumps(ev, ensure_ascii=False)


def test_cli_include_draft_applies_draft_entries(cli, capsys):
    assert build.main(["--include-draft"]) == 0
    capsys.readouterr()
    assert {e["MoveToArea"]["Name"] for e in read(cli / "out", "entities/events.json")} == {"Cảng A"}


def test_cli_fails_when_translations_root_is_missing(cli, monkeypatch, capsys):
    monkeypatch.setattr(build, "STORE_ROOT", cli / "translations" / "khong-co")
    assert build.main([]) == 1
    err = capsys.readouterr().err
    assert "khong-co" in err
    assert not (cli / "out").exists()


def test_cli_fails_when_game_data_is_missing(cli, monkeypatch, capsys):
    monkeypatch.setattr(build, "iter_content_files", lambda: [])
    assert build.main([]) == 1
    assert "SUNLESS_DATA_DIR" in capsys.readouterr().err
    assert not (cli / "out").exists()


# ---------------------------------------------------------------- dữ liệu thật

def real_base():
    return {name: load_json(path) for _, name, path in iter_content_files()}


def root_label(root):
    return root.get("Id", root.get("Name"))


@pytest.mark.game
def test_real_empty_store_emits_nothing(tmp_path):
    base = real_base()
    rep = build_addon(base, {}, tmp_path)
    assert set(rep.emitted) == set(base) and sum(rep.emitted.values()) == 0
    assert (rep.applied, rep.stale, rep.skipped_status, rep.dropped_token) == (0, 0, 0, [])
    assert written(tmp_path) == []


@pytest.mark.game
def test_real_renamed_quality_rewrites_every_token(tmp_path):
    base = real_base()
    quality_id = next(q["Id"] for q in base["qualities.json"] if q.get("Name") == "Addressed as")
    key = f"qualities/root:{quality_id}/Name"
    store = store_of(base, {key: DANH_XUNG})
    rep = build_addon(base, store, tmp_path)

    old_tokens = ("[q:Addressed as]", "[qb:Addressed as]")
    new_tokens = (f"[q:{DANH_XUNG}]", f"[qb:{DANH_XUNG}]")
    for name, sub in (("events.json", "entities"), ("qualities.json", "entities")):
        dumps = {root_label(r): json.dumps(r, ensure_ascii=False) for r in base[name]}
        expected = {label for label, text in dumps.items() if any(t in text for t in old_tokens)}
        if name == "qualities.json":
            expected.add(quality_id)
        out = {root_label(r): r for r in read(tmp_path, f"{sub}/{name}")}
        assert set(out) == expected, name
        for label, root in out.items():
            text = json.dumps(root, ensure_ascii=False)
            assert not any(t in text for t in old_tokens), (name, label)
            if label != quality_id:  # trả token về tên cũ thì phải ra đúng object gốc
                restored = text.replace(new_tokens[0], old_tokens[0]).replace(new_tokens[1], old_tokens[1])
                assert restored == dumps[label], (name, label)
    assert rep.applied == 1 and rep.emitted["events.json"] > 0
    assert rep.emitted["qualities.json"] == 1
    assert sum(v for n, v in rep.emitted.items() if n not in ("events.json", "qualities.json")) == 0


@pytest.mark.game
def test_real_twin_qualities_need_every_member_translated_alike(tmp_path):
    base = real_base()
    names = [q["Name"] for q in base["qualities.json"] if isinstance(q.get("Name"), str)]
    twin_name = next(n for n in names if names.count(n) > 1)  # dữ liệu gốc có quality trùng tên
    twins = sorted(q["Id"] for q in base["qualities.json"] if q.get("Name") == twin_name)
    assert len(twins) >= 2
    keys = sorted(f"qualities/root:{i}/Name" for i in twins)
    for translated in (keys[:1], keys[:-1]):  # thiếu một hay nhiều thành viên đều không đổi tên
        part = build_addon(base, store_of(base, {k: "Tên thử" for k in translated}), tmp_path)
        assert sum(part.emitted.values()) == 0 and part.skipped_group == translated
    whole = build_addon(base, store_of(base, {k: "Tên thử" for k in keys}), tmp_path)
    renamed = {q["Id"]: q["Name"] for q in read(tmp_path, "entities/qualities.json")}
    assert renamed == {i: "Tên thử" for i in twins}
    assert whole.skipped_group == []


@pytest.mark.game
def test_real_tokens_already_invalid_in_source_do_not_block_translation(tmp_path):
    base = real_base()
    quality_names = {q["Name"] for q in base["qualities.json"] if isinstance(q.get("Name"), str)}
    units = units_of(base)
    bad = sorted(key for key, unit in units.items() for _, name in re.findall(r"\[(qb|q):([^\]]*)\]", unit.src)
                 if name not in quality_names)
    assert bad, "dữ liệu thật không còn token sai nào để thử"
    store = store_of(base, {key: "Dịch thử: " + units[key].src for key in bad})
    rep = build_addon(base, store, tmp_path)
    assert rep.dropped_token == [] and rep.applied == len(set(bad))

@pytest.mark.parametrize(("qid", "source"), [(102029, "Hull"), (102025, "Terror"), (111067, "Almost Safe"), (432, "Luck")])
def test_runtime_quality_name_is_retained_in_payload_and_references(tmp_path, qid, source):
    from check import check_all

    base = {"qualities.json": [{"Id": qid, "Name": source, "Description": "Text",
                                "LevelDescriptionText": "1|Level"}],
            "events.json": [{"Id": 1, "Description": f"Text [q:{source}] [qb:{source}]",
                             "QualitiesAffected": [{"QualityName": source}]}]}
    prefix = f"qualities/root:{qid}/"
    translated = f"Dịch [q:{source}] [qb:{source}]"
    store = store_of(base, {prefix + "Name": "Tên hiển thị", prefix + "Description": "Mô tả",
                            prefix + "LevelDescriptionText": "1|Bậc",
                            "events/root:1/Description": translated})
    original = copy.deepcopy((base, store))
    assert check_all(units_of(base), store, []) == []
    report = build_addon(base, store, tmp_path)
    assert report.retained_runtime_names == [prefix + "Name"]
    assert report.applied == 3
    assert read(tmp_path, "entities/qualities.json") == [
        {"Id": qid, "Name": source, "Description": "Mô tả", "LevelDescriptionText": "1|Bậc"}]
    ev = read(tmp_path, "entities/events.json")[0]
    assert ev["Description"] == translated
    assert ev["QualitiesAffected"][0]["QualityName"] == source
    assert (base, store) == original


@pytest.mark.parametrize(("qid", "source"), [
    (102968, "Forward"),
    (102966, "Deck"),
    (102964, "Bridge"),
    (102967, "Auxiliary"),
    (102904, "Engines"),
    (102965, "Aft"),
])
def test_ship_equipment_slot_name_is_retained_for_prefab_lookup(tmp_path, qid, source):
    base = {"qualities.json": [{"Id": qid, "Name": source, "Description": "Text"}]}
    key = f"qualities/root:{qid}/Name"
    store = store_of(base, {key: "Tên hiển thị",
                            f"qualities/root:{qid}/Description": "Mô tả"})

    report = build_addon(base, store, tmp_path)

    assert report.retained_runtime_names == [key]
    quality = read(tmp_path, "entities/qualities.json")[0]
    assert quality["Name"] == source
    assert quality["Description"] == "Mô tả"


def test_runtime_name_collision_checks_effective_names(tmp_path):
    from check import check_all

    base = {"qualities.json": [{"Id": 102029, "Name": "Hull"}, {"Id": 22, "Name": "Other"}]}
    name = "qualities/root:102029/Name"
    other = "qualities/root:22/Name"
    store = store_of(base, {name: "Tên", other: "Tên"})
    assert not check_all(units_of(base), store, [])
    assert build_addon(base, store, tmp_path).applied == 1
    store = store_of(base, {name: "Tên", other: "Hull"})
    assert "DUP_QUALITY_NAME" in {i.code for i in check_all(units_of(base), store, [])}
    with pytest.raises(ValueError):
        build_addon(base, store, tmp_path)


def test_localized_ui_label_is_invalid_as_a_runtime_token(tmp_path):
    from check import check_all

    base = {"qualities.json": [{"Id": 102029, "Name": "Hull"}],
            "events.json": [{"Id": 1, "Description": "Text [q:Hull] [qb:Hull]"}]}
    key = "events/root:1/Description"
    store = store_of(base, {"qualities/root:102029/Name": "Thân tàu", key: "Chữ [q:Thân tàu] [qb:Thân tàu]"})
    assert "TOKEN_MISMATCH" in {i.code for i in check_all(units_of(base), store, []) if i.key == key}
    report = build_addon(base, store, tmp_path)
    assert report.dropped_token == [key]
    assert report.applied == 0
    assert written(tmp_path) == []


@pytest.mark.parametrize(("qid", "source"), [(102029, "Another"), (987, "Hull")])
def test_runtime_name_rule_requires_matching_id_and_source(tmp_path, qid, source):
    base = {"qualities.json": [{"Id": qid, "Name": source}]}
    store = store_of(base, {f"qualities/root:{qid}/Name": "Tên"})
    report = build_addon(base, store, tmp_path)
    assert report.retained_runtime_names == []
    assert read(tmp_path, "entities/qualities.json") == [{"Id": qid, "Name": "Tên"}]
