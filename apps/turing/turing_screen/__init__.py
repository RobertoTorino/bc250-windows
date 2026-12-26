# SPDX-License-Identifier: GPL-3.0-or-later
"""The PC's live system values on a Turzx USB IPS screen (the Turing Smart Screen 3.5" and its family): CPU, GPU,
memory, temperatures, network and disk."""

APP_NAME = "Win Screen Manager"
APP_ID = "win-turing-screen"
EXE_NAME = "Win-Screen-Manager"     # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.15.0"

from pathlib import Path  # noqa: E402  (constants first, as the suite's apps do)

from bc250_core import AppInfo  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-turing-screen.ini.
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-turing-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
