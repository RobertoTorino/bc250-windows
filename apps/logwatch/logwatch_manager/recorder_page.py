# SPDX-License-Identifier: GPL-3.0-or-later
"""The page Recorder (it was Nexus Flight Recorder for Windows until 31-12-2026): what the board did in the last minutes,
around a time you choose, or up to a fault. Each value stands with its last, its lowest and its highest."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QTableWidgetItem,
                             QVBoxLayout, QWidget)

from bc250_core.full import design, popups
from bc250_core.full.pages import Table, ValueBox, rows
from bc250_core.theme import ORANGE

from . import minutes, store
from .parts import Mask

NONE = "—"
LAST, AROUND, BEFORE = range(3)


def moment(text: str) -> str:
    """2026-12-30 00:45:41 as 30-12 00:45:41."""
    return f"{text[8:10]}-{text[5:7]} {text[11:]}" if text else NONE


class TimeDialog(QDialog):
    """A day, an hour and a minute, each a list that a controller can go through."""

    def __init__(self, days: Sequence[str], at: datetime, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Which time do you want to see?")
        text = QLabel(f"The page shows the {minutes.MINUTES} minutes around that time.")
        self.day, self.hour, self.minute = QComboBox(), QComboBox(), QComboBox()
        for day in days:
            self.day.addItem(f"{day[8:10]}-{day[5:7]}-{day[:4]}", day)
        self.day.setCurrentIndex(max(0, self.day.findData(f"{at:%Y-%m-%d}")))
        for box, count, chosen in ((self.hour, 24, at.hour), (self.minute, 60, at.minute)):
            box.addItems([f"{number:02d}" for number in range(count)])
            box.setCurrentIndex(chosen)
        row = QHBoxLayout()
        for name, box in (("Day", self.day), ("Hour", self.hour), ("Minute", self.minute)):
            box.setAccessibleName(name)
            row.addWidget(QLabel(name))
            row.addWidget(box, 2 if box is self.day else 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        buttons.addButton("Show", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(text)
        layout.addLayout(row)
        layout.addWidget(buttons)
        self.day.setFocus()

    def chosen(self) -> datetime:
        return datetime.strptime(self.day.currentData(), "%Y-%m-%d").replace(hour=self.hour.currentIndex(),
                                                                             minute=self.minute.currentIndex())


class RecorderPage(QWidget):
    def __init__(self, folder: Callable[[], Path], mask: Mask, now: Callable[[], datetime] = datetime.now) -> None:
        super().__init__()
        self.folder, self.mask, self.now = folder, mask, now
        self.kind, self.when = LAST, now()
        self.since_box, self.until_box, self.busiest_box = (ValueBox(name) for name in ("From", "Until", "Busiest program"))
        self.tables: list[Table] = []
        for name, values in minutes.GROUPS:
            table = Table((name, "Last", "Lowest", "Highest"), 0)
            table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)      # to read only
            table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            table.setRowCount(len(values))
            for y, (_column, what, _unit) in enumerate(values):
                for x, text in enumerate((what, NONE, NONE, NONE)):
                    item = QTableWidgetItem(text)
                    if x:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                        table.horizontalHeaderItem(x).setTextAlignment(Qt.AlignmentFlag.AlignRight
                                                                       | Qt.AlignmentFlag.AlignVCenter)
                    table.setItem(y, x, item)
            self.tables.append(table)
        beside = QWidget()
        self.side = QHBoxLayout(beside)
        self.side.setContentsMargins(0, 0, 0, 0)
        for table in self.tables:
            self.side.addWidget(table, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.whole = rows([self.since_box, self.until_box, self.busiest_box], rest=beside)
        layout.addWidget(self.whole)

    def rescale(self, px: Callable[[int], int]) -> None:
        """The tables stand under the boxes: a box is drawn 3 px within its edges."""
        self.whole.layout().setSpacing(px(design.GAP))
        self.side.setContentsMargins(3, 0, 3, 0)
        self.side.setSpacing(px(design.GAP) + 6)

    def refresh(self) -> None:
        folder = self.folder()
        if self.kind == LAST:
            self.show_window(minutes.latest(folder, self.now()))
        elif self.kind == AROUND:
            self.show_window(minutes.around(folder, self.when))
        else:
            self.show_window(minutes.before(folder, self.when))

    def show_window(self, shown: minutes.Window) -> None:
        self.since_box.set_value(moment(shown.since))
        self.until_box.set_value(moment(shown.until), "", ORANGE if self.kind == BEFORE else None)
        busiest = ", ".join(f"{self.mask(name)} {share}%" for name, share in shown.busiest[:1])
        self.busiest_box.set_value(busiest or NONE, "\n".join(f"{self.mask(name)}: {share}% of the time"
                                                              for name, share in shown.busiest[:8]))
        for table, (_name, values) in zip(self.tables, minutes.GROUPS):
            for y, (column, _what, _unit) in enumerate(values):
                found = shown.stats.get(column, minutes.Stat())
                for x, text in enumerate((found.last, found.lowest, found.highest), 1):
                    if table.item(y, x).text() != (text or NONE):
                        table.item(y, x).setText(text or NONE)

    # --- Which minutes ------------------------------------------------------------------------------------------

    def choose(self, button: QWidget) -> popups.Menu:
        """The last minutes, a time, or one of the faults the service found."""
        folder = self.folder()
        days = minutes.counted(folder)
        menu = popups.Menu(self.window(), symbols=False)
        menu.add(None, "The last minutes", lambda: self.go(LAST, self.now()), on=self.kind == LAST)
        if days:
            menu.add(None, "Around a time", lambda: self.ask_time(days), on=self.kind == AROUND)
            for fault in minutes.faults(store.findings(folder), days[-1]):
                when = datetime.fromtimestamp(fault.time)
                menu.add(None, f"{when:%d-%m %H:%M}  {self.mask(fault.text)}",
                         lambda when=when: self.go(BEFORE, when), on=self.kind == BEFORE and self.when == when)
        menu.open_under(button)
        return menu

    def ask_time(self, days: Sequence[str]) -> None:
        dialog = TimeDialog(days, self.when, self.window())
        if popups.ask(dialog) == QDialog.DialogCode.Accepted:
            self.go(AROUND, dialog.chosen())

    def go(self, kind: int, when: datetime) -> None:
        self.kind, self.when = kind, when
        self.refresh()
