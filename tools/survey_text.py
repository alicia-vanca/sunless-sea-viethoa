"""Khảo sát chữ trong JSON của game: khối lượng, markup, token [q:], teaser, tên quality trùng."""
import collections
import re
import sys

from common import DATA_DIR, TEXT_KEYS, iter_content_files, load_json, walk_strings

TOKEN = re.compile(r"\[(qb?|d):([^\]]+)\]")
TAG = re.compile(r"</?[a-zA-Z]+[^>]*>")


def main():
    if not (DATA_DIR / "entities" / "events.json").exists():
        sys.exit(f"Không thấy {DATA_DIR}\\entities\\events.json. Hãy chạy game một lần trước.")

    uniq_global = {}
    tags = collections.Counter()
    tokens_by_field = collections.Counter()
    total = 0

    print("== Khối lượng chữ")
    for sub, name, path in iter_content_files():
        data = load_json(path)
        words = strings = 0
        uniq = {}
        for key, s in walk_strings(data):
            for m in TOKEN.finditer(s):
                tokens_by_field[(name, key, m.group(1))] += 1
            if key not in TEXT_KEYS or not s.strip():
                continue
            w = len(s.split())
            words += w
            strings += 1
            uniq.setdefault(s, w)
            uniq_global.setdefault(s, w)
            for t in TAG.findall(s):
                tags[re.sub(r"\s.*", ">", t.lower())] += 1
        total += words
        print(f"{sub}/{name}: từ={words} từ_không_trùng={sum(uniq.values())} "
              f"chuỗi={strings} chuỗi_không_trùng={len(uniq)}")
    print(f"TỔNG: từ={total} từ_không_trùng={sum(uniq_global.values())} "
          f"chuỗi_không_trùng={len(uniq_global)}")

    print("\n== Thẻ HTML")
    print(tags.most_common(20))

    print("\n== Token [q:]/[qb:]/[d:] theo (file, trường, loại)")
    for k, v in tokens_by_field.most_common():
        print(k, v)

    print("\n== Teaser")
    events = load_json(DATA_DIR / "entities" / "events.json")
    n = m = 0
    stack = [events]
    while stack:
        o = stack.pop()
        if isinstance(o, dict):
            if o.get("Teaser") and o.get("Description"):
                n += 1
                if o["Description"].startswith(o["Teaser"].rstrip(" -")[:30]):
                    m += 1
            stack.extend(o.values())
        elif isinstance(o, list):
            stack.extend(o)
    print(f"Teaser trùng phần đầu Description: {m}/{n}")

    print("\n== Tên quality trùng")
    qualities = load_json(DATA_DIR / "entities" / "qualities.json")
    names = collections.Counter(q["Name"] for q in qualities)
    print([(k, c) for k, c in names.items() if c > 1])


if __name__ == "__main__":
    main()
