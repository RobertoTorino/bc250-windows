# SPDX-License-Identifier: GPL-3.0-or-later
"""The share window for the results file: three ways, each a pill.

  * Google Drive opens Google Drive in the browser, and Explorer with the file selected, to drag it there.
  * Copy to Clipboard puts the file on the clipboard, as Explorer's Copy does. Paste it in a folder or a chat.
  * Send via Bluetooth opens Windows' own Bluetooth file transfer (fsquirt.exe), and Explorer with the file selected.
    Choose Send files there, then the file.

After Google Drive and Copy to Clipboard the window says what was done and closes after a few seconds. After
Bluetooth, Bluetooth's own window shows how it goes. The window stays above the other windows and has no button in
the taskbar."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from PyQt6.QtCore import QMimeData, Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from bc250_core.platform import private
from bc250_core.theme import BLUE
from bc250_core.widgets import ActionPill, same_width

from . import APP_NAME

DRIVE_URL = "https://drive.google.com/"
DRIVE_DONE = "Google Drive opens in your browser. Upload the file there and share it."
COPIED = "The file is copied. Paste it where you want it."
BLUETOOTH = "Bluetooth's window opens. Choose Send files, then the file that Explorer shows."
CLOSE_MS = 5000


def fsquirt() -> Path:
    """Windows' Bluetooth file transfer, from the system folder."""
    return Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "fsquirt.exe"


def show_in_explorer(path: Path) -> None:
    try:
        subprocess.Popen(["explorer", f"/select,{path}"])
    except OSError:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))


class ShareDialog(QDialog):
    def __init__(self, path: Path, parent: QWidget | None = None):
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.path = path
        self.setWindowTitle(f"{APP_NAME} · Share")
        layout = QVBoxLayout(self)
        self.heading = QLabel(f"Share {path.name} with:")
        self.heading.setStyleSheet("font-weight:700;")
        layout.addWidget(self.heading)
        row = QHBoxLayout()
        self.drive = ActionPill("Google Drive", "In the browser", "Opens Google Drive, and Explorer with the file.",
                                BLUE)
        self.copy = ActionPill("Copy", "To the clipboard", "Copies the file. Paste it in a folder or a chat.", BLUE)
        self.bluetooth = ActionPill("Bluetooth", "To a paired device", "Opens Windows' Bluetooth file transfer.", BLUE)
        self.bluetooth.setEnabled(fsquirt().is_file())
        self.drive.clicked.connect(self._drive)
        self.copy.clicked.connect(self._copy)
        self.bluetooth.clicked.connect(self._bluetooth)
        for pill in (self.drive, self.copy, self.bluetooth):
            row.addWidget(pill)
        same_width([self.drive, self.copy, self.bluetooth])
        layout.addLayout(row)
        self.done = QLabel()
        self.done.setWordWrap(True)
        self.done.hide()
        layout.addWidget(self.done)
        where = QLabel(private(path))
        where.setStyleSheet("font-size:12px;")
        where.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(where)

    def finish(self, text: str) -> None:
        """Says what was done, then closes by itself."""
        self.done.setText(text)
        self.done.show()
        for pill in (self.drive, self.copy, self.bluetooth):
            pill.setEnabled(False)
        QTimer.singleShot(CLOSE_MS, self.accept)

    def _drive(self) -> None:
        QDesktopServices.openUrl(QUrl(DRIVE_URL))
        show_in_explorer(self.path)
        self.finish(DRIVE_DONE)

    def _copy(self) -> None:
        data = QMimeData()
        data.setUrls([QUrl.fromLocalFile(str(self.path))])
        QApplication.clipboard().setMimeData(data)
        self.finish(COPIED)

    def _bluetooth(self) -> None:
        try:
            subprocess.Popen([str(fsquirt())])
        except OSError:
            self.done.setText("Windows' Bluetooth file transfer could not start.")
            self.done.show()
            return
        show_in_explorer(self.path)
        self.finish(BLUETOOTH)
