# SPDX-License-Identifier: GPL-3.0-or-later
"""The main window: the header with PCSX2's pills (its version, Install, Uninstall) and Refresh; the row under it with the
games' and the BIOS's Uninstall and Play time; two columns, the state of each (PCSX2, the BIOS, the game folders) and the
installed version beside them (the owner's order of 20-11-2026, BC-250 shadPS4 Manager's); then the tabs: the games
found, each with how it fills the screen; the memory cards (memcard_page.py); and the app's log. Downloading PCSX2,
asking GitHub for a newer one and changing Steam's files run off the GUI thread; nothing here needs an administrator.
The look is the managers' black design with the amber (core's gaming.py, through style.py).

Nothing goes into Steam any more: Win Game Loader starts the games (owner, 26-12-2026). Steam Clean up, the last pill of
the second row, takes out the shortcuts that earlier versions made, and is there only while Steam has some.

PCSX2's own window holds its settings (PCSX2 settings, under the games; owner, 29-11-2026: the app's Settings tab
went, as in BC-250 KytyPS5 Manager). The tab beside Your games, Start game, starts the chosen game directly, in the
app's play mode. While PCSX2 is installed and not running, the window keeps PCSX2's settings at what the app owns
(pcsx2_settings.py), so a game goes straight into the game. What the window says it also writes to the app's log
(core's applog), shown in the View logs tab; PCSX2's last run (the game, the play time, the controller, from PCSX2's
own log) goes there too, once, when the window next looks."""

from __future__ import annotations

import logging
import time
from html import escape
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QGridLayout, QHBoxLayout, QHeaderView,
                             QInputDialog, QLabel, QMainWindow, QPushButton,
                             QSizePolicy, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from bc250_core import SUITE_MANUAL_URL, applog, steam, upstream, window_title
from bc250_core import __version__ as CORE_VERSION
from bc250_core import keep, processes
from bc250_core import builds, pcsx2_catalog as catalogue, recorder
from bc250_core import symbols
from bc250_core.action_tab import ActionTab
from bc250_core.builds_dialog import BuildsDialog, fill_menu
from bc250_core.full import popups
from bc250_core.full.popups import MessageBox
from bc250_core.keep_dialog import KeepDialog
from bc250_core.log_page import LogPage
from bc250_core.platform import notify, private
from bc250_core.ps2_games import Game, scan
from bc250_core.settings import SettingsStore
from bc250_core.updates import ReleaseInfo, UpdateChecker, failure_text
from bc250_core.widgets import AppHeader, MetricBox, WrappedLabel

from . import APP_ID, APP_NAME, INFO, LOGO_PATH, __version__, controllers, emulator, library, memcards
from . import pcsx2_settings
from . import shortcuts, style, userdata
from .memcard_page import MemcardPage
from .style import InfoButton

MANUAL_URL = f"{SUITE_MANUAL_URL}apps/pcsx2/"
CLEAN_TIP = ("Take the shortcuts that this app made out of Steam. Your games stay. If Steam runs, it closes for the "
             "change and starts again")
START_TIP = "Start the game you chose under Your games. It starts directly, without Steam"
START_WAIT = 30                         # seconds Start game waits for PCSX2 to run
EXIT_TIP = "End PCSX2 at once, with no question. A game that is running ends without saving"
CLEAR_TIP = "Empty the log that View logs shows, and remove the older files beside it"
KINDS = {"iso": "ISO", "chd": "CHD", "cso": "CSO", "zso": "ZSO", "gz": "GZ"}
RUNNING = "PCSX2 is running. Close it first, because it would write its own settings over the change."
GAME, SERIAL, KIND, FILE, SCREEN = range(5)          # the table's columns (the screen last; owner)
WIDTH = 900                             # the window opens this wide, and is never narrower (owner, 18-11-2026)
HEIGHT = 606                            # the window opens this high (owner, 18-11-2026); it was 800
# The emulator's line: the state alone, the same words in every manager (owner, 07-11-2026); the version and the
# advice are in its tip.
NOT_INSTALLED = "Not installed. Install it with the Install button."
INSTALLED = "Installed. Uninstall with the Uninstall button."
VERSIONS_TIP = "Put another installed PCSX2 build in use, or download one in the version manager"


RUNNING_REMOVE = "PCSX2 is running. Close it first, then remove the game."
RUNNING_START = "PCSX2 is running. Close it first, then start the game."
UNINSTALL_GAME_TIP = ("Delete the game chosen under Your games from the disk. A window first lists what would go. "
                      "Uncheck what you want to keep. The app deletes nothing before you confirm")


def _several(count: int) -> str:
    return "1 shortcut" if count == 1 else f"{count} shortcuts"


class Pcsx2Settings(SettingsStore):
    DEFAULTS: dict = {"session_logged": ""}     # PCSX2's log as last written into the app's log (its time)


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

    def __init__(self, home: Path | None = None, pcsx2_home: Path | None = None, steam_dir: Path | None = None,
                 fetch: emulator.Download = emulator.download, unpack: builds.Unpack = builds.tar_unpack,
                 steam_closed=steam.with_steam_closed, steam_running=steam.steam_running,
                 newer_release=emulator.newer_release, pcsx2_running=memcards.pcsx2_running,
                 pcsx2_end=memcards.pcsx2_end,
                 log_path: Path | None = None,
                 pads: controllers.Reader | None = None,
                 user_home: Path | None = None, drives: Callable[[], list[Path]] = library.removable_drives,
                 game_start=processes.start,
                 tar_ready: Callable[[], str] = lambda: builds.tar_ready(seven_zip=True),
                 runtime_missing: Callable[[], list[str]] = emulator.runtime_missing):
        """*home*: where the app installs PCSX2; *pcsx2_home*: PCSX2's own folder; *steam_dir*: Steam's folder
        (None: looked up); *fetch*: the download and *unpack*: how its archive is unpacked; *steam_closed* and
        *steam_running*: closing Steam for a change and asking whether it runs; *newer_release*: asks GitHub for a
        newer build; *pcsx2_running*: whether PCSX2 runs (its settings are not written then);
        *log_path*: the app's log file, as the View logs tab shows
        it (__main__ set it up); *pads*: the controller reader behind the controller state;
        *user_home*: the home folder with the app's own game folder, Games/PS2 (library.fixed); *drives*: the
        removable drives looked at for one; *game_start*:
        starts a game directly (the play mode and its arguments, Start game); *tar_ready*: why
        Windows' tar cannot unpack PCSX2's archive ("" when it can); *runtime_missing*: the Visual C++ runtime's files
        PCSX2 needs that are missing."""
        super().__init__()
        self.setMinimumWidth(WIDTH)                     # never narrower (owner, 18-11-2026)
        self.resize(WIDTH, HEIGHT)
        popups.fit_screen()                             # the hover text, the menus and the questions, read from the couch
        self.home = home or emulator.emulator_home()
        self.pcsx2_home = pcsx2_home or userdata.pcsx2_home()
        self.steam_dir = steam_dir if steam_dir is not None else steam.find_steam()
        self.fetch = fetch
        self.unpack = unpack
        self.steam_closed = steam_closed
        self.steam_running = steam_running
        self.game_start = game_start
        self.pcsx2_running = pcsx2_running
        self.pcsx2_end = pcsx2_end
        self.user_home = user_home or Path.home()
        self.drives = drives
        self.log_path = log_path or applog.log_file(APP_ID)
        self.tar_ready = tar_ready
        self.runtime_missing = runtime_missing
        self._runtime_said = False                      # the missing runtime: said once
        self.pads = pads or controllers.Reader()        # SDL's list of controllers, for the controller state
        self.controllers: list[str] | None | bool = False   # the controllers last seen; False before the first look
        self.log = applog.logger(APP_ID)
        self._newer_release = newer_release
        self.newer: ReleaseInfo | None = None           # PCSX2's newest build, when newer than the pinned one
        self.release_check = UpdateChecker(self)        # apart from the worker: it runs while the window opens
        self.release_check.finished.connect(self._release_found)
        self.release_check.failed.connect(self._release_check_failed)
        self.settings = Pcsx2Settings(INFO, self)
        self.worker = UpdateChecker(self)            # one job at a time off the GUI thread: a download or Steam
        self.worker.finished.connect(self._job_done)
        self.worker.failed.connect(self._worker_failed)
        self.games: list[Game] = []
        self.in_steam: set[str] = set()                 # the games Steam has a shortcut of this app for, by their file
        self.shortcuts = self._shortcuts_said = 0       # how many shortcuts of this app Steam has, and as last said
        self.version = ""
        self.replaced = False                       # PCSX2 updated itself to a build the app does not install
        self._pin_noted = False                     # another release installed than the app brings: logged once
        self.bios: list[Path] = []
        self.folders: list[Path] = []
        self.catalogue_dir = self._catalogue()      # PCSX2's titles and patches, in the build in use

        header = AppHeader(APP_NAME)                # the version is behind the info symbol
        # The states at the right end of the title row as round symbols (owner, 06-12-2026), green while all is well and
        # orange otherwise; each gives its state in its tooltip. The info symbol comes after them.
        self.pill = style.state_symbol("PCSX2", symbols.install)          # installed and ready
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
        self.emulator_box = style.action_pill("—", "PCSX2 version", VERSIONS_TIP)
        self.versions_menu = popups.Menu(self, symbols=False, keep=True)
        self.emulator_box.clicked.connect(self.on_versions_menu)
        # The info symbol (owner, 06-12-2026): the app's version, the release notes and the wiki, which were a
        # line under the pills (owner, 18-11-2026: the two links alone; what the app is for is in the wiki).
        self.about = style.about_symbol(APP_NAME, __version__,
                                        style.popup_link(emulator.RELEASE_PAGE, "PCSX2's release notes") + " · "
                                        + style.popup_link(MANUAL_URL, "Wiki"))
        header.add_action(self.about)

        # What there is to do, as pills the size of the header's, spread over the window's width (owner,
        # 24-10-2026): what it is for in large type (PCSX2, BIOS), what the pill does under it (Install,
        # Uninstall). The games and the BIOS dump are put in the app's own folder, Games/PS2 (owner, 03-11-2026:
        # fixed folders, no folder choosing): no pill chooses a folder or a file.
        self.install_pill = style.action_pill("PCSX2", "Install", f"Download PCSX2 {emulator.VERSION} from GitHub "
                                                                  f"(about {emulator.SIZE_MB} MB) and check it")
        self.install_pill.clicked.connect(self.on_install)
        self.remove_pill = style.action_pill("PCSX2", "Uninstall", "Remove every installed build of PCSX2. Its own "
                                                                   "folder with the BIOS, memory cards and settings "
                                                                   "stays")
        self.remove_pill.clicked.connect(self.on_remove)
        self.bios_remove_pill = style.action_pill("BIOS", "Uninstall", "Take a BIOS dump out of PCSX2's BIOS "
                                                                       "folder and out of Games/PS2/BIOS, with the files "
                                                                       "beside it")
        self.bios_remove_pill.clicked.connect(self.on_remove_bios)
        # Games Uninstall (owner, 20-11-2026): a pill in place of the Remove game… button under the table
        self.remove_game_pill = style.action_pill("Games", "Uninstall", UNINSTALL_GAME_TIP)
        self.remove_game_pill.clicked.connect(self.on_remove_game)
        # Play time (owner, 18-11-2026): all games together, as PCSX2 counts it
        self.time_box = MetricBox("Play time", style.ACCENT)
        # Steam Clean up (owner, 26-12-2026): there only while Steam has shortcuts that this app made
        self.clean_pill = style.action_pill("Steam", "Clean up", CLEAN_TIP)
        self.clean_pill.clicked.connect(self.on_clean_steam)
        # The owner's order (20-11-2026), as BC-250 shadPS4 Manager's. The header: PCSX2's version, Install and
        # Uninstall, then Refresh. The row under it: the games' and the BIOS's Uninstall, Play time and Steam's
        # Clean up (the Your games box went: the table lists them). Each row's pills share the width in equal parts.
        self.header_pills = [self.emulator_box, self.install_pill, self.remove_pill, self.refresh_pill]
        for box in self.header_pills:
            box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            header.add_second(box, 1)
        self.actions = [self.remove_game_pill, self.bios_remove_pill, self.clean_pill]    # the row's pills that act
        self.second_row = [self.remove_game_pill, self.bios_remove_pill, self.time_box, self.clean_pill]
        actions = QHBoxLayout()
        actions.setSpacing(8)
        for pill in self.second_row:                    # each a quarter of the width, whatever the window's
            pill.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            actions.addWidget(pill, 1)
        kept = self.clean_pill.sizePolicy()
        kept.setRetainSizeWhenHidden(True)              # its place stays, so the others keep a quarter of the width
        self.clean_pill.setSizePolicy(kept)

        grid = QGridLayout()                            # the state of each: PCSX2, the BIOS, the game folders
        grid.setColumnStretch(1, 1)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(6)
        self.emulator_state, self.bios_state, self.folders_state = (self._state_label() for _ in range(3))
        # The game folders by name, what goes in them behind the info symbol (owner, 12-11-2026).
        self.folders_info = InfoButton("", "About the game folder")
        self.bios_info = InfoButton("", "About the BIOS")
        infos = {self.bios_state: self.bios_info, self.folders_state: self.folders_info}
        for row, (name, state) in enumerate((("PCSX2", self.emulator_state), ("BIOS", self.bios_state),
                                             ("Game folder", self.folders_state))):
            grid.addWidget(self._name_label(name), row, 0)
            grid.addWidget(_with_info(state, infos[state]) if state in infos else state, row, 1)
        # A second column beside the states (owner, 20-11-2026): the PCSX2 version installed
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
        self.table.setHorizontalHeaderLabels(["Game title", "ID", "Type", "File name", "Screen setting"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.itemSelectionChanged.connect(self._update_buttons)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        head = self.table.horizontalHeader()
        for column, mode in enumerate((QHeaderView.ResizeMode.Stretch, QHeaderView.ResizeMode.ResizeToContents,
                                       QHeaderView.ResizeMode.ResizeToContents, QHeaderView.ResizeMode.Stretch,
                                       QHeaderView.ResizeMode.ResizeToContents)):
            head.setSectionResizeMode(column, mode)

        # Exit PCSX2 (owner, 22-11-2026): the first button of the row, on while PCSX2 runs; a click ends it at once
        self.exit_button = QPushButton("Exit PCSX2")
        self.exit_button.setToolTip(EXIT_TIP)
        self.exit_button.clicked.connect(self.on_exit_pcsx2)
        self.show_exit()
        self.pcsx2_button = QPushButton("PCSX2 settings")
        self.pcsx2_button.setToolTip("Open PCSX2's own window for its settings, the controllers and its game list")
        self.pcsx2_button.clicked.connect(self.on_open_pcsx2)
        buttons = QHBoxLayout()
        # What Start game and Screen setting do, behind an info symbol (owner, 18-11-2026, in place of a line of text)
        self.games_info = InfoButton("Start game starts the chosen game directly. Win Game Loader starts your games too. "
                                     "Screen setting sets how a game fills the screen.", "About the games")
        buttons.addWidget(self.games_info)
        buttons.addStretch(1)
        buttons.addWidget(self.exit_button)
        buttons.addWidget(self.pcsx2_button)
        games_page = QWidget()
        games = QVBoxLayout(games_page)
        games.setContentsMargins(0, 8, 0, 0)
        games.addWidget(self.table, 1)
        games.addLayout(buttons)

        self.memcard_page = MemcardPage(self.pcsx2_home, self.pcsx2_running, self.log)
        # View logs (owner, 26-11-2026): the app's own log or what PCSX2 printed, chosen above it (core's
        # log_page)
        self.log_page = LogPage(APP_NAME, "PCSX2", self.log_path,
                                "Everything the app said and did, newest last. Each game started in the play mode is "
                                "here too, with what PCSX2 logged about the run.")
        self.output = self.log_page.output
        self.tabs = QTabWidget()
        # The five tabs share the whole width, the last one up to the window's margin (owner, 18-11-2026)
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setExpanding(True)
        self.tabs.tabBar().setDrawBase(False)           # no line over the tabs, which that mode draws
        self.tabs.addTab(games_page, "Your games")
        # Start game (owner, 12-11-2026): a tab that is a button, beside Your games, where the game is chosen (owner,
        # 18-11-2026). It starts the game directly (owner, 29-11-2026; the Settings tab went for PCSX2's own window).
        self.start_tab = ActionTab(self.tabs, "Start game", START_TIP, self.on_start_game)
        self.tabs.addTab(self.memcard_page, "Memory cards")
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
        version = QLabel(f"{APP_NAME} {__version__} · core {CORE_VERSION} · PCSX2 {emulator.VERSION}")
        version.setStyleSheet("color:palette(placeholder-text);")
        lay.addWidget(version, 0, Qt.AlignmentFlag.AlignRight)
        self.setCentralWidget(central)
        style.apply(self)

        geometry = self.settings.window_state("geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        self.refresh()
        self.release_check.start(self._newer_release)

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
        # Its links take a click too: without the second flag a click on one did nothing (owner, 24-10-2026, in
        # BC-250 shadPS4 Manager's window, built the same way).
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse
                                      | Qt.TextInteractionFlag.LinksAccessibleByMouse)
        return label

    # --- State ------------------------------------------------------------------------------------------------

    def refresh(self) -> None:
        self.version = emulator.installed_version(self.home)
        self.replaced = bool(self.version) and emulator.replaced(self.home)
        self.catalogue_dir = self._catalogue()
        self.bios_dir = userdata.bios_dir(self.pcsx2_home)
        self.folders = library.fixed(self.user_home, self.drives)
        self.sync_bios()
        self.bios = userdata.bios_files(self.bios_dir)
        titles = catalogue.titles(self.catalogue_dir)
        self.games = scan(self.folders, titles)
        self.prepare_pcsx2()
        self.log_session(titles)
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
        self.memcard_page.load()
        self.show_controller()
        # The Visual C++ runtime PCSX2's Windows build needs
        missing = self.runtime_missing() if self.version and not self._runtime_said else []
        if missing:
            self._runtime_said = True
            self.say(f"PCSX2 needs Microsoft's Visual C++ runtime, and {', '.join(missing)} is missing from Windows. "
                     f"Install it from {emulator.RUNTIME_PAGE}", ok=False)

    def _catalogue(self) -> Path:
        """Where the build in use keeps PCSX2's catalog (core's pcsx2_catalog.py); a folder without it
        when none is in use."""
        return catalogue.resources(emulator.build_folder(self.home) or self.home)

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
                                       "the controller when it starts. Select + Start together quit the game.")
        else:
            self.controller.set_status("No controller", "warn",
                                       "No controller is connected. Switch your controller on, or wake it, before you "
                                       "start a game. Without one, PCSX2 plays with the keyboard only, and "
                                       "Select + Start cannot quit the game.")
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

    def show_exit(self) -> None:
        """Exit PCSX2 is on while PCSX2 runs."""
        self.exit_button.setEnabled(self.pcsx2_running())

    def on_exit_pcsx2(self) -> None:
        """Exit PCSX2 (owner, 22-11-2026): PCSX2 and everything it started end at once, with no question."""
        if self.pcsx2_end():
            self.say("PCSX2 was ended.")
        else:
            self.say("PCSX2 was not running.")
        self.show_exit()

    def pcsx2_command(self, *args: str) -> list[str]:
        """The build of PCSX2 in use with its data folder, the app's own (emulator.command)."""
        return emulator.command(self.home, *args)

    def on_open_pcsx2(self) -> None:
        """PCSX2 settings (owner, 18-11-2026, as BC-250 PPSSPP Manager's): PCSX2's own window, the build in use with
        the app's data folder and without a game."""
        try:
            self.game_start(self.pcsx2_command())
        except (emulator.EmulatorError, OSError) as error:
            self.say(f"PCSX2 could not be started: {error}", ok=False)
            return
        self.note("PCSX2's own window was opened.", kind=applog.ACTION)

    def log_session(self, titles: dict[str, str]) -> None:
        """PCSX2's last run, as its own log tells it, into the app's log once: the game (named as the catalog
        names it), how long it was played, until when, and with which controller. PCSX2 writes its log over at
        every start, so a run is lost when another follows before the window looks."""
        session = userdata.last_session(self.pcsx2_home)
        if session is None or not session.serial:               # no log, or no game in that run
            return
        mark = f"{session.ended:.6f}"
        if self.settings.get("session_logged") == mark:
            return
        self.settings.set("session_logged", mark)
        game = f"{titles[session.serial]} ({session.serial})" if session.serial in titles else session.serial
        length = userdata.played(session.seconds) if session.counted else f"about {userdata.played(session.seconds)}"
        until = time.strftime(applog.DATE, time.localtime(session.ended))
        pads = session.controllers
        with_ = (f"with the controller {pads[0]}" if len(pads) == 1 else
                 f"with the controllers {' and '.join(pads)}" if pads else "without a controller")
        self.note(f"{game} was played for {length} in PCSX2 {session.version or '?'}, until {until}, {with_}.")

    def prepare_pcsx2(self) -> bool:
        """PCSX2's settings brought to what the app owns, while PCSX2 is installed and does not run; what changed goes
        to the log. Whether they are as the app wants them."""
        if not self.version or self.pcsx2_running():
            return False
        try:
            done = pcsx2_settings.prepare(self.pcsx2_home)
        except OSError as error:
            self.say(f"PCSX2's settings could not be written: {error}", ok=False)
            return False
        if done:
            self.say(f"PCSX2 set up: {', '.join(done)}.", kind=applog.CHANGE)
        return True

    def sync_bios(self) -> None:
        """The BIOS dump put in Games/PS2/BIOS copied into PCSX2's bios folder, with the files beside it, once PCSX2
        is installed and while it does not run (owner, 03-11-2026: the app takes care of it); PCSX2 is made to use it
        when it names no dump that is there (prepare_pcsx2, which follows in refresh)."""
        if not self.version or self.pcsx2_running():
            return
        try:
            copied = userdata.sync_bios(library.bios_home(self.user_home), self.bios_dir)
        except OSError as error:
            self.say(f"The BIOS was not taken from {private(library.bios_home(self.user_home))}: {error}", ok=False)
            return
        if copied:
            self.say(f"BIOS taken from {private(library.bios_home(self.user_home))} into PCSX2: {', '.join(copied)}.")

    def _show_state(self) -> None:
        pinned = emulator.VERSION
        # The state alone in the line (owner, 07-11-2026), the version and the advice in the tip and the log once.
        self.emulator_state.setText(INSTALLED if self.version else NOT_INSTALLED)
        if not self.version:
            self.emulator_box.set_value("—")
            tip = (f"Install downloads PCSX2 {pinned}, the nightly this version of the app was made with. "
                   "The app checks the file and sets PCSX2 up. It also says when a newer build is out.")
        elif self.version != pinned:
            self.emulator_box.set_value(self.version)
            tip = (f"PCSX2 {self.version} is in use. This version of the app installs {pinned}. Install puts that "
                   "build back in use.")
            if not self._pin_noted:
                self.note(tip)
                self._pin_noted = True
        elif self.replaced:
            self.emulator_box.set_value("other")
            tip = ("PCSX2 updated itself in its own window to a build this version of the app does not install. "
                   f"Install puts back {pinned}.")
        else:
            self.emulator_box.set_value(pinned)
            tip = f"PCSX2 {pinned}, the nightly this version of the app was made with"
        if self.newer is not None:              # in the tip and the log, so the line stays the state (owner)
            tip += (f"\nPCSX2 {self.newer.version} is out ({self.newer.published}). A later version of this app "
                    f"brings it. What is new is at {self.newer.url}")
        self.emulator_state.setToolTip(tip)
        self.version_state.setText(escape(self.version) if self.version else "—")   # whole: the pill shortens it
        self.version_state.setToolTip(tip)

        page = style.link(self, userdata.BIOS_HELP_URL, "PCSX2's BIOS page")
        chosen = pcsx2_settings.chosen_bios(self.pcsx2_home)
        if self.bios:
            used = chosen if chosen in {p.name for p in self.bios} else self.bios[0].name
            others = [p.name for p in self.bios if p.name != used]
            # The dump's name alone (owner, 18-11-2026); the others there are in the tip
            self.bios_state.setText(f"<b>{escape(used)}</b>")
        else:
            others = []
            self.bios_state.setText("Not installed.")
        # What the BIOS is for and where it goes: the info symbol (owner, 12-11-2026)
        self.bios_info.set_text("PCSX2 needs the PS2's BIOS to start any game. Dump it from your own console. "
                                f"{page} says how. Then put the .bin and the files beside it in "
                                f"{escape(private(library.bios_home(self.user_home)))}. The app copies it into "
                                "PCSX2.")
        self.bios_state.setToolTip((f"PCSX2 uses this BIOS. The folder also holds {', '.join(others)}.\n"
                                    if others else "") + f"PCSX2's BIOS folder: {private(self.bios_dir)}")
        self.bios_state.setOpenExternalLinks(True)

        # The app's own folders (owner, 03-11-2026): the home folder's, and a removable drive's when it has one.
        where = ", ".join(f"<b>{escape(private(f))}</b>" for f in self.folders)
        self.folders_state.setText(where)
        self.folders_info.set_text(f"Put your games in {escape(private(self.user_home / library.GAMES_HOME))} as .ISO, "
                                   ".CHD, .CSO, .ZSO or .GZ files. Put your own BIOS in "
                                   f"{escape(private(library.bios_home(self.user_home)))}. The app also looks in the "
                                   "Games/PS2 folder of a USB drive or an SD card.")
        self.folders_state.setToolTip("\n".join(private(f) for f in self.folders))
        self.clean_pill.setVisible(self.shortcuts > 0)
        self._show_play_time()

        if not self.version:
            self.pill.set_status("Not installed", "warn", "Install PCSX2 first.")
        elif not self.bios:
            self.pill.set_status("No BIOS", "warn", "PCSX2 needs the PS2's BIOS to start a game.")
        elif not self.games:
            self.pill.set_status("No games", "neutral", "Put your games in Games/PS2.")
        else:
            self.pill.set_status("Ready", "ok", "PCSX2 and a BIOS are installed and games were found.")
        # For the portal's notice: the release is pinned (a newer one comes with a new version of the app), so the
        # app has no update of its own to announce; a notice from before is cleared.
        upstream.publish("pcsx2", [])

    def _show_play_time(self) -> None:
        """The time spent in all games together, as PCSX2 counts it (its playtime.dat); per game in the tip."""
        times = userdata.play_times(self.pcsx2_home)
        total = sum(seconds for seconds, _ in times.values())
        if not total:
            self.time_box.set_value("—", "PCSX2 counts the time spent in each game. It has none yet.")
            return
        titles = {g.serial: g.title for g in self.games if g.serial}
        lines = [f"{titles.get(serial, serial)}: {userdata.played(seconds)}, last played "
                 f"{time.strftime('%d-%m-%Y %H:%M', time.localtime(last))}"
                 for serial, (seconds, last) in sorted(times.items(), key=lambda t: -t[1][0]) if seconds]
        self.time_box.set_value(userdata.played(total), "The time spent in each game, as PCSX2 counts it:\n"
                                + "\n".join(lines))

    def _release_check_failed(self, _error: BaseException) -> None:
        """release_check's check raised (in the app's log): quiet, as when it finds nothing."""
        self._release_found(None)

    def _release_found(self, result: ReleaseInfo | None) -> None:
        self.newer = result
        if result is not None:
            self._show_state()
            self._update_buttons()
            self.note(f"PCSX2 {result.version} is out ({result.published}). A later version of this app brings it. "
                      f"What is new is at {result.url}")

    def chosen(self) -> Game | None:
        """The game whose row is selected."""
        rows = self.table.selectionModel().selectedRows()
        return self.games[rows[0].row()] if rows and rows[0].row() < len(self.games) else None

    def _fill_table(self) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.games))
        for row, game in enumerate(self.games):
            kind = KINDS.get(game.kind, game.kind)
            for column, text in ((GAME, game.title), (SERIAL, game.serial), (KIND, kind), (FILE, game.file.name)):
                self.table.setItem(row, column, QTableWidgetItem(text))
            self.table.item(row, FILE).setToolTip(private(game.file))      # no user name on the screen
            if game.kind != "iso":
                self.table.item(row, KIND).setToolTip("The app does not look into a compressed image. It "
                                                      "shows the file's name and no ID. PCSX2 plays it the same.")
            self.table.setCellWidget(row, SCREEN, self._screen_box(game))
        self.table.blockSignals(False)
        self._update_buttons()

    def _screen_box(self, game: Game) -> QComboBox:
        """How the game fills the screen: as it is, PCSX2's widescreen patch (when PCSX2 has one for it) or
        stretched; kept in the game's own settings in PCSX2."""
        box = QComboBox()
        if not game.crc:
            box.addItem(pcsx2_settings.SCREENS[pcsx2_settings.ORIGINAL], pcsx2_settings.ORIGINAL)
            box.setEnabled(False)
            box.setToolTip("The app does not look into a compressed image, so it does not know the game's settings "
                           "in PCSX2")
            return box
        current = pcsx2_settings.read_screen(pcsx2_settings.game_settings(self.pcsx2_home, game.serial, game.crc))
        widescreen = catalogue.has_widescreen(self.catalogue_dir, game.serial, game.crc)
        for key, text in pcsx2_settings.SCREENS.items():
            if key != pcsx2_settings.WIDESCREEN or widescreen or current == key:
                box.addItem(text, key)
        box.setCurrentIndex(max(box.findData(current), 0))
        box.setToolTip("Original: the PS2's picture, with borders on a wide screen. "
                       + ("Widescreen: PCSX2's widescreen patch for this game. " if widescreen else
                          "PCSX2 has no widescreen patch for this game. ")
                       + "Fill screen: the picture stretched to fill the screen.")
        box.currentIndexChanged.connect(lambda _index, g=game, b=box: self.set_screen(g, b.currentData()))
        return box

    def _update_buttons(self) -> None:
        idle = not self.worker.running
        installed_ = bool(self.version)
        self.refresh_pill.setEnabled(idle)
        self.install_pill.setEnabled(idle and (self.version != emulator.VERSION or self.replaced))
        self.emulator_box.setEnabled(idle)
        self.remove_pill.setEnabled(idle and installed_)
        self.bios_remove_pill.setEnabled(idle and bool(self.bios))
        self.clean_pill.setEnabled(idle)
        self.pcsx2_button.setEnabled(idle and bool(self.version))
        self.remove_game_pill.setEnabled(idle and self.chosen() is not None)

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
        if not emulator.unchanged(self.home) and (why := self.tar_ready()):
            self.say(f"PCSX2 was not installed. {why}", ok=False)
            return
        if not emulator.unchanged(self.home) and not self._ask(
                "Install", f"Download PCSX2 {emulator.VERSION} from GitHub (about {emulator.SIZE_MB} MB)?\n\nThe app "
                f"checks the file against the SHA-256 it holds for this build.\n"
                f"Then it installs PCSX2 in {private(self.home)}."):
            return
        home, fetch, unpack = self.home, self.fetch, self.unpack

        def job() -> tuple[bool, str]:
            try:
                return True, emulator.install(home, fetch, unpack=unpack)
            except (emulator.EmulatorError, OSError) as error:
                return False, f"PCSX2 was not installed: {error}"
        self._start(f"Downloading PCSX2 {emulator.VERSION}…", job)

    def on_versions_menu(self) -> None:
        """The version pill's menu: the builds installed, then Manage versions…."""
        fill_menu(self.versions_menu, self.home, emulator.MEMBER, emulator.VERSION, self.use_build,
                  self.on_versions)
        self.versions_menu.popup(self.emulator_box.mapToGlobal(self.emulator_box.rect().bottomLeft()))

    def use_build(self, folder: str) -> None:
        try:
            builds.use(self.home, folder, emulator.MEMBER)
        except (builds.BuildError, OSError) as error:
            self.say(f"PCSX2 {folder} was not put in use: {error}", ok=False)
            return
        self.refresh()
        self.say(f"PCSX2 {folder} is in use." + ("" if folder == emulator.VERSION else
                                                   f" This version of the app installs {emulator.VERSION}."), kind=applog.CHANGE)

    def on_versions(self) -> None:
        """The version manager (core's BuildsDialog): every build installed and every build on GitHub."""
        home, fetch, unpack = self.home, self.fetch, self.unpack
        dialog = BuildsDialog("PCSX2", home, emulator.MEMBER, emulator.tested(), emulator.available,
                              lambda build: emulator.install_build(home, build, fetch, unpack=unpack), self,
                              pill=style.action_pill, running=self.pcsx2_running, custom=emulator.CUSTOM,
                              custom_filter=emulator.CUSTOM_FILTER,
                              add_custom=lambda folder, path, member: builds.add_custom(folder, path, member,
                                                                                        unpack=unpack))
        dialog.changed.connect(self.refresh)
        style.apply(dialog)
        dialog.exec()
        self.refresh()

    def on_remove(self) -> None:
        if self.pcsx2_running():                     # Windows keeps the files of a program that runs
            self.say("PCSX2 is running. Close it first, then remove it.", ok=False)
            return
        text = ("Remove every installed build of PCSX2?\n\nIts own folder, with the BIOS, your memory cards, "
                "saves and settings, stays.")
        if self.in_steam:
            text += "\nThe old shortcuts in Steam do not start a game until you install PCSX2 again."
        if self._ask("Remove", text):
            emulator.remove(self.home)
            self.refresh()
            self.say("PCSX2 was removed.")

    def on_remove_bios(self) -> None:
        names = [p.name for p in self.bios]
        if not names:
            return
        name, ok = QInputDialog.getItem(self, window_title("Remove a BIOS"), "Take out of PCSX2's BIOS folder:",
                                        names, 0, False)
        if ok and name and self._ask("Remove a BIOS", f"Remove {name} from PCSX2's BIOS folder and from "
                                                      f"{private(library.bios_home(self.user_home))}, with the files "
                                                      "beside it under the same name?"):
            self.remove_bios(self.bios_dir / name)

    def remove_bios(self, dump: Path) -> None:
        """Takes the dump out of PCSX2's bios folder with its files; PCSX2 then uses another one, when there is."""
        if self.pcsx2_running():
            self.say(RUNNING, ok=False)
            return
        try:
            removed = userdata.remove_bios(dump)
            own = library.bios_home(self.user_home) / dump.name       # else the app would copy it in again
            if own.is_file():
                userdata.remove_bios(own)
        except OSError as error:
            self.say(f"{dump.name} was not removed: {error}", ok=False)
            return
        self.refresh()
        others = [p.name for p in self.bios]
        uses = f"PCSX2 uses {others[0]} now." if others else "PCSX2 has no BIOS now."
        self.say(f"{', '.join(removed) or dump.name} removed from PCSX2's BIOS folder. {uses}")

    def set_screen(self, game: Game, screen: str) -> None:
        if self.pcsx2_running():
            self.say(RUNNING, ok=False)
            self._fill_table()
            return
        try:
            pcsx2_settings.write_screen(pcsx2_settings.game_settings(self.pcsx2_home, game.serial, game.crc), screen)
        except OSError as error:
            self.say(f"{game.title}'s screen was not changed: {error}", ok=False)
            return
        self.say(f"{game.title}: {pcsx2_settings.SCREENS[screen].lower()}.", kind=applog.CHANGE)

    def on_remove_game(self) -> None:
        """Games Uninstall (Remove game… until 20-11-2026; owner, 03-11-2026, from the Windows Portable Suite's
        managers: before deleting anything, let the user decide what to keep): a window lists what of the chosen game
        would go, a row each with its size, every row ticked; unticking keeps it, Delete marked deletes the rows still ticked (read-only files too) off
        the window's thread, its Steam shortcut through Steam, and Cancel deletes nothing. The memory cards stay."""
        game = self.chosen()
        if game is None:
            return
        if self.pcsx2_running():
            self.say(RUNNING_REMOVE, ok=False)
            return
        items, why = library.removal_items(game, str(game.file) in self.in_steam)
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
        in the app's play mode (core's processes.start).
        Off the window's thread, the line says the game runs once PCSX2 does."""
        game = self.chosen()
        if game is None:
            self.say("Choose a game under Your games first. Start game starts the chosen one.", ok=False)
            return
        if self.worker.running:
            self.say("The app is still busy. Wait until it finishes, then start the game.", ok=False)
            return
        if not self.version:
            self.say("Install PCSX2 first. Start game starts the game in it.", ok=False)
            return
        if self.pcsx2_running():
            self.say(RUNNING_START, ok=False)
            return
        command = shortcuts.command(game)
        start, started, title = self.game_start, self.pcsx2_running, game.title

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
        busy = self.worker.running or self.memcard_page.worker.running
        if busy and not self._ask("Close", "A download, a change to Steam or a change to a memory card is still "
                                           "running. Close anyway?"):
            event.ignore()
            return
        self.worker.stop()
        self.release_check.stop()
        self.memcard_page.stop()
        self.controller_timer.stop()
        self.pads.close()
        self.settings.set_window_state("geometry", self.saveGeometry())
        self.settings.sync()
        super().closeEvent(event)
