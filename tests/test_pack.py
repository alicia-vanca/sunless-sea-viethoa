"""Gói ngữ cảnh chỉ dùng dữ liệu mô phỏng, không chép câu chữ của game."""
import json
from dataclasses import asdict

import pack
from batches import Batch
from glossary import Term
from store import Entry, save_batch
from units import Unit, iter_units, unit_hash


def event_unit(owner, field, src, root=1):
    return Unit(f"events/{owner}/{field}", "events.json", field, src, unit_hash(src),
                f"events/root:{root}")


def as_units(*rows):
    return {u.key: u for u in rows}


def as_batch(*rows):
    return Batch("08-pier-01", "pier", sum(len(u.src.split()) for u in rows),
                 list(dict.fromkeys(u.context for u in rows)), [u.key for u in rows])


def entry(unit, vi, status="final", *, hash_):
    return Entry(unit.key, hash_, vi, status)


def current(unit, vi, status="final"):
    return entry(unit, vi, status, hash_=unit.hash)


def test_memory_only_uses_exact_live_reviewed_or_final_duplicates():
    target = event_unit("root:1", "Name", "Wait.")
    other_target = event_unit("ChildBranches:11", "Name", "Wait.")
    final = event_unit("root:2", "Name", "Wait.", root=2)
    reviewed = event_unit("root:3", "Name", "Wait.", root=3)
    draft = event_unit("root:4", "Name", "Wait.", root=4)
    stale = event_unit("root:5", "Name", "Wait.", root=5)
    case = event_unit("root:6", "Name", "wait.", root=6)
    spacing = event_unit("root:7", "Name", " Wait.", root=7)
    blank = event_unit("root:8", "Name", "Wait.", root=8)
    orphan = event_unit("root:9", "Name", "Wait.", root=9)
    store = {e.key: e for e in [
        current(other_target, "Bản cùng lô"),
        current(final, "Hãy đợi."),
        current(reviewed, "Cứ đợi."),
        current(draft, "Bản nháp", "draft"),
        entry(stale, "Bản quá hạn", hash_=unit_hash("Wait awhile.")),
        current(case, "Bản khác hoa thường"),
        current(spacing, "Bản khác khoảng trắng"),
        current(blank, "  "),
        current(orphan, "Bản không thấy trong dữ liệu"),
    ]}

    md = pack.build_pack(as_batch(target, other_target),
                         as_units(target, other_target, final, reviewed, draft, stale, case, spacing, blank),
                         store, [])
    memory = md.split("## Bản dịch có sẵn", 1)[1].split("\n## ", 1)[0]

    assert final.key in memory and "Hãy đợi." in memory
    assert reviewed.key in memory and "Cứ đợi." in memory
    assert f"- `{other_target.key}`" not in memory and "Bản cùng lô" not in memory
    assert all(u.key not in memory for u in [draft, stale, case, spacing, blank, orphan])


def test_source_order_result_labels_literal_text_and_jsonl():
    title = event_unit("root:1", "Name", "A painted pier")
    choice = event_unit("ChildBranches:11", "Name", "Inspect the beam")
    desc = event_unit("ChildBranches:11", "Description", "<i>Look</i>\r\n\r\n# **[chalk]** | {mark}\r\n```\r\n\t")
    default = event_unit("DefaultEvent:12", "Name", "Ordinary")
    success = event_unit("SuccessEvent:13", "Name", "Success")
    rare_default = event_unit("RareDefaultEvent:14", "Name", "Rare mishap")
    rare_success = event_unit("RareSuccessEvent:15", "Name", "Rare success")
    order = (title, choice, desc, default, success, rare_default, rare_success)
    batch = as_batch(*order)

    md = pack.build_pack(batch, as_units(*reversed(order)), {}, [])

    assert "van-phong.md" in md and "quy-trinh.md" in md
    assert [md.index(u.key) for u in order] == sorted(md.index(u.key) for u in order)
    assert all(text in md for text in [
        "Tiêu đề event", "Lựa chọn", "Mô tả lựa chọn", "Kết quả thường", "Thành công",
        "Hiếm (kết quả thường)", "Hiếm (thành công)",
    ])
    assert "~~~~text\n" + desc.src in md or "````text\n" + desc.src in md
    assert all(u.hash in md for u in order)
    output = md.split("## Mẫu đầu ra JSONL", 1)[1]
    rows = [json.loads(line) for line in output.splitlines() if line.startswith("{")]
    assert rows == [
        {"key": u.key, "hash": u.hash, "vi": "", "status": "draft", "note": ""} for u in order
    ]


def test_glossary_is_filtered_and_safe_in_table():
    first = event_unit("root:1", "Name", "The shoal and a beacon!")
    second = event_unit("root:1", "Description", "More shoals.")
    shoal = Term("shoal", "bãi cạn", "noun", "Dùng | giữ <i> và **", "approved", ())
    beacon = Term("beacon", "đèn hiệu riêng", "noun", "", "proposed", ())
    absent = Term("whale", "cá voi", "noun", "", "approved", ())
    cross_unit = Term("beacon! More", "khớp xuyên câu", "noun", "", "approved", ())

    md = pack.build_pack(as_batch(first, second), as_units(first, second), {},
                         [shoal, beacon, absent, cross_unit])

    assert md.count("| shoal | bãi cạn |") == 1
    assert r"\|" in md and "<i>" not in md
    assert all(term.vi not in md for term in [beacon, absent, cross_unit])


def test_quality_token_uses_its_name_and_status_without_touching_source():
    src = "[q:Gauge] [qb:Gauge] [d:Gauge] [q:Reserve] [q:Old Name] [q:unknown:name]"
    prompt = event_unit("root:1", "Description", src)
    gauge, reserve, old = iter_units("qualities.json", [
        {"Id": 31, "Name": "Gauge"}, {"Id": 32, "Name": "Reserve"}, {"Id": 33, "Name": "Old Name"}
    ])
    store = {e.key: e for e in [
        current(gauge, "Đồng Hồ"), current(reserve, "Dự Trữ", "draft"),
        entry(old, "Đã Cũ", hash_=unit_hash("Older Name")),
    ]}
    md = pack.build_pack(as_batch(prompt), as_units(prompt, gauge, reserve, old), store, [])

    assert "[q:Gauge] → [q:Đồng Hồ]" in md
    assert "[qb:Gauge] → [qb:Đồng Hồ]" in md
    assert "[q:Reserve] → [q:Dự Trữ]" in md and "draft" in md.split(src, 1)[0]
    assert src in md
    assert "[d:Đồng Hồ]" not in md and "Đã Cũ" not in md


def write_index(root, batch):
    path = root / "work" / "batches" / "index.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps([asdict(batch)]), encoding="utf-8")


def reopened_event():
    # Thứ tự thuộc tính mô phỏng file game, trong đó ChildBranches đứng trước Name.
    return [{
        "Id": 1,
        "ChildBranches": [
            {"Id": 11, "DefaultEvent": {"Id": 12, "Description": "The bell sounds."},
             "Name": "Ring the bell"},
            {"Id": 13, "Name": "The bell sounds."},
        ],
        "Name": "On the pier",
    }]


def test_build_pack_restores_raw_event_order_and_keeps_own_context_out_of_memory():
    raw = reopened_event()
    raw.append({"Id": 2, "Description": "The bell sounds."})
    rows = {u.key: u for u in iter_units("events.json", raw)}
    result = rows["events/DefaultEvent:12/Description"]
    title = rows["events/root:1/Name"]
    choice1 = rows["events/ChildBranches:11/Name"]
    choice2 = rows["events/ChildBranches:13/Name"]
    elsewhere = rows["events/root:2/Description"]
    entries = [current(title, "Trên Bến"), current(choice2, "Chuông đã reo."),
               current(elsewhere, "Chuông vang.", "reviewed")]

    md = pack.build_pack(as_batch(result), rows, {entry.key: entry for entry in entries}, [])

    memory, story = md.split("## Bản dịch có sẵn", 1)[1].split("## Chữ gốc theo ngữ cảnh", 1)
    assert elsewhere.key in memory and "Chuông vang." in memory
    assert choice2.key not in memory and "Chuông đã reo." not in memory
    assert "Chuông đã reo." in story
    order = [story.index(u.key) for u in [title, choice1, result, choice2]]
    assert order == sorted(order)


def test_output_template_explains_how_to_preserve_existing_rows():
    row = event_unit("root:1", "Name", "A changed title")
    md = pack.build_pack(as_batch(row), as_units(row), {}, [])
    guide = md.split("## Mẫu đầu ra JSONL", 1)[1]

    assert "Ghép theo `key`" in guide
    assert "thay mục cũ" in guide
    assert "giữ nguyên mọi mục ngoài mẫu" in guide


def test_cli_loads_root_tree_and_excludes_already_done_keys_from_own_memory(tmp_path, monkeypatch):
    raw = reopened_event()
    rows = {u.key: u for u in iter_units("events.json", raw)}
    result = rows["events/DefaultEvent:12/Description"]
    title = rows["events/root:1/Name"]
    choice1 = rows["events/ChildBranches:11/Name"]
    choice2 = rows["events/ChildBranches:13/Name"]
    batch = as_batch(result)
    write_index(tmp_path, batch)
    source = tmp_path / "events.json"
    source.write_text(json.dumps(raw), encoding="utf-8")
    glossary = tmp_path / "glossary" / "thuat-ngu.tsv"
    glossary.parent.mkdir()
    glossary.write_text("en\tvi\tloai\tghi_chu\ttrang_thai\tcam\n", encoding="utf-8")
    save_batch(tmp_path / "translations" / "vi" / f"{batch.id}.jsonl",
               [current(title, "Trên Bến"), current(choice2, "Chuông reo.")])
    monkeypatch.setattr(pack, "ROOT", tmp_path)
    monkeypatch.setattr(pack, "iter_content_files", lambda: iter([("entities", "events.json", source)]))

    assert pack.main([batch.id]) == 0

    md = (tmp_path / "work" / "packs" / f"{batch.id}.md").read_text(encoding="utf-8")
    order = [md.index(u.key) for u in [title, choice1, result, choice2]]
    assert order == sorted(order)
    assert "Trên Bến" in md and "Chuông reo." in md
    assert md.count("\n**Cần dịch** · ") == 1
    assert md.count("**Chỉ để tham khảo**") == 3
    assert choice2.key not in md.split("## Bản dịch có sẵn", 1)[1].split("\n## ", 1)[0]

    (tmp_path / "translations" / "batches.tsv").write_text(
        "id\tnhom\twords\ttrang_thai\tdiem\tghi_chu\n"
        f"{batch.id}\te\t1\tdang-dich\t\t\nother\te\t1\tdang-ra\t\t\n", encoding="utf-8")
    (tmp_path / "translations" / "vi" / "other.jsonl").write_text('{"key":', encoding="utf-8")
    assert pack.main([batch.id]) == 1
    assert pack.main([batch.id, "--closed-context"]) == 0
    assert (tmp_path / "work" / "packs" / f"{batch.id}.md").read_text(encoding="utf-8") == md


def test_cli_rejects_removed_index_key(tmp_path, monkeypatch, capsys):
    missing = event_unit("root:1", "Name", "An obsolete title")
    batch = as_batch(missing)
    write_index(tmp_path, batch)
    source = tmp_path / "events.json"
    source.write_text('[{"Id": 2, "Name": "A new title"}]', encoding="utf-8")
    monkeypatch.setattr(pack, "ROOT", tmp_path)
    monkeypatch.setattr(pack, "iter_content_files", lambda: iter([("entities", "events.json", source)]))

    assert pack.main([batch.id]) == 1
    assert missing.key in capsys.readouterr().err
    assert not (tmp_path / "work" / "packs" / f"{batch.id}.md").exists()
