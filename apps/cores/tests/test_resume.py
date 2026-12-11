# SPDX-License-Identifier: GPL-3.0-or-later
"""While a core test runs, a shortcut in the Startup folder opens the window with --resume after a sign-in; it goes
again when the test is done. The shortcut is written by a fake here, in a temp folder."""

from __future__ import annotations

from pathlib import Path

from core_unlock import ROOT, resume


def fake_shortcut(made):
    def make(path: Path, program: Path, arguments: str, description: str = "") -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"lnk")
        made.append((path, program, arguments, description))
    return make


def test_arm_and_disarm(tmp_path):
    made = []
    assert not resume.armed(tmp_path)
    resume.arm(tmp_path, make_shortcut=fake_shortcut(made))
    path = tmp_path / "Win Core Unlock - going on with the core test.lnk"
    assert resume.armed(tmp_path) and resume.entry_path(tmp_path) == path
    assert made[0][0] == path and made[0][2].endswith("--resume")
    resume.disarm(tmp_path)
    assert not path.exists()
    resume.disarm(tmp_path)                             # nothing there: no error


def test_the_shortcut_starts_the_same_app():
    """A release starts its own program; a checkout starts its run.ps1 in a hidden PowerShell window."""
    program, arguments = resume.target(frozen=True)
    assert program == Path(resume.sys.executable) and arguments == "--resume"
    program, arguments = resume.target(frozen=False)
    assert program.name.lower() == "powershell.exe"
    assert f'"{ROOT / "run.ps1"}"' in arguments or str(ROOT / "run.ps1") in arguments
    assert arguments.endswith("--resume") and "-WindowStyle Hidden" in arguments


def test_restart_says_when_windows_refused(board):
    assert resume.restart() is True and board == [1]
