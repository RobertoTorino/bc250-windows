# SPDX-License-Identifier: AGPL-3.0-or-later
"""Win PS Remote Play: find the consoles on the network, wake them, register the board with one, and start
and close a Remote Play session and its stream with it. The protocol code is ported from the reference implementation
(AGPL-3.0; see the README's License section)."""

APP_NAME = "Win PS Remote Play"
APP_ID = "win-console-link"
EXE_NAME = "Win-PS-Remote-Play"         # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.27.0"

from pathlib import Path  # noqa: E402  (constants first, as the suite's apps do)

from bc250_core import AppInfo  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-console-link.ini
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-consoles-v",
               settings_org=SUITE, settings_ini=True, private_messages=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
