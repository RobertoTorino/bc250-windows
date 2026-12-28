# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template: Search, Findings and Service. The lines themselves are the service's
(store.py); the window only reads them, and only while it has the focus."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QStandardPaths, QTimer, pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QVBoxLayout, QWidget

from bc250_core import applog, elevated, sharing
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs, marks, popups
from bc250_core.full.pages import ActionButton, Page, PagedWindow, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.keep import human
from bc250_core.platform import private, show_in_folder
from bc250_core.theme import GREEN, ORANGE
from bc250_core.widgets import accent

from . import INFO, ROOT, __version__, control, ignored, options, places, share, store
from .dashboard import LINES, Dashboard
from .parts import Lines, one_line, stamp
from .records import CRITICAL, ERROR, LEVELS, SERVICE, SOURCES, WARNING, Record
from .search_page import SearchPage

WIKI_URL = f"{SUITE_MANUAL_URL}apps/logwatch/"
ABOUT = ("Keeps the logs of the driver, Windows, the apps and the games on the disk, and searches them at once."
         f"<br><br>Version {__version__}. License: GPL-3.0-or-later.")
SEARCH, FINDINGS, IGNORED, SERVICE_PAGE = range(4)
CLOSES, SECOND = 3, 1000                # s until the window closes when the service is on, and the ms of one
ON_FACTS = ("Windows starts the service with every start, with all rights, because the driver's log needs them. A copy of the "
            "program goes to Program Files, and the logs go to ProgramData. A task of Windows tells "
            "you when the service failed. Turn off takes the service, the task and the copy away. When it is on, the app closes.")

TURNING_ON = f"Turning on {SERVICE}"
OPTIONS = {options.FULL: "Logging: Full", options.NOTIFY: "Notifications", options.RETENTION: "Retention"}


def grouped(findings: list[Record]) -> list[tuple[Record, int]]:
    """Each finding once, with its newest time and how many times it came."""
    found: dict[tuple[str, str], list[Record]] = {}
    for record in findings:
        found.setdefault((record.name, record.finding), []).append(record)
    return [(same[0], len(same)) for same in found.values()]


class LogsDialog(QDialog):
    """The seven switches."""

    def __init__(self, parent: QWidget, chosen: frozenset[str]) -> None:
        super().__init__(parent)
        self.setWindowTitle("Logs")
        layout = QVBoxLayout(self)
        self.boxes = {key: QCheckBox(word) for key, word in SOURCES.items()}
        for key, box in self.boxes.items():
            box.setChecked(key in chosen)
            layout.addWidget(box)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def chosen(self) -> frozenset[str]:
        return frozenset(key for key, box in self.boxes.items() if box.isChecked())


class MainWindow(PagedWindow):
    zipped = pyqtSignal(str, str)       # the file, or an error; from the thread that makes it

    def __init__(self, runner: elevated.Runner | None = None, folder: Callable[[], Path] = places.days) -> None:
        super().__init__(INFO, WIKI_URL)
        self.log = applog.logger(INFO.app_id)
        self.folder = folder
        self.known = sharing.names()
        self.runner = runner or elevated.Runner(self)
        self.runner.ended.connect(self.action_ended)
        self.runner.declined.connect(lambda: self.report("Windows' question was answered with No.", ERROR))
        self.runner.failed.connect(lambda why: self.report(f"Windows did not start it: {why}", ERROR))
        self.zipped.connect(self.zip_ended)
        self.doing = ""
        self.zipping = False
        self.found: list[tuple[Record, int]] = []
        self.dashboard: Dashboard | None = None
        self.ignored_file = ignored.beside(Path(self.settings.fileName()))
        self.ignored: list[ignored.Entry] = ignored.read(self.ignored_file)
        self.search_page = SearchPage(folder, self.mask, self.log,
                                      lambda record: ignored.same(record) in {one.same for one in self.ignored})
        self.search_page.ignore.connect(self.set_ignored)
        self.search_page.moved.connect(self.moved)
        self.search_page.said.connect(self.tell)
        self.findings_table = Lines(("Date/Time", "Level", "What", "Found"), 3)
        self.findings_table.chosen.connect(self.open_finding)
        findings_page = QWidget()
        QVBoxLayout(findings_page).addWidget(self.findings_table)
        self.ignored_table = Lines(("Since", "Level", "Source", "Why", "Skipped", "Line"), 5)
        self.ignored_table.chosen.connect(self.record_again)
        ignored_page = QWidget()
        QVBoxLayout(ignored_page).addWidget(self.ignored_table)
        self.on_box, self.lines_box = ValueBox(SERVICE), ValueBox("Lines")
        self.disk_box, self.weeks_box = ValueBox("On disk"), ValueBox("Retention")
        self.level_boxes = {level: ValueBox(LEVELS[level]) for level in (CRITICAL, ERROR, WARNING)}
        self.logging_box = ValueBox("Logging: Full")
        self.on_button = ActionButton("Turn on", SERVICE, "", (marks.BOARD,))
        self.off_button = ActionButton("Turn off", SERVICE, "", (marks.BOARD,))
        self.zip_button = ActionButton("Create .zip file", "For sharing")
        self.dashboard_button = ActionButton("Show dashboard", "Overlay")
        for button, action in ((self.on_button, self.turn_on), (self.off_button, self.turn_off),
                               (self.zip_button, self.make_zip), (self.dashboard_button, self.toggle_dashboard)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        self.refreshes = [SymbolButton(glyphs.refresh, word) for word in ("Search", *["Read it again"] * 3)]
        self.refreshes[SEARCH].clicked.connect(lambda _checked=False: self.search_page.search())
        for button in self.refreshes[1:]:
            button.clicked.connect(lambda _checked=False: self.refresh())
        self.set_pages(
            Page("Search", (self.refreshes[SEARCH], InfoSymbol(ABOUT)), self.search_page,
                 "Press A to see the available actions."),
            Page("Findings", (self.refreshes[FINDINGS], InfoSymbol(ABOUT)), findings_page,
                 "A on a finding opens the lines around it."),
            Page("Ignored", (self.refreshes[IGNORED], InfoSymbol(ABOUT)), ignored_page,
                 "A on a line records it again."),
            Page("Service", (self.refreshes[SERVICE_PAGE], InfoSymbol(ABOUT)), rows(
                [self.on_box, self.lines_box, self.disk_box, self.weeks_box],
                [*self.level_boxes.values(), self.logging_box],
                [self.on_button, self.off_button, self.zip_button, self.dashboard_button]),
                "Create .zip file automatically masks names, addresses, and serial numbers."))
        self.refresh()

    # --- What the window shows ----------------------------------------------------------------------------------

    def mask(self, text: str) -> str:
        return sharing.mask(text, self.known)

    def chosen(self) -> options.Options:
        self.settings.sync()
        return options.from_values({key: str(self.settings.value(key)) for key in self.settings.allKeys()})

    def first(self) -> QWidget:
        return self.search_page.field if self.page == SEARCH else super().first()

    def open_page(self, number: int) -> None:
        super().open_page(number)
        if number != SEARCH and hasattr(self, "refreshes") and self.isVisible():
            self.refresh()

    def rescale(self, px) -> None:
        super().rescale(px)
        self.search_page.set_scale(self.scale)

    def look(self) -> None:
        """At every look at the board: only the page that shows."""
        if self.page != SEARCH:
            self.refresh()

    def refresh(self) -> None:
        if self.page == FINDINGS:
            found = grouped(store.findings(self.folder()))
            if found != self.found:
                self.found = found
                self.findings_table.fill([(stamp(r.time), LEVELS[r.level], self.mask(r.name),
                                           self.mask(r.finding) + (f", {times} times" if times > 1 else ""))
                                          for r, times in found])
            return
        if self.page == IGNORED:
            self.show_ignored()
            return
        now, asked, totals = control.state(), self.chosen(), store.totals(self.folder())
        runs, old = now == control.RUNNING, now is not None and control.installed_version() != __version__
        self.on_box.set_value("Old version" if runs and old else "On" if runs else "Off", "",
                              (ORANGE if old else GREEN) if runs else None)
        self.lines_box.set_value(f"{totals.lines:,}".replace(",", " "))
        self.disk_box.set_value(human(totals.size))
        self.weeks_box.set_value(self.weeks(asked.weeks))
        for level, box in self.level_boxes.items():
            box.set_value(f"{totals.levels[level]:,}".replace(",", " "), "",
                          (accent() if level == WARNING else ORANGE) if totals.levels[level] else None)
        self.logging_box.set_value("On" if asked.full else "Off")
        busy = self.runner.busy
        self.on_button.setEnabled(not busy and (not runs or old))
        self.off_button.setEnabled(not busy and now is not None)
        self.zip_button.setEnabled(not self.zipping and totals.lines > 0)

    @staticmethod
    def weeks(number: int) -> str:
        return f"{number} week" + ("s" if number > 1 else "")

    def report(self, text: str, level: int = 0) -> None:
        self.say(text, (20, 30, 40, 50)[level])         # core writes it in the app's log
        self.refresh()

    def tell(self, text: str) -> None:
        """A message for the window alone: what a chosen row says, or what is in the log as another kind of line."""
        self.said = text
        self.show_message()

    def changed(self, text: str) -> None:
        """A setting that is different now, in the window and in the app's log."""
        applog.change(text)
        self.tell(text)
        self.refresh()

    def open_finding(self, row: int) -> None:
        if 0 <= row < len(self.found):
            self.open_page(SEARCH)
            self.search_page.show_around(self.found[row][0].time)

    # --- What is ignored ----------------------------------------------------------------------------------------

    def show_ignored(self) -> None:
        self.ignored = ignored.read(self.ignored_file)
        counts = ignored.read_skipped(places.skipped())
        rows = [(stamp(one.since), LEVELS[one.level], self.mask(one.name), one.why, str(counts.get(one.key, 0)),
                 one_line(self.mask(one.text))) for one in self.ignored]
        if self.ignored_table.rowCount() != len(rows):
            self.ignored_table.fill(rows)
            return
        for y, row in enumerate(rows):              # the counts go up while it shows: the chosen row stays
            for x, value in enumerate(row):
                if self.ignored_table.item(y, x).text() != value:
                    self.ignored_table.item(y, x).setText(value)

    def set_ignored(self, record: Record, why: str) -> None:
        """*why* "" records it again."""
        same = ignored.same(record)
        self.keep_ignored([one for one in ignored.read(self.ignored_file) if one.same != same],
                          ignored.entry(record, why, time.time()) if why else None)

    def record_again(self, row: int) -> None:
        if 0 <= row < len(self.ignored):
            gone = self.ignored[row].same
            self.keep_ignored([one for one in ignored.read(self.ignored_file) if one.same != gone], None)

    def keep_ignored(self, others: list[ignored.Entry], new: ignored.Entry | None) -> None:
        if new and len(others) >= ignored.MOST:
            self.report(f"The list is full: {ignored.MOST} lines are ignored.", WARNING)
            return
        found = [new, *others] if new else others
        try:
            ignored.write(self.ignored_file, found)
        except OSError as error:
            self.report(f"The list was not saved: {private(str(error))}", ERROR)
            return
        self.ignored = found
        control.tell(control.CHANGED)
        runs = control.state() == control.RUNNING
        if runs and control.installed_version() != __version__:
            when = f"after Turn on: {SERVICE} is an old version"
        else:
            when = "from now on" if runs else f"once {SERVICE} runs"
        self.changed(f"{new.why}: the line is skipped {when}." if new else f"The line is recorded again {when}.")

    # --- The service --------------------------------------------------------------------------------------------

    def run(self, action: str, doing: str) -> None:
        """One step as administrator (control.py)."""
        if self.runner.busy:
            return
        self.doing = doing
        applog.action(f"{doing}…")
        self.tell(f"{doing}…")
        self.runner.start(elevated.command(__package__, ROOT, *control.arguments(action)))
        self.refresh()

    def action_ended(self, code: int) -> None:
        self.report(f"{self.doing}: done." if code == control.DONE else
                    f"{self.doing}: {control.WHY.get(code, 'it ended by itself.')}", 0 if code == control.DONE else ERROR)
        if code == control.DONE and self.doing == TURNING_ON and self.dashboard is None:
            self.count_down(CLOSES)                 # the service needs no window, and a message waits while one is there

    def count_down(self, left: int) -> None:
        if left == 0:
            self.close()
            return
        self.say(f"{SERVICE} is on. The app closes in {left} second{'s' if left > 1 else ''}.")
        QTimer.singleShot(SECOND, lambda: self.count_down(left - 1))

    def turn_on(self) -> None:
        if popups.confirm(self, f"Turn on {SERVICE}?", ON_FACTS, "Turn on"):
            self.settings.sync()
            self.run("on", TURNING_ON)

    def turn_off(self) -> None:
        if popups.confirm(self, f"Turn off {SERVICE}?", "Nothing is recorded anymore. The logs that are there stay.", "Turn off"):
            self.run("off", f"Turning off {SERVICE}")

    # --- The settings -------------------------------------------------------------------------------------------

    def fill_menu(self, menu: popups.Menu) -> None:
        asked = self.chosen()
        menu.add(glyphs.record, "Logging: Full", lambda: self.set_option(options.FULL, not asked.full), on=asked.full)
        menu.add(glyphs.log, f"Logs: {len(asked.sources)} of {len(SOURCES)}", self.choose_logs)
        menu.add(glyphs.save, f"Retention: {self.weeks(asked.weeks)}", self.choose_weeks)
        menu.add(glyphs.ask, "Notifications: CRITICAL", lambda: self.set_option(options.NOTIFY, not asked.notify),
                 on=asked.notify)
        menu.add(glyphs.delete, "Purge all logs", self.purge)

    def set_option(self, key: str, value: object) -> None:
        self.settings.setValue(key, value)
        self.settings.sync()
        control.tell(control.CHANGED)
        shown = self.weeks(value) if key == options.RETENTION else "on" if value else "off"
        self.changed(f"{OPTIONS[key]}: {shown}.")

    def choose_logs(self) -> None:
        asked = self.chosen()
        dialog = LogsDialog(self, asked.sources)
        if popups.ask(dialog) == QDialog.DialogCode.Accepted and dialog.chosen() != asked.sources:
            for key in SOURCES:
                self.settings.setValue(key, key in dialog.chosen())
            self.settings.sync()
            control.tell(control.CHANGED)
            self.changed("Logs: " + (", ".join(SOURCES[k] for k in SOURCES if k in dialog.chosen()) or "none") + ".")

    def choose_weeks(self) -> popups.Menu:
        asked = self.chosen()
        menu = popups.Menu(self, symbols=False)
        for number in options.WEEKS:
            menu.add(None, self.weeks(number), lambda number=number: self.set_weeks(number), on=number == asked.weeks)
        menu.open_under(self.menu_button)
        return menu

    def set_weeks(self, number: int) -> None:
        if number < self.chosen().weeks and not popups.confirm(
                self, f"Keep {self.weeks(number)}?", "The logs from before that are deleted, now and from now on.", "Keep"):
            return
        self.set_option(options.RETENTION, number)

    def purge(self) -> None:
        if not popups.confirm(self, "Purge all logs?", "Every line, finding and counter that was recorded is deleted. The apps' "
                              "own logs stay.", "Purge"):
            return
        if control.state() == control.RUNNING:
            applog.action("Purging all logs…")
            done = control.tell(control.PURGE)
            self.report("All logs are purged." if done else "The service did not answer.", 0 if done else ERROR)
        else:
            self.run("purge", "Purging all logs")

    # --- The zip and the dashboard ------------------------------------------------------------------------------

    def make_zip(self) -> None:
        """The period of the Search page, on the Desktop."""
        since, until = self.search_page.period()
        desktop = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation))
        target = desktop / f"Logwatch-{datetime.now():%Y%m%d-%H%M%S}.zip"
        self.zipping = True
        making = f"Making the zip of {self.search_page.period_button.text()}…"
        applog.action(making)
        self.tell(making)
        self.refresh()
        threading.Thread(target=self._zip, args=(target, since, until), name="zip", daemon=True).start()

    def _zip(self, target: Path, since: float, until: float) -> None:
        try:
            share.make(self.folder(), target, since, until)
            self.zipped.emit(str(target), "")
        except OSError as error:
            self.zipped.emit("", str(error))

    def zip_ended(self, target: str, error: str) -> None:
        self.zipping = False
        if error:
            self.report(f"The zip was not made: {private(error)}", ERROR)
            return
        self.report(f"{Path(target).name} is on the Desktop. Look through it before you share it.")
        show_in_folder(target)

    def toggle_dashboard(self) -> None:
        if self.dashboard is not None:
            self.dashboard.close()
            return
        self.dashboard = Dashboard(self.dashboard_values, self.mask)
        self.dashboard.closed.connect(self.dashboard_closed)
        self.dashboard.open(self.screen())
        self.dashboard_button.setText("Hide dashboard")
        applog.action("Dashboard shown.")

    def dashboard_values(self) -> tuple[list[Record], list[int], bool]:
        return (store.last(self.folder(), LINES), store.totals(self.folder()).levels, control.state() == control.RUNNING)

    def dashboard_closed(self) -> None:
        if self.dashboard is not None:
            self.dashboard.deleteLater()
            self.dashboard = None
            applog.action("Dashboard hidden.")
        self.dashboard_button.setText("Show dashboard")

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.dashboard is not None:
            self.dashboard.close()
        super().closeEvent(event)

