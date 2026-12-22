"""Kiểm tra gói phát hành: đủ tệp, đúng đường dẫn, dừng khi bản dựng bị sửa."""
import json
import zipfile

import pytest

import mod
import release


def test_pack_layout_and_tamper_check(tmp_path):
    source, docs = tmp_path / "VietHoa", tmp_path / "docs"
    source.mkdir()
    docs.mkdir()
    for name in mod.FILES:
        (source / name).write_bytes(name.encode())
    (source / mod.MANIFEST).write_text(json.dumps(mod.hashes(source)), encoding="utf-8")
    (docs / "HUONG-DAN.txt").write_bytes("Đóng game\nxong".encode("utf-8"))
    path = release.pack("1.0", source, docs, tmp_path / "dist")
    with zipfile.ZipFile(path) as archive:
        assert set(archive.namelist()) == {
            "HUONG-DAN.txt", *(f"BepInEx/plugins/VietHoa/{n}" for n in (*mod.FILES, mod.MANIFEST))}
        assert archive.read("HUONG-DAN.txt") == "\ufeffĐóng game\r\nxong".encode("utf-8")
        assert archive.read("BepInEx/plugins/VietHoa/content.bin") == b"content.bin"
    (source / "content.bin").write_bytes(b"khac")
    with pytest.raises(ValueError):
        release.pack("1.0", source, docs, tmp_path / "dist")
