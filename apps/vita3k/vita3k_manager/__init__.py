# SPDX-License-Identifier: GPL-3.0-or-later
"""Plays PS Vita games with Vita3K. It installs a pinned build, installs the PS Vita firmware and the games through
it, finds the games Vita3K has installed and adds them to Steam."""

APP_NAME = "Win Vita3K Manager"
APP_ID = "win-vita3k"
EXE_NAME = "Win-Vita3K-Manager"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.16.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-vita3k.ini, the log in %LOCALAPPDATA%\bc250-windows-suite\win-vita3k
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-vita3k-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
