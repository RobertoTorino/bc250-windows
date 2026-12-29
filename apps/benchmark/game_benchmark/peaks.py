# SPDX-License-Identifier: GPL-3.0-or-later
"""The peaks (owner, 29-12-2026): a row of results as a landscape, green above a line and orange below it, as on the website
(dev/website, peaks.py). The change of a result is in words above its peak, so the color never says it alone."""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, sin

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap

from bc250_core.theme import muted
from bc250_core.widgets import current_theme

from .painted import CENTER, FASTER, SLOWER, Painted

FASTER_INK, SLOWER_INK, LEVEL = "#66bb6a", "#ff9833", "#9a9a9a"     # of lines and words, lighter to read well
RIDGES = 4                              # the same landscape behind itself
STILL = 0.05                            # %: less than this is no change
NAMES, WORDS = 62, 24                   # px at full size under the lowest valley for the names, and above the highest peak
HIGHER = 0.64                           # the part of the room that peaks have; valleys have the rest


@dataclass(frozen=True)
class Peak:
    name: str
    points: int
    change: float                       # %
    clear: bool                         # more than its limit: a small one is gray


def sign(change: float) -> str:
    if abs(change) < STILL:
        return "0%"
    return ("+" if change > 0 else "−") + (f"{abs(change):.0f}%" if abs(change) >= 10 else f"{abs(change):.1f}%")


class Peaks(Painted):
    def __init__(self) -> None:
        super().__init__()
        self.found: list[Peak] = []
        self.drawn: tuple | None = None         # what the picture shows, so it is worked out once
        self.picture = QPixmap()

    def show_peaks(self, found: list[Peak]) -> None:
        self.found, self.drawn = found, None
        self.setAccessibleDescription("; ".join(f"{peak.name}: {peak.points:,} points, {sign(peak.change)}" for peak in found))
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        ratio, theme = self.devicePixelRatioF(), current_theme()
        state = (self.width(), self.height(), ratio, self.scale, theme.text)
        if state != self.drawn:
            self.picture = QPixmap(round(self.width() * ratio), round(self.height() * ratio))
            self.picture.setDevicePixelRatio(ratio)
            self.picture.fill(Qt.GlobalColor.transparent)
            painter = self.begin(self.picture)
            self.draw(painter, self.width() / self.scale, self.height() / self.scale)
            painter.end()
            self.drawn = state
        QPainter(self).drawPixmap(0, 0, self.picture)

    def draw(self, painter: QPainter, wide: float, high: float) -> None:
        if not self.found:
            self.put(painter, QRectF(0, 0, wide, 32), "No run yet.", 17, gray=True)
            return
        room = high - NAMES - 2 * WORDS
        rise, fall = room * HIGHER, room * (1 - HIGHER)
        line, step = WORDS + rise, wide / len(self.found)
        places = [step * (number + 0.5) for number in range(len(self.found))]
        changes = [peak.change for peak in self.found]
        most = max(map(abs, changes))
        scale = min(rise / max(max(changes), STILL), fall / max(-min(changes), STILL)) if most >= STILL else 0.0
        scale = min(scale, rise / 3)                        # 3% has all of the room: less never looks like a mountain
        for ridge in reversed(range(RIDGES)):
            self._ridge(painter, wide, line - 3 * ridge, rise, fall, ridge, [
                (place + 10 * ridge, change * scale * (1 - 0.13 * ridge)) for place, change in zip(places, changes)], step)
        gray = muted(current_theme())
        for peak, x in zip(self.found, places):
            y = line - peak.change * scale
            ink = gray if not peak.clear else FASTER_INK if peak.change > 0 else SLOWER_INK
            painter.setPen(QPen(QColor(ink), 2))
            painter.setBrush(QColor("#ffffff"))
            painter.drawEllipse(QPointF(x, y), 4, 4)
            below = peak.change <= -STILL
            self.put(painter, QRectF(x - step / 2, y + 7 if below else y - 30, step, 22), sign(peak.change), 17, bold=True,
                     side=CENTER, ink=ink)
            first, _, rest = peak.name.partition(" ")
            for number, (text, bold) in enumerate(((first, True), (rest, True), (f"{peak.points:,}", False))):
                self.put(painter, QRectF(x - step / 2, high - NAMES + 20 * number + (2 if number == 2 else 0), step, 20), text, 15,
                         bold=bold, gray=not bold, side=CENTER)

    @staticmethod
    def _ridge(painter: QPainter, wide: float, line: float, rise: float, fall: float, ridge: int, tops: list[tuple[float, float]],
               step: float) -> None:
        edge = QPainterPath()
        for number, x in enumerate(range(0, round(wide) + 5, 5)):
            high = sum(top * exp(-(abs(x - place) / (step * 0.36)) ** 2.2) for place, top in tops) + 0.8 * sin(x / 23 + ridge * 1.7)
            if number:
                edge.lineTo(x, line - high)
            else:
                edge.moveTo(x, line - high)
        area = QPainterPath(edge)
        area.lineTo(wide, line)
        area.lineTo(0, line)
        painter.save()
        painter.setOpacity(1 - 0.2 * ridge)
        fill, middle = QLinearGradient(0, line - rise, 0, line + fall), rise / (rise + fall)
        for at, color, alpha in ((0, FASTER, 0.75), (middle, FASTER, 0.03), (min(1.0, middle + 0.001), SLOWER, 0.03), (1, SLOWER, 0.75)):
            shade = QColor(color)
            shade.setAlphaF(alpha)
            fill.setColorAt(at, shade)
        painter.fillPath(area, fill)
        inks = QLinearGradient(0, line - 6, 0, line + 6)
        for at, color in ((0, FASTER_INK), (0.5, LEVEL), (1, SLOWER_INK)):
            inks.setColorAt(at, QColor(color))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if ridge == 0:                                      # the glow: the same line, wide and faint
            painter.setOpacity(0.10)
            for width in (14, 9, 5):
                painter.setPen(QPen(inks, width))
                painter.drawPath(edge)
            painter.setOpacity(1.0)
        painter.setPen(QPen(inks, 2))
        painter.drawPath(edge)
        painter.restore()
