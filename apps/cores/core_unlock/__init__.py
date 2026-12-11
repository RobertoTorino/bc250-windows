# SPDX-License-Identifier: GPL-3.0-or-later
"""Turns the 8-core unlock on or off. Win Persistent ACPI's program sends it before Windows starts."""

APP_NAME = "Win Core Unlock"
APP_ID = "win-core-unlock"
EXE_NAME = "Win-Core-Unlock"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.1.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-core-unlock.ini, the log in %LOCALAPPDATA%\bc250-windows-suite\win-core-unlock
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-cores-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
