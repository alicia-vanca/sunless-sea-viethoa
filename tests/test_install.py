"""Test `tools/install.py` trên thư mục tạm (`tmp_path`), không bao giờ đụng DATA_DIR thật."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import install as install_module
from install import install, uninstall

ADDON = "zz_VietHoa"
STAGING = ".zz_VietHoa.staging"
INSTALL_PY = Path(install_module.__file__)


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


# ---------------------------------------------------------------- cài an toàn: staging rồi đổi chỗ

def test_failed_copy_keeps_previous_install_and_cleans_staging(tmp_path, monkeypatch):
    data = fake_data_dir(tmp_path)
    install(fake_build(tmp_path, "v1"), data)

    def broken_copy(source, destination):
        shutil.copytree(source, destination)  # chép dở dang rồi hỏng giữa chừng
        (Path(destination) / "entities" / "events.json").unlink()
        raise OSError("đĩa đầy")

    monkeypatch.setattr(install_module, "_copy_tree", broken_copy)
    with pytest.raises(OSError, match="đĩa đầy"):
        install(fake_build(tmp_path, "v2"), data)
    assert read_marker(data / "addon" / ADDON) == "v1"
    assert (data / "addon" / ADDON / "entities" / "events.json").exists()  # bản cũ nguyên vẹn
    assert (data / "addon/OtherMod/x.json").exists()
    assert not (data / STAGING).exists()
    assert sorted(p.name for p in (data / "addon").iterdir()) == ["OtherMod", ADDON]  # không rác trong addon/


def test_failed_copy_on_first_install_leaves_no_addon_and_no_staging(tmp_path, monkeypatch):
    data = fake_data_dir(tmp_path)

    def broken_copy(source, destination):
        Path(destination).mkdir()
        raise OSError("hỏng")

    monkeypatch.setattr(install_module, "_copy_tree", broken_copy)
    with pytest.raises(OSError):
        install(fake_build(tmp_path, "v1"), data)
    assert not (data / "addon" / ADDON).exists() and not (data / STAGING).exists()


def test_staging_lives_outside_addon_and_is_gone_after_install(tmp_path, monkeypatch):
    data = fake_data_dir(tmp_path)
    seen = {}
    real_copy = install_module._copy_tree

    def spy(source, destination):
        seen["parent"] = Path(destination).parent
        real_copy(source, destination)

    monkeypatch.setattr(install_module, "_copy_tree", spy)
    install(fake_build(tmp_path, "v1"), data)
    assert seen["parent"] == data  # cùng ổ đĩa với đích, không nằm trong addon/ để game không nạp nhầm
    assert not (data / STAGING).exists()


def test_leftover_staging_from_a_crashed_run_is_replaced(tmp_path):
    data = fake_data_dir(tmp_path)
    (data / STAGING).mkdir()
    (data / STAGING / "junk.txt").write_text("x", encoding="utf-8")
    installed = install(fake_build(tmp_path, "v1"), data)
    assert not (data / STAGING).exists() and not (installed / "junk.txt").exists()


# ---------------------------------------------------------------- nguồn và đích chồng nhau

def test_refuses_when_source_is_the_target(tmp_path):
    data = fake_data_dir(tmp_path)
    install(fake_build(tmp_path, "v1"), data)
    with pytest.raises(SystemExit) as exc:
        install(data / "addon", data)  # build_dir/zz_VietHoa chính là đích
    assert "chồng" in str(exc.value)
    assert read_marker(data / "addon" / ADDON) == "v1"


def test_refuses_when_source_is_inside_the_target(tmp_path):
    data = fake_data_dir(tmp_path)
    install(fake_build(tmp_path, "v1"), data)
    nested = data / "addon" / ADDON / "sub"
    (nested / ADDON).mkdir(parents=True)
    with pytest.raises(SystemExit):
        install(nested, data)
    assert read_marker(data / "addon" / ADDON) == "v1" and (nested / ADDON).is_dir()


def test_refuses_when_target_is_inside_the_source(tmp_path):
    build_dir = fake_build(tmp_path, "v1")
    data = build_dir / ADDON / "data"
    (data / "entities").mkdir(parents=True)
    with pytest.raises(SystemExit):
        install(build_dir, data)
    assert read_marker(build_dir / ADDON) == "v1" and not (data / "addon").exists()


def test_overlap_is_judged_after_resolving_paths(tmp_path):
    data = fake_data_dir(tmp_path)
    install(fake_build(tmp_path, "v1"), data)
    roundabout = data / "addon" / "OtherMod" / ".."
    with pytest.raises(SystemExit):
        install(roundabout, data)  # data/addon/OtherMod/.. là data/addon


# ---------------------------------------------------------------- CLI

def run_cli(*args, data_dir):
    """Chạy `python tools/install.py` trong tiến trình riêng; SUNLESS_DATA_DIR trỏ vào thư mục tạm."""
    env = {**os.environ, "SUNLESS_DATA_DIR": str(data_dir), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, str(INSTALL_PY), *map(str, args)], capture_output=True,
                          text=True, encoding="utf-8", env=env, timeout=60)


def test_cli_install_then_uninstall_exit_codes_and_messages(tmp_path):
    data, build_dir = fake_data_dir(tmp_path), fake_build(tmp_path, "v1")
    done = run_cli("install", "--build-dir", build_dir, "--data-dir", data, data_dir=data)
    assert done.returncode == 0 and str(data / "addon" / ADDON) in done.stdout
    assert read_marker(data / "addon" / ADDON) == "v1"
    done = run_cli("uninstall", "--data-dir", data, data_dir=data)
    assert done.returncode == 0 and not (data / "addon" / ADDON).exists()
    done = run_cli("uninstall", "--data-dir", data, data_dir=data)  # gỡ lần nữa: không phải lỗi
    assert done.returncode == 0 and "chưa được cài" in done.stdout
    assert (data / "addon/OtherMod/x.json").exists()


def test_cli_nonexistent_data_dir_says_the_folder_does_not_exist(tmp_path):
    missing = tmp_path / "khong-co"
    for command in (["install", "--build-dir", fake_build(tmp_path, "v1")], ["uninstall"]):
        done = run_cli(*command, "--data-dir", missing, data_dir=missing)
        assert done.returncode == 1 and "không tồn tại" in done.stderr and str(missing) in done.stderr
        assert "Traceback" not in done.stderr
    assert not missing.exists()


def test_cli_data_dir_without_entities_and_missing_build_exit_1(tmp_path):
    other = tmp_path / "khac"
    other.mkdir()
    done = run_cli("install", "--build-dir", fake_build(tmp_path, "v1"), "--data-dir", other, data_dir=other)
    assert done.returncode == 1 and "entities" in done.stderr and not (other / "addon").exists()
    data = fake_data_dir(tmp_path)
    done = run_cli("install", "--build-dir", tmp_path / "chua-build", "--data-dir", data, data_dir=data)
    assert done.returncode == 1 and "build.py" in done.stderr and "Traceback" not in done.stderr


def test_cli_overlap_exit_1(tmp_path):
    data = fake_data_dir(tmp_path)
    done = run_cli("install", "--build-dir", data / "addon", "--data-dir", data, data_dir=data)
    assert done.returncode == 1 and "Traceback" not in done.stderr


def test_main_turns_oserror_into_one_line_and_exit_1(tmp_path, monkeypatch, capsys):
    data = fake_data_dir(tmp_path)

    def denied(build_dir, data_dir):
        raise PermissionError(13, "Access is denied", str(data / "addon"))

    monkeypatch.setattr(install_module, "install", denied)
    assert install_module.main(["install", "--build-dir", str(fake_build(tmp_path, "v1")), "--data-dir", str(data)]) == 1
    captured = capsys.readouterr()
    assert captured.out == "" and "Access is denied" in captured.err
    assert len(captured.err.strip().splitlines()) == 1 and "Traceback" not in captured.err


def test_main_turns_uninstall_oserror_into_exit_1(tmp_path, monkeypatch, capsys):
    data = fake_data_dir(tmp_path)

    def locked(data_dir):
        raise PermissionError(13, "File in use", "x")

    monkeypatch.setattr(install_module, "uninstall", locked)
    assert install_module.main(["uninstall", "--data-dir", str(data)]) == 1
    assert "File in use" in capsys.readouterr().err


def test_main_success_returns_0(tmp_path, capsys):
    data = fake_data_dir(tmp_path)
    assert install_module.main(["install", "--build-dir", str(fake_build(tmp_path, "v1")), "--data-dir", str(data)]) == 0
    assert "Đã cài" in capsys.readouterr().out
    assert install_module.main(["uninstall", "--data-dir", str(data)]) == 0
