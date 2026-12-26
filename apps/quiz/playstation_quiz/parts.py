# SPDX-License-Identifier: GPL-3.0-or-later
"""The quiz's own parts, on core's full-screen template: a category's tile, a low box with a value, an answer, the text
in the middle of a box, the bar of the time left, and the symbol of the music."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPolygonF
from PyQt6.QtWidgets import QLabel, QProgressBar, QSizePolicy

from bc250_core.full import design
from bc250_core.full.pages import ActionButton, StateButton, ValueBox
from bc250_core.theme import ORANGE, muted, ring
from bc250_core.widgets import accent, current_theme

TILE_SCALE = 1.2                        # a category's words are larger than an action's
VALUE_SCALE = 0.85                      # a value as high as an action, beside it in one row
CARD_FONT, BAR_H = 26, 14
Write = Callable[[Callable[[int], int], str], str]          # px() for the sizes, the muted color -> the HTML


def music(p: QPainter, color: QColor) -> None:
    """Two notes on one beam."""
    p.setBrush(color)
    p.drawEllipse(QRectF(13, 41, 11, 9))
    p.drawEllipse(QRectF(39, 37, 11, 9))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPolyline(QPolygonF([QPointF(24, 45), QPointF(24, 17), QPointF(50, 13), QPointF(50, 41)]))


class Tile(ActionButton):
    """A category, as high as the page allows."""

    def set_scale(self, scale: float) -> None:
        self.scale = scale * TILE_SCALE
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(round(design.ACTION_H * scale))


class Value(ValueBox):
    def set_scale(self, scale: float) -> None:
        self.scale = scale * VALUE_SCALE
        self.setFixedHeight(round(design.ACTION_H * scale))


class Answer(StateButton):
    """An answer over its number. One too long for its place is drawn smaller, never cut off."""

    def __init__(self) -> None:
        self.full = 1.0
        super().__init__("", "")
        policy = self.sizePolicy()
        policy.setRetainSizeWhenHidden(True)        # the question keeps its place with two answers and in a pause
        self.setSizePolicy(policy)

    def show_answer(self, text: str, number: int) -> None:
        self.setText(text.replace("\n", " "))
        self.show_state(str(number), None)
        self.setAccessibleName(f"{number}, {text}")
        self.fit()

    def set_scale(self, scale: float) -> None:
        self.full = scale
        super().set_scale(scale)
        self.fit()

    def fit(self) -> None:
        font = QFont(self.font())
        font.setBold(True)
        font.setPixelSize(round(design.ACTION_FONT * self.full))
        wide, room = QFontMetrics(font).horizontalAdvance(self.text()), self.width() - round(32 * self.full)
        self.scale = self.full * min(1.0, max(0.1, room / wide)) if wide else self.full
        self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        self.fit()


class Card(QLabel):
    """A box with a text in the middle: the question, the pause, or how the round went."""

    def __init__(self) -> None:
        super().__init__()
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.setMinimumHeight(1)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.scale, self.write = 1.0, None

    def show_text(self, write: Write) -> None:
        self.write = write
        self.setText(write(lambda size: round(size * self.scale), muted(current_theme())))

    def set_scale(self, scale: float) -> None:
        theme, self.scale = current_theme(), scale
        self.setStyleSheet(f"QLabel {{ font-size:{round(CARD_FONT * scale)}px; background:{theme.button_low}; "
                           f"color:{theme.text}; border:2px solid {ring(theme)}; "
                           f"border-radius:{round(design.SYMBOL_RADIUS * scale)}px; padding:{round(6 * scale)}px "
                           f"{round(18 * scale)}px; }}")
        if self.write is not None:
            self.show_text(self.write)


class TimeBar(QProgressBar):
    """The time left: the accent, and orange when little is left."""

    def __init__(self, seconds: int) -> None:
        super().__init__()
        self.setRange(0, seconds)
        self.setTextVisible(False)
        self.scale, self.low = 1.0, False
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        height = round(BAR_H * scale)
        self.setFixedHeight(height)
        self.setStyleSheet(f"QProgressBar {{ background:{current_theme().button}; border:none; "
                           f"border-radius:{height // 2}px; }} QProgressBar::chunk {{ "
                           f"background:{ORANGE if self.low else accent()}; border-radius:{height // 2}px; }}")

    def show_time(self, seconds: int, low: bool) -> None:
        self.setValue(min(seconds, self.maximum()))
        if low != self.low:
            self.low = low
            self.set_scale(self.scale)
