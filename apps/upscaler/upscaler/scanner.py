# SPDX-License-Identifier: GPL-3.0-or-later
"""Looks through the games' folders for an AMD FSR 3.1 DLL, off the GUI thread."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QObject, QThread, pyqtSignal

from .backend import GameScan, scan_game


class GameScanner(QThread):
    """Looks through game folders one by one; scanned(GameScan) arrives on the GUI thread for each."""

    scanned = pyqtSignal(object)

    def __init__(self, games: list[tuple[Path, str]], payload_dir: Path, parent: QObject | None = None):
        super().__init__(parent)
        self.games, self.payload_dir = games, payload_dir
        self._cancel = False

    def cancel(self) -> None:
        self._cancel = True

    def run(self) -> None:
        for folder, app_id in self.games:
            if self._cancel:
                return
            try:
                scan = scan_game(folder, self.payload_dir, app_id, cancelled=lambda: self._cancel)
            except OSError:
                scan = GameScan(folder, [], app_id)
            if not self._cancel:
                self.scanned.emit(scan)
