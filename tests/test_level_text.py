"""Câu điền vào điều kiện mà game bỏ trống."""
import subprocess

import pytest

from test_ui_runtime import CSC, ROOT


NEVER, NOW, ONCE = (f"Bạn {word} người thương ở London" for word in ("chưa có", "có một", "từng có"))


@pytest.fixture(scope="module")
def describe(tmp_path_factory):
    if not CSC.exists():
        pytest.skip("cần trình biên dịch C#")
    folder = tmp_path_factory.mktemp("level_text")
    harness, runner = folder / "Harness.cs", folder / "level.exe"
    harness.write_text(r"""
using System;
using System.Text;
using VietHoa;
class Harness {
    static int? Read(string text) { return text == "" ? (int?)null : Int32.Parse(text); }
    static void Main(string[] args) {
        Console.OutputEncoding = new UTF8Encoding(false);
        Console.Write(LevelText.Describe(Int32.Parse(args[0]), Read(args[1]), Read(args[2])));
    }
}
""", encoding="utf-8-sig")
    subprocess.run([str(CSC), "/nologo", "/codepage:65001", f"/out:{runner}",
                    str(ROOT / "tools/ui/LevelText.cs"), str(harness)], check=True, capture_output=True)

    def run(low, high, quality=1):
        args = [str(runner), str(quality), *("" if v is None else str(v) for v in (low, high))]
        return subprocess.run(args, check=True, capture_output=True).stdout.decode("utf-8-sig")

    return run


@pytest.mark.parametrize("low, high", [(None, 0), (1, None), (10, 10), (26, 50), (None, None)])
def test_unapproved_quality_stays_blank(describe, low, high):
    assert describe(low, high) == ""


@pytest.mark.parametrize("quality, low, high, text", [
    (109777, None, 0, "Bạn chưa có con"),
    (109777, 1, None, ""),                     # chỉ duyệt câu cho mức 0
    (110467, 10, None, "Lựa chọn này không bao giờ mở được"),
    (109229, 1, 1, ""),
    (109229, 2, 2, "Bạn đã dùng bữa đôi lần với Bác Sĩ Bị Ám"),
    (109229, 10, 19, "Bác Sĩ Bị Ám đã khác xưa..."),
    (109228, None, 40, "Ảo Thuật Gia đã từ bỏ kế hoạch báo thù"),
    (109228, None, 30, ""),                    # gồm cả mức 0 lẫn mức cao hơn
    (109228, 1, 9, "Ảo Thuật Gia cần một Hình Rắn"),
    (109228, 1, 100, "Bạn đã tìm hiểu về Ảo Thuật Gia"),
    (109228, 31, 32, "Bạn đã nghe kế hoạch của Ảo Thuật Gia"),
    (108748, None, 10, "Bạn có một Hòm Của Lạ"),
    (128520, None, None, "Bạn đang tìm Lytton"),
    (109775, 100, 100, "Giao Đá Nhân Sư đến Miếu Thờ Thánh Joshua, London"),
])
def test_approved_text_follows_the_required_level(describe, quality, low, high, text):
    assert describe(low, high, quality=quality) == text


@pytest.mark.parametrize("low, high, text", [
    (None, 0, NEVER), (1, 1, NOW), (1, 99, NOW), (100, None, ONCE),
    (None, 99, NEVER + "\n- " + NOW), (1, None, NOW + "\n- " + ONCE),
])
def test_sweetheart_levels_mean_past_and_present(describe, low, high, text):
    assert describe(low, high, quality=109523) == text
