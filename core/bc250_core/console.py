# SPDX-License-Identifier: GPL-3.0-or-later
"""The terminal an app was started from (owner, 21-12-2026: it should never be on screen). An installed app has none. From
the checkout, run.ps1 runs in one: it hides while the app is open, and comes back when the app ends, with what was printed."""

from __future__ import annotations

import ctypes
from collections.abc import Callable

HIDE, SHOW_BEHIND = 0, 8                # ShowWindow's SW_HIDE and SW_SHOWNA: shown, and the front stays as it is
ROOT_OWNER = 3                          # GetAncestor: Windows Terminal owns the hidden console window of its tab


def _calls():
    """(the console's window, the window that owns one, whether it is visible, show it in a way), from Windows."""
    kernel32, user32 = ctypes.WinDLL("kernel32"), ctypes.WinDLL("user32")  # type: ignore[attr-defined]  # Windows only
    kernel32.GetConsoleWindow.restype = user32.GetAncestor.restype = ctypes.c_void_p
    user32.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
    user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    return kernel32.GetConsoleWindow, user32.GetAncestor, user32.IsWindowVisible, user32.ShowWindow


def hide(calls=_calls) -> Callable[[], None]:
    """Hides the terminal, and gives what shows it again. Without a terminal on screen both do nothing."""
    try:
        console, owner, visible, show = calls()
    except (AttributeError, OSError):       # not on Windows
        return lambda: None
    window = console()
    window = window and (owner(window, ROOT_OWNER) or window)
    if not window or not visible(window):
        return lambda: None
    show(window, HIDE)
    return lambda: show(window, SHOW_BEHIND) and None
