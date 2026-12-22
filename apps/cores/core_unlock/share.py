# SPDX-License-Identifier: GPL-3.0-or-later
"""The three ways to share the results file, the entries of the Share menu. Each returns what the window says then.

  * Google Drive opens Google Drive in the browser, and Explorer with the file selected, to drag it there.
  * Copy puts the file on the clipboard, as Explorer's Copy does. Paste it in a folder or a chat.
  * Bluetooth opens Windows' own Bluetooth file transfer (fsquirt.exe), and Explorer with the file selected. Choose
    Send files there, then the file."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from PyQt6.QtCore import QMimeData, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QApplication

DRIVE_URL = "https://drive.google.com/"
DRIVE_DONE = "Google Drive opens in your browser. Upload the file there and share it."
COPIED = "The file is copied. Paste it where you want it."
BLUETOOTH = "Bluetooth's window opens. Choose Send files, then the file that Explorer shows."
NO_BLUETOOTH = "Windows' Bluetooth file transfer could not start."


def fsquirt() -> Path:
    """Windows' Bluetooth file transfer, from the system folder."""
    return Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "fsquirt.exe"


def show_in_explorer(path: Path) -> None:
    try:
        subprocess.Popen(["explorer", f"/select,{path}"])
    except OSError:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))


def drive(path: Path) -> str:
    QDesktopServices.openUrl(QUrl(DRIVE_URL))
    show_in_explorer(path)
    return DRIVE_DONE


def copy(path: Path) -> str:
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(path))])
    QApplication.clipboard().setMimeData(data)
    return COPIED


def bluetooth(path: Path) -> str:
    try:
        subprocess.Popen([str(fsquirt())])
    except OSError:
        return NO_BLUETOOTH
    show_in_explorer(path)
    return BLUETOOTH
