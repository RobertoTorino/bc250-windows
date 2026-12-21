# SPDX-License-Identifier: GPL-3.0-or-later
"""When a series needs the owner's hand: a warning sound and a Windows notification, and no window over the game (owner,
18-12-2026: the window that was here opened as the game left full screen). Windows holds the notification back while a
game runs full screen, so the sound repeats until somebody presses a key or a mouse button."""

from __future__ import annotations

import ctypes
import os
import re
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer
from PyQt6.QtWidgets import QApplication

from bc250_core import notify as desktop

from . import APP_NAME, LOGO_PATH

TITLE = "Your hand is needed"
REPEAT = 10                             # s from one warning sound to the next
SOUND = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Media" / "Windows Exclamation.wav"


def todo(run: int, runs: int, steps: tuple[str, ...]) -> str:
    """What to do for *run*, in numbered steps (owner, 21-12-2026: a text that did not fit the screen of the game left
    the owner guessing). Windows shows a notification without <b>, and at most 255 characters of it."""
    listed = [f"{number}. {step}" for number, step in enumerate(steps or ("Start the benchmark in the game.",), 1)]
    return re.sub("</?b>", "", "\n".join([f"Run {run} of {runs} did not start:", *listed]))


def ring() -> None:
    """The warning sound, beside the game's own."""
    try:
        import winsound
        winsound.PlaySound(str(SOUND), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except (ImportError, RuntimeError):
        QApplication.beep()


def message(text: str) -> None:
    """The notification. It names no window: core would flash the app's taskbar button, over a full-screen game."""
    desktop.notify(APP_NAME, TITLE, text, LOGO_PATH)


def pressed() -> bool:
    """Whether a key or a mouse button was pressed since the last call. Windows' time of the last input is no use: with
    the game open it moved on 16 times a second with nobody there (the Windows board, 18-12-2026)."""
    try:
        state = ctypes.windll.user32.GetAsyncKeyState
        return any([state(key) & 0x8001 for key in range(1, 255)])      # every key, so each one's mark is cleared
    except (AttributeError, OSError):
        return False


class HandAlert(QObject):
    """One notification, and the sound every REPEAT seconds until somebody is there or stop()."""

    def __init__(self, parent: QObject | None = None, used: Callable[[], bool] = pressed) -> None:
        super().__init__(parent)
        self.used, self.seconds = used, 0
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.tick)

    def start(self, text: str) -> None:
        self.used()                     # the app's own keys of a moment ago do not count
        self.seconds = 0
        message(text)
        ring()
        self.timer.start()

    def tick(self) -> None:
        if self.used():
            self.stop()                 # somebody is at the board: quiet while they work
            return
        self.seconds += 1
        if self.seconds % REPEAT == 0:
            ring()

    def stop(self) -> None:
        self.timer.stop()
