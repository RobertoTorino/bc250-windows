# SPDX-License-Identifier: GPL-3.0-or-later
"""The main window, built as BC-250 RPCS3 Manager's (owner, 07-11-2026: BC-250 RPCS3 Manager's design is every
manager's). The owner's order of 20-11-2026, BC-250 shadPS4 Manager's: the header with PPSSPP's pills (its version,
Install, Uninstall) and Refresh; the row under it with the games' Rename and Uninstall and Play time; two columns, the
state of each (PPSSPP, the game folder) and the installed version beside them; then the tabs: the games found, each with
its Screen setting; the saves on its memory stick (Memory cards, saves_page.py); and the app's log, with Clear logs
beside it. Downloading PPSSPP, asking GitHub for a newer one and changing Steam's files run off the GUI thread; nothing
here needs an administrator. The look is the managers' black design with the amber (core's gaming.py, through style.py).

Nothing goes into Steam any more: Win Game Loader starts the games (owner, 26-12-2026). Steam Clean up, the last pill of
the second row, takes out the shortcuts that earlier versions made, and is there only while Steam has some.

Start game, the tab beside Your games, starts the chosen game directly, in the app's play mode (owner, 29-11-2026). The
app's own Settings tab went the same day: PPSSPP's own window (PPSSPP settings, under the games) holds the settings.
What the window says it also writes to the app's log (core's applog), shown in the View logs tab."""

from __future__ import annotations

import logging
import time
from html import escape
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
                             QMainWindow, QPushButton, QSizePolicy, QTableWidget,
                             QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from bc250_core import SUITE_MANUAL_URL, applog, steam
from bc250_core import __version__ as CORE_VERSION
from bc250_core import keep, processes
from bc250_core import builds, recorder
from bc250_core import symbols
from bc250_core.action_tab import ActionTab
from bc250_core.builds_dialog import BuildsDialog, fill_menu
from bc250_core.full import popups
from bc250_core.full.popups import MessageBox
from bc250_core.keep_dialog import KeepDialog
from bc250_core.log_page import LogPage
from bc250_core.platform import notify, private
from bc250_core.psp_games import Game, installed, memstick_game, scan
from bc250_core.settings import SettingsStore
from bc250_core.updates import ReleaseInfo, UpdateChecker, failure_text
from bc250_core.widgets import AppHeader, MetricBox, WrappedLabel

from . import (APP_ID, APP_NAME, INFO, LOGO_PATH, __version__, controllers, emulator, library, renamer,
               shortcuts, style, userdata)
from .saves_page import SavesPage
from .style import InfoButton

MANUAL_URL = f"{SUITE_MANUAL_URL}apps/ppsspp/"
CLEAN_TIP = ("Take the shortcuts that this app made out of Steam. Your games stay. If Steam runs, it closes for the "
             "change and starts again")
START_TIP = "Start the game you chose under Your games. It starts directly, without Steam"
EXIT_TIP = "End PPSSPP at once, with no question. A game that is running ends without saving"
CLEAR_TIP = "Empty the log that View logs shows, and remove the older files beside it"
KINDS = {"iso": "ISO", "cso": "CSO", "chd": "CHD", "pbp": "Memory Stick"}
GAME, SERIAL, KIND, FILE, SCREEN = range(5)          # the table's columns
WIDTH = 900                             # the window opens this wide, and is never narrower (owner, 18-11-2026)
HEIGHT = 606                            # the window opens this high (owner, 18-11-2026); it was 800
# The emulator's line: the state alone, the same words in every manager (owner, 07-11-2026); the version and the
# advice are in its tip.
NOT_INSTALLED = "Not installed. Install it with the Install button."
INSTALLED = "Installed. Uninstall with the Uninstall button."
VERSIONS_TIP = "Put another installed PPSSPP build in use, or download one in the version manager"
START_WAIT = 30                         # seconds Start game waits for PPSSPP to run

RUNNING_REMOVE = "PPSSPP is running. Close it first, then remove the game."
RUNNING_START = "PPSSPP is running. Close it first, then start the game."
UNINSTALL_GAME_TIP = ("Delete the game chosen under Your games from the disk. A window first lists what would go, "
                      "and you uncheck what to keep. Nothing is deleted before you confirm")


class PpssppSettings(SettingsStore):
    DEFAULTS: dict = {"rename_template": 0}     # the naming template of Rename files


def _several(count: int) -> str:
    return "1 shortcut" if count == 1 else f"{count} shortcuts"


def _with_info(state: QLabel, info: InfoButton) -> QWidget:
    """A state line with its info symbol right after it, at the top of its first line. The line is short, so it
    keeps to one line: wrapped, it took the narrowest width beside the symbol. It never widens the window: a long
    folder, or one on each of several drives, is cut at the window's edge, and its tooltip names them all."""
    state.setWordWrap(False)
    state.setMinimumWidth(1)
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    layout.addWidget(state)
    layout.addWidget(info, 0, Qt.AlignmentFlag.AlignTop)
    layout.addStretch(1)
    return row


class MainWindow(QMainWindow):
    CONTROLLER_POLL = 3000                  # ms: how often the window looks for a controller
    # The desktop notification when the window opens without a controller (owner, 28-11-2026); another in the tests.
    notify_desktop = staticmethod(notify)

    def __init__(self, home: Path | None = None, memstick: Path | None = None, steam_dir: Path | None = None,
                 fetch: emulator.Download = emulator.download, unpack: builds.Unpack = emulator.unpack,
                 steam_closed=steam.with_steam_closed, steam_running=steam.steam_running,
                 newer_release=emulator.newer_release,
                 ppsspp_running=emulator.running, ppsspp_end=emulator.end,
                 user_home: Path | None = None, drives: Callable[[], list[Path]] = library.removable_drives,
                 log_path: Path | None = None,
                 pads: controllers.Reader | None = None,
                 game_start=processes.start):
        """*home*: where the app installs PPSSPP; *memstick*: PPSSPP's own folder (its memory stick); *steam_dir*:
        Steam's folder (None: looked up); *fetch*: the download and *unpack*: how its zip is unpacked;
        *steam_closed* and *steam_running*: closing Steam for a change and asking whether it runs; *newer_release*:
        asks GitHub for a newer PPSSPP; *ppsspp_running*: whether PPSSPP runs (its settings are left alone then);
        *user_home*: the home folder with the app's own game folder (library.fixed); *drives*: the removable drives
        looked at for one; *log_path*: the app's log file, as the View logs tab shows it (__main__ set it up); *pads*:
        the controller reader behind the controller state. *game_start*: starts a game's command directly (the play
        mode and its arguments, Start game)."""
        super().__init__()
        self.setMinimumWidth(WIDTH)                     # never narrower (owner, 18-11-2026)
        self.resize(WIDTH, HEIGHT)
        popups.fit_screen()                             # the hover text, the menus and the questions, read from the couch
        self.home = home or emulator.emulator_home()
        self.memstick = memstick or emulator.ppsspp_home()
        self.steam_dir = steam_dir if steam_dir is not None else steam.find_steam()
        self.fetch = fetch
        self.unpack = unpack
        self.user_home = user_home or Path.home()
        self.drives = drives
        self.steam_closed = steam_closed
        self.steam_running = steam_running
        self.ppsspp_running = ppsspp_running
        self.ppsspp_end = ppsspp_end
        self.log_path = log_path or applog.log_file(APP_ID)
        self.game_start = game_start
        self.pads = pads or controllers.Reader()        # SDL's list of controllers, for the controller state
        self.controllers: list[str] | None | bool = False   # the controllers last seen; False before the first look
        self.log = applog.logger(APP_ID)
        self._pin_noted = False                         # another release installed than the app brings: logged once
        self.newer: ReleaseInfo | None = None           # PPSSPP's newest release, when newer than the pinned one
        self.release_check = UpdateChecker(self)        # apart from the worker: it runs while the window opens
        self.release_check.finished.connect(self._release_found)
        self.release_check.failed.connect(self._release_check_failed)
        self.settings = PpssppSettings(INFO, self)
        self.worker = UpdateChecker(self)            # one job at a time off the GUI thread: a download or Steam
        self.worker.finished.connect(self._job_done)
        self.worker.failed.connect(self._worker_failed)
        self.games: list[Game] = []
        self.in_steam: set[str] = set()                 # the games Steam has a shortcut of this app for, by their file
        self.shortcuts = self._shortcuts_said = 0       # how many shortcuts of this app Steam has, and as last said
        self.version = ""
        self.folders: list[Path] = []

        header = AppHeader(APP_NAME)                # the version is behind the info symbol
        # The states at the right end of the title row as round symbols (owner, 06-12-2026), green while all is
        # well and orange otherwise; each gives its state in its tooltip. The info symbol comes after them.
        self.pill = style.state_symbol("PPSSPP", symbols.install)          # installed and ready
        header.add_action(self.pill)
        self.controller = style.state_symbol("Controller", symbols.gamepad)    # whether a controller is connected
        header.add_action(self.controller)
        self.controller_timer = QTimer(self)
        self.controller_timer.setInterval(self.CONTROLLER_POLL)
        self.controller_timer.timeout.connect(self.show_controller)
        self.controller_timer.timeout.connect(self.show_exit)
        self.controller_timer.start()
        self.refresh_pill = style.action_pill("Refresh", "Click to refresh", "Read the state again and look for games")
        self.refresh_pill.clicked.connect(self.refresh)
        # The version is a pill (owner, 20-11-2026, as shadPS4's own launcher): its menu puts another installed
        # build in use, or opens the version manager (core's builds_dialog).
        self.emulator_box = style.action_pill("—", "PPSSPP version", VERSIONS_TIP)
        self.versions_menu = popups.Menu(self, symbols=False, keep=True)
        self.emulator_box.clicked.connect(self.on_versions_menu)
        # The info symbol (owner, 06-12-2026): the app's version, the release notes and the wiki, which were a
        # line under the pills (owner, 18-11-2026: the two links alone; what the app is for is in the wiki).
        self.about = style.about_symbol(APP_NAME, __version__,
                                        style.popup_link(emulator.RELEASE_PAGE, "PPSSPP's release notes") + " · "
                                        + style.popup_link(MANUAL_URL, "Wiki"))
        header.add_action(self.about)

        # What there is to do, as pills the size of the header's, spread over the window's width: what it is for in
        # large type (PPSSPP, Games), what the pill does under it (Install, Uninstall, Rename).
        self.install_pill = style.action_pill("PPSSPP", "Install", f"Download PPSSPP {emulator.VERSION} from GitHub "
                                                                   f"(about {emulator.SIZE_MB} MB) and check it")
        self.install_pill.clicked.connect(self.on_install)
        self.remove_pill = style.action_pill("PPSSPP", "Uninstall", "Remove every installed build of PPSSPP. Its "
                                                                    "own folder with your saves and settings stays")
        self.remove_pill.clicked.connect(self.on_remove)
        self.rename_pill = style.action_pill("Games", "Rename", "Rename the ISO and CSO images after their "
                                                                "PARAM.SFO. You choose a naming template with "
                                                                "the disc ID, title and version")
        self.rename_pill.clicked.connect(self.on_rename)
        # Games Uninstall (owner, 20-11-2026): a pill in place of the Remove game… button under the table
        self.remove_game_pill = style.action_pill("Games", "Uninstall", UNINSTALL_GAME_TIP)
        self.remove_game_pill.clicked.connect(self.on_remove_game)
        # Play time (owner, 18-11-2026): all games together, as PPSSPP counts it
        self.time_box = MetricBox("Play time", style.ACCENT)
        # Steam Clean up (owner, 26-12-2026): there only while Steam has shortcuts that this app made
        self.clean_pill = style.action_pill("Steam", "Clean up", CLEAN_TIP)
        self.clean_pill.clicked.connect(self.on_clean_steam)
        # The owner's order (20-11-2026), as BC-250 shadPS4 Manager's. The header: PPSSPP's version, Install and
        # Uninstall, then Refresh. The row under it: the games' Rename and Uninstall, Play time and Steam's Clean up
        # (the Your games box went: the table lists them). Each row's pills share the width in equal parts.
        self.header_pills = [self.emulator_box, self.install_pill, self.remove_pill, self.refresh_pill]
        for box in self.header_pills:
            box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            header.add_second(box, 1)
        self.actions = [self.rename_pill, self.remove_game_pill, self.clean_pill]    # the row's pills that act
        self.second_row = [self.rename_pill, self.remove_game_pill, self.time_box, self.clean_pill]
        actions = QHBoxLayout()
        actions.setSpacing(8)
        for pill in self.second_row:                    # each a quarter of the width, whatever the window's
            pill.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            actions.addWidget(pill, 1)
        kept = self.clean_pill.sizePolicy()
        kept.setRetainSizeWhenHidden(True)              # its place stays, so the others keep a quarter of the width
        self.clean_pill.setSizePolicy(kept)

        grid = QGridLayout()        # the state of each: PPSSPP, the game folder
        grid.setColumnStretch(1, 1)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(6)
        self.emulator_state, self.folders_state = (self._state_label() for _ in range(2))
        # The game folders by name, what goes in them behind the info symbol (owner, 12-11-2026).
        self.folders_info = InfoButton("", "About the game folder")
        for row, (name, state) in enumerate((("PPSSPP", self.emulator_state), ("Game folder", self.folders_state))):
            grid.addWidget(self._name_label(name), row, 0)
            grid.addWidget(_with_info(state, self.folders_info) if state is self.folders_state else state, row, 1)
        # A second column beside the states (owner, 20-11-2026): the PPSSPP version installed
        self.version_state = self._state_label()
        second = QGridLayout()
        second.setColumnStretch(1, 1)
        second.setHorizontalSpacing(14)
        second.setVerticalSpacing(6)
        second.addWidget(self._name_label("Installed version"), 0, 0)
        second.addWidget(self.version_state, 0, 1)
        # The recording's keys (owner, 02-12-2026: as BC-250 KytyPS5 Manager shows them; core's recorder), which the
        # play mode holds while a game runs. The keys' line never widens the window: a long game folder beside it
        # keeps the width.
        self.record_keys = [self._name_label("Recording"), QLabel(recorder.RECORD_KEYS),
                            self._name_label("Screenshot"), QLabel(recorder.SHOT_KEYS)]
        for n, label in enumerate(self.record_keys):
            label.setToolTip(recorder.KEYS_TIP)
            second.addWidget(label, 1 + n // 2, n % 2)
        self.record_keys[1].setMinimumWidth(1)
        second.setRowStretch(3, 1)
        columns = QHBoxLayout()
        columns.setSpacing(14)
        columns.addLayout(grid, 1)
        columns.addLayout(second, 1)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Game title", "ID", "Kind", "File", "Screen setting"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        head = self.table.horizontalHeader()
        for column, mode in enumerate((QHeaderView.ResizeMode.Stretch, QHeaderView.ResizeMode.ResizeToContents,
                                       QHeaderView.ResizeMode.ResizeToContents, QHeaderView.ResizeMode.Stretch,
                                       QHeaderView.ResizeMode.ResizeToContents)):
            head.setSectionResizeMode(column, mode)
        self.table.itemSelectionChanged.connect(self._update_buttons)

        # Exit PPSSPP (owner, 22-11-2026): the first button of the row, on while PPSSPP runs; a click ends it at once
        self.exit_button = QPushButton("Exit PPSSPP")
        self.exit_button.setToolTip(EXIT_TIP)
        self.exit_button.clicked.connect(self.on_exit_ppsspp)
        self.show_exit()
        self.ppsspp_button = QPushButton("PPSSPP settings")
        self.ppsspp_button.setToolTip("Open PPSSPP's own window. It has the settings, the controllers and its "
                                      "game list")
        self.ppsspp_button.clicked.connect(self.on_open_ppsspp)
        buttons = QHBoxLayout()
        # What Start game and Screen setting do, behind an info symbol (owner, 18-11-2026, in place of a line of text)
        self.games_info = InfoButton("Start game starts the chosen game directly. Win Game Loader starts your games too. "
                                     "Screen setting sets how a game fills the screen.", "About the games")
        buttons.addWidget(self.games_info)
        buttons.addStretch(1)
        buttons.addWidget(self.exit_button)
        buttons.addWidget(self.ppsspp_button)
        games_page = QWidget()
        games = QVBoxLayout(games_page)
        games.setContentsMargins(0, 8, 0, 0)
        games.addWidget(self.table, 1)
        games.addLayout(buttons)

        # Memory cards (owner, 18-11-2026): the saves on PPSSPP's memory stick (saves_page.py)
        self.saves_page = SavesPage(self.memstick, self.ppsspp_running, self.log)
        # View logs (owner, 26-11-2026): the app's own log or what PPSSPP printed, chosen above it (core's
        # log_page)
        self.log_page = LogPage(APP_NAME, "PPSSPP", self.log_path,
                                "Everything the app said and did, newest last.")
        self.output = self.log_page.output
        self.tabs = QTabWidget()
        # The five tabs share the whole width, the last one up to the window's margin (owner, 18-11-2026)
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setExpanding(True)
        self.tabs.tabBar().setDrawBase(False)           # no line over the tabs, which that mode draws
        self.tabs.addTab(games_page, "Your games")
        # Start game (owner, 12-11-2026): a tab that is a button, beside Your games, where the game is chosen
        # (owner, 18-11-2026). Since 29-11-2026 (owner, as BC-250 KytyPS5 Manager's) it starts the game directly;
        # the app's own Settings tab went for it.
        self.start_tab = ActionTab(self.tabs, "Start game", START_TIP, self.on_start_game)
        self.tabs.addTab(self.saves_page, "Memory cards")
        # The log's tab is View logs (owner, 20-11-2026)
        self.tabs.addTab(self.log_page, "View logs")
        # Clear logs (owner, 18-11-2026): beside the View logs tab, a tab that is a button and empties the log
        self.clear_tab = ActionTab(self.tabs, "Clear logs", CLEAR_TIP, self.on_clear_logs)

        self.running = WrappedLabel()
        self.running.setStyleSheet("font-weight:600;")
        self.running.setWordWrap(True)

        central = QWidget()
        lay = QVBoxLayout(central)
        lay.addLayout(header)
        lay.addSpacing(4)
        lay.addLayout(actions)
        lay.addSpacing(4)
        lay.addLayout(columns)
        lay.addSpacing(6)
        lay.addWidget(self.tabs, 1)
        lay.addWidget(self.running)
        version = QLabel(f"{APP_NAME} {__version__} · core {CORE_VERSION} · PPSSPP {emulator.VERSION}")
        version.setStyleSheet("color:palette(placeholder-text);")
        lay.addWidget(version, 0, Qt.AlignmentFlag.AlignRight)
        self.setCentralWidget(central)
        style.apply(self)

        geometry = self.settings.window_state("geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        self.refresh()
        self.release_check.start(newer_release)

    @staticmethod
    def _name_label(name: str) -> QLabel:
        """What a state line is about, bold, with a colon (owner, 20-11-2026)."""
        label = QLabel(f"{name}:")
        label.setStyleSheet("font-weight:700;")
        label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        return label

    @staticmethod
    def _state_label() -> QLabel:
        label = WrappedLabel()                  # its lines count in the window's minimum height
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse
                                      | Qt.TextInteractionFlag.LinksAccessibleByMouse)
        return label

    # --- State ------------------------------------------------------------------------------------------------

    def refresh(self) -> None:
        self.show_controller()
        self.version = emulator.installed_version(self.home)
        self.prepare_ppsspp()
        self.game_dir = memstick_game(self.memstick)
        self.folders = library.fixed(self.user_home, self.drives)
        self.games = scan(self.folders, self.game_dir)
        try:
            self.in_steam = shortcuts.in_steam(self.steam_dir) if self.steam_dir else set()
            self.shortcuts = shortcuts.count(self.steam_dir) if self.steam_dir else 0
        except OSError:
            self.in_steam, self.shortcuts = set(), 0
        self._show_state()
        self._fill_table()
        if self.shortcuts and self.shortcuts != self._shortcuts_said:       # said once, and Clean up takes them out
            self.say(f"Steam still has {_several(self.shortcuts)} that this app made. Clean up takes "
                     f"{'it' if self.shortcuts == 1 else 'them'} out. Your games stay, and Win Game Loader starts them.")
        self._shortcuts_said = self.shortcuts
        self.saves_page.load()

    def prepare_ppsspp(self) -> None:
        """What the app owns in PPSSPP's settings (userdata.prepare), once PPSSPP is installed and while it does not
        run; what changed goes to the log."""
        if not self.version or self.ppsspp_running():
            return
        try:
            done = userdata.prepare(self.memstick)
        except OSError as exc:
            self.note(f"PPSSPP's settings could not be written: {exc}", ok=False)
            return
        if done:
            self.note("PPSSPP set up: " + ", ".join(done) + ".", kind=applog.CHANGE)

    def show_controller(self) -> None:
        """The controller state beside the title: a game reads the controller that is there
        when it starts, so the window says when none is (switched off, asleep, not paired)."""
        found = self.pads.connected()
        if found == self.controllers:
            return
        first = self.controllers is False               # the window's first look
        self.controllers = found
        if found is None:
            self.controller.set_status("Controller not read", "warn",
                                       "The app could not read the controllers, so it cannot say whether one is "
                                       "connected.")
            if first:
                self.log.warning("The controllers could not be read.")
        elif found:
            self.controller.set_status("Controller connected" if len(found) == 1 else f"{len(found)} controllers",
                                       "ok", "Connected: " + ", ".join(found) + ". A game reads "
                                       "it when it starts.")
        else:
            self.controller.set_status("No controller", "warn",
                                       "No controller is connected. Switch your controller on, or wake it, before you "
                                       "start a game.")
            if first:           # said on the desktop too (owner, 28-11-2026)
                self.notify_desktop(APP_NAME, "No controller connected",
                                    "Switch your controller on, or wake it, before you start a game.", LOGO_PATH, self)
                self.log.warning("No controller was connected when the window opened.")

    def say(self, text: str, ok: bool = True, kind: str = applog.RESULT) -> None:
        """What the window has to say: the line under the tabs, the View logs tab and the log file."""
        self.running.setStyleSheet("font-weight:600;" + ("" if ok else f"color:{style.BAD};"))
        self.running.setText(private(text))             # a path in it: no user name
        self.note(text, ok, kind)

    def note(self, text: str, ok: bool = True, kind: str = applog.RESULT) -> None:
        """Into the View logs tab and the log file only: something that happened, not what the window is doing now."""
        level = logging.INFO if ok else logging.ERROR
        self.log.log(level, "%s", text, extra={"kind": kind})
        self.log_page.add_line(applog.line(APP_ID, text, level, kind))

    def on_clear_logs(self) -> None:
        """Clear logs (owner, 18-11-2026): the log the View logs tab shows emptied, the app's or the emulator's
        (owner, 26-11-2026), with the older ones kept beside it, and the tab with it. Said in the line under the
        tabs only, so the log stays empty."""
        failed = self.log_page.clear(APP_ID)
        if failed is not None:
            self.say(f"The log could not be cleared: {private(failed)}", ok=False)
            return
        self.running.setStyleSheet("font-weight:600;")
        self.running.setText("The log was cleared.")

    def _show_play_time(self) -> None:
        """The time spent in all games together, as PPSSPP counts it ([PlayTime] in its settings); per game in the
        tip."""
        times = userdata.play_times(self.memstick)
        total = sum(seconds for seconds, _ in times.values())
        if not total:
            self.time_box.set_value("—", "PPSSPP counts the time spent in each game. There is none yet.")
            return
        titles = {g.disc_id: g.title for g in self.games if g.disc_id}
        lines = [f"{titles.get(code, code)}: {userdata.played(seconds)}"
                 + (f", last played {time.strftime('%d-%m-%Y %H:%M', time.localtime(last))}" if last else "")
                 for code, (seconds, last) in sorted(times.items(), key=lambda t: -t[1][0]) if seconds]
        self.time_box.set_value(userdata.played(total), "The time spent in each game, as PPSSPP counts it:\n"
                                + "\n".join(lines))

    def _show_state(self) -> None:
        pinned = emulator.VERSION
        if not self.version:
            self.emulator_state.setText(NOT_INSTALLED)
            self.emulator_box.set_value("—")
            tip = (f"Install downloads PPSSPP {pinned}, the release this version of the app installs. The app checks "
                   "the file before it installs it.")
        else:
            self.emulator_state.setText(INSTALLED)
            self.emulator_box.set_value(self.version)
            if self.version != pinned:
                tip = (f"PPSSPP {self.version} is in use. This version of the app installs {pinned}. Install puts "
                       "that release back in use.")
                if not self._pin_noted:
                    self.note(tip)
                    self._pin_noted = True
            else:
                tip = f"PPSSPP {pinned}, the release this version of the app installs"
        if self.newer is not None:
            tip += (f"\nPPSSPP {self.newer.version} is out ({self.newer.published}). A later version of this app "
                    f"brings it.\nWhat is new: {self.newer.url}")
        self.emulator_state.setToolTip(tip)
        self.version_state.setText(escape(self.version) if self.version else "—")   # whole: the pill shortens it
        self.version_state.setToolTip(tip)

        # The app's own folders (owner, 03-11-2026): the home folder's, and a removable drive's when it has one.
        where = ", ".join(f"<b>{escape(private(f))}</b>" for f in self.folders)
        self.folders_state.setText(where)
        self.folders_info.set_text(f"Put your games in {escape(private(self.user_home / library.GAMES_HOME))}. These are "
                                   ".ISO, .CSO or .CHD files, or folders with an EBOOT.PBP. The app also looks in the "
                                   "Games\\PSP folder of a USB drive or an SD card.")
        self.folders_state.setToolTip("\n".join(private(f) for f in self.folders)
                                      + f"\nGames on PPSSPP's memory stick: {len(installed(self.game_dir))}, in "
                                      f"{private(self.game_dir)}.")
        self.clean_pill.setVisible(self.shortcuts > 0)
        self._show_play_time()

        if not self.version:
            self.pill.set_status("Not installed", "warn", "Install PPSSPP first.")
        elif not self.games:
            self.pill.set_status("No games", "neutral", "Put your games in the game folder.")
        else:
            self.pill.set_status("Ready", "ok", "PPSSPP is installed and games were found.")

    def _release_check_failed(self, _error: BaseException) -> None:
        """release_check's check raised (in the app's log): quiet, as when it finds nothing."""
        self._release_found(None)

    def _release_found(self, release: ReleaseInfo | None) -> None:
        self.newer = release
        if release is not None:
            self._show_state()
            self.note(f"PPSSPP {release.version} is out ({release.published}). A later version of this app brings "
                      f"it. What is new: {release.url}")

    def _fill_table(self) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.games))
        for row, game in enumerate(self.games):
            kind = KINDS.get(game.kind, game.kind)
            for column, text in ((GAME, game.title), (SERIAL, game.disc_id), (KIND, kind),
                                 (FILE, private(game.file))):          # no user name on the screen
                self.table.setItem(row, column, QTableWidgetItem(text))
            self.table.setCellWidget(row, SCREEN, self._screen_box(game))
            if game.kind == "chd":
                self.table.item(row, KIND).setToolTip("The app does not look into a CHD. The name is the file's.")
        self.table.blockSignals(False)
        self._update_buttons()

    def _screen_box(self, game: Game) -> QComboBox:
        """How the game fills the screen (owner, 29-11-2026, as BC-250 RPCS3 Manager's column): the PSP's picture,
        or stretched to fill the window; kept in the game's own settings in PPSSPP (userdata.write_screen)."""
        box = QComboBox()
        for key, text in userdata.SCREENS.items():
            box.addItem(text, key)
        if not game.disc_id:
            box.setEnabled(False)
            box.setToolTip("Without a disc ID the app cannot find the game's own settings in PPSSPP")
            return box
        current = userdata.read_screen(self.memstick, game.disc_id)
        box.setCurrentIndex(max(box.findData(current), 0))
        box.setToolTip("Original is the PSP's picture, PPSSPP's default. Fill screen stretches the picture to fill "
                       "the window.")
        box.currentIndexChanged.connect(lambda _index, g=game, b=box: self.set_screen(g, b.currentData()))
        return box

    def set_screen(self, game: Game, screen: str) -> None:
        if self.ppsspp_running():
            self.say("PPSSPP is running. Close it first, then change the screen.", ok=False)
            self._fill_table()
            return
        try:
            userdata.write_screen(self.memstick, game.disc_id, screen)
        except OSError as error:
            self.say(f"{game.title}'s screen was not changed: {private(str(error))}", ok=False)
            return
        self.say(f"{game.title}: {userdata.SCREENS[screen].lower()}.", kind=applog.CHANGE)

    def chosen(self) -> Game | None:
        rows = self.table.selectionModel().selectedRows()
        return self.games[rows[0].row()] if rows and rows[0].row() < len(self.games) else None

    def _update_buttons(self) -> None:
        idle = not self.worker.running
        installed_ = bool(self.version)
        self.refresh_pill.setEnabled(idle)
        self.install_pill.setEnabled(idle and self.version != emulator.VERSION)
        self.emulator_box.setEnabled(idle)
        self.remove_pill.setEnabled(idle and installed_)
        self.rename_pill.setEnabled(idle and bool(renamer.renamable(self.games)))
        self.clean_pill.setEnabled(idle)
        self.remove_game_pill.setEnabled(idle and self.chosen() is not None)
        self.ppsspp_button.setEnabled(idle and installed_)

    # --- Actions ----------------------------------------------------------------------------------------------

    def _ask(self, title: str, text: str) -> bool:
        return MessageBox.question(self, title, text, yes=title, no="Cancel") == MessageBox.Button.Yes

    def _start(self, text: str, job) -> None:
        if self.worker.start(job):
            self.running.setStyleSheet("font-weight:600;")
            self.running.setText(text)
            self.note(text, kind=applog.ACTION)
            self._update_buttons()

    def _worker_failed(self, error: BaseException) -> None:
        """worker's job raised (in the app's log): said through _job_done's failure path."""
        self._job_done((False, failure_text(error, log_tab=True)))

    def _job_done(self, result: tuple[bool, str]) -> None:
        ok, message = result[0], private(result[1])     # a path in an error: no user name
        self.refresh()
        self.say(message, ok)

    def on_install(self) -> None:
        if not emulator.unchanged(self.home) and not self._ask(
                "Install", f"Download PPSSPP {emulator.VERSION} from GitHub (about {emulator.SIZE_MB} MB)?\n\nThe app "
                "checks the download against the SHA-256 it holds for the release.\n"
                f"Then it installs PPSSPP in {private(self.home)}."):
            return
        home, fetch, unpack = self.home, self.fetch, self.unpack

        def job() -> tuple[bool, str]:
            try:
                return True, emulator.install(home, fetch, unpack=unpack)
            except (emulator.EmulatorError, OSError) as error:
                return False, f"PPSSPP was not installed: {error}"
        self._start(f"Downloading PPSSPP {emulator.VERSION}…", job)

    def on_versions_menu(self) -> None:
        """The version pill's menu: the builds installed, then Manage versions…."""
        fill_menu(self.versions_menu, self.home, emulator.MEMBER, emulator.VERSION, self.use_build,
                  self.on_versions)
        self.versions_menu.popup(self.emulator_box.mapToGlobal(self.emulator_box.rect().bottomLeft()))

    def use_build(self, folder: str) -> None:
        try:
            builds.use(self.home, folder, emulator.MEMBER)
        except (builds.BuildError, OSError) as error:
            self.say(f"PPSSPP {folder} was not put in use: {error}", ok=False)
            return
        self.refresh()
        self.say(f"PPSSPP {folder} is in use." + ("" if folder == emulator.VERSION else
                                                   f" This version of the app installs {emulator.VERSION}."), kind=applog.CHANGE)

    def on_versions(self) -> None:
        """The version manager (core's BuildsDialog): every build installed and every build on GitHub."""
        home, fetch, unpack = self.home, self.fetch, self.unpack
        dialog = BuildsDialog("PPSSPP", home, emulator.MEMBER, emulator.tested(), emulator.available,
                              lambda build: emulator.install_build(home, build, fetch, unpack=unpack), self,
                              pill=style.action_pill, running=self.ppsspp_running, custom=emulator.CUSTOM,
                              custom_filter=emulator.CUSTOM_FILTER,
                              add_custom=lambda folder, path, member: builds.add_custom(folder, path, member,
                                                                                        unpack=unpack))
        dialog.changed.connect(self.refresh)
        style.apply(dialog)
        dialog.exec()
        self.refresh()

    def on_remove(self) -> None:
        if self.ppsspp_running():                     # Windows keeps the files of a program that runs
            self.say("PPSSPP is running. Close it first, then remove it.", ok=False)
            return
        text = ("Remove every installed build of PPSSPP?\n\nIts own folder stays, with your saves, settings and "
                "memory stick games.")
        if self.in_steam:
            text += "\nThe old shortcuts in Steam do not start a game until you install PPSSPP again."
        if self._ask("Remove", text):
            emulator.remove(self.home)
            self.refresh()
            self.say("PPSSPP was removed.")

    def ppsspp_command(self, *args: str) -> list[str]:
        """The build of PPSSPP in use, pointed at its memory stick, the app's own (emulator.command)."""
        return emulator.command(self.home, *args, memstick=self.memstick)

    def show_exit(self) -> None:
        """Exit PPSSPP is on while PPSSPP runs."""
        self.exit_button.setEnabled(self.ppsspp_running())

    def on_exit_ppsspp(self) -> None:
        """Exit PPSSPP (owner, 22-11-2026): PPSSPP and everything it started end at once, with no question."""
        if self.ppsspp_end():
            self.say("PPSSPP was ended.")
        else:
            self.say("PPSSPP was not running.")
        self.show_exit()

    def on_open_ppsspp(self) -> None:
        """PPSSPP settings: PPSSPP's own window, the build in use with the app's memory stick and without a game."""
        try:
            self.game_start(self.ppsspp_command())
        except (emulator.EmulatorError, OSError) as error:
            self.say(f"PPSSPP could not be started: {error}", ok=False)
            return
        self.note("PPSSPP's own window was opened.", kind=applog.ACTION)

    def on_rename(self) -> None:
        """The Rename files window, on the disc images found. The list here follows after it closes. An old
        shortcut in Steam names the file, so it no longer starts a renamed game."""
        from .rename_dialog import RenameDialog
        dialog = RenameDialog(renamer.renamable(self.games), self.settings, self)
        dialog.exec()
        if dialog.renamed:
            self.refresh()
            self.say("Files were renamed." + (" Old shortcuts in Steam do not start a renamed game. Win Game Loader "
                                              "does." if self.shortcuts else ""), kind=applog.CHANGE)

    def on_remove_game(self) -> None:
        """Games Uninstall (Remove game… until 20-11-2026; owner, 03-11-2026, from the Windows Portable Suite's
        managers: before deleting anything, let the user decide what to keep): a window lists what of the chosen game
        would go, a row each with its size, every row ticked; unticking keeps it, Delete marked deletes the
        rows still ticked (read-only files too) off the window's thread, its Steam shortcut through Steam, and Cancel deletes nothing. The saves on the memory stick
        stay."""
        game = self.chosen()
        if game is None:
            return
        if self.ppsspp_running():
            self.say(RUNNING_REMOVE, ok=False)
            return
        items, why = library.removal_items(game, [*self.folders, self.game_dir], self.games,
                                           str(game.file) in self.in_steam)
        if not items:
            self.say(why, ok=False)
            return
        if popups.ask(KeepDialog(f"Remove {game.title}", items, self)) != QDialog.DialogCode.Accepted:
            self.say("Nothing was deleted.")
            return
        chosen = keep.chosen(items)
        kept = [item.label for item in items if not item.delete]
        paths = [path for item in chosen for path in item.paths]
        take_out = any(item.key == library.STEAM_ITEM for item in chosen)
        folder, closed = self.steam_dir, self.steam_closed
        title = game.title

        def job() -> tuple[bool, str]:
            failed = keep.delete(paths)
            gone = [item.label for item in chosen if item.paths and not any(item.label.startswith(f.split(" (")[0])
                                                                                for f in failed)]
            if take_out and folder is not None:
                try:
                    closed(lambda: steam.write_shortcuts(
                        folder, [shortcuts.removal(shortcuts.for_game(game))]))
                    gone.append("its shortcut in Steam")
                except (steam.SteamError, steam.ShortcutError, OSError) as error:
                    failed.append(f"its Steam shortcut ({error})")
            text = f"{title}: deleted {', '.join(gone) if gone else 'nothing'}."
            if kept:
                text += f" Kept: {', '.join(kept)}."
            if failed:
                text += f" Not deleted: {', '.join(failed)}."
            return not failed, text
        self._start(f"Deleting {title}…", job)

    def on_start_game(self) -> None:
        """The Start game tab (owner, 29-11-2026, as BC-250 KytyPS5 Manager's): the chosen game started directly,
        in the app's play mode (core's processes.start). Off the window's thread, the line says the game runs
        once PPSSPP does."""
        game = self.chosen()
        if game is None:
            self.say("Choose a game under Your games first. Start game starts the chosen one.", ok=False)
            return
        if self.worker.running:
            self.say("The app is still busy. Wait until it finishes, then start the game.", ok=False)
            return
        if not self.version:
            self.say("Install PPSSPP first. Start game starts the game in it.", ok=False)
            return
        if self.ppsspp_running():
            self.say(RUNNING_START, ok=False)
            return
        command = shortcuts.command(game)
        start, started, title = self.game_start, self.ppsspp_running, game.title

        def job() -> tuple[bool, str]:
            try:
                start(command)
            except OSError as error:
                return False, f"{title} was not started: {error}"
            for _ in range(START_WAIT):
                if started():
                    return True, f"{title} runs, started directly."
                time.sleep(1)
            return False, (f"{title} did not start within {START_WAIT} seconds. The emulator log under View logs "
                           "says why.")
        self._start(f"Starting {title}…", job)

    def on_clean_steam(self) -> None:
        """Steam Clean up (owner, 26-12-2026): every shortcut this app made goes out of Steam, with its artwork. The
        games and the other shortcuts stay."""
        if self.steam_dir is None or not self.shortcuts or self.worker.running:
            return
        count = _several(self.shortcuts)
        text = f"Take {count} of this app out of Steam?\n\nYour games stay, and Win Game Loader starts them."
        if self.steam_running():
            text += "\nSteam closes for the change and starts again."
        if not self._ask("Clean up Steam", text):
            return
        folder, closed = self.steam_dir, self.steam_closed

        def job() -> tuple[bool, str]:
            try:
                restarted = closed(lambda: steam.write_shortcuts(folder, [shortcuts.removal(shortcuts.ours)]))
            except (steam.SteamError, steam.ShortcutError, OSError) as error:
                return False, f"Steam was not changed: {error}"
            again = " Steam closed for the change and starts again." if restarted else ""
            return True, f"{count} taken out of Steam.{again}"
        self._start("Taking the shortcuts out of Steam…", job)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        if self.worker.running and not self._ask("Close", "A download or a change to Steam is still running. "
                                                          "Close anyway?"):
            event.ignore()
            return
        self.worker.stop()
        self.release_check.stop()
        self.controller_timer.stop()
        self.pads.close()
        self.settings.set_window_state("geometry", self.saveGeometry())
        self.settings.sync()
        super().closeEvent(event)
