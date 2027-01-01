# SPDX-License-Identifier: AGPL-3.0-or-later
"""History…: the games played through the app and the time played (history.py), the newest first, with the total
and a button that clears it all."""

from __future__ import annotations

import datetime
from collections.abc import Callable

from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QPushButton, QTableWidgetItem, QVBoxLayout,
                             QWidget)

from bc250_core.full import popups
from bc250_core.full.pages import Table

from .history import HistoryStore, duration, newest_first

COLUMNS = ["Game", "Console", "Time played", "Last played"]


class HistoryDialog(QDialog):
    def __init__(self, store: HistoryStore, parent: QWidget | None = None,
                 confirm: Callable[..., bool] = popups.confirm):
        super().__init__(parent)
        self.store, self.confirm = store, confirm
        self.setWindowTitle("History")
        self.table = Table(COLUMNS, wide=0)
        self.table.set_scale(popups.px(1000) / 1000)
        self.table.setMinimumSize(popups.px(1200), popups.px(360))
        self.total = QLabel()
        note = QLabel("Time counts while a console streams to this board, also from its Steam entry. Play on the "
                      "console itself does not count. The history stays on this board, in "
                      "history.json in the app's own folder.")
        note.setWordWrap(True)
        self.clear_button = QPushButton("Clear history")
        self.clear_button.setToolTip("Forget every game and its time")
        self.clear_button.clicked.connect(self.clear)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.addButton(self.clear_button, QDialogButtonBox.ButtonRole.ResetRole)
        buttons.rejected.connect(self.reject)
        lay = QVBoxLayout(self)
        lay.addWidget(self.table, 1)
        lay.addWidget(self.total)
        lay.addWidget(note)
        lay.addWidget(buttons)
        self.refresh()

    def refresh(self) -> None:
        games = newest_first(self.store.load())
        self.table.setRowCount(len(games))
        for row, game in enumerate(games):
            title = QTableWidgetItem(game.title)
            if game.name and game.title_id:
                title.setToolTip(f"Title ID {game.title_id}")
            cells = [title, QTableWidgetItem(game.console_name), QTableWidgetItem(duration(game.seconds)),
                     QTableWidgetItem(_when(game.last_played))]
            for column, cell in enumerate(cells):
                self.table.setItem(row, column, cell)
        total = sum(game.seconds for game in games)
        self.total.setText(f"{len(games)} game{'s' if len(games) != 1 else ''}, {duration(total)} in all."
                           if games else "No games played through the app yet.")
        self.clear_button.setEnabled(bool(games))

    def clear(self) -> None:
        if not self.confirm(self, "Clear the history?", "The app forgets every game and its time.", "Clear"):
            return
        self.store.clear()
        self.refresh()


def _when(text: str) -> str:
    try:
        return f"{datetime.datetime.fromisoformat(text):%d-%m-%Y %H:%M}"
    except ValueError:
        return text
