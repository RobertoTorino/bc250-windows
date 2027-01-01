# SPDX-License-Identifier: GPL-3.0-or-later
"""The question of the Restart button, with Yes, No and Cancel (owner, 20-12-2026)."""

from __future__ import annotations

import os

from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout, QWidget

from bc250_core.full import popups
from bc250_core.platform import start_program

CANCEL, NO, YES = QDialog.DialogCode.Rejected.value, 2, 3       # Escape and B give Cancel
FACTS = ("Yes restarts Windows now, and open programs close.\nNo closes this app, so you can restart later.\n"
         "Cancel goes back to the app.")


class Question(QDialog):
    """exec() gives YES, NO or CANCEL. Cancel has the focus, so a press too many changes nothing."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Restart Windows now?")
        text, buttons = QLabel(FACTS), QDialogButtonBox()
        text.setWordWrap(True)
        self.buttons = {}
        for answer, word in ((YES, "Yes"), (NO, "No"), (CANCEL, "Cancel")):
            button = buttons.addButton(word, QDialogButtonBox.ButtonRole.ActionRole)
            button.setAutoDefault(False)
            button.clicked.connect(lambda _checked=False, answer=answer: self.done(answer))
            self.buttons[answer] = button
        layout = QVBoxLayout(self)
        layout.addWidget(text)
        layout.addWidget(buttons)
        self.buttons[CANCEL].setDefault(True)
        self.buttons[CANCEL].setFocus()


def ask(window: QWidget) -> int:
    return popups.ask(Question(window))


def restart_windows() -> None:
    """Not forced: a program with unsaved work can still ask."""
    start_program([os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "shutdown.exe"), "/r", "/t", "0"])
