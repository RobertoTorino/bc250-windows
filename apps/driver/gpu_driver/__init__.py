# SPDX-License-Identifier: GPL-3.0-or-later
"""Shows whether the GPU runs the suite's driver, changes its GPU clock, CUs and fan, turns its logs on and off, and practices its install."""

APP_NAME = "Win GPU Driver"
APP_ID = "win-gpu-driver"
EXE_NAME = "Win-GPU-Driver"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.25.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-gpu-driver.ini, the log in %LOCALAPPDATA%\bc250-windows-suite\win-gpu-driver
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-driver-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
