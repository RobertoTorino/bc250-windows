# SPDX-License-Identifier: GPL-3.0-or-later
"""Nexus Garbage Remover for Windows: what can go from this machine (crash dumps, error reports, Steam's crash dumps,
old temporary files, pip's cache, the Recycle Bin), its size, and a delete for it through core's keep page. A Nexus
app (dev/), run from the checkout and never released (owner, 22-11-2026, after a Steam crash loop left gigabytes of
dumps; rebuilt for Windows, 07-12-2026)."""

from pathlib import Path

from bc250_core import AppInfo
from bc250_core.platform import SUITE
from bc250_core.nexus import checkout_commit

APP_NAME = "Nexus Garbage Remover for Windows"
APP_ID = "nexus-garbage-remover"

ROOT = Path(__file__).resolve().parent.parent
CHECKOUT = ROOT.parents[1]                  # the repository, dev/garbage/ in it
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in %APPDATA%\bc250-windows-suite\<app id>.ini, as every app of the suite
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=checkout_commit(CHECKOUT)[0], logo=LOGO_PATH, settings_ini=True,
               settings_org=SUITE)

__all__ = ["APP_ID", "APP_NAME", "CHECKOUT", "INFO", "LOGO_PATH", "ROOT"]
