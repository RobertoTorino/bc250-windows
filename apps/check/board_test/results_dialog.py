# SPDX-License-Identifier: GPL-3.0-or-later
"""Print results, from the window's menu, as Bazzite's: the results card in a preview first, then Save (a PNG
where you choose), Copy (the picture on the clipboard, to paste in a chat or a forum post) or Show in folder. Show in
folder stands in for Bazzite's Share menu, which is KDE's: it writes the card to SHARE_NAME in *folder*, overwritten
each time, and opens Explorer with the card selected, where Windows' own Share is on its right-click menu."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from bc250_core import platform
from bc250_core.platform import private
from bc250_core.text import window_title

from . import dialogs

SHARE_NAME = "results-card.png"
PREVIEW = QSize(720, 560)       # the card scaled down to fit in this, never up


class ResultsCardDialog(QDialog):
    """The card at a readable size with Save, Copy and Show in folder. *save* is the window's Save (the file dialog);
    *folder* is where Show in folder writes the card; *show* opens Explorer on a file (core's show_in_folder). It is
    kept as reveal, since QDialog has a show() of its own."""

    shared = pyqtSignal(str)                    # a line for the window

    def __init__(self, card: QPixmap, save: Callable[[QPixmap], None], folder: Path,
                 show: Callable[[Path], bool] = platform.show_in_folder, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(window_title("Results card"))
        self.card, self.save_card, self.folder, self.reveal = card, save, folder, show
        layout = QVBoxLayout(self)
        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        shown = card if card.width() <= PREVIEW.width() and card.height() <= PREVIEW.height() else card.scaled(
            PREVIEW, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.picture.setPixmap(shown)
        layout.addWidget(self.picture, 1)
        row = QHBoxLayout()
        self.save_button = dialogs.button("Save", "As a PNG", "Save the card as a PNG where you choose.")
        self.copy_button = dialogs.button("Copy", "To the clipboard", "Put the card on the clipboard, to paste it in a "
                                      "chat or a forum post.")
        self.folder_button = dialogs.button("Show in folder", "In Explorer", "Save the card and show it in Explorer. "
                                        "Its right-click menu can share it.")
        self.save_button.clicked.connect(self._save)
        self.copy_button.clicked.connect(self.copy)
        self.folder_button.clicked.connect(self.show_in_folder)
        for button in (self.save_button, self.copy_button, self.folder_button):
            row.addWidget(button)
        layout.addLayout(row)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.accept)
        layout.addWidget(close)

    def _save(self) -> None:
        self.save_card(self.card)

    def copy(self) -> None:
        QApplication.clipboard().setPixmap(self.card)
        self.shared.emit("Results card copied: paste it where you want to share it.")

    def card_file(self) -> Path:
        """The card written for sharing: SHARE_NAME in *folder*, overwritten each time."""
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / SHARE_NAME
        if not self.card.save(str(path), "PNG"):
            raise OSError(f"Could not write the card to {private(path)}.")
        return path

    def show_in_folder(self) -> str:
        """The card written to *folder* and shown in Explorer; returns the line it says, or the error."""
        try:
            path = self.card_file()
        except OSError as exc:
            return self._say(str(exc), error=True)
        if self.reveal(path):
            return self._say(f"Explorer shows the card ({private(path)}). Right-click it to share it.")
        return self._say(f"Explorer did not open. The card is at {private(path)}.", error=True)

    def _say(self, text: str, error: bool = False) -> str:
        if error:
            dialogs.tell(self, "Results card", text)
        self.shared.emit(text)
        return text
