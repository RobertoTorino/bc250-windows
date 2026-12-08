# SPDX-License-Identifier: GPL-3.0-or-later
"""The shortcut in the Startup folder."""

from __future__ import annotations

import sys
from pathlib import Path

from turing_screen import ROOT, autostart


def test_on_and_off(tmp_path):
    made = []

    def make_shortcut(link, target, arguments="", **_options):
        made.append((link, target, arguments))
        link.write_bytes(b"")
    assert not autostart.enabled(tmp_path)
    autostart.set_enabled(True, tmp_path, make_shortcut)
    assert autostart.enabled(tmp_path) and made[0][0] == tmp_path / "Win Screen Manager.lnk"
    autostart.set_enabled(False, tmp_path, make_shortcut)
    assert not autostart.enabled(tmp_path)
    autostart.set_enabled(False, tmp_path, make_shortcut)


def test_the_program_it_starts():
    """The release's own program; from the checkout, run.ps1 in a hidden PowerShell window."""
    assert autostart.target(frozen=True) == (Path(sys.executable), "--minimized")
    program, arguments = autostart.target(frozen=False)
    assert program.name.lower() == "powershell.exe"
    assert "-WindowStyle Hidden -File" in arguments and arguments.endswith(f"{ROOT / 'run.ps1'} --minimized")


def test_windows_writes_the_shortcut(tmp_path):
    if sys.platform != "win32":
        return
    autostart.set_enabled(True, tmp_path)
    assert autostart.enabled(tmp_path) and (tmp_path / "Win Screen Manager.lnk").stat().st_size > 0
    autostart.set_enabled(False, tmp_path)
    assert not autostart.enabled(tmp_path)
