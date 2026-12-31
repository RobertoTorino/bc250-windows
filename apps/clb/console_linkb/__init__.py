# SPDX-License-Identifier: GPL-3.0-or-later
"""Win XB Remote Play: signs in with a Microsoft account, lists the XBOX consoles on it and the games of
XBOX Cloud Gaming, wakes a console and streams it or a cloud game to the board. The protocol code is ported from
Greenlight and xal-node (MIT; see the README's License section)."""

APP_NAME = "Win XB Remote Play"
APP_ID = "win-console-linkb"
EXE_NAME = "Win-XB-Remote-Play"         # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.26.0"

from pathlib import Path  # noqa: E402  (constants first, as the suite's apps do)

from bc250_core import AppInfo  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-console-linkb.ini
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-clb-v",
               settings_org=SUITE, settings_ini=True, private_messages=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
