# SPDX-License-Identifier: GPL-3.0-or-later
"""Keeps the logs of the driver, Windows, the apps and the games on the disk, and searches them at once."""

APP_NAME = "Logwatch Manager"
APP_ID = "win-logwatch"
EXE_NAME = "Logwatch-Manager"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.10.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-logwatch.ini, the log in %LOCALAPPDATA%\bc250-windows-suite\win-logwatch
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-logwatch-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
