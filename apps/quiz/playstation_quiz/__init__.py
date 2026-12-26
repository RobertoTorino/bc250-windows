# SPDX-License-Identifier: GPL-3.0-or-later
"""Win PlayStation Quiz: PlayStation questions on Windows. Rounds against the clock in a category, the scores and
the trophies of perfect rounds. A Python + Qt port of an Android quiz, built the way the BC250 Windows Suite builds
its apps (bc250_core, the same installer)."""

APP_NAME = "Win PlayStation Quiz"
APP_ID = "win-playstation-quiz"
EXE_NAME = "Win-PlayStation-Quiz"     # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.12.0"

from pathlib import Path  # noqa: E402  (constants first, as the suite's apps do)

from bc250_core import AppInfo  # noqa: E402

PACKAGE_DIR = Path(__file__).resolve().parent
ROOT = PACKAGE_DIR.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"
DATA_DIR = PACKAGE_DIR / "data"                 # the questions, as JSON
SOUNDS_DIR = PACKAGE_DIR / "sounds"             # the quiz music
REPO_URL = "https://github.com/RobertoTorino/bc250-windows"

# Settings in %APPDATA%\bc250-windows-suite\win-playstation-quiz.ini; scores in
# %LOCALAPPDATA%\bc250-windows-suite\win-playstation-quiz\.
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH,
               tag_prefix="win-quiz-v", settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "DATA_DIR", "EXE_NAME", "INFO", "LOGO_PATH", "PACKAGE_DIR", "REPO_URL",
           "ROOT", "SOUNDS_DIR", "SUITE", "__version__"]
