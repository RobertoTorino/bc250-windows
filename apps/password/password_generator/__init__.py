# SPDX-License-Identifier: GPL-3.0-or-later
"""Makes a random password of 8 or 15 characters with a capital letter, a small letter, a number and a special character, and keeps it nowhere."""

APP_NAME = "Win Password Manager"
APP_ID = "win-password"
EXE_NAME = "Win-Password-Manager"     # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.21.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# The app keeps whether it is full screen, and a log without a password: a password is only in its window.
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-password-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
