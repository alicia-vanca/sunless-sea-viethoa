"""Test `tools/check.py` bằng Unit/Entry/Term tự dựng (không dùng chữ gốc của game)."""
import json

import pytest

import check
from check import Issue, check_all, check_entry, quality_name_map
from glossary import Term
from store import Entry, save_batch
from units import Unit, unit_hash


def unit(key, src):
    field = key.rsplit("/", 1)[-1].split("~")[0]
    return Unit(key=key, file="events.json", field=field, src=src, hash=unit_hash(src),
                context=key.rsplit("/", 1)[0])


def entry(u, vi, status="draft"):
    return Entry(u.key, u.hash, vi, status)


def term(en, vi, trang_thai="approved", cam=()):
    return Term(en, vi, "danh từ", "", trang_thai, tuple(cam))


def codes(issues):
    return [i.code for i in issues]


def only(issues, code):
    found = [i for i in issues if i.code == code]
    assert len(found) == 1, issues
    return found[0]


def check_vi(src, vi, terms=(), name_map=None, key="events/root:1/Description"):
    u = unit(key, src)
    return check_entry(u, entry(u, vi), list(terms), name_map or {})


# ---------------------------------------------------------------- từng mã lỗi

def test_clean_translation_has_no_issues():
    assert check_vi("The sea is [q:Fuel] wide.\r\n<i>Go.</i> {x}", "Biển rộng [q:Fuel].\r\n<i>Đi.</i> {x}") == []


@pytest.mark.parametrize("vi", [
    "Nó đem may đến đấy!", "Được cái đem may.", "Mang lại <i>may</i> cho ta.",
    "Một chút may thôi.", "Bảy là số may.", "Kẻ kém may nhất.",
])
def test_warn_about_clipped_luck_phrases(vi):
    assert only(check_vi("Good luck.", vi), "CLIPPED_LUCK").level == "warn"


@pytest.mark.parametrize("vi", [
    "Dơi mang lại may mắn.", "Nó đem vận may đến.", "Đó là điềm may.",
    "Gặp may, may mà còn sống.", "Trong cái rủi có cái may.", "Thợ may đem vải đi may.",
    "Có chút may mắn.", "Bảy là con số may mắn.", "Mang may mắn về.", "Đem may áo.",
])
def test_natural_luck_and_sewing_phrases(vi):
    assert "CLIPPED_LUCK" not in codes(check_vi("Good luck.", vi))


def test_issue_is_a_plain_dataclass():
    issue = Issue("k", "error", "EMPTY", "msg")
    assert (issue.key, issue.level, issue.code, issue.msg) == ("k", "error", "EMPTY", "msg")


def test_token_renamed_by_name_map_is_ok():
    u = unit("events/root:1/Description", "You are [q:Addressed as].")
    e = Entry(u.key, u.hash, "Bạn là [q:Danh xưng].", "draft")
    assert codes(check_entry(u, e, [], {"Addressed as": "Danh xưng"})) == []


def test_token_dropped_is_error():
    u = unit("events/root:1/Description", "You are [q:Addressed as].")
    e = Entry(u.key, u.hash, "Bạn là thuyền trưởng.", "draft")
    issues = check_entry(u, e, [], {})
    assert "TOKEN_MISMATCH" in codes(issues)
    assert only(issues, "TOKEN_MISMATCH").level == "error"


def test_token_not_renamed_when_name_map_says_so_is_error():
    # name_map đổi tên nhưng bản dịch giữ tên cũ
    issues = check_vi("You are [q:Addressed as].", "Bạn là [q:Addressed as].", name_map={"Addressed as": "Danh xưng"})
    assert "TOKEN_MISMATCH" in codes(issues)


def test_unmapped_token_name_must_stay_unchanged():
    assert check_vi("Take [q:Fuel].", "Lấy [q:Fuel].", name_map={"Other": "Khác"}) == []
    assert "TOKEN_MISMATCH" in codes(check_vi("Take [q:Fuel].", "Lấy [q:Nhiên liệu].", name_map={"Other": "Khác"}))


def test_qb_token_is_mapped_too_and_kind_matters():
    assert check_vi("Has [qb:Fuel].", "Có [qb:Nhiên liệu].", name_map={"Fuel": "Nhiên liệu"}) == []
    assert "TOKEN_MISMATCH" in codes(check_vi("Has [qb:Fuel].", "Có [q:Nhiên liệu].", name_map={"Fuel": "Nhiên liệu"}))


def test_d_token_is_compared_verbatim_not_mapped():
    assert check_vi("At [d:Fuel].", "Tại [d:Fuel].", name_map={"Fuel": "Nhiên liệu"}) == []
    assert "TOKEN_MISMATCH" in codes(check_vi("At [d:Fuel].", "Tại [d:Nhiên liệu].", name_map={"Fuel": "Nhiên liệu"}))


def test_token_multiset_counts_repeats_and_ignores_order():
    assert check_vi("[q:A] and [q:B] and [q:A].", "[q:B] rồi [q:A] rồi [q:A].") == []
    assert "TOKEN_MISMATCH" in codes(check_vi("[q:A] and [q:A].", "[q:A] thôi."))
    assert "TOKEN_MISMATCH" in codes(check_vi("[q:A].", "[q:A] và [q:A]."))


def test_plain_brackets_are_not_tokens():
    assert check_vi("Hear [a rumour] now.", "Nghe [tin đồn] đi.") == []


def test_stale_hash_warns():
    u = unit("events/root:1/Name", "New text")
    issues = check_entry(u, Entry(u.key, "000000000000", "Chữ", "reviewed"), [], {})
    assert "STALE" in codes(issues)
    assert only(issues, "STALE").level == "warn"


def test_matching_hash_is_not_stale():
    assert "STALE" not in codes(check_vi("Some text", "Một ít chữ"))


def test_empty_is_error_and_stops_other_content_checks():
    u = unit("events/root:1/Description", "Take [q:Fuel] <b>now</b>.\r\n")
    for vi in ("", "  \r\n\t"):
        issues = check_entry(u, entry(u, vi), [], {})
        assert codes(issues) == ["EMPTY"]
        assert issues[0].level == "error"


def test_untranslated_is_error_when_src_has_letters():
    issues = check_vi("The sea.", "The sea.")
    assert codes(issues) == ["UNTRANSLATED"]
    assert issues[0].level == "error"


def test_same_text_without_letters_is_not_untranslated():
    assert check_vi("123 ... {x}", "123 ... {x}") == []  # chữ trong placeholder không tính
    assert check_vi("<i>[q:Fuel]</i>", "<i>[q:Fuel]</i>") == []  # chỉ thẻ + token: không có gì để dịch
    assert codes(check_vi("<i>Fuel</i>", "<i>Fuel</i>")) == ["UNTRANSLATED"]


def test_unicode_letters_count_as_letters():
    assert codes(check_vi("Ångström", "Ångström")) == ["UNTRANSLATED"]


def test_tag_mismatch_is_error():
    issues = check_vi("<i>Stay.</i>", "Ở lại.")
    assert only(issues, "TAG_MISMATCH").level == "error"
    assert "TAG_MISMATCH" in codes(check_vi("<i>Stay.</i>", "<i>Ở lại.<i>"))
    assert "TAG_MISMATCH" in codes(check_vi("Stay.", "<b>Ở lại.</b>"))


def test_tag_multiset_ignores_order_but_counts():
    assert check_vi("<b>A</b> <i>B</i>", "<i>Bê</i> <b>A</b>") == []
    assert "TAG_MISMATCH" in codes(check_vi("<i>A</i> <i>B</i>", "<i>Á</i> Bê"))


def test_tag_with_attributes_compared_verbatim():
    assert check_vi("<color=#fff>Bright</color>", "<color=#fff>Sáng</color>") == []
    assert "TAG_MISMATCH" in codes(check_vi("<color=#fff>Bright</color>", "<color=#000>Sáng</color>"))


def test_newline_mismatch_is_error():
    issues = check_vi("One.\r\nTwo.", "Một. Hai.")
    assert only(issues, "NEWLINE_MISMATCH").level == "error"
    assert "NEWLINE_MISMATCH" in codes(check_vi("One.\nTwo.", "Một.\n\nHai."))


def test_newline_count_matches_regardless_of_crlf_or_lf():
    assert check_vi("One.\r\nTwo.", "Một.\nHai.") == []


def test_placeholder_mismatch_is_error():
    issues = check_vi("Deals {x} damage.", "Gây sát thương.")
    assert only(issues, "PLACEHOLDER_MISMATCH").level == "error"
    assert "PLACEHOLDER_MISMATCH" in codes(check_vi("Deals {x} damage.", "Gây {y} sát thương."))
    assert "PLACEHOLDER_MISMATCH" in codes(check_vi("{x} and {y}", "{x} và {x}"))
    assert check_vi("{x} and {y}", "{y} và {x}") == []


def test_glossary_miss_warns_for_approved_term_only():
    terms = [term("Zee", "Biển Zee")]
    issues = check_vi("The Zee is wide.", "Biển rộng lắm.", terms)
    assert only(issues, "GLOSSARY_MISS").level == "warn"
    assert check_vi("The Zee is wide.", "Biển Zee rộng lắm.", terms) == []


def test_glossary_miss_ignores_proposed_terms_and_terms_absent_from_src():
    assert check_vi("The Zee is wide.", "Biển rộng lắm.", [term("Zee", "Biển Zee", "proposed")]) == []
    assert check_vi("The sea is wide.", "Biển rộng lắm.", [term("Zee", "Biển Zee")]) == []


def test_glossary_miss_is_case_and_unicode_form_insensitive():
    import unicodedata
    terms = [term("Zee", "biển Zee")]
    assert check_vi("The Zee is wide.", "Biển Zee rộng lắm.", terms) == []
    nfd = unicodedata.normalize("NFD", "Biển Zee rộng lắm.")
    assert check_vi("The Zee is wide.", nfd, terms) == []


def test_glossary_miss_reports_each_missing_term():
    terms = [term("Zee", "Biển Zee"), term("Captain", "Thuyền trưởng")]
    issues = check_vi("Captain of the Zee.", "Người cầm lái ngoài khơi.", terms)
    assert codes(issues).count("GLOSSARY_MISS") == 2


def test_forbidden_term_is_error():
    terms = [term("Captain", "Thuyền trưởng", cam=("đội trưởng", "cơ trưởng"))]
    issues = check_vi("The Captain speaks.", "Thuyền trưởng nói, đội trưởng lặng thinh.", terms)
    assert only(issues, "FORBIDDEN_TERM").level == "error"
    assert codes(check_vi("The Captain speaks.", "Thuyền trưởng nói.", terms)) == []


def test_forbidden_term_needs_term_matched_in_src_and_approved():
    cam = ("đội trưởng",)
    assert check_vi("The sea speaks.", "Đội trưởng nói.", [term("Captain", "Thuyền trưởng", cam=cam)]) == []
    assert "FORBIDDEN_TERM" not in codes(
        check_vi("The Captain speaks.", "Đội trưởng nói.", [term("Captain", "Thuyền trưởng", "proposed", cam)]))


def test_forbidden_term_is_case_insensitive_and_respects_word_boundaries():
    terms = [term("Captain", "Thuyền trưởng", cam=("đội",))]
    assert "FORBIDDEN_TERM" in codes(check_vi("The Captain speaks.", "Thuyền trưởng và Đội nói.", terms))
    assert "FORBIDDEN_TERM" not in codes(check_vi("The Captain speaks.", "Thuyền trưởng nói đội_hình.", terms))


def test_english_leftover_needs_two_listed_words():
    issues = check_vi("Hello there.", "Bạn is going to the sea.")
    assert only(issues, "ENGLISH_LEFTOVER").level == "warn"
    assert "ENGLISH_LEFTOVER" not in codes(check_vi("Hello there.", "Chào bạn of Zee."))
    assert "ENGLISH_LEFTOVER" in codes(check_vi("Hello there.", "THE sea AND you"))


def test_english_leftover_uses_word_boundaries():
    assert check_vi("Hello there.", "Lý thuyết theory, tower, island, bandit, tomorrow.") == []


def test_english_leftover_ignores_tokens_tags_and_placeholders():
    src = "Hello [q:Sum of the Parts] <the=1>there{the}."
    assert check_vi(src, "Chào [q:Sum of the Parts] <the=1>bạn{the}.") == []


def test_teaser_long_warns_over_70_characters():
    key = "events/root:1/Teaser"
    u = unit(key, "A teaser.")
    assert codes(check_entry(u, entry(u, "ă" * 71), [], {})) == ["TEASER_LONG"]
    assert only(check_entry(u, entry(u, "ă" * 71), [], {}), "TEASER_LONG").level == "warn"
    assert check_entry(u, entry(u, "ă" * 70), [], {}) == []


def test_teaser_length_counts_composed_characters():
    import unicodedata
    u = unit("events/root:1/Teaser", "A teaser.")
    decomposed = unicodedata.normalize("NFD", "ế" * 70)
    assert len(decomposed) > 70
    assert check_entry(u, entry(u, decomposed), [], {}) == []


def test_other_fields_may_exceed_70_characters():
    assert check_vi("A description.", "ă" * 200) == []


# ---------------------------------------------------------------- check_all (toàn cục)

def test_unknown_key_is_error():
    u = unit("events/root:1/Name", "Start")
    issues = check_all({u.key: u}, {"events/root:99/Name": Entry("events/root:99/Name", "h", "Khác", "draft")}, [])
    assert codes(issues) == ["UNKNOWN_KEY"]
    assert issues[0].level == "error" and issues[0].key == "events/root:99/Name"


def test_check_all_runs_check_entry_on_known_keys_in_key_order():
    a, b = unit("events/root:1/Name", "Start"), unit("events/root:2/Name", "Next")
    store = {b.key: entry(b, ""), a.key: entry(a, "")}
    issues = check_all({a.key: a, b.key: b}, store, [])
    assert [(i.key, i.code) for i in issues] == [(a.key, "EMPTY"), (b.key, "EMPTY")]


def test_check_all_on_clean_store_is_empty():
    a = unit("events/root:1/Name", "Start")
    assert check_all({a.key: a}, {a.key: entry(a, "Khởi đầu")}, []) == []


def test_untranslated_units_are_not_reported_as_missing():
    a, b = unit("events/root:1/Name", "Start"), unit("events/root:2/Name", "Next")
    assert check_all({a.key: a, b.key: b}, {a.key: entry(a, "Khởi đầu")}, []) == []


def quality_world():
    q = unit("qualities/root:900/Name", "Addressed as")
    ev = unit("events/root:1/Description", "You are [q:Addressed as].")
    return q, ev


def test_check_all_renames_tokens_using_quality_translations_from_the_store():
    q, ev = quality_world()
    store = {q.key: entry(q, "Danh xưng", "reviewed"), ev.key: entry(ev, "Bạn là [q:Danh xưng].")}
    assert check_all({q.key: q, ev.key: ev}, store, []) == []
    draft = {q.key: entry(q, "Danh xưng", "draft"), ev.key: entry(ev, "Bạn là [q:Danh xưng].")}
    assert codes(check_all({q.key: q, ev.key: ev}, draft, [])) == ["TOKEN_NOT_BUILDABLE"]  # không phải TOKEN_MISMATCH


def test_check_all_requires_old_token_name_when_quality_is_untranslated():
    q, ev = quality_world()
    store = {ev.key: entry(ev, "Bạn là [q:Danh xưng].")}
    assert codes(check_all({q.key: q, ev.key: ev}, store, [])) == ["TOKEN_MISMATCH"]


def test_duplicate_quality_names_after_translation():
    q1, q2 = unit("qualities/root:1/Name", "Secrets"), unit("qualities/root:2/Name", "Whispers")
    store = {q1.key: entry(q1, "Bí mật"), q2.key: entry(q2, "Bí mật")}
    issues = check_all({q1.key: q1, q2.key: q2}, store, [])
    assert codes(issues) == ["DUP_QUALITY_NAME"]
    assert issues[0].level == "error"
    assert issues[0].key == q1.key and q2.key in issues[0].msg


def test_translated_name_colliding_with_untranslated_english_name_is_duplicate():
    q1, q2 = unit("qualities/root:1/Name", "Secrets"), unit("qualities/root:2/Name", "Whispers")
    issues = check_all({q1.key: q1, q2.key: q2}, {q1.key: entry(q1, "Whispers")}, [])
    assert "DUP_QUALITY_NAME" in codes(issues)


def test_distinct_quality_names_are_fine():
    q1, q2 = unit("qualities/root:1/Name", "Secrets"), unit("qualities/root:2/Name", "Whispers")
    store = {q1.key: entry(q1, "Bí mật"), q2.key: entry(q2, "Lời thì thầm")}
    assert check_all({q1.key: q1, q2.key: q2}, store, []) == []


def test_source_duplicates_that_translation_did_not_create_are_ignored():
    # dữ liệu gốc đã có hai quality trùng tên (có thật trong game): không phải lỗi của bản dịch
    q1, q2 = unit("qualities/root:1/Name", "Twin"), unit("qualities/root:2/Name", "Twin")
    assert check_all({q1.key: q1, q2.key: q2}, {}, []) == []
    store = {q1.key: entry(q1, "Song sinh"), q2.key: entry(q2, "Song sinh")}
    assert check_all({q1.key: q1, q2.key: q2}, store, []) == []


def collision_world():
    a, b = unit("qualities/root:1/Name", "Fuel"), unit("qualities/root:2/Name", "Supplies")
    return a, b, {a.key: a, b.key: b}


@pytest.mark.parametrize("status_b", ["draft", "reviewed", "final"])
def test_quality_translated_to_another_quality_english_name_is_a_collision(status_b):
    # S1/S2: A "Fuel" -> "Supplies" trùng tên gốc của B "Supplies" (B đã/chưa dịch, status nào cũng báo)
    a, b, units = collision_world()
    issues = check_all(units, {a.key: entry(a, "Supplies"), b.key: entry(b, "Đồ tiếp tế", status_b)}, [])
    found = only(issues, "QUALITY_NAME_COLLISION")
    assert found.level == "error" and found.key == a.key and b.key in found.msg
    assert "DUP_QUALITY_NAME" not in codes(issues)  # B đã dịch nên không trùng sau dịch: chỉ va tên gốc


def test_collision_with_untranslated_quality_reports_both_codes():
    a, b, units = collision_world()
    assert sorted(codes(check_all(units, {a.key: entry(a, "Supplies")}, []))) == [
        "DUP_QUALITY_NAME", "QUALITY_NAME_COLLISION"]


def test_collision_ignores_stale_untranslated_and_non_quality_entries():
    a, b, units = collision_world()
    assert codes(check_all(units, {a.key: Entry(a.key, "000000000000", "Supplies", "draft")}, [])) == ["STALE"]
    ev, other = unit("events/root:1/Name", "Fuel"), unit("events/root:2/Name", "Supplies")
    assert check_all({ev.key: ev, other.key: other}, {ev.key: entry(ev, "Supplies")}, []) == []


def test_collision_exempts_twins_sharing_the_same_english_name():
    t1, t2 = twins()
    # dịch cả hai thành chính tên Anh (GIU-NGUYEN) không va gì: các quality cùng tên gốc là cùng một nhóm
    store = {t.key: Entry(t.key, t.hash, "Twin", "draft", "GIU-NGUYEN") for t in (t1, t2)}
    assert check_all({t1.key: t1, t2.key: t2}, store, []) == []


def test_collision_respects_only_scope():
    a, b, units = collision_world()
    c = unit("qualities/root:3/Name", "Elsewhere")
    units[c.key] = c
    store = {a.key: entry(a, "Supplies")}
    assert "QUALITY_NAME_COLLISION" in codes(check_all(units, store, [], only={b.key}))
    assert "QUALITY_NAME_COLLISION" not in codes(check_all(units, store, [], only={c.key}))


def test_stale_quality_translation_does_not_count_for_duplicates_or_name_map():
    q1, q2 = unit("qualities/root:1/Name", "Secrets"), unit("qualities/root:2/Name", "Whispers")
    stale = Entry(q1.key, "000000000000", "Whispers", "draft")
    units = {q1.key: q1, q2.key: q2}
    assert codes(check_all(units, {q1.key: stale}, [])) == ["STALE"]
    assert quality_name_map(units, {q1.key: stale}) == {}


def test_non_quality_names_are_not_checked_for_duplicates():
    a, b = unit("events/root:1/Name", "One"), unit("events/root:2/Name", "Two")
    store = {a.key: entry(a, "Cùng tên"), b.key: entry(b, "Cùng tên")}
    assert check_all({a.key: a, b.key: b}, store, []) == []


def test_inconsistent_tm_warns_once_per_source():
    a, b, c = (unit(f"events/root:{n}/Description", "Same line.") for n in (1, 2, 3))
    store = {a.key: entry(a, "Cùng một dòng."), b.key: entry(b, "Một dòng giống nhau."), c.key: entry(c, "Cùng một dòng.")}
    issues = check_all({u.key: u for u in (a, b, c)}, store, [])
    assert codes(issues) == ["INCONSISTENT_TM"]
    assert issues[0].level == "warn" and issues[0].key == a.key
    assert b.key in issues[0].msg and c.key in issues[0].msg


def test_consistent_tm_and_different_sources_are_fine():
    a, b, c = unit("events/root:1/Description", "Same."), unit("events/root:2/Description", "Same."), \
        unit("events/root:3/Description", "Other.")
    store = {a.key: entry(a, "Giống."), b.key: entry(b, "Giống."), c.key: entry(c, "Khác.")}
    assert check_all({u.key: u for u in (a, b, c)}, store, []) == []


def test_inconsistent_tm_ignores_stale_and_empty_entries():
    a, b, c = (unit(f"events/root:{n}/Description", "Same line.") for n in (1, 2, 3))
    store = {a.key: entry(a, "Cùng một dòng."), b.key: Entry(b.key, "000000000000", "Bản cũ.", "draft"),
             c.key: entry(c, "")}
    assert sorted(codes(check_all({u.key: u for u in (a, b, c)}, store, []))) == ["EMPTY", "STALE"]


def test_check_all_passes_terms_to_entries():
    a = unit("events/root:1/Description", "The Zee is wide.")
    issues = check_all({a.key: a}, {a.key: entry(a, "Biển rộng.")}, [term("Zee", "Biển Zee")])
    assert codes(issues) == ["GLOSSARY_MISS"]


def test_check_all_only_limits_per_entry_issues():
    a, b = unit("events/root:1/Name", "Start"), unit("events/root:2/Name", "Next")
    store = {a.key: entry(a, ""), b.key: entry(b, "")}
    issues = check_all({a.key: a, b.key: b}, store, [], only={b.key})
    assert [(i.key, i.code) for i in issues] == [(b.key, "EMPTY")]


def test_check_all_only_keeps_global_issues_that_involve_the_selection():
    q1, q2, q3 = (unit(f"qualities/root:{n}/Name", s) for n, s in ((1, "A"), (2, "B"), (3, "C")))
    d1, d2 = unit("events/root:1/Description", "Same."), unit("events/root:2/Description", "Same.")
    units = {u.key: u for u in (q1, q2, q3, d1, d2)}
    store = {q1.key: entry(q1, "Trùng"), q2.key: entry(q2, "Trùng"), q3.key: entry(q3, "Riêng"),
             d1.key: entry(d1, "Một."), d2.key: entry(d2, "Hai.")}
    assert sorted(codes(check_all(units, store, []))) == ["DUP_QUALITY_NAME", "INCONSISTENT_TM"]
    issues = check_all(units, store, [], only={q2.key, q3.key})
    assert [(i.code, i.key) for i in issues] == [("DUP_QUALITY_NAME", q2.key)]  # khoá đầu trong phần được chọn
    assert codes(check_all(units, store, [], only={q3.key})) == []
    assert [(i.code, i.key) for i in check_all(units, store, [], only={d2.key})] == [("INCONSISTENT_TM", d2.key)]


# ---------------------------------------------------------------- LEVEL_FORMAT (N|chữ~N|chữ)

LEVEL_SRC = "1|Barely afloat~2|Steady on the swell~10|Soaring"


def check_level(field, vi, src=LEVEL_SRC):
    return check_vi(src, vi, key=f"qualities/root:5/{field}")


@pytest.mark.parametrize("field", ["LevelDescriptionText", "ChangeDescriptionText"])
def test_level_format_accepts_same_numbers_in_same_order(field):
    assert check_level(field, "1|Chênh vênh~2|Vững vàng trên sóng~10|Bay bổng") == []


@pytest.mark.parametrize("field", ["LevelDescriptionText", "ChangeDescriptionText"])
@pytest.mark.parametrize("vi", [
    "1|Chênh vênh~2|Vững vàng",                                   # thiếu đoạn
    "1|Chênh vênh~2|Vững vàng~10|Bay bổng~11|Thừa",                # thừa đoạn
    "1|Chênh vênh~3|Vững vàng~10|Bay bổng",                       # đổi số
    "2|Vững vàng~1|Chênh vênh~10|Bay bổng",                       # đổi thứ tự
    "1|Chênh vênh~2|Vững vàng~10|",                               # đoạn trống
    "1|Chênh vênh~2|   ~10|Bay bổng",                             # đoạn toàn khoảng trắng
    "1|Chênh vênh~2 Vững vàng~10|Bay bổng",                       # thiếu '|'
    "1|Chênh vênh, 2|Vững vàng, 10|Bay bổng",                     # sai dấu ngăn cách
    "Chênh vênh~Vững vàng~Bay bổng",                              # mất số
    "1|Chênh vênh~a|Vững vàng~10|Bay bổng",                       # số không phải chữ số
])
def test_level_format_rejects_broken_structure(field, vi):
    issues = check_level(field, vi)
    assert "LEVEL_FORMAT" in codes(issues)
    assert only(issues, "LEVEL_FORMAT").level == "error"


def test_level_format_only_applies_to_the_two_level_fields():
    assert check_vi("1|Plain~2|Text", "Chữ thường.", key="qualities/root:5/Description") == []


def test_level_format_allows_empty_vi_segment_only_if_src_segment_is_empty():
    src = "0|~1|Something"
    assert check_level("ChangeDescriptionText", "0|~1|Một thứ", src=src) == []
    assert "LEVEL_FORMAT" in codes(check_level("ChangeDescriptionText", "0|~1|", src=src))


def test_level_format_reports_the_mismatch_without_quoting_text():
    found = only(check_level("LevelDescriptionText", "1|Chênh vênh~3|Vững vàng~10|Bay bổng"), "LEVEL_FORMAT")
    assert "Chênh" not in found.msg and "Barely" not in found.msg
    assert "1" in found.msg and "3" in found.msg


# ---------------------------------------------------------------- TOKEN_NOT_BUILDABLE (build sẽ bỏ mục)

def buildable_world():
    q, ev = quality_world()
    return q, ev, {q.key: q, ev.key: ev}


@pytest.mark.parametrize("kind", ["q", "qb"])
def test_token_to_a_draft_quality_name_warns_not_buildable(kind):
    q = unit("qualities/root:900/Name", "Addressed as")
    ev = unit("events/root:1/Description", f"You are [{kind}:Addressed as].")
    store = {q.key: entry(q, "Danh xưng", "draft"), ev.key: entry(ev, f"Bạn là [{kind}:Danh xưng].", "reviewed")}
    issues = check_all({q.key: q, ev.key: ev}, store, [])
    found = only(issues, "TOKEN_NOT_BUILDABLE")
    assert issues == [found] and found.level == "warn" and found.key == ev.key
    assert f"[{kind}:Danh xưng]" in found.msg and q.key in found.msg


def test_token_to_a_reviewed_or_final_quality_name_is_buildable():
    q, ev, units = buildable_world()
    for status in ("reviewed", "final"):
        store = {q.key: entry(q, "Danh xưng", status), ev.key: entry(ev, "Bạn là [q:Danh xưng].", "draft")}
        assert check_all(units, store, []) == []


def test_token_not_buildable_ignores_names_that_are_not_pending_translations():
    q, ev, units = buildable_world()
    # tên gốc còn dùng (quality chưa dịch) hoặc token không phải quality nào: không phải việc của cảnh báo này
    assert check_all(units, {ev.key: entry(ev, "Bạn là [q:Addressed as].")}, []) == []
    lone = unit("events/root:2/Description", "Look [q:Typo].")
    assert check_all({lone.key: lone}, {lone.key: entry(lone, "Nhìn [q:Typo].")}, []) == []


def test_token_not_buildable_respects_only_scope_and_d_tokens():
    q, ev, units = buildable_world()
    d = unit("events/root:3/Description", "At [d:Addressed as].")
    units[d.key] = d
    store = {q.key: entry(q, "Danh xưng", "draft"), ev.key: entry(ev, "Bạn là [q:Danh xưng]."),
             d.key: entry(d, "Tại [d:Addressed as].")}
    assert [i.code for i in check_all(units, store, [])] == ["TOKEN_NOT_BUILDABLE"]
    assert check_all(units, store, [], only={d.key}) == []


# ---------------------------------------------------------------- BAD_QUALITY_NAME

@pytest.mark.parametrize("vi", ["Danh [xưng]", "Danh xưng]", "[Danh xưng", " Danh xưng", "Danh xưng ", "Danh xưng\n", "\tDanh xưng"])
def test_translated_quality_name_with_brackets_or_edge_whitespace_is_an_error(vi):
    q = unit("qualities/root:900/Name", "Addressed as")
    issues = check_all({q.key: q}, {q.key: entry(q, vi)}, [])
    found = only(issues, "BAD_QUALITY_NAME")
    assert found.level == "error" and found.key == q.key


def test_bad_quality_name_applies_to_quality_names_only():
    q = unit("qualities/root:900/Name", "Addressed as")
    desc = unit("qualities/root:900/Description", "How you are greeted.")
    ev = unit("events/root:1/Name", "Start")
    units = {u.key: u for u in (q, desc, ev)}
    store = {q.key: entry(q, "Danh xưng"), desc.key: entry(desc, "Cách người ta [chào] bạn."),
             ev.key: entry(ev, "[Khởi đầu] ")}
    assert check_all(units, store, []) == []
    assert codes(check_entry(q, entry(q, "A [b]"), [], {})) == ["BAD_QUALITY_NAME"]  # cả khi gọi check_entry


# ---------------------------------------------------------------- quality_name_map

def test_quality_name_map_uses_matching_hash_and_default_statuses():
    q1, q2, q3 = (unit(f"qualities/root:{n}/Name", s) for n, s in ((1, "Secrets"), (2, "Whispers"), (3, "Echoes")))
    units = {u.key: u for u in (q1, q2, q3)}
    store = {q1.key: entry(q1, "Bí mật", "draft"), q2.key: entry(q2, "Thì thầm", "final")}
    assert quality_name_map(units, store) == {"Secrets": "Bí mật", "Whispers": "Thì thầm"}


def test_quality_name_map_filters_by_statuses():
    q1, q2 = unit("qualities/root:1/Name", "Secrets"), unit("qualities/root:2/Name", "Whispers")
    units = {q1.key: q1, q2.key: q2}
    store = {q1.key: entry(q1, "Bí mật", "draft"), q2.key: entry(q2, "Thì thầm", "reviewed")}
    assert quality_name_map(units, store, frozenset({"reviewed", "final"})) == {"Whispers": "Thì thầm"}
    assert quality_name_map(units, store, frozenset()) == {}


def test_quality_name_map_ignores_other_keys_stale_empty_and_unknown_entries():
    q = unit("qualities/root:1/Name", "Secrets")
    desc = unit("qualities/root:1/Description", "Hush.")
    ev = unit("events/root:1/Name", "Start")
    units = {u.key: u for u in (q, desc, ev)}
    store = {desc.key: entry(desc, "Suỵt."), ev.key: entry(ev, "Khởi đầu"),
             "qualities/root:9/Name": Entry("qualities/root:9/Name", "h", "Lạ", "draft")}
    assert quality_name_map(units, store) == {}
    store[q.key] = entry(q, "   ")
    assert quality_name_map(units, store) == {}
    store[q.key] = entry(q, "Bí mật")
    assert quality_name_map(units, store) == {"Secrets": "Bí mật"}


# ---------------------------------------------------------------- helper dùng chung với build

def test_current_vi_needs_matching_hash_status_and_text():
    u = unit("events/root:1/Description", "Hello")
    assert check.current_vi(u, entry(u, "Chào", "draft")) == "Chào"
    assert check.current_vi(u, entry(u, "Chào", "draft"), frozenset({"reviewed", "final"})) is None
    assert check.current_vi(u, entry(u, "Chào", "final"), frozenset({"reviewed", "final"})) == "Chào"
    assert check.current_vi(u, Entry(u.key, "000000000000", "Chào", "final")) is None
    assert check.current_vi(u, entry(u, "  ", "final")) is None
    assert check.current_vi(u, None) is None


def test_shared_name_groups_lists_quality_names_that_share_one_source():
    units = {u.key: u for u in (
        unit("qualities/root:9/Name", "Twin"), unit("qualities/root:2/Name", "Solo"),
        unit("qualities/root:5/Name", "Twin"), unit("qualities/root:3/Name", "Pair"),
        unit("qualities/root:4/Name", "Pair"), unit("qualities/root:1/Name", "Twin"),
        unit("qualities/root:1/Description", "Pair"),  # không phải tên quality
        unit("events/root:7/Name", "Twin"),             # không phải tên quality
    )}
    groups = check.shared_name_groups(units)
    assert [[u.key for u in g] for g in groups] == [
        ["qualities/root:1/Name", "qualities/root:5/Name", "qualities/root:9/Name"],
        ["qualities/root:3/Name", "qualities/root:4/Name"],
    ]
    assert check.shared_name_groups({}) == []


def test_group_translations_collects_usable_translations_and_none_for_missing():
    t1, t2 = twins()
    assert check.group_translations([t1, t2], {}) == {None}
    assert check.group_translations([t1, t2], {t1.key: entry(t1, "Đôi"), t2.key: entry(t2, "Đôi")}) == {"Đôi"}
    store = {t1.key: entry(t1, "Đôi", "draft"), t2.key: entry(t2, "Cặp", "final")}
    assert check.group_translations([t1, t2], store) == {"Đôi", "Cặp"}
    assert check.group_translations([t1, t2], store, frozenset({"final"})) == {None, "Cặp"}


def test_token_counts_maps_quality_names_but_not_d_tokens():
    counts = check.token_counts("[q:A] [qb:A] [d:A] [q:Z]", {"A": "B"})
    assert counts == {("q", "B"): 1, ("qb", "B"): 1, ("d", "A"): 1, ("q", "Z"): 1}


# ---------------------------------------------------------------- CLI

@pytest.fixture
def cli(tmp_path, monkeypatch):
    """Dựng thư mục dịch + glossary rỗng + units giả rồi trỏ `check` vào đó."""
    root = tmp_path / "translations" / "vi"
    root.mkdir(parents=True)
    glossary = tmp_path / "thuat-ngu.tsv"
    glossary.write_text("en\tvi\tloai\tghi_chu\ttrang_thai\tcam\n", encoding="utf-8")
    q, ev, other = quality_world() + (unit("events/root:2/Name", "Next"),)
    units = {u.key: u for u in (q, ev, other)}
    monkeypatch.setattr(check, "load_all_units", lambda: units)
    monkeypatch.setattr(check, "STORE_ROOT", root)
    monkeypatch.setattr(check, "GLOSSARY_PATH", glossary)

    class Env:
        pass
    env = Env()
    env.root, env.glossary, env.units, env.q, env.ev, env.other = root, glossary, units, q, ev, other
    env.tmp = tmp_path
    return env


def test_cli_exit_0_and_only_a_summary_when_clean(cli, capsys):
    save_batch(cli.root / "a.jsonl", [entry(cli.q, "Danh xưng", "reviewed"), entry(cli.ev, "Bạn là [q:Danh xưng].")])
    assert check.main([]) == 0
    assert capsys.readouterr().out.strip() == "Tổng: 0 lỗi, 0 cảnh báo"


def test_cli_exit_1_on_error_and_prints_issue_line(cli, capsys):
    save_batch(cli.root / "a.jsonl", [entry(cli.other, "")])
    assert check.main([]) == 1
    out = capsys.readouterr().out
    assert "EMPTY" in out and cli.other.key in out and "error" in out


def test_cli_exit_0_when_only_warnings(cli, capsys):
    save_batch(cli.root / "a.jsonl", [Entry(cli.other.key, "000000000000", "Kế tiếp", "draft")])
    assert check.main([]) == 0
    assert "STALE" in capsys.readouterr().out


def test_cli_json_prints_a_list_of_issues(cli, capsys):
    save_batch(cli.root / "a.jsonl", [entry(cli.other, ""), Entry(cli.ev.key, "000000000000", "Bạn là [q:Addressed as].", "draft")])
    assert check.main(["--json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert {(d["key"], d["level"], d["code"]) for d in data} == {
        (cli.other.key, "error", "EMPTY"), (cli.ev.key, "warn", "STALE")}
    assert all(set(d) == {"key", "level", "code", "msg"} for d in data)


def test_cli_json_is_an_empty_list_when_clean(cli, capsys):
    save_batch(cli.root / "a.jsonl", [entry(cli.other, "Kế tiếp")])
    assert check.main(["--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_cli_missing_store_root_is_an_error_exit(cli, capsys, monkeypatch):
    monkeypatch.setattr(check, "STORE_ROOT", cli.tmp / "missing")
    assert check.main([]) == 1
    captured = capsys.readouterr()
    assert "missing" in captured.err and captured.out == ""


def test_cli_missing_batch_file_is_an_error_exit(cli, capsys):
    assert check.main(["--batch", str(cli.tmp / "nope.jsonl")]) == 1
    assert "nope.jsonl" in capsys.readouterr().err


def test_cli_malformed_store_is_an_error_exit_not_an_issue(cli, capsys):
    (cli.root / "a.jsonl").write_text('{"key": "k", "hash": "h", "vi": "x", "status": "weird"}\n', encoding="utf-8")
    assert check.main(["--json"]) == 1
    captured = capsys.readouterr()
    assert "a.jsonl:1" in captured.err and captured.out == ""


def test_cli_missing_glossary_is_an_error_exit(cli, capsys):
    cli.glossary.unlink()
    assert check.main([]) == 1
    assert "thuat-ngu.tsv" in capsys.readouterr().err


def test_cli_without_game_units_is_an_error_exit(cli, capsys, monkeypatch):
    monkeypatch.setattr(check, "load_all_units", lambda: {})
    assert check.main([]) == 1
    assert capsys.readouterr().err


def test_cli_batch_checks_only_batch_entries(cli, capsys):
    save_batch(cli.root / "a.jsonl", [entry(cli.other, "")])  # lỗi nằm ngoài batch
    batch = cli.tmp / "batch.jsonl"
    save_batch(batch, [entry(cli.q, "Danh xưng")])
    assert check.main(["--batch", str(batch), "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []
    assert check.main(["--json"]) == 1  # không có --batch thì lỗi hiện ra


def test_cli_batch_uses_whole_store_for_name_map(cli, capsys):
    save_batch(cli.root / "a.jsonl", [entry(cli.q, "Danh xưng", "reviewed")])  # đổi tên quality đã nằm trong store
    batch = cli.tmp / "batch.jsonl"
    save_batch(batch, [entry(cli.ev, "Bạn là [q:Danh xưng].")])
    assert check.main(["--batch", str(batch), "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_cli_batch_entries_count_toward_name_map_too(cli, capsys):
    batch = cli.tmp / "batch.jsonl"
    save_batch(batch, [entry(cli.q, "Danh xưng", "reviewed"), entry(cli.ev, "Bạn là [q:Danh xưng].")])
    assert check.main(["--batch", str(batch), "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_cli_batch_global_checks_see_the_whole_store(cli, capsys):
    q2 = unit("qualities/root:901/Name", "Whispers")
    cli.units[q2.key] = q2
    save_batch(cli.root / "a.jsonl", [entry(cli.q, "Bí mật")])
    batch = cli.tmp / "batch.jsonl"
    save_batch(batch, [entry(q2, "Bí mật")])
    assert check.main(["--batch", str(batch), "--json"]) == 1
    assert [d["code"] for d in json.loads(capsys.readouterr().out)] == ["DUP_QUALITY_NAME"]


def test_cli_batch_inside_the_store_is_not_a_duplicate(cli, capsys):
    save_batch(cli.root / "a.jsonl", [entry(cli.other, "Kế tiếp")])
    assert check.main(["--batch", str(cli.root / "a.jsonl"), "--json"]) == 0


def test_closed_context_keeps_final_names_and_ignores_other_open_batches(cli, capsys):
    (cli.root.parent / "batches.tsv").write_text(
        "id\tnhom\twords\ttrang_thai\tdiem\tghi_chu\n"
        "names\tq\t1\txong\t\t\nwork\te\t1\tdang-dich\t\t\n"
        "other\te\t1\tcho-dich\t\t\n", encoding="utf-8")
    save_batch(cli.root / "names.jsonl", [entry(cli.q, "Danh xưng", "final")])
    batch = cli.root / "work.jsonl"
    save_batch(batch, [entry(cli.ev, "Bạn là [q:Danh xưng].")])
    other = cli.root / "other.jsonl"
    other.write_text('{"key":', encoding="utf-8")
    args = ["--batch", str(batch), "--closed-context", "--json"]
    assert check.main(args) == 0
    assert json.loads(capsys.readouterr().out) == []
    for full in (["--json"], ["--batch", str(batch)], ["--batch", str(other), "--closed-context"]):
        assert check.main(full) == 1
        assert "other.jsonl:1" in capsys.readouterr().err
    save_batch(cli.root / "names.jsonl", [entry(cli.q, "Danh xưng", "draft")])
    assert check.main(args) == 1
    assert "names.jsonl:1" in capsys.readouterr().err
    (cli.root / "names.jsonl").unlink()
    assert check.main(args) == 1
    assert "names" in capsys.readouterr().err


def test_closed_context_cannot_silently_narrow_a_full_check(cli, capsys):
    assert check.main(["--closed-context"]) == 1
    assert "--batch" in capsys.readouterr().err
    target = cli.root / "unit.jsonl"
    save_batch(target, [entry(cli.other, "Kế tiếp")])
    assert check.main(["--batch", str(target), "--closed-context"]) == 1
    assert "batches.tsv" in capsys.readouterr().err


def test_closed_context_still_checks_unlisted_trial_and_duplicate_keys(cli, capsys):
    (cli.root.parent / "batches.tsv").write_text(
        "id\tnhom\twords\ttrang_thai\tdiem\tghi_chu\n"
        "work\te\t1\tdang-dich\t\t\n", encoding="utf-8")
    save_batch(cli.root / "thu-01.jsonl", [entry(cli.other, "Kế tiếp", "final")])
    target = cli.root / "work.jsonl"
    save_batch(target, [entry(cli.other, "Tiếp theo")])
    assert check.main(["--batch", str(target), "--closed-context"]) == 1
    assert "trùng" in capsys.readouterr().err


# ---------------------------------------------------------------- dữ liệu thật

@pytest.mark.game
def test_real_data_identity_translation_only_reports_untranslated():
    from units import load_all_units
    units = load_all_units()
    store = {k: Entry(k, u.hash, u.src, "draft") for k, u in units.items()}
    issues = check_all(units, store, [])
    assert {i.code for i in issues} <= {"UNTRANSLATED"}
    assert quality_name_map(units, store)  # có tên quality thật


# ---------------------------------------------------------------- vòng sửa sau review (R6, R7, R8, glossary)

def twins():
    return unit("qualities/root:1/Name", "Twin"), unit("qualities/root:2/Name", "Twin")


def test_twin_qualities_translated_differently_are_ambiguous():
    t1, t2 = twins()
    store = {t1.key: entry(t1, "Song sinh"), t2.key: entry(t2, "Cặp đôi")}
    issue = only(check_all({t1.key: t1, t2.key: t2}, store, []), "AMBIGUOUS_QUALITY_NAME")
    assert issue.level == "error" and issue.key == t1.key and t2.key in issue.msg


def test_twin_qualities_with_only_one_translated_are_ambiguous():
    t1, t2 = twins()
    for translated in (t1, t2):
        issues = check_all({t1.key: t1, t2.key: t2}, {translated.key: entry(translated, "Song sinh")}, [])
        assert codes(issues) == ["AMBIGUOUS_QUALITY_NAME"]
        assert issues[0].key == t1.key  # khoá đầu tiên của nhóm


def test_twin_qualities_translated_alike_or_not_at_all_are_fine():
    t1, t2 = twins()
    units = {t1.key: t1, t2.key: t2}
    assert check_all(units, {}, []) == []
    assert check_all(units, {t1.key: entry(t1, "Song sinh", "draft"), t2.key: entry(t2, "Song sinh", "final")}, []) == []


def test_twin_with_stale_translation_counts_as_untranslated_for_ambiguity():
    t1, t2 = twins()
    store = {t1.key: entry(t1, "Song sinh"), t2.key: Entry(t2.key, "000000000000", "Song sinh", "draft")}
    assert sorted(codes(check_all({t1.key: t1, t2.key: t2}, store, []))) == ["AMBIGUOUS_QUALITY_NAME", "STALE"]


def test_ambiguous_group_of_three_is_one_issue_listing_all_keys():
    group = [unit(f"qualities/root:{n}/Name", "Twin") for n in (1, 2, 3)]
    store = {group[0].key: entry(group[0], "A"), group[1].key: entry(group[1], "A"), group[2].key: entry(group[2], "B")}
    issues = check_all({u.key: u for u in group}, store, [])
    amb = only(issues, "AMBIGUOUS_QUALITY_NAME")
    assert all(u.key in amb.msg for u in group)


def test_ambiguous_quality_name_respects_only_scope():
    t1, t2 = twins()
    other = unit("qualities/root:3/Name", "Elsewhere")
    units = {u.key: u for u in (t1, t2, other)}
    store = {t1.key: entry(t1, "Song sinh")}
    assert [(i.code, i.key) for i in check_all(units, store, [], only={t2.key})] == [("AMBIGUOUS_QUALITY_NAME", t2.key)]
    assert check_all(units, store, [], only={other.key}) == []


def test_same_source_outside_quality_names_is_never_ambiguous():
    a, b = unit("events/root:1/Name", "Twin"), unit("events/root:2/Name", "Twin")
    store = {a.key: entry(a, "Một"), b.key: entry(b, "Hai")}
    assert codes(check_all({a.key: a, b.key: b}, store, [])) == ["INCONSISTENT_TM"]


def test_stale_entry_reports_only_stale():
    u = unit("events/root:1/Description", "Take [q:Fuel] <b>now</b> {x}.\r\n")
    for vi in ("Lấy.", "", u.src):
        issues = check_entry(u, Entry(u.key, "000000000000", vi, "draft"), [term("Take", "Lấy")], {})
        assert codes(issues) == ["STALE"]


def test_stale_teaser_is_not_checked_for_length():
    u = unit("events/root:1/Teaser", "Short.")
    assert codes(check_entry(u, Entry(u.key, "000000000000", "ă" * 99, "draft"), [], {})) == ["STALE"]


def test_keep_marker_in_note_skips_untranslated_only():
    u = unit("events/root:1/Name", "Llewellyn")
    for note in ("GIU-NGUYEN", "tên riêng, GIU-NGUYEN theo quy ước"):
        assert check_entry(u, Entry(u.key, u.hash, "Llewellyn", "draft", note), [], {}) == []
    assert codes(check_entry(u, Entry(u.key, u.hash, "Llewellyn", "draft", "tên riêng"), [], {})) == ["UNTRANSLATED"]
    assert codes(check_entry(u, Entry(u.key, u.hash, "Llewellyn", "draft", "giu-nguyen"), [], {})) == ["UNTRANSLATED"]


@pytest.mark.parametrize("key", ["personas/root:77/Name", "personas/root:@PlayerInit/Name~2"])
def test_player_init_name_change_is_an_error(key):
    u = unit(key, "PlayerInit")
    changed = Entry(u.key, u.hash, "Khởi tạo", "draft", "GIU-NGUYEN")
    issues = check_all({u.key: u}, {u.key: changed}, [])
    issue = only(issues, "PLAYER_INIT_RENAME")
    assert (issue.key, issue.level) == (u.key, "error")
    assert "PlayerInit" in issue.msg and "InitialPersona" in issue.msg


def test_other_persona_cannot_take_the_player_init_name():
    issues = check_vi("The Captain", "PlayerInit", key="personas/root:78/Name")
    issue = only(issues, "PLAYER_INIT_RENAME")
    assert issue.level == "error" and "dành riêng" in issue.msg
    assert check_vi("The Captain", "PlayerInit", key="personas/root:78/Description") == []


def test_player_init_guard_allows_stale_and_kept_name():
    u = unit("personas/root:77/Name", "PlayerInit")
    stale = Entry(u.key, "0" * 12, "Khởi tạo", "reviewed")
    kept = Entry(u.key, u.hash, "PlayerInit", "reviewed", "GIU-NGUYEN")
    assert codes(check_entry(u, stale, [], {})) == ["STALE"]
    assert check_entry(u, kept, [], {}) == []


@pytest.mark.parametrize(("key", "src"), [
    ("personas/root:77/Name", "The Captain"),
    ("personas/root:77/Description", "PlayerInit"),
    ("events/root:77/Name", "PlayerInit"),
    ("personas/Child:77/Name", "PlayerInit"),
])
def test_player_init_guard_only_protects_root_persona_name(key, src):
    assert check_vi(src, "Thuyền trưởng", key=key) == []


def test_keep_marker_still_runs_every_other_check():
    u = unit("events/root:1/Description", "Sir Hector of the Isles <i>{x}</i>")
    kept = check_entry(u, Entry(u.key, u.hash, u.src, "draft", "GIU-NGUYEN"), [], {})
    assert codes(kept) == ["ENGLISH_LEFTOVER"]
    broken = check_entry(u, Entry(u.key, u.hash, "Sir Hector of the Isles", "draft", "GIU-NGUYEN"), [], {})
    assert {"TAG_MISMATCH", "PLACEHOLDER_MISMATCH"} <= set(codes(broken))
    assert codes(check_entry(u, Entry(u.key, u.hash, " ", "draft", "GIU-NGUYEN"), [], {})) == ["EMPTY"]


def test_proposed_longer_term_does_not_mask_approved_shorter_term():
    terms = [term("Fallen London", "Luân Đôn Sa Ngã", "proposed"), term("London", "Luân Đôn")]
    issues = check_vi("Welcome to Fallen London.", "Chào mừng đến thành phố.", terms)
    assert codes(issues) == ["GLOSSARY_MISS"] and "'London'" in issues[0].msg
    assert check_vi("Welcome to Fallen London.", "Chào mừng đến Luân Đôn.", terms) == []
    u = unit("events/root:1/Description", "Welcome to Fallen London.")
    assert codes(check_all({u.key: u}, {u.key: entry(u, "Chào mừng đến thành phố.")}, terms)) == ["GLOSSARY_MISS"]


def test_glossary_ignores_terms_that_only_occur_inside_tokens_and_tags():
    terms = [term("Fuel", "Nhiên liệu", cam=("xăng",))]
    assert check_vi("Take [q:Fuel] now.", "Lấy [q:Fuel] ngay.", terms) == []
    assert check_vi("<color=Fuel>Go</color> {Fuel}", "<color=Fuel>Đi</color> {Fuel}", terms) == []


def test_glossary_does_not_count_vi_text_inside_tokens_and_tags():
    terms = [term("Fuel", "Nhiên liệu")]
    issues = check_vi("Take Fuel [q:Fuel].", "Lấy [q:Nhiên liệu].", terms, {"Fuel": "Nhiên liệu"})
    assert codes(issues) == ["GLOSSARY_MISS"]
    src, vi = "Take Fuel <Nhiên liệu>now</Nhiên liệu>.", "Lấy <Nhiên liệu>ngay</Nhiên liệu>."
    assert codes(check_vi(src, vi, terms)) == ["GLOSSARY_MISS"]


def test_forbidden_term_ignores_text_inside_tokens_tags_and_placeholders():
    terms = [term("Captain", "Thuyền trưởng", cam=("đội trưởng",))]
    assert check_vi("The Captain waits [d:đội trưởng].", "Thuyền trưởng đợi [d:đội trưởng].", terms) == []
    assert check_vi("The Captain waits <n=đội trưởng>.", "Thuyền trưởng đợi <n=đội trưởng>.", terms) == []
    assert check_vi("The Captain waits {đội trưởng}.", "Thuyền trưởng đợi {đội trưởng}.", terms) == []
    assert codes(check_vi("The Captain waits.", "Thuyền trưởng đợi đội trưởng.", terms)) == ["FORBIDDEN_TERM"]


@pytest.mark.game
def test_real_twin_qualities_are_ambiguous_unless_translated_alike():
    from units import load_all_units
    units = load_all_units()
    k1, k2 = "qualities/root:126758/Name", "qualities/root:126773/Name"
    assert units[k1].src == units[k2].src
    one = {k1: entry(units[k1], "Dịch một nửa")}
    assert [(i.code, i.key) for i in check_all(units, one, [])] == [("AMBIGUOUS_QUALITY_NAME", k1)]
    both = {k: entry(units[k], "Cùng một tên") for k in (k1, k2)}
    assert check_all(units, both, []) == []
