"""Test `tools/install.py` trên thư mục tạm (`tmp_path`), không bao giờ đụng DATA_DIR thật."""
import json

import pytest

from install import install, uninstall

ADDON = "zz_VietHoa"


def fake_data_dir(tmp_path):
    """Thư mục giả lập DATA_DIR: có `entities/` và một addon khác tên `OtherMod`."""
    data = tmp_path / "data"
    (data / "entities").mkdir(parents=True)
    (data / "addon" / "OtherMod").mkdir(parents=True)
    (data / "addon" / "OtherMod" / "x.json").write_text("{}", encoding="utf-8")
    return data


def fake_build(tmp_path, version):
    """Thư mục build giả: `build/addon/zz_VietHoa` có một file đánh dấu phiên bản."""
    build_dir = tmp_path / f"build-{version}" / "addon"
    addon = build_dir / ADDON / "entities"
    addon.mkdir(parents=True)
    (addon / "events.json").write_text(json.dumps({"v": version}), encoding="utf-8")
    (build_dir / ADDON / "marker.txt").write_text(version, encoding="utf-8")
    return build_dir


def read_marker(addon_dir):
    return (addon_dir / "marker.txt").read_text(encoding="utf-8")


def test_install_copies_addon_and_returns_path(tmp_path):
    data = fake_data_dir(tmp_path)
    installed = install(fake_build(tmp_path, "v1"), data)
    assert installed == data / "addon" / ADDON
    assert read_marker(installed) == "v1"
    assert (installed / "entities" / "events.json").exists()


def test_reinstall_keeps_other_addons(tmp_path):
    data = fake_data_dir(tmp_path)
    install(fake_build(tmp_path, "v1"), data)
    install(fake_build(tmp_path, "v2"), data)
    assert (data / "addon/OtherMod/x.json").exists()
    assert read_marker(data / "addon/zz_VietHoa") == "v2"


def test_reinstall_removes_files_missing_from_new_build(tmp_path):
    data = fake_data_dir(tmp_path)
    install(fake_build(tmp_path, "v1"), data)
    stale = data / "addon" / ADDON / "stale.json"
    stale.write_text("{}", encoding="utf-8")
    install(fake_build(tmp_path, "v2"), data)
    assert not stale.exists()


def test_install_creates_addon_dir_when_missing(tmp_path):
    data = fake_data_dir(tmp_path)
    (data / "addon" / "OtherMod" / "x.json").unlink()
    (data / "addon" / "OtherMod").rmdir()
    (data / "addon").rmdir()
    installed = install(fake_build(tmp_path, "v1"), data)
    assert read_marker(installed) == "v1"


def test_empty_build_addon_installs(tmp_path):
    data = fake_data_dir(tmp_path)
    build_dir = tmp_path / "build" / "addon"
    (build_dir / ADDON).mkdir(parents=True)
    installed = install(build_dir, data)
    assert installed.is_dir()
    assert list(installed.iterdir()) == []


def test_refuses_dir_without_entities(tmp_path):
    with pytest.raises(SystemExit):
        install(fake_build(tmp_path, "v1"), tmp_path / "khong-phai-game")


def test_refuses_data_dir_without_entities_subfolder(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    with pytest.raises(SystemExit):
        install(fake_build(tmp_path, "v1"), data)
    assert not (data / "addon").exists()


def test_missing_build_tells_to_run_build(tmp_path):
    data = fake_data_dir(tmp_path)
    with pytest.raises(SystemExit) as exc:
        install(tmp_path / "chua-build", data)
    assert "build.py" in str(exc.value)
    assert not (data / "addon" / ADDON).exists()


def test_uninstall_removes_only_zz_vi_hoa(tmp_path):
    data = fake_data_dir(tmp_path)
    install(fake_build(tmp_path, "v1"), data)
    assert uninstall(data) is True
    assert not (data / "addon" / ADDON).exists()
    assert (data / "addon/OtherMod/x.json").exists()
    assert (data / "entities").is_dir()


def test_uninstall_when_not_installed_returns_false(tmp_path):
    data = fake_data_dir(tmp_path)
    assert uninstall(data) is False
    assert (data / "addon/OtherMod/x.json").exists()


def test_uninstall_refuses_dir_without_entities(tmp_path):
    data = tmp_path / "data"
    (data / "addon" / ADDON).mkdir(parents=True)
    with pytest.raises(SystemExit):
        uninstall(data)
    assert (data / "addon" / ADDON).is_dir()
