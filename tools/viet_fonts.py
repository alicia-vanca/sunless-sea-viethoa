"""Dựng chữ Việt từ đúng năm mặt chữ nhúng của Sunless Sea bằng Việt Font Kit.

Cần `requirements-fonts.txt`. Kết quả ghi vào `build/fonts`, sau đó chạy `mod.py refresh`.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import pathops
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

from common import GAME_DIR
from font_bundle import FONTS, face_name, load_stock, verify_face


# Vị trí thanh ngang đo trên thân d/D và độ dày nét giữa E (đơn vị của Droid Serif).
BARS = {
    "DroidSerif": (100, [604, 1284, 1220], [45, 755, 728]),
    "DroidSerif-Bold": (123, [565, 1284, 1300], [30, 755, 806]),
    "DroidSerif-Italic": (100, [700, 1284, 1320], [85, 755, 756]),
    "DroidSerif-BoldItalic": (123, [677, 1284, 1450], [66, 755, 842]),
}


def prepare_kit(kit, dest):
    """Chạy bản sao cục bộ. Bản kit 1.0.2 thiếu dấu kết thúc mô tả ở bốn tệp."""
    dest.mkdir(parents=True, exist_ok=True)
    scripts = "ttf2otf otf2ttf vnfont marks qhook fitcurve addons kiemword winfix hintcheck fixlsb"
    for name in scripts.split():
        file = name + ".py"
        code = (kit / "tools" / file).read_text(encoding="utf-8")
        if name in {"ttf2otf", "otf2ttf", "kiemword", "fixlsb"} and code.count('"""') % 2:
            code = code.replace("\nimport sys", '\n"""\nimport sys', 1)
        if name == "hintcheck" and sys.platform == "win32":
            import freetype
            code = code.replace("ctypes.util.find_library('freetype')", repr(freetype.raw._lib._name))
        compile(code, file, "exec")
        (dest / file).write_text(code, encoding="utf-8")


def breve(bold, italic):
    # Lòng trăng theo nét cong chữ u, độ dày đáy theo thanh ngang chữ E.
    inner = 144 if bold else 104
    half = 354 if bold else 312
    slant = math.tan(math.radians(12)) if italic else 0

    def op(kind, *points):
        return kind, [(x + y * slant, y) for x, y in points]

    return [[op("moveTo", (-half, 288)),
             op("curveTo", (-half + 14, 95), (-half * .62, 0), (0, 0)),
             op("curveTo", (half * .62, 0), (half - 14, 95), (half, 288)),
             op("lineTo", (half - 78, 288)),
             op("curveTo", (half - 102, inner + 44), (128, inner), (0, inner)),
             op("curveTo", (-128, inner), (102 - half, inner + 44), (78 - half, 288)),
             op("closePath")]]


# Gốc râu trên vai o/O và chân phải u/U, theo tọa độ từng phông.
HORNS = {
    "DroidSerif": {"o": (856, 1000), "O": (1117, 1340), "u": (1000, 1018), "U": (1306, 1380)},
    "DroidSerif-Bold": {"o": (910, 990), "O": (1200, 1340), "u": (1070, 990), "U": (1360, 1358)},
    "DroidSerif-Italic": {"o": (872, 1000), "O": (1210, 1340), "u": (1050, 1010), "U": (1490, 1380)},
    "DroidSerif-BoldItalic": {"o": (948, 990), "O": (1308, 1340), "u": (1172, 990), "U": (1550, 1360)},
    "TrajanPro-Bold": {"o": (620, 575), "O": (698, 685), "u": (610, 598), "U": (687, 704)},
}


def tune_marks(path, face, recipes):
    """Ghép nét nháy phải vào vai chữ và căn dấu theo từng mặt trước khi trả về TrueType."""
    font = TTFont(path)
    cff = font["CFF "].cff
    top = cff.topDictIndex[0]
    gs = font.getGlyphSet()
    title = face == "TrajanPro-Bold"
    italic = "Italic" in face
    quote = gs[font.getBestCmap()[ord("’")]]
    box = BoundsPen(gs)
    quote.draw(box)
    left, bottom, right, height = box.bounds
    data = json.loads(recipes.read_text(encoding="utf-8"))
    for name, recipe in data["glyphs"].items():
        ch = recipe["ch"]
        marks = {mark["m"]: mark["t"] for mark in recipe["marks"]}
        if "horn" not in marks and ch not in "ỵỲỶỸ":
            continue
        outline = pathops.Path()
        pen = outline.getPen()
        for contour in recipe["static"]:
            for op, points in contour:
                getattr(pen, op)(*map(tuple, points))
        width = recipe["w"]
        if "horn" in marks:
            base = recipe["base"][0]
            x, y = HORNS[face][base]
            peak = (863 if base.isupper() else 750) if title else (1660 if base.isupper() else 1290)
            reach = (156 if base.isupper() else 144) if title else (270 if base.isupper() else 248)
            sx, sy = reach / (right - left), (peak - y) / (height - bottom)
            quote.draw(TransformPen(pen, (sx, 0, 0, sy, x - sx * left, y - sy * bottom)))
            outline.simplify(fix_winding=True)
            width = max(gs[base].width, x + reach + (12 if title else 24))
            del marks["horn"]
        for mark, transform in marks.items():
            if ch == "ỵ":
                transform[4] = 302 if title else (813 if italic else 854)
            if ch in "ỲỶỸ" and not title:
                transform[5] += 72
            target = TransformPen(outline.getPen(), transform)
            for contour in data["marks"][mark]:
                for op, points in contour:
                    getattr(target, op)(*map(tuple, points))
        dest = T2CharStringPen(width - top.Private.nominalWidthX, None)
        outline.draw(dest)
        top.CharStrings[name] = dest.getCharString(private=top.Private, globalSubrs=cff.GlobalSubrs)
        font["hmtx"][name] = width, round(outline.bounds[0])
    font.save(path)


def build_face(src, tools, out):
    def run(name, *args):
        subprocess.run([sys.executable, "-I", "-X", "utf8", tools / (name + ".py"), *args], check=True)

    out.mkdir(exist_ok=True, parents=True)
    base, temp, full = (out / name for name in ("base.otf", "vn.otf", "full.otf"))
    cfg, extra = out / "config.json", out / "addons.json"
    title = src.stem == "TrajanPro-Bold"
    bold, italic = "Bold" in src.stem, "Italic" in src.stem
    if title:
        base = src
    else:
        run("ttf2otf", src, base)
        bar, d, cap = BARS[src.stem]
        extra.write_text(json.dumps({"bar": bar, "d": d, "D": cap}), encoding="utf-8")
    weight = 66 if bold else 49
    settings = {
        "match_base_spacing": False, "contain_marks": True, "stack_gap_ag": 32,
        "dot": {"lc": 113 if bold else 101, "uc": 116 if bold else 104, "k": .55},
        "hook": {"s": .94, "w": weight, "stack_place": "right", "gap_right": 35, "tail_axis": True},
        "horn": {"style": "shelf", "w": weight, "advance": "contain", "rise": 70, "reach": 41},
        "marks": {} if title else {"breve": breve(bold, italic)},
    }
    cfg.write_text(json.dumps(settings), encoding="utf-8")
    run("vnfont", base, temp, "--config", cfg, "--recipes", out / "recipes.json")
    tune_marks(temp, src.stem, out / "recipes.json")
    result = out / src.name
    if title:
        temp.replace(result)
    else:
        run("addons", temp, full, extra)
        run("otf2ttf", full, src, base, result)
    # Unity chọn mặt trong cùng họ theo tên gốc.
    font, original = TTFont(result), TTFont(src)
    font["name"] = original["name"]
    if title:
        cff, orig = font["CFF "].cff, original["CFF "].cff
        cff.fontNames = orig.fontNames
        cff.topDictIndex[0].FullName = orig.topDictIndex[0].FullName
        cff.topDictIndex[0].FamilyName = orig.topDictIndex[0].FamilyName
        if "DSIG" in font:
            del font["DSIG"]
    font.save(result)
    run("winfix", result)
    run("kiemword", result, "--src", src)
    return result


def rebuild(game, kit, out):
    raw = {bytes(obj.read_typetree()["m_FontData"]) for obj in load_stock(game).objects.values()
           if obj.type.name == "Font"}
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        prepare_kit(kit, work / "kit")
        (work / "src").mkdir()
        done = {}
        for data in raw:
            src = work / "src" / face_name(data)
            src.write_bytes(data)
            done[src.name] = build_face(src, work / "kit", work / "faces" / src.stem).read_bytes()
            verify_face(data, done[src.name])
    out.mkdir(parents=True, exist_ok=True)
    for name, data in done.items():
        (out / name).write_bytes(data)
    return sorted(done)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, default=GAME_DIR)
    parser.add_argument("--kit", type=Path, default=Path(r"D:\Tools\viet-font-kit"))
    parser.add_argument("--out", type=Path, default=FONTS)
    args = parser.parse_args()
    print("Đã dựng:", ", ".join(rebuild(args.game, args.kit, args.out)))
