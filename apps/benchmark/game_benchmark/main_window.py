# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: Compare shows a game's runs on both systems, Logs lists the files they come from, Run runs a game's own
benchmark. The pages are tabs under the header (owner, 17-12-2026). The header's row holds the game's pill and then the
open tab's own pills (owner, 16-12-2026). The game counts for all tabs. A text that explains is behind an info symbol. Every log counts until it is unchecked.
Which logs count and which part of each are the app's settings, so no log file is changed. The logs are read off the GUI
thread: an hour of play is a file of some 20 MB."""

from __future__ import annotations

import datetime
import threading
from pathlib import Path

from PyQt6.QtCore import QBuffer, QIODevice, QObject, Qt, pyqtSignal
from PyQt6.QtWidgets import (QAbstractItemView, QFileDialog, QHeaderView, QMainWindow, QMenu, QSizePolicy,
                             QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from bc250_core import keep
from bc250_core.keep_dialog import KeepDialog
from bc250_core.platform import open_path, private, show_in_folder
from bc250_core.settings import open_settings
from bc250_core.theme import header_font
from bc250_core.widgets import ActionPill, AppHeader, InfoButton, RefreshButton, same_width

from . import APP_NAME, INFO, __version__, frames, logs, names, profiles, report, runner
from .charts import Bars, Lines, heading, legend, without
from .hand import HandAlert
from .log_dialog import LogDialog
from .message import MessageSymbol
from .run_page import RunPage

WIKI = "https://robertotorino.github.io/bc250-windows/apps/benchmark/"
ABOUT = ("Runs a game's own benchmark on Windows, and compares it with the same game on Bazzite. The Bazzite runs come "
         "from BC-250 Game Benchmark.<br><b>1% low</b> is the frame rate of the slowest 1% of the frames. "
         "Both systems' numbers come from the same math.<br><b>Within run spread</b> means the runs of the two systems "
         f'overlap, so the difference may be chance.<br><a href="{WIKI}">The wiki</a> says how to record a run.')
COLUMNS = ("Game", "System", "Recorded", "Seconds", "Average", "Note")
NO_GAME = "None recorded yet"


class _Reader(QObject):
    """logs.read() in a thread of its own, with the installed games' names; done carries the entries."""

    done = pyqtSignal(object)

    def __init__(self, paths: list[Path], home: Path, bazzite: Path) -> None:
        super().__init__()
        self.paths, self.home, self.bazzite = paths, home, bazzite

    def start(self) -> None:
        threading.Thread(target=self.read, daemon=True).start()

    def read(self) -> None:
        self.done.emit(logs.read(self.paths, names.installed(self.home) if self.paths else None, self.bazzite))


class GamePill(ActionPill):
    """The chosen game, as wide as two pills (owner, 17-12-2026: four made the window too wide). In a window too narrow
    for the row it gives way. A title that does not fit gets smaller letters, and is cut off only below the smallest."""

    PILLS, LEAST = 2, 200                       # its width in pills, and the least of it in px
    LETTERS = range(22, 13, -1)                 # px: the title's, a pill's own size first

    def __init__(self) -> None:
        super().__init__(NO_GAME, "Game")
        self.title = NO_GAME
        self.value.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(self.LEAST)
        self.value.ensurePolished()
        self.value.setFixedHeight(self.value.sizeHint().height())       # smaller letters move nothing

    def fit(self, pill: int, gap: int) -> None:
        """As wide as two pills of *pill* px and the gap between them."""
        self.setMaximumWidth(self.PILLS * pill + (self.PILLS - 1) * gap)

    def show_title(self, title: str) -> None:
        self.title = title
        room = self.contentsRect().width() - 20
        for size in self.LETTERS:
            self.value.setStyleSheet(header_font() + f"font-size:{size}px; font-weight:800;")
            self.value.ensurePolished()
            if self.value.fontMetrics().horizontalAdvance(title) <= room:
                break
        self.value.setText(self.value.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, room))

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        self.show_title(self.title)


class MainWindow(QMainWindow):
    def __init__(self, home: Path | None = None, bazzite: Path | None = None, threaded: bool = True,
                 runs: Path | None = None, machine: runner.Machine | None = None) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(820, 780)                       # Logs' row with the game's pill at its full width
        self.home, self.bazzite, self.threaded = home or Path.home(), bazzite or logs.bazzite_folder(), threaded
        self.runs_folder = runs or logs.runs_folder()
        self.machine = machine or runner.Machine(self.home)     # what a series does on the board; tests bring their own
        self.series: runner.Series | None = None
        self.hand_alert = HandAlert(self)
        self.waiting = False                        # the series waits for the benchmark to be started by hand
        self.settings = open_settings(INFO, self)
        self.entries: list[logs.Entry] = []
        self.reader: _Reader | None = None          # kept alive until its thread reports
        self.games: dict[str, str] = {}             # the games of the logs, the newest log's first: key and title
        self.game = ""                              # the chosen one's key
        self.message = ""                           # what the speech bubble says after the next reading
        self.message_problem = False
        header = AppHeader(APP_NAME, __version__, ABOUT)
        self.refresh_button = RefreshButton("Read the logs again")
        self.refresh_button.clicked.connect(lambda: self.refresh())
        self.message_symbol = MessageSymbol()
        header.add_action(self.refresh_button)
        header.add_action(self.message_symbol)
        self._add_pills(header)
        contents = QWidget()
        layout = QVBoxLayout(contents)
        layout.addLayout(header)
        self.run_page = RunPage()
        self.tabs = QTabWidget()
        self.tabs.addTab(self._compare_page(), "Compare")
        self.tabs.addTab(self._logs_page(), "Logs")
        self.tabs.addTab(self.run_page, "Run")
        self.tabs.setStyleSheet("QTabWidget::pane { border:none; }")      # its pages in line with the header
        self.tabs.currentChanged.connect(self._tab_shown)
        layout.addWidget(self.tabs, 1)
        self.setCentralWidget(contents)
        self.saved = runner.load(self.runs_folder)      # a series to resume
        if restarted := runner.after_restart(self.runs_folder, self.machine):
            self.saved = restarted
            self.message = "The board restarted during a series. Resume goes on with it."
            self.message_problem = True
        self.run_page.reset(self.saved)
        self.show_page(0)
        self.refresh()

    def _add_pills(self, header: AppHeader) -> None:
        """The game and the open tab's own pills, in one row."""
        self.add_pill = ActionPill("Add", "Bazzite runs", "Copy the runs of BC-250 Game Benchmark from a folder")
        self.save_pill = ActionPill("Save", "As a page", "Save the comparison as a page for a browser")
        self.view_pill = ActionPill("View", "And cut", "Show the log and choose the part that counts")
        self.edit_pill = ActionPill("Edit", "The file", "Open the log in your text editor")
        self.delete_pill = ActionPill("Delete", "Choose which", "Choose which of the selected logs to delete")
        self.folder_pill = ActionPill("Folder", "Click to open", "Show the log in its folder")
        self.start_pill = ActionPill("Start", f"{runner.RUNS} runs", "Run the game's own benchmark with nobody at the keys")
        self.stop_pill = ActionPill("Stop", "After this run", "Stop the series when the run that goes on ends. While it "
                                    "waits for you, it stops at once")
        self.own_pills = ((self.add_pill, self.save_pill),
                          (self.view_pill, self.edit_pill, self.delete_pill, self.folder_pill),
                          (self.start_pill, self.stop_pill))
        pills = [pill for pills in self.own_pills for pill in pills]
        actions = (self.add_bazzite, self.save_report, self.view_log, self.edit_log, self.delete_logs, self.open_folder,
                   self.start_series, self.stop_series)
        for pill, action in zip(pills, actions):
            pill.clicked.connect(action)
            header.add_second(pill)
        same_width(pills)
        header.second_row.addStretch(1)
        self.game_pill = GamePill()
        self.game_pill.fit(self.add_pill.minimumWidth(), header.second_row.spacing())
        header.second_row.insertWidget(0, self.game_pill, 100)     # its width before the empty end
        self.game_menu = QMenu(self)
        self.game_menu.setStyleSheet("QMenu { font-size:17px; font-weight:700; } QMenu::item { padding:10px 24px; }")
        self.game_menu.triggered.connect(lambda action: self.choose_game(action.data()))
        self.game_pill.setMenu(self.game_menu)

    def say(self, text: str, problem: bool = False) -> None:
        """What an action did, behind the speech bubble."""
        self.message_symbol.say(text, problem)

    def show_page(self, page: int) -> None:
        """Compare (0), Logs (1) or Run (2)."""
        self.tabs.setCurrentIndex(page)
        self._tab_shown(page)

    def _tab_shown(self, page: int) -> None:
        """The tab's own pills after the game's."""
        for number, pills in enumerate(self.own_pills):
            for pill in pills:
                pill.setVisible(number == page)

    # --- The pages ---------------------------------------------------------------------------------------------

    def _compare_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)       # in line with the header
        self.charts = QWidget()                     # what Save takes
        charts = QVBoxLayout(self.charts)
        charts.setContentsMargins(0, 0, 0, 0)
        self.bars, self.lines = Bars(), Lines()
        self.runs_info = InfoButton("", "What the bars show")
        self.lines_info = InfoButton("The slowest frame of every half second, in each system's middle run. Lower is "
                                     "smoother.", "What the lines show")
        self.symbols = (self.runs_info, self.lines_info)
        charts.addWidget(legend("Frames per second", self.runs_info))
        charts.addWidget(self.bars)
        charts.addWidget(legend("Frame time in ms", self.lines_info))
        charts.addWidget(self.lines, 1)
        layout.addWidget(self.charts, 1)
        return page

    def _logs_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        self.logs_info = InfoButton("Only checked logs count. A log runs from the game's start, so cut off its menus "
                                    "with View.", "Which logs count")
        layout.addWidget(heading("Recorded runs", self.logs_info)[0])
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().hide()
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self.show_pills)
        self.table.itemChanged.connect(self.checked)
        self.table.itemDoubleClicked.connect(lambda _item: self.view_log())
        layout.addWidget(self.table, 1)
        return page

    # --- The logs ----------------------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Reads the logs again; the window follows when they are read."""
        self.refresh_button.setEnabled(False)
        self.reader = _Reader(logs.files(self.bazzite, self.runs_folder), self.home, self.bazzite)
        self.reader.done.connect(self._read)
        if self.threaded:
            self.reader.start()
        else:
            self.reader.read()

    def _read(self, entries: list[logs.Entry]) -> None:
        if self.sender() is not self.reader:        # an older reading that ended late
            return
        self.refresh_button.setEnabled(True)
        self.show_logs(entries)
        self.say(self.message or ("" if entries else "No runs yet. Start a series on the Run tab."),
                 self.message_problem)
        self.message, self.message_problem = "", False

    def part(self, path: Path) -> tuple[float, float]:
        """The part of a log that counts, in seconds; (0, 0) is all of it."""
        try:
            start, end = (float(value) for value in str(self.settings.value(f"part/{path.name}", "0 0")).split())
        except ValueError:
            return 0.0, 0.0
        return start, end

    def counts(self, path: Path) -> bool:
        return self.settings.value(f"left_out/{path.name}") is None

    def show_logs(self, entries: list[logs.Entry]) -> None:
        self.entries = entries
        self.games = {}
        for entry in entries:
            if entry.log:
                self.games.setdefault(entry.game.lower(), entry.game)
        for profile in profiles.PROFILES:           # a game the Run tab knows, before its first run too
            self.games.setdefault(profile.title.lower(), profile.title)
        self.game_menu.clear()
        for key, game in self.games.items():
            self.game_menu.addAction(game.replace("&", "&&")).setData(key)
        self.choose_game(self.game if self.game in self.games else next(iter(self.games), ""))

    def choose_game(self, key: str) -> None:
        """The game of both pages. A log that cannot be used is listed with every game: whose it is, is not known."""
        self.game = key
        programs = sorted({entry.log.game for entry in self.entries if entry.log and entry.game.lower() == key})
        title = self.games.get(key, NO_GAME)
        self.game_pill.show_title(title)
        self.game_pill.setToolTip(f"{title}. The logs name it {' and '.join(programs)}." if programs else "")
        self.game_pill.setEnabled(bool(key))
        self.shown = [entry for entry in self.entries if not entry.log or entry.game.lower() == key]
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setRowCount(len(self.shown))
        for row, entry in enumerate(self.shown):
            self._show_row(row, entry)
        self.table.blockSignals(False)
        self.show_game()
        self.show_pills()
        self.run_page.show_game(title if profiles.for_title(title) else "")

    def _show_row(self, row: int, entry: logs.Entry) -> None:
        log = entry.log
        recorded = datetime.datetime.fromtimestamp(entry.path.stat().st_mtime) if entry.path.exists() else None
        times = frames.cut(log.times, *self.part(entry.path)) if log else []
        found = frames.stats(times)
        note = entry.problem or ("Cut" if any(self.part(entry.path)) else "")
        texts = (entry.game if log else entry.path.stem, log.system if log else "—",
                 f"{recorded:%d-%m-%Y %H:%M}" if recorded else "—", f"{frames.seconds(times):.0f}" if log else "—",
                 f"{found.avg:.1f}" if found else "—", note)
        for column, text in enumerate(texts):
            item = QTableWidgetItem(text)
            item.setToolTip(private(entry.path))
            self.table.setItem(row, column, item)
        first = self.table.item(row, 0)
        if log:
            first.setFlags(first.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            first.setCheckState(Qt.CheckState.Checked if self.counts(entry.path) else Qt.CheckState.Unchecked)

    def checked(self, item: QTableWidgetItem) -> None:
        if item.column() != 0:
            return
        key = f"left_out/{self.shown[item.row()].path.name}"
        if item.checkState() == Qt.CheckState.Checked:
            self.settings.remove(key)
        else:
            self.settings.setValue(key, "1")
        self.show_game()

    def selected(self) -> list[logs.Entry]:
        return [self.shown[index.row()] for index in self.table.selectionModel().selectedRows()]

    def show_pills(self) -> None:
        running = self.series is not None
        profile = profiles.for_title(self.games.get(self.game, ""))
        saved = self.resumable(profile) if profile and not running else None
        self.start_pill.setText("Resume" if saved else "Start")
        self.start_pill.caption.setText(f"{runner.left(saved)} runs left" if saved else f"{runner.RUNS} runs")
        discard = bool(self.saved) and not running
        self.stop_pill.setText("Discard" if discard else "Stop")
        self.stop_pill.caption.setText("The saved series" if discard else "Now" if self.waiting else "After this run")
        self.start_pill.setEnabled(not running and profile is not None)
        self.stop_pill.setEnabled(discard or running and (self.waiting or not self.series.stopping))
        self.game_pill.setEnabled(bool(self.game) and not running)
        chosen = self.selected()
        self.view_pill.setEnabled(len(chosen) == 1 and chosen[0].log is not None)
        self.edit_pill.setEnabled(len(chosen) == 1)
        self.folder_pill.setEnabled(len(chosen) == 1)
        self.delete_pill.setEnabled(bool(chosen))

    def view_log(self) -> None:
        chosen = self.selected()
        if len(chosen) != 1 or chosen[0].log is None:
            return
        path = chosen[0].path
        dialog = LogDialog(chosen[0].log, chosen[0].game, *self.part(path), self)
        if dialog.exec() != LogDialog.DialogCode.Accepted:
            return
        start, end = dialog.part()
        if start or end:
            self.settings.setValue(f"part/{path.name}", f"{start:.1f} {end:.1f}")
        else:
            self.settings.remove(f"part/{path.name}")
        self.show_logs(self.entries)

    def edit_log(self) -> None:
        if chosen := self.selected():
            open_path(chosen[0].path)

    def open_folder(self) -> None:
        if chosen := self.selected():
            show_in_folder(chosen[0].path)

    def delete_logs(self) -> None:
        items = [keep.Item(str(entry.path), entry.path.name, (entry.path,)) for entry in self.selected()]
        if not items or KeepDialog("Delete logs", items, self).exec() != KeepDialog.DialogCode.Accepted:
            return
        gone = keep.chosen(items)
        failed = keep.delete([path for item in gone for path in item.paths])
        for item in gone:
            if not item.paths[0].exists():
                self.settings.remove(f"part/{item.label}")
                self.settings.remove(f"left_out/{item.label}")
        self.message = f"Not deleted: {private(', '.join(failed))}" if failed else ""
        self.message_problem = bool(failed)
        self.refresh()

    # --- The series ---------------------------------------------------------------------------------------------

    def start_series(self) -> None:
        """Start, or Resume a saved series of this game."""
        profile = profiles.for_title(self.games.get(self.game, ""))
        if profile is None or self.series is not None:
            return
        saved = self.resumable(profile)
        if not saved:
            runner.forget(self.runs_folder)
        self.run_page.reset(saved)
        self.series = runner.Series(profile, self.machine, self.runs_folder, saved)
        self.series.hand.connect(self.ask_hand)
        self.series.checked.connect(self.run_page.show_board)
        self.series.ran.connect(self.run_page.show_run)
        self.series.measured.connect(self.run_page.show_measured)
        self.series.ran.connect(lambda _run, state, *_rest: state != "Waiting" and self.hand_done())
        self.series.said.connect(self.say)
        self.series.done.connect(self._series_done)
        self.exit_keys = False                      # Esc meant for the game never closes the app mid-series
        self.show_pills()
        self.series.start(self.threaded)

    def stop_series(self) -> None:
        """Stop after this run. A series that waits for a hand has no run going on: it ends now, and the game with it.
        Without a series, Discard the saved one: its runs that count stay with the logs."""
        if self.series is not None and self.waiting:
            self.series.abandon()
            self.say("The series stops now.")
        elif self.series is not None:
            self.series.stop_after_this_run()
            self.say("The series stops after this run.")
        elif self.saved:
            runner.forget(self.runs_folder)
            self.saved = None
            self.run_page.reset()
            self.say("The saved series is discarded. Its runs stay on Logs.")
        self.show_pills()

    def resumable(self, profile: profiles.Profile) -> dict | None:
        """The saved series when it is this game's and has runs left."""
        saved = self.saved
        return saved if saved and saved.get("game") == profile.title and runner.left(saved) else None

    def ask_hand(self, text: str) -> None:
        """A sound and a notification; nothing opens over the game (owner, 18-12-2026)."""
        self.waiting = True
        self.show_pills()
        self.hand_alert.start(text)

    def hand_done(self) -> None:
        self.hand_alert.stop()
        if self.waiting:
            self.waiting = False
            self.show_pills()

    def _series_done(self, finished: bool, text: str) -> None:
        self.hand_done()
        self.series = None
        self.exit_keys = True
        self.saved = runner.load(self.runs_folder)
        self.message = text if finished else f"Stopped: {text}"
        self.message_problem = not finished
        self.refresh()                              # its runs, on Compare and Logs

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.series is not None:
            self.series.cancelled = True            # the game is left as it is
        self.hand_done()
        super().closeEvent(event)

    # --- The comparison ----------------------------------------------------------------------------------------

    def runs(self) -> dict[str, list[list[float]]]:
        """The chosen game's frame times, by system: the logs that count, each cut to its part."""
        found: dict[str, list[list[float]]] = {system: [] for system in frames.SYSTEMS}
        for entry in self.entries:
            if entry.log and entry.game.lower() == self.game and self.counts(entry.path):
                times = frames.cut(entry.log.times, *self.part(entry.path))
                if len(times) >= frames.MIN_FRAMES:
                    found[entry.log.system].append(times)
        return found

    def show_game(self) -> None:
        runs = self.runs()
        self.stats = {system: [frames.stats(times) for times in found] for system, found in runs.items()}
        self.bars.show_stats(self.stats)
        self.lines.show_times({system: frames.middle(found) for system, found in runs.items()})
        counted = " and ".join(f"{len(found)} {system}" for system, found in runs.items())
        few = any(len(found) < 3 for found in runs.values())
        self.runs_info.set_text(f"The median of {counted} runs. The white line runs from the worst run to the best."
                                + (" Record at least 3 runs on each." if few else ""))
        self.save_pill.setEnabled(any(self.stats.values()))

    def add_bazzite(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "The folder with the Bazzite runs", str(self.home))
        if not folder:
            return
        added = logs.add_bazzite(Path(folder), self.bazzite)
        self.message = (f"{added} Bazzite {'run' if added == 1 else 'runs'} added." if added else
                        "No new Bazzite runs in that folder.")
        self.refresh()

    def picture(self) -> bytes:
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        without(self.charts, self.symbols).save(buffer, "WEBP")
        return bytes(buffer.data())

    def save_report(self) -> None:
        game = self.games[self.game]
        name, _filter = QFileDialog.getSaveFileName(self, "Save the comparison", str(self.home / f"{game}.html"),
                                                    "Page (*.html)")
        if not name:
            return
        kernels = sorted({e.log.kernel for e in self.entries if e.log and e.log.kernel and self.counts(e.path)
                          and e.game.lower() == self.game})
        try:
            Path(name).write_text(report.page(game, self.stats, kernels, self.picture()), encoding="utf-8")
        except OSError as error:
            self.say(f"Not saved: {private(error.strerror or str(error))}", problem=True)
            return
        self.say(f"Saved as {private(name)}")
