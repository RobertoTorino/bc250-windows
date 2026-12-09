# SPDX-License-Identifier: GPL-3.0-or-later
"""The quickfixes as the portal lists them (portal/apps.toml) and as the app has them, and Quickfix's groups as
install-tools.ps1 has them, stay the same."""

from __future__ import annotations

import re
import tomllib

from quickfix import ROOT, state
from quickfix.catalog import QUICKFIXES
from quickfix.windows import WINDOWS

SUITE = ROOT.parents[1]
EXE = r"%LOCALAPPDATA%\bc250-windows-suite\win-quickfix\app\Win-Quickfix.exe"


def test_the_portal_lists_every_quickfix():
    app = tomllib.loads((SUITE / "portal" / "apps.toml").read_text(encoding="utf-8"))["apps"]["quickfix"]
    listed = [(h["key"], h["name"], h["summary"], h.get("changes_board", False), h["launch"]) for h in app["quickfixes"]]
    assert listed == [(h.key, h.name, h.summary, h.changes_board, f"{EXE} {h.key}") for h in QUICKFIXES]
    assert app["required"] is True and not app.get("changes_board", False)
    assert list(WINDOWS) == [h.key for h in QUICKFIXES]


def test_the_groups_are_the_installers():
    script = (ROOT / state.SCRIPT).read_text(encoding="utf-8")
    switches = re.search(r"^param\(([^)]*)\)", script, re.M)[1]
    assert [g.option for g in state.GROUPS] == [f"-{s}" for s in re.findall(r"\[switch\]\$(\w+)", switches)][:-1]
    assert "[switch]$All" in switches
    assert "if ($Bins) { Install-Memtest; Install-Vkpeak; Install-PresentMon }" in script and "if ($SpeedTest) { Install-Speedtest }" in script
    assert "if ($All) { $Bins = $true; $SpeedTest = $true }" in script


def test_the_installer_checks_the_downloads_and_stays_in_its_folder():
    """GitHub's SHA-256 is compared before a download is unpacked or copied, a download without one is refused, and
    the tools go where the engine's Find-Tool looks."""
    script = (ROOT / state.SCRIPT).read_text(encoding="utf-8")
    body = script[script.index("function Install-Vkpeak"):]
    assert body.index("Get-Checked") < body.index("Expand-Archive")
    assert "GitHub lists no SHA-256" in script and "does not match the SHA-256" in script
    assert r"Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\tools'" in script
    engine = (SUITE / "apps" / "check" / "board-test.ps1").read_text(encoding="utf-8")
    assert r"$Tools = Join-Path $env:LOCALAPPDATA 'bc250-windows-suite\tools'" in engine
    assert script.isascii()                     # Windows PowerShell 5.1 reads a file without a BOM as ANSI
