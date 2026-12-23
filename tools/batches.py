"""Chia các mục còn thiếu thành lô, giữ nguyên từng ngữ cảnh gốc.

Chỉ bảng tiến độ được đưa vào Git. Chữ gốc, danh sách khoá và ngoại lệ
theo context nằm trong work/batches/. Chạy lại sau khi dịch xong một lô
không được tái sử dụng mã của lô ấy cho những câu chưa dịch.
"""
import csv
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

from common import iter_content_files, load_json
from store import load_file, load_store
from units import Unit, iter_units, merge_units

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ("id", "nhom", "words", "trang_thai", "diem", "ghi_chu")
PRIORITY = {"Tutorials": 1, "qualities": 2, "CombatAttacks": 3, "CombatItems": 3,
            "areas": 4, "exchanges": 5, "personas": 6, "events": 8}
EARLY = ("BasicAbility", "SidebarAbility", "SpecificAbility", "Menace", "MinorLateral",
         "Goods", "Ship", "Companion")
FIELDS = ("Name", "Description", "Teaser", "ButtonText", "CompletionMessage",
          "LevelDescriptionText", "ChangeDescriptionText", "EnhancementsDescription",
          "AvailableAt", "HumanName", "MoveMessage", "Tooltip")
RESULTS = ("DefaultEvent", "SuccessEvent", "RareDefaultEvent", "RareSuccessEvent")


@dataclass
class Batch:
    id: str
    nhom: str
    words: int
    contexts: list[str]
    keys: list[str]


def group_of(root: dict, qualities: dict[int, dict],
             overrides: dict[str, str] | None = None) -> str:
    """Ưu tiên ngoại lệ, rồi Tag phổ biến nhất (hoà thì lấy cái gặp trước)."""
    context = f"events/root:{root['Id']}"
    if overrides and context in overrides:
        return overrides[context]
    tags = Counter()
    for req in root.get("QualitiesRequired") or ():
        embedded = req.get("AssociatedQuality") or {}
        quality = qualities.get(req.get("AssociatedQualityId") or embedded.get("Id"), embedded)
        tag = (quality.get("Tag") or "").strip()
        if tag:
            tags[tag] += 1
    return tags.most_common(1)[0][0] if tags else f"id-{root['Id'] // 1000}"


def slug(name: str) -> str:
    raw = unicodedata.normalize("NFKD", name.lower().replace("đ", "d"))
    ascii_name = raw.encode("ascii", "ignore").decode()
    return re.sub("[^a-z0-9]+", "-", ascii_name).strip("-") or "nhom"


def _context_order(context):
    owner = context.split(":", 1)[1]
    return (0, int(owner)) if owner.isdecimal() else (1, owner)


def story_order(root: dict, rows: list[Unit]) -> list[Unit]:
    """Đọc tiêu đề trước lựa chọn, mỗi kết quả ngay sau lựa chọn mẹ.

    JSON của game thường đặt ChildBranches trước Name, kết quả trước nút.
    Không thay thứ tự duyệt lúc tạo khoá vì như vậy sẽ đổi hậu tố ~2.
    """
    order = {}

    def add(node, container):
        if not node:
            return
        owner = node.get("Id")
        if owner is None:
            owner = "@" + str(node.get("Name", ""))
        order.setdefault(f"{container}:{owner}", len(order))
        for branch in node.get("ChildBranches") or ():
            add(branch, "ChildBranches")
            for result in RESULTS:
                add(branch.get(result), result)

    add(root, "root")

    def rank(u):
        owner = u.key.split("/", 1)[1].rsplit("/", 1)[0]
        field = FIELDS.index(u.field) if u.field in FIELDS else len(FIELDS)
        return order.get(owner, len(order)), field

    return sorted(rows, key=rank)


def make_batches(units: list[Unit], data: dict[str, list], max_words: int = 6000,
                 overrides: dict[str, str] | None = None) -> list[Batch]:
    """Xếp tham lam các Unit cần dịch. Giữ nguyên context lớn hơn trần."""
    if max_words < 1:
        raise ValueError("max_words phải dương")
    qualities = {q["Id"]: q for q in data.get("qualities.json", data.get("qualities", []))}
    roots = {e["Id"]: e for e in data.get("events.json", data.get("events", []))}
    by_context = defaultdict(list)
    for unit in units:
        by_context[unit.context].append(unit)
    groups = defaultdict(list)
    totals = Counter()
    for context in sorted(by_context, key=_context_order):
        rows = by_context[context]
        stem, owner = context.split("/root:", 1)
        name = stem
        if stem == "events":
            root = roots.get(int(owner), {"Id": int(owner)})
            name = group_of(root, qualities, overrides)
            rows = story_order(root, rows)
        elif stem == "qualities":
            category = qualities.get(int(owner), {}).get("Category") or "Unspecified"
            name = f"qualities-{category}"
            rows = story_order({}, rows)
        else:
            rows = story_order({}, rows)
        size = sum(len(u.src.split()) for u in rows)
        group = (PRIORITY.get(stem, 7), name)
        groups[group].append((context, rows, size))
        totals[group] += size

    def priority(group):
        tier, name = group
        category = name.removeprefix("qualities-")
        if tier == PRIORITY["events"]:
            rank = -totals[group]
        elif tier == PRIORITY["qualities"] and category in EARLY:
            rank = EARLY.index(category) - len(EARLY)
        else:
            rank = 0
        return tier, rank, name.casefold(), name

    batches = []
    counts = Counter()
    for group in sorted(groups, key=priority):
        tier, name = group
        prefix = f"{tier:02d}-{slug(name)}"
        batch = None
        for context, rows, size in groups[group]:
            if batch is None or batch.words + size > max_words:
                counts[prefix] += 1
                batch = Batch(f"{prefix}-{counts[prefix]:02d}", name, 0, [], [])
                batches.append(batch)
            batch.words += size
            batch.contexts.append(context)
            batch.keys.extend(u.key for u in rows)
    return batches


def _read_table(path, columns):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        if reader.fieldnames != list(columns):
            raise ValueError(f"{path}: cần các cột {', '.join(columns)}")
        rows = {}
        for row in reader:
            key = row[columns[0]]
            if not key or not row["nhom"].strip() or None in row or None in row.values():
                raise ValueError(f"{path}:{reader.line_num}: dòng không hợp lệ")
            if key in rows:
                raise ValueError(f"{path}:{reader.line_num}: trùng {key}")
            rows[key] = row
        return rows


def closed_batch_ids(path: Path) -> set[str]:
    """Lô đã chốt trong bảng tiến độ. Kho chưa chia lô có thể chưa có bảng."""
    return {code for code, row in _read_table(path, COLUMNS).items() if row["trang_thai"] == "xong"}


def load_batch_context(root: Path, current: Path):
    """Chỉ cách ly những lô khác đang mở. Giữ kho G2 và kiểm chặt mọi lô đã chốt."""
    path = root.parent / "batches.tsv"
    if not path.is_file():
        raise FileNotFoundError(f"Thiếu bảng tiến độ: {path}")
    rows = _read_table(path, COLUMNS)
    closed = {code for code, row in rows.items() if row["trang_thai"] == "xong"}
    exclude = set(rows) - closed
    if current.resolve().parent == root.resolve():
        exclude.discard(current.stem)
    return load_store(root, final_batches=closed, exclude_batches=exclude)


def _write_tracker(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tsv.tmp")
    try:
        with tmp.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, COLUMNS, delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def generate(data: dict[str, list], repo: Path, max_words: int = 6000) -> list[Batch]:
    work = repo / "work/batches"
    tracker = repo / "translations/batches.tsv"
    vi = repo / "translations/vi"
    old = _read_table(tracker, COLUMNS)
    overrides = {k: v["nhom"] for k, v in
                 _read_table(work / "overrides.tsv", ("context", "nhom")).items()}
    store = load_store(vi)
    units = merge_units(iter_units(name, rows) for name, rows in data.items())
    if not units:
        raise ValueError("Không tìm thấy dữ liệu game (kiểm tra SUNLESS_DATA_DIR).")
    pending = {k: u for k, u in units.items() if k not in store
               or u.hash != store[k].hash or not store[k].vi.strip()}

    # Một câu đã có trong tệp nào thì chỉ được sửa trong tệp đó.
    owners = {}
    for path in sorted(vi.rglob("*.jsonl")):
        for key in load_file(path):
            if key not in units:
                continue
            context = units[key].context
            previous = owners.setdefault(context, path.stem)
            if previous != path.stem:
                raise ValueError(f"{context}: đã chia giữa {previous} và {path.stem}")

    # Giữ nguyên lô đang dịch. Trên máy mới, dựng lại ranh giới từ
    # toàn bộ kế hoạch, kể cả phần đã dịch (trừ lô thử trước Plan 03).
    reserved = set(owners.values()) | {
        code for code, row in old.items() if row["trang_thai"] in {"dang-dich", "xong"}
    }
    planned = make_batches(list(pending.values()), data, max_words, overrides)
    group = {context: batch.nhom for batch in planned for context in batch.contexts}
    index = work / "index.json"
    if index.exists():
        previous_batches = [Batch(**row) for row in load_json(index)]
    elif old:
        managed = {code for code in old if re.match(r"\d{2}-", code)}
        pool = [u for u in units.values() if u.context not in owners or owners[u.context] in managed]
        previous_batches = make_batches(pool, data, max_words, overrides)
    else:
        previous_batches = []

    sizes = Counter()
    for u in pending.values():
        sizes[u.context] += len(u.src.split())
    assigned = Counter()
    for context, code in owners.items():
        assigned[code] += sizes[context]
    for previous in previous_batches:
        code = previous.id
        if code not in old or old[code]["trang_thai"] == "xong":
            continue
        for context in previous.contexts:
            if context not in sizes or context in owners:
                continue
            if old[code]["trang_thai"] == "cho-dich" and group[context] != previous.nhom:
                continue
            if assigned[code] and assigned[code] + sizes[context] > max_words:
                continue
            owners[context] = code
            assigned[code] += sizes[context]
            reserved.add(code)

    # Xếp riêng các cây đã nhận và phần trống. Cây mới không được
    # nhập vào lô đang dịch hoặc lô đã chốt khi cập nhật dữ liệu.
    active = {}
    for part in planned:
        for key in part.keys:
            unit = pending[key]
            if unit.context not in owners:
                continue
            code = owners[unit.context]
            row = old.setdefault(code, dict(id=code, nhom=part.nhom, trang_thai="dang-dich",
                                            diem="", ghi_chu=""))
            batch = active.setdefault(code, Batch(code, row["nhom"], 0, [], []))
            if not batch.contexts or batch.contexts[-1] != unit.context:
                batch.contexts.append(unit.context)
            batch.keys.append(key)
            batch.words += len(unit.src.split())
            if key in store or row["trang_thai"] == "xong":
                row.update(trang_thai="dang-dich", diem="")

    free = [u for u in pending.values() if u.context not in owners]
    for batch in make_batches(free, data, max_words, overrides):
        prefix, number = batch.id.rsplit("-", 1)
        n = int(number)
        while batch.id in reserved or (batch.id in old and old[batch.id]["nhom"] != batch.nhom):
            n += 1
            batch.id = f"{prefix}-{n:02d}"
        reserved.add(batch.id)
        active[batch.id] = batch
        old.setdefault(batch.id, dict(id=batch.id, nhom=batch.nhom, trang_thai="cho-dich",
                                      diem="", ghi_chu=""))

    for code, batch in active.items():
        old[code]["words"] = str(batch.words)
    batches = [active[code] for code in old if code in active]
    work.mkdir(parents=True, exist_ok=True)
    for b in batches:
        with (work / f"{b.id}.src.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
            for k in b.keys:
                u = units[k]
                record = dict(key=k, src=u.src, context=u.context, field=u.field)
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    (work / "index.json").write_text(
        json.dumps([asdict(b) for b in batches], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    keep = reserved | set(owners.values())
    _write_tracker(tracker, [row for code, row in old.items()
                             if code in keep or row["trang_thai"] != "cho-dich"])
    return batches


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        data = {name: load_json(path) for _, name, path in iter_content_files()}
        batches = generate(data, ROOT)
    except (OSError, ValueError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    print(f"{len(batches)} lô, {sum(len(b.keys) for b in batches)} mục, "
          f"{sum(b.words for b in batches)} từ chưa dịch.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
