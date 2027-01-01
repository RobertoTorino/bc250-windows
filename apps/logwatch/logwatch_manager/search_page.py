# SPDX-License-Identifier: GPL-3.0-or-later
"""The Search page: the field, two rows of filters, and the lines that match. It shows nothing until something is
searched."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QDateTime, QPoint, pyqtSignal
from PyQt6.QtWidgets import QDateTimeEdit, QDialog, QDialogButtonBox, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from bc250_core import applog
from bc250_core.full import design, glyphs, popups
from bc250_core.full.view import PageButton

from . import ignored, store
from .parts import Field, Lines, Mask, one_line, stamp
from .records import LEVELS, SOURCES, Record

HOUR, DAY = 3600, 86400
PERIODS = (("Last hour", HOUR), ("24 hours", DAY), ("7 days", 7 * DAY), ("4 weeks", 28 * DAY))
OWN_PERIOD = "From and to"
CASES = ((store.OFF, "Case: Off"), (store.UPPER, "Case: ABC"), (store.LOWER, "Case: abc"))
SHOWN_SOURCES = ("driver", "sbl", "system", "apps", "games")
AROUND = 60                             # s before and after a line
MOST = 500                              # lines in the table: the number found counts all of them
MOST_SAME = 10000                       # and of one line, for all its times
TIMES, LINE = 3, 4                      # columns


def spaced(number: int) -> str:
    return f"{number:,}".replace(",", " ")


class PeriodDialog(QDialog):
    """From and to, each with a date and a time."""

    def __init__(self, parent: QWidget, since: float, until: float) -> None:
        super().__init__(parent)
        self.setWindowTitle(OWN_PERIOD)
        grid, layout = QGridLayout(), QVBoxLayout(self)
        self.edits = []
        for row, (word, moment) in enumerate((("From", since), ("To", until))):
            edit = QDateTimeEdit(QDateTime.fromSecsSinceEpoch(int(moment)))
            edit.setDisplayFormat("dd-MM-yyyy HH:mm")
            grid.addWidget(QLabel(word), row, 0)
            grid.addWidget(edit, row, 1)
            self.edits.append(edit)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addLayout(grid)
        layout.addWidget(buttons)

    def period(self) -> tuple[float, float]:
        first, last = (edit.dateTime().toSecsSinceEpoch() // 60 * 60.0 for edit in self.edits)
        return min(first, last), max(first, last) + 59


class SearchPage(QWidget):
    moved = pyqtSignal(str)
    said = pyqtSignal(str)              # the line at the bottom
    ignore = pyqtSignal(object, str)    # a line, and why; "": record it again

    def __init__(self, folder: Callable[[], Path], mask: Mask, log: logging.Logger,
                 is_ignored: Callable[[Record], bool]) -> None:
        super().__init__()
        self.folder, self.mask, self.log, self.is_ignored = folder, mask, log, is_ignored
        self.sources, self.levels = set(SHOWN_SOURCES), set(range(len(LEVELS)))
        self.name, self.case, self.masked = "", 0, True
        self.group = True               # a line that came more than once stands there once
        self.length, self.own = 7 * DAY, (0.0, 0.0)
        self.asked = self.around = None
        self.records: list[Record] = []
        self.groups: list[store.Group] = []         # beside the records while the table shows them grouped
        self.field = Field()
        self.field.asked.connect(self.search)
        self.all = PageButton("All")
        self.source_buttons = {key: PageButton(SOURCES[key]) for key in SHOWN_SOURCES}
        self.period_button = PageButton("7 days")
        self.level_buttons = {level: PageButton(LEVELS[level]) for level in reversed(range(len(LEVELS)))}
        self.name_button, self.case_button = PageButton("All names"), PageButton(CASES[0][1])
        self.mask_button, self.group_button = PageButton("Masked"), PageButton("Grouped")
        self.all.clicked.connect(lambda: self.choose_source(None))
        for key, button in self.source_buttons.items():
            button.clicked.connect(lambda _checked=False, key=key: self.choose_source(key))
        for level, button in self.level_buttons.items():
            button.clicked.connect(lambda _checked=False, level=level: self.choose_level(level))
        self.period_button.clicked.connect(lambda: self.open_periods())
        self.name_button.clicked.connect(lambda: self.open_names())
        self.case_button.clicked.connect(lambda: self.next_case())
        self.mask_button.clicked.connect(lambda: self.set_masked(not self.masked))
        self.group_button.clicked.connect(lambda: self.set_group(not self.group))
        self.table = Lines(("Date/Time", "Level", "Source", "Times", "Line"), LINE)
        self.table.setColumnHidden(TIMES, True)
        self.table.chosen.connect(self.open_line)
        self.table.currentCellChanged.connect(lambda row, *_: self.tell_times(row))
        self.rows = [self._row([self.all, *self.source_buttons.values()], [self.period_button]),
                     self._row(list(self.level_buttons.values()), 
                               [self.group_button, self.name_button, self.case_button, self.mask_button])]
        layout = QVBoxLayout(self)
        layout.addWidget(self.field)
        for row in self.rows:
            layout.addLayout(row)
        layout.addWidget(self.table, 1)
        for widget in (self.field, *self.pills()):
            widget.moved.connect(self.moved)
        self.show_filters()

    def _row(self, left: list[PageButton], right: list[PageButton]) -> QHBoxLayout:
        row = QHBoxLayout()
        for button in left:
            row.addWidget(button)
        row.addStretch(1)
        for button in right:
            row.addWidget(button)
        return row

    def pills(self) -> list[PageButton]:
        return self.findChildren(PageButton)

    def set_scale(self, scale: float) -> None:
        self.field.set_scale(scale)
        for button in self.pills():
            button.set_scale(scale)
        for row in self.rows:
            row.setSpacing(round(12 * scale))
        self.layout().setSpacing(round(design.ROW_GAP * scale))

    # --- The filters --------------------------------------------------------------------------------------------

    def show_filters(self) -> None:
        whole = len(self.sources) == len(SHOWN_SOURCES)
        self.all.set_lit(whole)
        for key, button in self.source_buttons.items():
            button.set_lit(not whole and key in self.sources)
        for level, button in self.level_buttons.items():
            button.set_lit(level in self.levels)
        self.name_button.setText(self.name or "All names")
        self.name_button.set_lit(bool(self.name))
        self.case_button.setText(CASES[self.case][1])
        self.case_button.set_lit(self.case > 0)
        self.mask_button.setText("Masked" if self.masked else "Unmasked")
        self.mask_button.set_lit(self.masked)
        self.group_button.set_lit(self.group)
        self.period_button.setText(next((word for word, length in PERIODS if length == self.length), OWN_PERIOD))
        self.period_button.set_lit(True)
        for button in (self.name_button, self.period_button, self.mask_button, self.case_button):
            button.setAccessibleName(button.text())
            button.update()

    def again(self) -> None:
        """A filter changed: the search that was done, with it."""
        self.show_filters()
        if self.asked is not None:
            self.search()

    def choose_source(self, key: str | None) -> None:
        """All, or one by one: the first one chosen leaves the others out."""
        everything = set(SHOWN_SOURCES)
        if key is None:
            self.sources = everything
        elif self.sources == everything:
            self.sources = {key}
        else:
            self.sources = (self.sources ^ {key}) or everything
        self.again()

    def choose_level(self, level: int) -> None:
        self.levels = (self.levels ^ {level}) or set(range(len(LEVELS)))
        self.again()

    def next_case(self) -> None:
        self.case = (self.case + 1) % len(CASES)
        self.again()

    def set_masked(self, on: bool) -> None:
        self.masked = on
        self.log.info("Search: %s.", "masked" if on else "unmasked", extra={"kind": applog.CHANGE})
        self.show_filters()
        self.show_lines()

    def set_group(self, on: bool) -> None:
        self.group = on
        self.again()

    def open_periods(self) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        for word, length in PERIODS:
            menu.add(None, word, lambda length=length: self.set_period(length), on=length == self.length)
        menu.add(None, OWN_PERIOD, self.ask_period, on=self.length == 0)
        menu.open_under(self.period_button)
        return menu

    def set_period(self, length: int) -> None:
        self.length = length
        self.again()

    def ask_period(self) -> None:
        since, until = self.period()
        dialog = PeriodDialog(self.window(), since, until or time.time())
        if popups.ask(dialog) == QDialog.DialogCode.Accepted:
            self.length, self.own = 0, dialog.period()
            self.again()

    def period(self) -> tuple[float, float]:
        """From and to; 0 for to is now."""
        return self.own if self.length == 0 else (time.time() - self.length, 0.0)

    def open_names(self) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        menu.setStyleSheet(menu.styleSheet() + "QMenu { menu-scrollable:1; }")
        menu.add(None, "All names", lambda: self.set_name(""), on=not self.name)
        for name in sorted(store.totals(self.folder()).names, key=str.lower):
            menu.add(None, name.replace("&", "&&"), lambda name=name: self.set_name(name), on=name == self.name)
        menu.open_under(self.name_button)
        return menu

    def set_name(self, name: str) -> None:
        self.name = name
        self.again()

    # --- The lines ----------------------------------------------------------------------------------------------

    def search(self) -> None:
        since, until = self.period()
        everything = self.sources == set(SHOWN_SOURCES)
        self.asked = store.Search(self.field.text().strip(), since, until, frozenset(self.levels),
                                  frozenset(SOURCES) if everything else frozenset(self.sources), self.name, CASES[self.case][0])
        self.around = None
        if self.group:
            grouped = store.grouped(self.folder(), self.asked, MOST)
            self.groups, self.records = grouped.groups, [group.record for group in grouped.groups]
            total, rows = grouped.total, grouped.different
            words = f"{spaced(total)} found" + (f", {spaced(rows)} different" if rows < total else "")
        else:
            found = store.search(self.folder(), self.asked, MOST)
            self.groups, self.records = [], found.lines
            total = rows = found.total
            words = f"{spaced(total)} found"
        self.field.show_found(words)
        self.log.info("Search: %s lines found.", total)                 # never what was searched: it can be private
        self.show_lines()
        self.said.emit("" if rows <= MOST else f"The table shows the newest {MOST} lines.")

    def tell_times(self, row: int) -> None:
        if 0 <= row < len(self.groups):
            group = self.groups[row]
            self.said.emit("" if group.times == 1 else f"{group.times} times, the first at {stamp(group.first)}. "
                           "Press A to see the available actions.")

    def open_line(self, row: int) -> popups.Menu | None:
        """What can be done with a line, under it."""
        if not 0 <= row < len(self.records):
            return None
        record, menu = self.records[row], popups.Menu(self)
        menu.add(glyphs.view, "Lines around it", lambda: self.show_around(record.time))
        if self.groups and (times := self.groups[row].times) > 1:
            menu.add(glyphs.log, f"All {times} times", lambda: self.show_same(record))
        if self.is_ignored(record):
            menu.add(glyphs.record, "Record it again", lambda: self.ignore.emit(record, ""))
        else:
            for why in ignored.WHY:
                menu.add(glyphs.close, f"Ignore: {why.lower()}", lambda why=why: self.ignore.emit(record, why))
        view, place = self.table.viewport(), self.table.visualRect(self.table.model().index(row, 0))
        menu.popup(view.mapToGlobal(QPoint(view.width() - menu.sizeHint().width(), place.bottom() + 1)))
        menu.setActiveAction(menu.actions()[0])
        return menu

    def show_same(self, record: Record) -> None:
        """Every time a line came, in the period that was searched."""
        since, until = (self.asked.since, self.asked.until) if self.asked else (0.0, 0.0)
        found = store.search(self.folder(), store.Search(since=since, until=until, same=ignored.same(record)), MOST_SAME)
        self.around, self.groups, self.records = record.time, [], found.lines
        self.field.show_found(f"{found.total:,} times".replace(",", " "))
        self.show_lines()
        self.said.emit("These are the times this line came in the period you searched. The refresh symbol goes back to your search.")

    def show_around(self, moment: float) -> None:
        """Every source around a moment."""
        found = store.search(self.folder(), store.Search(since=moment - AROUND, until=moment + AROUND), MOST * 4)
        self.around, self.groups, self.records = moment, [], found.lines
        self.field.show_found(f"{found.total:,} line{'' if found.total == 1 else 's'}".replace(",", " "))
        self.show_lines()
        self.said.emit(f"These are the lines of every log, from one minute before to one minute after {stamp(moment)}. "
                       "The refresh symbol goes back to your search.")
        nearest = min(range(len(self.records)), key=lambda n: abs(self.records[n].time - moment), default=-1)
        if nearest >= 0:
            self.table.selectRow(nearest)
            self.table.scrollToItem(self.table.item(nearest, 0), Lines.ScrollHint.PositionAtCenter)

    def show_lines(self) -> None:
        shown = self.mask if self.masked else str
        times = [str(group.times) for group in self.groups] or [""] * len(self.records)
        self.table.setColumnHidden(TIMES, not self.groups)
        self.table.horizontalHeaderItem(0).setText("Newest" if self.groups else "Date/Time")
        self.table.fill([(stamp(r.time), LEVELS[r.level], r.name, count, one_line(shown(r.text)))
                         for r, count in zip(self.records, times, strict=True)],
                        store.terms(self.field.text()) if self.around is None else ())
