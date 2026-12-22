"""Dựng, cài, kiểm tra và hoàn tác phông chữ nhúng của bản Steam Windows 3.0.0.31."""
import argparse
from hashlib import sha256
import io
import os
from pathlib import Path
import tempfile

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import UnityPy

from common import GAME_DIR
from survey_fonts import VI
from ui_install import game_running

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "fonts"
OUTPUT = ROOT / "build" / "fonts" / "resources.assets"
STOCK = "e596cab37fe8f2192859d02e6eae00ed67d9fa36efef6dce3c49ec59381d0193"
RESOURCE = Path("Sunless Sea_Data/resources.assets")
BACKUP = "zz_VietHoa.resources.original"
STATE = "zz_VietHoa.fonts.sha256"


def digest(data):
    return sha256(data).hexdigest()


def face_name(data):
    font = TTFont(io.BytesIO(data))
    return font["name"].getDebugName(6) + (".otf" if "CFF " in font else ".ttf")


def runtime_face(data):
    """Đồng bộ giới hạn phía trên với nét dấu xếp tầng của Droid Serif."""
    with TTFont(io.BytesIO(data), recalcTimestamp=False) as font:
        if not font["name"].getDebugName(6).startswith("DroidSerif"):
            return data, None
        head, hhea, os2 = font["head"], font["hhea"], font["OS/2"]
        ascent = max(head.yMax, hhea.ascent, os2.sTypoAscender, os2.usWinAscent)
        hhea.ascent = os2.sTypoAscender = os2.usWinAscent = ascent
        out = io.BytesIO()
        font.save(out)
        return out.getvalue(), ascent / head.unitsPerEm


def set_font_ascent(tree, ascent):
    if ascent is not None:
        scaled = ascent * tree["m_FontSize"]
        tree["m_LineSpacing"] += scaled - tree["m_Ascent"]
        tree["m_Ascent"] = scaled


def build(original, kit=None, work=WORK):
    if digest(original) != STOCK:
        raise ValueError("Sai bản resources.assets gốc.")
    if kit is not None:
        from viet_fonts import build_face, prepare_kit

        tools = work / "kit"
        prepare_kit(kit, tools)
    env = UnityPy.load(original)
    faces = {}
    for obj in env.objects:
        if obj.type.name != "Font":
            continue
        tree = obj.read_typetree()
        raw = bytes(tree["m_FontData"])
        if raw not in faces:
            name = face_name(raw)
            if kit is None:
                face = (OUTPUT.parent / name).read_bytes()
            else:
                src = work / "src" / name
                src.parent.mkdir(parents=True, exist_ok=True)
                src.write_bytes(raw)
                face = build_face(src, tools, work / "faces" / src.stem).read_bytes()
            faces[raw] = runtime_face(face)
        tree["m_FontData"], ascent = faces[raw]
        set_font_ascent(tree, ascent)
        obj.save_typetree(tree)
    return env.file.save()


def verify_face(source, result):
    before, after = (TTFont(io.BytesIO(data)) for data in (source, result))
    if face_name(source) != face_name(result) or before.sfntVersion != after.sfntVersion:
        raise ValueError("Sai mặt hoặc định dạng phông.")
    cmap = after.getBestCmap()
    if any(cmap.get(cp) != glyph for cp, glyph in before.getBestCmap().items()):
        raise ValueError("Bảng mã gốc đã thay đổi.")
    if any(ord(ch) not in cmap for ch in VI):
        raise ValueError("Thiếu chữ tiếng Việt.")
    left, right = before.getGlyphSet(), after.getGlyphSet()
    for name in before.getGlyphOrder():
        a, b = RecordingPen(), RecordingPen()
        left[name].draw(a)
        right[name].draw(b)
        if a.value != b.value or before["hmtx"][name] != after["hmtx"][name]:
            raise ValueError(f"Nét hoặc khoảng cách của {name} đã thay đổi.")


def verify(original, patched):
    if digest(original) != STOCK:
        raise ValueError("Bản sao gốc không khớp.")
    old, new = (UnityPy.load(data).file.objects for data in (original, patched))
    if old.keys() != new.keys():
        raise ValueError("Danh sách đối tượng Unity đã thay đổi.")
    faces = {}
    count = 0
    for key, obj in old.items():
        other = new[key]
        if obj.type != other.type:
            raise ValueError(f"Đổi loại đối tượng {key}.")
        if obj.type.name != "Font":
            if obj.get_raw_data() != other.get_raw_data():
                raise ValueError(f"Thay đổi ngoài phông chữ ở {key}.")
            continue
        a, b = obj.read_typetree(), other.read_typetree()
        src, dst = bytes(a.pop("m_FontData")), bytes(b.pop("m_FontData"))
        if face_name(dst).startswith("DroidSerif"):
            with TTFont(io.BytesIO(dst)) as font:
                ascent = font["hhea"].ascent
                if not (ascent == font["OS/2"].sTypoAscender == font["OS/2"].usWinAscent
                        and ascent >= font["head"].yMax):
                    raise ValueError(f"Giới hạn trên của phông {key} cắt dấu.")
                set_font_ascent(a, ascent / font["head"].unitsPerEm)
        if a != b or (src in faces and faces[src] != dst):
            raise ValueError(f"Phông {key} sai thuộc tính hoặc không đồng nhất.")
        if src not in faces:
            verify_face(src, dst)
            faces[src] = dst
        count += 1
    if count != 9 or len(faces) != 5:
        raise ValueError("Cần đúng 9 đối tượng và 5 mặt chữ.")
    print(f"Đạt {count} đối tượng phông, {len(faces)} mặt, {len(VI)} chữ Việt, {len(old)-count} đối tượng khác giữ nguyên.")


def replace_asset(target, current, new):
    temp = tempfile.NamedTemporaryFile(dir=target.parent, delete=False)
    tmp = Path(temp.name)
    try:
        with temp:
            temp.write(new)
        if tmp.read_bytes() != new or target.read_bytes() != current or game_running():
            raise ValueError("Dữ liệu đã thay đổi hoặc game đang chạy.")
        os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)


def execute(command, game, kit=None, output=None):
    game = game.resolve(strict=True)
    target, backup, state = game / RESOURCE, game / BACKUP, game / STATE
    for path in (target, backup, state):
        if path.is_symlink() or not path.resolve().is_relative_to(game):
            raise ValueError(f"Đường dẫn không an toàn {path}")
    current = target.read_bytes()
    stock = digest(current) == STOCK
    if not stock and (not state.exists() or state.read_text(encoding="ascii").strip() != digest(current)):
        raise ValueError("resources.assets khác bản gốc và bản đã cài. Giữ nguyên tệp.")
    original = current if stock else backup.read_bytes()
    if digest(original) != STOCK:
        raise ValueError("Bản sao lưu sai mã băm.")
    if command == "verify":
        return verify(original, current)
    if command == "build":
        data = build(original, kit, WORK)
        verify(original, data)
        output = output or OUTPUT
        output.parent.mkdir(exist_ok=True, parents=True)
        output.write_bytes(data)
        return
    if game_running():
        raise ValueError("Hãy đóng Sunless Sea.")
    if command == "restore":
        if not stock:
            replace_asset(target, current, original)
        return
    if command != "install":
        raise ValueError(f"Lệnh không hợp lệ {command}")
    patched = build(original) if output is None else output.read_bytes()
    verify(original, patched)
    if current == patched:
        return
    if not stock:
        raise ValueError("Chạy restore trước khi cài bản vá khác.")
    if not backup.exists():
        with backup.open("xb") as f:
            f.write(original)
    if backup.read_bytes() != original:
        raise ValueError("Bản sao lưu không khớp, giữ nguyên trò chơi.")
    state.write_text(digest(patched) + "\n", encoding="ascii")
    replace_asset(target, current, patched)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "install", "verify", "restore"])
    parser.add_argument("--game", type=Path, default=GAME_DIR)
    parser.add_argument("--kit", type=Path, default=Path(r"D:\Tools\viet-font-kit"))
    parser.add_argument("--from-build", action="store_true", help="cài bản tự dựng thay cho bản vá trong Git")
    args = parser.parse_args()
    try:
        execute(args.command, args.game, args.kit, OUTPUT if args.from_build else None)
        print(f"{args.command} hoàn tất.")
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Lỗi: {exc}\n")
