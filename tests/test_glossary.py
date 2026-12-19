from pathlib import Path

import pytest

from glossary import Term, load_glossary, terms_in

HEADER = "en\tvi\tloai\tghi_chu\ttrang_thai\tcam"
REPO_TSV = Path(__file__).resolve().parent.parent / "glossary" / "thuat-ngu.tsv"


def term(en, vi="", cam=()):
    return Term(en, vi or en, "khai-niem", "", "approved", tuple(cam))


def ens(src, terms):
    return [t.en for t in terms_in(src, terms)]


def write_tsv(path, *rows, newline="\n", encoding="utf-8"):
    path.write_bytes(newline.join([HEADER, *rows]).encode(encoding))
    return path


# --- terms_in -------------------------------------------------------------

def test_terms_prefer_longest_match():
    terms = [Term("Fallen London", "London Sa Ngã", "dia-danh", "", "approved", ()),
             Term("London", "London", "dia-danh", "", "approved", ())]
    assert [t.en for t in terms_in("Back to Fallen London.", terms)] == ["Fallen London"]


def test_longest_wins_regardless_of_list_order():
    terms = [term("London"), term("Fallen London")]
    assert ens("Back to Fallen London.", terms) == ["Fallen London"]


def test_short_term_still_matches_outside_the_longer_phrase():
    terms = [term("Fallen London"), term("London")]
    assert ens("Fallen London and then London again.", terms) == ["Fallen London", "London"]


def test_matching_ignores_case():
    assert ens("the ZEE is vast", [term("Zee")]) == ["Zee"]
    assert ens("fallen LONDON", [term("Fallen London")]) == ["Fallen London"]


def test_matching_respects_word_boundaries():
    assert ens("Londonderry and Newlondon", [term("London")]) == []
    assert ens("Seaside, Seamen", [term("Sea")]) == []
    assert ens("Seaside, Sea-faring", [term("Sea")]) == ["Sea"]  # chỉ "Sea-faring" có biên từ
    assert ens("a Sea.", [term("Sea")]) == ["Sea"]
    assert ens("(Sea)", [term("Sea")]) == ["Sea"]


def test_each_term_returned_once_in_order_of_first_appearance():
    terms = [term("Zee"), term("Captain"), term("Hold")]
    assert ens("The Captain sails the Zee; the Captain holds the Hold.", terms) == ["Captain", "Zee", "Hold"]


def test_term_inside_longer_phrase_not_counted_even_when_repeated():
    terms = [term("Fallen London"), term("London")]
    assert ens("Fallen London, Fallen London.", terms) == ["Fallen London"]


def test_partially_overlapping_terms_both_match():
    # Chỉ cụm nằm trọn trong cụm dài đã khớp mới bị loại; chồng lấn một phần thì cả hai cùng khớp.
    terms = [term("Sea Mist"), term("Red Sea")]
    assert ens("Red Sea Mist", terms) == ["Red Sea", "Sea Mist"]


def test_term_with_punctuation_and_regex_metacharacters():
    terms = [term("Mr. Eaten"), term("C++"), term("[q:Echo]")]
    assert ens("Ask Mr. Eaten about C++ and [q:Echo].", terms) == ["Mr. Eaten", "C++", "[q:Echo]"]
    assert ens("Ask MrX Eaten.", [term("Mr. Eaten")]) == []


def test_apostrophe_is_a_word_boundary():
    assert ens("the Captain's log", [term("Captain")]) == ["Captain"]
    assert ens("the Captainship", [term("Captain")]) == []


@pytest.mark.parametrize("src", [
    "two Snuffers", "a Snuffer's mask", "a Snuffer\u2019s mask", "the Snuffers' guild", "SNUFFERS", "a snuffer's mask",
])
def test_possessive_and_plural_forms_match(src):
    assert ens(src, [term("Snuffer")]) == ["Snuffer"]


@pytest.mark.parametrize("src", ["Snufferss", "Snuffering", "Snufferx", "Snuffer_s"])
def test_only_s_and_apostrophe_s_extend_a_term(src):
    assert ens(src, [term("Snuffer")]) == []


def test_possessive_and_plural_of_a_multi_word_term():
    assert ens("inside Hunter's Keep's gate", [term("Hunter's Keep")]) == ["Hunter's Keep"]
    assert ens("three Hunter's Keeps", [term("Hunter's Keep")]) == ["Hunter's Keep"]


def test_suffix_does_not_make_a_short_term_swallow_a_longer_one():
    terms = [term("Snuffer"), term("Snuffers Guild")]
    assert ens("The Snuffers Guild and a Snuffer.", terms) == ["Snuffers Guild", "Snuffer"]


def test_phrase_matches_across_a_line_break_or_extra_spaces():
    assert ens("Back to Fallen\r\nLondon.", [term("Fallen London")]) == ["Fallen London"]
    assert ens("Back to Fallen   London.", [term("Fallen London")]) == ["Fallen London"]
    assert ens("Fallen\n\nLondon", [term("Fallen London")]) == ["Fallen London"]
    assert ens("FallenLondon", [term("Fallen London")]) == []


def test_unicode_letters_count_as_word_characters():
    assert ens("Ngày Éire", [term("Eire")]) == []
    assert ens("Ngày Éire", [term("Éire")]) == ["Éire"]


def test_returns_the_original_term_objects():
    t = Term("Zee", "Biển", "dia-danh", "ghi chú", "approved", ("Hải",))
    assert terms_in("The Zee", [t]) == [t]


def test_empty_inputs_and_blank_en():
    assert terms_in("", [term("Zee")]) == []
    assert terms_in("The Zee", []) == []
    assert terms_in("The Zee", [term("")]) == []


def test_equal_length_duplicates_return_the_first_only():
    first, second = term("Zee", "Biển A"), term("zee", "Biển B")
    assert terms_in("The Zee", [first, second]) == [first]


# --- load_glossary --------------------------------------------------------

def test_header_only_file_gives_no_terms(tmp_path):
    assert load_glossary(write_tsv(tmp_path / "g.tsv")) == []


def test_reads_all_columns_and_splits_cam_on_pipe(tmp_path):
    path = write_tsv(tmp_path / "g.tsv",
                     "Fallen London\tLondon Sa Ngã\tdia-danh\tđịa danh gốc\tapproved\tLuân Đôn|London Rơi",
                     "Zee\tBiển\tdia-danh\t\tproposed\t")
    assert load_glossary(path) == [
        Term("Fallen London", "London Sa Ngã", "dia-danh", "địa danh gốc", "approved",
             ("Luân Đôn", "London Rơi")),
        Term("Zee", "Biển", "dia-danh", "", "proposed", ()),
    ]


def test_cam_is_stripped_and_ignores_empty_pieces(tmp_path):
    path = write_tsv(tmp_path / "g.tsv", "Zee\tBiển\tdia-danh\t\tapproved\t hải | |dương ")
    assert load_glossary(path)[0].cam == ("hải", "dương")


def test_accepts_bom_crlf_blank_lines_and_trailing_blank(tmp_path):
    path = tmp_path / "g.tsv"
    body = "\r\n".join([HEADER, "Zee\tBiển\tdia-danh\t\tapproved\t", "", "Hold\tKhoang\tvat-pham\t\tapproved\t", ""])
    path.write_bytes(b"\xef\xbb\xbf" + body.encode("utf-8"))
    assert [t.en for t in load_glossary(path)] == ["Zee", "Hold"]


def test_accepts_row_missing_only_the_trailing_cam_cell(tmp_path):
    path = write_tsv(tmp_path / "g.tsv", "Zee\tBiển\tdia-danh\tghi chú\tapproved")
    assert load_glossary(path)[0].cam == ()


def test_cells_are_stripped_but_inner_spaces_kept(tmp_path):
    path = write_tsv(tmp_path / "g.tsv", " Fallen London \t London Sa Ngã \tdia-danh\t\tapproved\t")
    t = load_glossary(path)[0]
    assert (t.en, t.vi) == ("Fallen London", "London Sa Ngã")


def test_wrong_header_rejected(tmp_path):
    path = tmp_path / "g.tsv"
    path.write_text("en\tvi\tloai\n", encoding="utf-8")
    with pytest.raises(ValueError, match="g.tsv"):
        load_glossary(path)


def test_empty_file_rejected(tmp_path):
    path = tmp_path / "g.tsv"
    path.write_bytes(b"")
    with pytest.raises(ValueError, match="g.tsv"):
        load_glossary(path)


def test_short_row_names_file_and_line(tmp_path):
    path = write_tsv(tmp_path / "g.tsv", "Zee\tBiển\tdia-danh")
    with pytest.raises(ValueError, match=r"g\.tsv.*2"):
        load_glossary(path)


def test_row_with_too_many_cells_rejected(tmp_path):
    path = write_tsv(tmp_path / "g.tsv", "Zee\tBiển\tdia-danh\t\tapproved\t\tthừa")
    with pytest.raises(ValueError, match=r"g\.tsv.*2"):
        load_glossary(path)


def test_row_without_english_rejected(tmp_path):
    path = write_tsv(tmp_path / "g.tsv", "\tBiển\tdia-danh\t\tapproved\t")
    with pytest.raises(ValueError, match=r"g\.tsv.*2"):
        load_glossary(path)


def test_repo_glossary_file_has_the_agreed_header_and_loads():
    # Chỉ kiểm tiêu đề và khả năng đọc; nội dung thuật ngữ sẽ được plan sau bổ sung.
    assert not REPO_TSV.read_bytes().startswith(b"\xef\xbb\xbf")
    assert REPO_TSV.read_text(encoding="utf-8").splitlines()[0] == HEADER
    assert all(isinstance(t, Term) for t in load_glossary(REPO_TSV))
