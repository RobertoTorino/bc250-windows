# SPDX-License-Identifier: GPL-3.0-or-later
"""The Saves page: the saves shadPS4 keeps, each under its game's title, the chosen save's picture and what the game says
of it, and export, import and delete (saves.py). A PS4 keeps each save as a folder, so there is no card to choose or
to format. Nothing is taken in or deleted while shadPS4 runs."""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QFileDialog, QGridLayout, QPlainTextEdit, QVBoxLayout, QWidget

from bc250_core import window_title
from bc250_core.full import design, popups
from bc250_core.full.pages import Output
from bc250_core.full.view import surface
from bc250_core.platform import private
from bc250_core.theme import muted, ring
from bc250_core.widgets import current_theme

from . import saves
from .lists import ListTable, button, enable
from .saves import Save, SaveError

RUNNING = "shadPS4 is running. Close it before you change a save. Otherwise it writes its own copy over the change."
NO_SAVE = "Choose a save first."
LONGEST = 40                            # characters of a save's title in the table; the page shows it whole beside it


def _short(text: str) -> str:
    return text if len(text) <= LONGEST else text[:LONGEST - 1].rstrip() + "…"


class SavePicture(QWidget):
    """The chosen save's own picture (icon0.png, 228 by 128), as wide as its place."""

    def __init__(self) -> None:
        super().__init__()
        self.pixmap = QPixmap()
        self.setAccessibleName("The save's picture")

    def show_picture(self, data: bytes | None) -> None:
        self.pixmap = QPixmap()
        if data:
            self.pixmap.loadFromData(data)
        self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        self.setFixedHeight(round(self.width() * 9 / 16))

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        painter, theme = QPainter(self), current_theme()
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        if self.pixmap.isNull():
            radius = popups.px(design.SYMBOL_RADIUS)
            painter.setPen(QPen(QColor(ring(theme)), 2))
            painter.setBrush(surface(self))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), radius, radius)
            font = QFont(self.font())
            font.setPixelSize(popups.px(design.OUTPUT_FONT))
            painter.setFont(font)
            painter.setPen(QColor(muted(theme)))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No picture" if self.isEnabled() else "")
            return
        size = self.pixmap.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        corner = QPointF((self.width() - size.width()) / 2, (self.height() - size.height()) / 2)
        painter.drawPixmap(QRectF(corner.x(), corner.y(), size.width(), size.height()), self.pixmap,
                           QRectF(self.pixmap.rect()))


class SavesPage(QWidget):
    """*home*: shadPS4's own folder; *titles*: the games found, code to title, for the Game column; *running*:
    whether shadPS4 runs; *say*: the window's line and log, for what the page does; *confirm*: asks a question."""

    def __init__(self, home: Path, titles: Callable[[], dict[str, str]], running: Callable[[], bool],
                 say: Callable[[str, bool], None], confirm: Callable[..., bool] = popups.confirm) -> None:
        super().__init__()
        self.home, self.titles, self.running, self.say, self.confirm = home, titles, running, say, confirm
        self.saves: list[Save] = []
        self.export_button = button("Export", "To a .zip", self.on_export)
        self.import_button = button("Import", "From a .zip", self.on_import, "Puts the saves from a .zip in shadPS4's "
                                    "save folder")
        self.delete_button = button("Delete", "Asks first", self.on_delete)
        self.table = ListTable(("Game", "Save", "Size", "Saved"), several=True)
        self.table.itemSelectionChanged.connect(self._show_chosen)
        self.table.activated.connect(lambda _index: self.export_button.setFocus())
        self.picture = SavePicture()
        self.details = Output()
        self.details.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.details.setMinimumSize(1, 1)
        whole, buttons, lower = QVBoxLayout(self), QGridLayout(), QGridLayout()
        for x, each in enumerate((self.export_button, self.import_button, self.delete_button)):
            buttons.addWidget(each, 0, x)
            buttons.setColumnStretch(x, 1)
        lower.addWidget(self.table, 0, 0, 2, 1)
        lower.addWidget(self.picture, 0, 1)
        lower.addWidget(self.details, 1, 1)
        lower.setRowStretch(1, 1)
        lower.setColumnStretch(0, 7)
        lower.setColumnStretch(1, 2)
        whole.addLayout(buttons)
        whole.addLayout(lower, 1)

    # --- State ------------------------------------------------------------------------------------------------

    def load(self) -> None:
        """Reads the disk again; the saves that were chosen stay chosen."""
        self.saves = saves.find_saves(self.home)
        titles = self.titles()
        self.table.show_lines([str(save.folder) for save in self.saves], [
            (((titles.get(save.title_id, save.title_id), None), (_short(save.label), None),
              (saves.size_text(save.size), None),
              (time.strftime("%d-%m-%y %H:%M", time.localtime(save.saved)), None)), private(save.folder))
            for save in self.saves])
        self._show_chosen()

    def hint(self) -> str:
        if not self.saves:
            return "No saves yet. A game makes its own."
        size = saves.size_text(sum(save.size for save in self.saves))
        return f"The saves shadPS4 keeps, {size} in all. Nothing changes here while shadPS4 runs."

    def chosen(self) -> list[Save]:
        keys = self.table.chosen_keys()
        return [save for save in self.saves if str(save.folder) in keys]

    def _show_chosen(self) -> None:
        chosen = self.chosen()
        for each, tooltip in ((self.export_button, "Writes the chosen saves to one .zip, to keep or to share"),
                              (self.delete_button, "Deletes the chosen saves from shadPS4's save folder")):
            enable(each, "" if chosen else NO_SAVE, tooltip)
        self.picture.setEnabled(bool(chosen))
        self.picture.show_picture(saves.icon(chosen[0]) if chosen else None)
        lines = [chosen[0].label, chosen[0].detail, f"And {len(chosen) - 1} more." if len(chosen) > 1 else ""] \
            if chosen else []
        self.details.setPlainText("\n\n".join(filter(None, lines)))

    # --- Actions ----------------------------------------------------------------------------------------------

    def _do(self, job: Callable[[], str]) -> None:
        try:
            message, ok = job(), True
        except SaveError as error:
            message, ok = str(error), False
        self.load()
        self.say(message, ok)

    def _refuse_while_running(self) -> bool:
        if self.running():
            self.say(RUNNING, False)
            return True
        return False

    def on_import(self) -> None:
        file, _ = QFileDialog.getOpenFileName(self, window_title("Import saves"), str(Path.home()),
                                              "PS4 saves in a .zip (*.zip)")
        if file:
            self.import_file(Path(file))

    def import_file(self, file: Path) -> None:
        """The saves of a .zip onto the disk; a save that is there already is replaced after it asks."""
        if self._refuse_while_running():
            return
        try:
            names = saves.zip_saves(file)
        except SaveError as error:
            self.say(str(error), False)
            return
        there = [name for name in names if saves.save_folder(self.home).joinpath(*name.split('/')).exists()]
        if there and not self.confirm(self, "Replace the saves on the disk?",
                                      f"These saves in {file.name} are on the disk already ({len(there)}):\n\n"
                                      + "\n".join(f"  {name}" for name in there[:10])
                                      + ("\n  …" if len(there) > 10 else ""), "Replace"):
            self.say("Nothing was imported.", True)
            return
        self._do(lambda: saves.import_saves(self.home, file))

    def on_export(self) -> None:
        chosen = self.chosen()
        if not chosen:
            return
        name = chosen[0].name.replace("/", "-") if len(chosen) == 1 else "ps4-saves"
        file, _ = QFileDialog.getSaveFileName(self, window_title("Export saves"), str(Path.home() / f"{name}.zip"),
                                              "Zip file (*.zip)")
        if file:
            self.export_to(chosen, Path(file))

    def export_to(self, chosen: list[Save], target: Path) -> None:
        if target.suffix.lower() != ".zip":
            target = target.with_name(target.name + ".zip")
        self._do(lambda: saves.export_saves(chosen, target))

    def on_delete(self) -> None:
        chosen = self.chosen()
        if not chosen:
            return
        listed = "\n".join(f"  {s.label}" for s in chosen[:10]) + ("\n  …" if len(chosen) > 10 else "")
        if self.confirm(self, f"Delete {len(chosen)} save(s)?", f"{listed}\n\nA deleted save is gone. Export it first "
                        "to keep a copy.", "Delete"):
            self.delete(chosen)

    def delete(self, chosen: list[Save]) -> None:
        if self._refuse_while_running():
            return
        self._do(lambda: saves.delete_saves(chosen))
