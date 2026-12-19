"""Test `tools/terms.py` bằng câu ngắn tự bịa (không dùng chữ gốc của game, trừ test `game`)."""
import pytest

from glossary import Term, terms_in
from terms import COLUMNS, Candidate, collect_candidates, write_candidates
from units import Unit, unit_hash


def fake_units(texts, file="events.json", field="Description"):
    return [Unit(key=f"{file.removesuffix('.json')}/root:{i}/{field}", file=file, field=field,
                 src=text, hash=unit_hash(text), context=f"{file.removesuffix('.json')}/root:{i}")
            for i, text in enumerate(texts, 1)]


def found(texts, data=None, **kw):
    return collect_candidates(fake_units(texts, **kw), data or {})


def pairs(candidates):
    return {(c.en, c.nguon) for c in candidates}


def by_en(candidates):
    return {c.en: c for c in candidates}


# ----------------------------------------------------------- cụm viết hoa (ten-rieng)

def test_capitalised_phrase_not_sentence_initial():
    units = fake_units(["The ship left Fallen London. You reach Fallen London again."] * 5)
    assert "Fallen London" in {c.en for c in collect_candidates(units, {})}
    assert "The" not in {c.en for c in collect_candidates(units, {})}


def test_phrase_candidate_carries_freq_nguon_and_example_key():
    cands = by_en(found(["The ship left Fallen London."] * 5))
    assert cands["Fallen London"] == Candidate("Fallen London", 5, "ten-rieng", "events/root:1/Description")


def test_phrase_needs_five_occurrences():
    assert "Fallen London" not in {c.en for c in found(["We saw Fallen London."] * 4)}
    assert "Fallen London" in {c.en for c in found(["We saw Fallen London."] * 5)}


def test_occurrences_are_counted_across_the_whole_text_not_per_unit():
    assert by_en(found(["We saw Fallen London and Fallen London.", "We saw Fallen London."] * 2))[
        "Fallen London"].freq == 6


def test_phrase_at_sentence_start_is_not_counted():
    texts = ["Hunter's Keep stands here. We saw Hunter's Keep."] * 5
    assert by_en(found(texts))["Hunter's Keep"].freq == 5


@pytest.mark.parametrize("text", [
    "Fallen London is dark.",                       # đầu chuỗi
    "It is late.\r\nFallen London is dark.",        # sau xuống dòng
    "It is late! Fallen London is dark.",           # sau dấu cảm
    "He said, \"Fallen London is dark.\"",          # mở câu thoại
    "(Not yet.) Fallen London is dark.",            # sau ngoặc đóng câu
    "DOCTOR: Fallen London is dark.",               # nhãn lời thoại
    "<i>Fallen London</i> is dark.",                # thẻ định dạng
])
def test_sentence_initial_positions(text):
    assert "Fallen London" not in {c.en for c in found([text] * 5)}


@pytest.mark.parametrize("text", [
    "We saw Fallen London.",
    "We saw <i>Fallen London</i>.",
    "We saw [q:Fuel] Fallen London.",               # token chèn không phải dấu kết câu
    "It is late, Fallen London is dark.",
])
def test_non_initial_positions(text):
    assert "Fallen London" in {c.en for c in found([text] * 5)}


def test_phrase_is_one_to_four_words():
    assert "Old Gray Sea Mist" in {c.en for c in found(["We saw Old Gray Sea Mist."] * 5)}
    assert found(["We saw Old Gray Sea Mist Bank."] * 5) == []


def test_phrase_does_not_span_a_line_break_or_comma():
    names = {c.en for c in found(["We saw Old\r\nGray and Old, Gray."] * 5)}
    assert "Old" in names and "Old Gray" not in names


def test_trailing_possessive_is_folded_into_the_name():
    cands = by_en(found(["We met Snuffer. We met Snuffer's mask."] * 3 + ["We met the Snuffer's heirs."] * 2))
    assert cands["Snuffer"].freq == 8


def test_all_caps_words_and_pronoun_i_are_not_candidates():
    names = {c.en for c in found(["Then I saw THE BIG SHIP and I'm sure."] * 5)}
    assert names == set()


def test_single_letters_are_not_candidates():
    assert {c.en for c in found(["Then we saw X and Y."] * 5)} == set()


def test_phrases_come_only_from_event_description_teaser_and_name():
    text = "We saw Fallen London."
    assert "Fallen London" in {c.en for c in found([text] * 5, field="Teaser")}
    assert "Fallen London" in {c.en for c in found([text] * 5, field="Name")}
    assert "Fallen London" not in {c.en for c in found([text] * 5, field="ButtonText")}
    assert "Fallen London" not in {c.en for c in found([text] * 5, file="qualities.json")}


# ----------------------------------------------------------- từ viết lệch `z` (tu-z)

def test_z_words_grouped():
    cands = collect_candidates(fake_units(["A zailor on the zee."] * 2), {})
    assert {("zailor", "tu-z"), ("zee", "tu-z")} <= {(c.en, c.nguon) for c in cands}


def test_z_words_need_no_minimum_and_come_from_every_file():
    cands = found(["A zubmarine."], file="qualities.json", field="Description")
    assert by_en(cands)["zubmarine"] == Candidate("zubmarine", 1, "tu-z", "qualities/root:1/Description")


def test_z_words_ignore_case_and_fold_plurals_into_the_singular():
    cands = by_en(found(["The zee and the Zee.", "Two zailors, one zailor, one Zailor, many zailors."]))
    assert cands["zee"].freq == 2
    assert cands["zailor"].freq == 4          # zailor + Zailor + 2 × zailors
    assert "zailors" not in cands and "Zee" not in cands and "Zailor" not in cands


def test_z_word_beats_the_same_word_as_a_quality_name_or_capitalised_phrase():
    texts = ["We sailed the Zee."] * 5
    data = {"qualities.json": [{"Name": "Zee", "Visible": True}]}
    cands = found(texts, data)
    assert [(c.en, c.nguon) for c in cands if c.en.lower() == "zee"] == [("Zee", "tu-z")]


def test_words_that_merely_contain_z_are_not_z_words():
    assert not any(c.nguon == "tu-z" for c in found(["The lazee zebra and a puzzle."]))


# ----------------------------------------------------------- từ ghép gạch nối (gach-noi)

def test_hyphen_compound_needs_three_occurrences():
    assert "Snuffer-mask" not in {c.en for c in found(["We saw a Snuffer-mask."] * 2)}
    assert by_en(found(["We saw a Snuffer-mask."] * 3))["Snuffer-mask"] == Candidate(
        "Snuffer-mask", 3, "gach-noi", "events/root:1/Description")


def test_hyphen_compound_must_be_capitalised_and_not_sentence_initial():
    assert not any(c.nguon == "gach-noi" for c in found(["We saw a sea-mask."] * 5))
    assert not any(c.nguon == "gach-noi" for c in found(["Sea-mask is here."] * 5))


def test_hyphen_compound_counts_inside_a_longer_phrase_and_in_any_file():
    units = (fake_units(["We saw the Old Snuffer-mask."] * 2)
             + fake_units(["A Snuffer-mask."], file="qualities.json", field="Description"))
    assert by_en(collect_candidates(units, {}))["Snuffer-mask"].freq == 3


# ----------------------------------------------------------- tên có sẵn trong dữ liệu

DATA = {
    "qualities.json": [
        {"Id": 1, "Name": "Iron", "Visible": True},
        {"Id": 2, "Name": "Secret Stat", "Visible": False},
        {"Id": 3, "Name": "_Internal", "Visible": True},
        {"Id": 4, "Name": "Iron", "Visible": True},
        {"Id": 5, "Name": "", "Visible": True},
    ],
    "areas.json": [{"Id": 10, "Name": "Fallen London"}, {"Id": 11, "Name": "_Hidden"}],
    "personas.json": [{"Id": 20, "Name": "The Admiral"}],
    "exchanges.json": [{"Id": 30, "Name": "Port", "Shops": [{"Id": 31, "Name": "Wolf Exchange"}]},
                       {"Id": 32, "Name": "Dock", "Shops": None}],
}


def name_unit(key, file, src):
    return Unit(key, file, "Name", src, unit_hash(src), key.rsplit("/", 1)[0])


def data_units():
    return [name_unit("qualities/root:1/Name", "qualities.json", "Iron"),
            name_unit("qualities/root:2/Name", "qualities.json", "Secret Stat"),
            name_unit("areas/root:10/Name", "areas.json", "Fallen London"),
            name_unit("personas/root:20/Name", "personas.json", "The Admiral"),
            name_unit("exchanges/Shops:31/Name", "exchanges.json", "Wolf Exchange")]


def test_names_come_from_visible_qualities_areas_personas_and_shops():
    got = pairs(collect_candidates(data_units(), DATA))
    assert got == {("Iron", "quality"), ("Fallen London", "area"), ("The Admiral", "persona"),
                   ("Wolf Exchange", "exchange")}


def test_name_candidate_gets_the_key_of_its_name_unit():
    cands = by_en(collect_candidates(data_units(), DATA))
    assert cands["Iron"].vi_du == "qualities/root:1/Name"
    assert cands["Wolf Exchange"].vi_du == "exchanges/Shops:31/Name"


def test_name_example_key_comes_from_the_file_the_name_belongs_to():
    event_name = Unit("events/root:1/Name", "events.json", "Name", "Iron", unit_hash("Iron"), "")
    cands = by_en(collect_candidates([event_name] + data_units(), DATA))
    assert cands["Iron"].vi_du == "qualities/root:1/Name"


def test_name_freq_counts_whole_word_case_sensitive_mentions_in_every_unit():
    units = data_units() + fake_units(["You gain [q:Iron]. Iron is heavy. The iron door, Ironworks, Fallen London."])
    cands = by_en(collect_candidates(units, DATA))
    assert cands["Iron"].freq == 3              # tên + `[q:Iron]` + `Iron is`; không tính `iron`, `Ironworks`
    assert cands["Fallen London"].freq == 2


def test_name_missing_from_units_still_listed_with_empty_example():
    cands = by_en(collect_candidates([], {"areas.json": [{"Id": 1, "Name": "Nook"}]}))
    assert cands["Nook"] == Candidate("Nook", 0, "area", "")


def test_quality_name_wins_over_the_same_phrase_found_in_text():
    data = {"qualities.json": [{"Id": 1, "Name": "Fallen London", "Visible": True}]}
    cands = found(["We saw Fallen London."] * 5, data)
    assert [(c.en, c.nguon) for c in cands if c.en == "Fallen London"] == [("Fallen London", "quality")]


# ----------------------------------------------------------- thứ tự và ghi file

def test_candidates_sorted_by_freq_descending():
    texts = ["We saw Fallen London and Fallen London."] * 5 + ["We saw Old Gray Mist."] * 5
    freqs = [c.freq for c in found(texts)]
    assert freqs == sorted(freqs, reverse=True) and len(set(freqs)) > 1


def test_write_candidates_makes_a_tsv_with_header(tmp_path):
    out = tmp_path / "terms" / "candidates.tsv"
    write_candidates([Candidate("Fallen London", 7, "area", "areas/root:1/Name"),
                      Candidate("Two\twords\nbroken", 1, "ten-rieng", "")], out)
    lines = out.read_text(encoding="utf-8").split("\n")
    assert lines[0] == "\t".join(COLUMNS) == "en\tfreq\tnguon\tvi_du"
    assert lines[1] == "Fallen London\t7\tarea\tareas/root:1/Name"
    assert lines[2] == "Two words broken\t1\tten-rieng\t"
    assert lines[3] == ""


def test_cli_writes_candidates_tsv_from_the_content_files(tmp_path, monkeypatch, capsys):
    import json
    import terms

    areas = tmp_path / "areas.json"
    areas.write_text(json.dumps([{"Id": 1, "Name": "Nook", "Description": "A zee town."}]), encoding="utf-8")
    out = tmp_path / "work" / "terms" / "candidates.tsv"
    monkeypatch.setattr(terms, "iter_content_files", lambda: [("entities", "areas.json", areas)])
    monkeypatch.setattr(terms, "OUT_PATH", out)
    assert terms.main() == 0
    assert out.read_text(encoding="utf-8").split("\n")[:3] == [
        "en\tfreq\tnguon\tvi_du", "zee\t1\ttu-z\tareas/root:1/Description", "Nook\t1\tarea\tareas/root:1/Name"]
    assert "2 ứng viên" in capsys.readouterr().out


def test_cli_without_game_data_fails_without_writing(tmp_path, monkeypatch, capsys):
    import terms

    out = tmp_path / "candidates.tsv"
    monkeypatch.setattr(terms, "iter_content_files", lambda: [])
    monkeypatch.setattr(terms, "OUT_PATH", out)
    assert terms.main() == 1
    assert not out.exists() and "SUNLESS_DATA_DIR" in capsys.readouterr().err


# ----------------------------------------------------------- glossary: sở hữu, số nhiều

def test_glossary_matches_possessive_and_plural():
    t = Term("Snuffer", "Kẻ Dập Lửa", "sinh-vat", "", "approved", ())
    assert terms_in("Two Snuffers and a Snuffer's mask.", [t]) == [t]


# ----------------------------------------------------------- dữ liệu game thật

@pytest.mark.game
def test_real_data_gives_hundreds_of_candidates_from_every_source():
    from common import iter_content_files, load_json
    from units import iter_units, merge_units

    data = {name: load_json(path) for _, name, path in iter_content_files()}
    units = list(merge_units(iter_units(name, rows) for name, rows in data.items()).values())
    cands = collect_candidates(units, data)
    assert len(cands) >= 300
    assert {c.nguon for c in cands} == {"quality", "area", "persona", "exchange", "ten-rieng", "tu-z", "gach-noi"}
    assert by_en(cands)["Fallen London"].nguon == "area"
    assert {"zee", "zailor", "zubmarine"} <= {c.en for c in cands if c.nguon == "tu-z"}
    assert [c.freq for c in cands] == sorted((c.freq for c in cands), reverse=True)
