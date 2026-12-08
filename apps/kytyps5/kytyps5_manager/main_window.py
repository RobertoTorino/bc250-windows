# SPDX-License-Identifier: GPL-3.0-or-later
"""The main window, built as Win Xenia Manager's (every manager's design): the header with KytyPS5's pills (its
version, Install, Uninstall) and Refresh, and the state symbols; a row with the games' Uninstall pill and Available
in Steam; the state of each (KytyPS5, the game folder) in a line, with the installed version beside them; then the
tabs: the games found, each with a box for Steam and its Screen setting, and the app's log, with Clear logs beside
it. Downloading KytyPS5, asking GitHub for a newer one and changing Steam's files run off the GUI thread; nothing
here needs an administrator. The look is the managers' black design with the amber (core's gaming.py, through
style.py). Steam artwork… takes the suite's SteamGridDB API key, with which Update Steam looks up each game's cover
first (core's covers).

Start game starts the chosen game directly, without Steam, in the app's play mode as its shortcut in Steam does, and
Start in Steam through Steam. Memory cards opens the folder with KytyPS5's saves. A game's Screen setting is kept
in the app's settings and goes on the line that starts the game (screen.py). What the window says it also writes to
the app's log (core's applog), shown in the View logs tab."""

from __future__ import annotations

import time
from html import escape
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
                             QMainWindow, QMenu, QMessageBox, QPushButton, QSizePolicy, QTabWidget, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget)

from bc250_core import SUITE_MANUAL_URL, applog, covers, steam, window_title
from bc250_core import __version__ as CORE_VERSION
from bc250_core import keep, processes, renamed
from bc250_core import builds, recorder
from bc250_core import symbols
from bc250_core.action_tab import ActionTab
from bc250_core.builds_dialog import BuildsDialog, fill_menu
from bc250_core.keep_dialog import KeepDialog
from bc250_core.log_page import LogPage
from bc250_core.platform import open_path, outside_bundle, private
from bc250_core.settings import SettingsStore
from bc250_core.updates import ReleaseInfo, UpdateChecker, failure_text
from bc250_core.widgets import AppHeader, MetricBox, WrappedLabel

from . import APP_ID, APP_NAME, INFO, LOGO_PATH, __version__, controllers, emulator, library, screen, shortcuts, style
from .games import MAX_DEPTH, Game, scan
from .style import InfoButton

MANUAL_URL = f"{SUITE_MANUAL_URL}apps/kytyps5/"
STEAM_TIP = "Add the checked games to Steam and take out the others. Steam closes for it and starts again"
START_TIP = "Start the game chosen under Your games directly, without Steam"
START_STEAM_TIP = "Start the game chosen under Your games through Steam, as its shortcut in Steam does"
SAVES_TIP = "Open the folder with KytyPS5's saves, a folder for each game by its ID"
EXIT_TIP = "End KytyPS5 at once, with no question. A game that is running ends without saving"
CLEAR_TIP = "Empty the app's log file, the older ones beside it and the View logs tab"
STEAM_ON = "Steam runs and is signed in. The games in Steam can start."
STEAM_OFF = "Steam does not run or is not signed in. Start Steam and sign in before you start a game."
STEAM_URL = "steam://open/games"        # Steam's library; Steam starts when it does not run
STEAM, GAME, SERIAL, VERSION, FOLDER, SCREEN = range(6)     # the table's columns
WIDTH = 900                             # the window opens this wide, and is never narrower
HEIGHT = 606                            # the window opens this high; it was 800
# The emulator's line: the state alone, the same words in every manager; the version and the
# advice are in its tip.
NOT_INSTALLED = "Not installed. Install it with the Install button."
INSTALLED = "Installed. Uninstall with the Uninstall button."
VERSIONS_TIP = "Put another installed KytyPS5 build in use, or download one in the version manager"
RUNNING_START = "KytyPS5 is running. Close it first, then start the game."
START_WAIT = 30                         # seconds Start game waits for KytyPS5 to run
UNINSTALL_GAME_TIP = ("Delete the game chosen under Your games from the disk. A window first lists what would go, "
                      "and you uncheck what to keep. Nothing is deleted before you confirm")

def open_outside(url: str) -> bool:
    """A steam:// address handed to Windows, which gives it to Steam. A Steam it starts does not see what the app set
    up for itself (core's outside_bundle)."""
    with outside_bundle():
        return open_path(url)


class KytyPS5Settings(SettingsStore):
    DEFAULTS: dict = {}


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

    def __init__(self, home: Path | None = None, steam_dir: Path | None = None,
                 fetch: emulator.Download = emulator.download, unpack: builds.Unpack = emulator.unpack,
                 steam_closed=steam.with_steam_closed,
                 steam_running=steam.steam_running, newer_release=emulator.newer_release,
                 covers_home: Path | None = None, covers_get: covers.Get = covers._get, covers_key: Path | None = None,
                 user_home: Path | None = None, drives: Callable[[], list[Path]] = library.removable_drives,
                 kyty_home: Path | None = None, kyty_running=emulator.running, kyty_end=emulator.end,
                 log_path: Path | None = None, open_url=open_outside,
                 pads: controllers.Reader | None = None,
                 steam_play=steam.play, game_start=processes.start):
        """*home*: where the app installs KytyPS5; *kyty_home*: the folder KytyPS5 is started from, with its saves;
        *kyty_running*: whether KytyPS5 runs; *kyty_end*: ends it; *steam_dir*: Steam's folder (None: looked up);
        *fetch*: the download of KytyPS5 and *unpack*: how its archive is unpacked; *steam_closed* and
        *steam_running*: closing Steam for a change and asking whether it runs; *newer_release*: asks GitHub for a
        newer KytyPS5; *covers_home*, *covers_get* and *covers_key*: where the pictures from SteamGridDB are kept, how
        SteamGridDB is asked and the suite's key file (tests never touch the real ones); *user_home*: the home folder
        with the app's own game folder (library.fixed); *drives*: the removable drives looked at for one;
        *log_path*: the app's log file, as the View logs tab shows it (__main__ set it up); *open_url*: opens a URL or
        a folder on the desktop (the Steam link, the save folder); *pads*: the controller reader behind the
        controller state. *steam_play*: starts a game by its Steam address and waits until it runs (Start in Steam);
        *game_start*: starts a command directly, without Steam (Start game)."""
        super().__init__()
        self.setMinimumWidth(WIDTH)                     # never narrower
        self.resize(WIDTH, HEIGHT)
        self.home = home or emulator.emulator_home()
        self.kyty_home = kyty_home or emulator.kyty_home()
        self.kyty_running = kyty_running
        self.kyty_end = kyty_end
        self.steam_dir = steam_dir if steam_dir is not None else steam.find_steam()
        self.fetch = fetch
        self.unpack = unpack
        self.user_home = user_home or Path.home()
        self.drives = drives
        self.steam_closed = steam_closed
        self.steam_running = steam_running
        self.covers_home = covers_home or covers.covers_home(APP_ID)
        self.covers_get = covers_get
        self.covers_key = covers_key
        self.log_path = log_path or applog.log_file(APP_ID)
        self.open_url = open_url
        self.steam_play = steam_play
        self.game_start = game_start
        self.pads = pads or controllers.Reader()        # SDL's list of controllers, for the controller state
        self.controllers: list[str] | None | bool = False   # the controllers last seen; False before the first look
        self.log = applog.logger(APP_ID)
        self._pin_noted = False                         # another build installed than the app brings: logged once
        self.newer: ReleaseInfo | None = None           # KytyPS5's newest release, when newer than the pinned one
        self.release_check = UpdateChecker(self)        # apart from the worker: it runs while the window opens
        self.release_check.finished.connect(self._release_found)
        self.release_check.failed.connect(self._release_check_failed)
        self.settings = KytyPS5Settings(INFO, self)
        self.worker = UpdateChecker(self)            # one job at a time off the GUI thread: a download or Steam
        self.worker.finished.connect(self._job_done)
        self.worker.failed.connect(self._worker_failed)
        self.games: list[Game] = []
        self.in_steam: dict[str, str] = {}
        self.moved: dict[str, str] = {}               # a game found again under another name: its file in Steam
        self._moved_said: set[str] = set()
        self.no_cover: set[str] = set()               # games in Steam not yet looked up on SteamGridDB, with a key
        self.doubles: dict[str, int] = {}             # games in Steam more than once: how many shortcuts too many
        self.old_lines: set[str] = set()              # games in Steam whose launch line is not their Screen setting's
        self._doubles_said: dict[str, int] = {}
        self.version = ""                               # the installed KytyPS5, "" when none is
        self.folders: list[Path] = []

        header = AppHeader(APP_NAME)                # the version is behind the info symbol
        # The states at the right end of the title row as round symbols, green while all is well and
        # orange otherwise; each gives its state in its tooltip. The info symbol comes after them.
        self.pill = style.state_symbol("KytyPS5", symbols.install)          # installed and ready
        header.add_action(self.pill)
        self.controller = style.state_symbol("Controller", symbols.gamepad)    # whether a controller is connected
        header.add_action(self.controller)
        self.steam_state = style.state_symbol("Steam", symbols.steam)    # whether Steam runs and is signed in
        header.add_action(self.steam_state)                 #: a game in Steam starts only then
        self._steam_on: bool | None = None
        self.controller_timer = QTimer(self)
        self.controller_timer.setInterval(self.CONTROLLER_POLL)
        self.controller_timer.timeout.connect(self.show_controller)
        self.controller_timer.timeout.connect(self.show_steam)
        self.controller_timer.timeout.connect(self.show_exit)
        self.show_steam()
        self.controller_timer.start()
        self.refresh_pill = style.action_pill("Refresh", "Click to refresh", "Read the state again and look for games")
        self.refresh_pill.clicked.connect(self.refresh)
        # The version is a pill: its menu puts another installed
        # build in use, or opens the version manager (core's builds_dialog).
        self.emulator_box = style.action_pill("—", "KytyPS5 version", VERSIONS_TIP)
        self.versions_menu = QMenu(self)
        self.emulator_box.clicked.connect(self.on_versions_menu)
        self.steam_box = MetricBox("Available in Steam", style.ACCENT)
        # The info symbol: the app's version, the release notes and
        # the wiki, which were a line under the pills.
        self.about = style.about_symbol(APP_NAME, __version__,
                                        style.popup_link(emulator.RELEASE_PAGE, "KytyPS5's release notes") + " · "
                                        + style.popup_link(MANUAL_URL, "Wiki"))
        header.add_action(self.about)

        # What there is to do, as pills the size of the header's: what it is for in large type (KytyPS5), what the pill
        # does under it (Install, Uninstall). A third of the width each, as in the other managers: the last third
        # stays empty.
        self.install_pill = style.action_pill("KytyPS5", "Install", f"Download KytyPS5 {emulator.VERSION} from GitHub "
                                                                  "and check it")
        self.install_pill.clicked.connect(self.on_install)
        self.remove_pill = style.action_pill("KytyPS5", "Uninstall", "Remove the installed KytyPS5. Its saves stay")
        self.remove_pill.clicked.connect(self.on_remove)
        # Games Uninstall: a pill in place of the Remove game… button under the table
        self.remove_game_pill = style.action_pill("Games", "Uninstall", UNINSTALL_GAME_TIP)
        self.remove_game_pill.clicked.connect(self.on_remove_game)
        # The order, as Win shadPS4 Manager's. The header: KytyPS5's version, Install and
        # Uninstall, then Refresh. The row under it: the games' Uninstall and Available in Steam
        # (the Your games box went: the table lists them). Each row's pills share the width in equal parts.
        self.header_pills = [self.emulator_box, self.install_pill, self.remove_pill, self.refresh_pill]
        for box in self.header_pills:
            box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            header.add_second(box, 1)
        self.actions = [self.remove_game_pill]    # the row's pills that act
        self.second_row = [self.remove_game_pill, self.steam_box]
        actions = QHBoxLayout()
        actions.setSpacing(8)
        for pill in self.second_row:                    # each a third of the width, whatever the window's
            pill.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            actions.addWidget(pill, 1)
        actions.addStretch(1)

        grid = QGridLayout()        # the state of each: KytyPS5, the game folder
        grid.setColumnStretch(1, 1)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(6)
        self.emulator_state, self.folders_state = (self._state_label() for _ in range(2))
        # The game folders by name, what goes in them behind the info symbol.
        self.folders_info = InfoButton("", "About the game folder")
        for row, (name, state) in enumerate((("KytyPS5", self.emulator_state), ("Game folder", self.folders_state))):
            grid.addWidget(self._name_label(name), row, 0)
            grid.addWidget(_with_info(state, self.folders_info) if state is self.folders_state else state, row, 1)
        # A second column beside the states: the KytyPS5 version installed
        self.version_state = self._state_label()
        second = QGridLayout()
        second.setColumnStretch(1, 1)
        second.setHorizontalSpacing(14)
        second.setVerticalSpacing(6)
        second.addWidget(self._name_label("Installed version"), 0, 0)
        second.addWidget(self.version_state, 0, 1)
        # The recording's keys, which the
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

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["In Steam", "Game title", "Title ID", "Version", "Folder", "Screen setting"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        head = self.table.horizontalHeader()
        for column, mode in enumerate((QHeaderView.ResizeMode.ResizeToContents, QHeaderView.ResizeMode.Stretch,
                                       QHeaderView.ResizeMode.ResizeToContents,
                                       QHeaderView.ResizeMode.ResizeToContents, QHeaderView.ResizeMode.Stretch,
                                       QHeaderView.ResizeMode.ResizeToContents)):
            head.setSectionResizeMode(column, mode)
        self.table.itemChanged.connect(lambda _item: self._update_buttons())
        self.table.itemSelectionChanged.connect(self._update_buttons)

        # Exit KytyPS5: the first button of the row, on while KytyPS5 runs; a click ends it at once
        self.exit_button = QPushButton("Exit KytyPS5")
        self.exit_button.setToolTip(EXIT_TIP)
        self.exit_button.clicked.connect(self.on_exit_kyty)
        self.show_exit()
        self.covers_button = QPushButton("Steam artwork…")
        self.covers_button.setToolTip("The SteamGridDB API key, one for the whole suite. With it, Update Steam "
                                      "gives each game its cover from SteamGridDB in Steam")
        self.covers_button.clicked.connect(self.on_covers)
        self.steam_button = style.primary_button("Update Steam", STEAM_TIP)
        self.steam_button.clicked.connect(self.on_update_steam)
        buttons = QHBoxLayout()
        # What the boxes and Start game do, behind an info symbol
        self.steam_info = InfoButton("A checkmark before a game adds the game to Steam. Screen setting sets how it "
                                     "fills the screen. When you click Start in "
                                     f"Steam, the game starts from {style.link(self, STEAM_URL, 'Steam')}. Start "
                                     "game starts it directly, without Steam.",
                                     "About the games and Steam")
        self.steam_info.opens = lambda _url: self.open_steam()      # the app opens Steam itself (open_steam)
        buttons.addWidget(self.steam_info)
        buttons.addStretch(1)
        buttons.addWidget(self.exit_button)
        buttons.addWidget(self.covers_button)
        buttons.addWidget(self.steam_button)
        games_page = QWidget()
        games = QVBoxLayout(games_page)
        games.setContentsMargins(0, 8, 0, 0)
        games.addWidget(self.table, 1)
        games.addLayout(buttons)

        # View logs: the app's own log or what KytyPS5 printed, chosen above it (core's
        # log_page)
        self.log_page = LogPage(APP_NAME, "KytyPS5", self.log_path,
                                "Everything the app said and did, newest last.")
        self.output = self.log_page.output
        self.tabs = QTabWidget()
        # The six tabs share the whole width, the last one up to the window\'s margin
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setExpanding(True)
        self.tabs.tabBar().setDrawBase(False)           # no line over the tabs, which that mode draws
        self.tabs.addTab(games_page, "Your games")
        # Start game starts the chosen game directly, Start in Steam through Steam; beside Your games, where the game is chosen
        self.start_tab = ActionTab(self.tabs, "Start game", START_TIP, self.on_start_game)
        self.steam_tab = ActionTab(self.tabs, "Start in Steam", START_STEAM_TIP, self.on_start_in_steam)
        # Memory cards: the folder with KytyPS5's saves, a tab that is a button
        self.saves_tab = ActionTab(self.tabs, "Memory cards", SAVES_TIP, self.on_memory_cards)
        # The log's tab is View logs
        self.tabs.addTab(self.log_page, "View logs")
        # Clear logs: beside the View logs tab, a tab that is a button and empties the log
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
        version = QLabel(f"{APP_NAME} {__version__} · core {CORE_VERSION} · KytyPS5 {emulator.VERSION}")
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
        """What a state line is about, bold, with a colon."""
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
        self.folders = library.fixed(self.user_home, self.drives)
        self.games = scan(self.folders)
        try:
            self.in_steam = shortcuts.in_steam(self.steam_dir) if self.steam_dir else {}
            self.doubles = shortcuts.doubles(self.steam_dir) if self.steam_dir else {}
            self.no_cover = ({str(g.eboot) for g in self.games if str(g.eboot) in self.in_steam
                              and not covers.known(self.covers_home, shortcuts.cover_name(g))}
                             if covers.read_key(self.covers_key) else set())
        except OSError:
            self.in_steam, self.no_cover = {}, set()
            self.doubles = {}
        try:
            self.old_lines = (shortcuts.old_lines(self.steam_dir, self.games, LOGO_PATH, self.screen_of)
                              if self.steam_dir else set())
        except OSError:
            self.old_lines = set()
        # A game renamed or moved after it was put in Steam keeps its mark: known by its code, else its file's size.
        found = {str(g.eboot): renamed.identity(g.title_id, g.eboot) for g in self.games}
        known = renamed.load(self.settings.qsettings)
        self.moved = renamed.follow(known, found, self.in_steam)
        renamed.remember(self.settings.qsettings, known, found, self.in_steam)
        self._show_state()
        self._fill_table()
        # The same game in Steam more than once: said once, and Update Steam leaves one
        if self.doubles and self.doubles != self._doubles_said:
            titles = {str(g.eboot): g.title for g in self.games}
            names = [f"{titles.get(key) or self.in_steam.get(key) or key} ({extra + 1} times)"
                     for key, extra in self.doubles.items()]
            self.say(f"In Steam more than once: {', '.join(names)}. Update Steam leaves one of each.", ok=False)
        self._doubles_said = dict(self.doubles)
        if self.moved and set(self.moved) != self._moved_said:
            self._moved_said = set(self.moved)
            titles = [g.title for g in self.games if str(g.eboot) in self.moved]
            self.say(f"Found again under a new name or in another folder, with its Steam mark: {', '.join(titles)}. "
                     "Update Steam brings the shortcut in Steam up to date.")

    def show_steam(self) -> None:
        """Steam's state beside the title, green while it runs and is signed in, orange otherwise."""
        on = steam.signed_in(self.steam_dir)
        if on == self._steam_on:
            return
        self._steam_on = on
        self.steam_state.set_status("Steam signed in" if on else "Steam not signed in", "ok" if on else "bad",
                                    STEAM_ON if on else STEAM_OFF)

    def show_controller(self) -> None:
        """The controller state beside the title: a game started from Steam reads the controller that is there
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
                                       "ok", "Connected: " + ", ".join(found) + ". A game started from Steam "
                                       "reads it.")
        else:
            self.controller.set_status("No controller", "warn",
                                       "No controller is connected. Switch it on, or wake it, before you start a "
                                       "game from Steam.")
            if first:
                self.log.warning("No controller was connected when the window opened.")

    def say(self, text: str, ok: bool = True) -> None:
        """What the window has to say: the line under the tabs, the View logs tab and the log file."""
        self.running.setStyleSheet("font-weight:600;" + ("" if ok else f"color:{style.BAD};"))
        self.running.setText(text)
        self.note(text, ok)

    def note(self, text: str, ok: bool = True) -> None:
        """Into the View logs tab and the log file only: something that happened, not what the window is doing now."""
        (self.log.info if ok else self.log.error)(text)
        stamp = time.strftime(applog.DATE)
        self.log_page.add_line(f"{stamp} {'INFO' if ok else 'ERROR'} {text}")

    def on_clear_logs(self) -> None:
        """Clear logs: the log the View logs tab shows emptied, the app's or the emulator's
       , with the older ones kept beside it, and the tab with it. Said in the line under the
        tabs only, so the log stays empty."""
        failed = self.log_page.clear(APP_ID)
        if failed is not None:
            self.say(f"The log could not be cleared: {private(failed)}", ok=False)
            return
        self.running.setStyleSheet("font-weight:600;")
        self.running.setText("The log was cleared.")

    def _show_state(self) -> None:
        pinned = emulator.VERSION
        if not self.version:
            self.emulator_state.setText(NOT_INSTALLED)
            self.emulator_box.set_value("—", VERSIONS_TIP)
            tip = (f"Install downloads KytyPS5 {pinned}, the build this version of the app installs, and checks it "
                   "before installing it.")
        else:
            self.emulator_state.setText(INSTALLED)
            self.emulator_box.set_value(_short(self.version),              # the build in full in the tip
                                        f"KytyPS5 {self.version}. {VERSIONS_TIP}")
            if self.version != pinned:
                tip = (f"KytyPS5 {self.version} is in use. This version of the app installs {pinned}. Install puts "
                       "that build back in use.")
                if not self._pin_noted:
                    self.note(tip)
                    self._pin_noted = True
            else:
                tip = f"KytyPS5 {pinned}, the build this version of the app installs. Not every game starts"
        if self.newer is not None:
            tip += (f"\nKytyPS5 {self.newer.version} is out ({self.newer.published}). A later version of this app "
                    f"brings a newer build.\nWhat is new: {self.newer.url}")
        self.emulator_state.setToolTip(tip)
        self.version_state.setText(escape(self.version) if self.version else "—")   # whole: the pill shortens it
        self.version_state.setToolTip(tip)

        # The app's own folders: the home folder's, and a removable drive's when it has one.
        where = ", ".join(f"<b>{escape(private(f))}</b>" for f in self.folders)
        self.folders_state.setText(where)
        self.folders_info.set_text(f"Drop your games in {escape(private(self.user_home / library.GAMES_HOME))}, each "
                                   "in a folder of its own (with eboot.bin). A USB drive or an SD card with a "
                                   "Games/PS5 folder is also checked for content.")
        self.folders_state.setToolTip("\n".join(private(f) for f in self.folders)
                                      + f"\n{len(self.games)} game(s) found, up to {MAX_DEPTH} folders deep.")
        found = {str(g.eboot) for g in self.games}
        self.steam_box.set_value(str(len(found & set(self.in_steam))))

        if not self.version:
            self.pill.set_status("Not installed", "warn", "Install KytyPS5 first.")
        elif not self.games:
            self.pill.set_status("No games", "neutral", "Put your games in Games/PS5.")
        else:
            self.pill.set_status("Ready", "ok", "KytyPS5 is installed and games were found.")

    def _release_check_failed(self, _error: BaseException) -> None:
        """release_check's check raised (in the app's log): quiet, as when it finds nothing."""
        self._release_found(None)

    def _release_found(self, release: ReleaseInfo | None) -> None:
        self.newer = release
        if release is not None:
            self._show_state()
            self.note(f"KytyPS5 {release.version} is out ({release.published}). A later version of this app brings a "
                      f"newer build. What is new: {release.url}")

    def _fill_table(self) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.games))
        for row, game in enumerate(self.games):
            box = QTableWidgetItem()
            box.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            box.setCheckState(Qt.CheckState.Checked if str(game.eboot) in self.in_steam or str(game.eboot) in self.moved
                              else Qt.CheckState.Unchecked)
            box.setToolTip(f"In Steam {self.doubles[str(game.eboot)] + 1} times: Update Steam leaves one"
                           if str(game.eboot) in self.doubles else "In Steam" if str(game.eboot) in self.in_steam else
                           "Not in Steam")
            self.table.setItem(row, STEAM, box)
            for column, text in ((GAME, game.title), (SERIAL, game.title_id), (VERSION, game.version),
                                 (FOLDER, game.folder.name or private(game.folder))):
                self.table.setItem(row, column, QTableWidgetItem(text))
            self.table.item(row, FOLDER).setToolTip(private(game.folder))   # the folder's name; the path as the tip
            self.table.setCellWidget(row, SCREEN, self._screen_box(game))
        self.table.blockSignals(False)
        self._update_buttons()

    def screen_of(self, game: Game) -> str:
        """The game's Screen setting, as kept in the app's settings; full screen until one is chosen."""
        kept = str(self.settings.qsettings.value(screen.key(game), screen.FULL))
        return kept if kept in screen.SCREENS else screen.FULL

    def _screen_box(self, game: Game) -> QComboBox:
        """How the game fills the screen: full screen, or a window of 1280x720; kept in the app's settings and put
        on the line that starts the game."""
        box = QComboBox()
        for name, text in screen.SCREENS.items():
            box.addItem(text, name)
        box.setCurrentIndex(max(box.findData(self.screen_of(game)), 0))
        box.setToolTip(screen.TIP)
        box.currentIndexChanged.connect(lambda _index, g=game, b=box: self.set_screen(g, b.currentData()))
        return box

    def set_screen(self, game: Game, chosen: str) -> None:
        """The Screen setting chosen for *game*: kept, and said. It counts from the game's next start; a game in
        Steam gets it with Update Steam, which lights up for it."""
        self.settings.qsettings.setValue(screen.key(game), chosen)
        self.settings.sync()
        text = f"{game.title}: {screen.SCREENS[chosen]}."
        if str(game.eboot) in self.in_steam and self.steam_dir is not None:
            try:
                self.old_lines = shortcuts.old_lines(self.steam_dir, self.games, LOGO_PATH, self.screen_of)
            except OSError:
                pass
            if str(game.eboot) in self.old_lines:
                text += " Click Update Steam to give the game in Steam the same."
        self.say(text)
        self._update_buttons()

    def ticked(self) -> list[Game]:
        return [g for row, g in enumerate(self.games)
                if self.table.item(row, STEAM).checkState() == Qt.CheckState.Checked]

    def chosen(self) -> Game | None:
        rows = self.table.selectionModel().selectedRows()
        return self.games[rows[0].row()] if rows and rows[0].row() < len(self.games) else None

    def steam_plan(self) -> tuple[list[Game], list[Game]]:
        """(games to add or bring up to date, games to take out): the ticked ones in, the others out, and the
        shortcuts of games no longer found out too."""
        add = self.ticked()
        found = {str(g.eboot) for g in self.games}
        remove = [g for g in self.games if str(g.eboot) in self.in_steam and g not in add]
        remove += [Game(Path(file), name) for file, name in self.in_steam.items() if file not in found]
        return add, remove

    def _update_buttons(self) -> None:
        idle = not self.worker.running
        installed_ = bool(self.version)
        self.refresh_pill.setEnabled(idle)
        self.install_pill.setEnabled(idle and self.version != emulator.VERSION)
        self.emulator_box.setEnabled(idle)
        self.remove_pill.setEnabled(idle and installed_)
        self.covers_button.setEnabled(idle)
        self.remove_game_pill.setEnabled(idle and self.chosen() is not None)
        add, remove = self.steam_plan()
        named = shortcuts.names(add)        # a name in Steam that differs is renamed
        stale = self.no_cover | self.old_lines
        changed = bool(remove) or bool(self.doubles) or any(self.in_steam.get(str(g.eboot)) != named[g.eboot]
                                                            or str(g.eboot) in stale for g in add)
        self.steam_button.setEnabled(idle and changed and self.steam_dir is not None)
        if self.steam_dir is None:
            self.steam_button.setToolTip("Steam was never started on this system. Start it once first")
        else:
            self.steam_button.setToolTip(STEAM_TIP)

    # --- Actions ----------------------------------------------------------------------------------------------

    def _ask(self, title: str, text: str) -> bool:
        answer = QMessageBox.question(self, window_title(title), text)
        return answer == QMessageBox.StandardButton.Yes

    def _start(self, text: str, job) -> None:
        if self.worker.start(job):
            self.running.setStyleSheet("font-weight:600;")
            self.running.setText(text)
            self.log.info(text)
            self._update_buttons()

    def _worker_failed(self, error: BaseException) -> None:
        """worker's job raised (in the app's log): said through _job_done's failure path."""
        self._job_done((False, failure_text(error, log_tab=True)))

    def _job_done(self, result: tuple[bool, str]) -> None:
        ok, message = result[0], private(result[1])     # a path in an error: the user's folders as ~
        self.refresh()
        self.say(message, ok)

    def on_install(self) -> None:
        if not emulator.unchanged(self.home) and not self._ask(
                "Install", f"Download KytyPS5 {emulator.VERSION} from GitHub (about {emulator.SIZE_MB} MB)?\n\nThe app "
                f"checks the file against the SHA-256 it holds for it.\nThen it installs KytyPS5 in {self.home}."):
            return
        home, fetch, unpack = self.home, self.fetch, self.unpack

        def job() -> tuple[bool, str]:
            try:
                return True, emulator.install(home, fetch, unpack=unpack)
            except (emulator.EmulatorError, OSError) as error:
                return False, f"KytyPS5 was not installed: {error}"
        self._start(f"Downloading KytyPS5 {emulator.VERSION}…", job)

    def on_versions_menu(self) -> None:
        """The version pill's menu: the builds installed, then Manage versions…."""
        fill_menu(self.versions_menu, self.home, emulator.MEMBER, emulator.VERSION, self.use_build,
                  self.on_versions)
        self.versions_menu.popup(self.emulator_box.mapToGlobal(self.emulator_box.rect().bottomLeft()))

    def use_build(self, folder: str) -> None:
        try:
            builds.use(self.home, folder, emulator.MEMBER)
        except (builds.BuildError, OSError) as error:
            self.say(f"KytyPS5 {folder} was not put in use: {error}", ok=False)
            return
        self.refresh()
        self.say(f"KytyPS5 {folder} is in use." + ("" if folder == emulator.VERSION else
                                                   f" This version of the app installs {emulator.VERSION}."))

    def on_versions(self) -> None:
        """The version manager (core's BuildsDialog): every build installed and every build on GitHub."""
        home, fetch, unpack = self.home, self.fetch, self.unpack
        dialog = BuildsDialog("KytyPS5", home, emulator.MEMBER, emulator.tested(), emulator.available,
                              lambda build: emulator.install_build(home, build, fetch, unpack=unpack), self,
                              pill=style.action_pill, running=self.kyty_running, custom=emulator.CUSTOM,
                              custom_filter=emulator.CUSTOM_FILTER,
                              add_custom=lambda folder, path, member: builds.add_custom(folder, path, member,
                                                                                        unpack=unpack))
        dialog.changed.connect(self.refresh)
        style.apply(dialog)
        dialog.exec()
        self.refresh()

    def on_remove(self) -> None:
        text = "Remove the installed KytyPS5, every build of it?\n\nIts saves stay."
        if self.in_steam:
            text += "\nThe games in Steam no longer start until it is installed again."
        if self._ask("Remove", text):
            emulator.remove(self.home)
            self.refresh()
            self.say("KytyPS5 was removed.")

    def show_exit(self) -> None:
        """Exit KytyPS5 is on while KytyPS5 runs."""
        self.exit_button.setEnabled(self.kyty_running())

    def on_exit_kyty(self) -> None:
        """Exit KytyPS5: KytyPS5 and everything it started end at once, with no question."""
        if self.kyty_end():
            self.say("KytyPS5 was ended.")
        else:
            self.say("KytyPS5 was not running.")
        self.show_exit()

    def on_memory_cards(self) -> None:
        """The Memory cards tab: the folder with KytyPS5's saves, in Explorer."""
        saves = self.kyty_home / emulator.SAVES
        if not saves.is_dir():
            self.say(f"There are no saves yet. KytyPS5 keeps them in {private(saves)}.", ok=False)
        elif self.open_url(str(saves)):
            self.note(f"The save folder {private(saves)} was opened.")
        else:
            self.say("The save folder could not be opened.", ok=False)

    def open_steam(self) -> None:
        """The Steam link: Steam's library on the desktop (Steam starts when it does not run)."""
        if self.open_url(STEAM_URL):
            self.note("Steam was opened.")
        else:
            self.say("Steam could not be opened.", ok=False)

    def on_remove_game(self) -> None:
        """Games Uninstall (before deleting anything, the user decides what to keep): a window lists what of the chosen game would go, a row each with its size,
        every row ticked; unticking keeps it, Delete marked deletes the rows still ticked (read-only files too) off
        the window's thread, its Steam shortcut through Steam, and Cancel deletes nothing. The saves stay."""
        game = self.chosen()
        if game is None:
            return
        items, why = library.removal_items(game, self.folders, self.games, str(game.eboot) in self.in_steam)
        if not items:
            self.say(why, ok=False)
            return
        if KeepDialog(f"Remove {game.title}", items, self).exec() != QDialog.DialogCode.Accepted:
            self.say("Nothing was deleted.")
            return
        chosen = keep.chosen(items)
        kept = [item.label for item in items if not item.delete]
        paths = [path for item in chosen for path in item.paths]
        take_out = any(item.key == library.STEAM_ITEM for item in chosen)
        folder, closed, existing = self.steam_dir, self.steam_closed, self.in_steam
        title = game.title

        def job() -> tuple[bool, str]:
            failed = keep.delete(paths)
            gone = [item.label for item in chosen if item.paths and not any(item.label.startswith(f.split(" (")[0])
                                                                                for f in failed)]
            if take_out and folder is not None:
                try:
                    closed(lambda: steam.write_shortcuts(folder, shortcuts.changes([], [game], LOGO_PATH, existing)))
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
        """The Start game tab: the chosen game started directly,
        without Steam, in the app's play mode as its shortcut in Steam starts it (core's processes.start). Off the
        window's thread, the line says the game runs once KytyPS5 does."""
        game = self.chosen()
        if game is None:
            self.say("Choose a game under Your games first: Start game starts the chosen one.", ok=False)
            return
        if self.worker.running:
            self.say("Wait until what runs now has finished, then start the game.", ok=False)
            return
        if not self.version:
            self.say("Install KytyPS5 first: Start game starts the game in it.", ok=False)
            return
        if self.kyty_running():
            self.say(RUNNING_START, ok=False)
            return
        command = shortcuts.command(game, self.screen_of(game))
        start, started, title = self.game_start, self.kyty_running, game.title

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

    def on_start_in_steam(self) -> None:
        """The Start in Steam tab: the chosen game started through Steam,
        as its shortcut there starts it (steam://rungameid/ with the shortcut's number). Off the window's thread,
        with core's play(): a Steam that does not run is started and waited for before the game's address is given,
        and the line says the game runs only once KytyPS5 does."""
        game = self.chosen()
        if game is None:
            self.say("Choose a game under Your games first: Start in Steam starts the chosen one in Steam.", ok=False)
            return
        if self.worker.running:
            self.say("Wait until what runs now has finished, then start the game.", ok=False)
            return
        number = (steam.shortcut_number(self.steam_dir, shortcuts.for_game(game))
                  if self.steam_dir is not None and str(game.eboot) in self.in_steam else None)
        if number is None:
            self.say(f"{game.title} is not in Steam yet: check it and press Update Steam first.", ok=False)
            return
        if self.kyty_running():
            self.say(RUNNING_START, ok=False)
            return
        url, title = steam.play_url(number), game.title
        play, open_url, started = self.steam_play, self.open_url, self.kyty_running

        def job() -> tuple[bool, str]:
            try:
                play(url, open_url, started)
            except steam.SteamError as error:
                return False, f"{title} was not started: {error}"
            return True, f"{title} runs, started through Steam."
        self._start(f"Starting {title} through Steam, which starts first when it does not run…", job)

    def on_update_steam(self) -> None:
        if self.steam_dir is None:
            return
        add, remove = self.steam_plan()
        if add and not self.version:
            self.say("Install KytyPS5 first: the games in Steam start it.", ok=False)
            return
        text = f"{len(add)} game(s) in Steam" + (f", {len(remove)} taken out." if remove else ".")
        if self.doubles:
            text += f"\n{sum(self.doubles.values())} double shortcut(s) taken out: each game stays in Steam once."
        if self.steam_running():
            text += "\n\nSteam closes for it and starts again in the background."
        if not self._ask("Steam", text):
            return
        folder, closed, existing = self.steam_dir, self.steam_closed, self.in_steam
        key, home, get = covers.read_key(self.covers_key), self.covers_home, self.covers_get
        screen_of = self.screen_of

        def job() -> tuple[bool, str]:
            # The pictures first, off the GUI thread; the artwork is drawn here too, on QImage only.
            notes = (covers.fetch([(shortcuts.cover_name(g), g.title) for g in add], shortcuts.COVERS, key, home,
                                  get) if key else [])
            changes = shortcuts.changes(add, remove, LOGO_PATH, existing,
                                        found=lambda g: covers.art(home, shortcuts.cover_name(g), shortcuts.COVERS),
                                        screen_of=screen_of)
            found: dict[str, str] | None = {}
            extra: list[str] = []

            def change() -> None:
                # Read back right after the write, while Steam is still closed: whether the shortcuts were written
                # as the app reads them, before Steam touches the file. A failed read is said, not passed over.
                nonlocal found
                steam.write_shortcuts(folder, changes)
                try:
                    found = shortcuts.in_steam(folder)
                except OSError as error:
                    found = None
                    extra.append(f"Steam's file could not be read back: {error}")

            try:
                restarted = closed(change)
            except (steam.SteamError, steam.ShortcutError, OSError) as error:
                return False, "\n".join([*notes, f"Steam was not changed: {error}"])
            if found is not None:
                missing = [g.title for g in add if str(g.eboot) not in found]
                if missing:
                    extra.append(f"Read back from Steam's file, {len(add) - len(missing)} of the {len(add)} game(s) "
                                 f"are there. Not there: {', '.join(missing)}.")
            again = " Steam was closed for it and starts again in the background." if restarted else ""
            return True, "\n".join([*notes, f"{len(add)} game(s) in Steam, under Non-Steam in the library"
                                              f"{f'; {len(remove)} taken out' if remove else ''}.{again}", *extra])
        self._start("Looking up covers and changing Steam's shortcuts…" if key else "Changing Steam's shortcuts…",
                    job)

    def on_covers(self) -> None:
        """Asks for the suite's SteamGridDB API key; empty turns the lookup off (the pictures kept stay in use)."""
        if covers.edit_key(self, self.covers_key, "Update Steam"):
            self.refresh()
            self.say("The SteamGridDB key was changed." if covers.read_key(self.covers_key) else
                     "The SteamGridDB key was taken out. The pictures the app already has stay in use.")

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


def _short(version: str) -> str:
    """The version pill's value: a release's date, or "custom" (the pill is not wide enough for the rest); the
    whole name is in its tip."""
    if not version:
        return "—"
    return "custom" if version.startswith(builds.CUSTOM_PREFIX) else version[:10]
