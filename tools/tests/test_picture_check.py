# SPDX-License-Identifier: GPL-3.0-or-later
"""gpu-driver/picture-check.ps1 asks the GPU driver for its log itself (issue 313). Its C# is the same, to the letter,
as in Win Board Test's board-test.ps1, whose own test keeps it equal to core's kmd.py: one layout, checked twice."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BLOCK = re.compile(r"^\$KmdSource = @'\n.*?\n'@$", re.DOTALL | re.MULTILINE)


def block(path: str) -> str:
    found = BLOCK.search((ROOT / path).read_text(encoding="utf-8"))
    return found[0] if found else ""


def test_both_scripts_have_the_same_question_to_the_driver():
    ours = block("gpu-driver/picture-check.ps1")
    assert "public static string[] Log()" in ours and ours == block("apps/check/board-test.ps1")


def test_the_picture_check_does_not_start_the_drivers_tool():
    script = (ROOT / "gpu-driver" / "picture-check.ps1").read_text(encoding="utf-8")
    assert "$Cli" not in script and "[Bc250Kmd]::Log()" in script
    assert all(ord(letter) < 128 for letter in script)      # Windows PowerShell 5.1 reads it as ANSI
