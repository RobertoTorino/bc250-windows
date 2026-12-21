# SPDX-License-Identifier: GPL-3.0-or-later
"""The terminal an app was started from: hidden while the app is open, and back afterward."""

from __future__ import annotations

from bc250_core import console


def windows(tab, terminal, visible=True):
    """Fake calls of Windows, and what they were asked to show."""
    asked = []
    return lambda: (lambda: tab, lambda window, _which: terminal, lambda _window: visible,
                    lambda window, how: asked.append((window, how))), asked


def test_the_terminal_hides_and_comes_back():
    calls, asked = windows(5, 7)
    back = console.hide(calls)
    assert asked == [(7, console.HIDE)]                 # Windows Terminal's window, not the hidden one of its tab
    back()
    assert asked[1:] == [(7, console.SHOW_BEHIND)]


def test_a_console_window_of_its_own_hides_too():
    calls, asked = windows(5, None)
    console.hide(calls)()
    assert asked == [(5, console.HIDE), (5, console.SHOW_BEHIND)]


def test_nothing_happens_without_a_terminal_on_screen():
    for calls, asked in (windows(None, None), windows(5, 7, visible=False)):
        console.hide(calls)()
        assert asked == []                              # an installed app, and run.ps1 in a hidden PowerShell window
