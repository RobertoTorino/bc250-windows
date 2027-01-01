# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, in core's full-screen template (owner, 22-12-2026), on three pages:

  Games      every Steam game, looked through in the background for an AMD FSR 3.1 DLL. The buttons work on the chosen
             game: run it with HelixSR, put HelixSR in, and choose where it goes in.
  Installed  the games HelixSR is in, with their state: update, remove, open the folder, forget.
  Setup      HelixSR on this PC and its latest release: download and build it, or import a release.

All file work is backend.py's and the download and the build are acquire.py's. Both are started here, after a question
where a game's files change."""

from __future__ import annotations

import logging
import os
import re
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

from PyQt6.QtCore import QElapsedTimer, Qt, QTimer
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QFileDialog, QLabel, QPlainTextEdit, QTableWidgetItem, QVBoxLayout,
    QWidget,
)

from bc250_core import SUITE_MANUAL_URL, applog, upstream
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, Output, Page, PagedWindow, StateButton, Table, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import open_path, private
from bc250_core.theme import STATE_COLORS, muted
from bc250_core.widgets import about, accent, current_theme

from . import APP_NAME, DEPLOYMENTS_FILE, HELIXSR_URL, INFO, PAYLOAD_DIR, __version__, backend, plain_tooltip
from .acquire import (
    DLSS_DLL, HELIXSR_DATA_DIR, NGX_DIR, NGX_NAME, WORK_DIR, DlssFinder, SetupOutcome, SetupRequest, SetupWorker,
    UpdateChecker, UpdateStatus, latest_work_release, pinned_dlss_sha, version_tuple,
)
from .backend import MODE_REPLACE, MODE_SCALER, OLDER, Deployment, DeploymentStore, GameDll, GameScan, HelixError
from .scanner import GameScanner

GAMES, INSTALLED, SETUP = range(3)              # the pages
NONE = "—"
WARN = STATE_COLORS["warn"]
WIKI_URL = f"{SUITE_MANUAL_URL}apps/upscaler/"
WAYS = {MODE_REPLACE: "FSR 3.1 DLL", MODE_SCALER: "HelixSR Scaler"}
HINTS = ("In the game, choose AMD FSR. With HelixSR Scaler, choose DLSS.",
         "The games HelixSR is in. The app keeps each game's own file.",
         "The build runs once per HelixSR release.")
GET_FIRST = "HelixSR is not on this PC yet. Get it on the Setup page."
LINES = 4000                                    # of the setup's output that are kept
LOG_LINES = 20                      # of a setup that failed, in the app's log
STEPS = re.compile(r"(\d+) ?(?:/|of) ?(\d+)")   # "412 of 664" in the builder's output

Way = str | Path                                # MODE_REPLACE, MODE_SCALER, or the one DLL to replace
Line = Sequence[tuple[str, str | None]]         # a row of a table: the text and the color of each cell


def about_text(payload_dir: Path, deployments_file: Path, work_dir: Path, helix_data: Path) -> str:
    """The info symbol's: what the app does and where its files are, the user's folders by their names."""
    return (f"Puts <a href='{HELIXSR_URL}'>HelixSR</a> into games. Keeps track of where it put HelixSR.<br><br>"
            "<b>FSR 3.1 DLL</b>: this way is for games with FSR 3.1. HelixSR takes the place of the game's own FSR "
            "3.1 DLL. The app keeps the game's DLL beside it.<br><br>"
            "<b>HelixSR Scaler</b>: this way is for games with only DLSS, XeSS or FSR 2. Insert opens its menu in the "
            "game. It needs the network that Get HelixSR builds from NVIDIA's DLSS file. That network stays on this "
            "PC.<br><br>"
            f"<b>HelixSR</b>: {private(payload_dir)}<br><b>The list of games</b>: {private(deployments_file)}<br>"
            f"<b>Downloads</b>: {private(work_dir)}<br><b>Python and the shader compiler</b>: {private(helix_data)}"
            f"<br><br><a href='{WIKI_URL}'>{APP_NAME} in the wiki</a><br><br>License: GPL-3.0-or-later.")


def message(title: str, text: str, parent: QWidget) -> QDialog:
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dialog.accept)
    layout = QVBoxLayout(dialog)
    layout.addWidget(label)
    layout.addWidget(buttons)
    return dialog


def _show(button: StateButton, word: str, caption: str, color: str | None = None) -> None:
    """Only what changed is painted again."""
    if button.text() != word:
        button.setText(word)
        button.setAccessibleName(f"{word}, {caption}")
        button.update()
    button.show_state(caption, color)


def _enable(button: ActionButton, reason: str, tooltip: str) -> None:
    """Muted while there is a *reason* against it, which its tooltip then gives."""
    button.setEnabled(not reason)
    button.setToolTip(reason or tooltip)


def _date(published: str) -> str:
    """GitHub's 2026-11-17 as 17-11-2026."""
    return "-".join(reversed(published.split("-")))


def _several(count: int, what: str) -> str:
    return f"{count} {what}" if count == 1 else f"{count} {what}s"


class ListTable(Table):
    """A table of games. *keys* are what its rows stand for; the chosen one stays chosen when the rows change."""

    def __init__(self, columns: Sequence[str]) -> None:
        super().__init__(columns, wide=0)
        self.setMinimumHeight(1)                    # it gives way first in a low window
        self.keys: list[object] = []
        self.lines: list[tuple[Line, str]] = []
        self.picked = False                         # until then the first row is the chosen one
        self.itemSelectionChanged.connect(self._pick)

    def _pick(self) -> None:
        self.picked = True

    def chosen(self) -> object | None:
        row = self.currentRow()
        return self.keys[row] if 0 <= row < len(self.keys) else None

    def choose(self, key: object) -> None:
        if key in self.keys:
            self.selectRow(self.keys.index(key))

    def show_lines(self, keys: Sequence[object], lines: Sequence[tuple[Line, str]]) -> None:
        """Each of *lines* is its cells and its tooltip. Nothing is painted while they are the same."""
        if list(keys) == self.keys and list(lines) == self.lines:
            return
        chosen = self.chosen() if self.picked else None
        self.blockSignals(True)
        self.keys, self.lines = list(keys), list(lines)
        self.setRowCount(len(lines))
        for y, (cells, tooltip) in enumerate(lines):
            for x, (text, color) in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setToolTip(plain_tooltip(tooltip))
                if color:
                    item.setForeground(QColor(color))
                self.setItem(y, x, item)
        if self.keys:
            self.selectRow(self.keys.index(chosen) if chosen in self.keys else 0)
        self.blockSignals(False)


class MainWindow(PagedWindow):
    FULL_WIDTH = 1880

    def __init__(self, payload_dir: Path = PAYLOAD_DIR, deployments_file: Path = DEPLOYMENTS_FILE,
                 work_dir: Path = WORK_DIR, helix_data: Path = HELIXSR_DATA_DIR, check_updates: bool | None = None,
                 ask: Callable[[QDialog], int] = popups.ask, confirm: Callable[..., bool] = popups.confirm):
        super().__init__(INFO, WIKI_URL)
        self.payload_dir, self.work_dir, self.helix_data = payload_dir, work_dir, helix_data
        self.ask, self.confirm = ask, confirm       # show a dialog; tests set them
        self.store = DeploymentStore(deployments_file)
        self.payload = backend.payload_status(payload_dir)
        self.states: dict[str, tuple[str, str]] = {}    # of each deployment, by its path
        self.libraries: list[Path] = []
        self.app_ids: dict[Path, str] = {}              # Steam game folder -> AppID
        self.scans: dict[Path, GameScan | None] = {}    # None: not looked through yet
        self.checking: set[Path] = set()                # being looked through (again)
        self.ways: dict[Path, Way] = {}                 # where HelixSR goes in, when chosen by hand
        self.added: list[Path] = []                     # games from another folder
        self.scanner: GameScanner | None = None
        self.scan_pending: list[Path] = []
        self.updates: UpdateStatus | None = None
        self.asking = False                             # GitHub, for the latest release
        self.dlss: Path | None = None                   # the DLSS file for the build; None: from NVIDIA
        self.built: Path | None = None                  # the release built in the work folder
        self.worker: SetupWorker | None = None
        self.finder: DlssFinder | None = None
        self.stage, self.percent = "", ""               # the setup's step, and how far it is
        self.output: list[str] = []
        self.downloads: dict[str, tuple[int, int]] = {}
        self.took = QElapsedTimer()
        self.clock = QTimer(self, interval=1000)
        self.clock.timeout.connect(self._second)
        self.checker = UpdateChecker(self)
        self.checker.finished.connect(self.updates_checked)

        self.set_pages(Page("Games", self._symbols(), self._games_page(), HINTS[GAMES]),
                       Page("Installed", self._symbols(), self._installed_page(), HINTS[INSTALLED]),
                       Page("Setup", self._symbols(), self._setup_page(), HINTS[SETUP]))

        last = Path(self.settings.value("deploy/last_game", "", type=str) or "?")
        if last.is_dir():
            self.added.append(last)
        built = latest_work_release(self.work_dir)
        if built is not None and backend.network_embedded(built / NGX_DIR / NGX_NAME):
            self.built = built
        self.read_steam()
        self.refresh()
        if self.settings.value("updates/check_on_start", True, type=bool) if check_updates is None else check_updates:
            self.check_for_updates()

    # ------------------------------------------------------------------ the pages
    def _symbols(self) -> list[QWidget]:
        again = SymbolButton(glyphs.refresh, "Look through the games again")
        again.clicked.connect(lambda: self.read_again())
        folder = SymbolButton(glyphs.folder, "Open a folder of the app")
        folder.clicked.connect(lambda: self.open_folders(folder))
        text = about_text(self.payload_dir, self.store.path, self.work_dir, self.helix_data)
        return [again, folder, InfoSymbol(about(APP_NAME, __version__, text))]

    @staticmethod
    def _button(word: str, caption: str, action: Callable[[], object], tooltip: str = "") -> StateButton:
        button = StateButton(word, caption, tooltip)
        button.clicked.connect(lambda: action())
        return button

    def _games_page(self) -> QWidget:
        self.run_button = self._button("Run", "With HelixSR", self.run_game)
        self.install_button = self._button("Install", "Keeps the game's own file", self.install)
        self.way_button = self._button(WAYS[MODE_REPLACE], "Where HelixSR goes in", self.open_ways)
        self.other_button = self._button("Another folder", "A game from another store", self.choose_folder,
                                         "The folder of a game that is not in Steam. The app remembers the last one.")
        self.games = ListTable(("Game", "HelixSR now", "Goes in through"))
        self.games.itemSelectionChanged.connect(self._show_game)
        self.games.itemDoubleClicked.connect(lambda _item: self.run_game())
        self.games.activated.connect(lambda _index: self._to_first(self.run_button, self.install_button,
                                                                   self.way_button))
        return rows((self.run_button, self.install_button, self.way_button, self.other_button), rest=self.games)

    def _installed_page(self) -> QWidget:
        self.update_button = self._button("Update", "", self.update_older)
        self.remove_button = self._button("Remove", "Puts the game's file back", self.remove_chosen)
        self.open_button = self._button("Open folder", "Of this game", self.open_chosen)
        self.forget_button = self._button("Forget", "Leaves the game as it is", self.forget_chosen)
        self.installed = ListTable(("Game", "State", "HelixSR", "Goes in through"))
        self.installed.activated.connect(lambda _index: self._to_first(self.remove_button))
        return rows((self.update_button, self.remove_button, self.open_button, self.forget_button), rest=self.installed)

    def _setup_page(self) -> QWidget:
        self.here_box, self.latest_box = ValueBox("HelixSR on this PC"), ValueBox("Latest release")
        self.network_box, self.vulkan_box = ValueBox("Scaler network"), ValueBox("Vulkan kernels")
        self.get_button = self._button("Get HelixSR", "Downloads and builds", self.get_or_cancel)
        self.import_button = self._button("Import", "A release you have", self.open_imports,
                                          "A HelixSR release you downloaded, or the one that was built on this PC")
        self.dlss_button = self._button("From NVIDIA", "The DLSS file for the build", self.open_dlss_files)
        self.check_button = self._button("Check now", "Asks GitHub", self.check_by_hand,
                                         "Asks GitHub for the latest HelixSR release")
        self.vulkan_button = self._button("", "", partial(self.switch, "setup/vulkan", False), "Vulkan games then "
                                          "run HLX DLSS in Vulkan, not through HelixSR Scaler's DirectX 12 bridge. The "
                                          "build takes longer.")
        self.auto_button = self._button("", "", partial(self.switch, "updates/check_on_start", True), "One small "
                                        "request to GitHub each time the app opens")
        self.text = Output()
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.text.setMinimumHeight(1)
        return rows((self.here_box, self.latest_box, self.network_box, self.vulkan_box),
                    (self.get_button, self.import_button, self.dlss_button, self.check_button),
                    (self.vulkan_button, self.auto_button), rest=self.text)

    @staticmethod
    def _to_first(*buttons: QWidget) -> None:
        """Enter or A on a game: on to the first of *buttons* that can do something."""
        for button in buttons:
            if button.isEnabled():
                button.setFocus()
                return

    def open_page(self, number: int) -> None:
        super().open_page(number)
        self._show_hint()
        if number == SETUP:
            self._show_text()

    def _show_hint(self) -> None:
        hint = HINTS[self.page]
        if self.page == GAMES:
            if not self.scans:
                hint = "No Steam library found on this PC. Another folder takes a game from anywhere."
            elif self.checking:
                hint = f"Looking through the games, {len(self.scans) - len(self.checking)} of {len(self.scans)} done."
            elif not self.payload.ready:
                hint = GET_FIRST
        elif self.page == INSTALLED and not self.store.items:
            hint = "HelixSR is in no game yet."
        if hint != self.hint:
            self.hint = hint
            self.show_message()

    def tell(self, title: str, text: str, level: int = logging.ERROR) -> None:
        applog.shown(f"{title}: {text}", level)
        self.ask(message(title, private(text), self))

    # ------------------------------------------------------------------ what there is now
    def look(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        self.payload = backend.payload_status(self.payload_dir)
        self.states = {dep.path: backend.deployment_state(dep, self.payload_dir) for dep in self.store.items}
        self._show_games()
        self._show_installed()
        self._show_setup()
        self._show_hint()

    def read_again(self) -> None:
        self.say("")
        self.read_steam()
        self.refresh()

    # ------------------------------------------------------------------ the Games page
    def read_steam(self) -> None:
        self.libraries = backend.steam_libraries()
        self.app_ids = backend.steam_app_ids(self.libraries)
        found = [game for game in backend.steam_games(self.libraries) if not backend.is_steam_tool(game)]
        found += [game for game in self.added if game not in found]
        self.scans = {game: self.scans.get(game) for game in found}
        self.checking &= set(found)
        self.scan(found)

    def scan(self, games: Sequence[Path]) -> None:
        """Look through *games* in the background; while a scan runs, they wait for the next one."""
        games = [game for game in games if game in self.scans]
        if not games:
            return
        self.checking |= set(games)
        self._show_games()
        self._show_hint()
        if self.scanner is not None:
            self.scan_pending += [game for game in games if game not in self.scan_pending]
            return
        self.scanner = GameScanner([(game, self.app_ids.get(game, "")) for game in games], self.payload_dir, self)
        self.scanner.scanned.connect(self._scanned)
        self.scanner.finished.connect(self._all_scanned)
        self.scanner.start()

    def _scanned(self, scan: GameScan) -> None:
        if scan.folder in self.scans:
            self.scans[scan.folder] = scan
            self.checking.discard(scan.folder)
            self._show_games()
            self._show_hint()

    def _all_scanned(self) -> None:
        scanner, self.scanner = self.scanner, None
        if scanner is not None:
            scanner.wait()
            scanner.deleteLater()
        pending, self.scan_pending = self.scan_pending, []
        if not pending:
            with_it = sum(any(dll.deployed for dll in scan.dlls) for scan in self.scans.values() if scan is not None)
            applog.shown(f"Games looked through: {len(self.scans)}, with HelixSR: {with_it}")
        self.scan(pending)

    def game_of(self, location: Path) -> Path | None:
        """The listed game folder *location* is in, if any."""
        return next((game for game in self.scans if location == game or game in location.parents), None)

    def scan_game_of(self, *locations: Path) -> None:
        self.scan([game for game in dict.fromkeys(map(self.game_of, locations)) if game is not None])

    def way(self, game: Path) -> Way:
        """Where HelixSR goes in: as chosen, else where it is, else the FSR 3.1 DLL when the game has one."""
        chosen, scan = self.ways.get(game), self.scans.get(game)
        if chosen is not None:
            return chosen
        if self.store.find(game) is not None:
            return MODE_SCALER
        return MODE_REPLACE if scan is None or scan.usable else MODE_SCALER

    def dlls(self, game: Path) -> list[GameDll]:
        """The DLLs HelixSR takes the place of."""
        scan, way = self.scans.get(game), self.way(game)
        if scan is None or way == MODE_SCALER:
            return []
        return [dll for dll in scan.dlls if dll.path == way] if isinstance(way, Path) else scan.targets()

    def _now(self, game: Path) -> tuple[str, str | None]:
        """What HelixSR is in *game*, and the color to say it in."""
        scan, dep = self.scans.get(game), self.store.find(game)
        if dep is not None:
            kind, state = self.states.get(dep.path, ("ok", ""))
            name = f"HelixSR Scaler {dep.helixsr_version}".strip()
            if kind == "ok":
                return name, None
            return (f"{name}, older" if state == OLDER else f"HelixSR Scaler: {state.lower()}"), WARN
        if scan is None:
            return "Looking…", muted(current_theme())
        kind = scan.state()[0]
        if kind == "ok":
            return f"HelixSR {self.payload.version}".strip(), None
        if kind == "bad":
            return "The game put its own DLL back", WARN
        if kind != "warn":
            return "Not installed", None if scan.usable else muted(current_theme())
        found = [self.store.find(dll.path) for dll in scan.targets() if not dll.matches_payload]
        version = next((dep.helixsr_version for dep in found if dep is not None and dep.helixsr_version), "")
        if not version:
            return "Another HelixSR build", WARN
        newer = backend.version_key(version) > backend.version_key(self.payload.version) > ()
        return f"HelixSR {version}, {'newer' if newer else 'older'}", WARN

    def _show_games(self) -> None:
        def order(game: Path) -> tuple[int, str]:
            scan = self.scans[game]
            return 1 if scan is None else 0 if scan.usable else 2, game.name.lower()

        dim, lines = muted(current_theme()), []
        games = sorted(self.scans, key=order)
        for game in games:
            scan = self.scans[game]
            color = None if scan is not None and scan.usable else dim
            way = MODE_SCALER if self.way(game) == MODE_SCALER else MODE_REPLACE
            lines.append((((game.name, color), self._now(game), (NONE if scan is None else WAYS[way], color)),
                          private(game)))
        self.games.show_lines(games, lines)
        self._show_game()

    def _why_not(self, game: Path | None) -> str:
        """Why HelixSR cannot go into *game* now; "" when it can."""
        if game is None:
            return "Choose a game in the list."
        if not self.payload.ready:
            return GET_FIRST
        if self.scans[game] is None or game in self.checking:
            return "The app is looking through the game's folder."
        if self.way(game) == MODE_SCALER:
            return "" if self.payload.scaler else ("HelixSR Scaler needs its network. Get HelixSR on the Setup page "
                                                   "builds it.")
        return "" if self.dlls(game) else "The game has no FSR 3.1 DLL. Choose HelixSR Scaler."

    def _in_place(self, game: Path) -> bool:
        if self.way(game) != MODE_SCALER:
            return all(dll.matches_payload for dll in self.dlls(game))
        dep = self.store.find(game)
        return dep is not None and self.states.get(dep.path, ("", ""))[0] == "ok"

    def _show_game(self) -> None:
        """The buttons, for the chosen game."""
        game = self.games.chosen()
        why = self._why_not(game)
        _enable(self.install_button, why or ("HelixSR is in this game already." if self._in_place(game) else ""),
                "Puts HelixSR into the game. Remove, on the Installed page, puts the game's own file back.")
        _enable(self.run_button, why or ("" if self.app_ids.get(game) else "Not a Steam game. Start it yourself."),
                "Puts HelixSR in where it is missing or older. Then it starts the game through Steam. A double click "
                "does the same.")
        way = MODE_REPLACE if game is None else self.way(game)
        _show(self.way_button, WAYS[MODE_SCALER if way == MODE_SCALER else MODE_REPLACE], "Where HelixSR goes in")
        self.way_button.setEnabled(game is not None and self.scans[game] is not None)
        self.way_button.setToolTip(plain_tooltip(
            "\n".join(str(dll.path.relative_to(game)) for dll in self.dlls(game)) if game else "") if way != MODE_SCALER
            else "Next to the game's .exe, for games with DLSS, XeSS or FSR 2")

    def open_ways(self) -> popups.Menu | None:
        game = self.games.chosen()
        if game is None:
            return None
        scan, now = self.scans[game], self.way(game)
        menu = popups.Menu(self, symbols=False)
        if scan is not None and scan.usable:
            menu.add(None, WAYS[MODE_REPLACE], partial(self.set_way, game, MODE_REPLACE), on=now == MODE_REPLACE)
            if len(scan.dlls) > 1:                  # only one of them, chosen by hand
                for dll in scan.dlls:
                    menu.add(None, f"Only {dll.path.relative_to(game)}", partial(self.set_way, game, dll.path),
                             on=now == dll.path)
        menu.add(None, WAYS[MODE_SCALER], partial(self.set_way, game, MODE_SCALER), on=now == MODE_SCALER)
        unlisted = [dll for dll in scan.dlls if dll.deployed and self.store.find(dll.path) is None] if scan else []
        if unlisted:                                # put in by hand, or forgotten: not on the Installed page
            menu.add(None, "Take HelixSR out", partial(self.remove, [dll.path for dll in unlisted], MODE_REPLACE))
        menu.open_under(self.way_button)
        return menu

    def set_way(self, game: Path, way: Way) -> None:
        self.ways[game] = way
        applog.change(f"Where HelixSR goes into {self._name(game)}: "
                      f"{WAYS[way] if way in (MODE_REPLACE, MODE_SCALER) else Path(way).name}")
        self._show_games()

    def choose_folder(self) -> None:
        start = str(self.libraries[0] / "common") if self.libraries else str(Path.home())
        path = QFileDialog.getExistingDirectory(self, "Game folder", start)
        if path:
            self.add_folder(Path(path))

    def add_folder(self, folder: Path) -> None:
        applog.action(f"Another folder: {folder}")
        game = self.game_of(folder)
        if game is None:
            game = folder
            self.added.append(folder)
            self.scans[folder] = None
            self.settings.setValue("deploy/last_game", str(folder))
            self.scan([folder])
        self.games.choose(game)
        self.games.setFocus()

    def _name(self, path: Path) -> str:
        return backend.game_name(path, self.libraries)

    def install(self) -> None:
        game = self.games.chosen()
        if game is None or not self.install_button.isEnabled():
            return
        applog.action(f"Install HelixSR in {self._name(game)}")
        if self.put_in(game):
            said = "choose DLSS" if self.way(game) == MODE_SCALER else "choose AMD FSR"
            self.say(f"HelixSR is in {self._name(game)}. In the game, {said}.")

    def run_game(self) -> None:
        """HelixSR goes in where it is missing, older or replaced by the game's own DLL. Then Steam starts the game."""
        game = self.games.chosen()
        if game is None or not self.run_button.isEnabled():
            return
        applog.action(f"Run {self._name(game)} with HelixSR")
        if not (self._ready_to_run(game) or self.put_in(game)):
            return
        link = f"steam://rungameid/{self.app_ids[game]}"
        try:
            os.startfile(link)                      # Steam's own link handler starts the game
        except OSError as exc:
            self.tell("The game did not start", f"{link}\n{exc}")
            return
        self.say(f"Starting {self._name(game)} through Steam.")

    def _ready_to_run(self, game: Path) -> bool:
        dep = self.store.find(game) if self.way(game) == MODE_SCALER else None
        newer = dep is not None and self.states.get(dep.path, ("", ""))[1] == "Newer build"
        return not backend.game_running(game) and (newer or self._in_place(game))

    def put_in(self, game: Path) -> bool:
        """HelixSR into *game*; whether it is in. Nothing changes while the game runs."""
        if backend.game_running(game):
            self.tell(f"{self._name(game)} is running", "Close the game first. HelixSR goes in before the game starts.",
                      logging.WARNING)
            return False
        done = self._put_scaler_in(game) if self.way(game) == MODE_SCALER else self._put_dll_in(game)
        if done is not None:
            self.refresh()
            self.scan([game])
        return bool(done)

    def _put_dll_in(self, game: Path) -> bool | None:
        """Whether it went in; None when the user said no."""
        name, dlls = self._name(game), [dll for dll in self.dlls(game) if not dll.matches_payload]
        fresh = [dll for dll in dlls if not dll.deployed]
        if fresh and not self.confirm(
                self, f"Put HelixSR into {name}?", "It takes the place of:<br>" +
                "<br>".join(private(dll.path) for dll in fresh) +
                "<br><br>The app keeps the game's own file as .original.dll. Remove puts it back.", "Put it in"):
            return None
        try:
            for dll in dlls:
                backend.update_deployment(Deployment(str(dll.path), MODE_REPLACE, name), self.payload_dir)
                self.store.record(dll.path, MODE_REPLACE, name, self.payload.version)
                applog.change(f"HelixSR {self.payload.version} is in {name}: {dll.path.name}")
        except (HelixError, OSError) as exc:
            self.tell("HelixSR did not go in", str(exc))
            return False
        return True

    def _put_scaler_in(self, game: Path) -> bool | None:
        """With HelixSR's own installer, the bridge. The same answer as _put_dll_in()."""
        name = self._name(game)
        if not self.confirm(self, f"Put HelixSR Scaler into {name}?",
                            f"It goes next to the game's .exe in:<br>{private(game)}<br><br>The app keeps the game's "
                            "own files it replaces in HelixSR-Scaler-backup. Remove puts them back.", "Put it in"):
            return None
        try:
            answer = self._bridge(lambda: backend.scaler_install(game, self.payload_dir))
        except (HelixError, OSError) as exc:
            self.tell("HelixSR Scaler did not go in", str(exc))
            return False
        dep = self.store.record(game, MODE_SCALER, name, self.payload.version)
        dep.target = str((answer.get("game") or {}).get("exe_folder") or "")
        self.store.save()
        applog.change(f"HelixSR Scaler {self.payload.version} is in {name}")
        said = [str(line) for line in answer.get("messages") or []]
        self.tell("HelixSR Scaler is in", "\n".join(
            [*said, "", "In the game, choose DLSS. Insert opens HelixSR Scaler's menu."]).strip(), logging.INFO)
        return True

    def _bridge(self, job: Callable[[], dict]) -> dict:
        """A call of HelixSR's bridge, which looks through the games first: a few seconds with the wait cursor."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.say("HelixSR's installer is working…")
        self.message.repaint()
        try:
            return job()
        finally:
            QApplication.restoreOverrideCursor()
            self.say("")

    # ------------------------------------------------------------------ the Installed page
    def _show_installed(self) -> None:
        deps = sorted(self.store.items, key=lambda dep: (self.states[dep.path][0] == "ok", dep.game.lower(), dep.path))
        lines = []
        for dep in deps:
            kind, state = self.states[dep.path]
            when = f"\nPut in {dep.deployed_at.replace('T', ' ')}" if dep.deployed_at else ""
            lines.append((((dep.game, None), (state, None if kind == "ok" else WARN),
                           (dep.helixsr_version or NONE, None), (WAYS.get(dep.mode, dep.mode), None)),
                          private(dep.path) + when))
        self.installed.show_lines([dep.path for dep in deps], lines)
        older = len(self._older())
        _show(self.update_button, "Update", _several(older, "older game") if older else "No older games")
        _enable(self.update_button, "" if older else "There is nothing to update now.",
                "Puts the HelixSR on this PC into every game with an older one, or with its own DLL back")
        for button, tooltip in ((self.remove_button, "Takes HelixSR out of the game and puts the game's own file back"),
                                (self.open_button, "The folder HelixSR is in"),
                                (self.forget_button, "Takes the game off this list. For a game that is gone already.")):
            _enable(button, "" if deps else "HelixSR is in no game yet.", tooltip)

    def _older(self) -> list[Deployment]:
        """The games with an older HelixSR, or with the game's own DLL back."""
        return [dep for dep in self.store.items if backend.needs_update(dep, self.payload_dir)] if self.payload.ready \
            else []

    def update_older(self, ask: bool = False) -> None:
        """*ask*: after a build, only when there are such games and the user agrees."""
        deps = self._older()
        if not deps or (ask and not self.confirm(
                self, "Update the older games?", "These games have an older HelixSR, or their own DLL back:<br>" +
                "<br>".join(dep.game for dep in deps), "Update")):
            return
        applog.action(f"Update {_several(len(deps), 'older game')}")
        done, skipped = [], []
        for dep in deps:
            game = self.game_of(dep.location)
            if game is not None and backend.game_running(game):
                skipped.append(f"{dep.game} is running. Close it first.")
                continue
            try:
                if dep.mode == MODE_SCALER:
                    self._bridge(partial(backend.scaler_install, dep.location, self.payload_dir))
                else:
                    backend.update_deployment(dep, self.payload_dir)
            except (HelixError, OSError) as exc:
                skipped.append(f"{dep.game}: {exc}")
                continue
            self.store.record(dep.location, dep.mode, dep.game, self.payload.version)
            applog.change(f"HelixSR {self.payload.version} is in {dep.game}")
            done.append(dep.location)
        self.refresh()
        self.scan_game_of(*done)
        if skipped:
            self.tell("Not every game was updated", "\n".join(skipped))
        if done:
            self.say(f"HelixSR {self.payload.version} went into {_several(len(done), 'game')}.")

    def chosen(self) -> Deployment | None:
        path = self.installed.chosen()
        return next((dep for dep in self.store.items if dep.path == path), None)

    def remove_chosen(self) -> None:
        dep = self.chosen()
        if dep is not None:
            self.remove([dep.location], dep.mode)

    def remove(self, locations: Sequence[Path], mode: str) -> None:
        name = self._name(locations[0])
        where = "<br>".join(private(path) for path in locations)
        facts = ("The app deletes HelixSR's files. The game's own DLL gets its name back:" if mode == MODE_REPLACE else
                 "The app removes HelixSR Scaler. The game's own files come back:") + f"<br>{where}"
        if not self.confirm(self, f"Take HelixSR out of {name}?", facts, "Remove"):
            return
        try:
            for location in locations:
                if mode == MODE_SCALER:
                    dep = self.store.find(location)
                    exe = Path(dep.target) if dep is not None and dep.target else None
                    self._bridge(partial(backend.scaler_remove, location, self.payload_dir, exe_folder=exe))
                else:
                    backend.remove(location, self.payload_dir)
                self.store.forget(location)
                applog.change(f"HelixSR is out of {name}")
        except (HelixError, OSError) as exc:
            self.tell("HelixSR could not be taken out", str(exc))
        else:
            self.say(f"{name} has its own files back.")
        self.refresh()
        self.scan_game_of(*locations)

    def open_chosen(self) -> None:
        dep = self.chosen()
        if dep is not None and not open_path(dep.folder):
            self.say(f"The app could not open {private(dep.folder)}.", logging.ERROR)

    def forget_chosen(self) -> None:
        dep = self.chosen()
        if dep is not None:
            self.store.forget(dep.location)
            self.refresh()
            self.say(f"{dep.game} is off the list. Its files are as they were.")

    # ------------------------------------------------------------------ the Setup page
    def switch(self, key: str, default: bool) -> None:
        self.settings.setValue(key, not self.settings.value(key, default, type=bool))
        what = "Build Vulkan kernels too" if key == "setup/vulkan" else "Check when the app opens"
        applog.change(f"{what}: {'on' if self.settings.value(key, default, type=bool) else 'off'}")
        self._show_setup()

    def _show_setup(self) -> None:
        payload, latest, running = self.payload, self.updates.latest if self.updates else None, self.worker is not None
        newer = self.updates is not None and self.updates.update_available
        self.here_box.set_value(payload.version or "Imported" if payload.ready else "None",
                                plain_tooltip(private(self.payload_dir)), None if payload.ready else WARN)
        self.latest_box.set_value("…" if self.asking else NONE if latest is None else latest.version or "Unknown", "",
                                  WARN if newer else None)
        self.network_box.set_value("Built" if payload.scaler else "Not built", "For HelixSR Scaler, in games without "
                                   "FSR 3.1", None if payload.scaler else WARN)
        self.vulkan_box.set_value("Built" if payload.vulkan else "None", "For Vulkan games with HelixSR Scaler")
        if running:
            _show(self.get_button, "Cancel", self.percent or "Working", accent())
        else:
            _show(self.get_button, "Get HelixSR", "Downloads and builds")
        self.get_button.setToolTip("Stops the download or the build" if running else "Downloads the latest release and "
                                   "what the build needs. Then it builds the network and keeps the result as HelixSR "
                                   "on this PC")
        looking = self.finder is not None
        _show(self.dlss_button, "Your own file" if self.dlss else "From NVIDIA",
              "Looking in Steam…" if looking else "The DLSS file for the build")
        self.dlss_button.setToolTip(plain_tooltip(private(self.dlss)) if self.dlss else
                                    "59 MB from NVIDIA's GitHub. The app deletes it after the build.")
        self.dlss_button.setEnabled(not running and not looking)
        self.import_button.setEnabled(not running)
        self.check_button.setEnabled(not running and not self.asking)
        for button, key, default, caption in (
                (self.vulkan_button, "setup/vulkan", False, "Build Vulkan kernels too"),
                (self.auto_button, "updates/check_on_start", True, "Check when the app opens")):
            on = self.settings.value(key, default, type=bool)
            _show(button, "On" if on else "Off", caption, accent() if on else None)
        self._show_text()

    def _state_text(self) -> str:
        """What there is and what Get HelixSR does, while nothing runs."""
        payload, status = self.payload, self.updates
        latest = status.latest if status else None
        name = f"HelixSR {payload.version}".strip()
        newer = status is not None and status.update_available
        if latest is not None and latest.error:
            first = f"The app could not look up the latest release: {latest.error}"
        elif not payload.ready:
            first = "HelixSR is not on this PC yet."
        elif newer:
            first = f"HelixSR {latest.version} is out, from {_date(latest.published)}."
        elif latest is not None and latest.version:
            first = f"{name} is the latest release, from {_date(latest.published)}."
        else:
            first = f"{name} is on this PC."
        parts = [first]
        if status is not None and status.unsupported:
            parts.append(f"HelixSR {status.unsupported} is out too. This app does not support it yet.")
        if payload.ready and not payload.scaler and not newer:
            parts.append("Games with FSR 3.1 can use HelixSR now. The other games use HelixSR Scaler, which still "
                         "needs its network.")
        if not payload.ready or not payload.scaler or newer:
            size = f"{latest.asset_size / 1e6:.0f} MB" if latest is not None and latest.asset_size else "the release"
            parts.append(f"Get HelixSR downloads {size} from GitHub, and also what the build needs. It checks every "
                         "file and builds the network. That takes some minutes." +
                         (" Then the app offers to update your games." if self.store.items else ""))
        return "\n\n".join(parts)

    def _elapsed(self) -> str:
        seconds = self.took.elapsed() // 1000 if self.took.isValid() else 0
        return f"{seconds // 60} min {seconds % 60} s" if seconds >= 60 else f"{seconds} s"

    def _show_text(self) -> None:
        """While the setup runs, its step and the last lines of its output that fit; afterward all of them."""
        if self.page != SETUP:
            return
        if self.worker is not None:
            text = "\n".join([f"{self.stage}, {self._elapsed()}", "", *self._last_lines()])
        elif self.stage or self.output:
            text = "\n".join([self.stage, "", *self.output]).strip()
        else:
            text = self._state_text()
        if self.text.toPlainText() != text:
            self.text.setPlainText(text)

    def _last_lines(self) -> list[str]:
        metrics, area = self.text.fontMetrics(), self.text.viewport()
        wide = max(20, area.width() // max(1, metrics.horizontalAdvance("0")) - 2)
        room, shown = area.height() // max(1, metrics.lineSpacing()) - 2, []
        for line in reversed(self.output):
            room -= 1 + max(0, len(line) - 1) // wide
            if room < 0:
                break
            shown.insert(0, line)
        return shown

    def _second(self) -> None:
        """The setup's step, its time and its last lines, once a second and only while somebody looks."""
        if self.active and self.isVisible() and not self.isMinimized() and self.page == SETUP:
            self._show_setup()

    # ------------------------------------------------------------------ the latest release
    def check_by_hand(self) -> None:
        self.stage, self.output = "", []
        self.check_for_updates()

    def check_for_updates(self) -> None:
        if self.checker.start(self.payload.version):
            self.asking = True
            self._show_setup()

    def updates_checked(self, statuses: dict[str, UpdateStatus]) -> None:
        self.asking = False
        self.updates = statuses.get("helixsr", self.updates)
        if self.updates is not None:
            latest = self.updates.latest
            applog.result(f"HelixSR on this PC: {self.payload.version or 'none'}. The latest release: "
                          f"{latest.error or latest.version or 'unknown'}", logging.WARNING if latest.error else logging.INFO)
            self._publish(self.updates)
        self._show_setup()

    @staticmethod
    def _publish(status: UpdateStatus) -> None:
        """For the portal's notice: a newer HelixSR, or none. Not when the check failed: the last answer stands."""
        if status.latest.error or not status.latest.version:
            return
        upstream.publish("upscaler", [upstream.Outside(
            "HelixSR", status.installed, status.latest.version, status.latest.published, status.latest.url,
            "Get HelixSR on the Setup page updates it.")] if status.update_available else [])

    # ------------------------------------------------------------------ a release of one's own
    def open_imports(self) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        menu.add(None, "A release folder…", self.import_folder)
        menu.add(None, "A release zip…", self.import_zip)
        if self.built is not None:
            menu.add(None, "The release built on this PC", partial(self.import_release, self.built))
        menu.open_under(self.import_button)
        return menu

    def _import_start(self) -> str:
        return self.settings.value("import/last_dir", str(Path.home() / "Downloads"), type=str)

    def import_folder(self) -> None:
        source = QFileDialog.getExistingDirectory(self, "Extracted HelixSR release folder", self._import_start())
        if source:
            self.import_release(Path(source))

    def import_zip(self) -> None:
        source, _ = QFileDialog.getOpenFileName(self, "HelixSR release zip", self._import_start(),
                                                "Zip archives (*.zip)")
        if source:
            self.import_release(Path(source))

    def import_release(self, source: Path) -> None:
        if source != self.built:
            self.settings.setValue("import/last_dir", str(source.parent if source.is_file() else source))
            applog.action(f"Import a release: {source.name}")
        try:
            backend.import_payload(source, self.payload_dir)
        except (HelixError, OSError) as exc:
            self.tell("The release was not imported", str(exc))
            return
        self.refresh()
        self.scan(list(self.scans))
        self.say(f"HelixSR {self.payload.version} is on this PC now.")

    # ------------------------------------------------------------------ the DLSS file
    def open_dlss_files(self) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        menu.add(None, "From NVIDIA", partial(self.set_dlss, None), on=self.dlss is None)
        if self.dlss is not None:
            menu.add(None, private(self.dlss), partial(self.set_dlss, self.dlss), on=True)
        menu.add(None, "A file on this PC…", self.browse_dlss)
        if self.libraries:
            menu.add(None, "Find it in Steam", self.find_dlss)
        menu.open_under(self.dlss_button)
        return menu

    def set_dlss(self, path: Path | None) -> None:
        self.dlss = path
        applog.change(f"The DLSS file for the build: {'your own file' if path else 'from NVIDIA'}")
        self._show_setup()

    def browse_dlss(self) -> None:
        start = str(self.libraries[0] / "common") if self.libraries else str(Path.home())
        path, _ = QFileDialog.getOpenFileName(self, f"NVIDIA {DLSS_DLL} (310.7.0)", start, f"{DLSS_DLL} ({DLSS_DLL})")
        if path:
            self.set_dlss(Path(path))

    def find_dlss(self) -> None:
        if self.finder is not None:
            return
        self.finder = DlssFinder(self.libraries, pinned_dlss_sha(latest_work_release(self.work_dir)), self)
        self.finder.found.connect(self.dlss_found)
        self.finder.start()
        self._show_setup()

    def dlss_found(self, paths: list[str]) -> None:
        finder, self.finder = self.finder, None
        if finder is not None:
            finder.wait()
            finder.deleteLater()
        if paths:
            self.dlss = Path(paths[0])
            self.say(f"Found in {self._name(self.dlss)}.")
        else:
            self.say("No game in Steam has the DLSS 310.7.0 file the build needs. "
                     "Your choice of DLSS file stays the same.")
        self._show_setup()

    # ------------------------------------------------------------------ download and build
    def get_or_cancel(self) -> None:
        if self.worker is None:
            self.start_setup()
        else:
            applog.action("Cancel the setup")
            self.worker.cancel()
            self.set_stage("Canceling")

    def start_setup(self) -> None:
        if self.dlss is not None and not self.dlss.is_file():
            self.tell("The DLSS file is gone", f"{self.dlss} does not exist.")
            return
        latest = self.updates.latest if self.updates else None
        release = latest if latest is not None and latest.asset_url else None
        payload, vulkan = self.payload, self.settings.value("setup/vulkan", False, type=bool)
        complete = payload.ready and payload.scaler and (payload.vulkan or not vulkan)
        if complete and release is not None and version_tuple(payload.version) == version_tuple(release.version) and \
                not self.confirm(self, "Download and build again?",
                                 f"HelixSR {payload.version} is on this PC already, with its network.", "Build again"):
            return
        applog.action("Get HelixSR")
        self.worker = SetupWorker(SetupRequest(release, self.work_dir, self.helix_data, self.dlss, vulkan=vulkan), self)
        self.worker.log.connect(self.append)
        self.worker.stage.connect(self.set_stage)
        self.worker.progress.connect(self.set_progress)
        self.worker.finished_with.connect(self.setup_finished)
        self.output, self.downloads, self.built = [], {}, None
        self.stage, self.percent = "Starting", "Starting"
        self.say("")
        self.took.start()
        self.clock.start()
        self._show_setup()
        self.worker.start()

    def append(self, line: str) -> None:
        self.output.append(private(line))
        if len(self.output) > LINES:
            del self.output[:1000]
        step = STEPS.search(line) if self.stage.startswith("Building") else None
        if step and 0 < int(step[1]) <= int(step[2]) and int(step[2]) >= 20:
            self.percent = f"Building, {100 * int(step[1]) // int(step[2])} %"

    def set_stage(self, text: str) -> None:
        applog.result(f"Setup: {text}")
        self.stage, self.percent = text, text.split()[0]
        self.downloads = {}
        self._show_setup()

    def set_progress(self, name: str, done: int, total: int) -> None:
        self.downloads[name] = (done, total)
        whole = sum(size for _, size in self.downloads.values())
        if whole and all(size for _, size in self.downloads.values()):
            self.percent = f"Downloading, {100 * sum(got for got, _ in self.downloads.values()) // whole} %"

    def setup_finished(self, outcome: SetupOutcome) -> None:
        worker, self.worker = self.worker, None
        if worker is not None:
            worker.wait()
            worker.deleteLater()
        self.clock.stop()
        self.stage = f"{private(outcome.message.splitlines()[0]).rstrip('.')}, {self._elapsed()}"
        self.built = outcome.release_dir if outcome.ok else None
        self._show_setup()
        if not outcome.ok:
            if outcome.message != "Canceled.":
                for line in self.output[-LOG_LINES:]:       # the setup's own words, which only the window had
                    applog.result(f"Setup: {line}", logging.WARNING)
                self.tell("HelixSR was not set up", outcome.message)
            return
        self.import_release(outcome.release_dir)
        if outcome.warning:
            self.tell("The network was not built", outcome.warning, logging.WARNING)
        self.update_older(ask=True)
        self.check_for_updates()

    # ------------------------------------------------------------------ the window
    def open_folders(self, button: QWidget) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        for text, folder in (("HelixSR on this PC", self.payload_dir), ("Downloads and builds", self.work_dir)):
            menu.add(None, text, partial(self.open_folder, folder))
        menu.open_under(button)
        return menu

    def open_folder(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        if not open_path(folder):                       # Windows opens a folder in Explorer
            self.say(f"The app could not open {private(folder)}.", logging.ERROR)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.worker is not None and self.worker.isRunning():
            if not self.confirm(self, "Close while HelixSR is being set up?", "The download or the build stops. "
                                "HelixSR on this PC stays as it is.", "Stop and close"):
                event.ignore()
                return
            self.worker.cancel()
            self.worker.wait(15000)
        self.clock.stop()
        self.scan_pending = []
        for thread in (self.finder, self.scanner):
            if thread is not None:
                thread.cancel()
                thread.wait(5000)
        self.checker.stop()
        super().closeEvent(event)
