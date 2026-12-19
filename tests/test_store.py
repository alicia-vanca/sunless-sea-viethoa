import json

import pytest

from store import Entry, load_file, load_store, save_batch


def write_lines(path, *lines, encoding="utf-8"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes("\n".join(lines).encode(encoding))


def test_duplicate_key_across_files_rejected(tmp_path):
    save_batch(tmp_path / "a.jsonl", [Entry("k", "h", "x", "draft")])
    save_batch(tmp_path / "b.jsonl", [Entry("k", "h", "y", "draft")])
    with pytest.raises(ValueError, match="a.jsonl.*b.jsonl|b.jsonl.*a.jsonl"):
        load_store(tmp_path)


def test_duplicate_key_within_one_file_rejected(tmp_path):
    line = json.dumps({"key": "k", "hash": "h", "vi": "x", "status": "draft"})
    write_lines(tmp_path / "a.jsonl", line, line)
    with pytest.raises(ValueError, match=r"a\.jsonl"):
        load_store(tmp_path)


def test_roundtrip_keeps_unicode(tmp_path):
    save_batch(tmp_path / "a.jsonl", [Entry("k", "h", "Thuyền trưởng", "reviewed", "ghi chú")])
    entry = load_store(tmp_path)["k"]
    assert entry == Entry("k", "h", "Thuyền trưởng", "reviewed", "ghi chú")


def test_file_is_plain_utf8_without_bom_or_escapes(tmp_path):
    path = tmp_path / "a.jsonl"
    save_batch(path, [Entry("k", "h", "Thuyền trưởng", "draft")])
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert "Thuyền trưởng".encode("utf-8") in raw
    assert b"\\u" not in raw
    assert b"\r" not in raw
    assert raw.endswith(b"\n")


def test_save_sorts_by_key_one_json_per_line_with_fixed_field_order(tmp_path):
    path = tmp_path / "a.jsonl"
    save_batch(path, [Entry("b", "h2", "hai", "draft"), Entry("a", "h1", "một", "final", "ghi chú")])
    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["key"] for line in lines] == ["a", "b"]
    assert list(json.loads(lines[0])) == ["key", "hash", "vi", "status", "note"]
    assert json.loads(lines[1])["note"] == ""


def test_text_with_line_breaks_stays_on_one_line(tmp_path):
    path = tmp_path / "a.jsonl"
    tricky = "một\r\nhai\nba\u2028bốn\x85năm\x0csáu"
    save_batch(path, [Entry("k", "h", tricky, "draft"), Entry("k2", "h", "x", "draft")])
    assert len(path.read_bytes().split(b"\n")) == 3  # hai dòng + phần rỗng sau "\n" cuối
    assert load_store(tmp_path)["k"].vi == tricky


def test_load_reads_nested_jsonl_only(tmp_path):
    save_batch(tmp_path / "x" / "y" / "deep.jsonl", [Entry("deep", "h", "sâu", "draft")])
    save_batch(tmp_path / "top.jsonl", [Entry("top", "h", "trên", "draft")])
    (tmp_path / "ghi-chu.txt").write_text("không phải bản dịch", encoding="utf-8")
    (tmp_path / "batches.tsv").write_text("id\tnhom\n", encoding="utf-8")
    assert sorted(load_store(tmp_path)) == ["deep", "top"]


def test_load_empty_or_missing_root_is_empty(tmp_path):
    assert load_store(tmp_path) == {}
    assert load_store(tmp_path / "chua-co") == {}


def test_load_accepts_bom_blank_lines_and_missing_note(tmp_path):
    line = json.dumps({"key": "k", "hash": "h", "vi": "Chữ", "status": "draft"}, ensure_ascii=False)
    write_lines(tmp_path / "a.jsonl", "\ufeff" + line, "", "   ", "", encoding="utf-8")
    entry = load_store(tmp_path)["k"]
    assert (entry.vi, entry.note) == ("Chữ", "")


def test_load_accepts_crlf_line_endings(tmp_path):
    rows = [json.dumps({"key": k, "hash": "h", "vi": "x", "status": "draft"}) for k in ("a", "b")]
    (tmp_path / "a.jsonl").write_bytes("\r\n".join(rows).encode("utf-8"))
    assert sorted(load_store(tmp_path)) == ["a", "b"]


def test_malformed_json_names_file_and_line(tmp_path):
    good = json.dumps({"key": "k", "hash": "h", "vi": "x", "status": "draft"})
    write_lines(tmp_path / "a.jsonl", good, "{không phải json")
    with pytest.raises(ValueError, match=r"a\.jsonl.*2"):
        load_store(tmp_path)


@pytest.mark.parametrize("missing", ["key", "hash", "vi", "status"])
def test_missing_required_field_rejected(tmp_path, missing):
    obj = {"key": "k", "hash": "h", "vi": "x", "status": "draft"}
    del obj[missing]
    write_lines(tmp_path / "a.jsonl", json.dumps(obj))
    with pytest.raises(ValueError, match=missing):
        load_store(tmp_path)


def test_source_text_field_rejected_in_translation_file(tmp_path):
    obj = {"key": "k", "hash": "h", "vi": "x", "status": "draft", "src": "English text"}
    write_lines(tmp_path / "a.jsonl", json.dumps(obj))
    with pytest.raises(ValueError, match="src"):
        load_store(tmp_path)


def test_non_string_value_rejected(tmp_path):
    obj = {"key": "k", "hash": "h", "vi": 5, "status": "draft"}
    write_lines(tmp_path / "a.jsonl", json.dumps(obj))
    with pytest.raises(ValueError, match="vi"):
        load_store(tmp_path)


def test_non_object_line_rejected(tmp_path):
    write_lines(tmp_path / "a.jsonl", json.dumps(["k", "h", "x", "draft"]))
    with pytest.raises(ValueError, match=r"a\.jsonl"):
        load_store(tmp_path)


def test_unknown_status_rejected_on_load(tmp_path):
    obj = {"key": "k", "hash": "h", "vi": "x", "status": "approved"}
    write_lines(tmp_path / "a.jsonl", json.dumps(obj))
    with pytest.raises(ValueError, match="approved"):
        load_store(tmp_path)


def test_unknown_status_rejected_on_save(tmp_path):
    with pytest.raises(ValueError, match="done"):
        save_batch(tmp_path / "a.jsonl", [Entry("k", "h", "x", "done")])
    assert not (tmp_path / "a.jsonl").exists()


def test_duplicate_key_rejected_on_save(tmp_path):
    with pytest.raises(ValueError, match="k"):
        save_batch(tmp_path / "a.jsonl", [Entry("k", "h", "x", "draft"), Entry("k", "h", "y", "draft")])
    assert not (tmp_path / "a.jsonl").exists()


def test_save_creates_parent_directory_and_overwrites(tmp_path):
    path = tmp_path / "vi" / "a.jsonl"
    save_batch(path, [Entry("k1", "h", "cũ", "draft")])
    save_batch(path, [Entry("k2", "h", "mới", "draft")])
    assert list(load_store(tmp_path)) == ["k2"]


def test_failed_save_leaves_existing_file_and_no_temp_file(tmp_path):
    path = tmp_path / "a.jsonl"
    save_batch(path, [Entry("k", "h", "nguyên vẹn", "draft")])
    before = path.read_bytes()
    with pytest.raises(ValueError):  # UnicodeEncodeError: ký tự surrogate lẻ không mã hoá được UTF-8
        save_batch(path, [Entry("k", "h", "hỏng \ud800", "draft")])
    assert path.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == ["a.jsonl"]


def test_successful_save_leaves_no_temp_file(tmp_path):
    save_batch(tmp_path / "a.jsonl", [Entry("k", "h", "x", "draft")])
    assert [p.name for p in tmp_path.iterdir()] == ["a.jsonl"]


def test_load_file_reads_one_file_only(tmp_path):
    save_batch(tmp_path / "a.jsonl", [Entry("k1", "h", "một", "draft")])
    save_batch(tmp_path / "b.jsonl", [Entry("k2", "h", "hai", "final", "ghi chú")])
    assert load_file(tmp_path / "b.jsonl") == {"k2": Entry("k2", "h", "hai", "final", "ghi chú")}


def test_load_file_rejects_duplicate_key_and_bad_lines(tmp_path):
    line = json.dumps({"key": "k", "hash": "h", "vi": "x", "status": "draft"})
    write_lines(tmp_path / "dup.jsonl", line, line)
    with pytest.raises(ValueError, match=r"dup\.jsonl"):
        load_file(tmp_path / "dup.jsonl")
    write_lines(tmp_path / "bad.jsonl", json.dumps({"key": "k", "hash": "h", "vi": "x", "status": "nope"}))
    with pytest.raises(ValueError, match=r"bad\.jsonl:1"):
        load_file(tmp_path / "bad.jsonl")
