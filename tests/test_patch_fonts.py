import pytest

import patch_fonts as patch
from survey_fonts import VI


@pytest.fixture
def game_files(tmp_path, monkeypatch):
    game = tmp_path / "game"
    target = game / patch.RESOURCE
    target.parent.mkdir(parents=True)
    target.write_bytes(b"stock")
    output = tmp_path / "local.assets"
    output.write_bytes(b"new")
    monkeypatch.setattr(patch, "STOCK", patch.digest(b"stock"))
    monkeypatch.setattr(patch, "game_running", lambda: False)

    def verify(original, patched):
        assert (original, patched) == (b"stock", b"new")

    monkeypatch.setattr(patch, "verify", verify)
    return game, target, output


def test_alphabet():
    assert len(set(VI)) == len(VI) == 134
    assert set(VI) == set(VI.swapcase())
    assert set("đĐữỄỷỴ") <= set(VI)


def test_patch_reinstall_restore(game_files):
    game, target, output = game_files
    for command in ("install", "verify", "install"):
        patch.execute(command, game, output=output)
        assert target.read_bytes() == b"new"
        assert (game / patch.BACKUP).read_bytes() == b"stock"
    patch.execute("restore", game)
    assert target.read_bytes() == b"stock"


@pytest.mark.parametrize("problem", ["steam_update", "backup", "running"])
def test_never_overwrite_unrecognized_or_busy_game(game_files, monkeypatch, problem):
    game, target, output = game_files
    patch.execute("install", game, output=output)
    if problem == "steam_update":
        target.write_bytes(b"updated")
    elif problem == "backup":
        (game / patch.BACKUP).write_bytes(b"changed")
    else:
        monkeypatch.setattr(patch, "game_running", lambda: True)
    before = target.read_bytes()
    for command in ("install", "restore"):
        with pytest.raises(ValueError):
            patch.execute(command, game, output=output)
        assert target.read_bytes() == before


def test_game_starts_while_preparing(game_files, monkeypatch):
    game, target, output = game_files
    running = iter([False, True])
    monkeypatch.setattr(patch, "game_running", lambda: next(running))
    with pytest.raises(ValueError):
        patch.execute("install", game, output=output)
    assert target.read_bytes() == b"stock"
    assert list(target.parent.iterdir()) == [target]


def test_bundled_fonts_cover_vietnamese():
    from fontTools.ttLib import TTFont

    for face in ("DroidSerif.ttf", "DroidSerif-Bold.ttf", "DroidSerif-Italic.ttf",
                 "DroidSerif-BoldItalic.ttf", "TrajanPro-Bold.otf"):
        with TTFont(patch.OUTPUT.parent / face) as font:
            assert font["name"].getDebugName(6) == face[:-4]
            assert all(ord(ch) in font.getBestCmap() for ch in VI)
