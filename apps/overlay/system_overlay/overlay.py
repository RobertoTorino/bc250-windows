# SPDX-License-Identifier: GPL-3.0-or-later
"""The overlay: a frameless, see-through window with rounded corners and a thin border that stays on top. Drag it
with the left mouse button. The right button opens a menu with rows, background, always on top and quit. The window
remembers its position and choices."""

from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QContextMenuEvent, QMouseEvent, QPainter, QPaintEvent, QPen
from PyQt6.QtWidgets import QApplication, QGridLayout, QLabel, QWidget

from bc250_core import applog
from bc250_core.full import popups
from bc250_core.gaming import ACCENT, BAD, SILVER
from bc250_core.sensors import Reading, Sensors
from bc250_core.settings import SettingsStore, restore_geometry, save_geometry
from bc250_core.theme import header_font

from . import APP_NAME, INFO

INTERVAL_MS = 1000                       # Windows' counters give the average since the reading before
RADIUS = 18
FONT_PX = 20                             # read from the couch, over a game (owner, 22-12-2026)
MENU_SCALE = 0.72                        # the menu beside it, of the full-screen window's
DASH = "—"
DOT = " · "
WARM, HOT = 80, 90                       # °C: a temperature turns amber, then orange
BACKGROUNDS = {"Solid": 95, "Light see-through": 75, "See-through": 55, "Very see-through": 35}   # % opacity
# The rows Windows gives a user without administrator rights (core's sensors.py). The GPU's clock and voltage and the
# fan come from the board's driver. Windows has no source of the rails or the voltage regulators for such a user.
ROWS = (("cpu", "CPU"), ("gpu", "GPU"), ("chip", "Chip power"), ("gpu_volt", "GPU volt"), ("vram", "VRAM"), ("ram", "RAM"),
        ("refresh", "Screen"), ("fan", "Fan"), ("cpu_temp", "CPU temp"), ("gpu_temp", "GPU temp"),
        ("nvme_temp", "NVMe temp"), ("net", "Network"), ("disk", "Disk"))
AMD_ROWS = ("chip", "cpu_temp")             # the rows AMD's driver library or the board's driver fills
WIDEST = "↓ 100.0 MB/s · ↑ 100.0 MB/s"     # the longest value a row shows, for a steady width
Screen = tuple[int, int, float, float]     # the screen the window is on: width, height (pixels), refresh (Hz), scale


class OverlaySettings(SettingsStore):
    DEFAULTS = {"background": 75, "on_top": True, "hidden_rows": ""}       # hidden_rows: comma-separated keys


def _temp(value: float | None) -> tuple[str, str]:
    if value is None:
        return DASH, ""
    colour = BAD if value >= HOT else ACCENT if value >= WARM else ""
    return f"{value:.0f} °C", colour


def _gb(pair: tuple[int, int | None] | None) -> str:
    if not pair:
        return DASH
    return f"{pair[0] / 1e9:.1f} / {pair[1] / 1e9:.1f} GB" if pair[1] else f"{pair[0] / 1e9:.1f} GB"


def _rate(value: float) -> str:
    for unit, size in (("MB/s", 1e6), ("KB/s", 1e3)):
        if value >= size:
            return f"{value / size:.1f} {unit}"
    return f"{value:.0f} B/s"


def _join(*parts: str | None) -> str:
    return DOT.join(p for p in parts if p) or DASH


def _screen(screen: Screen | None) -> str:
    if screen is None:
        return DASH
    width, height, hz, scale = screen
    return _join(f"{width} × {height}", f"{scale * 100:.0f} %", f"{hz:.0f} Hz" if hz > 0 else None)


def format_reading(reading: Reading, screen: Screen | None) -> dict[str, tuple[str, str]]:
    """Row key -> (text, color; "" = the normal text color)."""
    r = reading
    return {
        "cpu": (_join(f"{r.cpu_load:.0f} %" if r.cpu_load is not None else None,
                      f"{r.cpu_mhz} MHz" if r.cpu_mhz else None), ""),
        "gpu": (_join(f"{r.gpu_load:.0f} %" if r.gpu_load is not None else None,
                      f"{r.gpu_mhz} MHz" if r.gpu_mhz else None), ""),
        # The drivers' power value is the whole chip's (ASIC power, PPT): CPU, GPU and the rest together.
        "chip": (f"{r.chip_watts:.0f} W" if r.chip_watts is not None else DASH, ""),
        "gpu_volt": (f"{r.gpu_mv} mV" if r.gpu_mv else DASH, ""),
        "vram": (_gb(r.vram), ""),
        "ram": (_gb(r.ram), ""),
        "refresh": (_screen(screen), ""),          # the key from when the row showed the refresh rate alone
        "fan": (f"{r.fan.rpm} RPM" if r.fan else DASH, ""),
        "cpu_temp": _temp(r.cpu_temp),
        "gpu_temp": _temp(r.gpu_temp),
        "nvme_temp": _temp(r.nvme_temp),
        "net": (f"↓ {_rate(r.net[0])}{DOT}↑ {_rate(r.net[1])}" if r.net else DASH, ""),
        "disk": (f"R {_rate(r.disk[0])}{DOT}W {_rate(r.disk[1])}" if r.disk else DASH, ""),
    }


class OverlayWindow(QWidget):
    def __init__(self, sensors: Sensors | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(APP_NAME)
        self.sensors = sensors or Sensors()
        self.settings = OverlaySettings(INFO, self)
        self._drag_offset = None                # manual drag when Windows cannot move the window itself
        self._apply_flags()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        grid = QGridLayout(self)
        grid.setContentsMargins(24, 18, 24, 18)
        grid.setHorizontalSpacing(36)
        grid.setVerticalSpacing(6)
        popups.set_scale(MENU_SCALE)
        self._style = f"{header_font()} font-size:{FONT_PX}px;"
        self._colors: dict[str, str] = {}
        self.captions: dict[str, QLabel] = {}
        self.values: dict[str, QLabel] = {}
        for row, (key, caption) in enumerate(ROWS):
            name = QLabel(caption)
            name.setStyleSheet(f"{self._style} color:{SILVER}; font-weight:500;")
            value = QLabel(DASH)
            value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.values[key] = value
            self._color(key, "")
            value.ensurePolished()
            # Wide enough for the longest value, so the window does not change size every second.
            value.setMinimumWidth(value.fontMetrics().horizontalAdvance(WIDEST) + 12)
            grid.addWidget(name, row, 0)
            grid.addWidget(value, row, 1)
            self.captions[key] = name
        self._apply_rows()

        self._save_timer = QTimer(self, singleShot=True, interval=500)
        self._save_timer.timeout.connect(lambda: save_geometry(self, self.settings.qsettings))
        self.timer = QTimer(self, interval=INTERVAL_MS)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()

        restore_geometry(self, self.settings.qsettings)
        self.refresh()
        self.adjustSize()                       # the saved size may be another version's
        self._keep_on_screen()

    def _keep_on_screen(self) -> None:
        """Moves the window back inside its screen, when it opens larger than it was at its place."""
        room, size = self.screen().availableGeometry(), self.size()
        x = max(room.left(), min(self.x(), room.right() + 1 - size.width()))
        y = max(room.top(), min(self.y(), room.bottom() + 1 - size.height()))
        if (x, y) != (self.x(), self.y()):
            self.move(x, y)

    def _color(self, key: str, color: str) -> None:
        """A value's color; "" is the normal one. The style is set only when it changes, not every second."""
        if self._colors.get(key) != color:
            self._colors[key] = color
            self.values[key].setStyleSheet(f"{self._style} color:{color or SILVER}; font-weight:700;")

    # ----------------------------------------------------------------- values
    def screen_mode(self) -> Screen | None:
        """The screen the window is on: its resolution in pixels (its size times the scale), refresh rate and
        scale, as Qt reports them."""
        screen = self.screen()
        if screen is None:
            return None
        scale, size = screen.devicePixelRatio(), screen.geometry().size()
        return round(size.width() * scale), round(size.height() * scale), screen.refreshRate(), scale

    def refresh(self) -> None:
        reading = self.sensors.read()
        for key, (text, colour) in format_reading(reading, self.screen_mode()).items():
            self.values[key].setText(text)
            self._color(key, colour)
        self.values["gpu"].setToolTip("" if reading.gpu_load is not None else
                                      "No GPU load. Windows has no GPU Engine counters for the graphics driver.")
        self.values["gpu_volt"].setToolTip("" if reading.gpu_mv else
                                           "No reading. The board's GPU driver reports this value.")
        self.values["fan"].setToolTip("\n".join(f"{f.label}: {f.rpm} RPM" for f in reading.fans)
                                      or "No fan reports a speed.")
        self.values["vram"].setToolTip("" if reading.vram is None or reading.vram[1] else
                                       "The graphics driver does not say how much memory the GPU has.")
        for key in AMD_ROWS:
            self.values[key].setToolTip("" if getattr(reading, "chip_watts" if key == "chip" else key) is not None
                                        else "No reading. AMD's graphics driver reports this value through "
                                             "atiadlxx.dll. On the BC-250, the board's GPU driver reports it.")
        self.values["gpu_temp"].setToolTip("" if reading.gpu_temp is not None else
                                           "No reading. The graphics driver reports no temperature.")
        self.values["nvme_temp"].setToolTip("" if reading.nvme_temp is not None else
                                            "No NVMe drive reports a temperature.")

    # ------------------------------------------------------------------- rows
    def hidden_rows(self) -> set[str]:
        return {k for k in self.settings.get("hidden_rows").split(",") if k}

    def set_row_visible(self, key: str, visible: bool) -> None:
        hidden = self.hidden_rows()
        hidden.discard(key) if visible else hidden.add(key)
        if len(hidden) >= len(ROWS):
            return                              # keep at least one row, or there is nothing left to right-click
        self.settings.set("hidden_rows", ",".join(k for k, _ in ROWS if k in hidden))
        applog.change(f"Row {dict(ROWS)[key]}: {'shown' if visible else 'hidden'}")
        self._apply_rows()

    def _apply_rows(self) -> None:
        hidden = self.hidden_rows()
        for key, _ in ROWS:
            self.captions[key].setVisible(key not in hidden)
            self.values[key].setVisible(key not in hidden)
        self.adjustSize()                       # shrink or grow with the rows that are shown

    # ------------------------------------------------------------- look, feel
    def _apply_flags(self) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.settings.get("on_top"):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        background = QColor("#000000")
        background.setAlphaF(self.settings.get("background") / 100)
        painter.setBrush(background)
        painter.setPen(QPen(QColor(ACCENT), 2))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), RADIUS, RADIUS)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.windowHandle()
            if handle is None or not handle.startSystemMove():
                self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def moveEvent(self, event) -> None:  # noqa: N802
        self._save_timer.start()
        super().moveEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        save_geometry(self, self.settings.qsettings)
        super().closeEvent(event)
        # A Qt.Tool window does not count for quitOnLastWindowClosed: without this, Quit, Escape and Windows' close
        # only hid the window, and the app ran on without one
        if event.isAccepted():
            QApplication.quit()

    # ------------------------------------------------------------------- menu
    def build_menu(self) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        rows, hidden = menu.add_menu("Rows"), self.hidden_rows()
        for key, caption in ROWS:
            rows.add(None, caption, lambda k=key: self.set_row_visible(k, k in self.hidden_rows()),
                     on=key not in hidden)
        background = menu.add_menu("Background")
        for name, opacity in BACKGROUNDS.items():
            background.add(None, name, lambda o=opacity: self.set_background(o),
                           on=self.settings.get("background") == opacity)
        menu.add(None, "Always on top", lambda: self.set_on_top(not self.settings.get("on_top")),
                 on=self.settings.get("on_top"))
        menu.add(None, "Quit", self.close)
        return menu

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:  # noqa: N802
        self.build_menu().exec(event.globalPos())

    def set_background(self, opacity: int) -> None:
        self.settings.set("background", opacity)
        applog.change(f"Background: {opacity} %")
        self.update()

    def set_on_top(self, on: bool) -> None:
        self.settings.set("on_top", on)
        applog.change(f"Always on top: {'on' if on else 'off'}")
        visible = self.isVisible()
        self._apply_flags()             # changing the flags hides the window; show it again where it was
        if visible:
            self.show()
