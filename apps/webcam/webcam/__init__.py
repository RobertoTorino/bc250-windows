# SPDX-License-Identifier: GPL-3.0-or-later
"""The PS5 HD Camera (CFI-ZEY1) as a webcam. It gives the camera its driver once, loads its firmware and shows its picture."""

APP_NAME = "Win Webcam Manager"
APP_ID = "win-webcam"
EXE_NAME = "Win-Webcam-Manager"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.16.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-webcam.ini, the log in %LOCALAPPDATA%\bc250-windows-suite\win-webcam
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-webcam-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
