# SPDX-License-Identifier: GPL-3.0-or-later
"""The main window, built as BC-250 PCSX2 Manager's (owner, 24-10-2026: the manager that works is the pattern for the
others). The owner's order of 20-11-2026, BC-250 shadPS4 Manager's: the header with RPCS3's pills (its version, Install,
Uninstall) and Refresh; the row under it with the games' Install and Uninstall, RPCN's Account and Play time; two
columns, the state of each (RPCS3, the firmware, the disc games, the PKG games, RPCN) and the installed version beside
them; then the tabs: the games found, each with how it fills the screen; the saves on its hard disk (Memory cards,
saves_page.py); and the app's log, with Clear logs beside it. Downloading RPCS3, asking GitHub for a newer one and
changing Steam's files run off the GUI thread; nothing here needs an administrator. The look is the managers' black
design with the amber (core's gaming.py, through style.py).

Nothing goes into Steam any more: Win Game Loader starts the games (owner, 26-12-2026). Steam Clean up, a fifth pill at
the end of the second row, takes out the shortcuts that earlier versions made, and is there only while Steam has some.

Start game, the tab beside Your games, starts the chosen game directly, in the app's play mode (owner, 29-11-2026).
While RPCS3 is installed and not running, the window keeps what the app owns in RPCS3's files (userdata.py): its welcome
dialog and update check off, player 1 on the first controller. RPCS3's own window is opened only for RPCS3's settings
(RPCS3 settings, under the games). The packages RPCS3 installs without its window (--headless --installpkg, one run per
file, the window's job meanwhile; owner, 24-10-2026), and the firmware too (--headless --installfw; owner, 11-11-2026:
RPCS3's window and its Success! box came up when the firmware was dropped in its folder); the result is read from
RPCS3's log. Every RPCS3 the window starts gets the app's RPCS3 folder (emulator.environment). What the window says it
also writes to the app's log (core's applog), shown in the View logs tab."""

from __future__ import annotations

import logging
import os
import subprocess
import time
from html import escape
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QBrush, QCloseEvent, QColor
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QFileDialog, QGridLayout, QHBoxLayout,
                             QHeaderView, QLabel, QMainWindow, QPushButton,
                             QSizePolicy, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from bc250_core import SUITE_MANUAL_URL, applog, steam, window_title
from bc250_core import __version__ as CORE_VERSION
from bc250_core import keep, processes, rpcs3_folder
from bc250_core import builds, recorder
from bc250_core import symbols
from bc250_core.action_tab import ActionTab
from bc250_core.builds_dialog import BuildsDialog, fill_menu
from bc250_core.full import popups
from bc250_core.full.popups import MessageBox
from bc250_core.keep_dialog import KeepDialog
from bc250_core.log_page import LogPage
from bc250_core.platform import notify, outside_bundle, private
from bc250_core.ps3_games import Game, installed, scan
from bc250_core.settings import SettingsStore
from bc250_core.updates import ReleaseInfo, UpdateChecker, failure_text
from bc250_core.widgets import AppHeader, MetricBox, WrappedLabel

from . import (APP_ID, APP_NAME, INFO, LOGO_PATH, __version__, controllers, emulator, library, rpcn, shortcuts,
               style, userdata)
from .rpcn_dialog import RpcnDialog
from .saves_page import SavesPage
from .style import InfoButton

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)     # a background command shows no console window

MANUAL_URL = f"{SUITE_MANUAL_URL}apps/rpcs3/"
CLEAN_TIP = ("Take the shortcuts that this app made out of Steam. Your games stay. If Steam runs, it closes for the "
             "change and starts again")
START_TIP = "Start the game you chose under Your games. It starts directly, without Steam"
START_WAIT = 30                         # seconds Start game waits for RPCS3 to run
EXIT_TIP = "End RPCS3 at once, with no question. A game that is running ends without saving"
RPCN_WATCH_MS = 5000
CLEAR_TIP = "Empty the log that View logs shows, and remove the older files beside it"
NO_SFB = "PS3_DISC.SFB is missing or damaged in this disc game's folder. RPCS3 does not start the game without"
RUNNING = "RPCS3 is running. Close it first, because it writes its own settings over the change when it closes."
RUNNING_INSTALL = "RPCS3 is running. Close it first. The app installs packages only while RPCS3 is closed."
GAME, SERIAL, VERSION, FOLDER, SCREEN = range(5)     # the table's columns (the screen last; owner)
WIDTH = 900                             # the window opens this wide, and is never narrower (owner, 18-11-2026)
HEIGHT = 606                            # the window opens this high (owner, 18-11-2026); it was 800
GAMES, START, SAVES, LOG = range(4)     # the tabs
# The emulator's line: the state alone, the same words in every manager (owner, 07-11-2026); the version and the
# advice are in its tip.
NOT_INSTALLED = "Not installed. Install it with the Install button."
INSTALLED = "Installed. Uninstall with the Uninstall button."
VERSIONS_TIP = "Put another installed RPCS3 build in use, or download one in the version manager"


def _packages_in(hdd0_game: Path) -> tuple[set[str], set[str]]:
    """(the installed games, the licenses) in RPCS3's folder: compared before and after an install."""
    return ({str(g.eboot) for g in installed(hdd0_game)},
            {p.name for p in userdata.licenses(hdd0_game.parent)})


def install_message(report: userdata.InstallReport, new_games: int, new_licenses: int, folder: str,
                    log_path: Path) -> tuple[bool, str]:
    """What to say after an install, from RPCS3's log (the titles) and what came into RPCS3's folders (the counts,
    when the log says nothing of them)."""
    def named(items: list[tuple[str, str]]) -> str:
        return ", ".join(f"{title} ({serial})" if serial else title for title, serial in items)
    parts = []
    if report.installed:
        parts.append(f"{len(report.installed)} game(s) installed in RPCS3: {named(report.installed)}")
    elif new_games:
        parts.append(f"{new_games} game(s) installed in RPCS3")
    copied = len(report.copied) or new_licenses
    if copied:
        parts.append(f"{copied} license(s) copied into RPCS3")
    if report.failed:
        parts.append(f"{len(report.failed)} package(s) RPCS3 could not install: {named(report.failed)}")
    if report.invalid:
        parts.append(f"{report.invalid} file(s) that are no PS3 package")
    if report.not_copied:
        parts.append(f"{len(report.not_copied)} license(s) RPCS3 could not copy: " + ", ".join(report.not_copied))
    if not parts:
        return False, f"RPCS3 installed nothing from {folder}. RPCS3's log: {log_path}"
    text = "; ".join(parts) + "."
    if report.problems:
        return False, f"{text} RPCS3's log: {log_path}"
    return True, text


RUNNING_REMOVE = "RPCS3 is running. Close it first, then remove the game."
RUNNING_START = "RPCS3 is running. Close it first, then start the game."
UNINSTALL_GAME_TIP = ("Delete the game chosen under Your games from the disk. A window first lists what would go. "
                      "Uncheck what you want to keep. Nothing is deleted before you confirm")


def _several(count: int) -> str:
    return "1 shortcut" if count == 1 else f"{count} shortcuts"


def run_headless(command: list[str]) -> None:
    """RPCS3 without its window, run to its end, with the app's RPCS3 folder (emulator.environment). It is started
    outside what the app set up for itself (core's outside_bundle) and waited for after: a Steam the window starts
    meanwhile does not wait for it. OSError when it cannot start."""
    with outside_bundle():
        process = subprocess.Popen(command, env={**os.environ, **emulator.environment()}, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
    process.wait()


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


def _version_key(version: str) -> tuple[int, ...]:
    """A firmware version for comparing ("4.92" < "4.93"); the parts that are no number count as 0."""
    return tuple(int(part) if part.isdigit() else 0 for part in version.split("."))


class RpcsSettings(SettingsStore):
    DEFAULTS: dict = {"pads_for": [],           # the controllers (SDL's names) the pad file was written for
                      "firmware_given": ""}     # the PUP in Games/PS3/Firmware given to RPCS3 last (library.file_key)


class MainWindow(QMainWindow):
    CONTROLLER_POLL = 3000                  # ms: how often the window looks for a controller
    # The desktop notification when the window opens without a controller (owner, 28-11-2026); another in the tests.
    notify_desktop = staticmethod(notify)

    def __init__(self, home: Path | None = None, rpcs3_home: Path | None = None, steam_dir: Path | None = None,
                 fetch: emulator.Download = emulator.download, unpack: builds.Unpack = builds.tar_unpack,
                 steam_closed=steam.with_steam_closed, steam_running=steam.steam_running,
                 newer_release=emulator.newer_release, rpcn_connect: rpcn.Connect = rpcn._connect,
                 log_path: Path | None = None, pads: controllers.Reader | None = None,
                 rpcs3_running=userdata.rpcs3_running, rpcs3_end=userdata.rpcs3_end,
                 rpcs3_log: Path | None = None,
                 user_home: Path | None = None, drives: Callable[[], list[Path]] = library.removable_drives,
                 game_start=processes.start,
                 headless: Callable[[list[str]], None] = run_headless,
                 tar_ready: Callable[[], str] = lambda: builds.tar_ready(seven_zip=True),
                 runtime_missing: Callable[[], list[str]] = emulator.runtime_missing):
        """*home*: where the app installs RPCS3; *rpcs3_home*: RPCS3's own folder; *steam_dir*: Steam's folder
        (None: looked up); *fetch*: the download and *unpack*: how its archive is unpacked; *steam_closed* and
        *steam_running*: closing Steam for a change and asking whether it runs; *newer_release*: asks GitHub for a
        newer RPCS3; *log_path*: the app's log file, as the View logs tab shows it (__main__ set it up); *pads*: the
        controller reader behind the controller state and RPCS3's pad file; *rpcs3_running*: whether RPCS3 runs (its
        files are not written then); *rpcs3_log*: RPCS3's own log, read for what a headless install did; *user_home*:
        the home folder with the app's own game folder, Games/PS3 (library.fixed); *drives*: the removable drives
        looked at for one. *game_start*:
        starts a command directly (the play mode and its arguments, Start game, and RPCS3 settings);
        *headless*: runs RPCS3 without its window to its end (the firmware and the packages); *tar_ready*: why
        Windows' tar cannot unpack RPCS3's archive ("" when it can); *runtime_missing*: the Visual C++ runtime's files
        RPCS3 needs that are missing."""
        super().__init__()
        self.setMinimumWidth(WIDTH)                     # never narrower (owner, 18-11-2026)
        self.resize(WIDTH, HEIGHT)
        popups.fit_screen()                             # the hover text, the menus and the questions, read from the couch
        self.home = home or emulator.emulator_home()
        self.rpcs3_home = rpcs3_home or userdata.rpcs3_home()
        self.steam_dir = steam_dir if steam_dir is not None else steam.find_steam()
        self.fetch = fetch
        self.unpack = unpack
        self.user_home = user_home or Path.home()
        self.drives = drives
        self.steam_closed = steam_closed
        self.steam_running = steam_running
        self.log_path = log_path or applog.log_file(APP_ID)
        self.rpcs3_running = rpcs3_running
        self.rpcs3_end = rpcs3_end
        self.game_start = game_start
        self.headless = headless
        self.tar_ready = tar_ready
        self.runtime_missing = runtime_missing
        self._runtime_said = False                      # the missing runtime: said once
        self.rpcs3_log = rpcs3_log or userdata.rpcs3_log()
        self._pin_noted = False                         # another build installed than the app brings: logged once
        self.pads = pads or controllers.Reader()        # SDL's list of controllers, for the controller state
        self.controllers: list[str] | None | bool = False   # the controllers last seen; False before the first look
        self.log = applog.logger(APP_ID)
        self._newer_release = newer_release
        self.newer: ReleaseInfo | None = None           # RPCS3's newest landmark, when newer than the pinned one
        self.rpcn_connect = rpcn_connect                # opens a connection to an RPCN server (tests pass fakes)
        self.rpcn_account = rpcn.Account()
        self._rpcs3_was_running = False
        self.rpcn_check = UpdateChecker(self)           # whether the RPCN server answers, off the GUI thread
        self.rpcn_check.finished.connect(self._rpcn_checked)
        self.rpcn_check.failed.connect(self._rpcn_check_failed)
        self.rpcn_watch = QTimer(self)                  # while RPCS3 runs: its log says whether it signed in
        self.rpcn_watch.setInterval(RPCN_WATCH_MS)
        self.rpcn_watch.timeout.connect(self._watch_rpcn)
        self.release_check = UpdateChecker(self)        # apart from the worker: it runs while the window opens
        self.release_check.finished.connect(self._release_found)
        self.release_check.failed.connect(self._release_check_failed)
        self.settings = RpcsSettings(INFO, self)
        self.worker = UpdateChecker(self)            # one job at a time off the GUI thread: a download, an
        #                                              install of packages or Steam
        self.worker.finished.connect(self._job_done)
        self.worker.failed.connect(self._worker_failed)
        self.games: list[Game] = []
        self.in_steam: set[str] = set()                 # the games Steam has a shortcut of this app for, by EBOOT.BIN
        self.shortcuts = self._shortcuts_said = 0       # how many shortcuts of this app Steam has, and as last said
        self.version = ""
        self.replaced = False                       # RPCS3 updated itself to a build the app does not install
        self.firmware = ""
        self.folders: list[Path] = []

        header = AppHeader(APP_NAME)                # the version is behind the info symbol
        # The states at the right end of the title row as round symbols (owner, 06-12-2026), green while all is well and
        # orange otherwise; each gives its state in its tooltip. The info symbol comes after them.
        self.pill = style.state_symbol("RPCS3", symbols.install)          # installed and ready
        header.add_action(self.pill)
        self.controller = style.state_symbol("Controller", symbols.gamepad)    # whether a controller is connected
        header.add_action(self.controller)
        self.rpcn_pill = style.state_symbol("RPCN", symbols.globe)     # RPCN Online, Offline or Off (owner, 18-11-2026)
        header.add_action(self.rpcn_pill)
        self.controller_timer = QTimer(self)
        self.controller_timer.setInterval(self.CONTROLLER_POLL)
        self.controller_timer.timeout.connect(self.show_controller)
        self.controller_timer.timeout.connect(self.show_exit)
        self.controller_timer.start()
        self.refresh_pill = style.action_pill("Refresh", "Click to refresh", "Read the state again and look for games")
        self.refresh_pill.clicked.connect(self.refresh)
        # The version is a pill (owner, 20-11-2026, as shadPS4's own launcher): its menu puts another installed
        # build in use, or opens the version manager (core's builds_dialog).
        self.emulator_box = style.action_pill("—", "RPCS3 version", VERSIONS_TIP)
        self.versions_menu = popups.Menu(self, symbols=False, keep=True)
        self.emulator_box.clicked.connect(self.on_versions_menu)
        # The info symbol (owner, 06-12-2026): the app's version, the release notes and the wiki, which were a
        # line under the pills (owner, 18-11-2026: the two links alone; what the app is for is in the wiki).
        self.about = style.about_symbol(APP_NAME, __version__,
                                        style.popup_link(emulator.RELEASE_PAGE, "RPCS3's release notes") + " · "
                                        + style.popup_link(MANUAL_URL, "Wiki"))
        header.add_action(self.about)

        # What there is to do, as pills the size of the header's, spread over the window's width (owner,
        # 24-10-2026): what it is for in large type (RPCS3, Games), what the pill does under it (Install, Uninstall).
        # The disc games and the firmware are put in the app's own folder, Games/PS3 (owner, 03-11-2026: fixed
        # folders, no folder choosing); the packages are still chosen from a folder.
        self.install_pill = style.action_pill("RPCS3", "Install", f"Download RPCS3 {emulator.VERSION} from GitHub "
                                                                  f"(about {emulator.SIZE_MB} MB) and check it")
        self.install_pill.clicked.connect(self.on_install)
        self.remove_pill = style.action_pill("RPCS3", "Uninstall", "Remove every installed build of RPCS3. Its own "
                                                                   "folder with the firmware, saves, settings and "
                                                                   "installed games stays")
        self.remove_pill.clicked.connect(self.on_remove)
        self.package_pill = style.action_pill("Games", "Install", "Choose the folder with your .pkg files and "
                                                                  "the .rap license of a PSN game. RPCS3 installs "
                                                                  "them without opening its window")
        self.package_pill.clicked.connect(self.on_install_packages)
        # RPCN Account (owner, 18-11-2026: RPCS3 has RPCN as shadPS4 has shadNet)
        self.account_pill = style.action_pill("RPCN", "Account", "Your RPCN account: create one, try it, and "
                                                                "have RPCS3 sign in with it")
        self.account_pill.clicked.connect(self.on_rpcn)
        # Games Uninstall (owner, 20-11-2026): a pill in place of the Remove game… button under the table
        self.remove_game_pill = style.action_pill("Games", "Uninstall", UNINSTALL_GAME_TIP)
        self.remove_game_pill.clicked.connect(self.on_remove_game)
        # Play time (owner, 18-11-2026): all games together, as RPCS3 counts it
        self.time_box = MetricBox("Play time", style.ACCENT)
        # Steam Clean up (owner, 26-12-2026): there only while Steam has shortcuts that this app made
        self.clean_pill = style.action_pill("Steam", "Clean up", CLEAN_TIP)
        self.clean_pill.clicked.connect(self.on_clean_steam)
        # The owner's order (20-11-2026), as BC-250 shadPS4 Manager's. The header: RPCS3's version, Install and
        # Uninstall, then Refresh. The row under it: the games' Install and Uninstall, RPCN's Account and Play
        # time, and Steam's Clean up while it is there (the Your games box went: the table lists them).
        # Each row's pills share the width in equal parts.
        self.header_pills = [self.emulator_box, self.install_pill, self.remove_pill, self.refresh_pill]
        for box in self.header_pills:
            box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            header.add_second(box, 1)
        self.actions = [self.package_pill, self.remove_game_pill, self.account_pill, self.clean_pill]    # those that act
        self.second_row = [self.package_pill, self.remove_game_pill, self.account_pill, self.time_box,
                           self.clean_pill]
        actions = QHBoxLayout()
        actions.setSpacing(8)
        for pill in self.second_row:                    # each a quarter of the width, or a fifth with Clean up
            pill.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            actions.addWidget(pill, 1)

        grid = QGridLayout()        # the state of each: RPCS3, the firmware, the disc games, the PKG games (owner)
        grid.setColumnStretch(1, 1)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(6)
        self.emulator_state, self.firmware_state, self.disc_state, self.pkg_state, self.rpcn_state = (
            self._state_label() for _ in range(5))
        self.disc_state.setOpenExternalLinks(False)     # a folder's name is a link that takes it out
        # The firmware's state and the game folders by name, what to do behind the info symbol (owner, 11-11-2026).
        self.firmware_info = InfoButton("", "About the firmware")
        self.disc_info = InfoButton("", "About the game folders")
        infos = {id(self.firmware_state): self.firmware_info, id(self.disc_state): self.disc_info}
        for row, (name, state) in enumerate((("RPCS3", self.emulator_state), ("Firmware", self.firmware_state),
                                             ("Disc games", self.disc_state), ("PKG games", self.pkg_state),
                                             ("RPCN", self.rpcn_state))):
            grid.addWidget(self._name_label(name), row, 0)
            info = infos.get(id(state))
            grid.addWidget(_with_info(state, info) if info else state, row, 1)
        # A second column beside the states (owner, 20-11-2026): the RPCS3 version installed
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
        self.table.setHorizontalHeaderLabels(["Game title", "ID", "Version", "Folder", "Screen setting"])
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

        # Exit RPCS3 (owner, 22-11-2026): the first button of the row, on while RPCS3 runs; a click ends it at once
        self.exit_button = QPushButton("Exit RPCS3")
        self.exit_button.setToolTip(EXIT_TIP)
        self.exit_button.clicked.connect(self.on_exit_rpcs3)
        self.show_exit()
        self.rpcs3_button = QPushButton("RPCS3 settings")
        self.rpcs3_button.setToolTip("Open RPCS3's own window for its settings, the controllers (Pads) and game "
                                     "updates (File > Install Packages)")
        self.rpcs3_button.clicked.connect(self.on_open_rpcs3)
        buttons = QHBoxLayout()
        # What Start game and Screen setting do, behind an info symbol (owner, 18-11-2026, in place of a line of text)
        self.games_info = InfoButton("Start game starts the chosen game directly. Win Game Loader starts your games too. "
                                     "Screen setting sets how a game fills the screen.", "About the games")
        buttons.addWidget(self.games_info)
        buttons.addStretch(1)
        buttons.addWidget(self.exit_button)
        buttons.addWidget(self.rpcs3_button)
        games_page = QWidget()
        games = QVBoxLayout(games_page)
        games.setContentsMargins(0, 8, 0, 0)
        games.addWidget(self.table, 1)
        games.addLayout(buttons)

        # View logs (owner, 26-11-2026): the app's own log or what RPCS3 printed, chosen above it (core's
        # log_page)
        self.log_page = LogPage(APP_NAME, "RPCS3", self.log_path,
                                "Everything the app said and did, newest last. Each game started is here too.")
        self.output = self.log_page.output
        self.tabs = QTabWidget()
        # The five tabs share the whole width, the last one up to the window's margin (owner, 18-11-2026)
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setExpanding(True)
        self.tabs.tabBar().setDrawBase(False)           # no line over the tabs, which that mode draws
        self.tabs.addTab(games_page, "Your games")
        # Start game (owner, 12-11-2026): a tab that is a button, beside Your games, where the game is chosen (owner,
        # 18-11-2026). It starts the game directly (owner, 29-11-2026, as BC-250 KytyPS5 Manager's).
        self.start_tab = ActionTab(self.tabs, "Start game", START_TIP, self.on_start_game)
        # Memory cards (owner, 18-11-2026): the saves on RPCS3's hard disk (saves_page.py)
        self.saves_page = SavesPage(lambda: getattr(self, "hdd0_game", self.rpcs3_home / "dev_hdd0" / "game").parent,
                                    self.rpcs3_running, self.log)
        self.tabs.addTab(self.saves_page, "Memory cards")
        # The log's tab is View logs (owner, 20-11-2026); the Settings tab went (owner, 29-11-2026)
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
        version = QLabel(f"{APP_NAME} {__version__} · core {CORE_VERSION} · RPCS3 {emulator.VERSION}")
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
        vfs = rpcs3_folder.read_map(self.rpcs3_home / rpcs3_folder.VFS)
        self.dev_flash = rpcs3_folder.drive(self.rpcs3_home, vfs, "/dev_flash/")
        self.hdd0_game = rpcs3_folder.drive(self.rpcs3_home, vfs, "/dev_hdd0/") / "game"
        self.firmware = rpcs3_folder.firmware_version(self.dev_flash)
        self.known = list(rpcs3_folder.known_games(self.rpcs3_home).values())
        self.folders = library.fixed(self.user_home, self.drives)
        self.games = scan(self.folders, self.hdd0_game, self.known)
        self.prepare_rpcs3()
        self.sync_firmware()
        try:
            self.in_steam = shortcuts.in_steam(self.steam_dir) if self.steam_dir else set()
            self.shortcuts = shortcuts.count(self.steam_dir) if self.steam_dir else 0
        except OSError:
            self.in_steam, self.shortcuts = set(), 0
        self._show_state()
        self._fill_table()
        self.saves_page.load()
        self.show_controller()
        if self.shortcuts and self.shortcuts != self._shortcuts_said:       # said once, and Clean up takes them out
            self.say(f"Steam still has {_several(self.shortcuts)} that this app made. Clean up takes "
                     f"{'it' if self.shortcuts == 1 else 'them'} out. Your games stay, and Win Game Loader starts them.")
        self._shortcuts_said = self.shortcuts
        # The Visual C++ runtime RPCS3's Windows build needs
        missing = self.runtime_missing() if self.version and not self._runtime_said else []
        if missing:
            self._runtime_said = True
            self.say(f"RPCS3 needs Microsoft's Visual C++ runtime, and {', '.join(missing)} is missing from Windows. "
                     f"Install it from {emulator.RUNTIME_PAGE}", ok=False)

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
                                       "it when the game starts. Share + Options together open RPCS3's menu in the "
                                       "game, with Exit Game in it. A controller can switch off or fall asleep during "
                                       "a game, from its idle timer or its battery. The RPCS3 build this "
                                       "app installs looks for it when it comes back. If the game still does not "
                                       "see it, quit the game and start it again.")
            self.prepare_pads()
        else:
            self.controller.set_status("No controller", "warn",
                                       "No controller is connected. Switch your controller on, or wake it, before you "
                                       "start a game. Without one, RPCS3 plays with the keyboard only.")
            if first:           # said on the desktop too (owner, 28-11-2026)
                self.notify_desktop(APP_NAME, "No controller connected",
                                    "Switch your controller on, or wake it, before you start a game.", LOGO_PATH, self)
                self.log.warning("No controller was connected when the window opened.")

    def prepare_rpcs3(self) -> bool:
        """RPCS3's files brought to what the app owns (its GUI settings; the pad file follows the controllers,
        prepare_pads), while RPCS3 is installed and does not run; what changed goes to the log. Whether RPCS3's
        files may be written now."""
        if not self.version or self.rpcs3_running():
            return False
        try:
            done = userdata.prepare_gui(self.rpcs3_home)
        except OSError as error:
            self.say(f"RPCS3's settings could not be written: {error}", ok=False)
            return False
        if done:
            self.say(f"RPCS3 set up: {', '.join(done)}.", kind=applog.CHANGE)
        if self.controllers:
            self.prepare_pads()
        return True

    def prepare_pads(self) -> None:
        """Player 1 (and 2) on the controllers connected, in RPCS3's pad file, while the app may write it (RPCS3
        installed and not running, the file not RPCS3's own): the controllers as SDL names them (controllers.py),
        written once per change of the controllers connected."""
        if not self.controllers or not self.version or self.rpcs3_running():
            return
        if not userdata.pads_ours(self.rpcs3_home):
            return
        if (self.settings.get("pads_for") == self.controllers
                and userdata.pad_device(self.rpcs3_home)):           # written for these already
            return
        devices = userdata.pad_devices(list(self.controllers))
        if not devices:
            return
        try:
            written = userdata.write_pads(self.rpcs3_home, devices)
        except OSError as error:
            self.say(f"RPCS3's pad settings could not be written: {error}", ok=False)
            return
        self.settings.set("pads_for", list(self.controllers))
        if written:
            players = "; ".join(f"player {n} on {device}" for n, device in enumerate(devices, 1))
            self.say(f"RPCS3 set up: {players}.", kind=applog.CHANGE)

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

    def _show_state(self) -> None:
        pinned = emulator.VERSION
        # The state alone in the line (owner, 07-11-2026), the version and the advice in the tip and the log once.
        self.emulator_state.setText(INSTALLED if self.version else NOT_INSTALLED)
        if not self.version:
            self.emulator_box.set_value("—")
            tip = (f"Install downloads RPCS3 {pinned}, the build this version of the app installs. The app checks "
                   "the file before it installs it. The app also says when a newer RPCS3 is out.")
        elif self.version != pinned:
            self.emulator_box.set_value(self.version.split("-")[0])     # the landmark: the box is not wide enough
            tip = (f"RPCS3 {self.version} is in use. This version of the app installs {pinned}. Install puts that "
                   "build back in use.")
            if not self._pin_noted:
                self.note(tip)
                self._pin_noted = True
        elif self.replaced:
            self.emulator_box.set_value("other")
            tip = ("RPCS3 updated itself in its own window to a build this version of the app does not install. "
                   f"Install puts back {pinned}.")
        else:
            self.emulator_box.set_value(emulator.LANDMARK)
            tip = f"RPCS3 {pinned}, the build this version of the app installs"
        if self.newer is not None:              # in the tip and the log, so the line stays the state (owner)
            tip += (f"\nRPCS3 {self.newer.version} is out ({self.newer.published}). A later version of this app "
                    f"brings it. What is new is at {self.newer.url}")
        self.emulator_state.setToolTip(tip)
        self.version_state.setText(escape(self.version) if self.version else "—")   # whole: the pill shortens it
        self.version_state.setToolTip(tip)
        self.emulator_state.setOpenExternalLinks(True)

        page = style.link(self, userdata.FIRMWARE_PAGE, "PlayStation's firmware page")
        # The version alone (owner, 18-11-2026), as BC-250 PCSX2 Manager's BIOS line is the dump's name alone
        self.firmware_state.setText(f"<b>{escape(self.firmware)}</b>" if self.firmware else "Uninstalled.")
        self.firmware_info.set_text(f"Download PS3UPDAT.PUP from {page} and put it in "
                                    f"<b>{escape(private(library.firmware_home(self.user_home)))}</b>. The app "
                                    "installs it. RPCS3 needs the PS3's firmware to start any game.")
        self.firmware_state.setToolTip(f"PS3 firmware {self.firmware or 'none'} in RPCS3's firmware folder: "
                                       f"{private(self.dev_flash)}")

        discs = [g for g in self.games if g.disc]
        pkgs = [g for g in self.games if not g.disc]
        # The app's own folders (owner, 03-11-2026): the home folder's, and a removable drive's when it has one.
        where = ", ".join(f"<b>{escape(private(f))}</b>" for f in self.folders)
        self.disc_state.setText(where)
        self.disc_state.setToolTip("\n".join(private(f) for f in self.folders) + f"\n{len(discs)} disc game(s) found.")
        self.disc_info.set_text(f"Put your games in {escape(private(self.user_home / library.GAMES_HOME))}, each in a "
                                "folder of its own with PS3_GAME and PS3_DISC.SFB. The app also looks in the "
                                "Games\\PS3 folder of a USB drive or an SD card.")
        # RPCS3's games folder by its path within RPCS3's own folder (dev_hdd0/game/; the whole path when it is
        # elsewhere) while a game is installed in it, "—" while none is (owner, 24-10-2026); the count and what
        # Install takes in the tip.
        if pkgs:
            self.pkg_state.setText(f"<b>{escape(self._games_folder_name())}</b>")
        else:
            self.pkg_state.setText("—")
        self.pkg_state.setToolTip(f"{len(pkgs)} game(s) installed in RPCS3's games folder: {private(self.hdd0_game)}\n"
                                  "Install takes the folder with your .pkg files. A PSN game also needs its .rap "
                                  "license beside them. RPCS3 installs them without opening its window.")
        self.clean_pill.setVisible(self.shortcuts > 0)
        self._show_play_time()
        self._show_rpcn()

        if not self.version:
            self.pill.set_status("Not installed", "warn", "Install RPCS3 first.")
        elif not self.firmware:
            self.pill.set_status("No firmware", "warn", "RPCS3 needs the PS3's firmware to start a game.")
        elif not self.games:
            self.pill.set_status("No games", "neutral", "Put your games in Games/PS3.")
        else:
            self.pill.set_status("Ready", "ok", "RPCS3 and its firmware are installed and games were found.")

    def _games_folder_name(self) -> str:
        try:
            return f"{self.hdd0_game.relative_to(self.rpcs3_home).as_posix()}/"
        except ValueError:                      # kept elsewhere (RPCS3's Virtual File System settings)
            return private(self.hdd0_game)

    def _show_play_time(self) -> None:
        """The time spent in all games together, as RPCS3 counts it (its persistent_settings.dat); per game in the
        tip."""
        times = userdata.play_times(self.rpcs3_home)
        total = sum(seconds for seconds, _ in times.values())
        if not total:
            self.time_box.set_value("—", "RPCS3 counts the time spent in each game. There is none yet.")
            return
        titles = {g.title_id: g.title for g in self.games if g.title_id}
        lines = [f"{titles.get(serial, serial)}: {userdata.played(seconds)}"
                 + (f", last played {time.strftime('%d-%m-%Y %H:%M', time.localtime(last))}" if last else "")
                 for serial, (seconds, last) in sorted(times.items(), key=lambda t: -t[1][0])]
        self.time_box.set_value(userdata.played(total), "The time spent in each game, as RPCS3 counts it:\n"
                                + "\n".join(lines))

    def _release_check_failed(self, _error: BaseException) -> None:
        """release_check's check raised (in the app's log): quiet, as when it finds nothing."""
        self._release_found(None)

    def _release_found(self, release: ReleaseInfo | None) -> None:
        self.newer = release
        if release is not None:
            self._show_state()
            self._update_buttons()
            self.note(f"RPCS3 {release.version} is out ({release.published}). A later version of this app brings "
                      f"it. What is new is at {release.url}")

    def chosen(self) -> Game | None:
        """The game whose row is selected."""
        rows = self.table.selectionModel().selectedRows()
        return self.games[rows[0].row()] if rows and rows[0].row() < len(self.games) else None

    def _fill_table(self) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.games))
        for row, game in enumerate(self.games):
            for column, text in ((GAME, game.title), (SERIAL, game.title_id), (VERSION, game.version),
                                 (FOLDER, game.folder.name or str(game.folder))):
                self.table.setItem(row, column, QTableWidgetItem(text))
            folder = self.table.item(row, FOLDER)           # the folder's name; the whole path as the tip
            folder.setToolTip(private(game.folder))      # no user name on the screen
            if not game.startable:
                folder.setForeground(QBrush(QColor(style.BAD)))
                folder.setToolTip(f"{NO_SFB} it.\n{private(game.folder)}")
            self.table.setCellWidget(row, SCREEN, self._screen_box(game))
        self.table.blockSignals(False)
        self._update_buttons()

    def _screen_box(self, game: Game) -> QComboBox:
        """How the game fills the screen: the PS3's picture for a wide screen, for a 4:3 one, or stretched to fill
        the window; kept in the game's own settings in RPCS3 (owner, 24-10-2026: as BC-250 PCSX2 Manager's)."""
        box = QComboBox()
        for key, text in userdata.SCREENS.items():
            box.addItem(text, key)
        if not game.title_id:
            box.setEnabled(False)
            box.setToolTip("Without an ID in its PARAM.SFO, the game has no settings of its own in RPCS3")
            return box
        current = userdata.read_screen(userdata.game_config(self.rpcs3_home, game.title_id))
        box.setCurrentIndex(max(box.findData(current), 0))
        box.setToolTip("16:9 is the PS3's picture for a wide screen, RPCS3's default. 4:3 is the picture for a 4:3 "
                       "screen, with borders on a wide one. Fill screen stretches the picture to fill the window.")
        box.currentIndexChanged.connect(lambda _index, g=game, b=box: self.set_screen(g, b.currentData()))
        return box

    def _update_buttons(self) -> None:
        idle = not self.worker.running
        installed_ = bool(self.version)
        self.refresh_pill.setEnabled(idle)
        self.install_pill.setEnabled(idle and (self.version != emulator.VERSION or self.replaced))
        self.emulator_box.setEnabled(idle)
        self.remove_pill.setEnabled(idle and installed_)
        self.package_pill.setEnabled(idle and installed_)
        self.rpcs3_button.setEnabled(idle and installed_)
        self.clean_pill.setEnabled(idle)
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
            self.say(f"RPCS3 was not installed. {why}", ok=False)
            return
        if not emulator.unchanged(self.home) and not self._ask(
                "Install", f"Download RPCS3 {emulator.VERSION} from GitHub (about {emulator.SIZE_MB} MB)?\n\nThe app "
                f"checks the file against the SHA-256 it holds for this build. Then it installs RPCS3 in "
                f"{private(self.home)}."):
            return
        home, fetch, unpack = self.home, self.fetch, self.unpack

        def job() -> tuple[bool, str]:
            try:
                return True, emulator.install(home, fetch, unpack=unpack)
            except (emulator.EmulatorError, OSError) as error:
                return False, f"RPCS3 was not installed: {error}"
        self._start(f"Downloading RPCS3 {emulator.VERSION}…", job)

    def on_versions_menu(self) -> None:
        """The version pill's menu: the builds installed, then Manage versions…."""
        fill_menu(self.versions_menu, self.home, emulator.MEMBER, emulator.VERSION, self.use_build,
                  self.on_versions)
        self.versions_menu.popup(self.emulator_box.mapToGlobal(self.emulator_box.rect().bottomLeft()))

    def use_build(self, folder: str) -> None:
        try:
            builds.use(self.home, folder, emulator.MEMBER)
        except (builds.BuildError, OSError) as error:
            self.say(f"RPCS3 {folder} was not put in use: {error}", ok=False)
            return
        self.refresh()
        self.say(f"RPCS3 {folder} is in use." + ("" if folder == emulator.VERSION else
                                                   f" This version of the app installs {emulator.VERSION}."), kind=applog.CHANGE)

    def on_versions(self) -> None:
        """The version manager (core's BuildsDialog): every build installed and every build on GitHub."""
        home, fetch, unpack = self.home, self.fetch, self.unpack
        dialog = BuildsDialog("RPCS3", home, emulator.MEMBER, emulator.tested(), emulator.available,
                              lambda build: emulator.install_build(home, build, fetch, unpack=unpack), self,
                              pill=style.action_pill, running=self.rpcs3_running, custom=emulator.CUSTOM,
                              custom_filter=emulator.CUSTOM_FILTER,
                              add_custom=lambda folder, path, member: builds.add_custom(folder, path, member,
                                                                                        unpack=unpack))
        dialog.changed.connect(self.refresh)
        style.apply(dialog)
        dialog.exec()
        self.refresh()

    def on_remove(self) -> None:
        if self.rpcs3_running():                     # Windows keeps the files of a program that runs
            self.say("RPCS3 is running. Close it first, then remove it.", ok=False)
            return
        text = ("Remove every installed build of RPCS3?\n\nIts own folder stays, with the firmware, your saves, "
                "settings and installed games.")
        if self.in_steam:
            text += "\nThe old shortcuts in Steam do not start a game until you install RPCS3 again."
        if self._ask("Remove", text):
            emulator.remove(self.home)
            self.refresh()
            self.say("RPCS3 was removed.")

    def sync_firmware(self) -> None:
        """The PS3's firmware put in Games/PS3/Firmware given to RPCS3 by itself (owner, 03-11-2026, from the
        Windows Portable Suite's BC-250 RPCS3 Manager: firmware taken in automatically), once RPCS3 is installed and while
        it does not run: a file whose version (read from the PUP) is installed already is left alone, and so is the
        file given last as it is (its name, size and time in the settings), so a file RPCS3 refused is not given
        again until it changes. The file stays."""
        if not self.version or self.rpcs3_running() or self.worker.running:
            return
        pup = library.firmware_file(self.user_home)
        if pup is None:
            return
        key = library.file_key(pup)
        if not key or key == self.settings.get("firmware_given"):
            return
        version = userdata.pup_version(pup)
        if version and self.firmware and version.lstrip("0") == self.firmware.lstrip("0"):
            self.settings.set("firmware_given", key)        # installed already: left alone
            return
        if version and self.firmware and _version_key(version) < _version_key(self.firmware):
            # RPCS3's window asked before it installed an older firmware; without its window nothing asks.
            self.settings.set("firmware_given", key)
            self.note(f"PS3 firmware {version} in {private(library.firmware_home(self.user_home))} is older than the "
                      f"installed {self.firmware}. The app does not give it to RPCS3.")
            return
        self.settings.set("firmware_given", key)
        self.note(f"PS3 firmware {version or pup.name} found in {private(library.firmware_home(self.user_home))}. "
                  "The app gives it to RPCS3.")
        self.install_firmware(pup)

    def install_firmware(self, pup: Path) -> None:
        """Through RPCS3 itself, without its window (--headless --installfw; owner, 11-11-2026), as the window's job:
        RPCS3 then asks nothing and shows no Success! box. Its exit code says nothing of the outcome, so the result is
        read from RPCS3's log, and the firmware's version from its folder."""
        self.prepare_rpcs3()
        try:
            command = self.rpcs3_command("--headless", "--installfw", str(pup))
        except emulator.EmulatorError as error:
            self.say(str(error), ok=False)
            return
        dev_flash, log_path, name, headless = self.dev_flash, self.rpcs3_log, pup.name, self.headless

        def job() -> tuple[bool, str]:
            try:
                headless(command)
            except OSError as error:
                return False, f"RPCS3 could not be started: {error}"
            installed, error = userdata.read_firmware_report(log_path)
            now = rpcs3_folder.firmware_version(dev_flash)
            if installed and now:
                return True, f"PS3 firmware {now} is installed."
            detail = error or "see RPCS3's log"
            return False, f"RPCS3 did not install {name}: {detail} ({private(log_path)})."
        self._start(f"RPCS3 installs the PS3 firmware from {name}, without its window…", job)

    def on_install_packages(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, window_title("Install packages from a folder"),
                                                  str(self.folders[0] if self.folders else Path.home()))
        if folder:
            self.install_packages(Path(folder))

    def install_packages(self, folder: Path) -> None:
        """Through RPCS3 itself, without its window (--headless --installpkg; owner, 24-10-2026), once per file:
        the licenses (.rap, .edat) first, which RPCS3 copies into its exdata, then the packages in
        userdata.install_order (the games and DLC, then the updates: an update needs its game installed), each
        into RPCS3's dev_hdd0/game. It runs as the window's job, off the GUI thread. RPCS3's exit code says
        nothing of the outcome (this build ends a headless run with an error of its own once the work is done),
        so each run's result is read from RPCS3's log, and the games and licenses that came are counted."""
        pkgs, licenses = userdata.packages(folder)
        if not pkgs and not licenses:
            self.say(f"No .pkg, .rap or .edat file in {folder.name or folder}.", ok=False)
            return
        if self.rpcs3_running():
            self.say(RUNNING_INSTALL, ok=False)
            return
        self.prepare_rpcs3()
        files = [*licenses, *(info.path for info in userdata.install_order(pkgs))]
        try:
            commands = [self.rpcs3_command("--headless", "--installpkg", str(f)) for f in files]
        except emulator.EmulatorError as error:
            self.say(str(error), ok=False)
            return
        what = " and ".join(part for part in (f"{len(pkgs)} package(s)" if pkgs else "",
                                              f"{len(licenses)} license(s)" if licenses else "") if part)
        name, hdd0, log_path, headless = folder.name or str(folder), self.hdd0_game, self.rpcs3_log, self.headless
        before = _packages_in(hdd0)

        def job() -> tuple[bool, str]:
            report = userdata.InstallReport()
            for command in commands:
                try:
                    headless(command)
                except OSError as error:
                    return False, f"RPCS3 could not be started: {error}"
                report.extend(userdata.read_install_report(log_path))
            games, copied = _packages_in(hdd0)
            return install_message(report, len(games - before[0]), len(copied - before[1]), name, log_path)
        self._start(f"RPCS3 installs {what} from {name}, without its window… RPCS3 starts once per file, and a "
                    "large package takes minutes.", job)

    def set_screen(self, game: Game, screen: str) -> None:
        if self.rpcs3_running():
            self.say(RUNNING, ok=False)
            self._fill_table()
            return
        try:
            userdata.write_screen(userdata.game_config(self.rpcs3_home, game.title_id), screen)
        except OSError as error:
            self.say(f"{game.title}'s screen was not changed: {error}", ok=False)
            return
        self.say(f"{game.title}: {userdata.SCREENS[screen]}.", kind=applog.CHANGE)

    def rpcs3_command(self, *args: str) -> list[str]:
        """The build of RPCS3 in use (emulator.command); it gets the app's RPCS3 folder where it is started."""
        return emulator.command(self.home, *args)

    def _show_rpcn(self) -> None:
        """The name that signs in alone, as BC-250 shadPS4 Manager's shadNet line; the rest in the tooltip."""
        self.rpcn_account = rpcn.read_account(self.rpcs3_home)
        account = self.rpcn_account
        if account.signs_in:
            self.rpcn_state.setText(f"<b>{escape(account.npid)}</b>")
            self.rpcn_state.setToolTip(f"{account.npid} signs in to {account.host} when a game starts.")
        else:
            self.rpcn_state.setText("Off")
            self.rpcn_state.setToolTip("RPCS3's online service, for online play, friends and scores in the games it "
                                       "supports. RPCN Account sets it up.")
        self._show_rpcn_pill()

    def _show_rpcn_pill(self) -> None:
        """RPCN Online, Offline or Off. While RPCS3 runs, from its log: whether it signed in. Otherwise whether the
        server answers (without signing in), so that RPCS3 can sign in."""
        account = self.rpcn_account
        if not account.signs_in:
            self.rpcn_watch.stop()
            self.rpcn_pill.set_status("RPCN Off", "neutral", "RPCN is off. Set it up with RPCN Account.")
            return
        self.rpcn_watch.start()
        self._rpcs3_was_running = self.rpcs3_running()
        if self._rpcs3_was_running:
            state, detail = rpcn.session(self.rpcs3_log)
            if state == "online":
                self.rpcn_pill.set_status("RPCN Online", "ok", f"RPCS3 is signed in to {account.host} as {detail}.")
            elif state == "offline":
                self.rpcn_pill.set_status("RPCN Offline", "bad", f"{detail}.")
            else:
                self.rpcn_pill.set_status("RPCN …", "neutral",
                                          f"RPCS3 runs. It signs in as {account.npid} when a game starts.")
            return
        try:
            target = rpcn.parse_server(account.host)
        except rpcn.RpcnError as error:
            self.rpcn_pill.set_status("RPCN Offline", "bad", str(error))
            return
        connect, npid = self.rpcn_connect, account.npid

        def job() -> tuple[bool, str]:
            try:
                rpcn.server_answers(target, connect)
            except rpcn.RpcnError as error:
                return False, f"{error} RPCS3 cannot sign in now."
            return True, f"{target} answers. RPCS3 signs in as {npid} when a game starts."
        if self.rpcn_check.start(job) and self.rpcn_pill.kind not in ("ok", "bad"):
            self.rpcn_pill.set_status("RPCN …", "neutral", f"Asking {target}…")

    def _rpcn_check_failed(self, error: BaseException) -> None:
        """rpcn_check's job raised (in the app's log): said through _rpcn_checked's failure path."""
        self._rpcn_checked((False, failure_text(error, log_tab=True)))

    def _rpcn_checked(self, result: tuple[bool, str]) -> None:
        if self._rpcs3_was_running or not self.rpcn_account.signs_in:
            return                                      # RPCS3's own session says more, or RPCN is off now
        ok, detail = result
        self.rpcn_pill.set_status("RPCN Online" if ok else "RPCN Offline", "ok" if ok else "bad", detail)

    def _watch_rpcn(self) -> None:
        """While RPCS3 runs, and once when it has ended (then the server again)."""
        if self.rpcs3_running() or self._rpcs3_was_running:
            self._show_rpcn_pill()

    def on_rpcn(self) -> None:
        """RPCN Account: the account window; what it saved shows in the RPCN line and the header."""
        dialog = RpcnDialog(self.rpcs3_home, self, self.rpcn_connect, self.rpcs3_running)
        if dialog.exec():
            self.refresh()
            self.say("RPCN settings saved in RPCS3's own files.", kind=applog.CHANGE)

    def show_exit(self) -> None:
        """Exit RPCS3 is on while RPCS3 runs."""
        self.exit_button.setEnabled(self.rpcs3_running())

    def on_exit_rpcs3(self) -> None:
        """Exit RPCS3 (owner, 22-11-2026): RPCS3 and everything it started end at once, with no question."""
        if self.rpcs3_end():
            self.say("RPCS3 was ended.")
        else:
            self.say("RPCS3 was not running.")
        self.show_exit()

    def on_open_rpcs3(self) -> None:
        """RPCS3 settings: RPCS3's own window, the build in use with the app's RPCS3 folder and without a game."""
        self.prepare_rpcs3()                    # RPCS3's window opens: its welcome dialog off first
        try:
            with emulator.with_environment():
                self.game_start(self.rpcs3_command())
        except (emulator.EmulatorError, OSError) as error:
            self.say(f"RPCS3 could not be started: {error}", ok=False)
            return
        self.note("RPCS3's own window was opened.", kind=applog.ACTION)

    def on_remove_game(self) -> None:
        """Games Uninstall (Remove game… until 20-11-2026; owner, 03-11-2026, from the Windows Portable Suite's
        managers: before deleting anything, let the user decide what to keep): a window lists what of the chosen game
        would go, a row each with its size, every row ticked; unticking keeps it, Delete marked deletes the rows still
        ticked (read-only files too) off the window's thread, its Steam shortcut through Steam, and Cancel deletes
        nothing. The saves and the licenses stay."""
        game = self.chosen()
        if game is None:
            return
        if self.rpcs3_running():
            self.say(RUNNING_REMOVE, ok=False)
            return
        items, why = library.removal_items(game, self.folders, self.games, self.hdd0_game,
                                           str(game.eboot) in self.in_steam)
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
        in the app's play mode (core's processes.start). Off the window's thread, the line says the game runs once RPCS3
        does."""
        game = self.chosen()
        if game is None:
            self.say("Choose a game under Your games first. Start game starts the chosen one.", ok=False)
            return
        if self.worker.running:
            self.say("The app is still busy. Wait until it finishes, then start the game.", ok=False)
            return
        if not self.version:
            self.say("Install RPCS3 first. Start game starts the game in it.", ok=False)
            return
        if self.rpcs3_running():
            self.say(RUNNING_START, ok=False)
            return
        command = shortcuts.command(game)
        start, started, title = self.game_start, self.rpcs3_running, game.title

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
        if self.worker.running and not self._ask("Close", "A download, a package installation or a change to "
                                                          "Steam is still running. Close anyway?"):
            event.ignore()
            return
        self.worker.stop()
        self.release_check.stop()
        self.controller_timer.stop()
        self.rpcn_watch.stop()
        self.rpcn_check.stop()
        self.pads.close()
        self.settings.set_window_state("geometry", self.saveGeometry())
        self.settings.sync()
        super().closeEvent(event)
