# SPDX-License-Identifier: GPL-3.0-or-later
"""Graph window for the files the engine writes: test 41's stress readings, the benchmark history (42), test 43's
write speed, the speed test history (44), or any CSV. The charts are drawn here with QPainter, in the theme's colors:
the suite bundles PyQt6 without Qt Charts."""

from __future__ import annotations

import csv
import html
import math
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, QStandardPaths, Qt
from PyQt6.QtGui import QColor, QFontMetrics, QMouseEvent, QPainter, QPaintEvent, QPen
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)

from bc250_core.full import popups
from bc250_core.platform import open_path, private
from bc250_core.text import plain_tooltip, window_title
from bc250_core.theme import muted
from bc250_core.widgets import current_theme, hide_tooltip, show_tooltip

from . import APP_NAME, dialogs
from .bench import current_baseline, scores_for
from .runner import reports_dir
from .widgets import LINE_COLORS

DESKTOP_FOLDER = "bc250-board-test"         # the engine's copy of a run on the Desktop, from a run without -NoDesktop
STRESS_GLOB = "bc250-stress-*.csv"
DISK_GLOB = "bc250-disk-*.csv"
HISTORY_NAME = "bc250-bench-history.csv"
SPEEDTEST_HISTORY_NAME = "bc250-speedtest-history.csv"

# The series after the theme's accent: the terminal's light colors, which read on the near-black cards
COLORS = [LINE_COLORS["info"], LINE_COLORS["success"], LINE_COLORS["hint"], LINE_COLORS["note"]]

# Stress readings (test 41): (panel title, unit, [(column, label)]).
STRESS_PANELS = [
    ("Clocks", "MHz", [("gfx_mhz", "GPU core"), ("cpu_mhz_avg", "CPU effective")]),
    ("Temperatures", "°C", [("gpu_temp_c", "GPU"), ("cpu_temp_c", "CPU"), ("tsi_c", "TSI"), ("board_c", "Board")]),
    ("GPU busy", "%", [("gpu_busy_pct", "GPU busy")]),
    ("CPU load", "%", [("cpu_load_pct", "CPU load")]),
    ("GPU power", "W", [("gpu_power_w", "GPU power")]),
    ("GPU memory", "MiB", [("vram_used_mib", "VRAM used"), ("shared_used_mib", "Shared used")]),
    ("Fan", "RPM", [("fan_rpm", "Fan")]),
    ("GPU voltage", "mV", [("gfx_mv", "GFX")]),
    ("Threads waiting for a processor", "", [("cpu_queue", "Waiting threads")]),
]
DISK_PANELS = [
    ("Write speed", "MB/s", [("write_mbps", "Write speed")]),
    ("Drive temperature", "°C", [("drive_temp_c", "Drive")]),
]
HISTORY_PANELS = [
    ("Score vs. stock baseline", "%", [("cpu_score", "CPU multi"), ("cpu1_score", "CPU single"),
                                      ("gpu_score", "GPU")]),
    ("GPU FP32 compute", "GFLOPS", [("gpu_fp32", "GPU FP32")]),
    ("CPU multi-thread", "ops/s", [("cpu_multi", "Multi-thread")]),
    ("CPU single-thread", "ops/s", [("cpu_single", "Single-thread")]),
    ("VRAM copy bandwidth", "GB/s", [("gpu_copy_gbps", "VRAM copy")]),
    ("GPU clock", "MHz", [("gpu_mhz", "Under load"), ("gpu_max_mhz", "DPM maximum")]),
]
SPEEDTEST_PANELS = [
    ("Download and upload", "Mbps", [("down_mbps", "Download"), ("up_mbps", "Upload")]),
    ("Latency idle vs. loaded", "ms", [("ping_ms", "Idle"), ("down_latency_ms", "While downloading"),
                                      ("up_latency_ms", "While uploading")]),
    ("Jitter", "ms", [("jitter_ms", "Jitter")]),
    ("Packet loss", "%", [("packet_loss_pct", "Packet loss")]),
]
ZOOM_HINT = "Drag to zoom in, right-click to zoom out, hover a line for its values."
BAR_HINT = "Hover a bar for its values."


def _bench_label(i: int, r: dict[str, str]) -> str:
    return f"#{i} {r.get('cus') or '?'}CU {r.get('threads') or '?'}T"


def _bench_tip(r: dict[str, str]) -> str:
    return (f"{r.get('date', '')}\n{r.get('cus') or '?'} CUs, {r.get('cores') or '?'} cores / "
            f"{r.get('threads') or '?'} threads\nmitigations {r.get('mitigations') or '?'}, "
            f"Windows build {r.get('windows_build') or '?'}")


def _speedtest_label(i: int, r: dict[str, str]) -> str:
    d = r.get("date", "")
    return f"#{i} {d[8:10]}-{d[5:7]}\n{d[11:16]}"


def _speedtest_tip(r: dict[str, str]) -> str:
    link = f", link {r['link_mbps']} Mbit/s" if r.get("link_mbps") else ""
    return f"{r.get('date', '')}\n{r.get('adapter') or '?'}{link}\n{r.get('server') or '?'} ({r.get('isp') or '?'})"


def desktop_dir() -> Path:
    """The engine's copy on the Desktop, where Windows has the Desktop (it may be in OneDrive)."""
    desktop = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
    return Path(desktop or Path.home() / "Desktop") / DESKTOP_FOLDER


def folders() -> list[Path]:
    """Where the engine's files are: the report folder first, which the window's runs use, then the Desktop copy."""
    return [reports_dir(), desktop_dir()]


def find_csvs(pattern: str) -> list[Path]:
    """Matching files from folders(), newest first, one per file name. The report folder's copy wins."""
    found: dict[str, Path] = {}
    for d in folders():
        try:
            for p in d.glob(pattern):
                found.setdefault(p.name, p)
        except OSError:
            continue
    return sorted(found.values(), key=lambda p: p.name, reverse=True)


def latest_stress_csv() -> Path | None:
    files = find_csvs(STRESS_GLOB)
    return files[0] if files else None


def history_csv() -> Path | None:
    files = find_csvs(HISTORY_NAME)
    return files[0] if files else None


def _float(v: str | None) -> float | None:
    try:
        return float(v) if v not in (None, "") else None
    except ValueError:
        return None


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    # utf-8-sig: Windows PowerShell writes the speed test history with a byte order mark
    with path.open(newline="", encoding="utf-8-sig", errors="replace") as fh:
        reader = csv.DictReader(fh)
        rows = [r for r in reader]
        return list(reader.fieldnames or []), rows


def kind_of(cols: list[str]) -> str:
    """Which file the columns are: "disk", "stress", "bench", "speedtest" or "any"."""
    if "write_mbps" in cols and "written_gib" in cols:
        return "disk"
    if "elapsed_s" in cols:
        return "stress"
    if "gpu_fp32" in cols and "date" in cols:
        return "bench"
    if "down_mbps" in cols and "date" in cols:
        return "speedtest"
    return "any"


def series_color(i: int) -> str:
    """The color of a chart's i-th series: the theme's accent first."""
    colors = [current_theme().accent, *COLORS]
    return colors[i % len(colors)]


def nice_range(lo: float, hi: float, count: int = 5) -> tuple[float, float, float]:
    """lo and hi widened to round steps, about *count* of them, and the step."""
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / count
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 5, 10) if raw <= m * mag)
    return math.floor(lo / step + 1e-9) * step, math.ceil(hi / step - 1e-9) * step, step


def _label(value: float, step: float) -> str:
    decimals = 0 if step >= 1 else min(3, math.ceil(-math.log10(step) - 1e-9))
    return f"{value:.{decimals}f}"


# ------------------------------------------------------------------------------------------------------ charts


class Chart(QWidget):
    """A chart on the theme's card: its title, a value axis on the left, the plot and a legend under it."""

    LEFT, RIGHT, TOP = 58, 16, 30
    FONT = 12                   # the text's size on a desk, in pixels; every place around the plot follows it

    def __init__(self, title: str, unit: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.title = title
        self.unit = unit
        self.series: list[tuple[str, str]] = []         # (label, color), for the legend
        self.k = popups.px(20) / self.FONT              # to read from the couch
        self.setMinimumHeight(round(200 * self.k))
        self.setMouseTracking(True)

    def heading(self) -> str:
        return f"{self.title} ({self.unit})" if self.unit else self.title

    def legend(self) -> list[tuple[str, str, bool]]:
        """(label, color, dashed) per legend entry; a chart of one series has none."""
        return [(label, color, False) for label, color in self.series] if len(self.series) > 1 else []

    def z(self, size: float) -> int:
        """A size on a desk at the scale of the text."""
        return round(size * self.k)

    def bottom(self) -> int:
        return self.z(30 + (22 if self.legend() else 0))

    def plot_rect(self) -> QRect:
        left, top = self.z(self.LEFT), self.z(self.TOP)
        return QRect(left, top, max(1, self.width() - left - self.z(self.RIGHT)),
                     max(1, self.height() - top - self.bottom()))

    def paintEvent(self, _event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        theme = current_theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(theme.edge)))
        p.setBrush(QColor(theme.base))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)
        font = p.font()
        font.setPixelSize(self.z(self.FONT))
        font.setBold(True)
        p.setFont(font)
        p.setPen(QColor(theme.text))
        p.drawText(QRect(0, self.z(6), self.width(), self.z(20)), Qt.AlignmentFlag.AlignHCenter, self.heading())
        font.setBold(False)
        p.setFont(font)
        self.draw(p)
        if self.legend():
            self._legend(p)
        p.end()

    def draw(self, p: QPainter) -> None:
        raise NotImplementedError

    def _value_axis(self, p: QPainter, y0: float, y1: float, step: float) -> None:
        theme = current_theme()
        plot = self.plot_rect()
        v = y0
        while v <= y1 + step / 2:
            y = self.y_pixel(v, y0, y1)
            p.setPen(QPen(QColor(theme.edge), 1))
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            p.setPen(QColor(muted(theme)))
            p.drawText(QRectF(0, y - self.z(9), self.z(self.LEFT - 6), self.z(18)),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, _label(v, step))
            v += step

    def y_pixel(self, v: float, y0: float, y1: float) -> float:
        plot = self.plot_rect()
        return plot.bottom() - (v - y0) / ((y1 - y0) or 1) * plot.height()

    def _legend(self, p: QPainter) -> None:
        metrics = QFontMetrics(p.font())
        entries = self.legend()
        z = self.z
        widths = [z(16) + metrics.horizontalAdvance(label) + z(14) for label, _c, _d in entries]
        x = max(4, (self.width() - sum(widths)) // 2)
        y = self.height() - z(22)
        for (label, color, dashed), w in zip(entries, widths):
            if dashed:
                p.setPen(QPen(QColor(color), 1.5, Qt.PenStyle.DashLine))
                p.drawLine(x, y + z(10), x + z(10), y + z(10))
            else:
                p.fillRect(QRect(x, y + z(5), z(10), z(10)), QColor(color))
            p.setPen(QColor(current_theme().text))
            p.drawText(QRect(x + z(16), y, w - z(16), z(20)), Qt.AlignmentFlag.AlignVCenter, label)
            x += w


class LineChart(Chart):
    """Lines over a numeric x-axis. Dragging a rectangle zooms in, a right-click zooms back out, and a point under the
    mouse shows its value."""

    def __init__(self, title: str, unit: str, x_label: str, parent: QWidget | None = None) -> None:
        super().__init__(title, unit, parent)
        self.x_label = x_label
        self.lines: list[tuple[str, str, list[tuple[float, float]]]] = []
        self.full: tuple[float, float, float, float] = (0.0, 1.0, 0.0, 1.0)
        self.views: list[tuple[float, float, float, float]] = []
        self._drag: QPoint | None = None
        self._band: QRect | None = None

    def bottom(self) -> int:
        return super().bottom() + self.z(20)

    def add_line(self, label: str, color: str, points: list[tuple[float, float]]) -> None:
        self.lines.append((label, color, points))
        self.series.append((label, color))
        xs = [x for _l, _c, pts in self.lines for x, _y in pts]
        ys = [y for _l, _c, pts in self.lines for _x, y in pts]
        lo, hi = min(ys), max(ys)
        pad = max(1.0, (hi - lo) * 0.1)
        x0, x1, _s = nice_range(min(0.0, min(xs)), max(xs) or 1)
        y0, y1, _s = nice_range(max(0.0, lo - pad) if lo >= 0 else lo - pad, hi + pad)
        self.full = (x0, x1, y0, y1)

    def view(self) -> tuple[float, float, float, float]:
        return self.views[-1] if self.views else self.full

    def zoom_to(self, x0: float, x1: float, y0: float, y1: float) -> None:
        self.views.append((min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)))
        self.update()

    def zoom_out(self) -> None:
        if self.views:
            self.views.pop()
            self.update()

    def to_pixel(self, x: float, y: float) -> QPointF:
        x0, x1, y0, y1 = self.view()
        plot = self.plot_rect()
        return QPointF(plot.left() + (x - x0) / ((x1 - x0) or 1) * plot.width(), self.y_pixel(y, y0, y1))

    def to_data(self, point: QPoint) -> tuple[float, float]:
        x0, x1, y0, y1 = self.view()
        plot = self.plot_rect()
        return (x0 + (point.x() - plot.left()) / plot.width() * (x1 - x0),
                y0 + (plot.bottom() - point.y()) / plot.height() * (y1 - y0))

    def draw(self, p: QPainter) -> None:
        theme = current_theme()
        x0, x1, y0, y1 = self.view()
        plot = self.plot_rect()
        self._value_axis(p, y0, y1, nice_range(y0, y1)[2])
        lo, hi, step = nice_range(x0, x1)
        p.setPen(QColor(muted(theme)))
        v = lo
        while v <= hi + step / 2:
            if x0 - step / 1000 <= v <= x1 + step / 1000:
                x = self.to_pixel(v, y0).x()
                p.drawText(QRectF(x - self.z(40), plot.bottom() + self.z(4), self.z(80), self.z(16)), Qt.AlignmentFlag.AlignHCenter, _label(v, step))
            v += step
        p.drawText(QRect(plot.left(), plot.bottom() + self.z(20), plot.width(), self.z(16)), Qt.AlignmentFlag.AlignHCenter,
                   self.x_label)
        p.save()
        p.setClipRect(plot.adjusted(-1, -1, 1, 1))
        for _name, color, points in self.lines:
            p.setPen(QPen(QColor(color), 2.0))
            p.drawPolyline([self.to_pixel(x, y) for x, y in points])
        p.restore()
        if self._band is not None:
            p.setPen(QPen(QColor(theme.accent), 1, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(self._band)

    def point_at(self, pos: QPoint, reach: float = 10.0) -> tuple[str, float, float] | None:
        """The point nearest to pos within *reach* pixels: its line, x and y."""
        best, found = reach, None
        for label, _color, points in self.lines:
            for x, y in points:
                d = (self.to_pixel(x, y) - QPointF(pos)).manhattanLength()
                if d <= best:
                    best, found = d, (label, x, y)
        return found

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt override)
        if event.button() == Qt.MouseButton.RightButton:
            self.zoom_out()
        elif event.button() == Qt.MouseButton.LeftButton:
            self._drag = event.position().toPoint()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt override)
        pos = event.position().toPoint()
        if self._drag is not None:
            self._band = QRect(self._drag, pos).normalized().intersected(self.plot_rect())
            self.update()
            return
        if hit := self.point_at(pos):
            label, x, y = hit
            show_tooltip(event.globalPosition().toPoint(),
                         plain_tooltip(f"{label}: {y:.1f} {self.unit}\nx = {x:.0f}".replace(" \n", "\n")), self)
        else:
            hide_tooltip()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt override)
        band, self._drag, self._band = self._band, None, None
        if band is not None and band.width() > 8 and band.height() > 8:
            (ax, ay), (bx, by) = self.to_data(band.topLeft()), self.to_data(band.bottomRight())
            self.zoom_to(ax, bx, ay, by)
        self.update()

    def leaveEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        hide_tooltip()


class BarChart(Chart):
    """Bars per run, side by side, with their values above them. A *reference* value is a dashed line, named in the
    legend."""

    def __init__(self, title: str, unit: str, categories: list[str], tips: list[str], decimals: int = 0,
                 parent: QWidget | None = None) -> None:
        super().__init__(title, unit, parent)
        self.categories = categories
        self.tips = tips
        self.decimals = decimals
        self.sets: list[tuple[str, str, list[float]]] = []
        self.reference: tuple[float, str] | None = None

    def bottom(self) -> int:
        return super().bottom() + self.z(16 if any("\n" in c for c in self.categories) else 0)

    def legend(self) -> list[tuple[str, str, bool]]:
        entries = [(label, color, False) for label, color in self.series]
        if self.reference is None:
            return entries if len(entries) > 1 else []
        return [*entries, (self.reference[1], current_theme().text, True)]

    def add_set(self, label: str, color: str, values: list[float]) -> None:
        self.sets.append((label, color, values))
        self.series.append((label, color))

    def range(self) -> tuple[float, float, float]:
        hi = max([v for _l, _c, vals in self.sets for v in vals] + [self.reference[0] if self.reference else 0])
        return nice_range(0.0, hi * 1.15 or 1)

    def bar_rect(self, i: int, s: int) -> QRectF:
        plot = self.plot_rect()
        group = plot.width() / max(1, len(self.categories))
        width = group * 0.8 / max(1, len(self.sets))
        _y0, y1, _step = self.range()
        value = self.sets[s][2][i]
        top = self.y_pixel(value, 0.0, y1)
        return QRectF(plot.left() + i * group + group * 0.1 + s * width, top, width, plot.bottom() - top)

    def draw(self, p: QPainter) -> None:
        theme = current_theme()
        _y0, y1, step = self.range()
        plot = self.plot_rect()
        self._value_axis(p, 0.0, y1, step)
        metrics = QFontMetrics(p.font())
        for s, (_name, color, values) in enumerate(self.sets):
            for i, value in enumerate(values):
                rect = self.bar_rect(i, s)
                p.fillRect(rect, QColor(color))
                text = f"{value:.{self.decimals}f}"
                if value and metrics.horizontalAdvance(text) <= rect.width() + 8:
                    p.setPen(QColor(theme.text))
                    p.drawText(QRectF(rect.center().x() - self.z(40), rect.top() - self.z(16), self.z(80), self.z(15)),
                               Qt.AlignmentFlag.AlignHCenter, text)
        if self.reference is not None:
            y = self.y_pixel(self.reference[0], 0.0, y1)
            p.setPen(QPen(QColor(theme.text), 1.5, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
        group = plot.width() / max(1, len(self.categories))
        widest = max((metrics.horizontalAdvance(line) for c in self.categories for line in c.split("\n")), default=0)
        every = max(1, math.ceil((widest + 8) / max(1.0, group)))          # skip labels that would overlap
        p.setPen(QColor(muted(theme)))
        for i, category in enumerate(self.categories):
            if i % every == 0:
                p.drawText(QRectF(plot.left() + i * group + group / 2 - self.z(60), plot.bottom() + self.z(3),
                                  self.z(120), self.z(32)),
                           Qt.AlignmentFlag.AlignHCenter, category)

    def bar_at(self, pos: QPoint) -> tuple[int, int] | None:
        for s in range(len(self.sets)):
            for i in range(len(self.categories)):
                rect = self.bar_rect(i, s)
                if rect.left() <= pos.x() <= rect.right() and rect.top() - 4 <= pos.y() <= rect.bottom():
                    return i, s
        return None

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt override)
        hit = self.bar_at(event.position().toPoint())
        if hit is None:
            hide_tooltip()
            return
        i, s = hit
        label, _color, values = self.sets[s]
        show_tooltip(event.globalPosition().toPoint(), plain_tooltip(
            f"{label}: {values[i]:.{2 if self.decimals else 0}f} {self.unit}\n{self.tips[i]}"), self)

    def leaveEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        hide_tooltip()


# ------------------------------------------------------------------------------------------------------ window


class GraphDialog(QDialog):
    def __init__(self, path: Path, siblings: list[Path] | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.resize(1150, 780)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        layout = QVBoxLayout(self)

        top = QHBoxLayout()
        self.picker = QComboBox()
        self.picker.setMinimumWidth(420)
        file_label = QLabel("File:")
        top.addWidget(file_label)
        top.addWidget(self.picker)
        top.addStretch(1)
        open_csv_button = QPushButton("Open CSV")
        open_csv_button.setToolTip("Open the file in the program Windows has for CSV files.")
        open_csv_button.clicked.connect(lambda: open_csv(self, self.path))
        top.addWidget(open_csv_button)
        save = QPushButton("Save as PNG…")
        save.clicked.connect(self._save_png)
        top.addWidget(save)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        top.addWidget(close)
        layout.addLayout(top)

        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.summary)
        self.hint = QLabel()
        self.hint.setStyleSheet("color:palette(placeholder-text);")
        layout.addWidget(self.hint)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        layout.addWidget(self.scroll, 1)

        files = siblings or [path]
        if path not in files:
            files = [path, *files]
        for f in files:
            self.picker.addItem(f.name, str(f))
        self.picker.setCurrentIndex(files.index(path))
        self.picker.currentIndexChanged.connect(lambda _i: self.load(Path(self.picker.currentData())))
        self.picker.setVisible(len(files) > 1)
        file_label.setVisible(len(files) > 1)
        self.path = path
        self.charts: list[Chart] = []
        self.load(path)

    # ---------------------------------------------------------------- build
    def load(self, path: Path) -> None:
        self.path = path
        self.setWindowTitle(window_title(path.name, APP_NAME))
        self.charts = []
        try:
            cols, rows = read_csv(path)
        except OSError as exc:
            self.summary.setText(html.escape(f"Could not read {private(path)}: {exc.strerror or exc}"))
            self.hint.setText("")
            self.scroll.setWidget(QWidget())
            return
        grid_host = QWidget()
        grid = QGridLayout(grid_host)
        name = html.escape(path.name)
        kind = kind_of(cols)
        if kind == "disk":
            self.summary.setText(self._disk_summary(path, rows))
            views = [self._line_chart(t, u, s, rows, "written_gib", "Written (GiB)") for t, u, s in DISK_PANELS]
        elif kind == "stress":
            self.summary.setText(self._stress_summary(path, rows))
            views = [self._line_chart(t, u, s, rows, "elapsed_s", "Time (s)") for t, u, s in STRESS_PANELS]
        elif kind == "bench":
            note, base = self._rescore(rows)
            self.summary.setText(f"<b>{name}</b>: {len(rows)} benchmark run(s), the oldest first. {note}")
            views = [self._bar_chart(t, u, s, rows) for t, u, s in HISTORY_PANELS]
            if base and views[0] is not None:
                views[0].reference = (100.0, "Baseline = 100")
        elif kind == "speedtest":
            self.summary.setText(f"<b>{name}</b>: {len(rows)} speed test run(s), the oldest first. "
                                 "Loaded latency far above idle latency means bufferbloat.")
            views = [self._bar_chart(t, u, s, rows, _speedtest_label, _speedtest_tip, 1)
                     for t, u, s in SPEEDTEST_PANELS]
        else:
            numeric = [c for c in cols if any(_float(r.get(c)) is not None for r in rows)]
            x = numeric[0] if numeric else None
            self.summary.setText(f"<b>{name}</b>: {len(rows)} rows, x-axis: {html.escape(x or 'row number')}.")
            views = [self._line_chart(c, "", [(c, c)], rows, x, x or "Row") for c in numeric[1:] or numeric]
        self.hint.setText(BAR_HINT if kind in ("bench", "speedtest") else ZOOM_HINT)
        views = [v for v in views if v is not None]
        for i, view in enumerate(views):
            grid.addWidget(view, i // 2, i % 2)
        if not views:
            grid.addWidget(QLabel("No numeric data to plot in this file."), 0, 0)
        self.charts = views
        self.scroll.setWidget(grid_host)

    @staticmethod
    def _rescore(rows: list[dict[str, str]]) -> tuple[str, dict | None]:
        """The scores of every run against the baseline, in the rows, and what the summary says about it."""
        base = current_baseline()
        for r in rows:
            cpu, cpu1, gpu = scores_for(r, base)
            r["cpu_score"], r["cpu1_score"], r["gpu_score"] = (str(v) if v else "" for v in (cpu, cpu1, gpu))
        if not base:
            return "Scores as the engine stored them. No baseline is saved yet.", None
        return html.escape(f"Scores against the baseline of {base.get('date', '?')} ({base.get('cus', '?')} CUs, "
                           f"{base.get('cores', '?')}C/{base.get('threads', '?')}T) = 100."), base

    @staticmethod
    def _stress_summary(path: Path, rows: list[dict[str, str]]) -> str:
        def peak(col: str) -> str:
            vals = [v for r in rows if (v := _float(r.get(col))) is not None]
            return f"{max(vals):.0f}" if vals else "—"
        dur = _float(rows[-1].get("elapsed_s")) if rows else None
        return (f"<b>{html.escape(path.name)}</b>: {len(rows)} samples over {dur or 0:.0f} s. Peaks: GPU clock "
                f"{peak('gfx_mhz')} MHz, GPU {peak('gpu_temp_c')} °C, CPU {peak('cpu_temp_c')} °C, TSI {peak('tsi_c')} °C, "
                f"GPU power {peak('gpu_power_w')} W, GPU busy {peak('gpu_busy_pct')}%, fan {peak('fan_rpm')} RPM.")

    @staticmethod
    def _disk_summary(path: Path, rows: list[dict[str, str]]) -> str:
        speeds = [v for r in rows if (v := _float(r.get("write_mbps"))) is not None]
        if not speeds:
            return f"<b>{html.escape(path.name)}</b>: no samples."
        q = max(1, len(speeds) // 4)
        burst = sum(speeds[1:1 + q] or speeds[:1]) / len(speeds[1:1 + q] or speeds[:1])
        end = sum(speeds[-q:]) / q
        temps = [v for r in rows if (v := _float(r.get("drive_temp_c"))) is not None]
        written = _float(rows[-1].get("written_gib")) or 0
        text = (f"<b>{html.escape(path.name)}</b>: {written:.0f} GiB written. Start {burst:.0f} MB/s, end {end:.0f} MB/s"
                f"{f', peak drive temperature {max(temps):.0f} °C' if temps else ''}.")
        if end < 0.6 * burst:
            text += " The drop is where the SLC cache ran out. A temperature peak at the drop means the drive throttled."
        return text

    def _line_chart(self, title: str, unit: str, series_def: list[tuple[str, str]], rows: list[dict[str, str]],
                    xcol: str | None, xlabel: str) -> LineChart | None:
        chart = LineChart(title, unit, xlabel)
        for i, (col, label) in enumerate(series_def):
            points = []
            for n, r in enumerate(rows):
                y = _float(r.get(col))
                x = _float(r.get(xcol)) if xcol else float(n)
                if y is not None and x is not None:
                    points.append((x, y))
            if points:
                chart.add_line(label, series_color(i), points)
        return chart if chart.lines else None

    def _bar_chart(self, title: str, unit: str, series_def: list[tuple[str, str]], rows: list[dict[str, str]],
                   cat_label: Callable[[int, dict[str, str]], str] = _bench_label,
                   tip_text: Callable[[dict[str, str]], str] = _bench_tip, decimals: int = 0) -> BarChart | None:
        chart = BarChart(title, unit, [cat_label(i, r) for i, r in enumerate(rows, 1)], [tip_text(r) for r in rows],
                         decimals)
        for i, (col, label) in enumerate(series_def):
            vals = [_float(r.get(col)) or 0.0 for r in rows]
            if not any(vals) and col != "packet_loss_pct":
                continue
            chart.add_set(label, series_color(i), vals)
        return chart if chart.sets else None

    def _save_png(self) -> None:
        name = Path(self.picker.currentData() or "graph").stem + ".png"
        pictures = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
        target, _ = QFileDialog.getSaveFileName(self, "Save graph", str(Path(pictures or Path.home()) / name),
                                                "PNG image (*.png)")
        if target:
            self.scroll.widget().grab().save(target)


def show_graph(parent: QWidget, path: Path | None, siblings: list[Path] | None = None,
               missing: str = "No CSV file found yet.") -> None:
    if path is None:
        dialogs.tell(parent, "No graph yet", missing)
        return
    dialogs.show(GraphDialog(path, siblings, parent))


def open_csv(parent: QWidget, path: Path | None, missing: str = "No CSV file found yet.") -> None:
    """Open a CSV in the program Windows has for it (Excel or LibreOffice Calc, for example)."""
    if path is None:
        dialogs.tell(parent, "Open CSV", missing)
        return
    if not open_path(path):
        dialogs.tell(parent, "Open CSV", "Windows has no program for CSV files.\n\n"
                                f"Open this file yourself: {private(path)}")


# ------------------------------------------------------------------------------------------------------ tests 41-44

# Per test: the files, newest first, or the history; the button's caption; its tooltip; the text when there is none.
GRAPHS: dict[str, tuple[str, str, str, str]] = {
    "41": (STRESS_GLOB, "Stress runs", "Plot the readings of the newest stress run. Pick older runs in the window.",
           "No stress run yet. Run test 41 first."),
    "42": (HISTORY_NAME, "Benchmark runs", "Compare every benchmark run in bar charts.",
           "No benchmark run yet. Run test 42 first."),
    "43": (DISK_GLOB, "Disk writes", "Plot the write speed and drive temperature of the newest write test.",
           "No write test yet. Run test 43 with \"Also test writes\" checked."),
    "44": (SPEEDTEST_HISTORY_NAME, "Speed tests", "Compare every speed test in bar charts.",
           "No speed test yet. Run test 44 first."),
}


def graph_files(test_id: str) -> list[Path]:
    """The files test_id's graphs show, newest first: the runs of 41 and 43, the history of 42 and 44."""
    return find_csvs(GRAPHS[test_id][0])


def show_test_graph(parent: QWidget, test_id: str) -> None:
    """The graph window of test 41, 42, 43 or 44, with its newest file."""
    files = graph_files(test_id)
    show_graph(parent, files[0] if files else None, files, GRAPHS[test_id][3])
