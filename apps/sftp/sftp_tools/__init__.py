# SPDX-License-Identifier: GPL-3.0-or-later
"""Moves files between this computer and another one over SFTP, and manages the OpenSSH server (sshd) of a Linux host
over SSH."""

APP_NAME = "Win SFTP Manager"
APP_ID = "win-sftp"
EXE_NAME = "Win-SFTP-Manager"     # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.21.0"

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings and profiles in %APPDATA%\bc250-windows-suite\win-sftp, the log in %LOCALAPPDATA%\bc250-windows-suite\win-sftp
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-sftp-v",
               settings_org=SUITE, settings_ini=True, private_messages=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
