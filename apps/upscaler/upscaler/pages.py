# SPDX-License-Identifier: GPL-3.0-or-later
"""Pages of the main window: Overview (payload and deployments) and Deploy (a game's FSR DLL or HelixSR Scaler).
Pages only show and ask; the main window does the file work."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView, QButtonGroup, QComboBox, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
    QRadioButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from . import plain_tooltip
from .backend import (
    HLX_DLL, MODE_REPLACE, MODE_SCALER, OLDER, RESTORED, Deployment, GameDll, PayloadStatus, deployment_state,
)
from .style import accent_button
from .widgets import STATE_COLORS, StatusPill, hint_label, info_button, page_header
from bc250_core.platform import private

POLL_MS = 5000


def _item(text: str, tooltip: str = "") -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setToolTip(plain_tooltip(tooltip or text))
    return item


class _Table(QTableWidget):
    preferred_height = 0                    # 0: Qt's default size hint

    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        return QSize(hint.width(), self.preferred_height) if self.preferred_height else hint


def _table(headers: list[str]) -> QTableWidget:
    table = _Table(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().setVisible(False)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    table.horizontalHeader().setStretchLastSection(True)
    return table


# ============================================================================================ Overview
class OverviewPage(QWidget):
    import_folder_requested = pyqtSignal()
    import_zip_requested = pyqtSignal()
    open_payload_requested = pyqtSignal()
    refresh_requested = pyqtSignal()
    open_folder_requested = pyqtSignal(object)      # Path
    remove_requested = pyqtSignal(object)           # Deployment
    forget_requested = pyqtSignal(object)           # Deployment
    setup_requested = pyqtSignal()                  # go to the Setup page
    update_requested = pyqtSignal()                 # every deployment with an older build or the game's DLL back

    def __init__(self, payload_dir: Path, parent: QWidget | None = None):
        super().__init__(parent)
        self.deployments: list[Deployment] = []
        layout = QVBoxLayout(self)
        header, _ = page_header("Overview")
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh_requested)
        header.addWidget(refresh)
        layout.addLayout(header)

        payload_box = QGroupBox("HelixSR payload")
        payload_layout = QVBoxLayout(payload_box)
        pills = QHBoxLayout()
        column = QVBoxLayout()
        column.setSpacing(2)
        label = QLabel("Upscaler DLL")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("font-weight:600;")
        column.addWidget(label)
        self.dll_pill = StatusPill("—")
        column.addWidget(self.dll_pill)
        pills.addLayout(column)
        pills.addStretch(1)
        payload_layout.addLayout(pills)
        self.payload_info = QLabel()
        self.payload_info.setWordWrap(True)
        self.payload_info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        payload_layout.addWidget(self.payload_info)
        self.update_hint = QLabel()
        self.update_hint.setWordWrap(True)
        self.update_hint.setOpenExternalLinks(True)
        self.update_hint.setVisible(False)
        payload_layout.addWidget(self.update_hint)
        buttons = QHBoxLayout()
        self.setup = accent_button("Get HelixSR…", ("Open the Setup page. It downloads the latest release and builds "
                                                    "HLX DLSS's network in one go."))
        self.setup.clicked.connect(self.setup_requested)
        buttons.addWidget(self.setup)
        self.import_folder = QPushButton("Import release folder…")
        self.import_folder.setToolTip(("The folder you extracted the HelixSR zip to. HelixSR Scaler needs its "
                                       "helixsr-setup.bat to have run there."))
        self.import_folder.clicked.connect(self.import_folder_requested)
        buttons.addWidget(self.import_folder)
        import_zip = QPushButton("Import release zip…")
        import_zip.setToolTip(("The release zip as downloaded. HLX FSR 4 works from it. HelixSR Scaler needs HLX DLSS's "
                               "network, which Download and build on the Setup page builds."))
        import_zip.clicked.connect(self.import_zip_requested)
        buttons.addWidget(import_zip)
        open_payload = QPushButton("Open payload folder")
        open_payload.clicked.connect(self.open_payload_requested)
        buttons.addWidget(open_payload)
        buttons.addWidget(info_button(
            "The Setup page downloads the latest HelixSR release, with HLX FSR 4 built in it. It also builds HLX "
            "DLSS's network for HelixSR Scaler from NVIDIA's DLSS DLL. You can also import a release you extracted "
            "yourself. The network is NVIDIA's property. It stays on this PC and is never part of this app.",
            "About the payload"))
        buttons.addStretch(1)
        payload_layout.addLayout(buttons)
        layout.addWidget(payload_box)

        dep_box = QGroupBox("Deployments")
        dep_layout = QVBoxLayout(dep_box)
        self.table = _table(["Game", "Mode", "State", "HelixSR",
                             "Deployed", "Location"])
        self.table.itemSelectionChanged.connect(self._selection_changed)
        dep_layout.addWidget(self.table, 1)
        self.empty = QLabel("Nothing deployed yet. Use the Deploy page.")
        dep_layout.addWidget(self.empty)
        row = QHBoxLayout()
        self.open_folder = QPushButton("Open folder")
        self.open_folder.clicked.connect(lambda: self._emit(self.open_folder_requested, folder=True))
        row.addWidget(self.open_folder)
        self.forget = QPushButton("Forget entry")
        self.forget.setToolTip(("Drop the entry from this list without touching the game. For deployments whose "
                                "files are already gone."))
        self.forget.clicked.connect(lambda: self._emit(self.forget_requested))
        row.addWidget(self.forget)
        row.addStretch(1)
        self.update_older = QPushButton("Update older games")
        self.update_older.setToolTip("Put the payload's HelixSR into every game marked {0} or {1}.".format(
            OLDER, RESTORED))
        self.update_older.clicked.connect(self.update_requested)
        row.addWidget(self.update_older)
        self.remove = QPushButton("Remove HelixSR from game")
        self.remove.setToolTip("Delete HelixSR's files there and put the game's original DLL back.")
        self.remove.clicked.connect(lambda: self._emit(self.remove_requested))
        row.addWidget(self.remove)
        dep_layout.addLayout(row)
        layout.addWidget(dep_box, 1)
        self._selection_changed()

    def show_update(self, text: str, kind: str) -> None:
        """A line under the payload status when a newer HelixSR release exists (or the check failed)."""
        colour = STATE_COLORS.get(kind, STATE_COLORS["neutral"])
        self.update_hint.setText(f"<span style='color:{colour}; font-weight:600;'>{text}</span>" if text else "")
        self.update_hint.setVisible(bool(text))

    def show_payload(self, status: PayloadStatus) -> None:
        if not status.hlx:
            self.dll_pill.set_status("Missing", "bad", plain_tooltip(str(status.path / HLX_DLL)))
            self.payload_info.setText("No payload yet: get HelixSR on the Setup page, or import a HelixSR release.\n"
                                      "Folder: {0}".format(private(status.path)))
            return
        self.dll_pill.set_status("HLX FSR 4", "ok", plain_tooltip(str(status.path / HLX_DLL)))
        version = f"HelixSR {status.version}" if status.version else "HelixSR (version unknown)"
        scaler = ("HelixSR Scaler ready for the other games{0}.".format(
                      ", with HLX DLSS's Vulkan kernels" if status.vulkan else "") if status.scaler else
                  "HelixSR Scaler needs HLX DLSS's network: Download and build on the Setup page.")
        self.payload_info.setText("{0}: HLX FSR 4 ready to deploy, the drop-in for games with FSR 3.1. {1}\nFolder: {2}"
                                  .format(version, scaler, private(status.path)))

    def show_deployments(self, deployments: list[Deployment], payload_dir: Path) -> None:
        selected = self.selected()
        self.deployments = deployments
        self.table.setRowCount(len(deployments))
        older = 0
        for row, dep in enumerate(deployments):
            kind, state = deployment_state(dep, payload_dir)
            older += state in (OLDER, RESTORED)
            mode = {MODE_REPLACE: "Replaced DLL", MODE_SCALER: "HelixSR Scaler"}.get(dep.mode, dep.mode)
            when = dep.deployed_at.replace("T", " ") if dep.deployed_at else "—"
            self.table.setItem(row, 0, _item(dep.game))
            self.table.setItem(row, 1, _item(mode))
            self.table.setItem(row, 2, _item(state))
            self.table.setItem(row, 3, _item(dep.helixsr_version or "—"))
            self.table.setItem(row, 4, _item(when))
            self.table.setItem(row, 5, _item(dep.path))
            self.table.item(row, 2).setForeground(QColor("white"))
            self.table.item(row, 2).setBackground(QColor(STATE_COLORS[kind]))
            if selected is not None and dep.path == selected.path:
                self.table.selectRow(row)
        self.table.setVisible(bool(deployments))
        self.empty.setVisible(not deployments)
        self.update_older.setText("Update older games ({0})".format(older) if older else "Update older games")
        self.update_older.setEnabled(bool(older))
        self._selection_changed()

    def selected(self) -> Deployment | None:
        rows = {index.row() for index in self.table.selectedIndexes()}
        if len(rows) != 1:
            return None
        row = rows.pop()
        return self.deployments[row] if 0 <= row < len(self.deployments) else None

    def _selection_changed(self) -> None:
        dep = self.selected()
        for button in (self.open_folder, self.forget, self.remove):
            button.setEnabled(dep is not None)

    def _emit(self, signal, folder: bool = False) -> None:
        dep = self.selected()
        if dep is not None:
            signal.emit(dep.folder if folder else dep)


# ============================================================================================== Deploy
class DeployPage(QWidget):
    browse_requested = pyqtSignal()
    scan_requested = pyqtSignal(object)                             # Path of the game folder
    deploy_requested = pyqtSignal(object, str)                      # GameDll | None, mode
    remove_requested = pyqtSignal(object, str)                      # GameDll | None, mode

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.found: list[GameDll] = []
        self.games: list[Path] = []
        self.payload_ready = False
        self.scaler_ready = False
        layout = QVBoxLayout(self)
        header, _ = page_header("Deploy")
        layout.addLayout(header)

        game_box = QGroupBox("Game")
        game_layout = QVBoxLayout(game_box)
        row = QHBoxLayout()
        row.addWidget(QLabel("Steam library:"))
        self.games_combo = QComboBox()
        self.games_combo.setMinimumWidth(260)
        self.games_combo.setToolTip("The folders under steamapps\\common of every Steam library on this PC.")
        self.games_combo.currentIndexChanged.connect(self._game_picked)
        row.addWidget(self.games_combo, 1)
        browse = QPushButton("Browse…")
        browse.setToolTip("Any folder: a game outside Steam, or a Heroic / Lutris / Bottles prefix.")
        browse.clicked.connect(self.browse_requested)
        row.addWidget(browse)
        game_layout.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(QLabel("Folder:"))
        self.game_path = QLineEdit()
        self.game_path.setPlaceholderText("Pick a game above or browse to its folder")
        self.game_path.returnPressed.connect(self._scan_clicked)
        self.game_path.textChanged.connect(lambda *_: self._update_buttons())
        row.addWidget(self.game_path, 1)
        self.scan = QPushButton("Scan")
        self.scan.clicked.connect(self._scan_clicked)
        row.addWidget(self.scan)
        game_layout.addLayout(row)
        layout.addWidget(game_box)

        found_box = QGroupBox("FSR 3.1 upscaler DLLs in that folder")
        found_layout = QVBoxLayout(found_box)
        self.table = _table(["DLL", "State", "Location"])
        self.table.itemSelectionChanged.connect(self._update_buttons)
        self.table.preferred_height = 110       # grows with the window, but leaves a small one to the How box
        found_layout.addWidget(self.table, 1)
        self.found_info = hint_label("Scan a game folder first.")
        found_layout.addWidget(self.found_info)
        layout.addWidget(found_box, 1)

        mode_box = QGroupBox("How")
        mode_layout = QVBoxLayout(mode_box)
        self.mode_group = QButtonGroup(self)
        self.mode_replace = QRadioButton("Replace the selected DLL")
        self.mode_replace.setChecked(True)
        # HelixSR Scaler for games without FSR 3.1 (owner, 20-11-2026)
        self.mode_scaler = QRadioButton("HelixSR Scaler next to the game's .exe")
        self.mode_group.addButton(self.mode_replace)
        self.mode_group.addButton(self.mode_scaler)
        self.mode_group.buttonToggled.connect(lambda *_: self._mode_changed())
        # What each mode does, behind an info symbol beside it (owner, 08-12-2026, in place of lines of text)
        self.replace_info = info_button(
            "For games with FSR 3.1. This is how HelixSR is meant to go in. The game calls FSR 3.1 and gets HelixSR. "
            "Above, pick the game's <code>amd_fidelityfx_upscaler_dx12.dll</code> or "
            "<code>amd_fidelityfx_dx12.dll</code>. Unreal games keep it under Engine\\Plugins\\…\\Win64. The "
            "game's file is kept as <code>*.original.dll</code>. Choose <b>AMD FSR</b> in the game. No launch "
            "options.", "About Replace the selected DLL")
        self.scaler_info = info_button(
            "For DLSS, XeSS and FSR 2 games, also DirectX 11 and Vulkan games. HelixSR Scaler is OptiScaler with "
            "HelixSR. HelixSR's own installer puts it into the game folder chosen above. It goes in as "
            "<code>dxgi.dll</code> unless the game has its own. The installer keeps what it replaces. Pick "
            "<b>DLSS</b> in the game. <b>Insert</b> opens HelixSR Scaler's menu. Remove puts everything back.",
            "About HelixSR Scaler")
        for radio, info in ((self.mode_replace, self.replace_info), (self.mode_scaler, self.scaler_info)):
            row = QHBoxLayout()
            row.addWidget(radio)
            row.addWidget(info)
            row.addStretch(1)
            mode_layout.addLayout(row)
        layout.addWidget(mode_box)

        actions = QHBoxLayout()
        actions.addStretch(1)
        self.remove = QPushButton("Remove HelixSR")
        self.remove.setToolTip("Delete HelixSR's files and put the game's original DLL back.")
        self.remove.clicked.connect(self._remove_clicked)
        actions.addWidget(self.remove)
        self.deploy = accent_button("Deploy HelixSR", "Copy HelixSR into the game as chosen above.")
        self.deploy.clicked.connect(self._deploy_clicked)
        actions.addWidget(self.deploy)
        layout.addLayout(actions)
        self._mode_changed()

    # ---------------------------------------------------------------- data in
    def set_games(self, games: list[Path]) -> None:
        current = self.games_combo.currentData()
        self.games = games
        self.games_combo.blockSignals(True)
        self.games_combo.clear()
        self.games_combo.addItem("— pick a game —" if games else "— no Steam library found —", None)
        for game in games:
            self.games_combo.addItem(game.name, game)
            self.games_combo.setItemData(self.games_combo.count() - 1, plain_tooltip(str(game)),
                                         Qt.ItemDataRole.ToolTipRole)
        if current is not None:
            self.games_combo.setCurrentIndex(self._game_index(current))
        self.games_combo.blockSignals(False)

    def _game_index(self, path: Path) -> int:
        """Combo index of *path* (0 = the placeholder). findData() compares Python objects by identity."""
        for index in range(1, self.games_combo.count()):
            if self.games_combo.itemData(index) == path:
                return index
        return 0

    def set_game_path(self, path: Path) -> None:
        self.game_path.setText(str(path))
        self.games_combo.blockSignals(True)
        self.games_combo.setCurrentIndex(self._game_index(path))
        self.games_combo.blockSignals(False)
        self.scan_requested.emit(path)

    def set_payload_ready(self, ready: bool, scaler: bool = False) -> None:
        self.payload_ready = ready
        self.scaler_ready = scaler              # HLX DLSS's network built
        self._update_buttons()

    def show_found(self, found: list[GameDll], game_dir: Path, error: str = "") -> None:
        self.found = found
        self.table.setRowCount(len(found))
        for row, info in enumerate(found):
            try:
                where = str(info.path.parent.relative_to(game_dir)) or "."
            except ValueError:
                where = str(info.path.parent)
            self.table.setItem(row, 0, _item(info.path.name))
            self.table.setItem(row, 1, _item(info.state))
            self.table.setItem(row, 2, _item(where, str(info.path)))
        if error:
            self.found_info.setText(error)
        elif not found:
            self.found_info.setText(("No FSR 3.1 upscaler DLL in this folder. The game may not ship FSR 3.1 as a "
                                     "separate DLL. Use HelixSR Scaler below, or check the game's folder."))
        else:
            self.found_info.setText(("{0} DLL(s) found. Select the one the game loads, usually the only one "
                                     "or the shallowest.").format(len(found)))
            self.table.selectRow(0)
        self._update_buttons()

    # ---------------------------------------------------------------- state
    def selected(self) -> GameDll | None:
        rows = {index.row() for index in self.table.selectedIndexes()}
        if len(rows) != 1:
            return None
        row = rows.pop()
        return self.found[row] if 0 <= row < len(self.found) else None

    def mode(self) -> str:
        return MODE_SCALER if self.mode_scaler.isChecked() else MODE_REPLACE

    def game_dir(self) -> Path | None:
        text = self.game_path.text().strip()
        return Path(text).expanduser() if text else None

    def _game_picked(self, index: int) -> None:
        game = self.games_combo.itemData(index)
        if isinstance(game, Path):
            self.set_game_path(game)

    def _scan_clicked(self) -> None:
        game = self.game_dir()
        if game is not None:
            self.set_game_path(game)

    def _mode_changed(self) -> None:
        self._update_buttons()

    def _update_buttons(self) -> None:
        info = self.selected()
        if self.mode() == MODE_SCALER:
            game = self.game_dir()
            self.deploy.setEnabled(self.scaler_ready and game is not None)
            self.remove.setEnabled(game is not None)
            self.deploy.setToolTip("HLX DLSS's network is not built yet. Use Download and build on the Setup page."
                                   if not self.scaler_ready else "Choose a game folder first." if game is None else
                                   "Put HelixSR Scaler into the game, next to its .exe.")
        else:
            self.deploy.setEnabled(self.payload_ready and info is not None)
            self.remove.setEnabled(info is not None and info.deployed)
            self.deploy.setToolTip("Get HelixSR on the Setup page first." if not self.payload_ready else
                                   "Select a DLL in the list." if info is None else
                                   "Replace {0} with HLX FSR 4.".format(info.path.name))

    def _deploy_clicked(self) -> None:
        self.deploy_requested.emit(self.selected(), self.mode())

    def _remove_clicked(self) -> None:
        self.remove_requested.emit(self.selected(), self.mode())

