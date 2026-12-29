# SPDX-License-Identifier: GPL-3.0-or-later
"""The two charts: the frame rates as bars, a pair for each number, and the frame times as lines."""

from __future__ import annotations

import statistics
from collections.abc import Sequence

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPalette, QPen, QPixmap, QPolygonF
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QWidget

from bc250_core.widgets import InfoButton

from . import frames

# The suite's purple and Windows' amber, in steps a color-blind person can tell apart on the dark window
COLORS = {frames.BAZZITE: "#ba68c8", frames.WINDOWS: "#d28e05"}
NUMBERS = (("Average", "avg"), ("1% low", "low1"), ("0.1% low", "low01"))
MARGIN, TITLE = 20, 60          # px: around a printed picture, and the room for its title
BUCKET_S = 0.5                  # the lines show the slowest frame of every half second
_VCENTER, _RIGHT = Qt.AlignmentFlag.AlignVCenter, Qt.AlignmentFlag.AlignRight


def _ink(widget: QWidget, muted: bool = False) -> QColor:
    role = QPalette.ColorRole.PlaceholderText if muted else QPalette.ColorRole.WindowText
    return widget.palette().color(role)


def _grid(widget: QWidget) -> QColor:
    color = _ink(widget)
    color.setAlphaF(0.15)
    return color


def heading(title: str, info: InfoButton) -> tuple[QWidget, QHBoxLayout]:
    """A part's title with its info symbol, and the row they are in."""
    widget = QWidget()
    row = QHBoxLayout(widget)
    row.setContentsMargins(0, 8, 0, 0)
    label = QLabel(title)
    label.setObjectName("title")
    set_heading(widget, 16)
    row.addWidget(label)
    row.addSpacing(4)
    row.addWidget(info)
    row.addStretch(1)
    return widget, row


def set_heading(widget: QWidget, px: int) -> None:
    """The size of a heading's text, and of a legend's."""
    widget.setStyleSheet(f"QLabel {{ font-size:{round(px * 0.85)}px; }} QLabel#title {{ font-size:{px}px; font-weight:700; }}")


def legend(title: str, info: InfoButton) -> QWidget:
    """The chart's title with its info symbol, and which color is which system."""
    widget, row = heading(title, info)
    for system, color in COLORS.items():
        row.addWidget(QLabel(f'<span style="color:{color}">■</span> {system}'))
        row.addSpacing(8)
    return widget


def verdict(stats: dict[str, list[frames.Stats]], key: str) -> str:
    """What the two systems' runs say about a number."""
    found = frames.difference(*([getattr(s, key) for s in stats.get(system, [])] for system in frames.SYSTEMS))
    if found is None:
        return ""
    percent, clear = found
    return f"Windows {percent:+.1f}%" if clear else "Within run spread"


class Bars(QWidget):
    """The average of each system's runs, with a line from its worst run to its best."""

    ROW, BAR, LEFT, RIGHT = 66, 20, 92, 220

    def __init__(self) -> None:
        super().__init__()
        self.stats: dict[str, list[frames.Stats]] = {}
        self.set_size(1.0)

    def set_size(self, size: float) -> None:
        """Everything in it so many times as large."""
        self.size_ = size
        self.setFixedHeight(round(len(NUMBERS) * self.ROW * size))

    def show_stats(self, stats: dict[str, list[frames.Stats]]) -> None:
        self.stats = stats
        self.setAccessibleDescription("; ".join(
            f"{name}, {system}: {statistics.fmean(getattr(s, key) for s in runs):.1f}"
            for name, key in NUMBERS for system, runs in stats.items() if runs))
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(self.size_, self.size_)
        wide = self.width() / self.size_
        top = max((s.avg for runs in self.stats.values() for s in runs), default=1) * 1.04
        scale = (wide - self.LEFT - self.RIGHT) / top
        for n, (name, key) in enumerate(NUMBERS):
            y = n * self.ROW + 6
            painter.setPen(_ink(self))
            painter.drawText(QRectF(0, y, self.LEFT - 12, 44), _VCENTER, name)
            for i, system in enumerate(frames.SYSTEMS):
                values = [getattr(s, key) for s in self.stats.get(system, [])]
                self._bar(painter, y + i * (self.BAR + 4), system, values, scale)
            if text := verdict(self.stats, key):
                painter.setPen(_ink(self, muted=not text.startswith("Windows")))
                painter.drawText(QRectF(wide - 140, y, 140, 44), _VCENTER | _RIGHT, text)

    def _bar(self, painter: QPainter, y: float, system: str, values: list[float], scale: float) -> None:
        if not values:
            painter.setPen(_ink(self, muted=True))
            painter.drawText(QRectF(self.LEFT, y, 200, self.BAR), _VCENTER, f"No {system} runs yet")
            return
        average, middle = statistics.fmean(values), y + self.BAR / 2
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(COLORS[system]))
        painter.drawRoundedRect(QRectF(self.LEFT, y, average * scale, self.BAR), 4, 4)
        painter.drawRect(QRectF(self.LEFT, y, min(6, average * scale), self.BAR))
        low, high = self.LEFT + min(values) * scale, self.LEFT + max(values) * scale
        if len(values) > 1:
            painter.setPen(QPen(QColor("white"), 2))
            painter.drawLine(QPointF(low, middle), QPointF(high, middle))
            for x in (low, high):
                painter.drawLine(QPointF(x, middle - 4), QPointF(x, middle + 4))
        painter.setPen(_ink(self))
        painter.drawText(QRectF(high + 8, y, 80, self.BAR), _VCENTER, f"{average:.1f}")


def slowest(times: list[float]) -> list[tuple[float, float]]:
    """(second, ms) of the slowest frame of every half second."""
    found: dict[int, float] = {}
    at = 0.0
    for value in times:
        at += value
        bucket = int(at / 1000 / BUCKET_S)
        found[bucket] = max(found.get(bucket, 0), value)
    return [(bucket * BUCKET_S, value) for bucket, value in found.items()]


class Lines(QWidget):
    """The slowest frame of every half second, a line for each system. *kept* shades what is left out of a log."""

    LEFT, RIGHT, TOP, BOTTOM = 44, 22, 8, 26
    GRID = (0, 8.3, 16.7, 33.3, 50, 100, 200)
    STEPS = (5, 10, 15, 30, 60, 120, 300, 600, 1800, 3600)

    def __init__(self) -> None:
        super().__init__()
        self.set_size(1.0)
        self.lines: dict[str, list[tuple[float, float]]] = {}
        self.kept: tuple[float, float] | None = None
        self.span, self.top = 1.0, 50.0

    def set_size(self, size: float) -> None:
        """Everything in it so many times as large."""
        self.size_ = size
        self.setMinimumHeight(round(200 * size))

    def show_times(self, times: dict[str, list[float]]) -> None:
        self.lines = {system: slowest(values) for system, values in times.items() if values}
        self.span = max((frames.seconds(values) for values in times.values()), default=1.0) or 1.0
        values = sorted(ms for line in self.lines.values() for _s, ms in line)
        # a loading screen's one long frame must not flatten the rest: the top fits all but the slowest 2%
        usual = values[int(len(values) * 0.98)] * 1.15 if values else 50.0
        self.top = min(max(usual, 20.0), 250.0)
        self.update()

    def show_kept(self, start: float, end: float) -> None:
        self.kept = (start, end if end > 0 else self.span)
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(self.size_, self.size_)
        width = self.width() / self.size_ - self.LEFT - self.RIGHT
        height = self.height() / self.size_ - self.TOP - self.BOTTOM

        def x(second: float) -> float:
            return self.LEFT + width * min(second, self.span) / self.span

        def y(ms: float) -> float:
            return self.TOP + height - height * min(ms, self.top) / self.top
        last = None
        for ms in self.GRID:
            if ms > self.top or (last is not None and last - y(ms) < 18):
                continue
            last = y(ms)
            painter.setPen(_grid(self))
            painter.drawLine(QPointF(self.LEFT, last), QPointF(self.LEFT + width, last))
            painter.setPen(_ink(self, muted=True))
            painter.drawText(QRectF(0, last - 8, self.LEFT - 8, 16), _VCENTER | _RIGHT, f"{ms:g}")
        step = next((s for s in self.STEPS if self.span / s <= 10), self.STEPS[-1])
        painter.setPen(_ink(self, muted=True))
        for second in range(0, int(self.span) + 1, step):
            painter.drawText(QRectF(x(second) - 24, self.TOP + height + 6, 48, 16), Qt.AlignmentFlag.AlignCenter,
                             f"{second} s")
        for system in reversed(frames.SYSTEMS):
            if line := self.lines.get(system):
                painter.setPen(QPen(QColor(COLORS[system]), 2))
                painter.drawPolyline(QPolygonF([QPointF(x(second), y(ms)) for second, ms in line]))
        if self.kept is not None:
            shade = self.palette().color(QPalette.ColorRole.Window)
            shade.setAlphaF(0.75)
            for left, right in ((0.0, self.kept[0]), (self.kept[1], self.span)):
                if right > left:
                    painter.fillRect(QRectF(x(left), self.TOP, x(right) - x(left), height), shade)


def without(widget: QWidget, symbols: Sequence[QWidget]) -> QPixmap:
    """A picture of *widget* without its symbols, which do nothing in a picture. Their room stays."""
    for symbol in symbols:
        policy = symbol.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        symbol.setSizePolicy(policy)
        symbol.hide()
    picture = widget.grab()
    for symbol in symbols:
        symbol.show()
    return picture


def titled(picture: QPixmap, title: str, runs: str) -> QPixmap:
    """The picture to print: the game's name and its *runs* above the charts, on the window's color."""
    ratio = picture.devicePixelRatio()
    width, height = round(picture.width() / ratio), round(picture.height() / ratio)
    page = QPixmap(round((width + 2 * MARGIN) * ratio), round((height + TITLE + MARGIN) * ratio))
    page.setDevicePixelRatio(ratio)
    palette = QApplication.palette()
    page.fill(palette.color(QPalette.ColorRole.Window))
    painter = QPainter(page)
    painter.setPen(palette.color(QPalette.ColorRole.WindowText))
    font = QFont(QApplication.font())
    for size, weight, side, text in ((22, QFont.Weight.Bold, Qt.AlignmentFlag.AlignLeft, title),
                                     (13, QFont.Weight.Normal, _RIGHT, runs)):
        font.setPixelSize(size)
        font.setWeight(weight)
        painter.setFont(font)
        painter.drawText(QRectF(MARGIN, 0, width, TITLE), side | _VCENTER, text)
    painter.drawPixmap(QPointF(MARGIN, TITLE), picture)
    painter.end()
    return page
