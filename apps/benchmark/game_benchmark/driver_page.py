# SPDX-License-Identifier: GPL-3.0-or-later
"""The Driver page (owner, 28-12-2026): what a new GPU driver made faster or slower. One sentence says what it comes to. Under
it a bar for each part of the driver, the well-known tests, the games, the chosen test in detail, and where to look."""

from __future__ import annotations

import time

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPen, QPolygonF
from PyQt6.QtWidgets import QAbstractButton, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from bc250_core.full.view import PageButton, _Focusable
from bc250_core.theme import muted, ring
from bc250_core.widgets import accent, current_theme

from . import driver_bench as bench
from . import well_known
from .history import Series
from .painted import CENTER, FASTER, RIGHT, SAME, SLOWER, Painted
from .peaks import Peak, Peaks
from .run_page import Card

TITLE, HEAD, NAME, WORD, SMALL = 22, 28, 21, 20, 17         # the fonts, px at full size
ROW_H, GAME_H, TILE_H, EDGE, GAP, RADIUS = 47, 36, 134, 22, 10, 16
BASELINE_W, BASELINE_H = 210, 48                # the button at the right of the top card
LEFT_W, RIGHT_W = 1080, 730                     # the parts beside the games
RUN_W, LOOK_W = 1334, 478                       # the line or the peaks beside Where to look


def word(value: float | None, clear: bool) -> str:
    if value is None:
        return "not known"
    return f"{abs(value):.1f}% {'faster' if value > 0 else 'slower'}" if clear else "the same"


class SceneRow(_Focusable, QAbstractButton, Painted):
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
        self.value, self.clear = value, value is not None and abs(value) >= self.scene.clear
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
        self.put(painter, QRectF(14, 0, 420, 28), self.scene.name, NAME, bold=True)
        self.put(painter, QRectF(14, 24, 420, 23), self.scene.what, SMALL, gray=True)
        self.bar(painter, wide * 0.63, middle, wide * 0.19, self.value, self.clear)
        self.put(painter, QRectF(wide * 0.84, middle - 16, wide * 0.16 - 6, 32), self.words(), WORD, bold=self.clear,
                  gray=not self.clear)


class Tile(_Focusable, QAbstractButton, Painted):
    """A well-known test: its score, and how much higher or lower it is. Pressed, its parts are the peaks under it."""

    moved = pyqtSignal(str)

    def __init__(self, test: well_known.Known) -> None:
        super().__init__()
        self.test, self.points, self.before, self.lit = test, None, "", False
        self.change: float | None = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(round(TILE_H * scale))

    def show_score(self, new: bench.Result | None, old: bench.Result | None) -> None:
        self.points = new.score(self.test.key) if new else None
        self.change = bench.score_change(new, old, self.test.key)
        runs = len(new.scores(self.test.key)) if new else 0
        was = old.score(self.test.key) if old else None
        self.before = (f"was {was:,.0f}. " if was else "") + (f"Average of {runs} runs" if runs else "")
        self.setAccessibleName(f"{self.test.name}: {f'{self.points:,.0f} {self.words()}' if self.points else 'no result'}")
        lines = []
        for name, result in (("New", new), ("Compared with", old)):
            if values := result.scores(self.test.key) if result else []:
                lines.append(f"{name}: {len(values)} runs, lowest {min(values):,}, highest {max(values):,}")
        self.setToolTip("\n".join(lines + [f"A difference under {self.test.clear:g}% counts as the same"] * bool(lines)))
        self.update()

    def words(self) -> str:
        return "" if self.change is None else word(self.change, abs(self.change) >= self.test.clear)

    def set_lit(self, on: bool) -> None:
        self.lit = on
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        painter, wide = self.begin(), self.width() / self.scale
        painter.setPen(QPen(QColor(accent() if self.lit or self.hasFocus() else ring(current_theme())), 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(1, 1, wide - 2, TILE_H - 2), 12, 12)
        self.put(painter, QRectF(16, 6, wide - 28, 26), self.test.name, 20, bold=True)
        self.put(painter, QRectF(16, 32, wide - 28, 20), self.test.what, 15, gray=True)
        if self.points is None:
            self.put(painter, QRectF(16, 56, wide - 28, 44), "No result yet", WORD, gray=True)
            return
        score = f"{self.points:,.0f}"
        self.put(painter, QRectF(16, 54, wide - 28, 46), score, 34, bold=True)
        left = 16 + painter.fontMetrics().horizontalAdvance(score) + 14
        clear = self.change is not None and abs(self.change) >= self.test.clear
        self.put(painter, QRectF(left, 58, wide - left - 10, 42), self.words(), WORD, bold=clear, gray=not clear,
                 ink=(FASTER if self.change > 0 else SLOWER) if clear else "")
        self.put(painter, QRectF(16, 104, wide - 28, 20), self.before, 15, gray=True)


def _peaks(test: well_known.Known, new: bench.Result, old: bench.Result | None) -> tuple[list[Peak], str]:
    """A well-known test in detail, and what its line is: each part, or each run of a test without parts. Without an older
    result the line is the test's own score."""
    against = "Against the driver it is compared with. Green is faster, orange is slower."
    if test.parts:
        whole = old if old is not None and old.score(test.key) else None
        found = []
        for part in test.parts:
            points = new.score(test.key, part.name)
            before = whole.score(test.key, part.name) if whole else new.score(test.key)
            if points and before:
                change = 100 * (points - before) / before
                found.append(Peak(part.name, round(points), change, abs(change) >= part.clear if whole else False))
        return found, against if whole else "Each part against the total score."
    before = (old.score(test.key) if old else None) or new.score(test.key)
    compared = bool(old and old.score(test.key))
    return ([Peak(f"Run {number}", points, change, compared and abs(change) >= test.clear)
             for number, points in enumerate(new.scores(test.key), 1) for change in [100 * (points - before) / before]] if before else [],
            against if compared else "Each run against the average.")


class Games(Painted):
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


class Line(Painted):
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
            self.put(painter, QRectF(0, y(number * step) - 11, self.LEFT - 10, 22), f"{number * step:g} ms", 16, gray=True, side=RIGHT)
        for second in range(0, round(span) + 1, 5):
            self.put(painter, QRectF(x(second) - 40, self.TOP + high + 6, 80, 22), f"{second} s", 16, gray=True, side=CENTER)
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


class Progress(Painted):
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


class BaselineButton(PageButton):
    """Keeps the newest result as the one to compare every later driver with. It was a symbol without its name, which nobody
    found (owner, 29-12-2026). Gray with a check mark while the newest result is the kept one."""

    def __init__(self) -> None:
        super().__init__("Baseline")
        self.setToolTip("Compare every later driver with this result")

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(round(BASELINE_W * scale), round(BASELINE_H * scale))

    def show_kept(self, kept: bool) -> None:
        self.setText("✓ Baseline" if kept else "Baseline")
        self.setAccessibleName("Baseline: kept" if kept else "Baseline")
        self.setEnabled(not kept)
        self.set_lit(not kept)


class DriverPage(QWidget):
    moved = pyqtSignal(str)                     # an arrow key on a part

    def __init__(self) -> None:
        super().__init__()
        self.new: bench.Result | None = None
        self.old: bench.Result | None = None
        self.boxes: list[QVBoxLayout] = []
        self.head, self.about, self.progress = _label("head"), _label("note"), Progress()
        self.before = _label("text", "⚠  Close Steam and other programs before a test")      # it fills the memory (owner, 28-12-2026)
        self.baseline = BaselineButton()
        self.baseline.moved.connect(self.moved)
        self.rows = [SceneRow(scene) for scene in bench.SCENES]
        self.tiles = [Tile(test) for test in well_known.TESTS]
        self.games, self.look, self.line, self.peaks = Games(), _label("look"), Line(), Peaks()
        self.look.setWordWrap(True)
        self.look.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.scene_title, self.keys = _label("title"), _label("key")
        self.note = _label("note")
        self.sides = _label("note", "◀ slower   |   faster ▶")
        self.chosen: SceneRow | Tile = self.rows[0]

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
        known = self._card(right)
        known.addWidget(_label("title", "Well-known tests"))
        self.pair = QHBoxLayout()
        for tile in self.tiles:
            tile.moved.connect(self.moved)
            tile.clicked.connect(lambda _checked=False, tile=tile: self.choose(tile))
            self.pair.addWidget(tile, 1)
        known.addLayout(self.pair)
        games = self._card(right, 1)
        games.addWidget(_label("title", "Your games"))
        games.addWidget(self.games)
        games.addStretch(1)

        self.whole = QVBoxLayout(self)
        self.whole.setContentsMargins(0, 0, 0, 0)
        head = self._card(self.whole)
        first = QHBoxLayout()
        first.addWidget(self.head)
        first.addStretch(1)
        first.addWidget(self.baseline)
        head.addLayout(first)
        about = QHBoxLayout()
        about.addWidget(self.about)
        about.addStretch(1)
        about.addWidget(self.before)
        head.addLayout(about)
        head.addWidget(self.progress)
        self.middle, self.right = QHBoxLayout(), right
        self.middle.addWidget(parts.parentWidget(), LEFT_W)
        self.middle.addLayout(right, RIGHT_W)
        self.whole.addLayout(self.middle)
        run, look = self._card(), self._card()
        look.addWidget(_label("title", "Where to look"))
        look.addWidget(self.look, 1)
        self.under = QHBoxLayout()
        self.under.addWidget(run.parentWidget(), RUN_W)
        self.under.addWidget(look.parentWidget(), LOOK_W)
        self.whole.addLayout(self.under, 1)
        heading = QHBoxLayout()
        heading.addWidget(self.scene_title)
        heading.addWidget(self.note)
        heading.addStretch(1)
        heading.addWidget(self.keys)
        run.addLayout(heading)
        run.addWidget(self.line, 1)
        run.addWidget(self.peaks, 1)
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
            f'#card QLabel[part="look"] {{ font-size:{px(SMALL)}px; }}'
            f'#card QLabel[part="key"] {{ font-size:{px(SMALL)}px; }}')
        for box in self.boxes:
            box.setContentsMargins(px(EDGE), px(GAP), px(EDGE), px(GAP))
            box.setSpacing(px(2))
        for layout in (self.whole, self.middle, self.right, self.under, self.pair):
            layout.setSpacing(px(GAP))
        for row in (*self.rows, *self.tiles):
            row.set_scale(scale)
        self.baseline.set_scale(scale)
        self.games.set_scale(scale)
        self.progress.set_scale(scale)
        for drawing in (self.line, self.peaks):
            drawing.scale = scale
            drawing.setMinimumHeight(px(150))       # so the page fits during a test too, with its blocks
        self.look.setMinimumWidth(1)                # its words never make the card wider

    # --- The results -----------------------------------------------------------------------------------------------

    def show_running(self, text: str, done: int, total: int, seconds: int = 0) -> None:
        self.head.setStyleSheet("")
        self.head.setText(f"Testing the driver: {text}")
        minutes = seconds / 60
        left = "Less than a minute left" if minutes < 1 else f"About {round(minutes)} minute{'s' if round(minutes) > 1 else ''} left"
        self.about.setText(f"{left}. Leave the board alone until this says that the test is done." if total > 1 else "One moment.")
        self.before.hide()
        self.baseline.hide()
        self.progress.show_runs(done, total)

    def show_done(self) -> None:
        """In front of what it comes to, until the page shows its results again."""
        self.head.setText(f"✓ Test done. {self.head.text()}")
        self.head.setStyleSheet(f"color:{accent()};")           # so it is seen from the couch (owner, 28-12-2026)

    def show_results(self, results: list[bench.Result], baseline: str, series: list[Series]) -> None:
        self.new, self.old = bench.pair(results, baseline)
        new, old = self.new, self.old
        self.progress.hide()
        self.before.show()
        self.baseline.setVisible(new is not None)
        self.baseline.show_kept(new is not None and new.name == baseline)
        self.head.setStyleSheet("")
        changes = {row: bench.change(new, old, row.scene) if new else None for row in self.rows}
        for row, value in changes.items():
            row.show_value(value, new.value(row.scene.key, "avg_fps") if new else None, self.numbers(row.scene))
        for tile in self.tiles:
            tile.show_score(new, old)
        found = bench.games(new, old, series) if new else {}
        self.games.show_games(found, old is not None)
        if new is None:
            self.head.setText("No result yet. Press Play to test the driver")
            self.about.setText(f"All tests take about {round(bench.seconds(bench.ALL) / 60)} minutes. "
                               "Save your work first. A driver that hangs gives a blue screen. Leave the board alone during the test.")
            self.look.setText("After the first test, this page compares every new driver with the one before it.")
        else:
            self.head.setText(bench.verdict({row.scene: value for row, value in changes.items()},
                                            {tile.test: tile.change for tile in self.tiles}))
            texts = [f"New: {self.called(new)}"]
            if old is not None:
                texts += [f"Compared with: {self.called(old)}", f"A difference under {bench.CHANGED:g}% counts as the same" +
                          "".join(f" ({scene.name}: {scene.clear:g}%)" for scene in bench.SCENES if scene.clear != bench.CHANGED)]
            self.about.setText("      ".join(texts))
            self.look.setText("\n".join(bench.look(new, old, found)))
        self.look.setToolTip(self.look.text() if new else "")       # a board that changed much can say more than fits
        self.choose(self._first(changes))

    def _first(self, changes: dict[SceneRow, float | None]) -> SceneRow | Tile:
        """What to show in detail: the largest clear change of our own parts, else a well-known test that has a result."""
        known = {row: abs(value) for row, value in changes.items() if value is not None}
        if clear := [row for row, value in known.items() if value >= row.scene.clear]:
            return max(clear, key=lambda row: known[row])
        if tiles := [tile for tile in reversed(self.tiles) if tile.points]:
            return tiles[0]
        return max(known, key=lambda row: known[row]) if known else self.rows[0]

    def called(self, result: bench.Result) -> str:
        """The driver's version and the day. With two builds of one version, the start of the driver file's checksum too."""
        two = self.new and self.old and self.new.driver == self.old.driver
        return (result.driver + (f" ({result.build[:8]})" if two else "") +
                time.strftime(", %d-%m-%Y", time.localtime(result.started)))

    def numbers(self, scene: bench.Scene) -> str:
        """What was measured, for the tooltip: the averages on the new driver and on the other one, and how far the runs that count
        are apart."""
        lines = []
        for name, result in (("New", self.new), ("Compared with", self.old)):
            if result is None or result.value(scene.key, "avg_fps") is None:
                continue
            values = [f"{found:.{digits}f} {unit}" for key, digits, unit in (
                ("avg_fps", 1, "FPS"), ("gpu_ms", 2, "ms GPU"), ("cpu_ms", 2, "ms processor"), ("clock", 0, "MHz"), ("temp", 0, "°C"),
                ("power", 0, "W")) if (found := result.value(scene.key, key)) is not None]
            lines.append(f"{name}: {', '.join(values)}")
            rates = [run["avg_fps"] for run in result.scenes[scene.key]]
            lines.append(f"   {len(rates)} runs, lowest {min(rates):.1f}, highest {max(rates):.1f} FPS")
        return "\n".join(lines)

    def choose(self, one: SceneRow | Tile) -> None:
        self.chosen = one
        for other in (*self.rows, *self.tiles):
            other.set_lit(other is one)
        self.line.setVisible(isinstance(one, SceneRow))
        self.peaks.setVisible(isinstance(one, Tile))
        self.keys.setText("")
        if isinstance(one, Tile):
            found, note = _peaks(one.test, self.new, self.old) if self.new else ([], "")
            self.scene_title.setText(f"{one.test.name}, {'test by test' if one.test.parts else 'run by run'}")
            self.note.setText(f"   {note}" if found else "")
            self.peaks.show_peaks(found)
            return
        self.scene_title.setText(f"{one.scene.name}, picture by picture")
        self.note.setText("   A flat line is smooth. A peak is a moment a game would stutter.")
        new, old = (result.lines.get(one.scene.key, []) if result else [] for result in (self.new, self.old))
        self.line.show_lines(new, old)
        keys = [(accent(), "New driver")] * bool(new) + [(SAME, "Compared with")] * bool(old)
        self.keys.setText("&nbsp;&nbsp;&nbsp;&nbsp;".join(f'<span style="color:{color}">▬</span> {name}' for color, name in keys))
