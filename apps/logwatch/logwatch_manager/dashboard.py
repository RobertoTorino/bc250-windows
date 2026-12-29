# SPDX-License-Identifier: GPL-3.0-or-later
"""The dashboard: a see-through window over the desktop or a game, with the last lines and how many CRITICAL, ERROR and
WARNING there are. It is small, fills the screen, or is a bar with the numbers alone. It takes no focus. It reads the lines again every few seconds, and only while it shows."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from bc250_core.full import glyphs
from bc250_core.theme import GREEN
from bc250_core.widgets import accent, current_theme

from .parts import GRAY, Mask, level_color, one_line, paint_level, stamp
from .records import CRITICAL, ERROR, LEVELS, WARNING, Record

LINES = 25
WIDTH, HEIGHT, ROW, TOP, EDGE = 950, 860, 26, 40, 24
BAR_W, BAR_H = 440, 54
EVERY = 3000                            # ms
CENTER = Qt.AlignmentFlag.AlignCenter
SMALL, FULL, BAR = "small", "full", "bar"
BACK = QColor(0, 0, 0, 150)             # what is behind it stays in sight (owner, 29-12-2026)
BEHIND = QColor(0, 0, 0, 110)           # a box on it
PALE = "#c4c4c4"                        # GRAY is too dark on a picture


def smaller(p: QPainter, _color: QColor) -> None:
    """Two windows, one behind the other: back to the size before."""
    p.drawRect(QRectF(14, 24, 26, 26))
    for line in (((24, 24), (24, 14)), ((24, 14), (50, 14)), ((50, 14), (50, 40)), ((50, 40), (40, 40))):
        p.drawLine(*(QPointF(*point) for point in line))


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
        self.grabbed: QPoint | None = None
        self.shape = self.before = SMALL
        self.timer = QTimer(self)
        self.timer.setInterval(EVERY)
        self.timer.timeout.connect(self.refresh)

    def open(self, screen) -> None:
        area = screen.availableGeometry()
        self.area, self.whole = area, screen.geometry()
        self.fit = min(1.0, area.width() * 0.6 / WIDTH, area.height() * 0.85 / HEIGHT)
        edge = round(TOP * self.fit)
        self.corner = QPoint(area.right() - edge, area.top() + edge)        # its top right, where the bar stands too
        self.before = SMALL
        self.show_as(SMALL)
        self.refresh()
        self.show()
        self.timer.start()

    def show_as(self, shape: str) -> None:
        """SMALL, FULL, or BAR: it has no button in the taskbar, so a bar stays to open it again."""
        if shape == BAR:
            self.before = self.shape
        self.shape = shape
        if shape == FULL:
            self.scale = min(self.whole.height() / HEIGHT, self.whole.width() / WIDTH)
            self.setGeometry(self.whole)
        else:
            self.scale = self.fit
            wide, high = (BAR_W, BAR_H) if shape == BAR else (WIDTH, HEIGHT)
            wide, high = round(wide * self.scale), round(high * self.scale)
            left = min(max(self.corner.x() - wide, self.area.left()), self.area.right() - wide)
            top = min(max(self.corner.y(), self.area.top()), self.area.bottom() - high)
            self.setGeometry(left, top, wide, high)
        self.update()

    def refresh(self) -> None:
        found = self.read()
        if found != (self.lines, self.levels, self.on):
            self.lines, self.levels, self.on = found
            self.update()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.timer.stop()
        super().closeEvent(event)
        self.closed.emit()

    def buttons(self) -> list[tuple[QRect, glyphs.Glyph, Callable[[], object]]]:
        """Each symbol, from the right: its place, its drawing and what a click does."""
        wide = round(self.width() / self.scale)
        if self.shape == BAR:
            return [(QRect(wide - 48, 8, 38, 38), glyphs.close, self.close),
                    (QRect(wide - 92, 8, 38, 38), smaller, lambda: self.show_as(self.before))]
        size = (smaller, SMALL) if self.shape == FULL else (glyphs.full, FULL)
        return [(QRect(wide - 62, 12, 44, 44), glyphs.close, self.close),
                (QRect(wide - 118, 12, 44, 44), size[0], lambda: self.show_as(size[1])),
                (QRect(wide - 174, 12, 44, 44), glyphs.minimize, lambda: self.show_as(BAR))]

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        at = (event.position() / self.scale).toPoint()
        for place, _glyph, act in self.buttons():
            if place.contains(at):
                act()
                return
        if self.shape != FULL:
            self.grabbed = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.grabbed is not None:
            self.move(event.globalPosition().toPoint() - self.grabbed)
            self.corner = QPoint(self.x() + self.width(), self.y())

    def mouseReleaseEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        self.grabbed = None

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        theme, painter = current_theme(), QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(self.scale, self.scale)
        wide, high = round(self.width() / self.scale), round(self.height() / self.scale)

        def text(rect: QRect, words: str, size: int, color: str, bold: bool = False, align=Qt.AlignmentFlag.AlignVCenter) -> None:
            font = self.font()
            font.setPixelSize(size)
            font.setBold(bold)
            painter.setFont(font)
            painter.setPen(QColor(color))
            painter.drawText(rect, align, painter.fontMetrics().elidedText(words, Qt.TextElideMode.ElideRight, rect.width()))
        levels = [(level, f"{self.levels[level]:,}".replace(",", " "), level_color(level) if self.levels[level] else GRAY)
                  for level in (CRITICAL, ERROR, WARNING)]
        painter.setBrush(BACK)
        if self.shape == FULL:
            painter.fillRect(QRect(0, 0, wide + 1, high + 1), BACK)
        else:
            painter.setPen(QPen(QColor("#555555"), 2))
            painter.drawRoundedRect(QRectF(1, 1, wide - 2, high - 2), 18, 18)
        for place, glyph, _act in self.buttons():
            glyphs.icon(glyph, theme.text).paint(painter, place.adjusted(4, 4, -4, -4))
        if self.shape == BAR:
            text(QRect(18, 0, 130, BAR_H), "Logwatch", 22, theme.text, True)
            for place, (_level, value, color) in enumerate(levels):
                left = 150 + place * 66
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(color))
                painter.drawEllipse(QPointF(left + 7, BAR_H / 2), 7, 7)
                text(QRect(left + 20, 0, 44, BAR_H), value, 20 if len(value) < 4 else 15, theme.text, True)
            return
        text(QRect(EDGE, 12, 500, 44), "Logwatch", 28, theme.text, True)
        boxes = [(LEVELS[level], value, color) for level, value, color in levels]
        boxes.append(("Service", "On" if self.on else "Off", GREEN if self.on else GRAY))
        step = (wide - 2 * EDGE + 12) // len(boxes)
        for place, (caption, value, color) in enumerate(boxes):
            box = QRect(EDGE + place * step, 68, step - 12, 92)
            painter.setPen(QPen(QColor(color), 2))
            painter.setBrush(BEHIND)
            painter.drawRoundedRect(box, 12, 12)
            text(QRect(box.x(), 74, box.width(), 46), value, 32, theme.text, True, CENTER)
            text(QRect(box.x(), 120, box.width(), 30), caption, 17, PALE, False, CENTER)
        for row, line in enumerate(self.lines[:LINES]):
            y = 176 + row * ROW
            text(QRect(EDGE, y, 130, ROW), stamp(line.time)[:5] + stamp(line.time)[10:], 16, PALE)
            paint_level(painter, QRectF(160, y, 92, ROW), line.level, 15)
            text(QRect(252, y, 146, ROW), line.name, 16, accent() if line.finding else theme.text)
            text(QRect(404, y, wide - 404 - EDGE, ROW), one_line(self.mask(line.text)), 16, theme.text)
        text(QRect(EDGE, high - 34, 500, 26), f"Last {LINES} lines", 16, PALE)
