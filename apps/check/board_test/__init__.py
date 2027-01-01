# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks your BC-250. Most of its tests only read. Always installed."""

APP_NAME = "Win Board Test"
APP_ID = "win-check"
EXE_NAME = "Win-Board-Test"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.27.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-check.ini, the log in %LOCALAPPDATA%\bc250-windows-suite\win-check
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-check-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
