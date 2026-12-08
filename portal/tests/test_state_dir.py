# SPDX-License-Identifier: GPL-3.0-or-later
"""What the portal remembers is kept in its own folder in the suite's: %LOCALAPPDATA%\\bc250-windows-suite\\portal on
Windows (workspace rule 52), where install.ps1 puts the program too (app\\)."""

from __future__ import annotations

import bc250_portal as portal


def test_the_state_folder_is_the_portals_folder_in_the_suites(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    assert portal.state_dir() == tmp_path / "Local" / "bc250-windows-suite" / "portal"
