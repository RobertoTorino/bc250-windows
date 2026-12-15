# SPDX-License-Identifier: GPL-3.0-or-later
"""The notice when a long run ends while the window is in the background (Settings > General), as Bazzite's
notify-send: core's notify, from the app's icon in the notification area. A click on the message or the icon brings
the window to the front."""

from __future__ import annotations

from PyQt6.QtWidgets import QWidget

from bc250_core import notify as desktop

from . import APP_NAME, LOGO_PATH

LONG_RUN_S = 60                         # a run this long or longer gets the notice


def wanted(seconds: float, active: bool, on: bool) -> bool:
    """Whether a run that took *seconds* gets the notice: the setting is on, the run was long and the window is not
    the active one."""
    return on and not active and seconds >= LONG_RUN_S


def notify(summary: str, body: str, window: QWidget | None = None) -> bool:
    """The notice: *window*'s taskbar button asks for attention, then the message. False without a notification
    area (the taskbar button still asks)."""
    return desktop.notify(APP_NAME, summary, body, LOGO_PATH, window)
