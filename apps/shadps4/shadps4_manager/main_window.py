# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, in core's full-screen template (owner, 22-12-2026), on five pages:

  Games     the games found, each with its play time and its screen. The buttons start the chosen game, choose how it
            fills the screen, end shadPS4 and delete the game.
  Packages  the .pkg files in the game folders: unpack one or all, open another one, delete one.
  Saves     the saves shadPS4 keeps (saves_page.py).
  shadPS4   the build in use, the newest nightly, the system modules and shadNet, with their buttons.
  Logs      what the app did, or what shadPS4 printed.

Nothing goes into Steam any more: Win Game Loader starts the games (owner, 26-12-2026). Clean up Steam, on the shadPS4
page, takes out the shortcuts that earlier versions made, and is there only while Steam has some.

Downloading shadPS4, asking GitHub for a newer one, unpacking and changing Steam's files run off the window's thread;
nothing here needs an administrator. The window reads the board, the controllers and shadPS4 every few seconds, and only
while it has the focus. It steps aside for a game it starts, and comes back when shadPS4 has ended.

The window keeps what the app owns in shadPS4's files (userdata.py): the quit hotkeys, the game folders and each game's
screen. shadPS4's own window (Big Picture, Settings on the shadPS4 page) holds its settings. What the window says it
also writes to the app's log (core's applog), which the Logs page shows.

Packages (owner, 05-11-2026): a .pkg put in a game folder waits on the Packages page until it is unpacked (extract.py),
the games first; each update goes beside its game and replaces an older one there. The packages unpacked whole are
remembered (path, size and time) and offered for deletion in the keep window: a package takes as much room as its game.
Another package, one dropped on the window or one given to the app opens in the Extract PKG window
(extract_dialog.py)."""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable
from functools import partial
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QCloseEvent, QDragEnterEvent, QDropEvent
from PyQt6.QtWidgets import QDialog, QPlainTextEdit, QWidget

from bc250_core import SUITE_MANUAL_URL, applog, builds, keep, processes, recorder, steam
from bc250_core.builds_dialog import BuildsDialog
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import Output, Page, PagedWindow, Table, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.keep_dialog import KeepDialog
from bc250_core.platform import notify, open_path, private
from bc250_core.ps4_games import Game, scan
from bc250_core.settings import SettingsStore
from bc250_core.theme import STATE_COLORS, muted
from bc250_core.updates import ReleaseInfo, UpdateChecker, failure_text
from bc250_core.widgets import about, accent, current_theme

from . import (APP_ID, APP_NAME, INFO, LOGO_PATH, __version__, controllers, emulator, extract, library,
               shadnet, shortcuts, style, userdata)
from .lists import ListTable, button, enable, show
from .saves_page import SavesPage
from .shadnet_dialog import ShadNetDialog

GAMES, PACKAGES, SAVES, SHADPS4, LOGS = range(5)        # the pages
NONE = "—"
WARN = STATE_COLORS["warn"]
MANUAL_URL = f"{SUITE_MANUAL_URL}apps/shadps4/"
START_WAIT = 30                         # seconds Start waits for shadPS4 to run
PROGRESS_MS = 500                       # how often an unpacking package's files are counted on the window
UNPACKED_KEY = "packages/unpacked"      # the packages unpacked whole (path|size|time)
BUSY = "The app is still busy. Wait until it finishes."
NO_GAME = "Choose a game first."
NOT_INSTALLED = "Install shadPS4 first, on the shadPS4 page."
RUNNING = "shadPS4 is running. Close it first, then change the screen."
RUNNING_REMOVE = "shadPS4 is running. Close it first, then remove the game."
RUNNING_START = "shadPS4 is running. Close it first, then start the game."
GAMES_HINT = "Press A on a game to start it."
RUNS_HINT = "shadPS4 runs. Hold View, LB and RB for two seconds to close the game."
PACKAGES_HINT = "A package becomes a game folder. The package itself stays until you delete it."
SHADPS4_HINT = "Hold View, LB and RB in a game to close it. The Info symbol has the keys to record."
LOGS_HINT = "Look here when a game does not start."
_NUMBERED = re.compile(r"\d+(\.\d+)*")
_NIGHTLY = re.compile(r"(\d{4})-(\d\d)-(\d\d)\b.*")

ABOUT = (f"Plays PS4 games with <a href='{emulator.RELEASE_PAGE}'>shadPS4</a>. Put each game in a folder of its own in "
         "Games\\PS4 in your user folder. A Games\\PS4 folder on a USB drive or an SD card works too. Packages (.pkg) go "
         "in the same folders.<br><br>"
         f"<b>Record a game</b>: {recorder.RECORD_KEYS}<br><b>Screenshot</b>: {recorder.SHOT_KEYS}<br><br>"
         "<b>Screen</b><ul><li>Full screen takes the screen over, in the screen's own mode.</li>"
         "<li>Borderless fills the screen with a window. It switches faster.</li>"
         "<li>Window shows the game in a window of its own.</li></ul>"
         f"<a href='{MANUAL_URL}'>{APP_NAME} in the wiki</a><br><br>"
         "License: GPL-3.0-or-later.")


def _stamp(path: Path) -> str:
    """A file as the app knows it again: path|size|time; "" for one that cannot be read."""
    try:
        info = path.stat()
    except OSError:
        return ""
    return f"{path}|{info.st_size}|{info.st_mtime_ns}"


def _size(path: Path) -> str:
    try:
        return keep.human(path.stat().st_size)
    except OSError:
        return NONE


def build_name(version: str) -> str:
    """A build short enough for a box: a nightly by its date, 17-12-26, a release by its number."""
    if version.startswith(builds.CUSTOM_PREFIX):
        return "Custom"
    if date := _NIGHTLY.fullmatch(version):
        year, month, day = date.groups()
        return f"{day}-{month}-{year[2:]}"
    return version if _NUMBERED.fullmatch(version) else "Other"


def _several(count: int, one: str, more: str) -> str:
    return f"{count} {one if count == 1 else more}"


class ShadSettings(SettingsStore):
    DEFAULTS: dict = {}


class MainWindow(PagedWindow):
    FULL_WIDTH = 1880
    # The desktop notification when the window opens without a controller (owner, 28-11-2026); another in the tests.
    notify_desktop = staticmethod(notify)

    def __init__(self, home: Path | None = None, shad_home: Path | None = None, steam_dir: Path | None = None,
                 fetch: emulator.Download = emulator.download, unpack: builds.Unpack = emulator.unpack,
                 steam_closed=steam.with_steam_closed, steam_running=steam.steam_running,
                 newer_release=emulator.newer_release, newest=None, shadnet_connect: shadnet.Connect = shadnet._connect,
                 shad_running=userdata.shadps4_running, shad_end=userdata.shadps4_end, log_path: Path | None = None,
                 pads: controllers.Reader | None = None, user_home: Path | None = None,
                 drives: Callable[[], list[Path]] = library.removable_drives, game_start=processes.start,
                 runtime_missing: Callable[[], list[str]] = emulator.runtime_missing,
                 start_folder: Callable[[], Path] = emulator.start_folder,
                 ask: Callable[[QDialog], int] = popups.ask, confirm: Callable[..., bool] = popups.confirm):
        """*home*: where the app installs shadPS4; *shad_home*: shadPS4's own folder; *steam_dir*: Steam's folder
        (None: looked up); *fetch*: the download and *unpack*: how its zip is unpacked; *steam_closed* and
        *steam_running*: closing Steam for a change and asking whether it runs; *newer_release*: asks GitHub for
        shadPS4's newest nightly; *newest*: the build Install puts in (the newest nightly); *shadnet_connect*: opens a
        connection to a shadNet server; *shad_running*: whether shadPS4 runs (its files are not written then);
        *log_path*: the app's log file (__main__ set it up); *pads*: the controller reader; *user_home*: the home folder
        with the app's own game folder, Games/PS4 (library.fixed); *drives*: the removable drives looked at for one;
        *game_start*: starts a command directly (Start); *runtime_missing*: the Visual C++ runtime's files shadPS4
        needs that are missing; *start_folder*: the folder shadPS4 starts in, which holds its own folder; *ask* and
        *confirm* show a dialog."""
        super().__init__(INFO, MANUAL_URL)
        self.home = home or emulator.emulator_home()
        self.shad_home = shad_home or userdata.shadps4_home()
        self.steam_dir = steam_dir if steam_dir is not None else steam.find_steam()
        self.fetch, self.unpack = fetch, unpack
        self.user_home = user_home or Path.home()
        self.drives = drives
        self.steam_closed, self.steam_running = steam_closed, steam_running
        self.shadnet_connect = shadnet_connect
        self.shad_running, self.shad_end = shad_running, shad_end
        self.log_path = log_path or applog.log_file(APP_ID)
        self.pads = pads or controllers.Reader()        # SDL's list of controllers
        self.runtime_missing = runtime_missing
        self.missing_runtime: list[str] = []
        self._runtime_said = False                      # the missing runtime: said once
        self.start_folder = start_folder
        self.game_start = game_start
        self.ask, self.confirm = ask, confirm
        self.log = applog.logger(APP_ID)
        self.store = ShadSettings(INFO, self)           # Extract PKG's folders and the packages unpacked
        self.controllers: list[str] | None | bool = False   # the controllers last seen; False before the first look
        self.runs = False                               # whether shadPS4 runs, at the last look
        self.started: bool | None = None                # whether the game the worker starts runs; None: it starts none
        self.game_on = False                            # a game the window started runs
        self.shadnet = ("Off", "", None)                # shadNet's state, what it means, and its color
        self.shadnet_check = UpdateChecker(self)        # whether the shadNet server answers, off the window's thread
        self.shadnet_check.finished.connect(self._server_checked)
        self.shadnet_check.failed.connect(lambda error: self._server_checked((False, failure_text(error))))
        self._newer_release = newer_release
        self._newest = newest or (lambda: emulator.newest())     # looked up when Install runs
        self.newer: ReleaseInfo | None = None           # shadPS4's newest nightly on GitHub, once asked
        self.release_check = UpdateChecker(self)        # apart from the worker: it runs while the window opens
        self.release_check.finished.connect(self._release_found)
        self.release_check.failed.connect(lambda _error: self._release_found(None))     # quiet: it is in the app's log
        self.worker = UpdateChecker(self)            # one job at a time off the window's thread: a download or Steam
        self.worker.finished.connect(self._job_done)
        self.worker.failed.connect(lambda error: self._job_done((False, failure_text(error))))
        self.doing = ""                                 # what the worker does, on the line at the bottom
        self.games: list[Game] = []
        self.times: dict[str, tuple[int, float]] = {}   # the play time by title ID
        self.screens: dict[str, str] = {}               # how each game fills the screen, by its eboot
        self.in_steam: set[str] = set()                 # the games Steam has a shortcut of this app for, by their eboot
        self.shortcuts = 0                              # how many those are, a double and a game that is gone too
        self.version = ""
        self.config: dict = {}
        self.modules = userdata.Modules(self.shad_home, (), ())
        self.users: list[userdata.User] = []
        self.folders: list[Path] = []
        self.packages: list[extract.Package] = []       # the packages in the game folders
        self.sizes: dict[Path, str] = {}
        self.waiting: list[extract.Package] = []        # those still to unpack
        self.unpacking: tuple[str, Path | None, tuple[int, int]] = ("", None, (0, 0))   # the text, which, files done / all
        self.stopping = False                           # Cancel was pressed
        self.unpacked_whole: list[extract.Package] = []  # the last Unpack's packages without a missing file
        self.extract_dialog = None                      # the Extract PKG window while it is open
        self.progress_timer = QTimer(self)
        self.progress_timer.setInterval(PROGRESS_MS)
        self.progress_timer.timeout.connect(self._show_unpacking)

        self.refresh_symbols: list[SymbolButton] = []
        self.set_pages(Page("Games", self._symbols(), self._games_page(), GAMES_HINT),
                       Page("Packages", self._symbols(), self._packages_page(), PACKAGES_HINT),
                       Page("Saves", self._symbols(), self._saves_page()),
                       Page("shadPS4", self._symbols(), self._shadps4_page(), SHADPS4_HINT),
                       Page("Logs", self._symbols(), self._logs_page(), LOGS_HINT))
        self.setAcceptDrops(True)                       # a .pkg dropped on the window opens Extract PKG
        self.show_controller()
        self.refresh()
        if not self.version:
            self.open_page(SHADPS4)                     # the first step is there: Install
        self.release_check.start(self._newer_release)

    # --- The pages --------------------------------------------------------------------------------------------

    def _symbols(self) -> list[QWidget]:
        again = SymbolButton(glyphs.refresh, "Read everything again and look for games")
        again.clicked.connect(lambda: self.refresh())
        self.refresh_symbols.append(again)
        folder = SymbolButton(glyphs.folder, "Open a folder")
        folder.clicked.connect(lambda: self.open_folders(folder))
        return [again, folder, InfoSymbol(about(APP_NAME, __version__, ABOUT))]

    def _games_page(self) -> QWidget:
        self.start_button = button("Start", "The chosen game", self.on_start_game)
        self.screen_button = button("Screen", "How it fills the screen", self.open_screens)
        self.exit_button = button("Exit shadPS4", "Ends the game unsaved", self.on_exit_shadps4)
        self.delete_button = button("Delete", "Asks what goes", self.on_remove_game)
        self.table = ListTable(("Game", "ID", "Version", "Play time", "Screen"))
        self.table.itemSelectionChanged.connect(self._update_buttons)
        self.table.activated.connect(lambda _index: self.on_start_game())
        return rows((self.start_button, self.screen_button, self.exit_button, self.delete_button), rest=self.table)

    def _packages_page(self) -> QWidget:
        self.unpack_button = button("Unpack", "The chosen package", self.on_unpack)
        self.unpack_all_button = button("Unpack all", "", self.on_unpack_all)
        self.package_button = button("Another package", "From any folder", lambda: self.open_extract())
        self.delete_package_button = button("Delete", "Asks first", self.on_remove_package)
        self.package_table = ListTable(("Package", "Holds", "Size", "State"))
        self.package_table.itemSelectionChanged.connect(self._update_buttons)
        self.package_table.activated.connect(lambda _index: self.unpack_button.setFocus())
        return rows((self.unpack_button, self.unpack_all_button, self.package_button, self.delete_package_button),
                    rest=self.package_table)

    def _saves_page(self) -> QWidget:
        self.saves_page = SavesPage(self.shad_home, lambda: {g.title_id: g.title for g in self.games if g.title_id},
                                    self.shad_running, self.report,
                                    lambda _page, *words: self.confirm(self, *words))
        return self.saves_page

    def _shadps4_page(self) -> QWidget:
        self.version_box, self.newest_box = ValueBox("shadPS4"), ValueBox("Newest nightly")
        self.modules_box, self.shadnet_box = ValueBox("System modules"), ValueBox("shadNet")
        self.install_button = button("Install", "Newest nightly", self.on_install)
        self.versions_button = button("Versions", "Use another build", self.open_versions)
        self.settings_button = button("Settings", "shadPS4's own window", self.on_open_shadps4)
        self.remove_button = button("Uninstall", "Your saves stay", self.on_remove)
        self.account_button = button("Account", "For shadNet", self.on_shadnet)
        self.clean_button = button("Clean up Steam", "", self.on_clean_steam)
        self.text = Output()
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.text.setMinimumHeight(1)
        return rows((self.version_box, self.newest_box, self.modules_box, self.shadnet_box),
                    (self.install_button, self.versions_button, self.settings_button, self.remove_button),
                    (self.account_button, self.clean_button), rest=self.text)

    def _logs_page(self) -> QWidget:
        self.shown_log = self.log_path
        self.app_log_button = button("This app", "What it did", lambda: self.show_log(self.log_path))
        self.emulator_log_button = button("shadPS4", "What the emulator says", lambda: self.show_log(self.emulator_log()))
        self.clear_button = button("Clear", "", self.on_clear_logs)
        self.output = Output()
        self.output.setMinimumHeight(1)
        return rows((self.app_log_button, self.emulator_log_button, self.clear_button), rest=self.output)

    def open_page(self, number: int) -> None:
        super().open_page(number)
        self._show_hint()
        if number == LOGS:
            self.show_log(self.shown_log)

    def _show_hint(self) -> None:
        """The line at the bottom: what the window does now, else what the page is for."""
        hint = self.doing or {GAMES: self._games_hint, SAVES: self.saves_page.hint}.get(
            self.page, lambda: self.pages[self.page].hint)()
        if hint != self.hint:
            self.hint = hint
            self.show_message()

    def _games_hint(self) -> str:
        if self.runs:
            return RUNS_HINT
        said = GAMES_HINT if self.games else f"No games yet. Put each one in a folder of its own in {self._games_folder()}."
        if total := sum(seconds for seconds, _ in self.times.values()):
            said += f" Played in all: {userdata.played(total)}."
        if self.controllers is None:
            said += " The controllers could not be read."
        elif self.controllers == []:
            said += " No controller is connected."
        return said

    def _games_folder(self) -> str:
        return private(self.user_home / library.GAMES_HOME)

    # --- State ------------------------------------------------------------------------------------------------

    def look(self) -> None:
        """Every few seconds, while the window has the focus or stepped aside for a game."""
        ran, self.runs = self.runs, self.shad_running()
        if self.active:
            self.show_controller()
            if self._signing_in() and (self.runs or ran):   # its log says whether it signed in; then the server again
                self._show_shadnet()
        if ran and not self.runs and not self.worker.running:
            self.refresh()                              # the play time, the saves and shadNet after a game
        elif self.runs != ran:
            self._show_games()
        if self.game_on and not self.runs:
            self.game_on = False
            self.come_back()
        self._show_hint()

    def watching(self) -> bool:
        return self.aside

    def refresh(self) -> None:
        self.runs = self.shad_running()
        self.version = emulator.installed_version(self.home)
        self.config = userdata.read_config(self.shad_home)
        self.folders = library.fixed(self.user_home, self.drives)
        self.sync_folders()
        self.sync_modules()
        self.modules = userdata.check_modules(userdata.modules_folder(self.shad_home, self.config))
        self.users = userdata.read_users(self.shad_home)
        self.prepare_shadps4()
        self.games = scan(self.folders)
        self.times = userdata.play_times(self.shad_home)
        self.screens = {str(g.eboot): userdata.read_screen(userdata.game_config(self.shad_home, g.config_id), self.config)
                        for g in self.games if g.config_id}
        self.read_packages()
        self.in_steam = shortcuts.in_steam(self.steam_dir) if self.steam_dir else set()
        self.shortcuts = shortcuts.count(self.steam_dir) if self.steam_dir else 0
        self.missing_runtime = self.runtime_missing() if self.version else []
        self.saves_page.load()
        self._show_shadnet()
        self._show_games()
        self._show_packages()
        self._show_shadps4()
        self._show_hint()
        # The Visual C++ runtime shadPS4's Windows build needs (after the Windows Portable Suite's shadPS4 Manager)
        if self.missing_runtime and not self._runtime_said:
            self._runtime_said = True
            self.report(self._runtime_text(), ok=False)

    def prepare_shadps4(self) -> None:
        """shadPS4's files brought to what the app owns: the quit hotkeys in input_config/global.ini, which shadPS4
        reads when a game starts (so it may run meanwhile); what was added goes to the log."""
        try:
            added = userdata.add_quit_bindings(self.shad_home)
        except OSError as error:
            self.note(f"shadPS4's quit hotkeys could not be written: {error}", ok=False)
            return
        if added:
            self.note("shadPS4 set up: Share + Options (Back + Start) and Ctrl+Shift+End open its quit window.",
                      kind=applog.CHANGE)

    def read_packages(self) -> None:
        """The packages in the game folders, and which of them wait."""
        done, unpacked = self.unpacked_packages(), self.unpacked()
        self.packages = extract.listed(self.folders)
        self.waiting = [p for p in self.packages if not extract.is_unpacked(p, unpacked) and _stamp(p.path) not in done]
        self.sizes = {p.path: _size(p.path) for p in self.packages}

    def show_controller(self) -> None:
        """The controllers connected: a game reads the controller that is there when it starts, so the window says
        when none is (switched off, asleep, not paired)."""
        found = self.pads.connected()
        if self.controllers is False and not found:         # the window's first look
            self.log.warning("The controllers could not be read." if found is None else
                             "No controller was connected when the window opened.")
            if found is not None:                           # said on the desktop too (owner, 28-11-2026)
                self.notify_desktop(APP_NAME, "No controller connected",
                                    "Switch your controller on, or wake it, before you start a game.", LOGO_PATH, self)
        self.controllers = found

    def report(self, text: str, ok: bool = True, kind: str = applog.RESULT) -> None:
        """What the window has to say: its line at the bottom, the Logs page and the log file."""
        text = private(text)
        self.tell(" ".join(text.split()))
        self.note(text, ok, kind)

    def tell(self, text: str) -> None:
        """The line at the bottom alone. note() writes the log, with the right level and kind."""
        self.said = text
        self.show_message()

    def note(self, text: str, ok: bool = True, kind: str = applog.RESULT) -> None:
        """Into the log alone: something that happened, not what the window is doing now."""
        level = logging.INFO if ok else logging.ERROR
        self.log.log(level, "%s", text, extra={"kind": kind})
        if self.page == LOGS and self.shown_log == self.log_path:
            self.output.appendPlainText(applog.line(APP_ID, text, level, kind))

    def sync_folders(self) -> None:
        """shadPS4's own game folders (config.json) made the app's (owner, 03-11-2026), so shadPS4's own window lists
        the games too; not while shadPS4 runs, and nothing written while they match."""
        if userdata.game_folders(self.config) == self.folders or self.shad_running():
            return
        try:
            userdata.set_game_folders(self.shad_home, self.folders)
        except userdata.UserDataError as error:
            self.report(f"shadPS4's game folders were not set: {error}", ok=False)
            return
        self.config = userdata.read_config(self.shad_home)

    def sync_modules(self) -> None:
        """The system modules put in Games/PS4/Modules copied into shadPS4's module folder, only what is new or
        changed (owner, 03-11-2026: the app takes care of them); shadPS4 reads them when a game asks for one."""
        try:
            copied = userdata.sync_modules(library.modules_home(self.user_home),
                                           userdata.modules_folder(self.shad_home, self.config))
        except OSError as error:
            self.report(f"The system modules were not taken from {private(library.modules_home(self.user_home))}: "
                        f"{error}", ok=False)
            return
        if copied:
            self.report(f"{len(copied)} system module(s) taken from {private(library.modules_home(self.user_home))} "
                        "into shadPS4's module folder.")

    # --- The Games page ---------------------------------------------------------------------------------------

    def _show_games(self) -> None:
        lines = []
        for game in self.games:
            seconds, last = self.times.get(game.title_id, (0, 0.0))
            tip = private(game.folder)
            if last:
                tip += f"\nLast played {time.strftime('%d-%m-%Y %H:%M', time.localtime(last))}"
            screen = self.screens.get(str(game.eboot))
            lines.append((((game.title, None), (game.title_id, None), (game.version, None),
                           (userdata.played(seconds) if seconds else NONE, None),
                           (userdata.SCREENS[screen] if screen else NONE, None)), tip))
        self.table.show_lines([str(game.eboot) for game in self.games], lines)
        self._update_buttons()

    def chosen(self) -> Game | None:
        key = self.table.chosen_key()
        return next((game for game in self.games if str(game.eboot) == key), None)

    def _update_buttons(self) -> None:
        busy = BUSY if self.worker.running else ""
        for symbol in self.refresh_symbols:
            symbol.setEnabled(not busy)
        self._update_games(busy)
        self._update_packages(busy)
        self._update_shadps4(busy)

    def _update_games(self, busy: str) -> None:
        game = self.chosen()
        no_game = busy or ("" if game else NO_GAME)
        start = no_game or ("" if self.version else NOT_INSTALLED) or (RUNNING_START if self.runs else "")
        enable(self.start_button, start, "Starts the chosen game in shadPS4. Win Game Loader can start it too.")
        screen = self.screens.get(str(game.eboot)) if game else None
        show(self.screen_button, userdata.SCREENS[screen] if screen else "Screen", "How it fills the screen")
        enable(self.screen_button, no_game or (RUNNING if self.runs else "") or
               ("" if screen else "Without an ID in its param.sfo, the game has no settings of its own in shadPS4."),
               "Full screen takes the screen over. Borderless fills it with a window, and switches faster.")
        enable(self.exit_button, "" if self.runs else "shadPS4 does not run.",
               "Ends shadPS4 at once, with no question. A game that is running ends without saving.")
        enable(self.delete_button, no_game or (RUNNING_REMOVE if self.runs else ""),
               "Lists what it will delete. Uncheck what you want to keep. Nothing goes before you confirm.")

    # --- The Packages page ------------------------------------------------------------------------------------

    def _show_packages(self) -> None:
        unpacked, (_text, current, (done, total)) = self.unpacked(), self.unpacking
        lines = []
        for package in self.packages:
            folder, game = extract.place(package, unpacked)
            tip = private(package.path)
            if package not in self.waiting:
                state = ("Unpacked", muted(current_theme()))
            elif package.path == current and self.worker.running:
                state = (f"Unpacking, {100 * done // total} %" if total else "Unpacking", None)
            else:
                state = ("Waits", None)
                tip += f"\nGoes into {private(folder)}" + (", beside its game" if game is not None else "")
            holds = "Game" if package.category == "gd" else f"Update {package.version}".rstrip()
            size = self.sizes.get(package.path, NONE)
            lines.append((((package.title or package.path.stem, None), (holds, None), (size, None), state), tip))
        self.package_table.show_lines([str(package.path) for package in self.packages], lines)
        self._update_buttons()

    def chosen_package(self) -> extract.Package | None:
        key = self.package_table.chosen_key()
        return next((package for package in self.packages if str(package.path) == key), None)

    def _update_packages(self, busy: str) -> None:
        package = self.chosen_package()
        if self.unpacking[0] and busy:
            show(self.unpack_button, "Cancel", "Stops after this file" if self.stopping else "Stops the unpacking")
            enable(self.unpack_button, "The app stops after the file it is writing." if self.stopping else "",
                   "Removes what it unpacked of this package. The package itself stays.")
        else:
            show(self.unpack_button, "Unpack", "The chosen package")
            enable(self.unpack_button, busy or ("Choose a package first." if package is None else
                                                "" if package in self.waiting else "This package is already unpacked."),
                   "Unpacks the chosen package into its game folder")
        show(self.unpack_all_button, "Unpack all",
             _several(len(self.waiting), "package waits", "packages wait") if self.waiting else "Nothing waits")
        enable(self.unpack_all_button, busy or ("" if self.waiting else "No package waits."),
               "Unpacks the packages one after the other. The games come first, then their updates.")
        enable(self.package_button, busy, "Opens Extract PKG. It can also preview, salvage, compare and rename.")
        enable(self.delete_package_button, busy or ("" if package else "Choose a package first."),
               "Deletes the package file. The game stays.")

    # --- The shadPS4 page -------------------------------------------------------------------------------------

    def _show_shadps4(self) -> None:
        newer = self.newer
        behind = bool(self.version and newer and newer.version != self.version)
        if self.version:
            self.version_box.set_value(build_name(self.version), f"shadPS4 {self.version} is in use.")
        else:
            self.version_box.set_value("None", "", WARN)
        self.newest_box.set_value(build_name(newer.version) if newer else NONE,
                                  f"shadPS4 {newer.version}, {newer.published}" if newer else "GitHub has not answered yet.",
                                  WARN if behind else None)
        m, needed = self.modules, len(userdata.NEEDED)
        self.modules_box.set_value(f"{len(m.needed)} of {needed}" if m.needed else "None", private(m.folder),
                                   None if m.complete else WARN)
        word, tip, color = self.shadnet
        self.shadnet_box.set_value(word, tip, color)
        if (text := self._shadps4_text(behind)) != self.text.toPlainText():
            self.text.setPlainText(text)
        self._update_buttons()

    def _shadps4_text(self, behind: bool) -> str:
        """What there is to do, else where things are."""
        said, folder = [], self._games_folder()
        if not self.version:
            said.append("shadPS4 is not on this PC yet. Install downloads the newest nightly from GitHub, about "
                        f"{emulator.SIZE_MB} MB, and checks it.")
        elif behind:
            said.append(f"A newer nightly is out. Install downloads it, about {emulator.SIZE_MB} MB, and keeps the "
                        "build you have.")
        if self.missing_runtime:
            said.append(self._runtime_text())
        if self.shortcuts:
            said.append(f"Steam still has {_several(self.shortcuts, 'shortcut', 'shortcuts')} that this app made. "
                        f"Clean up Steam takes {'it' if self.shortcuts == 1 else 'them'} out. Your games stay, and "
                        "Win Game Loader starts them.")
        if not self.games:
            said.append(f"Put your games in {folder}, each in a folder of its own.")
        elif self.modules.missing:
            said.append(f"Missing system modules: {', '.join(self.modules.missing)}. Put them from your own PS4 in "
                        f"{private(library.modules_home(self.user_home))}. Many games run without them.")
        if self.version and self.shadnet[1]:
            said.append(f"shadNet: {self.shadnet[1]}")
        if self.games:
            said.append(f"{_several(len(self.games), 'game', 'games')} in " + ", ".join(map(private, self.folders)) + ".")
        return "\n\n".join(said)

    def _runtime_text(self) -> str:
        return (f"shadPS4 needs Microsoft's Visual C++ runtime, and {', '.join(self.missing_runtime)} is missing from "
                f"Windows. Install it from {emulator.RUNTIME_PAGE}")

    def _update_shadps4(self, busy: str) -> None:
        missing = busy or ("" if self.version else "Install shadPS4 first.")
        newest = self.version and (self.newer is None or self.newer.version == self.version)
        enable(self.install_button, busy or ("No newer nightly is known." if newest else ""),
               f"Downloads shadPS4's newest nightly from GitHub, about {emulator.SIZE_MB} MB, and checks it")
        enable(self.versions_button, missing, "Puts another build in use, or downloads one")
        enable(self.settings_button, missing, "Opens shadPS4's own window (Big Picture). It has the picture, the "
               "sound, the controller's buttons and a game's own settings.")
        enable(self.remove_button, missing, "Removes every build of shadPS4. Its own folder stays, with your saves, "
               "settings and system modules.")
        enable(self.account_button, missing, "Sets up your shadNet account. Create one, try it, and let "
               "shadPS4 sign in with it.")
        self.clean_button.setVisible(bool(self.shortcuts))
        show(self.clean_button, "Clean up Steam", _several(self.shortcuts, "old shortcut", "old shortcuts"))
        enable(self.clean_button, busy, "Takes the shortcuts that this app made out of Steam. Your games stay. "
               "If Steam runs, it closes for the change and starts again.")

    def _signing_in(self) -> list[userdata.User]:
        """The users shadPS4 signs in with when a game starts."""
        return [u for u in self.users if u.shadnet and u.npid] if userdata.shadnet_on(self.config) else []

    def _set_shadnet(self, word: str, tip: str, color: str | None = None) -> None:
        if (word, tip, color) != self.shadnet:
            self.shadnet = (word, tip, color)
            self._show_shadps4()

    def _show_shadnet(self) -> None:
        """While shadPS4 runs, from its log: whether it signed in. Otherwise whether the server answers (without
        signing in, as shadPS4's own probe), so that it can sign in."""
        names = ", ".join(u.npid for u in self._signing_in())
        if not names:
            self._set_shadnet("Off", "shadPS4's online service, for trophies, friends and online play. Account sets it up."
                              if self.users else "shadPS4 has not run yet. Open Settings once, then set up your account "
                              "with Account.")
            return
        server = userdata.shadnet_server(self.config)
        if self.runs:
            state, detail = shadnet.session(self.shad_home / "log")
            if state == "online":
                self._set_shadnet("Signed in", f"shadPS4 is signed in to {server} as {detail}.")
            elif state == "offline":
                self._set_shadnet("Offline", f"{detail}.", WARN)
            else:
                self._set_shadnet("Waits", f"shadPS4 runs. It signs in as {names} when a game starts.")
            return
        try:
            target = shadnet.parse_server(server)
        except shadnet.ShadNetError as error:
            self._set_shadnet("Offline", str(error), WARN)
            return
        connect = self.shadnet_connect

        def job() -> tuple[bool, str]:
            try:
                shadnet.server_answers(target, connect)
            except shadnet.ShadNetError as error:
                return False, f"{error} shadPS4 cannot sign in now."
            return True, f"{target} answers. shadPS4 signs in as {names} when a game starts."
        if self.shadnet_check.start(job) and self.shadnet[0] not in ("Online", "Offline"):
            self._set_shadnet("Asking", f"The app is asking {target} for an answer.")

    def _server_checked(self, result: tuple[bool, str]) -> None:
        if self.runs or not self._signing_in():
            return                                      # shadPS4's own session says more, or shadNet is off now
        ok, detail = result
        self._set_shadnet("Online" if ok else "Offline", detail, None if ok else WARN)

    def _release_found(self, release: ReleaseInfo | None) -> None:
        self.newer = release
        if release is not None:
            self._show_shadps4()
            if self.version and release.version != self.version:
                self.note(f"shadPS4's newest nightly is {release.version} ({release.published}). Install puts it in: "
                          f"{release.url}")

    # --- The Logs page ----------------------------------------------------------------------------------------

    def emulator_log(self) -> Path:
        """What shadPS4 printed, which the play mode writes beside the app's log (core's gamelog)."""
        return self.log_path.with_name(applog.EMULATOR_LOG)

    def show_log(self, path: Path) -> None:
        """The log at *path*, read from its file, newest last."""
        self.shown_log = path
        own = path == self.log_path
        show(self.app_log_button, "This app", "What it did", accent() if own else None)
        show(self.emulator_log_button, "shadPS4", "What the emulator says", None if own else accent())
        show(self.clear_button, "Clear", f"Empties {'this app' if own else 'shadPS4'}'s log")
        self.clear_button.setToolTip(f"Empties {private(path)} and removes the older ones beside it")
        self.output.setPlaceholderText("What the app did appears here." if own else
                                       "What shadPS4 printed appears here after a game ran.")
        self.output.setPlainText(applog.tail(path))
        self.output.verticalScrollBar().setValue(self.output.verticalScrollBar().maximum())

    def on_clear_logs(self) -> None:
        """The log shown emptied, with the older ones kept beside it. Said on the line alone, so the log stays empty."""
        done = applog.clear(APP_ID, self.shown_log)
        self.show_log(self.shown_log)
        self.tell("The log was cleared." if done else f"The log could not be cleared: {private(self.shown_log)}")

    # --- Actions ----------------------------------------------------------------------------------------------

    def _start(self, text: str, job) -> None:
        if self.worker.start(job):
            self.doing = text
            self.note(text, kind=applog.ACTION)
            self.say("")
            self._update_buttons()
            self._show_hint()

    def _job_done(self, result: tuple[bool, str]) -> None:
        ok, message = result
        started, self.started = self.started, None
        self.progress_timer.stop()
        self.doing, self.unpacking, self.stopping = "", ("", None, (0, 0)), False
        self.refresh()
        self.report(message, ok)
        if started is not None:                         # a game the window stepped aside for
            self.game_on = started
            if not started:
                self.come_back()
        if self.unpacked_whole:
            QTimer.singleShot(0, self._packages_unpacked)       # after the line says what was done

    def open_folders(self, symbol: QWidget) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        for folder in self.folders:
            menu.add(None, "Games" if folder == self.folders[0] else f"Games on {folder.anchor or folder}",
                     partial(self.open_folder, folder))
        for text, folder in (("System modules", library.modules_home(self.user_home)),
                             ("shadPS4's own folder", self.shad_home), ("Logs", self.log_path.parent)):
            menu.add(None, text, partial(self.open_folder, folder))
        menu.open_under(symbol)
        return menu

    def open_folder(self, folder: Path) -> None:
        if not open_path(folder):                       # Windows opens a folder in Explorer
            self.report(f"{folder} could not be opened.", ok=False)

    def on_install(self) -> None:
        known = self.newer.version if self.newer is not None else ""
        if not (known and (self.home / builds.folder_name(known) / emulator.MEMBER).is_file()) and not self.confirm(
                self, "Install shadPS4's newest nightly?",
                f"The app downloads it from GitHub, about {emulator.SIZE_MB} MB.\nIt checks the file against the SHA-256 GitHub "
                f"publishes.\nThen it unpacks the build into {private(self.home)}.", "Install"):
            return
        home, fetch, newest, unpack = self.home, self.fetch, self._newest, self.unpack

        def job() -> tuple[bool, str]:
            try:
                return True, emulator.install(home, fetch, find=newest, unpack=unpack)
            except (emulator.EmulatorError, OSError) as error:
                return False, f"shadPS4 was not installed: {error}"
        self._start("Downloading shadPS4's newest nightly…", job)

    def open_versions(self) -> popups.Menu:
        """The builds installed, a click on another puts it in use; then the version manager."""
        menu, in_use = popups.Menu(self, symbols=False), builds.current(self.home, emulator.MEMBER)
        for build in builds.installed(self.home, emulator.MEMBER):
            menu.add(None, build.version + (" (tested)" if build.version == emulator.VERSION else ""),
                     partial(self.use_build, build.folder), on=build.folder == in_use)
        menu.add(None, "Manage versions…", self.on_versions)
        menu.open_under(self.versions_button)
        return menu

    def use_build(self, folder: str) -> None:
        try:
            builds.use(self.home, folder, emulator.MEMBER)
        except (builds.BuildError, OSError) as error:
            self.report(f"shadPS4 {folder} was not put in use: {error}", ok=False)
            return
        self.refresh()
        self.report(f"shadPS4 {folder} is in use.", kind=applog.CHANGE)

    def on_versions(self) -> None:
        """The version manager (core's BuildsDialog): every build installed and every build on GitHub."""
        home, fetch, unpack = self.home, self.fetch, self.unpack
        dialog = BuildsDialog("shadPS4", home, emulator.MEMBER, emulator.tested(), emulator.available,
                              lambda build: emulator.install_build(home, build, fetch, unpack=unpack), self,
                              pill=style.action_pill, running=self.shad_running, confirm=self.confirm)
        dialog.changed.connect(self.refresh)
        for table in (dialog.installed_table, dialog.remote_table):
            table.setAlternatingRowColors(False)
            Table.set_scale(table, self.scale or 1.0)   # as large as the window's own tables
        dialog.setMinimumSize(round(self.width() * 0.85), round(self.height() * 0.8))
        self.ask(dialog)
        self.refresh()

    def on_remove(self) -> None:
        if self.shad_running():                     # Windows keeps the files of a program that runs
            self.report("shadPS4 is running. Close it first, then remove it.", ok=False)
            return
        text = "The app removes every installed build. Its own folder stays, with your saves, settings and system modules."
        if self.in_steam:
            text += "\nThe old shortcuts in Steam do not start a game until you install shadPS4 again."
        if self.confirm(self, "Uninstall shadPS4?", text, "Uninstall"):
            emulator.remove(self.home)
            self.refresh()
            self.report("shadPS4 was removed.")

    def open_extract(self, pkg: str | list[str] | None = None) -> None:
        """The Extract PKG window, with *pkg* loaded (several: the first loaded, the rest queued); when it is open
        already, they go into it."""
        pkgs = [pkg] if isinstance(pkg, str) else list(pkg or [])
        if self.extract_dialog is not None:
            if pkgs:
                self.extract_dialog.open_pkgs(pkgs)
            self.extract_dialog.raise_()
            self.extract_dialog.activateWindow()
            return
        try:
            from .extract_dialog import ExtractDialog
        except ImportError as error:                    # cryptography missing: an install from before it
            self.report(f"Extract PKG needs the cryptography package ({error}). Install {APP_NAME} again through the "
                        "portal.", ok=False)
            return
        self.extract_dialog = ExtractDialog(self.store, self.folders, self, pkgs)
        try:
            self.extract_dialog.exec()
            extracted = self.extract_dialog.extracted
        finally:
            self.extract_dialog = None
        if extracted:
            self.refresh()
            self.note("Extract PKG extracted a package. The app looked for games again.")

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802 (Qt override)
        if any(url.toLocalFile().lower().endswith(".pkg") for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802 (Qt override)
        pkgs = [url.toLocalFile() for url in event.mimeData().urls() if url.toLocalFile().lower().endswith(".pkg")]
        if pkgs:
            event.acceptProposedAction()
            QTimer.singleShot(0, lambda: self.open_extract(pkgs))      # after the drop has ended

    def shadps4_command(self, *args: str) -> list[str]:
        """The build of shadPS4 in use, then *args* (emulator.command)."""
        return emulator.command(self.home, *args)

    def on_shadnet(self) -> None:
        self.refresh()
        if self.ask(ShadNetDialog(self.shad_home, self.config, self.users, self, self.shadnet_connect)):
            self.refresh()
            self.report("shadNet settings saved in shadPS4's own files.", kind=applog.CHANGE)

    def on_exit_shadps4(self) -> None:
        """Exit shadPS4 (owner, 22-11-2026): shadPS4 and everything it started end at once, with no question."""
        if self.shad_end():
            self.report("shadPS4 was ended.")
        else:
            self.report("shadPS4 was not running.")
        self.look()

    def on_open_shadps4(self) -> None:
        try:
            self.game_start(self.shadps4_command("-b"), cwd=self.start_folder())
        except (emulator.EmulatorError, OSError) as error:
            self.report(f"shadPS4 could not be started: {error}", ok=False)
            return
        self.note("shadPS4's own window was opened.", kind=applog.ACTION)

    def on_remove_game(self) -> None:
        """Delete on the Games page (owner, 03-11-2026: before deleting anything, let the user decide what to keep): a
        window lists what of the chosen game would go, a row each with its size, every row checked; unchecking keeps
        it, Delete marked deletes the rows still checked (read-only files too) off the window's thread, its Steam
        shortcut through Steam, and Cancel deletes nothing. The saves, the play time and the package stay."""
        game = self.chosen()
        if game is None:
            return
        if self.shad_running():
            self.report(RUNNING_REMOVE, ok=False)
            return
        items, why = library.removal_items(game, self.folders, self.games, str(game.eboot) in self.in_steam)
        if not items:
            self.report(why, ok=False)
            return
        if self.ask(KeepDialog(f"Remove {game.title}", items, self)) != QDialog.DialogCode.Accepted:
            self.report("Nothing was deleted.")
            return
        chosen = keep.chosen(items)
        kept = [item.label for item in items if not item.delete]
        paths = [path for item in chosen for path in item.paths]
        take_out = any(item.key == library.STEAM_ITEM for item in chosen)
        folder, closed, title = self.steam_dir, self.steam_closed, game.title

        def job() -> tuple[bool, str]:
            failed = keep.delete(paths)
            gone = [item.label for item in chosen if item.paths and not any(item.label.startswith(f.split(" (")[0])
                                                                                for f in failed)]
            if take_out and folder is not None:
                try:
                    closed(lambda: steam.write_shortcuts(folder, [shortcuts.removal(shortcuts.for_game(game))]))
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

    # --- Packages ---------------------------------------------------------------------------------------------

    def remove_package(self, package: extract.Package) -> None:
        """The keep window offers the .pkg file, also one that cannot be unpacked (a broken download); Delete marked
        deletes it, and Cancel deletes nothing."""
        title = package.title or package.title_id or package.path.stem
        items = [keep.Item(f"path:{package.path}", f"{package.path.name} (the package)", (package.path,))]
        if self.ask(KeepDialog(f"Remove {title}", items, self)) != QDialog.DialogCode.Accepted or not keep.chosen(items):
            self.report("Nothing was deleted.")
            return
        path = package.path

        def job() -> tuple[bool, str]:
            failed = keep.delete([path])
            if failed:
                return False, f"{title}: could not delete {', '.join(failed)}."
            return True, f"{title}: deleted {path.name} (the package)."
        self._start(f"Deleting {path.name}…", job)

    def unpacked(self) -> dict[str, Path]:
        """Each game's folder by its title ID, a game without its update before one with it in it."""
        ordered = sorted((g for g in self.games if g.title_id), key=lambda g: not g.patched)
        return {g.title_id: g.folder for g in ordered}

    def unpacked_packages(self) -> set[str]:
        """The packages unpacked whole (path|size|time): a kept one is no longer a waiting row while it is the same
        file (an update unpacked as a game of its own would be offered again)."""
        stored = self.store.qsettings.value(UNPACKED_KEY, [])
        stored = [stored] if isinstance(stored, str) else list(stored or [])
        return {s for s in stored if s}

    def remember_unpacked(self, paths: list[Path]) -> None:
        """The packages just unpacked whole kept, and those deleted or changed since forgotten."""
        if not paths and not self.store.qsettings.contains(UNPACKED_KEY):
            return
        still = {s for s in self.unpacked_packages() if _stamp(Path(s.rsplit("|", 2)[0])) == s}
        stamps = still | {stamp for stamp in map(_stamp, paths) if stamp}
        self.store.qsettings.setValue(UNPACKED_KEY, sorted(stamps))

    def on_remove_package(self) -> None:
        package = self.chosen_package()
        if package is not None and not self.worker.running:
            self.remove_package(package)

    def on_unpack(self) -> None:
        """Unpack, or Cancel while packages unpack."""
        if self.worker.running:
            if self.unpacking[0]:
                self.stopping = True
                self._update_buttons()
            return
        package = self.chosen_package()
        if package is not None:
            self.unpack_packages([package])

    def on_unpack_all(self) -> None:
        self.unpack_packages(list(self.waiting))

    def unpack_packages(self, packages: list[extract.Package]) -> None:
        """Unpack or Unpack all: one after the other off the window's thread, the games first, each update beside
        its game (an older one there replaced), the files counted on the page and its line. An update whose game
        still waits as a package waits for it, unless that game is unpacked in the same go."""
        if self.worker.running:
            return
        todo = sorted(packages, key=lambda p: extract.ORDER[p.category])
        if not todo:
            return
        unpacked = self.unpacked()
        games = {p.title_id for p in todo if p.category == "gd"}
        waiting_games = {p.title_id for p in self.waiting if p.category == "gd"}
        alone = next((p for p in todo if p.category == "gp" and p.title_id not in unpacked
                      and p.title_id in waiting_games and p.title_id not in games), None)
        if alone is not None:                           # its game first, or the update takes the game's folder
            self.report(f"{alone.title or alone.title_id} is an update. Unpack its game first, or choose Unpack all for "
                        "both.", ok=False)
            return
        log = self.log

        def progress(done: int, total: int) -> None:
            self.unpacking = (*self.unpacking[:2], (done, total))   # read by _show_unpacking on the window's thread

        def job() -> tuple[bool, str]:
            done: list[str] = []
            whole: list[extract.Package] = []
            failed: list[str] = []
            for n, package in enumerate(todo, 1):
                what = package.title or package.title_id or package.path.name
                self.unpacking = (f"Unpacking {what}, package {n} of {len(todo)}…" if len(todo) > 1 else
                                  f"Unpacking {what}…", package.path, (0, 0))
                folder, game = extract.place(package, unpacked)
                log.info(f"Unpack: {package.path} ({package.title_id}, {package.kind}) into {folder}.")
                try:
                    final, written, missing = extract.unpack(package, folder.parent, game is not None and
                                                             extract.has_entries(folder), progress, log.info,
                                                             beside=game, stop=lambda: self.stopping,
                                                             into=folder if extract.incomplete(folder) else None)
                except extract.Stopped:
                    self.unpacked_whole = whole
                    return True, (f"Unpacking {what} was stopped. The app removed what it had unpacked of it." +
                                  (f" {len(done)} of {len(todo)} package(s) unpacked." if done else ""))
                except extract.ExtractError as error:
                    failed.append(f"{what} ({error})")
                    continue
                if missing:
                    failed.append(f"{what} ({missing} of {written + missing} file(s) missing, {extract.ERRORS} in "
                                  f"{final.name} names them, and the package stays)")
                    continue
                if package.category == "gd":
                    unpacked[package.title_id] = final
                done.append(what)
                whole.append(package)
            self.unpacked_whole = whole
            text = (f"{done[0]} is unpacked." if len(todo) == 1 and done else
                    f"{len(done)} of {len(todo)} package(s) unpacked.")
            if failed:
                text += " Not done: " + "; ".join(failed) + "."
            return not failed, text
        self.unpacked_whole = []
        self.unpacking = ("Unpacking…", None, (0, 0))
        self.stopping = False
        self._start(f"Unpacking {len(todo)} package(s)…" if len(todo) > 1 else
                    f"Unpacking {todo[0].title or todo[0].path.name}…", job)
        self.progress_timer.start()

    def _show_unpacking(self) -> None:
        """While packages unpack: which one, and its files done (a large game takes minutes). Not while another window
        has the focus."""
        if not self.worker.running:
            self.progress_timer.stop()
        elif self.active:
            stage, _path, (done, total) = self.unpacking
            self.doing = stage + (f" {done} of {total} files." if total else "")
            self._show_packages()
            self._show_hint()

    def _packages_unpacked(self) -> None:
        """After Unpack: the packages unpacked whole remembered, and offered for deletion (a package takes as much
        room as its game; the user decides what to keep, owner 01-11-2026)."""
        whole, self.unpacked_whole = self.unpacked_whole, []
        if not whole:
            return
        self.remember_unpacked([package.path for package in whole])
        self.refresh()
        items = [keep.Item(f"path:{package.path}", f"{package.path.name} ({package.title or package.title_id})",
                           (package.path,)) for package in whole]
        dialog = KeepDialog("Delete the packages?", items, self,
                            lead="These packages are unpacked. You do not need them to play. Uncheck what you want to "
                                 "keep. Nothing is deleted before you press Delete marked.")
        if self.ask(dialog) != QDialog.DialogCode.Accepted:
            self.note("The packages were kept.")
            return
        failed = keep.delete([path for item in keep.chosen(items) for path in item.paths])
        self.refresh()
        self.report(f"Packages deleted.{' Not deleted: ' + ', '.join(failed) + '.' if failed else ''}", not failed)

    # --- Games ------------------------------------------------------------------------------------------------

    def on_start_game(self) -> None:
        """Start (owner, 29-11-2026, as BC-250 KytyPS5 Manager's): the chosen game started in the app's play
        mode (shortcuts.command), by core's processes.start. Off the window's thread, the line says the game runs once shadPS4 does."""
        game = self.chosen()
        if game is None:
            self.report(NO_GAME, ok=False)
            return
        if self.worker.running:
            self.report(BUSY, ok=False)
            return
        if not self.version:
            self.report(NOT_INSTALLED, ok=False)
            return
        if self.shad_running():
            self.report(RUNNING_START, ok=False)
            return
        command = shortcuts.command(game)
        start, started, title = self.game_start, self.shad_running, game.title

        def job() -> tuple[bool, str]:
            try:
                start(command)
            except OSError as error:
                return False, f"{title} was not started: {error}"
            for _ in range(START_WAIT):
                if started():
                    return True, f"{title} runs."
                time.sleep(1)
            return False, (f"{title} did not start within {START_WAIT} seconds. shadPS4's log on the Logs page "
                           "says why.")
        self._start_aside(f"Starting {title}…", job)

    def _start_aside(self, text: str, job: Callable[[], tuple[bool, str]]) -> None:
        """A game started off the window's thread, with the window out of its way."""
        def start() -> tuple[bool, str]:
            ok = False
            try:
                ok, said = job()
                return ok, said
            finally:
                self.started = ok
        self.started = None
        self._start(text, start)
        self.step_aside()

    def open_screens(self) -> popups.Menu | None:
        """How the chosen game fills the screen (owner, 29-11-2026: full-screen mode): in shadPS4's own full screen, as a
        borderless window that fills the screen, or in a window; kept in the game's own settings in shadPS4."""
        game = self.chosen()
        if game is None:
            return None
        menu, now = popups.Menu(self, symbols=False), self.screens.get(str(game.eboot))
        for screen, text in userdata.SCREENS.items():
            menu.add(None, text, partial(self.set_screen, game, screen), on=screen == now)
        menu.open_under(self.screen_button)
        return menu

    def set_screen(self, game: Game, screen: str) -> None:
        if self.shad_running():
            self.report(RUNNING, ok=False)
            return
        try:
            userdata.write_screen(userdata.game_config(self.shad_home, game.config_id), screen)
        except userdata.UserDataError as error:
            self.report(f"{game.title}'s screen was not changed: {error}", ok=False)
            return
        self.screens[str(game.eboot)] = screen
        self._show_games()
        self.report(f"{game.title}: {userdata.SCREENS[screen]}.", kind=applog.CHANGE)

    def on_clean_steam(self) -> None:
        """Clean up Steam (owner, 26-12-2026): every shortcut this app made goes out of Steam, with its artwork.
        The games and the other shortcuts stay."""
        if self.steam_dir is None or not self.shortcuts or self.worker.running:
            return
        count = _several(self.shortcuts, "shortcut", "shortcuts")
        text = f"The app takes {count} out of Steam. Your games stay, and Win Game Loader starts them."
        if self.steam_running():
            text += "\nSteam closes for the change and starts again."
        if not self.confirm(self, "Clean up Steam?", text, "Clean up"):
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
        if self.worker.running and not self.confirm(self, "Close while the app is still busy?", "A download, an unpacking "
                                                    "or a change to Steam is still running.", "Close anyway"):
            event.ignore()
            return
        self.stopping = True                            # an unpacking stops after the file it writes
        self.progress_timer.stop()
        for checker in (self.worker, self.release_check, self.shadnet_check):
            checker.stop()
        self.pads.close()
        self.store.sync()
        super().closeEvent(event)
