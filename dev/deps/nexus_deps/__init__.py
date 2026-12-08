# SPDX-License-Identifier: GPL-3.0-or-later
"""Nexus Dependencies for Windows: a suite's Python packages and external tools on this machine, what is missing or
outdated, and a fix for it. A Nexus app (dev/), run from the checkout and never released
(owner, 07-11-2026: it was the BC250 Windows Suite's Dependency Checker, apps/package, until then)."""

from pathlib import Path

from bc250_core import AppInfo
from bc250_core.platform import SUITE
from bc250_core.nexus import checkout_commit

APP_NAME = "Nexus Dependencies for Windows"
APP_ID = "nexus-deps"

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parent
CHECKOUT = ROOT.parents[1]                  # the repository, dev/deps/ in it
CATALOGS = PACKAGE / "catalogs"
SUITE = "bc250-windows"                     # the suite the repository is: its catalog, catalogs/<suite>.toml
SUITE_NAME = "BC250 Windows Suite"
CATALOG = CATALOGS / f"{SUITE}.toml"
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\nexus-deps.ini
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=checkout_commit(CHECKOUT)[0], logo=LOGO_PATH, settings_ini=True,
               settings_org=SUITE)


__all__ = ["APP_ID", "APP_NAME", "CATALOG", "CATALOGS", "CHECKOUT", "INFO", "LOGO_PATH", "ROOT", "SUITE",
           "SUITE_NAME"]
