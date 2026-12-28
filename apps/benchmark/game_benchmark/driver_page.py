# SPDX-License-Identifier: GPL-3.0-or-later
"""The Driver page (owner, 28-12-2026): what a new GPU driver made faster or slower. One sentence says what it comes to. Under
it a bar for each part of the driver, the same for the games, where to look, and the chosen part's run as a line."""

from __future__ import annotations

import time

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QAbstractButton, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from bc250_core.full.view import _Focusable
from bc250_core.theme import ORANGE, muted, ring
from bc250_core.widgets import accent, current_theme

from . import driver_bench as bench
from .history import Series
from .run_page import Card

FASTER, SAME = "#43a047", "#6b6b6b"             # our orange is slower. The words beside a bar say it too
FILLS = 8.0                                     # % that fills a side of the bars
TITLE, HEAD, NAME, WORD, SMALL = 22, 28, 21, 20, 17         # the fonts, px at full size
HEAD_H, ROW_H, GAME_H, EDGE, GAP, RADIUS = 92, 59, 50, 22, 12, 16
LEFT_W, RIGHT_W = 1080, 730                     # the parts beside the games
_V = Qt.AlignmentFlag.AlignVCenter
_L, _R, _C = _V | Qt.AlignmentFlag.AlignLeft, _V | Qt.AlignmentFlag.AlignRight, _V | Qt.AlignmentFlag.AlignHCenter


def word(value: float | None, clear: bool) -> str:
    if value is None:
        return "not known"
    return f"{abs(value):.1f}% {'faster' if value > 0 else 'slower'}" if clear else "the same"


class _Painted(QWidget):
    """What is drawn in px at full size, on a widget of any scale."""
    scale = 1.0

    def begin(self) -> QPainter:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(self.scale, self.scale)
        return painter

    def put(self, painter: QPainter, box: QRectF, text: str, size: int, bold: bool = False, gray: bool = False, side=_L) -> None:
        font, theme = QFont(self.font()), current_theme()
        font.setPixelSize(size)
        font.setBold(bold)
        painter.setFont(font)
        painter.setPen(QColor(muted(theme) if gray else theme.text))
        painter.drawText(box, side, painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, int(box.width())))

    def bar(self, painter: QPainter, middle: float, y: float, side: float, value: float | None, clear: bool) -> None:
        """From the line in the middle: to the left is slower, to the right is faster."""
        if value is not None:
            wide = max(3.0, side * min(abs(value), FILLS) / FILLS)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(SAME if not clear else FASTER if value > 0 else ORANGE))
            painter.drawRoundedRect(QRectF(middle if value > 0 else middle - wide, y - 11, wide, 22), 4, 4)
        painter.setPen(QPen(QColor(current_theme().text), 2))
        painter.drawLine(QPointF(middle, y - 21), QPointF(middle, y + 21))


class SceneRow(_Focusable, QAbstractButton, _Painted):
    """A part of the driver. Pressed, its run is the line under the bars."""

    moved = pyqtSignal(str)

    def __init__(self, scene: bench.Scene) -> None:
        super().__init__()
        self.scene, self.value, self.clear, self.speed, self.lit = scene, None, False, "", False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(round(ROW_H * scale))

    def show_value(self, value: float | None, speed: float | None, tip: str) -> None:
        self.value, self.clear = value, value is not None and abs(value) >= bench.CHANGED
        self.speed = f"{speed:.1f} FPS" if speed else ""
        self.setToolTip(tip)
        self.setAccessibleName(f"{self.scene.name}: {self.words() or 'no result'}")
        self.update()

    def words(self) -> str:
        """The change, or the speed while there is nothing to compare with."""
        return word(self.value, self.clear) if self.value is not None else self.speed

    def set_lit(self, on: bool) -> None:
        self.lit = on
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        painter, wide, middle = self.begin(), self.width() / self.scale, ROW_H / 2
        if self.lit or self.hasFocus():
            painter.setPen(QPen(QColor(accent() if self.hasFocus() else ring(current_theme())), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(1, 1, wide - 2, ROW_H - 2), 10, 10)
        self.put(painter, QRectF(14, 3, 420, 28), self.scene.name, NAME, bold=True)
        self.put(painter, QRectF(14, 29, 420, 24), self.scene.what, SMALL, gray=True)
        self.bar(painter, wide * 0.63, middle, wide * 0.19, self.value, self.clear)
        self.put(painter, QRectF(wide * 0.84, middle - 16, wide * 0.16 - 6, 32), self.words(), WORD, bold=self.clear,
                  gray=not self.clear)


class Games(_Painted):
    """How much each game changed, from its own series."""

    def __init__(self) -> None:
        super().__init__()
        self.found: dict[str, tuple[float, bool] | None] = {}
        self.compared = False

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(round(max(1, len(self.found)) * GAME_H * scale))

    def show_games(self, found: dict[str, tuple[float, bool] | None], compared: bool) -> None:
        self.found, self.compared = found, compared
        self.setAccessibleDescription("; ".join(f"{title}: {self.words(value)}" for title, value in found.items()))
        self.set_scale(self.scale)
        self.update()

    def words(self, value: tuple[float, bool] | None) -> str:
        return word(*value) if value else "no series on both" if self.compared else ""

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        painter, wide = self.begin(), self.width() / self.scale
        if not self.found:
            self.put(painter, QRectF(0, 0, wide, GAME_H), "No series yet. The Benchmark page makes them.", SMALL, gray=True)
        for number, (title, value) in enumerate(self.found.items()):
            y = number * GAME_H + GAME_H / 2
            change, clear = value or (None, False)
            self.put(painter, QRectF(0, y - 16, wide * 0.42, 32), title, 19, bold=True)
            self.bar(painter, wide * 0.6, y, wide * 0.15, change, clear)
            self.put(painter, QRectF(wide * 0.77, y - 16, wide * 0.23, 32), self.words(value), WORD if value else SMALL, bold=clear,
                      gray=not clear)


class Line(_Painted):
    """The slowest frame of every tenth of a second, of the middle run on each driver."""

    LEFT, RIGHT, TOP, BOTTOM = 74, 24, 10, 30
    STEPS = (0.5, 1, 2, 5, 10, 20, 50)

    def __init__(self) -> None:
        super().__init__()
        self.new: list[list[float]] = []
        self.old: list[list[float]] = []

    def show_lines(self, new: list[list[float]], old: list[list[float]]) -> None:
        self.new, self.old = new, old
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        painter = self.begin()
        wide, high = self.width() / self.scale - self.LEFT - self.RIGHT, self.height() / self.scale - self.TOP - self.BOTTOM
        points = self.new + self.old
        if not points or high <= 0:
            self.put(painter, QRectF(0, self.TOP, wide, 32), "No run yet.", SMALL, gray=True)
            return
        values = sorted(ms for _second, ms in points)
        # From zero a stutter shows for what it is. The usual frame lies halfway, and a much longer one stops at the top
        top = max(values[len(values) // 2] * 2, min(values[-1], values[len(values) // 2] * 3) * 1.05)
        span = max(second for second, _ms in points) or 1.0
        step = next((step for step in self.STEPS if top / step <= 4), self.STEPS[-1])

        def x(second: float) -> float:
            return self.LEFT + wide * second / span

        def y(ms: float) -> float:
            return self.TOP + high * (1 - min(ms, top) / top)
        grid = QColor(current_theme().text)
        grid.setAlphaF(0.15)
        for number in range(int(top / step) + 1):
            painter.setPen(QPen(grid, 1))
            painter.drawLine(QPointF(self.LEFT, y(number * step)), QPointF(self.LEFT + wide, y(number * step)))
            self.put(painter, QRectF(0, y(number * step) - 11, self.LEFT - 10, 22), f"{number * step:g} ms", 16, gray=True, side=_R)
        for second in range(0, round(span) + 1, 5):
            self.put(painter, QRectF(x(second) - 40, self.TOP + high + 6, 80, 22), f"{second} s", 16, gray=True, side=_C)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for line, color in ((self.old, SAME), (self.new, accent())):
            painter.setPen(QPen(QColor(color), 2))
            painter.drawPolyline(QPolygonF([QPointF(x(second), y(ms)) for second, ms in line]))


def _label(part: str, text: str = "") -> QLabel:
    """*part* is what the page's style sheet knows it by."""
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText if part != "key" else Qt.TextFormat.RichText)
    label.setProperty("part", part)
    return label


class Progress(_Painted):
    """How far the test is: a block for each run, filled once the run is done. It is there during a test only."""

    def __init__(self) -> None:
        super().__init__()
        self.done, self.total = 0, 1
        self.set_scale(1.0)
        self.hide()

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(round(22 * scale))

    def show_runs(self, done: int, total: int) -> None:
        self.done, self.total = done, total
        self.setAccessibleDescription(f"{done} of {total} runs done")
        self.show()
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        painter, wide = self.begin(), (self.width() / self.scale + 6) / self.total
        for run in range(self.total):
            painter.setPen(QPen(QColor(accent() if run <= self.done else ring(current_theme())), 2))
            painter.setBrush(QColor(accent()) if run < self.done else Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(run * wide + 1, 5, wide - 8, 15), 4, 4)


class DriverPage(QWidget):
    moved = pyqtSignal(str)                     # an arrow key on a part

    def __init__(self) -> None:
        super().__init__()
        self.new: bench.Result | None = None
        self.old: bench.Result | None = None
        self.boxes: list[QVBoxLayout] = []
        self.head, self.about, self.progress = _label("head"), _label("note"), Progress()
        self.rows = [SceneRow(scene) for scene in bench.SCENES]
        self.games, self.look, self.line = Games(), _label("text"), Line()
        self.look.setWordWrap(True)
        self.look.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.scene_title, self.keys = _label("title"), _label("key")
        self.sides = _label("note", "◀ slower   |   faster ▶")
        self.chosen = self.rows[0]

        parts = self._card()
        top = QGridLayout()
        top.addWidget(_label("title", "Parts of the driver"), 0, 0)
        top.addWidget(self.sides, 0, 1, Qt.AlignmentFlag.AlignHCenter)
        top.setColumnStretch(0, 38)             # the note's middle over the bars'
        top.setColumnStretch(1, 50)
        top.setColumnStretch(2, 12)
        parts.addLayout(top)
        for row in self.rows:
            row.moved.connect(self.moved)
            row.clicked.connect(lambda _checked=False, row=row: self.choose(row))
            parts.addWidget(row)
        parts.addStretch(1)
        right = QVBoxLayout()
        games = self._card(right)
        games.addWidget(_label("title", "Your games"))
        games.addWidget(self.games)
        look = self._card(right, 1)
        look.addWidget(_label("title", "Where to look"))
        look.addWidget(self.look, 1)

        self.whole = QVBoxLayout(self)
        self.whole.setContentsMargins(0, 0, 0, 0)
        head = self._card(self.whole)
        head.addWidget(self.head)
        head.addWidget(self.about)
        head.addWidget(self.progress)
        self.middle, self.right = QHBoxLayout(), right
        self.middle.addWidget(parts.parentWidget(), LEFT_W)
        self.middle.addLayout(right, RIGHT_W)
        self.whole.addLayout(self.middle)
        run = self._card(self.whole, 1)
        heading = QHBoxLayout()
        heading.addWidget(self.scene_title)
        heading.addWidget(_label("note", "   A flat line is smooth. A peak is a moment a game would stutter."))
        heading.addStretch(1)
        heading.addWidget(self.keys)
        run.addLayout(heading)
        run.addWidget(self.line, 1)
        self.rescale(lambda size: size)
        self.show_results([], "", [])

    def _card(self, into: QVBoxLayout | None = None, stretch: int = 0) -> QVBoxLayout:
        card = Card()
        card.setParent(self)
        box = QVBoxLayout(card)
        self.boxes.append(box)
        if into is not None:
            into.addWidget(card, stretch)
        return box

    def rescale(self, px) -> None:
        theme, scale = current_theme(), px(1000) / 1000
        self.setStyleSheet(
            f"#card {{ background:{theme.alt}; border:{max(1, px(2))}px solid {ring(theme)}; border-radius:{px(RADIUS)}px; }}"
            f"#card QLabel {{ background:transparent; border:none; font-size:{px(19)}px; color:{theme.text}; }}"
            f'#card QLabel[part="head"] {{ font-size:{px(HEAD)}px; font-weight:800; }}'
            f'#card QLabel[part="title"] {{ font-size:{px(TITLE)}px; font-weight:800; color:{accent()}; }}'
            f'#card QLabel[part="note"] {{ font-size:{px(SMALL)}px; color:{muted(theme)}; }}'
            f'#card QLabel[part="key"] {{ font-size:{px(SMALL)}px; }}')
        for box in self.boxes:
            box.setContentsMargins(px(EDGE), px(GAP), px(EDGE), px(GAP))
            box.setSpacing(px(4))
        for layout in (self.whole, self.middle, self.right):
            layout.setSpacing(px(GAP))
        for row in self.rows:
            row.set_scale(scale)
        self.games.set_scale(scale)
        self.progress.set_scale(scale)
        self.line.scale = scale
        self.line.setMinimumHeight(px(110))

    # --- The results -----------------------------------------------------------------------------------------------

    def show_running(self, text: str, done: int, total: int) -> None:
        self.head.setStyleSheet("")
        self.head.setText(f"Testing the driver: {text}")
        minutes = (total - done) * (bench.SECONDS + bench.WARM_UP + 1) / 60
        left = "Less than a minute left" if minutes < 1 else f"About {round(minutes)} minute{'s' if round(minutes) > 1 else ''} left"
        self.about.setText(f"{left}. Leave the board alone until this says that the test is done." if total > 1 else "One moment.")
        self.progress.show_runs(done, total)

    def show_done(self) -> None:
        """In front of what it comes to, until the page shows its results again."""
        self.head.setText(f"✓ Test done. {self.head.text()}")
        self.head.setStyleSheet(f"color:{accent()};")           # so it is seen from the couch (owner, 28-12-2026)

    def show_results(self, results: list[bench.Result], baseline: str, series: list[Series]) -> None:
        self.new, self.old = results[-1] if results else None, bench.other(results, baseline)
        new, old = self.new, self.old
        self.progress.hide()
        self.head.setStyleSheet("")
        changes = {row: bench.change(new, old, row.scene) if new else None for row in self.rows}
        for row, value in changes.items():
            row.show_value(value, new.value(row.scene.key, "avg_fps") if new else None, self.numbers(row.scene))
        found = bench.games(new, old, series) if new else {}
        self.games.show_games(found, old is not None)
        if new is None:
            self.head.setText("No result yet. Press Play to test the driver")
            self.about.setText(f"It takes about {round(bench.RUNS * len(self.rows) * (bench.SECONDS + bench.WARM_UP + 1) / 60)} minutes. "
                               "Save your work first: a driver that hangs gives a blue screen. Leave the board alone while it runs.")
            self.look.setText("After the first test, this page compares every new driver with the one before it.")
        else:
            self.head.setText(bench.verdict(list(changes.values())))
            texts = [f"New: {self.called(new)}"]
            if old is not None:
                texts += [f"Compared with: {self.called(old)}", f"A difference under {bench.CHANGED:g}% counts as the same"]
            self.about.setText("      ".join(texts))
            self.look.setText("\n".join(bench.look(new, old, found)))
        known = {row: value for row, value in changes.items() if value is not None}
        self.choose(max(known, key=lambda row: abs(known[row])) if known else self.chosen)

    def called(self, result: bench.Result) -> str:
        """The driver's version and the day. With two builds of one version, the start of the driver file's checksum too."""
        two = self.new and self.old and self.new.driver == self.old.driver
        return (result.driver + (f" ({result.build[:8]})" if two else "") +
                time.strftime(", %d-%m-%Y", time.localtime(result.started)))

    def numbers(self, scene: bench.Scene) -> str:
        """What was measured in the middle run, for the tooltip: the new driver, and the other one."""
        lines = []
        for name, result in (("New", self.new), ("Compared with", self.old)):
            if result is None or result.value(scene.key, "avg_fps") is None:
                continue
            values = [f"{found:.{digits}f} {unit}" for key, digits, unit in (
                ("avg_fps", 1, "FPS"), ("gpu_ms", 2, "ms GPU"), ("cpu_ms", 2, "ms processor"), ("clock", 0, "MHz"), ("temp", 0, "°C"),
                ("power", 0, "W")) if (found := result.value(scene.key, key)) is not None]
            lines.append(f"{name}: {', '.join(values)}")
        return "\n".join(lines)

    def choose(self, row: SceneRow) -> None:
        self.chosen = row
        for other in self.rows:
            other.set_lit(other is row)
        self.scene_title.setText(f"{row.scene.name}, picture by picture")
        new, old = (result.lines.get(row.scene.key, []) if result else [] for result in (self.new, self.old))
        self.line.show_lines(new, old)
        keys = [(accent(), "New driver")] * bool(new) + [(SAME, "Compared with")] * bool(old)
        self.keys.setText("&nbsp;&nbsp;&nbsp;&nbsp;".join(f'<span style="color:{color}">▬</span> {name}' for color, name in keys))
