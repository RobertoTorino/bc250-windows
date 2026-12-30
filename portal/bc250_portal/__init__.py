# SPDX-License-Identifier: GPL-3.0-or-later
"""The BC250 Windows Suite portal: installs, opens and removes the suite's apps, one tile per app."""

APP_NAME = "BC250 Windows Suite"
APP_ID = "bc250-windows-suite"
EXE_NAME = "Windows-Suite"                              # the program's file name in a release (owner, 02-12-2026)
__version__ = "8.13.0"
# The suite's stage, shown in the header's "i" and in a portal release's notes; "" when it leaves
# active development. The README's badge and the wiki's home page say the same (tools/tests/test_stage.py).
STAGE = "Beta"
STAGE_NOTE = "The suite is in active development. Features and layout may still change between releases."
STAGE_BADGE = "In active development" if STAGE else ""    # over the note in the "i" (owner, 22-12-2026: no orange box)

from pathlib import Path

from bc250_core import AppInfo
from bc250_core.platform import suite_data

ROOT = Path(__file__).resolve().parent.parent           # portal/ in the checkout; program\_internal installed
MANIFEST = ROOT / "apps.toml"
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"
INTRO_LOGO = ROOT / "images" / f"{APP_ID}-1024.webp"      # the same picture at 1024 px, for the intro
APP_ICONS = ROOT / "images" / "apps"                    # <key>.webp: the small icon on each app's card
CATEGORY_ICONS = ROOT / "images" / "categories"         # <category>.webp: the 512 px icon, drawn on the tiles
NAGI_LOGO = ROOT / "images" / "nagi-lockup-dark.svg"      # D-Ogi's, its license beside it; this suite only
OWN_ICONS = ROOT / "images" / "own"                    # <key>.webp: the 512 px icon of an app with one of its own
NEXUS_ICON = ROOT / "images" / "nexus.webp"             # the Development tab's tile: the Nexus icon, 512 px
# Settings in %APPDATA%\bc250-windows-suite\bc250-windows-suite-portal.ini. The state (which release of each app
# the portal installed, the extracted releases it installed from, the wallpaper and the music) in
# %LOCALAPPDATA%\bc250-windows-suite\portal\, where install.ps1 puts the program too (app\).
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-portal-v",
               settings_app=f"{APP_ID}-portal", settings_ini=True)


def state_dir() -> Path:
    """The portal's own folder in the suite's: installed.json, releases\\ (the extracted releases, kept so the
    matching uninstaller is at hand), the wallpaper, the music, and app\\ with the program, where install.ps1 puts it."""
    return suite_data(APP_ID) / "portal"
