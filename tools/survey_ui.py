"""Liệt kê chữ tĩnh của uGUI Text trong prefab và scene."""
import collections

import UnityPy
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator

from common import MANAGED, UNITY_DATA, UNITY_VERSION

FILES = ["resources.assets", "level0", "level1", "level2", "level3"]


def main():
    gen = TypeTreeGenerator(UNITY_VERSION)
    gen.load_local_dll_folder(str(MANAGED))
    texts = collections.Counter()
    for name in FILES:
        env = UnityPy.load(str(UNITY_DATA / name))
        env.typetree_generator = gen
        count = 0
        for obj in env.objects:
            if obj.type.name != "MonoBehaviour":
                continue
            try:
                tree = obj.read_typetree()
            except Exception:
                continue
            if isinstance(tree, dict) and "m_Text" in tree and (tree["m_Text"] or "").strip():
                count += 1
                texts[tree["m_Text"]] += 1
        print(f"{name}: {count} Text có chữ")
    print(f"Không trùng: {len(texts)} chuỗi, {sum(len(s.split()) for s in texts)} từ\n")
    for s in sorted(texts, key=len):
        print(repr(s))


if __name__ == "__main__":
    main()
