# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: whether the recorder runs, since when and how much it holds; Start or Stop, Log on, Log off and Open as
pills; and a table with each value now, its lowest and its highest in the minutes around a time you type, or before
a fault the System log names. The files and the System log are read off the window's thread."""

from __future__ import annotations

import datetime
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtGui import QCloseEvent, QDesktopServices
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from bc250_core import applog
from bc250_core.nexus import RED, header as nexus_header
from bc250_core.platform import private
from bc250_core.theme import GREEN, GREY
from bc250_core.updates import UpdateChecker
from bc250_core.widgets import ActionPill, InfoButton, MetricBox, RefreshButton, StatusText, hint_label, same_width

from . import APP_ID, APP_NAME, CHECKOUT
from . import control, faults, reader
from .recorder import KEEP_DAYS, out_folder

WIKI = "https://robertotorino.github.io/bc250-windows/development/dashboard/#flight-recorder"
ABOUT = ("Nexus Flight Recorder writes down what this machine does, one line per second. Each line holds the load, "
         "the clocks, the temperatures Windows reports, the memory, the disk and the busiest program. It runs in the "
         "background as your own process, without a window. A line is on the disk within 2 seconds, so a freeze "
         f"keeps the last moments. The newest {KEEP_DAYS} days are kept.<br><br>"
         "After a crash, pick it under the faults, or type its time. The table then shows the minutes around it. "
         f"<a href='{WIKI}'>Wiki</a>")
COLUMNS = ("What", "Now", "Lowest", "Highest")
NOT_REPORTED = "Not reported"
TIME_HINT = "Type the time as hours and minutes, such as 00:46."
OLDER = "The running recorder is older than this checkout's. Stop it, then Start runs this one."
REFRESH_MS = 5000


def day_text(day: str) -> str:
    """2026-11-27 as 27-11-2026."""
    year, month, date = day.split("-")
    return f"{date}-{month}-{year}"


def fault_text(fault: faults.Fault) -> str:
    return f"{fault.when:%d-%m-%Y %H:%M:%S}  {fault.kind}"


class MainWindow(QMainWindow):
    def __init__(self, out: Path | None = None, state: Callable[[], control.State] | None = None,
                 actions: dict[str, Callable[..., object]] | None = None,
                 read_faults: Callable[[], list[faults.Fault]] = faults.read):
        """*out*: the folder with the recordings; *state*, *actions* (start, stop, at_sign_in, before_sign_in) and
        *read_faults*: control's and faults.read, or a test's."""
        super().__init__()
        self.out = out or out_folder()
        self.read_state = state or (lambda: control.state(self.out))
        self.actions = actions or {"start": control.start, "stop": control.stop,
                                   "at_sign_in": control.set_at_sign_in,
                                   "before_sign_in": control.set_before_sign_in}
        self.read_faults = read_faults
        self.log = applog.logger(APP_ID)
        self.now = control.State()
        self.faults: list[faults.Fault] = []
        self.setWindowTitle(APP_NAME)
        self.resize(1000, 720)
        self.reading = UpdateChecker(self)              # the files, off the window's thread
        self.reading.finished.connect(self._read_done)
        self.fault_reading = UpdateChecker(self)        # the System log
        self.fault_reading.finished.connect(self._faults_done)
        self.jumping = UpdateChecker(self)              # the last line before a fault
        self.jumping.finished.connect(self._jump)
        self.again = False                              # a refresh asked for while one ran
        self.worker = UpdateChecker(self)               # the Startup shortcut or the task before sign-in
        self.changing = ""                              # which of the two, for a failure's line
        self.worker.finished.connect(self._action_done)
        self.worker.failed.connect(self._action_failed)

        central = QWidget()
        layout = QVBoxLayout(central)
        header = nexus_header(APP_NAME, CHECKOUT)  # the checkout's commit, never a version
        self.state = StatusText()
        header.add_state(self.state)
        header.add_action(InfoButton(ABOUT, "What Nexus Flight Recorder does"))
        self.refresh_button = RefreshButton("Read the recording and the System log again")
        self.refresh_button.clicked.connect(self.refresh_all)
        header.add_action(self.refresh_button)
        self.since_box = MetricBox("Recording since", GREY)
        self.today_box = MetricBox("Today's file", GREY)
        self.days_box = MetricBox("Days kept", GREY)
        self.run_pill = ActionPill("Start", "The recording", "")
        self.run_pill.clicked.connect(self.on_run)
        self.sign_in_pill = ActionPill("Log on", "Off", "")      # the Startup shortcut (owner, 07-12-2026)
        self.sign_in_pill.clicked.connect(self.on_sign_in)
        self.before_pill = ActionPill("Log off", "Off", "")      # the task before sign-in (owner, 07-12-2026)
        self.before_pill.clicked.connect(self.on_before_sign_in)
        self.open_pill = ActionPill("Open", "The files", "Opens the folder with the recordings")
        self.open_pill.clicked.connect(self.on_open)
        boxes = [self.since_box, self.today_box, self.days_box, self.run_pill, self.sign_in_pill, self.before_pill,
                 self.open_pill]
        same_width(boxes)
        for box in boxes:
            header.add_second(box)
        header.second_row.addStretch(1)                 # the boxes and the pills side by side, not spread
        layout.addLayout(header)

        bar = QHBoxLayout()
        bar.addWidget(QLabel("<b>Show the minutes around</b>"))
        self.time_edit = QLineEdit()
        self.time_edit.setPlaceholderText("now")
        self.time_edit.setFixedWidth(90)
        self.time_edit.setToolTip("A time such as 00:46. Empty shows the last 10 minutes.")
        self.time_edit.editingFinished.connect(self.show_window)
        bar.addWidget(self.time_edit)
        bar.addWidget(QLabel("of"))
        self.day_box = QComboBox()
        self.day_box.currentIndexChanged.connect(lambda _index: self.show_window())
        bar.addWidget(self.day_box)
        bar.addSpacing(24)
        bar.addWidget(QLabel("<b>Or before a fault</b>"))
        self.fault_box = QComboBox()
        self.fault_box.setMinimumWidth(280)
        self.fault_box.setPlaceholderText("Reading the System log")
        self.fault_box.setToolTip("Unexpected shutdowns and stop errors in Windows' System log")
        self.fault_box.activated.connect(self.on_fault)
        bar.addWidget(self.fault_box)
        bar.addStretch(1)
        layout.addLayout(bar)

        self.table = QTableWidget(len(reader.VALUES), len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)
        self.busiest = QLabel()
        self.busiest.setWordWrap(True)
        layout.addWidget(self.busiest)
        layout.addWidget(hint_label(f"The table covers {reader.MINUTES} minutes before and after the time. "
                                    "Not reported means this machine's Windows has no such value."))
        self.line = QLabel()
        self.line.setWordWrap(True)
        layout.addWidget(self.line)
        self.setCentralWidget(central)

        self.timer = QTimer(self)                       # the last minutes move on while the window is open
        self.timer.setInterval(REFRESH_MS)
        self.timer.timeout.connect(self._tick)
        self.timer.start()
        self.refresh_all()

    # --- reading ---------------------------------------------------------------------------------------------
    def refresh_all(self) -> None:
        self.refresh()
        self.fault_reading.start(self.read_faults)

    def refresh(self) -> None:
        """The state, the days and the table, read off the window's thread."""
        day = self.day_box.currentData()
        text = self.time_edit.text().strip()
        at = reader.parse_time(text) if text else None
        if text and at is None:
            self.say(TIME_HINT, ok=False)
            return
        if self.line.text() == TIME_HINT:
            self.say("")
        out, read_state = self.out, self.read_state

        def job():
            days = reader.days(out)
            chosen = day if day in days else (days[0] if days else "")
            today = out / f"{datetime.date.today():%Y-%m-%d}.csv"
            size = today.stat().st_size if today.is_file() else None
            return read_state(), days, size, reader.around(chosen, at, out), at
        self.again = not self.reading.start(job)

    def show_window(self) -> None:
        self.refresh()

    def _tick(self) -> None:
        if not self.time_edit.text().strip() and self.day_box.currentIndex() <= 0:
            self.refresh()

    def _read_done(self, result) -> None:
        self.now, days, size, window, at = result
        chosen = self.day_box.currentData()
        self.day_box.blockSignals(True)
        self.day_box.clear()
        for day in days:
            self.day_box.addItem(day_text(day), day)
        self.day_box.setCurrentIndex(days.index(window.day) if window.day in days else (days.index(chosen)
                                                                                         if chosen in days else 0))
        self.day_box.blockSignals(False)
        self._show_state(len(days), size)
        self._show_table(window, at)
        if self.again:
            self.again = False
            self.refresh()

    def _show_state(self, days: int, size: int | None) -> None:
        now = self.now
        if now.running:
            self.state.set_status("Recording", "ok", "One line per second.")
        else:
            self.state.set_status("Stopped", "warn", "Nothing is recorded now.")
        if now.running and not now.current:
            if not self.line.text():
                self.say(OLDER, ok=False)
        elif self.line.text() == OLDER:
            self.say("")
        self.since_box.set_value(now.since or "—")
        self.since_box.set_colour(GREEN if now.running else GREY)
        self.today_box.set_value("None" if size is None else reader.size_text(size))
        self.days_box.set_value(f"{days} of {KEEP_DAYS}")
        if now.running:
            self.run_pill.set_value("Stop", "Stops the recording at its next second")
        else:
            self.run_pill.set_value("Start", "Starts the recording in the background, without a window")
        self.sign_in_pill.caption.setText("On" if now.at_sign_in else "Off")
        self.sign_in_pill.setToolTip("The recorder starts when you log on to Windows. Click to turn that off."
                                     if now.at_sign_in else "The recorder does not start when you log on. Click to "
                                                            "turn that on.")
        self.sign_in_pill.setEnabled(not self.worker.running)
        self.before_pill.caption.setText("On" if now.before_sign_in else "Off")
        self.before_pill.setToolTip("The recorder starts when Windows starts, so it also records while nobody is "
                                    "logged on. Click to turn that off. Windows asks for an administrator."
                                    if now.before_sign_in else "The recorder does not run while nobody is logged on. "
                                    "Click to turn that on. Windows asks for an administrator.")
        self.before_pill.setEnabled(not self.worker.running)

    def _show_table(self, window: reader.Window, at: tuple[int, int] | None) -> None:
        for r, stat in enumerate(window.stats):
            values = (stat.text(stat.last), stat.text(stat.low), stat.text(stat.high))
            if window.lines and stat.last is None:
                values = (NOT_REPORTED, "", "")
            for c, value in enumerate((stat.name, *values)):
                item = QTableWidgetItem(value)
                if c:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.setHorizontalHeaderLabels(("What", "Now" if at is None else "Last", "Lowest", "Highest"))
        if not window.lines:
            self.busiest.setText("No lines were recorded in these minutes.")
        else:
            top = ", ".join(f"{name} ({seconds} s)" for name, seconds in window.busiest[:5]) or "none"
            boots = "" if window.boots <= 1 else f" Windows started again {window.boots - 1} time(s) in them."
            self.busiest.setText(f"<b>{window.start} to {window.end}, busiest programs:</b> {top}.{boots}")

    def _faults_done(self, found: list[faults.Fault]) -> None:
        self.faults = found
        self.fault_box.clear()
        self.fault_box.setPlaceholderText("Pick one" if found else "None in the last days")
        for fault in found:
            self.fault_box.addItem(fault_text(fault))
        self.fault_box.setCurrentIndex(-1)

    def on_fault(self, index: int) -> None:
        """The minutes before the fault: up to the last line recorded before it."""
        if not 0 <= index < len(self.faults):
            return
        fault, out = self.faults[index], self.out
        self.jumping.start(lambda: (fault, reader.last_before(fault.when, out)))

    def _jump(self, result: tuple[faults.Fault, tuple[str, str] | None]) -> None:
        fault, found = result
        if found is None:
            self.say(f"Nothing was recorded before the {fault.kind.lower()} of {fault.when:%d-%m-%Y %H:%M}.",
                     ok=False)
            return
        day, time = found
        self.time_edit.setText(time[:5])
        index = self.day_box.findData(day)
        self.day_box.blockSignals(True)
        if index >= 0:
            self.day_box.setCurrentIndex(index)
        else:
            self.day_box.addItem(day_text(day), day)
            self.day_box.setCurrentIndex(self.day_box.count() - 1)
        self.day_box.blockSignals(False)
        self.say(f"The last line before it was recorded at {time} on {day_text(day)}.")
        self.refresh()

    # --- the recorder ----------------------------------------------------------------------------------------
    def on_run(self) -> None:
        try:
            if self.now.running:
                self.actions["stop"]()
                self.say("The recorder stops at its next second.")
            else:
                self.actions["start"]()
                self.say("The recorder starts. Its first line follows in a few seconds.")
        except OSError as error:
            self.log.error("The recorder did not start: %s", error)
            self.say(private(f"The recorder did not start: {error}"), ok=False)
            return
        for delay in (1500, 4000):                      # the recorder's mutex comes and goes on its own
            QTimer.singleShot(delay, self.refresh)

    def on_sign_in(self) -> None:
        if self.worker.running:
            return
        on, action = not self.now.at_sign_in, self.actions["at_sign_in"]
        self.changing = "The Startup shortcut"                  # set first: a job can end before start() returns
        if self.worker.start(lambda: action(on)):
            self.sign_in_pill.setEnabled(False)
            self.before_pill.setEnabled(False)

    def on_before_sign_in(self) -> None:
        """The task before sign-in on or off: Windows asks for an administrator first (control.set_before_sign_in)."""
        if self.worker.running:
            return
        on, action = not self.now.before_sign_in, self.actions["before_sign_in"]
        self.changing = "The Log off task"                      # set first: a job can end before start() returns
        if self.worker.start(lambda: action(on)):
            self.sign_in_pill.setEnabled(False)
            self.before_pill.setEnabled(False)

    def _action_done(self, _result) -> None:
        self.refresh()

    def _action_failed(self, error: BaseException) -> None:
        self.say(private(f"{self.changing or 'The Startup shortcut'} was not changed: {error}"), ok=False)
        self.refresh()

    def on_open(self) -> None:
        self.out.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.out)))

    # --- the window ------------------------------------------------------------------------------------------
    def say(self, text: str, ok: bool = True) -> None:
        self.line.setText(text)
        self.line.setStyleSheet("font-weight:600;" + ("" if ok else f"color:{RED};"))

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        self.timer.stop()
        for worker in (self.reading, self.fault_reading, self.jumping, self.worker):
            worker.stop()
        super().closeEvent(event)
