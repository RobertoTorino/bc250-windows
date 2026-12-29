# SPDX-License-Identifier: GPL-3.0-or-later
"""The pages Previous and Runs (owner, 21-12-2026): every series of the chosen game, with the chosen one as the Benchmark
page showed it, and every run that counts. A click on a column sorts on it."""

from __future__ import annotations

import datetime
import re
import statistics
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import (QAbstractItemView, QHeaderView, QSizePolicy, QTableWidget, QTableWidgetItem, QVBoxLayout,
                             QWidget)

from bc250_core.platform import private
from bc250_core.widgets import InfoButton

from . import board, frames, history
from .charts import COLORS, heading
from .run_page import RunPage, short

SERIES = ("Recorded", "System", "Runs that count", "Average", "1% low", "GPU limit", "Kernel or build", "Driver")
MEASURED = ("GPU clock", "GPU temp", "Chip power", "RAM", "Swap")
RUNS = ("Recorded", "System", "Run", "Average", "1% low", "0.1% low", *MEASURED, "Kernel or build", "Driver")
VERSIONS = ("Kernel or build", "Driver")
TABLE_HIGH = 170                        # px at full size, the least of the series' table
_ROW = Qt.ItemDataRole.UserRole


@dataclass
class Shown:
    """A run of the table: its log, its frame rates, and the series it is of with its number there."""
    path: Path
    system: str
    recorded: float
    stats: frames.Stats
    values: dict[str, str]
    number: int | None = None
    kernel: str = board.NONE
    driver: str = board.NONE


def when(stamp: float) -> str:
    return f"{datetime.datetime.fromtimestamp(stamp):%d-%m-%Y %H:%M}" if stamp else board.NONE


def order(name: str, text: str) -> object | None:
    """What a column sorts its text by: a version by its numbers, any other value by its number. None for a dash."""
    if text == board.NONE:
        return None
    if name in VERSIONS:
        return [int(number) for number in re.findall(r"\d+", text)]
    found = re.match(r"-?\d+(\.\d+)?", text)
    return float(found[0]) if found else text


class Cell(QTableWidgetItem):
    def __init__(self, text: str, value: object | None) -> None:
        super().__init__(text)
        self.value = value

    def __lt__(self, other) -> bool:
        """A dash stays under the values, whichever way the column goes."""
        if self.value is None or other.value is None:
            down = self.tableWidget().horizontalHeader().sortIndicatorOrder() == Qt.SortOrder.DescendingOrder
            return (self.value is None and other.value is not None) if down else \
                (self.value is not None and other.value is None)
        return self.value < other.value


class Table(QTableWidget):
    """Rows of texts that a click on a column sorts, the newest first until then."""

    def __init__(self, columns: tuple[str, ...]) -> None:
        super().__init__(0, len(columns))
        self.columns = columns
        self.setHorizontalHeaderLabels(columns)
        self.verticalHeader().hide()
        self.setShowGrid(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.horizontalHeader().setStretchLastSection(True)
        self.horizontalHeader().setHighlightSections(False)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.horizontalHeader().setSortIndicator(0, Qt.SortOrder.DescendingOrder)
        self.setSortingEnabled(True)

    def fill(self, rows: list[tuple[float, dict[str, str], str]]) -> None:
        """Each row: when it was recorded, its texts by column, and its tooltip."""
        self.setSortingEnabled(False)
        self.clearSelection()
        self.setRowCount(len(rows))
        for number, (recorded, texts, tip) in enumerate(rows):
            for column, name in enumerate(self.columns):
                full = texts.get(name, board.NONE)
                text = short(name, full) if name == "Kernel or build" else full
                cell = Cell(text, recorded if name == "Recorded" else order(name, full))
                cell.setToolTip(full if full != text else tip)
                if name == "System" and full in COLORS:
                    cell.setForeground(QBrush(QColor(COLORS[full])))
                cell.setData(_ROW, number)
                self.setItem(number, column, cell)
        self.setSortingEnabled(True)

    def chosen(self) -> int | None:
        """The number in fill()'s rows of the selected one."""
        rows = self.selectionModel().selectedRows()
        return self.item(rows[0].row(), 0).data(_ROW) if rows else None

    def choose(self, number: int) -> None:
        row = next((row for row in range(self.rowCount()) if self.item(row, 0).data(_ROW) == number), None)
        if row is not None:
            self.selectRow(row)

    def texts(self, name: str) -> list[str]:
        return [self.item(row, self.columns.index(name)).text() for row in range(self.rowCount())]


class PreviousPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.series: list[history.Series] = []
        self.current = ""                           # the chosen series' ID
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(0, 0, 0, 0)
        self.heading = heading("Previous series", InfoButton(
            "Every series of the chosen game. Choose one to see its runs and its board below. A click on a column sorts on "
            "it.<br>The average and the 1% low are the averages of the runs that count.<br>A dash means that the app did not "
            "save the value. A series from before the app saved them is put together from the times of its runs.",
            "What the table shows"))[0]
        self.table = Table(SERIES)
        self.table.itemSelectionChanged.connect(self.show_series)
        self.cards = RunPage()
        self.cards.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)     # the room is the table's
        self.cards.runs_info.set_text("The chosen series, as <b>Benchmark</b> showed it, with the board at its start.")
        self.layout_.addWidget(self.heading)
        self.layout_.addWidget(self.table, 1)
        self.layout_.addWidget(self.cards)

    def rescale(self, px) -> None:
        self.table.setMinimumHeight(px(TABLE_HIGH))
        self.cards.rescale(px)

    def show_all(self, series: list[history.Series], logs: dict[str, frames.Stats]) -> None:
        """*logs*: the frame rates of the logs that are there and checked, by name, so the averages are Compare's."""
        self.series = series
        rows = []
        for found in series:
            runs = [logs[run["file"]] for run in found.runs if run["counts"] and run["file"] in logs]
            rows.append((found.started, {
                "Recorded": when(found.started), "System": found.system,
                "Runs that count": f"{len(runs)} of {found.whole()}",
                "Average": f"{statistics.fmean(run.avg for run in runs):.1f}" if runs else board.NONE,
                "1% low": f"{statistics.fmean(run.low1 for run in runs):.1f}" if runs else board.NONE,
                "GPU limit": found.board.get("GPU clock limit", board.NONE),
                "Kernel or build": history.kernel(found.board), "Driver": history.driver(found.board)}, found.outcome))
        self.table.blockSignals(True)
        self.table.fill(rows)
        keep = next((n for n, found in enumerate(series) if found.id == self.current), None)
        newest = max(range(len(series)), key=lambda n: series[n].started, default=None)
        if (number := newest if keep is None else keep) is not None:
            self.table.choose(number)
        self.table.blockSignals(False)
        self.show_series()

    def show_series(self) -> None:
        number = self.table.chosen()
        found = self.series[number] if number is not None else None
        self.current = found.id if found else ""
        self.cards.set_system(found.system if found else frames.WINDOWS)
        self.cards.reset({"runs": found.runs, "board": found.board} if found else None, 0 if found else history.COUNTED)


class RunsPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.heading = heading("Every run that counts", InfoButton(
            "The checked logs of the chosen game, of both systems. A click on a column sorts on it, and a second click turns "
            "the order around.<br>The board's values are the means over the run. A dash means that the app did not save the "
            "value.", "What the table shows"))[0]
        self.table = Table(RUNS)
        layout.addWidget(self.heading)
        layout.addWidget(self.table, 1)

    def show_runs(self, runs: list[Shown]) -> None:
        self.table.fill([(run.recorded, {
            "Recorded": when(run.recorded), "System": run.system,
            "Run": str(run.number) if run.number else board.NONE, "Average": f"{run.stats.avg:.1f}",
            "1% low": f"{run.stats.low1:.1f}", "0.1% low": f"{run.stats.low01:.1f}",
            **{name: run.values.get(name, board.NONE) for name in MEASURED},
            "Kernel or build": run.kernel, "Driver": run.driver}, private(run.path)) for run in runs])
