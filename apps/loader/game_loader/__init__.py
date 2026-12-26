# SPDX-License-Identifier: GPL-3.0-or-later
"""Starts your PS5, PS4, PS3, PS2, PSP, PS Vita, XBOX 360 and GOG games and other Windows games directly, without Steam or GOG Galaxy open."""

APP_NAME = "Win Game Loader"
APP_ID = "win-loader"
EXE_NAME = "Win-Game-Loader"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.11.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-loader.ini, the log in %LOCALAPPDATA%\bc250-windows-suite\win-loader
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-loader-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
