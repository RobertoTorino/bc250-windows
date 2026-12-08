# SPDX-License-Identifier: GPL-3.0-or-later
"""Starting with Windows: a shortcut in the user's Startup folder that starts the app minimized at sign-in, so the
screen shows the values from then on. Only the user's own Startup folder: nothing goes in the registry and nothing
needs an administrator."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from bc250_core import platform
from bc250_core.hourly import startup_folder
from bc250_core.play import POWERSHELL

from . import APP_NAME, ROOT

MINIMIZED_FLAG = "--minimized"


def shortcut(folder: Path | None = None) -> Path:
    return (folder or startup_folder()) / f"{APP_NAME}.lnk"


def target(frozen: bool | None = None) -> tuple[Path, str]:
    """(the program the shortcut starts, its arguments): the app's own program in a release (built with
    PyInstaller), its run.ps1 in a hidden PowerShell window from the checkout."""
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    if frozen:
        return Path(sys.executable), MINIMIZED_FLAG
    return Path(POWERSHELL), subprocess.list2cmdline(["-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle",
                                                      "Hidden", "-File", str(ROOT / "run.ps1"), MINIMIZED_FLAG])


def enabled(folder: Path | None = None) -> bool:
    return shortcut(folder).is_file()


def set_enabled(on: bool, folder: Path | None = None, make_shortcut=platform.make_shortcut) -> None:
    """Raises RuntimeError or OSError when Windows did not write the shortcut."""
    link = shortcut(folder)
    if not on:
        link.unlink(missing_ok=True)
        return
    program, arguments = target()
    make_shortcut(link, program, arguments, description=f"{APP_NAME}, minimized")
