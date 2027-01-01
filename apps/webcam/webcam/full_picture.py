# SPDX-License-Identifier: GPL-3.0-or-later
"""The picture full screen (owner, 03-11-2026, from the Windows Portable Suite's webcam app, 01-11-2026; in the suite's
new look since 22-12-2026): a window over the whole screen with the camera's picture (preview.PictureView) and a row at
the bottom: Screenshot, Record and Stop, Gray and Color, Zoom − and Zoom +, Mode − and Mode +, and Close. The line above
the row shows the mode, the zoom, the recording's time while it records, and what the app has to say. The keyboard does
the same: Esc closes, + and − zoom, G is gray or color, S a screenshot, R starts and stops a recording, PageUp and
PageDown change the mode. The arrow keys go from button to button, and move the picture while it is zoomed in. The mouse
wheel zooms and a drag moves the picture. A controller's d-pad always goes from button to button. The window holds
nothing itself: the main window owns the look, the recording and the preview, and the buttons call it (the signals
below)."""

from __future__ import annotations

import html
import logging
from collections.abc import Callable

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from bc250_core import applog
from bc250_core.full import design
from bc250_core.full.pages import StateButton
from bc250_core.theme import STATE_COLORS
from bc250_core.widgets import accent

from . import APP_NAME
from .preview import PAN_STEP, PictureView

RECORD, STOP = "Record", "Stop"
GRAY, COLOR = "Gray", "Color"
WIDTH = 1880                            # px the row of buttons needs at full size
PANS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


class FullPicture(QWidget):
    """A window of its own over the whole screen; *parent* is the main window, whose style it takes."""

    screenshot = pyqtSignal()
    record = pyqtSignal()
    gray = pyqtSignal()
    zoomed = pyqtSignal(int)            # +1 in, -1 out
    panned = pyqtSignal(float, float)   # how far, as a part of what shows
    mode_step = pyqtSignal(int)         # +1 the next mode, -1 the one before
    moved = pyqtSignal(str)             # an arrow key that moves the focus: up, down, left or right
    closed = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(640, 360)
        self.zoom, self.scale = 1.0, 0.0
        self.summary, self.time, self.status, self.failed = "", "", "", False
        self.column, self.row = QVBoxLayout(self), QHBoxLayout()
        self.view = PictureView()
        self.view.dragged.connect(self.panned)
        self.view.wheeled.connect(self.zoomed)
        self.column.addWidget(self.view, 1)
        self.line = QLabel()
        self.line.setTextFormat(Qt.TextFormat.RichText)
        self.line.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.line.setWordWrap(True)
        self.column.addWidget(self.line)
        self.buttons: list[StateButton] = []
        self.screenshot_button = self._button("Screenshot", "S", "Save what the screen shows as a PNG in your "
                                              "Pictures folder",
                                              self.screenshot.emit)
        self.record_button = self._button(RECORD, "R", "Record what the screen shows as an MP4 in your Videos "
                                          "folder. Choose it again to stop.",
                                          self.record.emit)
        self.gray_button = self._button(GRAY, "G", "Black and white, or color again. The app remembers your choice.",
                                        self.gray.emit)
        self.zoom_out_button = self._button("Zoom −", "−", "Zoom out. The mouse wheel does the same.",
                                            lambda: self.zoomed.emit(-1))
        self.zoom_in_button = self._button("Zoom +", "+", "Zoom in. The steps are 1x, 1.5x, 2x, 3x and 4x. The mouse "
                                           "wheel does the same. The arrow keys or a drag move the zoomed picture.",
                                           lambda: self.zoomed.emit(1))
        self.mode_down_button = self._button("Mode −", "Page Up", "Go to the mode before. You cannot do this during "
                                             "a recording.",
                                             lambda: self.mode_step.emit(-1))
        self.mode_up_button = self._button("Mode +", "Page Down", "Go to the next mode. You cannot do this during a "
                                           "recording.",
                                           lambda: self.mode_step.emit(1))
        self.close_button = self._button("Close", "Esc", "Back to the window. A recording stops, and the app keeps it.",
                                         self.close)
        self.column.addLayout(self.row)

    def _button(self, word: str, caption: str, tooltip: str, action: Callable[[], object]) -> StateButton:
        button = StateButton(word, caption, tooltip)
        button.clicked.connect(lambda: action())
        button.moved.connect(self._arrow)
        self.row.addWidget(button, 1)
        self.buttons.append(button)
        return button

    def _arrow(self, direction: str) -> None:
        if self.zoom == 1.0:
            self.moved.emit(direction)
        else:
            self.panned.emit(*(part * PAN_STEP for part in PANS[direction]))

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        scale = max(design.SMALLEST, min(1.0, self.height() / design.FULL_HEIGHT, self.width() / WIDTH))
        if scale == self.scale:
            return
        self.scale = scale
        edge, low, gap = (round(size * scale) for size in (24, design.MARGIN_BOTTOM, design.ROW_GAP))
        self.column.setContentsMargins(0, 0, 0, low)
        self.column.setSpacing(round(10 * scale))
        self.row.setContentsMargins(edge, 0, edge, 0)
        self.row.setSpacing(gap)
        self.line.setStyleSheet(f"font-size:{round(design.KEYS_FONT * scale)}px; font-weight:600;")
        for button in self.buttons:
            button.set_scale(scale)

    def _show_line(self) -> None:
        parts = [html.escape(self.summary)] if self.summary else []
        if self.time:
            parts.append(f"<span style='color:{accent()}'>●</span> {self.time}")
        if self.status:
            color = STATE_COLORS["warn"] if self.failed else accent()
            parts.append(f"<span style='color:{color}'>{html.escape(self.status)}</span>")
        text = "&nbsp; | &nbsp;".join(parts)
        if text != self.line.text():
            self.line.setText(text)

    def show_summary(self, text: str, zoom: float) -> None:
        """The mode and the look, and the zoom, which decides what the arrow keys do."""
        self.summary, self.zoom = text, zoom
        self._show_line()

    def show_recording(self, running: bool, seconds: int) -> None:
        self._word(self.record_button, STOP if running else RECORD)
        self.record_button.show_state("Recording, R" if running else "R", accent() if running else None)
        self.time = f"{seconds // 60}:{seconds % 60:02d}" if running else ""
        for button in (self.mode_down_button, self.mode_up_button):
            button.setEnabled(not running)
        self._show_line()

    def show_gray(self, gray: bool) -> None:
        self._word(self.gray_button, COLOR if gray else GRAY)

    @staticmethod
    def _word(button: StateButton, word: str) -> None:
        if button.text() != word:
            button.setText(word)
            button.setAccessibleName(f"{word}, {button.caption}")
            button.update()

    def say(self, text: str, ok: bool = True) -> None:
        if not ok:
            applog.shown(text, logging.WARNING)
        self.status, self.failed = text, not ok
        self._show_line()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        key = event.key()
        arrows = {Qt.Key.Key_Left: "left", Qt.Key.Key_Right: "right", Qt.Key.Key_Up: "up", Qt.Key.Key_Down: "down"}
        if key == Qt.Key.Key_Escape:
            self.close()
        elif key in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self.zoomed.emit(1)
        elif key in (Qt.Key.Key_Minus, Qt.Key.Key_Underscore):
            self.zoomed.emit(-1)
        elif key == Qt.Key.Key_G:
            self.gray.emit()
        elif key == Qt.Key.Key_S:
            self.screenshot.emit()
        elif key == Qt.Key.Key_R:
            self.record.emit()
        elif key == Qt.Key.Key_PageUp:
            self.mode_step.emit(-1)
        elif key == Qt.Key.Key_PageDown:
            self.mode_step.emit(1)
        elif key in arrows:
            self._arrow(arrows[key])
        else:
            super().keyPressEvent(event)
            return
        event.accept()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.closed.emit()
        super().closeEvent(event)
