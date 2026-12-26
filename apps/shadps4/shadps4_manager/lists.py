# SPDX-License-Identifier: GPL-3.0-or-later
"""The window's tables: the rows of a list, which keep the chosen one while the list changes under them."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PyQt6.QtCore import QItemSelectionModel
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QTableWidgetItem

from bc250_core.full.pages import StateButton, Table
from bc250_core.text import plain_tooltip

Line = tuple[Sequence[tuple[str, str | None]], str]     # a row: the text and the color of each cell, and its tooltip


class ListTable(Table):
    """*keys* are what the rows stand for. The first column takes the width that is left."""

    def __init__(self, columns: Sequence[str], several: bool = False) -> None:
        super().__init__(columns, wide=0, several=several)
        self.setMinimumHeight(1)                        # it gives way first in a low window
        self.keys: list[str] = []
        self.lines: list[Line] = []

    def chosen_keys(self) -> list[str]:
        rows = sorted({index.row() for index in self.selectionModel().selectedRows()})
        return [self.keys[row] for row in rows if row < len(self.keys)]

    def chosen_key(self) -> str | None:
        return next(iter(self.chosen_keys()), None)

    def choose(self, key: str) -> None:
        if key in self.keys:
            self.selectRow(self.keys.index(key))

    def show_lines(self, keys: Sequence[str], lines: Sequence[Line]) -> bool:
        """Whether something changed: nothing is painted while the rows are the same. A chosen row that is gone gives
        its place to the next one."""
        if list(keys) == self.keys and list(lines) == self.lines:
            return False
        chosen, row = self.chosen_keys(), max(self.currentRow(), 0)
        self.blockSignals(True)
        self.keys, self.lines = list(keys), list(lines)
        self.setRowCount(len(lines))
        for y, (cells, tooltip) in enumerate(self.lines):
            for x, (text, color) in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setToolTip(plain_tooltip(tooltip) if tooltip else "")
                if color:
                    item.setForeground(QColor(color))
                self.setItem(y, x, item)
        self.clearSelection()
        rows = [self.keys.index(key) for key in chosen if key in self.keys]
        rows = rows or ([min(row, len(self.keys) - 1)] if self.keys else [])
        flags = QItemSelectionModel.SelectionFlag
        for y in reversed(rows):                        # the first one last: it is the current row
            self.selectionModel().setCurrentIndex(self.model().index(y, 0), flags.Select | flags.Rows)
        self.blockSignals(False)
        return True


def button(word: str, caption: str, action: Callable[[], object], tooltip: str = "") -> StateButton:
    made = StateButton(word, caption, tooltip)
    made.clicked.connect(lambda: action())
    return made


def show(button: StateButton, word: str, caption: str, color: str | None = None) -> None:
    """Only what changed is painted again."""
    if button.text() != word:
        button.setText(word)
        button.setAccessibleName(f"{word}, {caption}")
        button.update()
    button.show_state(caption, color)


def enable(button: StateButton, reason: str = "", tooltip: str = "") -> None:
    """Muted while there is a *reason* against it, which its tooltip then gives."""
    button.setEnabled(not reason)
    button.setToolTip(reason or tooltip)
