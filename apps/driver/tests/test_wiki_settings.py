# SPDX-License-Identifier: GPL-3.0-or-later
"""The wiki lists every setting of the driver (owner, 31-12-2026). A new driver with other settings fails here, on a board
that runs it. The test only reads."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

WIKI = Path(__file__).parents[3] / "docs" / "apps" / "driver.md"


def listed() -> set[str]:
    """The names in the first column. `A0` to `A7` is a row for all of them."""
    chapter = WIKI.read_text(encoding="utf-8").split("## All settings of the driver\n")[1].split("\n## ")[0]
    names: set[str] = set()
    for row in re.findall(r"^\| (`.+?`) \|", chapter, re.MULTILINE):
        first, *last = re.findall(r"`(\w+)`", row)
        names.add(first)
        if last:
            word, start, end = re.sub(r"\d", "", first), *(int(re.sub(r"\D", "", name)) for name in (first, last[0]))
            names |= {f"{word}{number}" for number in range(start, end + 1, 100 if end > 100 else 1)}
    return names


def test_the_number_in_the_text_is_right():
    assert f"The driver has {len(listed())} settings in its own list." in WIKI.read_text(encoding="utf-8")


@pytest.mark.skipif(sys.platform != "win32", reason="the driver is one for Windows")
def test_the_wiki_has_the_settings_of_this_boards_driver():
    """Asked of the driver's own tool, which has the whole list. The app itself does not use the tool."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion") as key:
        tool = Path(winreg.QueryValueEx(key, "ProgramFilesDir")[0]) / "amdgpu-wddm" / "tools" / "bc250kmd_cli.exe"
    if not tool.is_file():
        pytest.skip("this PC does not have the driver")
    said = subprocess.run([str(tool), "state", "snapshot"], capture_output=True, text=True, encoding="utf-8", timeout=30,
                          check=True, creationflags=subprocess.CREATE_NO_WINDOW).stdout
    here = {item["name"] for item in json.loads(said)["items"] if item["kind"] == "setting"}
    assert (sorted(here - listed()), sorted(listed() - here)) == ([], []), "new and gone: change docs/apps/driver.md"
