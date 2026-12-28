# SPDX-License-Identifier: GPL-3.0-or-later
"""The window's own parts: the search field, the level as a colored word, and the line with what was found in the accent."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime

from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QApplication, QLineEdit, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QTableWidgetItem

from bc250_core import platform
from bc250_core.full import design, glyphs
from bc250_core.full.pages import Table
from bc250_core.full.view import ARROWS
from bc250_core.theme import ORANGE
from bc250_core.widgets import accent, current_theme

from .records import CRITICAL, ERROR, LEVELS, WARNING

GRAY, BLACK = "#909090", "#000000"
FIELD_H, FIELD_FONT, FOUND_FONT = 92, 38, 26


def level_color(level: int) -> str:
    return {CRITICAL: ORANGE, ERROR: ORANGE, WARNING: accent()}.get(level, GRAY)


def stamp(time: float) -> str:
    return datetime.fromtimestamp(time).strftime("%d-%m-%Y %H:%M:%S")


def paint_level(painter: QPainter, rect: QRectF, level: int, pixels: int) -> None:
    """The word of a level. CRITICAL is black on orange, so it differs from ERROR without a color of its own."""
    word, font = LEVELS[level], painter.font()
    font.setPixelSize(pixels)
    font.setBold(True)
    painter.setFont(font)
    if level == CRITICAL:
        wide, high = painter.fontMetrics().horizontalAdvance(word) + 0.7 * pixels, 1.45 * pixels
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(ORANGE))
        painter.drawRoundedRect(QRectF(rect.left() - 0.35 * pixels, rect.center().y() - high / 2, wide, high), 7, 7)
    painter.setPen(QColor(BLACK if level == CRITICAL else level_color(level)))
    painter.drawText(rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, word)


class Field(QLineEdit):
    """The search field. Enter searches. A on a controller opens Windows' touch keyboard, which has an Enter of its own."""

    moved = pyqtSignal(str)
    asked = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.found = ""
        self.setPlaceholderText("Search")
        self.setAccessibleName("Search")
        self.setMaxLength(200)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        theme = current_theme()
        self.setFixedHeight(round(FIELD_H * scale))
        self.setStyleSheet(f"QLineEdit {{ background:#0a0a0a; color:{theme.text}; font-size:{round(FIELD_FONT * scale)}px; "
                           f"font-weight:700; border:{max(2, round(4 * scale))}px solid {accent()}; "
                           f"border-radius:{round(design.SYMBOL_RADIUS * scale)}px; }}")
        self.setTextMargins(round(90 * scale), 0, round(220 * scale), 0)

    def show_found(self, text: str) -> None:
        self.found = text
        self.update()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        key = event.key()
        if key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            self.moved.emit(ARROWS[key])
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if event.spontaneous():
                self.asked.emit()
            else:                                       # a controller's A: core sends the key itself
                self.keyboard()
        else:
            super().keyPressEvent(event)

    def keyboard(self) -> None:
        try:
            platform.toggle_touch_keyboard()
        except OSError:
            try:
                platform.start_touch_keyboard()
            except OSError:
                self.asked.emit()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().paintEvent(event)
        painter, s = QPainter(self), self.scale
        side = round(52 * s)
        glyphs.icon(glyphs.view, accent()).paint(painter, round(26 * s), (self.height() - side) // 2, side, side)
        if self.found:
            font = painter.font()
            font.setPixelSize(round(FOUND_FONT * s))
            painter.setFont(font)
            painter.setPen(QColor(accent()))
            painter.drawText(self.rect().adjusted(0, 0, -round(28 * s), 0),
                             Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, self.found)


class _Cell(QStyledItemDelegate):
    """A cell with Qt's own background and a text of ours."""

    def background(self, painter: QPainter, option, index) -> str:
        whole = QStyleOptionViewItem(option)
        self.initStyleOption(whole, index)
        text, whole.text = whole.text, ""
        (option.widget.style() if option.widget else QApplication.style()).drawControl(
            QStyle.ControlElement.CE_ItemViewItem, whole, painter, option.widget)
        return text


class LevelCell(_Cell):
    def paint(self, painter: QPainter, option, index) -> None:
        text = self.background(painter, option, index)
        painter.save()
        size = option.widget.font().pixelSize() if option.widget else 20
        left = option.widget.scale if hasattr(option.widget, "scale") else 1.0
        paint_level(painter, QRectF(option.rect).adjusted(16 * left, 0, 0, 0), LEVELS.index(text), max(10, round(size * 0.9)))
        painter.restore()


class MarkedCell(_Cell):
    """The text with every word that was looked for in the accent."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.words: Sequence[str] = ()

    def parts(self, text: str) -> list[tuple[str, bool]]:
        found, low, at = [], text.lower(), 0
        words = [w.lower() for w in self.words]
        while at < len(text):
            places = [(place, -len(w)) for w in words if (place := low.find(w, at)) >= 0]
            if not places:
                break
            place, length = min(places)
            if place > at:
                found.append((text[at:place], False))
            found.append((text[place:place - length], True))
            at = place - length
        return [*found, (text[at:], False)] if at < len(text) else found

    def paint(self, painter: QPainter, option, index) -> None:
        text = self.background(painter, option, index)
        painter.save()
        painter.setClipRect(option.rect)
        painter.setFont(option.font)
        edge = round(12 * getattr(option.widget, "scale", 1.0))
        rect = option.rect.adjusted(edge, 0, -edge, 0)
        metrics, x = painter.fontMetrics(), rect.left()
        for part, marked in self.parts(metrics.elidedText(text, Qt.TextElideMode.ElideRight, rect.width())):
            painter.setPen(QColor(accent() if marked else current_theme().text))
            painter.drawText(x, rect.top(), rect.right() - x + 2, rect.height(), Qt.AlignmentFlag.AlignVCenter, part)
            x += metrics.horizontalAdvance(part)
        painter.restore()


class Lines(Table):
    """A table of lines. A, Enter or a double-click on one gives its row to *chosen*."""

    chosen = pyqtSignal(int)

    def __init__(self, columns: Sequence[str], wide: int) -> None:
        super().__init__(columns, wide)
        self.scale = 1.0
        self.marked = MarkedCell(self)
        self.setItemDelegateForColumn(1, LevelCell(self))
        self.setItemDelegateForColumn(wide, self.marked)
        self.cellDoubleClicked.connect(lambda row, _column: self.chosen.emit(row))

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        super().set_scale(scale)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space) and self.currentRow() >= 0:
            self.chosen.emit(self.currentRow())
        else:
            super().keyPressEvent(event)

    def fill(self, rows: Sequence[Sequence[str]], words: Sequence[str] = ()) -> None:
        self.marked.words = words
        self.setUpdatesEnabled(False)
        self.setRowCount(len(rows))
        for y, row in enumerate(rows):
            for x, value in enumerate(row):
                self.setItem(y, x, QTableWidgetItem(value))
        self.setUpdatesEnabled(True)
        self.scrollToTop()


def one_line(text: str) -> str:
    return " ".join(text.split())


Mask = Callable[[str], str]
