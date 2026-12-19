# SPDX-License-Identifier: GPL-3.0-or-later
"""The Run tab: the board as a series found it at the start and finds it now, and the series' runs (owner, 17-12-2026).
Start and Stop are the tab's pills in the header."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from bc250_core.theme import RED
from bc250_core.widgets import InfoButton

from . import board, measures, runner
from .charts import heading

RUNS = ("Run", "State", "Average", *measures.COLUMNS, "Note")
NOTE = len(RUNS) - 1
BOARD = ("Cores", "CUs", "GPU clock limit", "Memory split", "CPU clock limit", "Windows", "GPU driver", "Update waiting")
CHANGED = QColor(RED)                   # core's orange: there is no red (owner, 05-12-2026)


def _table(columns: tuple[str, ...], rows: int) -> QTableWidget:
    table = QTableWidget(rows, len(columns))
    table.setHorizontalHeaderLabels(columns)
    table.verticalHeader().hide()
    table.setShowGrid(False)
    table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
    table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    table.horizontalHeader().setStretchLastSection(True)
    return table


class RunPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)       # in line with the header
        self.board_info = InfoButton("Read before every run. A run starts only on the board the series started on. "
                                     "Windows shows neither the CUs nor the GPU's clock limit.", "The board check")
        layout.addWidget(heading("Board", self.board_info)[0])
        self.board = _table(("Setting", "Now", "At the start"), len(BOARD))
        for row, name in enumerate(BOARD):
            self.board.setItem(row, 0, QTableWidgetItem(name))
        layout.addWidget(self.board, 1)
        self.runs_info = InfoButton("", "Which runs count")
        layout.addWidget(heading("Runs", self.runs_info)[0])
        self.runs = _table(RUNS, runner.RUNS)
        layout.addWidget(self.runs, 1)
        self.show_game("")
        self.reset()

    def show_game(self, title: str) -> None:
        self.runs_info.set_text(
            (f"{title}'s own benchmark, {runner.RUNS} times. " if title else
             "A game's own benchmark, 5 times. Only a game the app knows can run. ") +
            "The first run builds the shaders and does not count. The agreed settings are written first, and a run "
            "with other settings stops the series. A run that hangs ends the game. Resume goes on with the runs that "
            "are left, after a new warm-up, also after a restart of the board. Keep your hands off the keys while it "
            "runs. Windows has no source for the GPU's power, clock and temperature yet.")

    def reset(self, saved: dict | None = None) -> None:
        """A new series' rows; with *saved*, the rows of a series to resume and its board."""
        rows = (saved or {}).get("runs", [])
        self.runs.setRowCount(0)
        for row, run in enumerate(rows):
            self.show_run(row, run["state"], run["average"], run["note"])
            if run.get("gpu"):
                self.show_measured(row, run["gpu"])
        if not rows:
            for row in range(runner.RUNS):
                self.show_run(row, "Waiting", "—", "")
        for row in range(len(BOARD)):
            for column in (1, 2):
                self.board.setItem(row, column, QTableWidgetItem(board.NONE))
        if saved and saved.get("board"):
            self.show_board(saved["board"], {})

    def show_board(self, start: dict[str, str], now: dict[str, str]) -> None:
        for row, name in enumerate(BOARD):
            now_item = QTableWidgetItem(now.get(name, board.NONE))
            if now.get(name) != start.get(name):
                now_item.setForeground(CHANGED)
            self.board.setItem(row, 1, now_item)
            self.board.setItem(row, 2, QTableWidgetItem(start.get(name, board.NONE)))

    def show_run(self, run: int, state: str, average: str, note: str) -> None:
        if note == "" and run < runner.WARM_UP and state in ("Waiting", "Running"):
            note = "Warm-up, does not count"
        if run >= self.runs.rowCount():
            self.runs.setRowCount(run + 1)
        for column, text in ((0, str(run + 1)), (1, state), (2, average), (NOTE, note)):
            self.runs.setItem(run, column, QTableWidgetItem(text))
        for column in range(3, NOTE):
            if self.runs.item(run, column) is None:
                self.runs.setItem(run, column, QTableWidgetItem(board.NONE))

    def show_measured(self, run: int, values: dict[str, str]) -> None:
        for column, name in enumerate(measures.COLUMNS, 3):
            self.runs.setItem(run, column, QTableWidgetItem(values.get(name, board.NONE)))
