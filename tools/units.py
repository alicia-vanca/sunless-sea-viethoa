"""Trích các mục dịch (unit) từ JSON gốc của game.

Mỗi chuỗi chữ (trường thuộc TEXT_KEYS) có một khoá ổn định, dựng theo "chủ" (owner) là
object gần nhất có `Id` (hoặc `Name` nếu không có `Id`). Các bản sao nhúng của cùng một
object (vd. `MoveToArea`, `Deck`) cho cùng một khoá nên chỉ dịch một lần; `iter_string_slots`
liệt kê mọi vị trí để `build` áp bản dịch cho cả các bản sao.
"""
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from common import NAME_KEYED, TEXT_KEYS

ROOT_CONTAINER = "root"
AREA_CONTAINER = "MoveToArea"
AREA_PREFIX = "areas/root"


@dataclass(frozen=True)
class Unit:
    key: str
    file: str
    field: str
    src: str
    hash: str
    context: str


def unit_hash(src: str) -> str:
    """12 ký tự đầu của SHA-1 (hex) trên UTF-8 của `src` nguyên văn."""
    return hashlib.sha1(src.encode("utf-8")).hexdigest()[:12]


def _owner(obj: dict, container: str) -> str | None:
    """`<container>:<Id>`, nếu không có Id thì `<container>:@<Name>`, không có cả hai thì None."""
    obj_id = obj.get("Id")
    if obj_id is not None:
        return f"{container}:{obj_id}"
    name = obj.get("Name")
    if isinstance(name, str) and name:
        return f"{container}:@{name}"
    return None


def _prefix(obj: dict, container: str, stem: str) -> str | None:
    """Tiền tố khoá của object, hoặc None nếu object kế thừa chủ của cha."""
    if container == AREA_CONTAINER and obj.get("Id") is not None:
        return f"{AREA_PREFIX}:{obj['Id']}"
    owner = _owner(obj, container)
    return None if owner is None else f"{stem}/{owner}"


def _is_translatable(file_name: str, field: str, value, is_root: bool) -> bool:
    if field not in TEXT_KEYS or not isinstance(value, str) or not value.strip():
        return False
    if field == "Name":
        if is_root and file_name in NAME_KEYED:
            return False
        if value.startswith("_"):
            return False
    return True


def _walk(file_name, node, container, parent_prefix, context, stem, is_root, assign):
    if isinstance(node, list):
        for item in node:
            yield from _walk(file_name, item, container, parent_prefix, context, stem, False, assign)
        return
    if not isinstance(node, dict):
        return
    prefix = _prefix(node, container, stem) or parent_prefix
    for field, value in node.items():
        if isinstance(value, (dict, list)):
            yield from _walk(file_name, value, field, prefix, context, stem, False, assign)
        elif _is_translatable(file_name, field, value, is_root):
            yield assign(f"{prefix}/{field}", value), node, field, context


def _slots(file_name: str, data: list):
    """Sinh (khoá, object chứa, tên trường, context) cho mọi chuỗi cần dịch, theo thứ tự duyệt.

    Cùng một khoá nhưng khác câu gốc thì câu khác đầu tiên thêm hậu tố `~2`, câu khác thứ ba
    `~3`... để mỗi khoá chỉ ứng với một câu gốc.
    """
    stem = Path(file_name).stem
    distinct: dict[str, list[str]] = {}

    def assign(base_key: str, src: str) -> str:
        variants = distinct.setdefault(base_key, [])
        if src not in variants:
            variants.append(src)
        index = variants.index(src)
        return base_key if index == 0 else f"{base_key}~{index + 1}"

    for root in data:
        owner = _owner(root, ROOT_CONTAINER)
        if owner is None:
            raise ValueError(f"{file_name}: object gốc không có Id lẫn Name: {str(root)[:80]}")
        prefix = f"{stem}/{owner}"
        yield from _walk(file_name, root, ROOT_CONTAINER, prefix, prefix, stem, True, assign)


def iter_units(file_name: str, data: list) -> Iterator[Unit]:
    """Mỗi khoá một mục dịch (bản sao nhúng chỉ trả một lần)."""
    seen = set()
    for key, holder, field, context in _slots(file_name, data):
        if key in seen:
            continue
        seen.add(key)
        src = holder[field]
        yield Unit(key=key, file=file_name, field=field, src=src, hash=unit_hash(src), context=context)


def iter_string_slots(file_name: str, data: list) -> Iterator[tuple[str, dict, str]]:
    """Mọi vị trí chuỗi cần dịch (khoá, object chứa, tên trường), kể cả bản sao nhúng."""
    for key, holder, field, _ in _slots(file_name, data):
        yield key, holder, field
