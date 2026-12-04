# SPDX-License-Identifier: GPL-3.0-or-later
"""Windows' touch keyboard, shown and hidden with R3 (owner, 05-11-2026: an on-screen keyboard for a controller, as
R3 shows it in the Windows Portable Suite's portal). Core asks the keyboard's host to toggle it
(bc250_core.platform.toggle_touch_keyboard). When the host does not run yet, the portal starts it and asks again a
few times, WAIT_MS apart, as the host needs a moment before it answers.

What is typed goes to the field with the focus. The keyboard is Windows' own and stays as the user has it."""

from __future__ import annotations

from collections.abc import Callable

from bc250_core import platform

TRIES, WAIT_MS = 12, 250        # its host just started: asked this often, so many ms apart
NOT_OPENED = "Windows' touch keyboard could not be opened."


class KeyboardError(RuntimeError):
    pass


def _later(ms: int, call: Callable[[], None]) -> None:
    from PyQt6.QtCore import QTimer
    QTimer.singleShot(ms, call)


class OnScreenKeyboard:
    """R3's keyboard: toggle() shows it, or hides it when it shows. KeyboardError when its host cannot be started;
    *problem* is told why when the started host never answers."""

    def __init__(self, toggle: Callable[[], None] | None = None, start: Callable[[], None] | None = None,
                 later: Callable[[int, Callable[[], None]], None] = _later,
                 problem: Callable[[str], None] | None = None):
        # looked up when called: the tests stand in for Windows
        self._toggle = toggle or (lambda: platform.toggle_touch_keyboard())
        self._start = start or (lambda: platform.start_touch_keyboard())
        self.later, self.problem = later, problem
        self.tries = 0                          # its host was started: tries left

    def toggle(self) -> None:
        if self.tries:
            return                              # still waiting for the host
        try:
            self._toggle()
            return
        except OSError:
            pass
        try:
            self._start()
        except OSError as exc:
            raise KeyboardError(f"{NOT_OPENED} {exc}") from exc
        self.tries = TRIES
        self.later(WAIT_MS, self._again)

    def _again(self) -> None:
        self.tries -= 1
        try:
            self._toggle()
        except OSError as exc:
            if self.tries > 0:
                self.later(WAIT_MS, self._again)
            elif self.problem is not None:
                self.problem(f"{NOT_OPENED} {exc}")
            return
        self.tries = 0
