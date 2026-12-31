# SPDX-License-Identifier: GPL-3.0-or-later
"""What can go from this machine (crash dumps, old temporary files, caches, the Recycle Bin), its size, and a delete for it;
an hourly notification when there is much of it. It was Nexus Garbage Remover for Windows until 31-12-2026."""

APP_NAME = "Win Garbage Remover"
APP_ID = "win-garbage"
EXE_NAME = "Win-Garbage-Remover"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.1.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-garbage.ini, the log in %LOCALAPPDATA%\bc250-windows-suite\win-garbage
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-garbage-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
