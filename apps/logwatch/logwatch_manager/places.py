# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the service has its things. Windows' own folders come from the registry, which only an administrator changes,
never from the environment, which every program of the user can: the service runs with all rights."""

from __future__ import annotations

import sys
from pathlib import Path

from . import SUITE

if sys.platform == "win32":
    import winreg

_WINDOWS = r"SOFTWARE\Microsoft\Windows\CurrentVersion"


def _folder(key: str, value: str, default: str) -> Path:
    if sys.platform != "win32":
        return Path(default)
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as opened:
            return Path(winreg.QueryValueEx(opened, value)[0])
    except OSError:
        return Path(default)


def data() -> Path:
    """The lines, the service's state and what it is told at its install. Only the service and an administrator write
    here."""
    return _folder(_WINDOWS + r"\Explorer\Shell Folders", "Common AppData", r"C:\ProgramData") / SUITE / "logwatch"


def program() -> Path:
    """The service's own copy of the program. The app's folder is the user's, and a program there could be swapped."""
    return _folder(_WINDOWS, "ProgramFilesDir", r"C:\Program Files") / SUITE / "Logwatch Service"


def days() -> Path:
    return data() / "days"


def state() -> Path:
    return data() / "state.json"


def skipped() -> Path:
    """How often each ignored line was left out (ignored.py)."""
    return data() / "skipped.json"


def install() -> Path:
    """The user the service was turned on for: their two folders."""
    return data() / "service.json"
