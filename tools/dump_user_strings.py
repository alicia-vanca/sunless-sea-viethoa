"""Trích chuỗi literal (#US heap) và tên tài nguyên nhúng từ một DLL .NET.

Mặc định đọc Sunless.Game.dll. Ví dụ:
    python tools/dump_user_strings.py Failbetter.Core.dll reports/us_core.txt
"""
import sys
from pathlib import Path

import dnfile

from common import MANAGED


def read_user_strings(pe):
    heap = pe.net.user_strings
    raw = pe.get_data(heap.rva, heap.sizeof())
    out, i = [], 1
    while i < len(raw):
        b = raw[i]
        if b & 0x80 == 0:
            n, h = b, 1
        elif b & 0xC0 == 0x80:
            n, h = ((b & 0x3F) << 8) | raw[i + 1], 2
        else:
            n, h = ((b & 0x1F) << 24) | (raw[i + 1] << 16) | (raw[i + 2] << 8) | raw[i + 3], 4
        if n > 1:
            out.append(raw[i + h:i + h + n - 1].decode("utf-16-le", "replace"))
        i += h + n
    return out


def main():
    dll = Path(sys.argv[1]) if len(sys.argv) > 1 else MANAGED / "Sunless.Game.dll"
    if not dll.is_absolute() and not dll.exists():
        dll = MANAGED / dll
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("reports") / f"us_{dll.stem}.txt"
    pe = dnfile.dnPE(str(dll))
    for res in pe.net.resources or []:
        name = res.name.value if hasattr(res.name, "value") else res.name
        print(f"RES {name} {len(res.data or b'')}")
    strings = read_user_strings(pe)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(s.replace("\n", "\\n") for s in strings), encoding="utf-8")
    print(f"{len(strings)} chuỗi -> {out}")


if __name__ == "__main__":
    main()
