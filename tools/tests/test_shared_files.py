# SPDX-License-Identifier: GPL-3.0-or-later
"""Every app's update stays small: its installer moves the program out of the portal's release folder. A copy there
would give each app a Python and Qt of its own again, as every app had until 28-12-2026: 48 MB for each update."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INSTALLERS = sorted((ROOT / "apps").glob("*/install.ps1"))
MOVE = """New-Item -ItemType Directory -Force -Path (Split-Path -Parent $New) | Out-Null
if ($Src.StartsWith((Join-Path $env:LOCALAPPDATA "$Suite\\"), [StringComparison]::OrdinalIgnoreCase)) {
    try { Move-Item -LiteralPath $Program -Destination $New -ErrorAction Stop; $Moved = $true } catch { Remove-IfThere $New }
}
if (-not $Moved) {
"""


@pytest.mark.parametrize("installer", INSTALLERS, ids=lambda path: path.parent.name)
def test_the_installer_moves_the_program(installer):
    text = installer.read_text(encoding="utf-8")
    assert MOVE in text
    assert text.count("Copy-Item -Path (Join-Path $Program '*')") == 1            # only when it cannot move


def test_every_app_pins_a_small_release():
    """Each app has the line; the release workflow fills it in beside sha256."""
    text = (ROOT / "portal" / "apps.toml").read_text(encoding="utf-8")
    assert text.count('\nsha256 = "') == text.count('\nsmall_sha256 = "') == text.count("\ntag = ")
