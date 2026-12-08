# SPDX-License-Identifier: GPL-3.0-or-later
"""Nexus Flight Recorder for Windows: what Windows reports about the machine, one line per second, kept on disk by a
background process of the user's own, so the minutes before a fault are there afterward; a window that starts and
stops it, starts it at sign-in, and shows the minutes around a time or before a fault in the System log. A Nexus app
(dev/), run from the checkout and never released."""

from pathlib import Path

from bc250_core import AppInfo
from bc250_core.nexus import checkout_commit
from bc250_core.platform import SUITE

from . import recorder

APP_ID = "nexus-flight-recorder"           # Nexus Dashboard reads it as text: the same as recorder.APP_ID
APP_NAME = "Nexus Flight Recorder for Windows"

ROOT = Path(__file__).resolve().parent.parent
CHECKOUT = ROOT.parents[1]                  # the repository, dev/flight/ in it
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=checkout_commit(CHECKOUT)[0], logo=LOGO_PATH, settings_ini=True,
               settings_org=SUITE)
assert recorder.APP_ID == APP_ID

__all__ = ["APP_ID", "APP_NAME", "CHECKOUT", "INFO", "LOGO_PATH", "ROOT"]
