# SPDX-License-Identifier: GPL-3.0-or-later
"""Sony's DualSense and DualSense Edge controllers on Windows: their battery and firmware, the firmware update, and
the Edge's profiles. The app talks to the controller through Windows' own HID driver, with the standard library
only."""

APP_NAME = "Win Controller Manager"
APP_ID = "win-controller"
EXE_NAME = "Win-Controller-Manager"   # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.16.0"

from pathlib import Path  # noqa: E402  (constants first, as the suite's apps do)

from bc250_core import AppInfo  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\win-controller.ini.
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-controller-v",
               settings_org=SUITE, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "EXE_NAME", "INFO", "LOGO_PATH", "ROOT", "SUITE", "__version__"]
