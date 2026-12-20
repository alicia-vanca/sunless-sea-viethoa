"""Dựng gói Markdown cho một lô. Chữ gốc chỉ được ghi trong work/packs/."""
import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from batches import RESULTS, Batch, load_batch_context, story_order
from check import BUILD_STATUSES, current_vi, group_translations, quality_name_map, shared_name_groups, token_counts
from common import iter_content_files, load_json
from glossary import Term, load_glossary, terms_in
from store import Entry, load_file, load_store
from units import Unit, iter_units, merge_units

ROOT = Path(__file__).resolve().parents[1]
RESULT_LABELS = {
    "DefaultEvent": "Kết quả thường",
    "SuccessEvent": "Thành công",
    "RareDefaultEvent": "Hiếm (kết quả thường)",
    "RareSuccessEvent": "Hiếm (thành công)",
}
# Tệp events lưu kết quả trong mỗi nhánh trước các trường chữ của lựa chọn.
RAW_RESULT_ORDER = ("SuccessEvent", "DefaultEvent", "RareDefaultEvent", "RareSuccessEvent")


def _escape(text: str) -> str:
    """Giữ ký tự Markdown và thẻ hiện nguyên văn trong tiêu đề và ô bảng."""
    return re.sub(r"([\\`*_{}\[\]<>|~])", r"\\\1", text).replace("\r", " ").replace("\n", " ")


def _fence(text: str, minimum: int) -> str:
    size = max((len(run) + 1 for run in re.findall(r"`+", text)), default=0)
    return "`" * max(size, minimum)


def _inline(text: str) -> str:
    fence = _fence(text, 1)
    return f"{fence} {text} {fence}" if text.startswith("`") or text.endswith("`") else f"{fence}{text}{fence}"


def _code(text: str, language: str = "text") -> str:
    fence = _fence(text, 3)
    return f"{fence}{language}\n{text}\n{fence}"


def _label(unit: Unit) -> str:
    stem, owner = unit.key.rsplit("/", 1)[0].split("/", 1)
    container = owner.split(":", 1)[0]
    if stem == "events":
        if container == "root" and unit.field == "Name":
            return "Tiêu đề event"
        if container == "ChildBranches":
            if unit.field == "Name":
                return "Lựa chọn"
            if unit.field == "Description":
                return "Mô tả lựa chọn"
        if container in RESULT_LABELS:
            return f"{RESULT_LABELS[container]} · {unit.field}"
    return unit.field


def _memory(pending: list[Unit], units: dict[str, Unit], store: dict[str, Entry],
            own_keys: set[str]) -> list[str]:
    targets: dict[str, list[str]] = defaultdict(list)
    for unit in pending:
        targets[unit.src].append(unit.key)
    lines = []
    for key, entry in sorted(store.items()):
        unit = units.get(key)
        if key in own_keys or unit is None or unit.src not in targets:
            continue
        vi = current_vi(unit, entry, BUILD_STATUSES)
        if vi is not None:
            keys = ", ".join(_inline(target) for target in targets[unit.src])
            lines.extend([f"- {_inline(key)} ({entry.status}) → {keys}", "", _code(vi), ""])
    return lines or ["Chưa có bản dịch đã duyệt cho câu trùng ở lô khác.", ""]


def _quality_tokens(rows: list[Unit], units: dict[str, Unit], store: dict[str, Entry]) -> list[str]:
    tokens = dict.fromkeys(token for unit in rows for token in token_counts(unit.src, {}) if token[0] != "d")
    if not tokens:
        return []
    names = quality_name_map(units, store)
    build_names = quality_name_map(units, store, BUILD_STATUSES)
    for members in shared_name_groups(units):
        name = members[0].src
        if len(group_translations(members, store)) > 1:
            names.pop(name, None)
        if len(group_translations(members, store, BUILD_STATUSES)) > 1:
            build_names.pop(name, None)
    lines = []
    for kind, name in tokens:
        if name in names:
            warning = " (tên quality cần duyệt trước khi chốt, còn draft)" if name not in build_names else ""
            lines.append(f"[{kind}:{name}] → [{kind}:{names[name]}]{warning}")
    if not lines:
        return []
    return ["### Tên quality trong token", "", _code("\n".join(lines)), ""]


def _render(batch: Batch, rows: list[Unit], units: dict[str, Unit], store: dict[str, Entry],
            terms: list[Term], own_keys: set[str]) -> str:
    pending = [units[key] for key in batch.keys]
    pending_keys = set(batch.keys)
    approved_terms = [term for term in terms if term.trang_thai == "approved"]
    matched = dict.fromkeys(term for row in rows for term in terms_in(row.src, approved_terms))
    lines = [
        f"# Gói ngữ cảnh {_inline(batch.id)}", "",
        "Đọc toàn bộ gói theo thứ tự truyện và làm theo [hướng dẫn văn phong](../../docs/van-phong.md) "
        "cùng [quy trình dịch, mục 1](../../docs/quy-trinh.md#1-nguyên-tắc-dịch).",
        "Dịch thủ công bằng tiếng Việt tự nhiên, giữ nghĩa, giọng gothic thời Victoria, hài hước khô "
        "và rùng rợn tiết chế. Giữ thẻ, token, placeholder và xuống dòng.",
        "Dùng thuật ngữ đã duyệt. Ghi thuật ngữ mới vào `note` theo mẫu `TERM? en => vi` "
        "và ghi cách xử lý khi phải đổi chơi chữ.", "",
        "## Thuật ngữ đã duyệt", "",
        "| en | vi | ghi_chu |", "| --- | --- | --- |",
    ]
    lines.extend(f"| {_escape(term.en)} | {_escape(term.vi)} | {_escape(term.ghi_chu)} |" for term in matched)
    lines.extend(["", "## Bản dịch có sẵn", ""])
    lines.extend(_memory(pending, units, store, own_keys | {row.key for row in rows}))
    lines.extend(["## Chữ gốc theo ngữ cảnh", ""])
    lines.extend(_quality_tokens(rows, units, store))
    rows_by_context = defaultdict(list)
    for row in rows:
        rows_by_context[row.context].append(row)
    for context in batch.contexts:
        lines.extend([f"### {_inline(context)}", ""])
        for row in rows_by_context[context]:
            role = "**Cần dịch**" if row.key in pending_keys else "**Chỉ để tham khảo**"
            lines.extend([f"#### {_label(row)}", "",
                          f"{role} · {_inline(row.key)} · hash {_inline(row.hash)}", "",
                          _code(row.src), ""])
            entry = store.get(row.key)
            vi = current_vi(row, entry)
            if vi is not None:
                lines.extend([f"Bản dịch hiện có ({entry.status})", "", _code(vi), ""])
    template = "\n".join(json.dumps(asdict(Entry(u.key, u.hash, "", "draft")), ensure_ascii=False) for u in pending)
    lines.extend(["## Mẫu đầu ra JSONL", "",
                  f"Ghi mỗi mục **Cần dịch** thành một dòng trong `translations/vi/{batch.id}.jsonl`. "
                  "Điền `vi` và giữ đúng `key`, `hash`.",
                  "Ghép theo `key` khi cập nhật tệp có sẵn, thay mục cũ hoặc thêm mục mới "
                  "và giữ nguyên mọi mục ngoài mẫu.", "", _code(template, "jsonl"), ""])
    return "\n".join(lines)


def _flat_event_order(rows: list[Unit]) -> list[Unit]:
    """Từ thứ tự trích, chuyển mỗi cụm kết quả về sau lựa chọn tương ứng."""
    by_owner = defaultdict(list)
    for row in rows:
        owner = row.key.rsplit("/", 1)[0]
        by_owner[owner].append(row)

    root_fields = []
    story = []
    embedded = []
    results: list[tuple[str, list[Unit]]] = []

    def emit_results() -> None:
        for _, result_rows in sorted(results, key=lambda item: RESULTS.index(item[0])):
            story.extend(result_rows)
        results.clear()

    for owner, group in by_owner.items():
        container = owner.partition(":")[0].removeprefix("events/")
        fields = story_order({}, group)
        if owner == group[0].context:
            root_fields.extend(fields)
        elif container in RAW_RESULT_ORDER:
            # Khi loại kết quả quay lại từ đầu, đã sang nhánh sau. Nhánh trước
            # có thể không có Name/Description nên chỉ để lại các mục kết quả.
            if results and RAW_RESULT_ORDER.index(container) <= RAW_RESULT_ORDER.index(results[-1][0]):
                emit_results()
            results.append((container, fields))
        elif container == "ChildBranches":
            story.extend(fields)
            emit_results()
        else:
            embedded.extend(group)
    emit_results()
    return root_fields + story + story_order({}, embedded)


def build_pack(batch: Batch, units: dict[str, Unit], store: dict[str, Entry], terms: list[Term]) -> str:
    """Dùng thứ tự khoá của lô hoặc thứ tự trích units khi bổ sung ngữ cảnh."""
    slots = defaultdict(list)
    by_context = defaultdict(list)
    for key in batch.keys:
        unit = units[key]
        slots[unit.context].append(unit)
    for unit in units.values():
        by_context[unit.context].append(unit)
    rows = []
    for context in batch.contexts:
        context_rows = by_context[context]
        pending = slots[context]
        if len(pending) == len(context_rows):
            rows.extend(pending)
        elif context.startswith("events/"):
            rows.extend(_flat_event_order(context_rows))
        else:
            rows.extend(story_order({}, context_rows))
    return _render(batch, rows, units, store, terms, set())


def _load_batch(batch_id: str, path: Path) -> Batch:
    index = load_json(path)
    if not isinstance(index, list):
        raise ValueError(f"{path}: chỉ mục phải là một danh sách lô")
    found = [row for row in index if isinstance(row, dict) and row.get("id") == batch_id]
    if len(found) != 1:
        raise ValueError(f"{path}: cần đúng một lô mang mã {batch_id}")
    row = found[0]
    if not isinstance(row.get("nhom"), str) or type(row.get("words")) is not int:
        raise ValueError(f"{path}: sai định dạng nhóm hoặc số từ của lô {batch_id}")
    for field in ("keys", "contexts"):
        value = row.get(field)
        if not isinstance(value, list) or not all(isinstance(s, str) for s in value) or len(value) != len(set(value)):
            raise ValueError(f"{path}: {field} của lô {batch_id} phải là danh sách chuỗi không trùng")
    return Batch(batch_id, row["nhom"], row["words"], row["contexts"], row["keys"])


def _tree_rows(batch: Batch, data: dict[str, list], units: dict[str, Unit]) -> list[Unit]:
    """Dùng cây gốc để đặt cả câu cần dịch và câu tham khảo ngay đúng nhánh."""
    contexts = set(batch.contexts)
    by_context = defaultdict(list)
    for row in units.values():
        if row.context in contexts:
            by_context[row.context].append(row)
    events = {f"events/root:{node['Id']}": node for node in data.get("events.json", []) if "Id" in node}
    return [row for context in batch.contexts
            for row in story_order(events.get(context, {}), by_context[context])]


def _run(batch_id: str, *, closed_context: bool = False) -> Path:
    if not re.fullmatch(r"[a-z0-9-]+", batch_id):
        raise ValueError(f"mã lô không hợp lệ: {batch_id}")
    batch = _load_batch(batch_id, ROOT / "work" / "batches" / "index.json")
    data = {name: load_json(path) for _, name, path in iter_content_files()}
    units = merge_units(iter_units(name, file_rows) for name, file_rows in data.items())
    if not units:
        raise ValueError("không tìm thấy dữ liệu game (kiểm tra SUNLESS_DATA_DIR)")
    contexts = set(batch.contexts)
    for key in batch.keys:
        if key not in units or units[key].context not in contexts:
            raise ValueError(f"khoá {key} đã mất hoặc đổi ngữ cảnh, chạy lại batches.py")
    words = sum(len(units[key].src.split()) for key in batch.keys)
    if words != batch.words:
        print(f"Cảnh báo: lô {batch.id} hiện có {words} từ, chỉ mục ghi {batch.words}. "
              "Gói dùng chữ gốc và hash hiện tại.", file=sys.stderr)

    store_root = ROOT / "translations" / "vi"
    own_file = store_root / f"{batch.id}.jsonl"
    store = load_batch_context(store_root, own_file) if closed_context else load_store(store_root)
    own_keys = set(load_file(own_file)) if own_file.is_file() else set()
    terms = load_glossary(ROOT / "glossary" / "thuat-ngu.tsv")
    rows = _tree_rows(batch, data, units)
    markdown = _render(batch, rows, units, store, terms, own_keys)
    output = ROOT / "work" / "packs" / f"{batch.id}.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".pack-") as temp:
        path = Path(temp) / output.name
        path.write_text(markdown, encoding="utf-8", newline="")
        path.replace(output)
    return output


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Dựng gói ngữ cảnh Markdown cho một lô.")
    parser.add_argument("batch_id", metavar="batch-id")
    parser.add_argument("--closed-context", action="store_true",
                        help="dùng kho đã chốt và lô hiện tại, cách ly các bản nháp khác")
    args = parser.parse_args(argv)
    try:
        output = _run(args.batch_id, closed_context=args.closed_context)
    except (OSError, ValueError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
