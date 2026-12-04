# SPDX-License-Identifier: GPL-3.0-or-later
"""Nexus Dashboard for Windows: the one door to the tools for working on the suites (owner, 02-11-2026: they were spread
over the suites and the root). It starts the Nexus apps of the checkout (Nexus Release Tool, Nexus Installer Tests,
Nexus Sound Lab, Nexus TTS, Nexus Remix Studio) and opens the tours and the icons of the suite
chosen in its header. A Nexus app (dev/), run from the checkout and never released."""

import sys
from pathlib import Path

from bc250_core import AppInfo
from bc250_core.platform import SUITE
from bc250_core.nexus import checkout_commit

APP_NAME = "Nexus Dashboard for Windows"
APP_ID = "nexus-dashboard-windows"            # its own per suite: both suites' dashboards can be installed side by side

ROOT = Path(__file__).resolve().parent.parent
CHECKOUT = ROOT.parents[1]                  # the repository, dev/dash/ in it
LOGO_PATH = ROOT / "images" / "nexus-dashboard.webp"

# Settings in ~/.config/nexus-dashboard-windows/nexus-dashboard-windows.ini, on Windows in
# %APPDATA%\bc250-windows-suite\nexus-dashboard-windows.ini (the suite's folder, workspace rule 52): the suite chosen
# last
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=checkout_commit(CHECKOUT)[0], logo=LOGO_PATH, settings_ini=True,
               settings_org=SUITE if sys.platform == "win32" else "")

__all__ = ["APP_ID", "APP_NAME", "CHECKOUT", "INFO", "LOGO_PATH", "ROOT"]
