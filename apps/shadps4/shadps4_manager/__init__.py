# SPDX-License-Identifier: GPL-3.0-or-later
"""Plays PS4 games with the shadPS4 emulator. It installs the newest nightly, finds your games or unpacks them from .pkg files, and adds them to Steam."""

APP_NAME = "Win shadPS4 Manager"
APP_ID = "win-shadps4"
EXE_NAME = "Win-shadPS4-Manager"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.12.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-shadps4.ini, the log in %LOCALAPPDATA%\bc250-windows-suite\win-shadps4
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-shadps4-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
