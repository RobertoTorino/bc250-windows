# SPDX-License-Identifier: GPL-3.0-or-later
"""Main window: logo and metric boxes on top, navigation on the left, pages on the right. All file work
(backend.py) happens here, with confirmations and status-bar messages."""

from __future__ import annotations

import os
from pathlib import Path

from PyQt6.QtCore import QSettings, Qt, QTimer
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QFrame, QHBoxLayout, QLabel, QListWidget, QMainWindow, QMessageBox, QScrollArea,
    QStackedWidget, QVBoxLayout, QWidget,
)

from bc250_core import upstream
from bc250_core.platform import open_path, private
from bc250_core.theme import OUTLINE
from bc250_core.widgets import InfoButton, about

from . import APP_ID, APP_NAME, DEPLOYMENTS_FILE, DISPLAY_NAME, PAYLOAD_DIR, SUITE, __version__, plain_tooltip
from . import backend
from .acquire import (
    DLSS_DLL, HELIXSR_DATA_DIR, NGX_DIR, NGX_NAME, WORK_DIR, DlssFinder, SetupOutcome, SetupRequest, SetupWorker,
    UpdateChecker, UpdateStatus, latest_work_release, pinned_dlss_sha, version_tuple,
)
from .backend import MODE_REPLACE, MODE_SCALER, Deployment, DeploymentStore, GameDll, GameScan, HelixError
from .games_page import GamesPage, GameScanner
from .help import HelpView
from .pages import POLL_MS, DeployPage, OverviewPage
from .setup_page import SetupPage
from .style import COPPER, TEAL
from .widgets import ORANGE, RED, MetricBox, header_font


class MainWindow(QMainWindow):
    def __init__(self, payload_dir: Path = PAYLOAD_DIR, deployments_file: Path = DEPLOYMENTS_FILE,
                 work_dir: Path = WORK_DIR, helix_data: Path = HELIXSR_DATA_DIR, check_updates: bool | None = None):
        super().__init__()
        self.payload_dir = payload_dir
        self.work_dir = work_dir
        self.helix_data = helix_data
        self.store = DeploymentStore(deployments_file)
        # %APPDATA%\bc250-windows-suite\win-upscaler.ini, never the registry (workspace rule 53)
        self.settings = QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, SUITE, APP_ID)
        self.libraries: list[Path] = []
        self.app_ids: dict[Path, str] = {}              # Steam game folder -> AppID
        self._game_scanner: GameScanner | None = None
        self._scan_pending: list[Path] = []
        self.updates: dict[str, UpdateStatus] = {}
        self._setup_worker: SetupWorker | None = None
        self._dlss_finder: DlssFinder | None = None
        self.update_checker = UpdateChecker(self)
        self.update_checker.finished.connect(self._updates_checked)
        self.setWindowTitle(DISPLAY_NAME)
        self.resize(1080, 760)

        central = QWidget()
        root = QVBoxLayout(central)
        header = QHBoxLayout()
        header_right = QVBoxLayout()
        header_right.setSpacing(6)
        title = QLabel(APP_NAME)                        # the version is in the info symbol (owner, 05-12-2026)
        title.setStyleSheet(header_font() + "font-size:24px; font-weight:800;")
        title_row = QHBoxLayout()
        title_row.addWidget(title)
        title_row.addStretch(1)
        self.about = InfoButton(about(APP_NAME, __version__), "The version")
        title_row.addWidget(self.about)
        header_right.addLayout(title_row)
        boxes = QHBoxLayout()
        boxes.setSpacing(8)
        self.box_payload = MetricBox("HelixSR payload", COPPER, centred=True)
        self.box_network = MetricBox("Network files", TEAL, centred=True)
        self.box_deployed = MetricBox("Deployments", COPPER, centred=True)
        self.box_games = MetricBox("Steam games", TEAL, centred=True)
        for box in (self.box_payload, self.box_network, self.box_deployed, self.box_games):
            boxes.addWidget(box, 1)
        header_right.addLayout(boxes)
        header.addLayout(header_right, 1)
        root.addLayout(header)

        main = QHBoxLayout()
        self.nav = QListWidget()
        self.nav.setFixedWidth(200)
        self.nav.setStyleSheet(
            "QListWidget { outline:0; }"
            "QListWidget::item { padding:6px; margin:2px 4px; border:2px solid transparent; border-radius:6px; }"
            f"QListWidget::item:hover {{ border-color:{OUTLINE}; }}"
            "QListWidget::item:selected { background:transparent; color:palette(text);"
            f" border-color:{OUTLINE}; }}")
        self.stack = QStackedWidget()
        main.addWidget(self.nav)
        main.addWidget(self.stack, 1)
        root.addLayout(main, 1)
        self.setCentralWidget(central)

        self.overview = OverviewPage(payload_dir)
        self.overview.import_folder_requested.connect(self._import_folder)
        self.overview.import_zip_requested.connect(self._import_zip)
        self.overview.open_payload_requested.connect(lambda: self._open_folder(self.payload_dir))
        self.overview.open_folder_requested.connect(self._open_folder)
        self.overview.refresh_requested.connect(self.refresh)
        self.overview.remove_requested.connect(self._remove_deployment)
        self.overview.forget_requested.connect(self._forget)
        self.overview.setup_requested.connect(lambda: self.nav.setCurrentRow(self.page_rows[self.setup_page]))
        self.setup_page = SetupPage()
        self.setup_page.check_requested.connect(self.check_for_updates)
        self.setup_page.start_requested.connect(self._start_setup)
        self.setup_page.cancel_requested.connect(self._cancel_setup)
        self.setup_page.browse_dlss_requested.connect(self._browse_dlss)
        self.setup_page.find_dlss_requested.connect(self._find_dlss)
        self.setup_page.open_work_requested.connect(lambda: self._open_folder(self.work_dir))
        self.setup_page.import_requested.connect(self._import)
        self.setup_page.auto_check_changed.connect(lambda on: self.settings.setValue("updates/check_on_start", on))
        self.setup_page.set_vulkan(self.settings.value("setup/vulkan", False, type=bool))
        self.setup_page.vulkan_changed.connect(lambda on: self.settings.setValue("setup/vulkan", on))
        self.games_page = GamesPage()
        self.games_page.rescan_requested.connect(self._scan_steam)
        self.games_page.run_requested.connect(self._run_game)
        self.games_page.deploy_page_requested.connect(self._open_on_deploy_page)
        self.overview.update_requested.connect(self._update_older)
        self.deploy_page = DeployPage()
        self.deploy_page.browse_requested.connect(self._browse_game)
        self.deploy_page.scan_requested.connect(self._scan)
        self.deploy_page.deploy_requested.connect(self._deploy)
        self.deploy_page.remove_requested.connect(self._remove_from_deploy_page)
        self.help_page = HelpView(str(payload_dir), str(self.store.path), str(work_dir))
        self.page_rows: dict[QWidget, int] = {}
        for name, page in (("Overview", self.overview), ("Setup", self.setup_page),
                           ("Games", self.games_page), ("Deploy", self.deploy_page), ("Help", self.help_page)):
            self.nav.addItem(name)
            self.page_rows[page] = self.nav.count() - 1
            if page is self.deploy_page:
                # Taller than a small window: scroll instead of squeezing the hints and boxes to one line.
                scroll = QScrollArea()
                scroll.setWidgetResizable(True)
                scroll.setFrameShape(QFrame.Shape.NoFrame)
                scroll.setWidget(page)
                page = scroll
            self.stack.addWidget(page)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.currentRowChanged.connect(self._bold_nav_item)

        self.statusBar().showMessage("Ready")
        self._scan_steam()
        self.refresh()
        self._restore_window_state()
        built = latest_work_release(self.work_dir)
        if built is not None and backend.network_embedded(built / NGX_DIR / NGX_NAME):
            self.setup_page.set_built(built)
        auto = self.settings.value("updates/check_on_start", True, type=bool) if check_updates is None else check_updates
        self.setup_page.set_auto_check(bool(auto))
        if auto:
            self.check_for_updates()
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_MS)
        self._timer.timeout.connect(self.refresh)
        self._timer.start()

    # ------------------------------------------------------------ window state
    def _restore_window_state(self) -> None:
        geometry = self.settings.value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        try:
            row = int(self.settings.value("window/page", 0))
        except (TypeError, ValueError):
            row = 0
        self.nav.setCurrentRow(row if 0 <= row < self.nav.count() else 0)
        last_game = self.settings.value("deploy/last_game", "")
        if last_game and Path(last_game).is_dir():
            self.deploy_page.set_game_path(Path(last_game))

    def _bold_nav_item(self, row: int) -> None:
        for index in range(self.nav.count()):
            item = self.nav.item(index)
            font = item.font()
            font.setBold(index == row)
            item.setFont(font)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._setup_worker is not None and self._setup_worker.isRunning():
            if QMessageBox.question(self, "Setup running",
                                 "The HelixSR setup is still running. Cancel it and quit?") \
                    != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self._setup_worker.cancel()
            self._setup_worker.wait(15000)
        if self._dlss_finder is not None:
            self._dlss_finder.cancel()
            self._dlss_finder.wait(5000)
        if self._game_scanner is not None:
            self._scan_pending = []
            self._game_scanner.cancel()
            self._game_scanner.wait(5000)
        self.update_checker.stop()
        self.settings.setValue("window/geometry", self.saveGeometry())
        self.settings.setValue("window/page", self.nav.currentRow())
        game = self.deploy_page.game_dir()
        self.settings.setValue("deploy/last_game", str(game) if game else "")
        super().closeEvent(event)

    # ------------------------------------------------------------ refresh
    def refresh(self) -> None:
        status = backend.payload_status(self.payload_dir)
        self.overview.show_payload(status)
        self.overview.show_deployments(self.store.items, self.payload_dir)
        self.deploy_page.set_payload_ready(status.ready, status.scaler)
        self.games_page.set_payload_ready(status.ready)

        self.box_payload.set_value(status.version or ("Imported" if status.hlx else "Missing"),
                                   plain_tooltip(str(self.payload_dir)))
        self.box_payload.set_colour(COPPER if status.hlx else RED)
        # HLX FSR 4 carries its own network; HLX DLSS's is for HelixSR Scaler
        self.box_network.set_value("Ready" if status.scaler else "Not built",
                                   "HLX DLSS's network for HelixSR Scaler, built by Download and build. "
                                   "HLX FSR 4 needs none.")
        self.box_network.set_colour(TEAL if status.scaler else ORANGE)
        states = [backend.deployment_state(d, self.payload_dir)[0] for d in self.store.items]
        in_place = states.count("ok")
        self.box_deployed.set_value(f"{in_place} / {len(states)}" if states else "0",
                                    "HelixSR in place / known deployments")
        self.box_games.set_value(str(len(self.deploy_page.games)),
                                 plain_tooltip("\n".join(str(p) for p in self.libraries) or "No Steam library found"))

    def _scan_steam(self) -> None:
        self.libraries = backend.steam_libraries()
        games = backend.steam_games(self.libraries)
        self.app_ids = backend.steam_app_ids(self.libraries)
        self.deploy_page.set_games(games)
        self.games_page.set_games(games)
        self._scan_games(games)

    # ------------------------------------------------------------ games page
    def _scan_games(self, games: list[Path]) -> None:
        """Look through *games* in the background; while a scan runs, they wait for the next one."""
        games = [g for g in games if g in self.games_page.scans]
        if not games:
            return
        self.games_page.set_checking(games)
        if self._game_scanner is not None:
            self._scan_pending += [g for g in games if g not in self._scan_pending]
            return
        scanner = GameScanner([(g, self.app_ids.get(g, "")) for g in games], self.payload_dir, self)
        scanner.scanned.connect(self.games_page.show_scan)
        scanner.finished.connect(self._games_scanned)
        self._game_scanner = scanner
        scanner.start()

    def _games_scanned(self) -> None:
        scanner, self._game_scanner = self._game_scanner, None
        if scanner is not None:
            scanner.wait()
            scanner.deleteLater()
        pending, self._scan_pending = self._scan_pending, []
        self._scan_games(pending)

    def _game_of(self, location: Path) -> Path | None:
        """The Steam game folder *location* is in, if any."""
        return next((g for g in self.games_page.scans if location == g or g in location.parents), None)

    def _rescan_game_of(self, location: Path) -> None:
        game = self._game_of(location)
        if game is not None:
            self._scan_games([game])

    def _open_on_deploy_page(self, game: Path) -> None:
        self.nav.setCurrentRow(self.page_rows[self.deploy_page])
        self.deploy_page.set_game_path(game)

    def _run_game(self, scan: GameScan) -> None:
        """Run with HelixSR: HelixSR goes in where it is missing, older or replaced by the game's own DLL, then
        Steam starts the game. Nothing changes while the game runs."""
        name = self._game_name(scan.folder)
        if backend.game_running(scan.folder):
            QMessageBox.information(self, "Run with HelixSR", ("{0} is running. Close it first: HelixSR goes in "
                                                              "before the game starts.").format(name))
            return
        targets = [d for d in scan.targets() if not d.matches_payload]
        fresh = [d for d in targets if not d.deployed]
        if fresh and QMessageBox.question(
                self, "Run with HelixSR",
                "Put HelixSR in place of\n{paths}\n\nThe app keeps the game's file as .original.dll. Remove puts it "
                "back.".format(paths="\n".join(private(d.path) for d in fresh))) != QMessageBox.StandardButton.Yes:
            return
        version = backend.payload_status(self.payload_dir).version
        try:
            for dll in targets:
                dep = Deployment(str(dll.path), MODE_REPLACE, name)
                backend.update_deployment(dep, self.payload_dir)
                self.store.record(dll.path, MODE_REPLACE, name, version)
        except (HelixError, OSError) as exc:
            QMessageBox.critical(self, "Deploy failed", str(exc))
            self.refresh()
            self._scan_games([scan.folder])
            return
        self.refresh()
        self._scan_games([scan.folder])
        try:
            os.startfile(f"steam://rungameid/{scan.app_id}")       # Steam's own link handler starts the game
        except OSError as exc:
            QMessageBox.warning(self, "Could not start the game", "steam://rungameid/{0}\n{1}".format(scan.app_id, exc))
            return
        self.statusBar().showMessage(("HelixSR put into {0} DLL(s). Starting {1} through Steam. Choose AMD FSR in the "
                                      "game.").format(len(targets), name) if targets else
                                     "Starting {0} through Steam with HelixSR.".format(name), 10000)

    # ------------------------------------------------------------ update older deployments
    def _update_older(self, ask: bool = False) -> None:
        """Update older games: the payload's HelixSR into every deployment with an older build or with the game's own
        DLL back. *ask*: after a build, only when there are such deployments, and the user agrees."""
        deps = [d for d in self.store.items if backend.needs_update(d, self.payload_dir)]
        if not deps or not backend.payload_status(self.payload_dir).ready:
            return
        if ask and QMessageBox.question(
                self, "Update older games",
                "{0} game(s) still have an older HelixSR or the game's own DLL:\n{1}\n\nPut the new build in "
                "now?".format(len(deps), "\n".join(d.game for d in deps))) \
                != QMessageBox.StandardButton.Yes:
            return
        version = backend.payload_status(self.payload_dir).version
        done, skipped = [], []
        for dep in deps:
            game = self._game_of(dep.location)
            if game is not None and backend.game_running(game):
                skipped.append("{0}: running, close it first".format(dep.game))
                continue
            try:
                backend.update_deployment(dep, self.payload_dir)
            except (HelixError, OSError) as exc:
                skipped.append("{0}: {1}".format(dep.game, exc))
                continue
            self.store.record(dep.location, dep.mode, dep.game, version)
            done.append(dep)
        self.refresh()
        self._scan_games([g for g in (self._game_of(d.location) for d in done) if g is not None])
        if skipped:
            QMessageBox.warning(self, "Update older games", "Updated {0} of {1}. Not updated:\n{2}".format(
                len(done), len(deps), "\n".join(skipped)))
        else:
            self.statusBar().showMessage("HelixSR {0} put into {1} game(s).".format(version, len(done)), 8000)

    # ------------------------------------------------------------ payload
    def _import_folder(self) -> None:
        start = self.settings.value("import/last_dir", str(Path.home() / "Downloads"))
        source = QFileDialog.getExistingDirectory(self, "Extracted HelixSR release folder", start)
        if source:
            self._import(Path(source))

    def _import_zip(self) -> None:
        start = self.settings.value("import/last_dir", str(Path.home() / "Downloads"))
        source, _ = QFileDialog.getOpenFileName(self, "HelixSR release zip", start, "Zip archives (*.zip)")
        if source:
            self._import(Path(source))

    def _import(self, source: Path) -> None:
        self.settings.setValue("import/last_dir", str(source.parent if source.is_file() else source))
        try:
            copied = backend.import_payload(source, self.payload_dir)
        except (HelixError, OSError) as exc:
            QMessageBox.critical(self, "Import failed", str(exc))
            return
        self.refresh()
        self.statusBar().showMessage("Imported {0} file(s): {1}.".format(len(copied), ", ".join(copied)), 8000)

    # ------------------------------------------------------------ deploy page
    def _browse_game(self) -> None:
        start = self.deploy_page.game_path.text() or (str(self.libraries[0] / "common") if self.libraries
                                                      else str(Path.home()))
        path = QFileDialog.getExistingDirectory(self, "Game folder", start)
        if path:
            self.deploy_page.set_game_path(Path(path))

    def _scan(self, game_dir: Path) -> None:
        if not game_dir.is_dir():
            self.deploy_page.show_found([], game_dir, "{0} is not a folder.".format(game_dir))
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            found = backend.find_game_dlls(game_dir, self.payload_dir)
        except OSError as exc:
            found = []
            self.deploy_page.show_found([], game_dir, "Could not scan {0}: {1}".format(game_dir, exc))
            return
        finally:
            QApplication.restoreOverrideCursor()
        self.deploy_page.show_found(found, game_dir)

    def _game_name(self, path: Path) -> str:
        return backend.game_name(path, self.libraries)

    def _deploy(self, info: GameDll | None, mode: str) -> None:
        version = backend.payload_status(self.payload_dir).version
        if mode == MODE_SCALER:
            self._deploy_scaler(version)
            return
        if info is None:
            return
        if not info.deployed and QMessageBox.question(
                self, "Deploy HelixSR",
                "Rename\n{path}\nto {original} and put HelixSR in its place?".format(
                    path=private(info.path), original=info.original.name)) \
                != QMessageBox.StandardButton.Yes:
            return
        try:
            written = backend.deploy(info.path, self.payload_dir)
        except (HelixError, OSError) as exc:
            QMessageBox.critical(self, "Deploy failed", str(exc))
            return
        location = info.path
        game_dir = self.deploy_page.game_dir()
        self.store.record(location, mode, self._game_name(game_dir or location), version)
        self.refresh()
        if game_dir:
            self._scan(game_dir)
        self._rescan_game_of(location)
        self.statusBar().showMessage("HelixSR deployed: {0} file(s) written to {1}".format(
            len(written), location.parent), 8000)

    def _bridge(self, job):
        """A call of HelixSR's bridge (it looks through the games first: a few seconds) with the wait cursor."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.statusBar().showMessage("HelixSR's installer is working…")
        QApplication.processEvents()
        try:
            return job()
        finally:
            QApplication.restoreOverrideCursor()
            self.statusBar().clearMessage()

    def _deploy_scaler(self, version: str) -> None:
        """HelixSR Scaler into the game on the Deploy page, with HelixSR's own installer (the bridge)."""
        game_dir = self.deploy_page.game_dir()
        if game_dir is None:
            return
        if backend.game_running(game_dir):
            QMessageBox.warning(self, "HelixSR Scaler", "The game is running. Close it first.")
            return
        if QMessageBox.question(
                self, "HelixSR Scaler",
                ("Put HelixSR Scaler into\n{0}\nnext to the game's .exe?\n\nThe app keeps the game's own files it "
                 "replaces in HelixSR-Scaler-backup. Remove puts them back.").format(private(game_dir))) \
                != QMessageBox.StandardButton.Yes:
            return
        try:
            answer = self._bridge(lambda: backend.scaler_install(game_dir, self.payload_dir))
        except (HelixError, OSError) as exc:
            QMessageBox.critical(self, "Deploy failed", str(exc))
            return
        game = answer.get("game") or {}
        dep = self.store.record(game_dir, MODE_SCALER, self._game_name(game_dir), version)
        dep.target = str(game.get("exe_folder") or "")
        self.store.save()
        self.refresh()
        self._rescan_game_of(game_dir)
        text = "\n".join(str(m) for m in answer.get("messages") or [])
        QMessageBox.information(self, "HelixSR Scaler", (text + "\n\n" if text else "") +
                                "Start the game and pick DLSS. Insert opens HelixSR Scaler's menu.")

    def _remove_from_deploy_page(self, info: GameDll | None, mode: str) -> None:
        if mode == MODE_SCALER:
            game_dir = self.deploy_page.game_dir()
            if game_dir is not None:
                self._remove(game_dir, MODE_SCALER)
            return
        if info is not None:
            self._remove(info.path, MODE_REPLACE)

    def _remove_deployment(self, dep: Deployment) -> None:
        self._remove(dep.location, dep.mode)

    def _remove(self, location: Path, mode: str) -> None:
        what = ("Delete HelixSR's files next to\n{0}\nand rename the game's .original.dll back?".format(location)
                if mode == MODE_REPLACE else
                "Take HelixSR Scaler out of\n{0}\nand put the game's own files back?".format(location))
        if QMessageBox.question(self, "Remove HelixSR", what) != QMessageBox.StandardButton.Yes:
            return
        try:
            if mode == MODE_SCALER:
                dep = self.store.find(location)
                exe = Path(dep.target) if dep is not None and dep.target else None
                answer = self._bridge(lambda: backend.scaler_remove(location, self.payload_dir, exe_folder=exe))
                removed = [str(m) for m in answer.get("messages") or []]
            else:
                removed = backend.remove(location, self.payload_dir)
        except (HelixError, OSError) as exc:
            QMessageBox.critical(self, "Remove failed", str(exc))
            return
        self.store.forget(location)
        self.refresh()
        game_dir = self.deploy_page.game_dir()
        if game_dir:
            self._scan(game_dir)
        self._rescan_game_of(location)
        self.statusBar().showMessage("Removed {0} file(s). {1} no longer has HelixSR".format(
            len(removed), location.parent if mode == MODE_REPLACE else location), 8000)

    def _forget(self, dep: Deployment) -> None:
        self.store.forget(dep.location)
        self.refresh()

    # ------------------------------------------------------------ updates
    def check_for_updates(self) -> None:
        if self.update_checker.start(backend.payload_status(self.payload_dir).version):
            self.setup_page.set_checking(True)

    def _updates_checked(self, statuses: dict) -> None:
        self.updates = statuses
        self.setup_page.set_checking(False)
        self.setup_page.show_updates(statuses)
        helix = statuses.get("helixsr")
        if helix is None:
            return
        self._publish_update(helix)
        if helix.latest.error:
            self.overview.show_update("", "neutral")
            self.statusBar().showMessage("Update check: {0}".format(helix.latest.error), 8000)
        elif helix.update_available:
            self.overview.show_update(("HelixSR {version} is out ({published}). The payload "
                                       "has {installed}. Get HelixSR… updates it.").format(
                                              version=helix.latest.version, published=helix.latest.published,
                                              installed=helix.installed), "warn")
        elif not helix.installed and helix.latest.version:
            self.overview.show_update("Latest HelixSR release: {version} ({published}).".format(
                version=helix.latest.version, published=helix.latest.published), "info")
        elif helix.unsupported:
            self.overview.show_update(("HelixSR {version} is out. This app does not support it yet and stays on "
                                       "{installed}.").format(version=helix.unsupported,
                                                              installed=helix.installed), "info")
        else:
            self.overview.show_update("", "ok")

    def _publish_update(self, helix: UpdateStatus) -> None:
        """For the portal's notice: a newer HelixSR that Get HelixSR… installs, or none. Not when the check failed
        (the last answer stands)."""
        if helix.latest.error or not helix.latest.version:
            return
        updates = [upstream.Outside("HelixSR", helix.installed, helix.latest.version, helix.latest.published,
                                    helix.latest.url, "Get HelixSR… on the Setup page updates it.")] \
            if helix.update_available else []
        upstream.publish("upscaler", updates)

    # ------------------------------------------------------------ setup (download + build)
    def _start_setup(self, dlss_file: Path | None) -> None:
        if self._setup_worker is not None:
            return
        if dlss_file is not None and not dlss_file.is_file():
            QMessageBox.warning(self, DLSS_DLL, "{0} does not exist.".format(private(dlss_file)))
            return
        helix = self.updates.get("helixsr")
        release = helix.latest if helix is not None and helix.latest.asset_url else None
        wanted = release.version if release is not None else ""
        status = backend.payload_status(self.payload_dir)
        vulkan = self.setup_page.vulkan.isChecked()
        # complete with HelixSR Scaler's network, and its Vulkan kernels when they are asked for
        complete = status.ready and status.scaler and (status.vulkan or not vulkan)
        if complete and wanted and version_tuple(status.version) == version_tuple(wanted) and QMessageBox.question(
                self, "Payload is current",
                ("The payload already has HelixSR {version} with HLX DLSS's network. "
                 "Download and build again anyway?").format(
                            version=status.version or "(unknown version)")) != QMessageBox.StandardButton.Yes:
            self.setup_page.set_stage(("Nothing to do: the payload already has HelixSR {version} "
                                       "with HLX DLSS's network. Use Deploy to install it into a game.").format(
                                          version=status.version or ""))
            self.statusBar().showMessage("Payload is already current.", 6000)
            return
        request = SetupRequest(release, self.work_dir, self.helix_data, dlss_file, vulkan=vulkan)
        worker = SetupWorker(request, self)
        worker.log.connect(self.setup_page.append)
        worker.stage.connect(self.setup_page.set_stage)
        worker.progress.connect(self.setup_page.set_progress)
        worker.finished_with.connect(self._setup_finished)
        self._setup_worker = worker
        self.setup_page.set_running(True)
        self.statusBar().showMessage("HelixSR setup running…")
        worker.start()

    def _cancel_setup(self) -> None:
        if self._setup_worker is not None:
            self._setup_worker.cancel()
            self.setup_page.set_stage("Canceling…")

    def _setup_finished(self, outcome: SetupOutcome) -> None:
        worker, self._setup_worker = self._setup_worker, None
        if worker is not None:
            worker.wait()
            worker.deleteLater()
        self.setup_page.set_stage(outcome.message + ("\n" + outcome.warning if outcome.warning else ""))
        self.setup_page.set_built(outcome.release_dir if outcome.ok else None)
        self.setup_page.set_running(False)
        if not outcome.ok:
            self.statusBar().showMessage("HelixSR setup failed: {0}".format(outcome.message.splitlines()[0]),
                                         10000)
            if outcome.message != "Canceled.":
                QMessageBox.critical(self, "HelixSR setup failed", outcome.message)
            return
        self.statusBar().showMessage("{message} ({seconds:.0f} s)".format(
            message=outcome.message, seconds=outcome.seconds), 10000)
        self._import(outcome.release_dir)
        if outcome.warning:
            QMessageBox.warning(self, "HelixSR setup", outcome.warning)
        self._scan_games(list(self.games_page.scans))
        self._update_older(ask=True)
        self.check_for_updates()

    def _browse_dlss(self) -> None:
        start = self.setup_page.dlss_path.text() or (str(self.libraries[0] / "common") if self.libraries
                                                    else str(Path.home()))
        path, _ = QFileDialog.getOpenFileName(self, "NVIDIA {0} (310.7.0)".format(DLSS_DLL), start,
                                        f"{DLSS_DLL} ({DLSS_DLL})")
        if path:
            self.setup_page.dlss_path.setText(path)

    def _find_dlss(self) -> None:
        if self._dlss_finder is not None or not self.libraries:
            if not self.libraries:
                self.setup_page.append("No Steam library found on this PC.")
            return
        self.setup_page.find_dlss.setEnabled(False)
        self.setup_page.append("Looking for {dll} in {libraries} …".format(
            dll=DLSS_DLL, libraries=", ".join(str(p) for p in self.libraries)))
        finder = DlssFinder(self.libraries, pinned_dlss_sha(latest_work_release(self.work_dir)), self)
        finder.found.connect(self._dlss_found)
        self._dlss_finder = finder
        finder.start()

    def _dlss_found(self, paths: list) -> None:
        finder, self._dlss_finder = self._dlss_finder, None
        if finder is not None:
            finder.wait()
            finder.deleteLater()
        self.setup_page.set_dlss_candidates([Path(p) for p in paths])

    # ------------------------------------------------------------ misc
    def _open_folder(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        if not open_path(folder):                   # Windows opens a folder in Explorer
            QMessageBox.warning(self, "Could not open", private(folder))
