# SPDX-License-Identifier: GPL-3.0-or-later
"""What the portal remembers is kept in its own folder in the suite's: %LOCALAPPDATA%\\bc250-windows-suite\\portal on
Windows (workspace rule 52), where install.ps1 puts the program too (app\\)."""

from __future__ import annotations

from bc250_core import platform

import bc250_portal as portal


def test_the_state_folder_is_the_portals_folder_in_the_suites(monkeypatch, tmp_path):
    monkeypatch.setattr(platform, "WINDOWS", True)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    assert portal.state_dir() == tmp_path / "Local" / "bc250-windows-suite" / "portal"
    monkeypatch.setattr(platform, "WINDOWS", False)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    assert portal.state_dir() == tmp_path / "data" / "bc250-windows-suite" / "portal"
