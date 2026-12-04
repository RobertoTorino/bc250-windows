# SPDX-License-Identifier: GPL-3.0-or-later
"""R3's on-screen keyboard (owner, 05-11-2026): Windows' touch keyboard, with Windows faked."""

from __future__ import annotations

import pytest

from bc250_portal import keyboard


class FakeWindows:
    """The touch keyboard's host: toggle() fails until the host runs and has had *slow* tries to wake up."""

    def __init__(self, running=True, startable=True, slow=0):
        self.running, self.startable, self.slow = running, startable, slow
        self.shown, self.started, self.waits = False, 0, []

    def toggle(self):
        if not self.running:
            raise OSError("The touch keyboard's host does not answer (0x80040154).")
        if self.slow:
            self.slow -= 1
            raise OSError("The touch keyboard's host does not answer (0x80040154).")
        self.shown = not self.shown

    def start(self):
        if not self.startable:
            raise OSError("This Windows has no touch keyboard.")
        self.started += 1
        self.running = True

    def later(self, ms, call):
        self.waits.append(ms)
        call()


def board(windows, problems=None):
    return keyboard.OnScreenKeyboard(windows.toggle, windows.start, windows.later,
                                     problems.append if problems is not None else None)


def test_r3_shows_the_keyboard_and_hides_it_again():
    windows = FakeWindows()
    keys = board(windows)
    keys.toggle()
    assert windows.shown and windows.started == 0
    keys.toggle()
    assert not windows.shown


def test_a_host_that_does_not_run_is_started_and_asked_again():
    windows = FakeWindows(running=False, slow=3)
    keys = board(windows)
    keys.toggle()
    assert windows.started == 1 and windows.shown and keys.tries == 0
    assert windows.waits == [keyboard.WAIT_MS] * 4               # three tries too early, the fourth shows it


def test_a_host_that_never_answers_is_said_once():
    windows = FakeWindows(running=False, slow=99)
    problems = []
    keys = board(windows, problems)
    keys.toggle()
    assert len(windows.waits) == keyboard.TRIES and not windows.shown
    assert problems == [f"{keyboard.NOT_OPENED} The touch keyboard's host does not answer (0x80040154)."]
    assert keys.tries == 0                                       # R3 may be pressed again


def test_r3_while_the_host_wakes_up_does_nothing():
    windows = FakeWindows(running=False)
    pending = []
    keys = keyboard.OnScreenKeyboard(windows.toggle, windows.start, lambda ms, call: pending.append(call))
    windows.running = False
    keys.toggle()
    windows.running = False                                      # started, not answering yet
    keys.toggle()
    assert windows.started == 1 and len(pending) == 1


def test_a_windows_without_a_touch_keyboard_says_so():
    windows = FakeWindows(running=False, startable=False)
    with pytest.raises(keyboard.KeyboardError, match="This Windows has no touch keyboard"):
        board(windows).toggle()
