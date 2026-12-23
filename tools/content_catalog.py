"""Biên dịch các chuỗi JSON thay đổi thành vùng byte UTF-8 cho FileHelper.ReadTextFile."""
from hashlib import sha256
import json
import re
from struct import pack

from build import STORE_ROOT, load_build_store, translate_content
from common import CONTENT_FILES, iter_content_files, load_json
import frame

# Chỉ quét chuỗi sau khi json.loads đã kiểm tra tài liệu. Tính cả khoá và chuỗi trong mảng.
QUOTED = re.compile(rb'"(?:[^"\\]++|\\.)*+"')


def strings(node):
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)
    elif isinstance(node, str):
        yield node


def differences(source, before, after):
    """Chỉ thay giá trị chuỗi. Kiểm tra kết quả bằng cách đọc lại JSON đã ghép."""
    result = bytearray()
    edits = []
    pos = 0
    for match, old, new in zip(QUOTED.finditer(source), strings(before), strings(after), strict=True):
        if new == old:
            continue
        replacement = json.dumps(new, ensure_ascii=False).encode()
        result.extend(source[pos:match.start()])
        result.extend(replacement)
        pos = match.end()
        edits.append((match.start(), len(match[0]), replacement))
    result.extend(source[pos:])
    if json.loads(result) != after:
        raise ValueError("Dữ liệu sau khi ghép khác bản dịch đã duyệt.")
    return edits


def write_catalog(path, sources, base, translated):
    # VI01, sau đó các nhóm [đường dẫn, SHA-256 nguồn, số thay đổi, các vùng thay thế].
    # Mỗi số là int32 little-endian, mỗi chuỗi là độ dài byte kèm UTF-8.
    with path.open("wb") as out:
        out.write(b"VI01")
        for relative, raw in sources.items():
            name = relative.split("/")[1]
            source = raw.removeprefix(b"\xef\xbb\xbf")
            edits = differences(source, base[name], translated[name])
            if not edits:
                continue
            encoded = relative.encode()
            out.write(pack("<i", len(encoded)) + encoded + sha256(source).digest() + pack("<i", len(edits)))
            for start, length, replacement in edits:
                out.write(pack("<iii", start, length, len(replacement)) + replacement)


def build_content(path, frame_path=None):
    files = list(iter_content_files())
    if len(files) != sum(map(len, CONTENT_FILES.values())):
        raise ValueError("Thiếu dữ liệu gốc. Chạy game một lần rồi dựng lại mod.")
    base = {name: load_json(file) for _, name, file in files}
    translated, report = translate_content(base, load_build_store(STORE_ROOT))
    sources = {f"{folder}/{name}": file.read_bytes() for folder, name, file in files}
    write_catalog(path, sources, base, translated)
    if frame_path:
        frame.write(frame_path, frame.content_frame(sources, base, load_build_store(STORE_ROOT)))
    return report
