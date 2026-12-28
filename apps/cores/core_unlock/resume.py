# SPDX-License-Identifier: GPL-3.0-or-later
"""Going on after a restart: while a core test runs, a shortcut in the user's Startup folder opens the window again
after every sign-in, with --resume, and the window then goes on with the next attempt. The shortcut goes when the
test is done, paused or started over, and with the app's removal. Only the user's own Startup folder: nothing goes in
the registry and nothing needs an administrator. restart() restarts the board."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from bc250_core import applog, platform
from bc250_core.hourly import startup_folder
from bc250_core.play import POWERSHELL

from . import APP_NAME, ROOT, cpu

RESUME_FLAG = "--resume"


def entry_path(folder: Path | None = None) -> Path:
    return (folder or startup_folder()) / f"{APP_NAME} - going on with the core test.lnk"


def target(frozen: bool | None = None) -> tuple[Path, str]:
    """(the program the shortcut starts, its arguments): the app's own program in a release, its run.ps1 in a hidden
    PowerShell window from the checkout."""
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    if frozen:
        return Path(sys.executable), RESUME_FLAG
    return Path(POWERSHELL), subprocess.list2cmdline(["-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle",
                                                      "Hidden", "-File", str(ROOT / "run.ps1"), RESUME_FLAG])


def armed(folder: Path | None = None) -> bool:
    return entry_path(folder).is_file()


def arm(folder: Path | None = None, make_shortcut=platform.make_shortcut) -> None:
    """Raises RuntimeError or OSError when Windows did not write the shortcut."""
    program, arguments = target()
    was = armed(folder)
    make_shortcut(entry_path(folder), program, arguments, description=f"{APP_NAME}, going on with the core test")
    if not was:
        applog.change("The window opens after a sign-in: on")


def disarm(folder: Path | None = None) -> None:
    was = armed(folder)
    entry_path(folder).unlink(missing_ok=True)
    if was:
        applog.change("The window opens after a sign-in: off")


def restart() -> bool:
    """Restarts the board, warm. False when Windows refused."""
    return cpu.restart()
