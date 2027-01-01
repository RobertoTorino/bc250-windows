# SPDX-License-Identifier: GPL-3.0-or-later
"""Print: the picture saved, copied and shared."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPixmap
from PyQt6.QtWidgets import QApplication, QFileDialog

from bc250_core import picture_dialog, symbols
from bc250_core.picture_dialog import PREVIEW, PictureDialog, share_folder


@pytest.fixture
def made(qapp, tmp_path):
    picture = QPixmap(1000, 400)
    picture.fill(QColor("#ba68c8"))
    dialog = PictureDialog(picture, "Game: a/b", tmp_path / "share")
    yield dialog
    dialog.close()


def test_the_preview_is_scaled_down(made):
    assert made.shown.pixmap().width() == PREVIEW.width()
    assert made.file_name == "Game a b.png"


def test_save_adds_the_ending(made, tmp_path, monkeypatch):
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(tmp_path / "mine"), ""))
    made.save_pill.click()
    assert QPixmap(str(tmp_path / "mine.png")).width() == 1000 and made.note.text().startswith("Saved as")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a: (str(tmp_path / "none/mine.png"), ""))
    made.save_pill.click()
    assert made.note.text().startswith("Not saved")


def test_copy(made):
    made.copy_pill.click()
    assert QApplication.clipboard().pixmap().width() == 1000 and made.note.text().startswith("Copied")


def test_share(made, monkeypatch):
    shown = []
    monkeypatch.setattr(picture_dialog, "show_in_folder", lambda target: shown.append(target) or True)
    made.folder.mkdir()
    (made.folder / "before.png").write_bytes(b"")
    made.share_pill.click()
    assert shown == [made.folder / "Game a b.png"] and [p.name for p in made.folder.iterdir()] == ["Game a b.png"]
    assert made.note.text() == "File Explorer shows the picture."


def test_share_says_what_failed(made, monkeypatch):
    monkeypatch.setattr(picture_dialog, "show_in_folder", lambda _target: False)
    made.share()
    assert made.note.text().startswith("File Explorer did not open. The picture is ")
    made.folder = made.folder / "Game a b.png"                  # a file stands where the folder should be
    made.share()
    assert made.note.text().startswith("Not shared: ")


def test_the_share_folder_is_the_apps_own(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert share_folder("my-app") == tmp_path / "bc250-windows-suite" / "my-app" / "shared-picture"


def test_the_cross_closes_it(made):
    """The view shows it without a title bar: with a mouse alone there was no way out (owner, 01-01-2027)."""
    closed = []
    made.rejected.connect(lambda: closed.append(True))
    made.close_symbol.click()
    assert closed == [True] and made.close_symbol.toolTip() == "Close"


def test_the_cross_shows_where_there_is_no_title_bar(qapp, tmp_path):
    seen = {}
    for bare in (True, False):
        dialog = PictureDialog(QPixmap(1000, 400), "Game", tmp_path)
        dialog.setWindowFlag(Qt.WindowType.FramelessWindowHint, bare)
        dialog.show()
        seen[bare] = dialog.close_symbol.isVisible()
        assert dialog.focusWidget() is dialog.save_pill
        right = dialog.close_symbol.geometry().right()
        assert dialog.width() - dialog.layout().contentsMargins().right() - 2 <= right < dialog.width()
        dialog.close()
    assert seen == {True: True, False: False}


def test_the_camera_is_drawn(qapp):
    symbol = symbols.RoundSymbol("Print", symbols.camera)
    assert symbol.width() == 28 and not symbol.grab().isNull()
