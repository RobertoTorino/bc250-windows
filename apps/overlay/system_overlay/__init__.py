# SPDX-License-Identifier: GPL-3.0-or-later
"""A small always-on-top window with the machine's live system values: CPU, GPU, memory, screen, temperatures,
network and disk."""

APP_NAME = "Win System Overlay"
APP_ID = "win-system-overlay"
EXE_NAME = "Win-System-Overlay"       # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.11.0"

from pathlib import Path  # noqa: E402  (constants first, as the suite's apps do)

from bc250_core import AppInfo  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-system-overlay.ini.
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-overlay-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
