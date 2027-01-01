# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, full screen in the portal's look as Win Game Loader (owner, 20-12-2026), on core's FullWindow. Benchmark runs a
game's own benchmark, Previous shows its earlier series, Runs lists every run that counts, Compare shows a game's runs on both
systems, Logs lists the files they come from, and Driver shows what a new GPU driver changed. The games are
in boxes over the pages, and the chosen one counts for all pages. Every log counts until it is unchecked. Which logs count
and which part of each are the app's settings, so no log file is changed. The logs are read off the GUI thread: an hour of
play is a file of some 20 MB."""

from __future__ import annotations

import datetime
import logging
import threading
from pathlib import Path

from PyQt6.QtCore import QBuffer, QFileInfo, QIODevice, QObject, Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (QAbstractItemView, QFileDialog, QFileIconProvider, QFrame, QHBoxLayout, QHeaderView, QScrollArea,
                             QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from bc250_core import applog, instance, keep
from bc250_core.full import before, design, glyphs, popups
from bc250_core.full.view import GameBox, InfoSymbol, PageButton, SymbolButton
from bc250_core.full.window import EVERY, FullWindow
from bc250_core.keep_dialog import KeepDialog
from bc250_core.picture_dialog import PictureDialog, share_folder
from bc250_core.platform import open_path, private, show_in_folder
from bc250_core.programs import STEAM
from bc250_core.widgets import InfoButton, about

from . import (APP_ID, APP_NAME, INFO, LOGO_PATH, __version__, board, frames, games, history, logs, measures, names, profiles,
               driver_bench, ready, report, runner, well_known)
from .charts import Bars, Lines, heading, legend, set_heading, titled, without
from .driver_page import DriverPage
from .hand import HandAlert
from .log_dialog import LogDialog
from .run_page import RunPage
from .tables import PreviousPage, RunsPage, Shown

WIKI = "https://robertotorino.github.io/bc250-windows/apps/benchmark/"
ABOUT = ("Runs a game's own benchmark on Windows, and compares it with the same game on Bazzite. The Bazzite runs come "
         "from BC-250 Game Benchmark.<br><b>1% low</b> is the frame rate of the slowest 1% of the frames. "
         "Both systems' numbers come from the same math.<br><b>Within run spread</b> means that the runs of the two systems "
         "overlap. The difference may be chance.<br><b>Driver</b> tests the GPU driver itself. It shows what a new driver "
         f'made faster or slower.<br><a href="{WIKI}">The wiki</a> says how to record a run.')
COLUMNS = ("Game", "System", "Recorded", "Seconds", "Average", "Note")
UBISOFT = "upc.exe"                             # Ubisoft Connect, as core's programs.LAUNCHERS has it
NO_GAME = "None recorded yet"
ASK_KEY = "ask_before_game"                     # whether to ask what to close, as Win Game Loader
BASELINE_KEY = "driver_baseline"                # the driver result the others are compared with, by its file
PAGES = ("Benchmark", "Previous", "Runs", "Compare", "Logs", "Driver")
BENCHMARK, PREVIOUS, RUNS, COMPARE, LOGS, DRIVER = range(len(PAGES))
CHART_SIZE, HEADING_FONT, TABLE_FONT, TABLE_ROW = 1.3, 22, 20, 42      # at full size: a chart is so many times as large
ROWS, ROW_HIGH = 6, 76                          # of the logs to delete, before they scroll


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


class _Checker(QObject):
    """The board's settings looked at in a thread of its own: Windows takes a second or two. done carries what is wrong."""

    done = pyqtSignal(object)

    def __init__(self, machine: runner.Machine) -> None:
        super().__init__()
        self.machine = machine

    def start(self) -> None:
        threading.Thread(target=self.check, daemon=True).start()

    def check(self) -> None:
        self.done.emit(self.machine.check())


class MainWindow(FullWindow):
    FULL_WIDTH = 1900                               # the Benchmark page's cards

    def __init__(self, home: Path | None = None, bazzite: Path | None = None, threaded: bool = True,
                 runs: Path | None = None, machine: runner.Machine | None = None,
                 tool: driver_bench.Tool | None = None) -> None:
        super().__init__(INFO, WIKI)
        self.home, self.bazzite, self.threaded = home or Path.home(), bazzite or logs.bazzite_folder(), threaded
        self.runs_folder = runs or logs.runs_folder()
        self.machine = machine or runner.Machine(self.home)     # what a series does on the board; tests bring their own
        self.series: runner.Series | None = None
        self.tool = tool or driver_bench.Tool()
        self.bench: driver_bench.Bench | None = None            # the Driver page's test, while it runs
        self.hand_alert = HandAlert(self)
        self.preparing = False                      # the settings are looked at, or programs close, before a series
        self.checker: _Checker | None = None        # kept alive until its thread reports
        self.next: profiles.Profile | None = None   # the game whose series starts when the settings are right
        self.wrong: list[str] = []                  # settings that are not right, and the user starts anyway
        self.waiting = False                        # the series waits for the benchmark to be started by hand
        self.leaving = False                        # Exit during a series: the window closes once the game is ended
        self.entries: list[logs.Entry] = []
        self.shown: list[logs.Entry] = []
        self.shown_runs: list[Shown] = []           # the runs that count, as Runs shows them
        self.stats: dict[str, list[frames.Stats]] = {}
        self.reader: _Reader | None = None          # kept alive until its thread reports
        self.games: dict[str, str] = {}             # the games of the logs, the newest log's first: key and title
        self.boxes: dict[str, GameBox] = {}
        self.ended: dict[str, str] = {}             # what the last series of a game came to, by its key
        self.game = ""                              # the chosen one's key
        self.page = BENCHMARK
        self.after_reading = ""                     # what the window says after the next reading
        self.opened = False                         # the first reading gives the chosen game the focus
        self._build()
        self.machine.restore()                                      # what a series that was cut off had changed
        self.saved = runner.load(self.runs_folder)                  # a series to resume
        if restarted := runner.after_restart(self.runs_folder, self.machine):
            self.saved = restarted
            self.after_reading = (f"The board restarted during a series. What Windows logged about it is in "
                                  f"{private(self.runs_folder / restarted['restarted'])}. Play goes on with the series.")
            applog.shown(self.after_reading, logging.WARNING)
        self.run_page.reset(self.saved)
        if scene := driver_bench.left_over(self.runs_folder / driver_bench.FOLDER):
            self.after_reading = f"The board went down during the last driver test, in {scene}."
            applog.shown(self.after_reading, logging.WARNING)
        self.start_looking()
        self.refresh()
        self.show_page(BENCHMARK)
        self.tick()
        self.resize(1280, 800)

    def _build(self) -> None:
        self.play_button = SymbolButton(glyphs.play, "Play")                    # its tooltip says which: show_buttons()
        self.stop_button = SymbolButton(glyphs.stop, "Stop")
        self.add_button = SymbolButton(glyphs.add, "Add: copy the runs of BC-250 Game Benchmark on Bazzite from a folder")
        self.refresh_button = SymbolButton(glyphs.refresh, "Refresh: read the logs again")
        self.print_button = SymbolButton(glyphs.camera, "Print: a picture of the graphs, to save, copy or share")
        self.info_button = InfoSymbol(about(APP_NAME, __version__, ABOUT))
        self.log_button = SymbolButton(glyphs.log, "Log: every step of the series, with its time")
        self.exit_button = SymbolButton(glyphs.leave, "Exit: end the game of a series, and close")
        self.save_button = SymbolButton(glyphs.save, "Save: the comparison as a page for a browser")
        self.view_button = SymbolButton(glyphs.view, "View: show the log and choose the part that counts")
        self.edit_button = SymbolButton(glyphs.edit, "Edit: open the log in your text editor")
        self.delete_button = SymbolButton(glyphs.delete, "Delete: choose which of the selected logs to delete")
        self.folder_button = SymbolButton(glyphs.folder, "Folder: show the log in its folder")
        self.own_buttons = ((), (), (), (self.save_button,),
                            (self.view_button, self.edit_button, self.delete_button, self.folder_button), ())
        for button, action in ((self.play_button, self.start), (self.stop_button, self.stop),
                               (self.add_button, self.add_bazzite), (self.refresh_button, self.refresh),
                               (self.print_button, self.print_graphs), (self.log_button, self.open_log),
                               (self.exit_button, self.exit), (self.save_button, self.save_report),
                               (self.view_button, self.view_log), (self.edit_button, self.edit_log),
                               (self.delete_button, self.delete_logs), (self.folder_button, self.open_folder)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        row = [self.play_button, self.stop_button, self.add_button, self.refresh_button, self.print_button,
               self.info_button, self.log_button, self.exit_button]
        row += [button for buttons in self.own_buttons for button in buttons]
        self.page_buttons = [PageButton(name) for name in PAGES]
        for number, button in enumerate(self.page_buttons):
            button.clicked.connect(lambda _checked=False, number=number: self.show_page(number))

        self.box_row = QHBoxLayout()
        self.box_row.setContentsMargins(0, 0, 0, 0)
        self.box_row.addStretch(1)
        boxes = QWidget()
        boxes.setLayout(self.box_row)
        self.box_area = self._scroll(boxes)
        self.box_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.run_page, self.previous_page, self.runs_page = RunPage(), PreviousPage(), RunsPage()
        self.driver_page = DriverPage()
        self.driver_page.moved.connect(self.moved)
        self.driver_page.baseline.clicked.connect(self.keep_baseline)
        self.pages = QStackedWidget()
        for page in (self._scroll(self.run_page), self._scroll(self.previous_page), self.runs_page,
                     self._scroll(self._compare_page()), self._logs_page(), self._scroll(self.driver_page)):
            self.pages.addWidget(page)
        self.headings += [self.previous_page.heading, self.runs_page.heading]
        self.tables = (self.previous_page.table, self.runs_page.table, self.table)
        contents = QWidget()
        self.contents = QVBoxLayout(contents)
        self.contents.setContentsMargins(0, 0, 0, 0)
        self.contents.addWidget(self.box_area)
        self.contents.addWidget(self.pages, 1)
        self.build(row, contents, self.page_buttons)

    @staticmethod
    def _scroll(widget: QWidget) -> QScrollArea:
        area = QScrollArea()
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        area.setWidgetResizable(True)
        area.setWidget(widget)
        return area

    # --- The window --------------------------------------------------------------------------------------------

    def first(self) -> QWidget:
        return self.boxes.get(self.game, self.refresh_button)

    def rescale(self, px) -> None:
        self.contents.setSpacing(px(design.ROW_GAP))
        self.box_row.setSpacing(px(design.GAP))
        for box in self.boxes.values():
            box.set_scale(self.scale)
        self._fit_boxes()
        self.run_page.rescale(px)
        self.previous_page.rescale(px)
        self.driver_page.rescale(px)
        for chart in (self.bars, self.lines):
            chart.set_size(CHART_SIZE * self.scale)
        self.lines.setMinimumHeight(px(150))                    # both charts fit a 1080p screen
        for part in self.headings:
            set_heading(part, px(HEADING_FONT))
        for table in self.tables:
            table.setStyleSheet(f"QTableWidget, QHeaderView::section {{ font-size:{px(TABLE_FONT)}px; }}")
            table.verticalHeader().setDefaultSectionSize(px(TABLE_ROW))

    def _fit_boxes(self) -> None:
        """Large boxes over the runs, small ones over the charts and the logs, which need the room."""
        box = design.BOX_MEDIUM if self.page == BENCHMARK else design.BOX_SMALL
        for game in self.boxes.values():
            game.set_box(box)
        scroll = self.box_area.horizontalScrollBar().sizeHint().height()
        wide = len(self.boxes) * round((box.w + design.GAP) * self.scale) > self.width() - 2 * round(design.MARGIN * self.scale)
        self.box_area.setFixedHeight(round(box.h * (self.scale or 1.0)) + (scroll if wide else 0))

    def step_page(self, step: int) -> None:
        """The controller's LB and RB."""
        self.show_page((self.page + step) % len(PAGES))

    def portal_stays_closed(self) -> str:
        """The portal is closed for a series, so it is not opened during one."""
        return "The portal stays closed during a series." if self.series is not None or self.preparing else ""

    def pad_button(self, name: str) -> None:
        super().pad_button(name)
        if name == "y" and (self.series is not None or self.bench is not None):         # never Discard, which the same symbol does without a series
            self.stop_button.click()

    def show_page(self, page: int) -> None:
        """One of PAGES, by its number, with the page's own symbols at the end of the row."""
        self.page = page
        self.pages.setCurrentIndex(page)
        for number, button in enumerate(self.page_buttons):
            button.set_lit(number == page)
        for number, buttons in enumerate(self.own_buttons):
            for button in buttons:
                button.setVisible(number == page)
        for button in (self.add_button, self.refresh_button, self.print_button):    # of the games' runs, as the boxes are
            button.setVisible(page != DRIVER)
        self.box_area.setVisible(page != DRIVER)
        self._fit_boxes()
        self.show_buttons()

    # --- The pages ---------------------------------------------------------------------------------------------

    def _compare_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)       # in line with the header
        self.charts = QWidget()                     # what Save and the camera take
        charts = QVBoxLayout(self.charts)
        charts.setContentsMargins(0, 0, 0, 0)
        self.bars, self.lines = Bars(), Lines()
        self.runs_info = InfoButton("", "What the bars show")
        self.lines_info = InfoButton("The slowest frame of every half second, in each system's middle run. Lower is "
                                     "smoother.", "What the lines show")
        self.chart_symbols = (self.runs_info, self.lines_info)      # not in a picture
        self.headings = [legend("Frames per second", self.runs_info), legend("Frame time in ms", self.lines_info)]
        charts.addWidget(self.headings[0])
        charts.addWidget(self.bars)
        charts.addWidget(self.headings[1])
        charts.addWidget(self.lines, 1)
        layout.addWidget(self.charts, 1)
        return page

    def _logs_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        self.logs_info = InfoButton("Only checked logs count. A log runs from the game's start, so cut off its menus "
                                    "with View.", "Which logs count")
        self.headings.append(heading("Recorded runs", self.logs_info)[0])
        layout.addWidget(self.headings[-1])
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().hide()
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self.show_buttons)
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
        self.say(self.after_reading or ("" if entries else "No runs yet. Choose a game, then press Play."))
        self.after_reading = ""
        self.show_driver()
        if not self.opened:
            self.opened = True
            self.first().setFocus()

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
        for profile in profiles.PROFILES:           # a game the Benchmark page knows, before its first run too
            self.games.setdefault(profile.title.lower(), profile.title)
        self._show_boxes()
        self.choose_game(self.game if self.game in self.games else next(iter(self.games), ""))

    def _show_boxes(self) -> None:
        if list(self.boxes) == list(self.games):
            return
        for box in self.boxes.values():
            self.box_row.removeWidget(box)
            box.hide()
            box.deleteLater()
        self.boxes = {}
        for number, (key, title) in enumerate(self.games.items()):
            profile = profiles.for_title(title)
            source = games.source(self.home, profile) if profile else "Recorded"
            box = self.boxes[key] = GameBox(title, source, self._picture(profile))
            box.set_scale(self.scale or 1.0)
            box.moved.connect(self.moved)
            box.chosen.connect(lambda key=key: self.choose_game(key))
            box.play.connect(lambda key=key: self.play(key))
            self.box_row.insertWidget(number, box)
        self._fit_boxes()

    def _picture(self, profile: profiles.Profile | None) -> QIcon:
        found = games.picture(profile) if profile else None
        if found and found.suffix == ".ico":                    # GOG's own: every size is in it
            return QIcon(str(found))
        if found and found.suffix == ".exe":                    # Ubisoft Connect keeps no picture beside the game
            return QFileIconProvider().icon(QFileInfo(str(found)))
        picture = QPixmap(str(found)) if found else QPixmap()
        if picture.height() > picture.width():                  # Steam's portrait: its upper part, as a square
            picture = picture.copy(0, round(picture.height() * 0.12), picture.width(), picture.width())
        return QIcon(picture) if not picture.isNull() else QIcon(str(LOGO_PATH))

    def play(self, key: str) -> None:
        """The chosen game once more: its benchmark, on the page that shows it."""
        self.choose_game(key)
        if self.page == BENCHMARK:
            self.start_series()

    def choose_game(self, key: str) -> None:
        """The game of all pages. A log that cannot be used is listed with every game: whose it is, is not known."""
        if (self.series is not None or self.preparing) and key != self.game:        # its runs are on the Benchmark page
            return
        self.game = key
        programs = sorted({entry.log.game for entry in self.entries if entry.log and entry.game.lower() == key})
        title = self.games.get(key, NO_GAME)
        for other, box in self.boxes.items():
            box.set_selected(other == key)
        if key in self.boxes:
            self.boxes[key].setToolTip(f"{title}. The logs name it {' and '.join(programs)}." if programs else title)
        self.shown = [entry for entry in self.entries if not entry.log or entry.game.lower() == key]
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setRowCount(len(self.shown))
        for row, entry in enumerate(self.shown):
            self._show_row(row, entry)
        self.table.blockSignals(False)
        self.show_game()
        self.show_buttons()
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
        name = self.shown[item.row()].path.name
        key = f"left_out/{name}"
        if item.checkState() == Qt.CheckState.Checked:
            self.settings.remove(key)
            applog.change(f"Counts on Compare: {name}")
        else:
            self.settings.setValue(key, "1")
            applog.change(f"Left out of Compare: {name}")
        self.show_game()

    def selected(self) -> list[logs.Entry]:
        return [self.shown[index.row()] for index in self.table.selectionModel().selectedRows()]

    def show_buttons(self) -> None:
        running = self.series is not None
        profile = profiles.for_title(self.games.get(self.game, ""))
        saved = self.resumable(profile) if profile else None
        idle = not running and not self.preparing and self.bench is None
        self.play_button.set_lit(self.page == DRIVER or not self.asks())     # no question first: Windows asks right away
        if self.page == DRIVER:
            self.play_button.setEnabled(idle)
            self.play_button.setToolTip("Start: choose what to test, and test the driver")
            self.stop_button.setEnabled(self.bench is not None and not self.bench.stopping)
            self.stop_button.setToolTip("Stop: end the driver test after this run")
            self.log_button.setEnabled((self.runs_folder / runner.STEPS).is_file())
            return
        self.play_button.setEnabled(idle and profile is not None)
        self.play_button.setToolTip(f"Resume: {runner.left(saved)} runs left" if saved and not running else
                                    f"Start: run the game's own benchmark {runner.RUNS} times")
        self.stop_button.setEnabled(self.bench is not None and not self.bench.stopping or running and (self.waiting or not self.series.stopping) or
                                    not running and not self.preparing and bool(self.saved))
        self.stop_button.setToolTip("Discard: forget the saved series. Its runs stay" if self.saved and not running else
                                    "Stop: end the driver test after this run" if self.bench is not None else
                                    "Stop: end the series and the game now" if self.waiting else
                                    "Stop: end the series after this run")
        self.add_button.setEnabled(not running)
        self.log_button.setEnabled((self.runs_folder / runner.STEPS).is_file())
        compared = any(self.stats.values())
        self.print_button.setEnabled(compared and self.page == COMPARE)
        self.save_button.setEnabled(compared)
        chosen = self.selected()
        self.view_button.setEnabled(len(chosen) == 1 and chosen[0].log is not None)
        self.edit_button.setEnabled(len(chosen) == 1)
        self.folder_button.setEnabled(len(chosen) == 1)
        self.delete_button.setEnabled(bool(chosen))
        for key, box in self.boxes.items():
            own = profiles.for_title(self.games[key])
            left = self.resumable(own) if own else None
            goes = running and key == self.game
            box.set_state("Running" if goes else "Only compared" if own is None else
                          f"Stopped: {runner.left(left)} runs left" if left else self.ended.get(key, "Ready"), goes)

    def view_log(self) -> None:
        chosen = self.selected()
        if len(chosen) != 1 or chosen[0].log is None:
            return
        path = chosen[0].path
        dialog = LogDialog(chosen[0].log, chosen[0].game, *self.part(path), self)
        dialog.resize(popups.px(1500), popups.px(860))
        if popups.ask(dialog) != LogDialog.DialogCode.Accepted:
            return
        start, end = dialog.part()
        if start or end:
            self.settings.setValue(f"part/{path.name}", f"{start:.1f} {end:.1f}")
            applog.change(f"The part that counts of {path.name}: {start:.1f} s to {f'{end:.1f} s' if end else 'its end'}")
        else:
            self.settings.remove(f"part/{path.name}")
            applog.change(f"The part that counts of {path.name}: all of it")
        self.show_logs(self.entries)

    def edit_log(self) -> None:
        if chosen := self.selected():
            open_path(chosen[0].path)

    def open_folder(self) -> None:
        if chosen := self.selected():
            show_in_folder(chosen[0].path)

    def delete_logs(self) -> None:
        items = [keep.Item(str(entry.path), entry.path.name, (entry.path,)) for entry in self.selected()]
        if not items:
            return
        high = popups.px(ROWS * ROW_HIGH) if len(items) > ROWS else 0
        if popups.ask(KeepDialog("Delete logs", items, self, high=high)) != KeepDialog.DialogCode.Accepted:
            return
        gone = keep.chosen(items)
        if gone:
            applog.action(f"Delete logs: {', '.join(item.label for item in gone)}")
        failed = keep.delete([path for item in gone for path in item.paths])
        if done := sum(not item.paths[0].exists() for item in gone):
            applog.result(f"{done} {'log' if done == 1 else 'logs'} deleted.")
        for item in gone:
            if not item.paths[0].exists():
                self.settings.remove(f"part/{item.label}")
                self.settings.remove(f"left_out/{item.label}")
        self.after_reading = f"Not deleted: {private(', '.join(failed))}" if failed else ""
        applog.shown(self.after_reading, logging.ERROR)
        self.refresh()

    # --- The driver test ----------------------------------------------------------------------------------------

    def start(self) -> None:
        """Play: the driver test on its own page, the chosen game's series on the others."""
        if self.page == DRIVER:
            self.choose_tests()
        else:
            self.start_series()

    def stop(self) -> None:
        if self.bench is None:
            self.stop_series()
            return
        applog.action("Stop the driver test")
        self.bench.stop()
        self.say("The driver test stops after this run.")
        self.show_buttons()

    def choose_tests(self) -> None:
        """Play asks which tests to run (owner, 29-12-2026). One that is not installed is named, and cannot be chosen."""
        if self.bench is not None or self.series is not None or self.preparing:
            return
        menu = popups.Menu(self)
        there = tuple(key for key in driver_bench.ALL if self.tool.installed(key))
        names = {driver_bench.OURS: "Parts of the driver", **{test.key: test.name for test in well_known.TESTS}}
        for name, chosen in (("All tests" if len(there) == len(driver_bench.ALL) else "All that are installed", there),
                             *((names[key], (key,)) for key in (driver_bench.OURS, *(test.key for test in well_known.TESTS)))):
            ready_ = all(key in there for key in chosen)
            minutes = round(driver_bench.seconds(chosen) / 60)
            menu.add(glyphs.play, f"{name}, {f'about {minutes} minutes' if ready_ else 'not installed'}",
                     lambda chosen=chosen: self.start_driver(chosen)).setEnabled(ready_)
        menu.open_under(self.play_button)

    def start_driver(self, chosen: tuple[str, ...] = driver_bench.ALL) -> None:
        if self.bench is not None or self.series is not None or self.preparing:
            return
        if open_ := [profile.title for profile in profiles.PROFILES if self.machine.running(profile.program)]:
            self.say(f"Close {open_[0]} first. A game takes the GPU from the driver test.")
            return
        if others := self.tool.in_the_way(chosen):
            applog.result(f"No driver test: {others}", logging.WARNING)
            self.say(others)
            return
        applog.action(f"Start the driver test: {', '.join(chosen)}")
        self.bench = driver_bench.Bench(self.runs_folder / driver_bench.FOLDER, self.tool, chosen)
        self.say("")                                # the page's own top card says how far it is
        self.bench.running.connect(self.driver_page.show_running)
        self.driver_page.show_running("Looking at the board", 0, 1)
        self.bench.done.connect(self._driver_done)
        self.exit_keys = False
        self.timer.stop()                           # looking at the board takes time from the scenes
        self.close_sensors()
        self.show_buttons()
        self.bench.start(self.threaded)

    def tick(self) -> None:
        if self.bench is None:                      # the focus that comes back starts the timer again
            super().tick()

    def _driver_done(self, result: driver_bench.Result | None, text: str) -> None:
        self.bench = None
        self.exit_keys = True
        if self.leaving:
            self.close()
            return
        self.timer.start(EVERY)
        self.show_driver()
        if result is not None:
            self.driver_page.show_done()
            applog.result("The driver test is done.")
        instance.raise_window(self)                 # 3DMark and the browser were in front of it, also after a test that failed
        self.say(text, logging.INFO if not text or text.startswith("Stopped") else logging.ERROR)
        self.show_buttons()
        self.play_button.setFocus()

    def show_driver(self) -> None:
        self.driver_page.show_results(driver_bench.load(self.runs_folder / driver_bench.FOLDER),
                                      str(self.settings.value(BASELINE_KEY, "")), history.load(self.runs_folder))

    def keep_baseline(self) -> None:
        if (result := self.driver_page.new) is None:
            return
        self.settings.setValue(BASELINE_KEY, result.name)
        self.settings.sync()
        applog.change(f"The driver baseline: {result.driver}, {result.name}")
        self.driver_page.baseline.show_kept(True)
        self.play_button.setFocus()                 # a gray button cannot have it
        self.say("Kept. The app compares every later driver test with this one.")
        self.show_buttons()

    # --- The series ---------------------------------------------------------------------------------------------

    def start_series(self) -> None:
        """Start, or Resume a saved series of this game. First a look at the board's settings (owner, 20-12-2026)."""
        profile = profiles.for_title(self.games.get(self.game, ""))
        if profile is None or self.series is not None or self.preparing or self.bench is not None:
            return
        self.preparing, self.next = True, profile
        applog.action(f"{'Resume' if self.resumable(profile) else 'Start'} a series: {profile.title}")
        self.show_buttons()
        self.say("Looking at the settings and the GPU's speed. After a restart, this takes 10 seconds.")
        self.checker = _Checker(self.machine)
        self.checker.done.connect(self._settings_checked)
        if self.threaded:
            self.checker.start()
        else:
            self.checker.check()

    def _settings_checked(self, wrong: list[str]) -> None:
        """No series with a wrong setting, unless the user wants it, such as for a test of that setting."""
        profile, self.next, self.preparing = self.next, None, False
        if self.closed or profile is None:
            return
        self.wrong = wrong
        for line in wrong:
            applog.result(f"Not ready: {line}", logging.WARNING)
        self.show_buttons()
        self.say("")
        if wrong and not popups.confirm(self, "Not ready for a benchmark", "\n".join(wrong), "Start anyway"):
            self.say(f"Not started. {wrong[0]}" + (f" And {len(wrong) - 1} more." if len(wrong) > 1 else ""))
            return
        self.ask_to_close(profile)

    def ask_to_close(self, profile: profiles.Profile) -> None:
        """The question what to close and to stop (owner, 20-12-2026). Every row that a fair series needs is checked again
        each time: a row left out for one test stayed out of the next series unseen (20-12-2026)."""
        steps = self.machine.steps()
        if not self.asks():
            self.run_series(profile, {step.key for step in steps if step.closes})
            return
        listed = before.found()
        starter = UBISOFT if profile.ubisoft else STEAM if games.gog_game(profile) is None else ""
        listed = [program for program in listed if program.key != starter]      # it starts this game, so it stays open
        if any(step.key == ready.PORTAL for step in steps):     # the portal has a row of its own
            listed = [program for program in listed if program.key != ready.PORTAL_PROGRAM]
        listed += steps
        for program in listed:
            if program.closes:
                self.settings.remove(before.KEY + program.key)
        if not any(before.checked(program, self.settings) for program in listed):
            self.run_series(profile)
            return
        dialog = before.CheckDialog(profile.title, listed, self.settings, self, "Start benchmark")
        answer = popups.ask(dialog)
        applog.answered(f"{dialog.windowTitle()}:", "Start benchmark" if answer == before.CLOSE else "Cancel")
        if answer == before.CLOSE:
            chosen = dialog.chosen()
            self.preparing = True
            self.show_buttons()
            keys = {program.key for program in chosen if not program.pids}      # the series does these itself
            before.close_then(self, [program for program in chosen if program.pids], lambda: self.run_series(profile, keys))

    def asks(self) -> bool:
        return self.settings.value(ASK_KEY, True, type=bool)

    def set_asks(self, on: bool) -> None:
        self.settings.setValue(ASK_KEY, on)
        self.settings.sync()
        applog.change(f"Ask before a benchmark: {'on' if on else 'off'}")
        self.show_buttons()

    def fill_menu(self, menu: popups.Menu) -> None:
        menu.add(glyphs.ask, "Ask before a benchmark", lambda: self.set_asks(not self.asks()), on=self.asks())

    def run_series(self, profile: profiles.Profile, keys: set[str] | None = None) -> None:
        self.preparing = False
        saved = self.resumable(profile)
        if not saved:
            runner.forget(self.runs_folder)
        self.run_page.reset(saved)
        self.series = runner.Series(profile, self.machine, self.runs_folder, saved, keys, self.wrong)
        self.series.starting.connect(self.step_aside)
        self.series.hand.connect(self.ask_hand)
        self.series.checked.connect(self.run_page.show_board)
        self.series.ran.connect(self.run_page.show_run)
        self.series.measured.connect(self.run_page.show_measured)
        self.series.ran.connect(lambda _run, state, *_rest: state != "Waiting" and self.hand_done())
        self.series.said.connect(self.say)
        self.series.done.connect(self._series_done)
        self.exit_keys = False                      # Esc meant for the game never closes the app mid-series
        self.show_buttons()
        self.series.start(self.threaded)

    def stop_series(self) -> None:
        """Stop after this run. A series that waits for a hand has no run going on: it ends now, and the game with it.
        Without a series, Discard the saved one: its runs that count stay with the logs."""
        if self.series is not None or self.saved:
            applog.action("Stop the series" if self.series is not None else f"Discard the saved series: {self.saved.get('game')}")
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
        self.show_buttons()

    def resumable(self, profile: profiles.Profile) -> dict | None:
        saved = self.saved
        return saved if saved and saved.get("game") == profile.title and runner.left(saved) else None

    def open_log(self) -> None:
        if not open_path(self.runs_folder / runner.STEPS):
            self.say("Windows did not open the log.", logging.ERROR)

    def exit(self) -> None:
        """Ends the game of a series, and closes. Close leaves the game running."""
        if self.bench is not None:
            applog.action("Exit during the driver test")
            self.leaving = True
            self.bench.stop()
            self.say("The app closes after this run.")
            return
        if self.series is None:
            self.close()
            return
        applog.action("Exit during a series")
        self.leaving = True
        self.say("The app ends the game and then closes.")
        self.series.abandon()

    def ask_hand(self, text: str) -> None:
        """A sound and a notification; nothing opens over the game (owner, 18-12-2026)."""
        self.waiting = True
        self.say(text)
        self.show_buttons()
        self.hand_alert.start(text)

    def hand_done(self) -> None:
        self.hand_alert.stop()
        if self.waiting:
            self.waiting = False
            self.show_buttons()

    def _series_done(self, finished: bool, text: str) -> None:
        self.hand_done()
        by_hand = self.series is not None and self.series.abandoned
        said = text if finished else f"Stopped: {text}"
        applog.shown(said, logging.INFO if finished or by_hand else logging.ERROR)     # the window says it after the reading
        self.series = None
        self.exit_keys = True
        self.saved = runner.load(self.runs_folder)
        if self.leaving:
            self.close()
            return
        self.come_back()
        self.first().setFocus()                     # it went to the next symbol when Play turned gray
        self.after_reading = said
        self.ended[self.game] = text.partition(".")[0] if finished else "Stopped"
        self.refresh()                              # its runs, on Compare and Logs

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.series is not None:
            self.series.cancelled = True            # the game is left as it is
            applog.result(f"The window closed during a series of {self.series.profile.title}. The game was left as it is.",
                          logging.WARNING)
            self.machine.restore()
        if self.bench is not None:
            self.bench.stop()                       # this run ends by itself
        self.hand_done()
        super().closeEvent(event)

    # --- The comparison ----------------------------------------------------------------------------------------

    def runs(self) -> dict[str, list[list[float]]]:
        """The chosen game's frame times, by system: the logs that count, each cut to its part."""
        found: dict[str, list[list[float]]] = {system: [] for system in frames.SYSTEMS}
        for entry, times in self.counted():
            found[entry.log.system].append(times)
        return found

    def counted(self) -> list[tuple[logs.Entry, list[float]]]:
        found = []
        for entry in self.entries:
            if entry.log and entry.game.lower() == self.game and self.counts(entry.path):
                times = frames.cut(entry.log.times, *self.part(entry.path))
                if len(times) >= frames.MIN_FRAMES:
                    found.append((entry, times))
        return found

    def show_history(self) -> None:
        """Previous and Runs: the game's series, and its runs that count with the board of their series."""
        mine = [entry for entry in self.entries if entry.log and entry.game.lower() == self.game and entry.path.exists()]
        series = [found for found in history.load(self.runs_folder) if found.game.lower() == self.game]
        known = {run["file"] for found in series for run in found.runs}
        alone = []
        for entry in mine:
            if measures.FRAMETIMES in entry.path.name and entry.path.name not in known:
                found = frames.stats(entry.log.times)
                alone.append(history.Run(entry.path.name, entry.game, entry.log.system, entry.path.stat().st_mtime,
                                         f"{found.avg:.1f}", {**entry.values, history.LOW: f"{found.low1:.1f}"}))
        series += history.put_together(alone)
        places = {run["file"]: (place + 1, found.board) for found in series
                  for place, run in zip(history.places(found.runs), found.runs) if run["file"] and place is not None}
        self.shown_runs = []
        for entry, times in self.counted():
            number, values = places.get(entry.path.name, (None, {}))
            self.shown_runs.append(Shown(
                entry.path, entry.log.system, entry.path.stat().st_mtime if entry.path.exists() else 0.0,
                frames.stats(times), entry.values, number,
                entry.log.kernel or history.kernel(values), history.driver(values)))
        self.previous_page.show_all(series, {run.path.name: run.stats for run in self.shown_runs})
        self.runs_page.show_runs(self.shown_runs)

    def show_game(self) -> None:
        runs = self.runs()
        self.show_history()
        self.stats = {system: [run.stats for run in self.shown_runs if run.system == system] for system in frames.SYSTEMS}
        self.bars.show_stats(self.stats)
        self.lines.show_times({system: frames.middle(found) for system, found in runs.items()})
        counted = " and ".join(f"{len(found)} {system}" for system, found in runs.items())
        few = any(len(found) < 3 for found in runs.values())
        self.runs_info.set_text(f"The average of {counted} runs. The white line runs from the worst run to the best."
                                + (" Record at least 3 runs on each." if few else ""))
        self.show_buttons()

    def add_bazzite(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "The folder with the Bazzite runs", str(self.home))
        if not folder:
            return
        applog.action("Add Bazzite runs")
        added = logs.add_bazzite(Path(folder), self.bazzite)
        series = logs.add_history(Path(folder), self.runs_folder)
        self.after_reading = (f"{added} Bazzite {'run' if added == 1 else 'runs'} added." if added else
                              f"The board's settings of {series} Bazzite series added." if series else
                              "No new Bazzite runs in that folder.")
        self.refresh()

    def picture(self) -> bytes:
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        without(self.charts, self.chart_symbols).save(buffer, "WEBP")
        return bytes(buffer.data())

    def print_graphs(self) -> None:
        game = self.games[self.game]
        applog.action(f"Print the graphs: {game}")
        counted = " and ".join(f"{len(found)} {system}" for system, found in self.stats.items())
        picture = titled(without(self.charts, self.chart_symbols), game, f"{counted} runs")
        popups.ask(PictureDialog(picture, f"{game} on Bazzite and Windows", share_folder(APP_ID), self,
                                 preview=popups.picture_size()))

    def save_report(self) -> None:
        game = self.games[self.game]
        name, _filter = QFileDialog.getSaveFileName(self, "Save the comparison", str(self.home / f"{game}.html"),
                                                    "Page (*.html)")
        if not name:
            return
        ran_on = {system: [sorted({value for run in self.shown_runs if run.system == system
                                   and (value := getattr(run, part)) != board.NONE}) for part in ("kernel", "driver")]
                  for system in frames.SYSTEMS}
        applog.action(f"Save the comparison: {game}")
        try:
            Path(name).write_text(report.page(game, self.stats, ran_on, self.picture()), encoding="utf-8")
        except OSError as error:
            self.say(f"Not saved: {private(error.strerror or str(error))}", logging.ERROR)
            return
        self.say(f"Saved as {private(name)}")
