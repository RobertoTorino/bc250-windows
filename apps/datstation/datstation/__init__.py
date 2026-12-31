# SPDX-License-Identifier: GPL-3.0-or-later
"""Win DatStation: the PlayStation knowledge part of the DatStation Android app, on Windows. The PlayStation
history, the system version history, the region codes explained, the user guides and the PlayStation news. The quiz is
an app of its own, Win PlayStation Quiz. A Python + Qt port of github.com/RobertoTorino/DatStation, built the way the
BC250 Windows Suite builds its apps (bc250_core, the same installer)."""

APP_NAME = "Win DatStation"
APP_ID = "win-datstation"
EXE_NAME = "Win-DatStation"           # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.26.0"

from pathlib import Path  # noqa: E402  (constants first, as the suite's apps do)

from bc250_core import AppInfo  # noqa: E402

PACKAGE_DIR = Path(__file__).resolve().parent
ROOT = PACKAGE_DIR.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"
DATA_DIR = PACKAGE_DIR / "data"                 # the system software versions, as JSON
REPO_URL = "https://github.com/RobertoTorino/bc250-windows"

KEYS = ("history", "versions", "regions", "guides", "news")      # what --page opens

# Settings in %APPDATA%\bc250-windows-suite\win-datstation.ini.
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH,
               tag_prefix="win-datstation-v", settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "DATA_DIR", "EXE_NAME", "INFO", "KEYS", "LOGO_PATH", "PACKAGE_DIR", "REPO_URL",
           "ROOT", "SUITE", "__version__"]
