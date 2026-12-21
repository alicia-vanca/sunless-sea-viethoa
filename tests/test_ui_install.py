from hashlib import sha256
import json
from pathlib import Path

import pytest
import ui_install as ui


def digest(data):
    return sha256(data).hexdigest()


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    game = tmp_path / "game"
    package = tmp_path / "package"
    game.mkdir()
    package.mkdir()
    (game / "Sunless Sea.exe").write_bytes(b"game")
    monkeypatch.setattr(ui, "TARGETS", {"Sunless Sea.exe": digest(b"game")})
    monkeypatch.setattr(ui, "game_running", lambda: False)
    for relative in ("winhttp.dll", "doorstop_config.ini", "BepInEx/core/BepInEx.dll",
                     "BepInEx/plugins/VietHoa/VietHoa.dll", "BepInEx/plugins/VietHoa/display.tsv"):
        file = package / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(relative.encode())
    ui.seal(package)
    return game, package


def test_install_reinstall_upgrade_remove_keeps_others(prepared):
    game, package = prepared
    assert ui.install(game, package) == 5
    assert ui.verify(game) == 5
    assert ui.install(game, package) == 5
    (package / "winhttp.dll").write_bytes(b"next")
    ui.seal(package)
    ui.install(game, package)
    assert (game / "winhttp.dll").read_bytes() == b"next"
    extra = game / "BepInEx/plugins/Other.dll"
    extra.write_bytes(b"unrelated")
    assert ui.uninstall(game) == 5
    assert not (game / "winhttp.dll").exists()
    assert not (game / ui.STATE).exists()
    assert extra.read_bytes() == b"unrelated"
    assert ui.uninstall(game) == 0


@pytest.mark.parametrize("target", ["winhttp.dll", "doorstop_config.ini", "BepInEx/core/BepInEx.dll",
                                    "BepInEx/plugins/Other.dll"])
def test_never_adopt_or_replace_foreign_loader(prepared, target):
    game, package = prepared
    foreign = game / target
    foreign.parent.mkdir(exist_ok=True, parents=True)
    foreign.write_bytes(b"old")
    with pytest.raises(ValueError):
        ui.install(game, package)
    assert foreign.read_bytes() == b"old"
    assert not (game / ui.STATE).exists()
    assert not (game / "BepInEx/plugins/VietHoa/display.tsv").exists()


def test_changed_file_never_removed(prepared):
    game, package = prepared
    ui.install(game, package)
    (game / "winhttp.dll").write_bytes(b"another")
    for operation in (ui.verify, ui.uninstall, lambda g: ui.install(g, package)):
        with pytest.raises(ValueError):
            operation(game)
    assert (game / "winhttp.dll").read_bytes() == b"another"
    assert (game / "doorstop_config.ini").exists()


@pytest.mark.parametrize("damage", ["running", "version", "package", "missing"])
def test_preflight_stops_before_copy(prepared, damage, monkeypatch):
    game, package = prepared
    if damage == "running":
        monkeypatch.setattr(ui, "game_running", lambda: True)
    if damage == "version":
        (game / "Sunless Sea.exe").write_bytes(b"changed version")
    if damage == "package":
        (package / "winhttp.dll").write_bytes(b"bad")
    if damage == "missing":
        (package / "doorstop_config.ini").unlink()
    with pytest.raises(ValueError):
        ui.install(game, package)
    assert not (game / "BepInEx").exists()
    assert not (game / "winhttp.dll").exists()


@pytest.mark.parametrize("relative", [
    "../not-mine", "Sunless Sea.exe", "BepInEx/plugins/Other.dll", "BepInEx/plugins/VietHoa/../Other.dll",
    "BepInEx/plugins/VietHoa/file:stream", "BepInEx/plugins/VietHoa/name.", "C:\\Windows\\x",
    "BepInEx/core/../../Sunless Sea.exe", "/absolute", "BepInEx/config/BepInEx.cfg",
])
def test_modified_manifest_cannot_remove_outside_package(prepared, relative):
    game, package = prepared
    ui.install(game, package)
    path = game / ui.STATE
    data = json.loads(path.read_text(encoding="utf-8"))
    data["files"][relative] = digest(b"game")
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        ui.uninstall(game)
    assert (game / "Sunless Sea.exe").read_bytes() == b"game"
    assert (game / "winhttp.dll").exists()


def test_uninstall_still_possible_after_game_update(prepared):
    game, package = prepared
    ui.install(game, package)
    (game / "Sunless Sea.exe").write_bytes(b"new")
    assert ui.uninstall(game) == 5
    assert (game / "Sunless Sea.exe").read_bytes() == b"new"


def test_failed_upgrade_restores_old_payload(prepared, monkeypatch):
    game, package = prepared
    ui.install(game, package)
    before = {p.relative_to(game): p.read_bytes() for p in game.rglob("*") if p.is_file()}
    (package / "winhttp.dll").write_bytes(b"update")
    (package / "doorstop_config.ini").write_bytes(b"update")
    ui.seal(package)
    replace = ui.os.replace
    failed = False
    def fail(source, dest):
        nonlocal failed
        if Path(dest) == game / "winhttp.dll" and not failed:
            failed = True
            raise OSError("disk")
        replace(source, dest)
    monkeypatch.setattr(ui.os, "replace", fail)
    with pytest.raises(OSError):
        ui.install(game, package)
    assert failed
    assert {p.relative_to(game): p.read_bytes() for p in game.rglob("*") if p.is_file()} == before


def test_reject_external_fonts_but_upgrade_existing_install(prepared):
    game, package = prepared
    ui.install(game, package)
    font = ui.PLUGIN + "Text-Regular.ttf"
    legacy = game / font
    legacy.write_bytes(b"old font")
    state = game / ui.STATE
    data = json.loads(state.read_text(encoding="utf-8"))
    data["files"][font] = ui.digest(legacy)
    state.write_text(json.dumps(data), encoding="utf-8")
    ui.install(game, package)
    assert not legacy.exists()
    (package / font).write_bytes(b"unwanted")
    with pytest.raises(ValueError):
        ui.seal(package)
