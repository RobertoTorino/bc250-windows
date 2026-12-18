# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app has to say, behind a speech bubble at the right of the header (owner, 17-12-2026: no line of text under
the header, as the design rules say). A click opens the last message. The sign is orange while that message is a
problem."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF

from bc250_core.theme import RED
from bc250_core.widgets import InfoButton

NOTHING = "Nothing to report."


class MessageSymbol(InfoButton):
    def __init__(self) -> None:
        super().__init__(NOTHING, "Messages")
        self.setText("")
        self.problem = False

    def say(self, text: str, problem: bool = False) -> None:
        self.set_text(text or NOTHING)
        self.problem = problem and bool(text)
        self.setToolTip(text or "Messages")
        self.update()

    def draw_sign(self, painter: QPainter, centre: QPointF, side: float, colour: QColor) -> None:
        """A bubble with a tail at its lower left."""
        if self.problem:
            colour = QColor(RED)                # core's orange: there is no red (owner, 05-12-2026)
        pen = QPen(colour, max(1.5, self.SIZE / 14))
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        box = QRectF(centre.x() - side * 0.45, centre.y() - side * 0.38, side * 0.9, side * 0.6)
        painter.drawRoundedRect(box, side * 0.14, side * 0.14)
        bottom = box.bottom()
        painter.drawPolyline(QPolygonF([QPointF(box.left() + side * 0.2, bottom),
                                        QPointF(box.left() + side * 0.1, bottom + side * 0.26),
                                        QPointF(box.left() + side * 0.42, bottom)]))
