"""Biên dịch bộ tra chữ không cần chạy trò chơi hoặc nạp thư viện của trò chơi."""
import base64
import os
import re
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
CSC = Path(os.environ.get("WINDIR", "C:/Windows")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"


def encoded(*values):
    return "\t".join(base64.b64encode(v.encode("utf-8")).decode("ascii") for v in values)


@pytest.fixture(scope="module")
def display(tmp_path_factory):
    directory = tmp_path_factory.mktemp("ui_runtime")
    harness = directory / "Harness.cs"
    runner = directory / "display.exe"
    harness.write_text(r"""
using System;
using System.IO;
using System.Text;
using VietHoa;
class Harness {
    static int Main(string[] args) {
        try {
            Console.OutputEncoding = new UTF8Encoding(false);
            var map = new DisplayMap(File.ReadAllLines(args[0]));
            Console.Write(map.Render(args[1], args[2], args[3] == "1"));
            return 0;
        } catch (Exception e) {
            Console.Error.Write(e.Message);
            return 2;
        }
    }
}
""", encoding="utf-8-sig")
    compiler = str(CSC) if CSC.exists() else shutil.which("mcs")
    if not compiler:
        pytest.skip("cần trình biên dịch C#")
    cmd = [compiler, "/nologo", "/out:" + str(runner),
           str(ROOT / "tools/ui/DisplayMap.cs"), str(harness)]
    result = subprocess.run(cmd, capture_output=True)
    assert result.returncode == 0, result.stdout + result.stderr
    runtime = [] if os.name == "nt" else ["mono"]

    def run(lines, ui_path, text, editable=False, fail=False):
        path = directory / "table.tsv"
        path.write_text("\n".join(lines) + "\n", encoding="ascii")
        result = subprocess.run([*runtime, str(runner), str(path), ui_path, text, str(int(editable))],
                                capture_output=True)
        assert result.returncode == (2 if fail else 0), result.stderr
        return result.stdout.decode("utf-8-sig")

    return run


@pytest.fixture(scope="module")
def shown_rows():
    lines = (ROOT / "translations/metadata/ui-hien-thi-30031.tsv").read_text(encoding="utf-8-sig").splitlines()[1:]
    return [tuple(line.split("\t")[:3]) for line in lines if line]


def test_scoped_exact_display_does_not_change_other_names(display):
    rows = [encoded("Menu/Choice", "A", "Đồng ý"), encoded("List/Text", "A", "Ô đầu")]
    assert display(rows, "Canvas/Menu(Clone)/Choice", "A") == "Đồng ý"
    assert display(rows, "View/List/Text", "A") == "Ô đầu"
    for path in ("Text", "Player/Choice", "OtherMenu/Choice", "Menu/Choice/Value", ""):
        assert display(rows, path, "A") == "A"
    assert display(rows, "Menu/Choice", "A", True) == "A"
    assert display(rows, "Menu/Choice", "a") == "a"
    assert display(rows, "Menu/Choice", " A") == " A"


def test_dynamic_display_reorders_args_and_leaves_player_data_opaque(display):
    rows = [encoded("Notice", "Give «n0» to «s1»?", "Cho «s1» nhận «n0»?"),
            encoded("Notice", "Name", "Tên")]
    assert display(rows, "Box/Notice", "Give 24 to Name?") == "Cho Name nhận 24?"
    assert display(rows, "Notice", "Give 2 to $1 (Hải)?") == "Cho $1 (Hải) nhận 2?"
    for value in ("Give 2 to Name? ", "Give none to A?", "Give 2 to \n?", "Give 3 to B?\n"):
        assert display(rows, "Notice", value) == value


def test_exact_before_pattern_and_no_recursive_changes(display):
    rows = [encoded("A", "A «s0»", "B «s0»"), encoded("A", "A B", "Giữ"),
            encoded("A", "Giữ", "Ghi đè")]
    assert display(rows, "A", "A B") == "Giữ"


@pytest.mark.parametrize("rows", [
    ["bad"], [encoded("", "A", "B")], [encoded("P", "", "B")],
    [encoded("P", "A", "B"), encoded("P", "A", "C")],
    [encoded("P", "A «s0»", "B")], [encoded("P", "«n0»", "B «s0»")],
    [encoded("P", "«s0»", "B «s0»")], [encoded("P", "A «n0»", "«n0» «n0»")],
])
def test_bad_catalog_cannot_be_enabled(display, rows):
    display(rows, "P", "A", fail=True)

def test_method_scope_cannot_be_addressed_as_a_scene_object(display):
    literal = encoded("@il/Sunless.Game/06000121", "Your ", "Chỉ số ")
    assert display([literal], "Box/@il/Sunless.Game/06000121", "Your ") == "Your "
    assert display([literal], "Box/Amount", "Your ") == "Your "


def test_explicit_method_scope_must_have_a_valid_metadata_token(display):
    for scope in ("@il/Sunless.Game/06000000", "@il/Other/06000121", "@il/Sunless.Game/09000121"):
        display([encoded(scope, "A", "B")], "P", "A", fail=True)


def test_specific_control_wins_over_shared_label_and_editable_names_stay_opaque(display):
    rows = [encoded("@global", "Map", "Hải đồ"), encoded("Settings/Key", "Map", "Mở hải đồ")]
    assert display(rows, "Menu/Settings/Key", "Map") == "Mở hải đồ"
    assert display(rows, "Other/Label", "Map") == "Hải đồ"
    assert display(rows, "Other/Label", "Map", True) == "Map"


def test_shown_names_stay_out_of_normal_rendering(display):
    rows = [encoded("@name", "Hull", "Thân Tàu"), encoded("@place", "Nook", "Hốc")]
    assert display(rows, "Box/Text", "Hull") == "Hull"
    assert display(rows, "@place", "Nook") == "Nook"
    display([encoded("@name", "A «n0»", "B «n0»")], "Box", "A", fail=True)


def test_every_label_drawn_over_a_picture_has_a_translation(shown_rows):
    source = (ROOT / "tools/ui/PrintedText.cs").read_text(encoding="utf-8-sig")
    keys = set(re.findall(r'(?:Slot|Header|Quote|Advice)\("([^"]+)"', source))
    rows = {src: vi for scope, src, vi in shown_rows if scope == "PrintedText"}
    assert len(keys) >= 14
    assert keys == set(rows)
    assert all(vi.strip() and vi != src for src, vi in rows.items())


@pytest.mark.parametrize("src, expected", [
    ("DOCK [E]", "CẬP CẢNG [E]"), ("LAUNCH [E]", "RỜI CẢNG [E]"),
    ("BATTLE [Q]", "GIAO CHIẾN [Q]"), ("ALL CLEAR [Q]", "AN TOÀN [Q]"),
])
def test_context_button_keeps_the_players_own_key(display, shown_rows, src, expected):
    rows = [encoded(*row) for row in shown_rows if row[0].startswith("ContextButton/")]
    assert display(rows, "ContextButton/ButtonContent/Text", src) == expected
