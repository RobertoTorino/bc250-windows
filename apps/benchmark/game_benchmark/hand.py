# SPDX-License-Identifier: GPL-3.0-or-later
"""When a series needs the owner's hand, a window on top of the game, with a sound (owner, 17-12-2026: the speech
bubble was behind the full-screen game, and a stopped run looked like a running one)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from bc250_core.widgets import ActionPill

SOUNDS = (Path("/usr/share/sounds/ocean/stereo/dialog-warning.oga"),
          Path("/usr/share/sounds/freedesktop/stereo/dialog-warning.oga"))


class HandPopup(QDialog):
    def __init__(self, text: str, parent: QWidget | None = None, stop=None) -> None:
        super().__init__(parent, Qt.WindowType.Dialog | Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowTitle("Your hand is needed")
        self.setModal(False)
        # On top, but the keys stay with the game (17-12-2026: Esc for the game closed this window and the app).
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus)
        self.label = QLabel(text)
        self.label.setWordWrap(True)
        self.label.setStyleSheet("font-size:20px; font-weight:600;")
        self.label.setMinimumWidth(420)
        self.ok_pill = ActionPill("OK", "Close this")
        self.ok_pill.clicked.connect(self.close)
        self.stop_pill = ActionPill("Stop", "The series and the game")
        self.stop_pill.clicked.connect(lambda: (stop and stop(), self.close()))
        self.stop_pill.setVisible(stop is not None)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self.stop_pill)
        row.addWidget(self.ok_pill)
        box = QVBoxLayout(self)
        box.setContentsMargins(24, 20, 24, 20)
        box.setSpacing(16)
        box.addWidget(self.label)
        box.addLayout(row)

    def show_on_top(self) -> None:
        self.show()
        self.raise_()
        ring()


def ring() -> None:
    """The warning sound twice: once alone is easily missed over the game."""
    sound = next((path for path in SOUNDS if path.exists()), None)
    player = shutil.which("paplay")
    if sound is None or player is None:
        QApplication.beep()
        return
    try:
        subprocess.Popen(["sh", "-c", '"$0" "$1"; sleep 0.4; "$0" "$1"', player, str(sound)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        QApplication.beep()
