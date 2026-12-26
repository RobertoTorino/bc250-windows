# SPDX-License-Identifier: GPL-3.0-or-later
"""The Scores page: the best score, the ten best rounds and the trophies, from the score store."""

from __future__ import annotations

from datetime import datetime

from PyQt6.QtWidgets import QGridLayout, QTableWidgetItem, QVBoxLayout, QWidget

from bc250_core.full.pages import Table

from .parts import Value
from .quiz import category_name
from .scores import ScoreStore


def when(value: str) -> str:
    try:
        return datetime.fromisoformat(value).strftime("%d-%m-%Y %H:%M")
    except ValueError:
        return value


def fill(table: Table, lines: list[tuple[str, ...]]) -> None:
    table.setRowCount(0)
    table.setRowCount(len(lines))
    for y, line in enumerate(lines):
        for x, text in enumerate(line):
            table.setItem(y, x, QTableWidgetItem(text))


class ScoresPage(QWidget):
    def __init__(self, store: ScoreStore) -> None:
        super().__init__()
        self.store = store
        self.best_value, self.rounds_value, self.trophies_value = (
            Value(caption) for caption in ("Best score", "Rounds played", "Trophies"))
        self.scores_table = Table(("Score", "Category", "Round", "Date"), wide=1)
        self.trophies_table = Table(("Trophy", "Category", "Date"), wide=1)
        values, tables = QGridLayout(), QGridLayout()
        for x, value in enumerate((self.best_value, self.rounds_value, self.trophies_value)):
            values.addWidget(value, 0, x)
            values.setColumnStretch(x, 1)
        for x, table in enumerate((self.scores_table, self.trophies_table)):
            table.setMinimumHeight(1)
            tables.addWidget(table, 0, x)
            tables.setColumnStretch(x, 1)
        whole = QVBoxLayout(self)
        whole.addLayout(values)
        whole.addLayout(tables, 1)
        self.refresh()

    @property
    def empty(self) -> bool:
        return not self.store.scores and not self.store.trophies

    def refresh(self) -> None:
        store = self.store
        store.load()
        self.best_value.set_value(str(store.best()))
        self.rounds_value.set_value(str(len(store.scores)))
        self.trophies_value.set_value(str(len(store.trophies)))
        fill(self.scores_table, [(str(score.score), category_name(score.category), str(score.round), when(score.when))
                                 for score in store.top()])
        fill(self.trophies_table, [(f"★ {trophy.kind}", category_name(trophy.category), when(trophy.when))
                                   for trophy in reversed(store.trophies)])
        if store.scores:
            self.scores_table.setCurrentCell(0, 0)
