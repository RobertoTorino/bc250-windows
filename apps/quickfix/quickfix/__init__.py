# SPDX-License-Identifier: GPL-3.0-or-later
"""Small quickfixes for one job each, which come with the suite: the optional tools of Win Board Test's tests,
Logging for PresentMon, Rescue for a frozen game or screen, and the Virtual Controller for games."""

APP_NAME = "Win Quickfix"
APP_ID = "win-quickfix"
EXE_NAME = "Win-Quickfix"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.27.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-quickfix.ini, the log in %LOCALAPPDATA%\bc250-windows-suite\win-quickfix
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-quickfix-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
