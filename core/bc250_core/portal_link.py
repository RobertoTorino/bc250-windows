# SPDX-License-Identifier: GPL-3.0-or-later
"""The way back from an app to the portal (owner, 27-12-2026): an open portal comes to the front, a closed one starts.
The app stays open. Without an installed portal there is no way back, and a window shows no symbol for it."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from . import instance, processes
from .platform import SUITE, allow_foreground, app_data

PROGRAM = "Windows-Suite.exe"           # portal/install.ps1 puts it in the portal's own folder
SHOWN, STARTED = "shown", "started"


def program() -> Path | None:
    """The installed portal's program, None when the portal is not installed."""
    found = app_data("portal") / "app" / PROGRAM
    return found if found.is_file() else None


def open(forward: Callable[[str, str], bool] = instance.forward,  # noqa: A001 (the portal opens)
         start: Callable[[list[str]], None] = processes.start, front: Callable[[], bool] = allow_foreground) -> str:
    """The open portal asked to the front (SHOWN), else the installed one started (STARTED); "" without a portal."""
    front()                             # the portal may take the front from this app
    if forward(instance.SHOW, instance.server_name(SUITE)):
        return SHOWN
    found = program()
    if found is None:
        return ""
    start([str(found)])
    return STARTED
