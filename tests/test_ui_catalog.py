"""Kiểm bảng chữ giao diện độc lập với kho truyện."""
import base64
import json
import sys
import pytest

import ui_catalog
from common import GAME_DIR
from store import Entry
from ui_catalog import (Occurrence, compile_catalog, compile_global_catalog, compile_scoped_catalog,
                        index_sources, write_catalog, write_scoped_catalog)
from units import unit_hash


def example(src="A", vi="Á", status="final", note=""):
    key = "ui/" + unit_hash(src)
    return Entry(key, unit_hash(src), vi, status, note)


def test_index_keeps_repeated_locations_and_source_whitespace():
    result = index_sources([Occurrence("one:1", "A"), Occurrence("one:2", "A"),
                            Occurrence("two:3", "A ")])
    assert len(result) == 2
    assert result[example().key].locations == ["one:1", "one:2"]
    assert result[example("A ").key].src == "A "


def test_location_cannot_be_counted_twice():
    with pytest.raises(ValueError, match="trùng"):
        index_sources([Occurrence("one:1", "A"), Occurrence("one:1", "B")])


def test_compile_preserves_bom_free_multiline_table(tmp_path):
    source = "<i>A {0}</i>\r\nB\t"
    target = "<i>Á {0}</i>\r\nBê\t"
    e = example(source, target)
    sources = index_sources([Occurrence("one:1", source), Occurrence("one:2", source)])
    mapping = compile_catalog(sources, {e.key: e})
    dest = tmp_path / "labels.tsv"
    write_catalog(dest, mapping)
    pair = dest.read_bytes().rstrip(b"\n").split(b"\t")
    assert [base64.b64decode(x, validate=True).decode() for x in pair] == [source, target]


def test_scoped_catalog_writes_path_source_target_and_rejects_unscoped(tmp_path):
    sources = index_sources([Occurrence("asset/ui:1", "A"), Occurrence("dll/Game:2", "B")])
    a, b = example("A", "Á"), example("B", "Ƃ")
    rows, missing = compile_scoped_catalog(
        sources, {a.key: a, b.key: b},
        {"asset/ui:1": {"key": a.key, "path": "Menu/Choice"}},
        allow_unscoped=True)
    assert rows == [("Menu/Choice", "A", "Á")] and missing == [b.key]
    out = tmp_path / "scoped.tsv"
    write_scoped_catalog(out, rows)
    fields = out.read_bytes().rstrip(b"\n").split(b"\t")
    assert [base64.b64decode(x, validate=True).decode() for x in fields] == ["Menu/Choice", "A", "Á"]
    with pytest.raises(ValueError, match="DLL"):
        compile_scoped_catalog(sources, {a.key: a, b.key: b},
                               {"asset/ui:1": {"key": a.key, "path": "Menu/Choice"}})


def test_global_catalog_accepts_only_pure_ui_dll_literals():
    sources = index_sources([Occurrence("dll/Game:1", "A"), Occurrence("dll/Game:2", "B")])
    a, b = example("A", "Á"), example("B", "Ƃ")
    rows, skipped = compile_global_catalog(
        sources, {a.key: a, b.key: b},
        [{"key": a.key, "location": "dll/Game:1", "category": "ui"},
         {"key": b.key, "location": "dll/Game:2", "category": "mixed"}])
    assert rows == [("@global", "A", "Á")] and skipped == [b.key]


def test_global_catalog_skips_prefab_literals():
    entry = example("A", "Á")
    rows, skipped = compile_global_catalog(
        index_sources([Occurrence("asset/scene:1", "A")]), {entry.key: entry},
        [{"key": entry.key, "location": "asset/scene:1", "category": "ui"}])
    assert rows == [] and skipped == []


def test_global_catalog_preserves_dynamic_fields():
    source = "Ready {0}"
    entry = example(source, "Sẵn sàng {0}")
    rows, skipped = compile_global_catalog(
        index_sources([Occurrence("dll/Game:3", source)]), {entry.key: entry},
        [{"key": entry.key, "location": "dll/Game:3", "category": "ui"}])
    assert rows == [("@global", source, "Sẵn sàng {0}")] and skipped == []


@pytest.mark.parametrize("src,vi", [("A", ""), ("A", "A"), ("a\nb", "a b"),
                                    ("<b>A</b>", "<i>Á</i>"), ("{0} d", "{1} đ"),
                                    ("A", "a\u0301"), ("A {0} {0}", "B {0}"),
                                    ("<b><i>A</i></b>", "<b><i>Á</b></i>"),
                                    ("<b>A</b> <i>B</i>", "<i>Á</i> <b>Bê</b>"),
                                    ("A\n\nB\nC", "Á\nBê\n\nC"),
                                    ("A {name}", "Á"), ("A", "Á {custom}"),
                                    ("A {person.name}", "Á"), ("{0:} A", "Á"),
                                    ("A {0,+5}", "Á {1,+5}"), ("<s>A</s>", "Á"),
                                    ("A", "Á ftp://example.org/t"),
                                    ('<a href="https://example.org/">A</a>',
                                     '<a href="https://example.org/">Á</a>'),
                                    ("{0, 5} A", "{1, 5} Á"),
                                    ("<b>{0}</b> A", "<b>Á</b> {0}"),
                                    ("<b>A</i>", "<b>Á</i>")])
def test_reject_bad_translation(src, vi):
    e = example(src, vi)
    with pytest.raises(ValueError, match=e.hash):
        compile_catalog(index_sources([Occurrence("one:1", src)]), {e.key: e})


def test_ignores_unselected_code_and_kept_numbers_but_requires_all_prefabs():
    items = [Occurrence("asset/scene:1", "99"), Occurrence("dll/any:1", "debug")]
    keep = example("99", "99", note="GIU-NGUYEN")
    assert compile_catalog(index_sources(items), {keep.key: keep}) == {}
    with pytest.raises(ValueError, match="thiếu"):
        compile_catalog(index_sources(items), {})


def test_format_fields_can_reorder_within_a_run_and_preserve_literal_braces():
    src = "A {0, -5} {name} {{title}} {an example}"
    vi = "Á {name} {0, -5} {{tựa đề}} {ví dụ}"
    entry = example(src, vi)
    assert compile_catalog(index_sources([Occurrence("one:1", src)]), {entry.key: entry}) == {src: vi}


def test_copy_only_contact_data_from_installed_source():
    source = "<b>Label:</b> example@example.org"
    e = example(source, "<b>Nhãn:</b> {email}")
    sources = index_sources([Occurrence("asset/scene:1", source)])
    assert compile_catalog(sources, {e.key: e})[source] == "<b>Nhãn:</b> example@example.org"
    e.vi = "<b>Nhãn:</b> fake@example.org"
    with pytest.raises(ValueError):
        compile_catalog(sources, {e.key: e})


def test_partial_markup_fragments_can_be_validated_when_marked():
    opening = example("Your score is <b>", "Điểm của bạn là <b>", note="UI-PART")
    closing = example("</b> points", "</b> điểm", note="UI-PART")
    sources = index_sources([Occurrence("asset/scene:1", "Your score is <b>"),
                             Occurrence("asset/scene:2", "</b> points")])
    assert compile_catalog(sources, {opening.key: opening, closing.key: closing}) == {
        "Your score is <b>": "Điểm của bạn là <b>", "</b> points": "</b> điểm"
    }


def test_partial_markup_requires_explicit_marker():
    entry = example("</b> points", "</b> điểm")
    with pytest.raises(ValueError):
        compile_catalog(index_sources([Occurrence("asset/scene:1", "</b> points")]), {entry.key: entry})


def test_cannot_change_link_or_introduce_an_unbound_field():
    source = "Link: https://example.org/page"
    sources = index_sources([Occurrence("asset/scene:1", source)])
    e = example(source, "Địa chỉ: {url}")
    assert compile_catalog(sources, {e.key: e})[source] == "Địa chỉ: https://example.org/page"
    for target in ("Địa chỉ: {email}", "Địa chỉ: {url}{url}", "Địa chỉ: {{url}}",
                   "Địa chỉ: https://example.org/"):
        e.vi = target
        with pytest.raises(ValueError):
            compile_catalog(sources, {e.key: e})


def test_url_with_userinfo_is_only_one_contact():
    source = "Portal: https://user@example.org/path"
    entry = example(source, "Địa chỉ: {url}")
    assert compile_catalog(index_sources([Occurrence("one:1", source)]), {entry.key: entry}) == {
        source: "Địa chỉ: https://user@example.org/path",
    }


@pytest.mark.parametrize("change", ["hash", "status", "missing", "term"])
def test_reject_stale_unreviewed_or_orphan(change):
    e = example()
    if change == "hash":
        e.hash = "0" * 12
    elif change == "status":
        e.status = "draft"
    elif change == "term":
        e.note = "TERM? A => Á"
    rows = [] if change == "missing" else [Occurrence("one:1", "A")]
    with pytest.raises(ValueError, match=e.key):
        compile_catalog(index_sources(rows), {e.key: e})


@pytest.mark.parametrize("operation,location", [
    ("delete", "asset/scene:1"), ("change", "asset/scene:1"), ("add", "asset/scene:2"),
    ("delete", "dll/Game.dll:10"), ("change", "dll/Game.dll:10"), ("add", "dll/Game.dll:12"),
])
def test_baseline_matches_each_prefab_and_selected_heap_position(tmp_path, operation, location):
    selected = example()
    original = {"asset/scene:1": "A", "dll/Game.dll:10": "A", "dll/Game.dll:11": "B"}
    baseline = tmp_path / "ui-baseline.json"
    baseline.write_text(json.dumps({place: example(src).key for place, src in original.items()}),
                        encoding="utf-8")
    changed = dict(original)
    if operation == "delete":
        del changed[location]
    else:
        changed[location] = "A" if operation == "add" else "C"
    sources = index_sources(Occurrence(place, src) for place, src in changed.items())
    with pytest.raises(ValueError, match=location):
        ui_catalog.verify_baseline(baseline, sources, {selected.key: selected})


def test_baseline_ignores_unselected_heap_drift(tmp_path):
    selected = example()
    baseline = tmp_path / "ui-baseline.json"
    baseline.write_text(json.dumps({"dll/Game.dll:2": example("B").key, "dll/Game.dll:1": selected.key}),
                        encoding="utf-8")
    sources = index_sources([Occurrence("dll/Game.dll:1", "A"), Occurrence("dll/Game.dll:3", "C")])
    ui_catalog.verify_baseline(baseline, sources, {selected.key: selected})


def test_reject_duplicate_baseline_position(tmp_path):
    key = example().key
    baseline = tmp_path / "ui-baseline.json"
    baseline.write_text('{"asset/a:1":"' + key + '","asset/a:1":"' + key + '"}', encoding="utf-8")
    with pytest.raises(ValueError, match="asset/a:1"):
        ui_catalog.verify_baseline(baseline, index_sources([Occurrence("asset/a:1", "A")]), [key])


@pytest.mark.parametrize("command", ["extract", "build"])
def test_cli_requires_baseline_before_writing(tmp_path, monkeypatch, command):
    baseline = tmp_path / "absent.json"
    out = tmp_path / "labels.tsv"
    monkeypatch.setattr(ui_catalog, "extract_sources", lambda _: [Occurrence("asset/scene:1", "A")])
    monkeypatch.setattr(sys, "argv", ["ui_catalog.py", command, "--baseline", str(baseline),
                                     "--store", str(tmp_path), "--work", str(tmp_path), "--out", str(out)])
    with pytest.raises(FileNotFoundError, match=baseline.name):
        ui_catalog.main()
    assert not out.exists()
    assert not (tmp_path / "sources.jsonl").exists()

def test_method_literal_is_bound_to_approved_location_and_not_a_global_fragment():
    e = example("You take <b>", "Bạn nhận <b>", note="UI-PART")
    loc = "dll/Sunless.Game.dll:12"
    sources = index_sources([Occurrence(loc, "You take <b>")])
    site = {"location": loc, "key": e.key, "mode": "literal", "methods": "06000121,06000132"}
    rows = ui_catalog.compile_dll_catalog(sources, {e.key: e}, [site])
    assert rows == [("@il/Sunless.Game/06000121", "You take <b>", e.vi),
                    ("@il/Sunless.Game/06000132", "You take <b>", e.vi)]


def test_display_alias_does_not_patch_lookup_and_technical_rows_are_not_emitted():
    e = example("Open map", "Mở hải đồ")
    loc = "dll/Sunless.Game.dll:1"
    loc2 = "dll/Failbetter.Core.dll:4"
    sources = index_sources([Occurrence(loc, "Open map"), Occurrence(loc2, "Open map")])
    sites = [{"location": loc, "key": e.key, "mode": "render", "methods": ""},
             {"location": loc2, "key": e.key, "mode": "internal", "methods": ""}]
    assert ui_catalog.compile_dll_catalog(sources, {e.key:e}, sites) == [("@global", "Open map", e.vi)]


@pytest.mark.parametrize("mutation", ["key", "location", "methods", "status", "extra", "absent", "empty"])
def test_dll_manifest_rejects_stale_or_incomplete_scope(mutation):
    e = example("Gain {0}", "Nhận {0}")
    loc = "dll/Sunless.Game.dll:17"
    src = index_sources([Occurrence(loc, "Gain {0}")])
    site = {"location": loc, "key": e.key, "mode": "literal", "methods": "06000121"}
    rows = [site]
    if mutation == "key": site["key"] = example().key
    if mutation == "location": site["location"] = "dll/Other.dll:17"
    if mutation == "methods": site["methods"] = "06000000"
    if mutation == "status": e.status = "draft"
    if mutation == "extra": rows.append(site)
    if mutation == "absent": rows.clear()
    if mutation == "empty": site["methods"] = ""
    with pytest.raises(ValueError):
        ui_catalog.compile_dll_catalog(src, {e.key:e}, rows)


@pytest.mark.game
def test_patch_targets_reject_generic_methods():
    if not (GAME_DIR / "Sunless Sea_Data/Managed/Failbetter.Core.dll").is_file():
        pytest.skip("cần bản cài trò chơi")
    ui_catalog.verify_patch_targets(GAME_DIR, ui_catalog.read_dll_sites())
    # QAssocRequirementExtensions.Test<T> từng làm plugin gỡ toàn bộ bản vá khi khởi động.
    generic = {"location": "dll/Failbetter.Core.dll:291", "mode": "literal", "methods": "060006F3"}
    with pytest.raises(ValueError, match="060006F3"):
        ui_catalog.verify_patch_targets(GAME_DIR, [generic])


@pytest.mark.game
def test_patch_targets_reject_lookup_keys():
    if not (GAME_DIR / "Sunless Sea_Data/Managed/Sunless.Game.dll").is_file():
        pytest.skip("cần bản cài trò chơi")
    # Từng làm game lỗi khi cập cảng: ContextButton tra phím theo tên "Use".
    for text, methods in (("Use", "06000285"), ("Hull", "0600030A"), ("Hull", "060003BE"),
                          ("Hold", "0600032D"), ("Stack Item", "06000342"), ("empty", "0600021E")):
        entry = example(text)
        site = {"location": "dll/Sunless.Game.dll:1", "key": entry.key, "mode": "literal", "methods": methods}
        sources = {entry.key: ui_catalog.Source(text)}
        with pytest.raises(ValueError, match="làm khoá"):
            ui_catalog.verify_patch_targets(GAME_DIR, [site], sources)


def test_shown_names_table_is_valid_and_rejects_duplicates(tmp_path):
    names = ui_catalog.read_shown_names()
    assert names["@name", "Hull"] == "Thân Tàu"
    assert names["@place", "Saviour's Rocks"] == "Rạn Cứu Thế"
    path = tmp_path / "names.tsv"
    path.write_text("scope\ten\tvi\tghi_chu\n@name\tA\tB\t\n@name\tA\tC\t\n", encoding="utf-8")
    with pytest.raises(ValueError, match="trùng"):
        ui_catalog.read_shown_names(path)
