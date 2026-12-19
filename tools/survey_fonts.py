"""Kiểm tra font trong resources.assets có đủ ký tự tiếng Việt hay không."""
import io

import UnityPy
from fontTools.ttLib import TTFont

from common import UNITY_DATA

VI = ("ăâđêôơưĂÂĐÊÔƠƯáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợ"
      "úùủũụứừửữựýỳỷỹỵẠẤỰ")


def main():
    env = UnityPy.load(str(UNITY_DATA / "resources.assets"))
    for obj in env.objects:
        if obj.type.name != "Font":
            continue
        tree = obj.read_typetree()
        data = bytes(tree.get("m_FontData") or [])
        name = tree["m_Name"]
        if not data:
            print(f"{name}: không có dữ liệu font nhúng")
            continue
        font = TTFont(io.BytesIO(data))
        cmap = font.getBestCmap()
        missing = [c for c in VI if ord(c) not in cmap]
        print(f"{name}: họ={font['name'].getDebugName(1)} glyph={len(cmap)} "
              f"fontNames={tree.get('m_FontNames')} fallback={len(tree.get('m_FallbackFonts') or [])} "
              f"thiếu_tiếng_Việt={len(missing)}/{len(VI)}")


if __name__ == "__main__":
    main()
