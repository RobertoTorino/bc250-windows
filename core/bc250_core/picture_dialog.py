# SPDX-License-Identifier: GPL-3.0-or-later
"""Print: a picture of what an app's window shows, in a preview first, then Save, Copy or Share, as in the Bazzite suite.
Save writes a PNG where the user chooses. Copy puts the picture on the clipboard. Share writes the picture to a folder of
the app first, overwritten each time, and shows it in File Explorer, whose own Share sends it on. The app draws the
picture and opens the dialog from a camera symbol (symbols.camera). The Close symbol of the
full-screen window's title row is at the top right, beside the title, where the dialog has no title bar, as in that
view: a mouse has no Escape."""

from __future__ import annotations

import re
from pathlib import Path

from PyQt6.QtCore import QSize, QStandardPaths, Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .platform import app_data, private, show_in_folder
from .full import design, glyphs, popups
from .full.view import SymbolButton
from .widgets import ActionPill, hint_label, same_width

PREVIEW = QSize(720, 560)       # the picture scaled down to fit in this, never up


def share_folder(app_id: str) -> Path:
    """A folder for the shared picture alone, since the one before it is deleted there."""
    return app_data(app_id) / "shared-picture"


class PictureDialog(QDialog):
    """*picture* at a readable size with its pills. *name* is its title and its file's name, *folder* where Share
    writes it (share_folder()). *preview*: the size it fits in here."""

    def __init__(self, picture: QPixmap, name: str, folder: Path, parent: QWidget | None = None,
                 preview: QSize = PREVIEW):
        super().__init__(parent)
        self.setWindowTitle("Print")
        self.picture, self.name, self.folder = picture, name, folder
        self.file_name = (re.sub(r'[\\/:*?"<>|\x00-\x1f\s]+', " ", name).strip(" .") or "picture") + ".png"
        layout = QVBoxLayout(self)
        shown = self.shown = QLabel()
        shown.setAlignment(Qt.AlignmentFlag.AlignCenter)
        fits = picture.width() <= preview.width() and picture.height() <= preview.height()
        shown.setPixmap(picture if fits else picture.scaled(
            preview, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        layout.addWidget(shown, 1)
        row = QHBoxLayout()
        self.save_pill = ActionPill("Save", "As a picture", "Save the picture as a PNG where you choose")
        self.copy_pill = ActionPill("Copy", "To paste it", "Put the picture on the clipboard, to paste it in a chat")
        self.share_pill = ActionPill("Share", "From File Explorer", "Show the picture in File Explorer, to share it from there")
        self.save_pill.clicked.connect(self.save)
        self.copy_pill.clicked.connect(self.copy)
        self.share_pill.clicked.connect(self.share)
        pills = [self.save_pill, self.copy_pill, self.share_pill]
        same_width(pills)
        for pill in pills:
            row.addWidget(pill)
        self.close_symbol = SymbolButton(glyphs.close, "Close")
        self.close_symbol.setParent(self)
        self.close_symbol.clicked.connect(self.reject)
        self.note = hint_label("")              # what Save, Copy or Share did
        row.addWidget(self.note, 1)
        layout.addLayout(row)
        self.save_pill.setFocus()               # not the Close symbol: a press too many would close the picture

    def place_close(self) -> None:
        """The Close symbol at the top right, level with the title the view puts there and at the view's size. Hidden
        under a title bar, which has its own."""
        self.close_symbol.set_scale(popups.px(design.SYMBOL_PX) / design.SYMBOL_PX)
        self.close_symbol.setVisible(bool(self.windowFlags() & Qt.WindowType.FramelessWindowHint))
        self.layout().activate()
        edges, first = self.layout().contentsMargins(), self.layout().itemAt(0)
        level = first.geometry().center().y() if first.widget() is not self.shown else edges.top()
        self.close_symbol.move(self.width() - edges.right() - self.close_symbol.width(),
                               max(edges.top() // 3, level - self.close_symbol.height() // 2))
        self.close_symbol.raise_()

    def showEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().showEvent(event)
        self.place_close()

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        self.place_close()

    def save(self) -> None:
        pictures = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
        target, _filter = QFileDialog.getSaveFileName(self, "Save the picture", str(Path(pictures) / self.file_name),
                                                      "PNG picture (*.png)")
        if not target:
            return
        if not target.lower().endswith(".png"):
            target += ".png"
        saved = self.picture.save(target, "PNG")
        self.note.setText(f"Saved as {private(target)}" if saved else f"Not saved: {private(target)}")

    def copy(self) -> None:
        QApplication.clipboard().setPixmap(self.picture)
        self.note.setText("Copied. Paste it where you want to share it.")

    def share(self) -> None:
        """The picture written to the app's folder and shown in File Explorer. The note says what came of it."""
        path = self.folder / self.file_name
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            for old in self.folder.glob("*.png"):       # the picture shared before this one
                old.unlink()
        except OSError as error:
            self.note.setText(f"Not shared: {private(error.strerror or str(error))}")
            return
        if not self.picture.save(str(path), "PNG"):
            self.note.setText(f"Not shared. {private(path)} could not be written.")
        else:
            self.note.setText("File Explorer shows the picture." if show_in_folder(path) else
                              f"File Explorer did not open. The picture is {private(path)}")
