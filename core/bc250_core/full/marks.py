# SPDX-License-Identifier: GPL-3.0-or-later
"""The symbol in the lower left corner of a button that does more than open or show something (owner, 20-12-2026). There
are three kinds, each with a symbol of its own. A button of more than one kind shows only the highest."""

from __future__ import annotations

from collections.abc import Iterable

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF

RISK = "risk"                           # the user can lose something, such as unsaved work or files
BOARD = "board"                         # it changes the board, and the change stays after a restart
ADMINISTRATOR = "administrator"         # Windows asks for an administrator, and nothing changes for good
KINDS = (RISK, BOARD, ADMINISTRATOR)    # the highest first


def highest(kinds: Iterable[str]) -> str:
    """The kind that a button shows; "" for none. A kind that does not exist is a mistake in the app."""
    places = [KINDS.index(kind) for kind in kinds]
    return KINDS[min(places)] if places else ""


def paint(painter: QPainter, kind: str, place: QRectF, color: str, line: float) -> None:
    x, y, w, h = place.x(), place.y(), place.width(), place.height()

    def at(across: float, down: float) -> QPointF:
        return QPointF(x + w * across, y + h * down)
    painter.setPen(QPen(QColor(color), line, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if kind == RISK:                    # a triangle with an exclamation mark, a little lower than it is wide
        painter.drawPolygon(QPolygonF([at(0.5, 0.12), at(1, 1), at(0, 1)]))
        painter.drawLine(at(0.5, 0.45), at(0.5, 0.68))
        painter.drawPoint(at(0.5, 0.84))
    elif kind == BOARD:                 # a chip
        painter.drawRoundedRect(QRectF(at(0.2, 0.2), at(0.8, 0.8)), w * 0.07, h * 0.07)
        for pin in (0.36, 0.64):
            for start, end in ((at(pin, 0), at(pin, 0.2)), (at(pin, 0.8), at(pin, 1)), (at(0, pin), at(0.2, pin)),
                               (at(0.8, pin), at(1, pin))):
                painter.drawLine(start, end)
    elif kind == ADMINISTRATOR:         # a shield with a check mark
        shield = QPainterPath(at(0.5, 0))
        shield.lineTo(at(0.9, 0.15))
        shield.lineTo(at(0.9, 0.5))
        shield.quadTo(at(0.86, 0.82), at(0.5, 1))
        shield.quadTo(at(0.14, 0.82), at(0.1, 0.5))
        shield.lineTo(at(0.1, 0.15))
        shield.closeSubpath()
        painter.drawPath(shield)
        painter.drawPolyline(QPolygonF([at(0.33, 0.5), at(0.46, 0.64), at(0.69, 0.36)]))
