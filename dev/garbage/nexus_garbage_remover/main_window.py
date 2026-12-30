# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: every place that holds garbage, with its size, the largest first. Delete opens core's keep page with a
row per place, each marked Delete at first: unchecking one keeps it, Delete marked empties the rest, Cancel deletes
nothing (workspace rule 54: an app never deletes anything of the user's on its own)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from html import escape

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHeaderView,
    QLabel,
    QMainWindow,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from bc250_core import applog, keep
from bc250_core.keep_dialog import KeepDialog
from bc250_core.nexus import RED, header as nexus_header
from bc250_core.platform import private
from bc250_core.theme import GREEN, GREY
from bc250_core.updates import UpdateChecker
from bc250_core.widgets import ActionPill, InfoButton, MetricBox, RefreshButton, StatusText, hint_label, same_width

from . import APP_ID, APP_NAME, CHECKOUT
from .garbage import NOTIFY_FROM, Garbage, find, items, remove, size_text

WIKI = "https://robertotorino.github.io/bc250-windows/development/dashboard/#garbage-remover"
ABOUT = ("Nexus Garbage Remover finds the files on this machine that nobody needs again. They are crash dumps, "
         "error reports, old temporary files, caches that fill up and the Recycle Bin. It shows each place with its "
         "size. "
         "<b>Delete</b> opens a list of the places, each marked to go. Uncheck what you want to keep. "
         "<b>Delete marked</b> empties the rest. The folders stay, only what is in them goes. Every place is your own, "
         "so nothing needs an administrator. An hourly check shows a notification when there "
         "is 1 GB of garbage or more. "
         f"<a href='{WIKI}'>Wiki</a>")
COLUMNS = ("What", "Where", "Size", "Files")
EVERY_DRIVE = "Every drive"


def where_text(place: Garbage) -> str:
    """Where the place is, with the user's folders written as %LOCALAPPDATA% and %USERPROFILE%."""
    return private(place.where) if place.where is not None else EVERY_DRIVE


def keep_page(title: str, rows: Sequence[keep.Item], parent: QWidget) -> bool:
    """Core's keep page: True for Delete marked, with the rows' marks changed in place."""
    return KeepDialog(title, rows, parent).exec() == QDialog.DialogCode.Accepted


class MainWindow(QMainWindow):
    def __init__(self, finder: Callable[[], list[Garbage]] = find, remover=remove,
                 asker: Callable[[str, Sequence[keep.Item], QWidget], bool] = keep_page):
        """*finder*, *remover* and *asker*: garbage.find, garbage.remove and core's keep page, or a test's own."""
        super().__init__()
        self.finder, self.remover, self.asker = finder, remover, asker
        self.found: list[Garbage] = []
        self.log = applog.logger(APP_ID)
        self.setWindowTitle(APP_NAME)
        self.resize(1000, 560)
        self.worker = UpdateChecker(self)               # one job at a time off the window's thread
        self.worker.finished.connect(self._job_done)

        central = QWidget()
        layout = QVBoxLayout(central)
        header = nexus_header(APP_NAME, CHECKOUT)  # the checkout's commit, never a version
        self.state = StatusText()
        header.add_state(self.state)
        header.add_action(InfoButton(ABOUT, "What Nexus Garbage Remover does"))
        self.refresh_button = RefreshButton("Look for garbage again")
        self.refresh_button.clicked.connect(self.refresh)
        header.add_action(self.refresh_button)
        self.total_box = MetricBox("Can be removed", GREY)
        self.places_box = MetricBox("Places", GREY)
        self.delete_pill = ActionPill("Delete", "Choose what goes", "List the places to choose what you keep. "
                                                                    "Nothing goes before you confirm")
        self.delete_pill.clicked.connect(self.on_delete)
        same_width([self.total_box, self.places_box, self.delete_pill])
        for box in (self.total_box, self.places_box, self.delete_pill):
            header.add_second(box)
        header.second_row.addStretch(1)                 # the boxes and the pill side by side, not spread
        layout.addLayout(header)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        heading = self.table.horizontalHeader()
        for column, mode in enumerate((QHeaderView.ResizeMode.ResizeToContents, QHeaderView.ResizeMode.Stretch,
                                       QHeaderView.ResizeMode.ResizeToContents,
                                       QHeaderView.ResizeMode.ResizeToContents)):
            heading.setSectionResizeMode(column, mode)
        layout.addWidget(self.table, 1)
        layout.addWidget(hint_label("Hold the pointer over a row to see what it is. Delete lets you choose what "
                                    "you keep."))
        self.line = QLabel()
        self.line.setWordWrap(True)
        layout.addWidget(self.line)
        self.setCentralWidget(central)
        self.refresh()

    # --- looking ---------------------------------------------------------------------------------------------
    def refresh(self) -> None:
        finder = self.finder
        if not self.worker.start(lambda: ("found", finder())):
            return
        self.state.set_status("Looking", "neutral", "Measuring the places that fill up with garbage.")
        self._busy(True)

    def _job_done(self, result: tuple[str, object]) -> None:
        kind, value = result
        self._busy(False)
        if kind == "found":
            self._show(value)
            return
        self.say("Deleted." if not value else "Some places were not emptied:\n" + "\n".join(value), ok=not value)
        self.refresh()

    def _show(self, found: list[Garbage]) -> None:
        self.found = found
        self.table.setRowCount(len(found))
        for row, place in enumerate(found):
            cells = [QTableWidgetItem(place.what), QTableWidgetItem(where_text(place)),
                     QTableWidgetItem(size_text(place.size)), QTableWidgetItem(str(place.files))]
            for cell in cells[2:]:
                cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            for column, cell in enumerate(cells):
                cell.setToolTip(place.why)
                self.table.setItem(row, column, cell)
        total = sum(place.size for place in found)
        self.total_box.set_value(size_text(total) if found else "Nothing")
        self.total_box.set_colour(RED if total >= NOTIFY_FROM else GREEN if not found else GREY)
        self.places_box.set_value(str(len(found)))
        if found:
            self.state.set_status(f"{size_text(total)} found", "warn" if total >= NOTIFY_FROM else "info",
                                  f"{len(found)} places hold garbage.")
        else:
            self.state.set_status("Clean", "ok", "No place holds 1 MB of garbage or more.")
        self.delete_pill.setEnabled(bool(found) and not self.worker.running)

    # --- deleting --------------------------------------------------------------------------------------------
    def on_delete(self) -> None:
        if not self.found or self.worker.running:
            return
        rows = items(self.found)
        if not self.asker("Delete garbage", rows, self):
            self.say("Nothing was deleted.")
            return
        keys = {row.key for row in keep.chosen(rows)}
        chosen = [place for place in self.found if place.key in keys]
        if not chosen:
            self.say("Nothing was deleted.")
            return
        for place in chosen:
            self.log.info("Delete %s: %s in %s", place.what, size_text(place.size), where_text(place))
        remover, log = self.remover, self.log

        def job() -> tuple[str, list[str]]:
            problems = remover(chosen)
            for problem in problems:
                log.warning(problem)
            return "removed", problems
        if self.worker.start(job):
            self.state.set_status("Deleting", "neutral", "Emptying the places you left marked Delete.")
            self._busy(True)

    # --- the window ------------------------------------------------------------------------------------------
    def _busy(self, busy: bool) -> None:
        self.refresh_button.setEnabled(not busy)
        self.delete_pill.setEnabled(not busy and bool(self.found))

    def say(self, text: str, ok: bool = True) -> None:
        self.line.setText(escape(text).replace("\n", "<br>"))
        self.line.setStyleSheet("font-weight:600;" + ("" if ok else f"color:{RED};"))

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        self.worker.stop()
        super().closeEvent(event)
