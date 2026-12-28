# SPDX-License-Identifier: GPL-3.0-or-later
"""The dashboard: a small window over the desktop or a game, with the last lines and how many CRITICAL, ERROR and WARNING
there are. It takes no focus. It reads the lines again every few seconds, and only while it shows."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QRect, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from bc250_core.full import glyphs
from bc250_core.theme import GREEN
from bc250_core.widgets import accent, current_theme

from .parts import GRAY, Mask, level_color, one_line, paint_level, stamp
from .records import CRITICAL, ERROR, LEVELS, WARNING, Record

LINES = 25
WIDTH, HEIGHT, ROW, TOP, EDGE = 950, 860, 26, 40, 24
EVERY = 3000                            # ms
CENTER = Qt.AlignmentFlag.AlignCenter


class Dashboard(QWidget):
    closed = pyqtSignal()

    def __init__(self, read: Callable[[], tuple[list[Record], list[int], bool]], mask: Mask) -> None:
        """*read* gives the last lines, the number of lines per level, and whether the service runs."""
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("Logwatch")
        self.read, self.mask = read, mask
        self.lines: list[Record] = []
        self.levels, self.on = [0] * len(LEVELS), False
        self.grabbed = None
        self.timer = QTimer(self)
        self.timer.setInterval(EVERY)
        self.timer.timeout.connect(self.refresh)

    def open(self, screen) -> None:
        area = screen.availableGeometry()
        self.scale = min(1.0, area.width() * 0.6 / WIDTH, area.height() * 0.85 / HEIGHT)
        self.resize(round(WIDTH * self.scale), round(HEIGHT * self.scale))
        self.move(area.right() - self.width() - round(TOP * self.scale), area.top() + round(TOP * self.scale))
        self.refresh()
        self.show()
        self.timer.start()

    def refresh(self) -> None:
        found = self.read()
        if found != (self.lines, self.levels, self.on):
            self.lines, self.levels, self.on = found
            self.update()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.timer.stop()
        super().closeEvent(event)
        self.closed.emit()

    def cross(self) -> QRect:
        return QRect(WIDTH - 62, 12, 44, 44)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.cross().contains((event.position() / self.scale).toPoint()):
            self.close()
        else:
            self.grabbed = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.grabbed is not None:
            self.move(event.globalPosition().toPoint() - self.grabbed)

    def mouseReleaseEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        self.grabbed = None

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        theme, painter = current_theme(), QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(self.scale, self.scale)

        def text(rect: QRect, words: str, size: int, color: str, bold: bool = False, align=Qt.AlignmentFlag.AlignVCenter) -> None:
            font = self.font()
            font.setPixelSize(size)
            font.setBold(bold)
            painter.setFont(font)
            painter.setPen(QColor(color))
            painter.drawText(rect, align, painter.fontMetrics().elidedText(words, Qt.TextElideMode.ElideRight, rect.width()))
        painter.setPen(QPen(QColor("#333333"), 2))
        painter.setBrush(QColor(0, 0, 0, 235))
        painter.drawRoundedRect(QRectF(1, 1, WIDTH - 2, HEIGHT - 2), 18, 18)
        text(QRect(EDGE, 12, 500, 44), "Logwatch", 28, theme.text, True)
        glyphs.icon(glyphs.close, theme.text).paint(painter, self.cross().adjusted(4, 4, -4, -4))
        boxes = [(LEVELS[level], f"{self.levels[level]:,}".replace(",", " "), level_color(level) if self.levels[level] else GRAY)
                 for level in (CRITICAL, ERROR, WARNING)]
        boxes.append(("Service", "On" if self.on else "Off", GREEN if self.on else GRAY))
        for place, (caption, value, color) in enumerate(boxes):
            box = QRect(EDGE + place * 228, 68, 216, 92)
            painter.setPen(QPen(QColor(color), 2))
            painter.setBrush(QColor("#0a0a0a"))
            painter.drawRoundedRect(box, 12, 12)
            text(QRect(box.x(), 74, 216, 46), value, 32, theme.text, True, CENTER)
            text(QRect(box.x(), 120, 216, 30), caption, 17, GRAY, False, CENTER)
        for row, line in enumerate(self.lines[:LINES]):
            y = 176 + row * ROW
            text(QRect(EDGE, y, 130, ROW), stamp(line.time)[:5] + stamp(line.time)[10:], 16, GRAY)
            paint_level(painter, QRectF(160, y, 92, ROW), line.level, 15)
            text(QRect(252, y, 118, ROW), line.name, 16, accent() if line.finding else theme.text)
            text(QRect(376, y, WIDTH - 400, ROW), one_line(self.mask(line.text)), 16, theme.text)
        text(QRect(EDGE, HEIGHT - 34, 500, 26), f"Last {LINES} lines", 16, GRAY)
