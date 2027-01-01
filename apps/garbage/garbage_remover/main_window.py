# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template (full/pages.py): every place that holds garbage, with its size, each row
checked to go. Uncheck what you keep, then Delete empties the checked places after a question."""

from __future__ import annotations

import logging
from collections.abc import Callable

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget

from bc250_core import applog
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import design, glyphs, popups
from bc250_core.full.pages import Page, PagedWindow, ValueBox, rows
from bc250_core.full.view import CheckRow, InfoSymbol, SymbolButton
from bc250_core.platform import private
from bc250_core.theme import GREEN, ORANGE
from bc250_core.updates import UpdateChecker, failure_text

from . import INFO, __version__
from .garbage import NOTIFY_FROM, Garbage, find, remove, size_text

WIKI_URL = f"{SUITE_MANUAL_URL}apps/garbage/"
ABOUT = ("Finds the files on this machine that nobody needs again. They are crash dumps, error reports, old temporary "
         "files, caches that fill up and the Recycle Bin.<br><br>Uncheck what you want to keep. <b>Delete</b> asks first. "
         "Then it empties the checked places. The folders stay.<br><br>An hourly check tells you when there is 1 GB of "
         "garbage or more."
         f"<br><br>Version {__version__}. License: GPL-3.0-or-later.")
HINT = "Uncheck a place to keep it. Delete asks first."
CLEAN = "No place holds 1 MB of garbage or more."
EVERY_DRIVE = "Every drive"


def where_text(place: Garbage) -> str:
    """Where the place is, with the user's folders written as %LOCALAPPDATA% and %USERPROFILE%."""
    return private(place.where) if place.where is not None else EVERY_DRIVE


class MainWindow(PagedWindow):
    def __init__(self, finder: Callable[[], list[Garbage]] = find,
                 remover: Callable[[list[Garbage]], list[str]] = remove) -> None:
        """*finder* and *remover*: garbage.find and garbage.remove, or a test's own."""
        super().__init__(INFO, WIKI_URL)
        self.log = applog.logger(INFO.app_id)
        self.finder, self.remover = finder, remover
        self.found: list[Garbage] = []
        self.rows: list[CheckRow] = []
        self.worker = UpdateChecker(self)               # one job at a time off the window's thread
        self.worker.finished.connect(self._job_done)
        self.worker.failed.connect(self._job_failed)
        self.delete_button = SymbolButton(glyphs.delete, "Delete: empty the checked places. It asks first")
        self.refresh_button = SymbolButton(glyphs.refresh, "Look for garbage again")
        self.delete_button.clicked.connect(lambda _checked=False: self.on_delete())
        self.refresh_button.clicked.connect(lambda _checked=False: self.refresh())
        self.total_box, self.checked_box, self.places_box = (ValueBox(name) for name in ("Can be removed", "Checked", "Places"))
        page = QWidget()
        self.list = QVBoxLayout(page)
        self.list.setContentsMargins(0, 0, 0, 0)
        self.list.addStretch(1)
        self.area = QScrollArea()
        self.area.setFrameShape(QFrame.Shape.NoFrame)
        self.area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.area.setWidgetResizable(True)
        self.area.setWidget(page)
        self.set_pages(Page("Garbage", (self.delete_button, self.refresh_button, InfoSymbol(ABOUT)),
                            rows([self.total_box, self.checked_box, self.places_box], rest=self.area), HINT))
        self.refresh()

    def first(self) -> QWidget:
        return self.rows[0] if self.rows else super().first()

    def rescale(self, px: Callable[[int], int]) -> None:
        super().rescale(px)
        self.list.setSpacing(px(design.CHECK_GAP))
        for row in self.rows:
            row.set_scale(self.scale)

    # --- looking ---------------------------------------------------------------------------------------------
    def refresh(self) -> None:
        if self.worker.start(lambda: ("found", self.finder())):
            self._busy("Looking")

    def _job_done(self, result: tuple[str, object]) -> None:
        kind, value = result
        if kind == "found":
            self._show(value)
            return
        self.say("Deleted." if not value else "Not everything was deleted. " + " ".join(value),
                 logging.WARNING if value else logging.INFO)
        self.refresh()

    def _job_failed(self, error: BaseException) -> None:
        self.say(private(failure_text(error)), logging.ERROR)
        self._show(self.found)

    def _show(self, found: list[Garbage]) -> None:
        self.found = found
        for row in self.rows:
            self.list.removeWidget(row)
            row.hide()
            row.deleteLater()
        self.rows = []
        for number, place in enumerate(found):
            row = CheckRow(place.what, where_text(place), f"{place.files} file" + ("" if place.files == 1 else "s"),
                           size_text(place.size))
            row.setToolTip(place.why)
            row.set_scale(self.scale or 1.0)
            row.moved.connect(self.moved)
            row.toggled.connect(lambda _on: self._show_checked())
            self.list.insertWidget(number, row)
            row.show()                                  # now, or it cannot take the focus below
            self.rows.append(row)
        total = sum(place.size for place in found)
        self.total_box.set_value(size_text(total) if found else "Nothing", "",
                                 GREEN if not found else ORANGE if total >= NOTIFY_FROM else None)
        self.hint = HINT if found else CLEAN
        self.show_message()
        self.refresh_button.setEnabled(True)
        self._show_checked()
        self.first().setFocus()

    def chosen(self) -> list[Garbage]:
        return [place for place, row in zip(self.found, self.rows) if row.isChecked()]

    def _show_checked(self) -> None:
        chosen = self.chosen()
        self.checked_box.set_value(size_text(sum(place.size for place in chosen)) if chosen else "None")
        self.places_box.set_value(f"{len(chosen)} of {len(self.found)}")
        self.delete_button.setEnabled(bool(chosen) and not self.worker.running)

    # --- deleting --------------------------------------------------------------------------------------------
    def on_delete(self) -> None:
        chosen = self.chosen()
        if not chosen or self.worker.running:
            return
        lines = [f"{place.what}: {size_text(place.size)} in {where_text(place)}" for place in chosen]
        if not popups.confirm(self, "Delete the checked garbage?", "\n".join(lines), "Delete"):
            return
        for line in lines:
            applog.action(f"Delete {line}")
        remover = self.remover
        if self.worker.start(lambda: ("removed", remover(chosen))):
            self.say("")
            self._busy("Deleting")

    # --- the window ------------------------------------------------------------------------------------------
    def _busy(self, doing: str) -> None:
        self.total_box.set_value(doing)
        self.refresh_button.setEnabled(False)
        self.delete_button.setEnabled(False)
        for row in self.rows:                           # what is being deleted is not chosen anew
            row.setEnabled(False)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.worker.stop()
        super().closeEvent(event)
