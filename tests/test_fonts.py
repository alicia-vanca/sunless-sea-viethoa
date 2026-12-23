"""Năm mặt chữ trong repo phải đủ chữ Việt."""
from font_bundle import FONTS
from survey_fonts import VI


def test_alphabet():
    assert len(set(VI)) == len(VI) == 134
    assert set(VI) == set(VI.swapcase())
    assert set("đĐữỄỷỴ") <= set(VI)


def test_bundled_fonts_cover_vietnamese():
    from fontTools.ttLib import TTFont

    for face in ("DroidSerif.ttf", "DroidSerif-Bold.ttf", "DroidSerif-Italic.ttf",
                 "DroidSerif-BoldItalic.ttf", "TrajanPro-Bold.otf"):
        with TTFont(FONTS / face) as font:
            assert font["name"].getDebugName(6) == face[:-4]
            assert all(ord(ch) in font.getBestCmap() for ch in VI)
