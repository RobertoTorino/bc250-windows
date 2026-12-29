# SPDX-License-Identifier: GPL-3.0-or-later
"""What the Driver page's own drawings share: their size, their words and the bar of a change."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from bc250_core.theme import ORANGE, muted
from bc250_core.widgets import current_theme

FASTER, SLOWER, SAME = "#43a047", ORANGE, "#6b6b6b"         # the words beside a color say it too
FILLS = 8.0                                     # % that fills a side of the bars
_V = Qt.AlignmentFlag.AlignVCenter
LEFT, RIGHT, CENTER = _V | Qt.AlignmentFlag.AlignLeft, _V | Qt.AlignmentFlag.AlignRight, _V | Qt.AlignmentFlag.AlignHCenter


class Painted(QWidget):
    """What is drawn in px at full size, on a widget of any scale."""
    scale = 1.0

    def begin(self, on=None) -> QPainter:
        painter = QPainter(on or self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(self.scale, self.scale)
        return painter

    def put(self, painter: QPainter, box: QRectF, text: str, size: int, bold: bool = False, gray: bool = False, side=LEFT,
            ink: str = "") -> None:
        font, theme = QFont(self.font()), current_theme()
        font.setPixelSize(size)
        font.setBold(bold)
        painter.setFont(font)
        painter.setPen(QColor(ink or (muted(theme) if gray else theme.text)))
        painter.drawText(box, side, painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, int(box.width())))

    def bar(self, painter: QPainter, middle: float, y: float, side: float, value: float | None, clear: bool) -> None:
        """From the line in the middle: to the left is slower, to the right is faster."""
        if value is not None:
            wide = max(3.0, side * min(abs(value), FILLS) / FILLS)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(SAME if not clear else FASTER if value > 0 else SLOWER))
            painter.drawRoundedRect(QRectF(middle if value > 0 else middle - wide, y - 11, wide, 22), 4, 4)
        painter.setPen(QPen(QColor(current_theme().text), 2))
        painter.drawLine(QPointF(middle, y - 21), QPointF(middle, y + 21))
