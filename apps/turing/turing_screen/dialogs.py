# SPDX-License-Identifier: GPL-3.0-or-later
"""What opens over the window to type in: the text at the top of the screen, and the search for the weather's place."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QGridLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from bc250_core import presses
from bc250_core.full import popups

from .weather import Place

TITLE_CHARS = 24


class TextDialog(QDialog):
    """The text at the top. *tried* gets what is typed at every key, for the window's picture."""

    def __init__(self, text: str, tried: Callable[[str], None], parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Text at the top")
        self.line = QLineEdit(text)
        self.line.setMaxLength(TITLE_CHARS)
        self.line.setPlaceholderText("Empty shows only the time")
        self.line.textChanged.connect(tried)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.line)
        layout.addWidget(buttons)
        self.line.setFocus()


class PlaceDialog(QDialog):
    """A city or town to search for. The places found open as a menu; the chosen one is in *place*."""

    def __init__(self, search: Callable[[str], bool], parent: QWidget | None = None):
        """*search* starts looking for a name and says whether it did; show() gets what it found."""
        super().__init__(parent)
        self.setWindowTitle("Place for the weather")
        self.search = search
        self.place: Place | None = None
        self.line = QLineEdit()
        self.line.setPlaceholderText("City or town")
        self.search_button = QPushButton("Search")
        self.search_button.setDefault(True)             # Enter in the line searches
        self.search_button.clicked.connect(lambda: self.start())
        self.status = QLabel("Open-Meteo gets the name you search for.")
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(popups.px(84))     # two lines, so the dialog keeps its size
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setAutoDefault(False)
        row = QGridLayout()
        row.addWidget(self.line, 0, 0)
        row.addWidget(self.search_button, 0, 1)
        layout = QVBoxLayout(self)
        layout.addLayout(row)
        layout.addWidget(self.status)
        layout.addWidget(buttons)
        self.line.setFocus()

    def start(self) -> None:
        name = self.line.text().strip()
        if name and self.search(name):
            self.search_button.setEnabled(False)
            self.status.setText(f"Looking for {name}…")

    def failed(self, text: str) -> None:
        self.search_button.setEnabled(True)
        self.status.setText(text)

    def found(self, places: Sequence[Place]) -> popups.Menu | None:
        self.search_button.setEnabled(True)
        if not places:
            self.status.setText("Nothing found by that name.")
            return None
        self.status.setText(f"{len(places)} found. Choose one." if len(places) > 1 else "One found. Choose it.")
        menu = popups.Menu(self, symbols=False)
        presses.named(menu, "a place")                  # where somebody lives is not for the log
        for place in places:
            menu.add(None, place.label, lambda place=place: self.choose(place))
        menu.open_under(self.search_button)
        return menu

    def choose(self, place: Place) -> None:
        self.place = place
        self.accept()
