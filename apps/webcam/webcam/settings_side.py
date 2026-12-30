# SPDX-License-Identifier: GPL-3.0-or-later
"""The picture settings beside the picture (the owner approved the design on 30-12-2026): a row for each setting with
less, its value and more, and under them Defaults and Back. The value itself puts its setting back to the camera's own.
The buttons of the Picture page give way in height, so a low window shows them all."""

from __future__ import annotations

from collections.abc import Iterable

from PyQt6.QtCore import QRect, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter
from PyQt6.QtWidgets import QGridLayout, QSizePolicy, QWidget

from bc250_core.full import design
from bc250_core.full.pages import StateButton
from bc250_core.theme import muted
from bc250_core.widgets import current_theme

from .controls import NAMES, Control

NONE = "—"
ROW_H, LOWEST, SIGN_FONT = 92, 60, 44       # px at full size: a row, the lowest a button gets, and the − and +
LESS, MORE = "−", "+"


class SideButton(StateButton):
    """A button *high* px at full size, and lower when the window has less room."""

    def __init__(self, word: str, caption: str, tooltip: str = "", high: int = design.ACTION_H) -> None:
        self.high = high
        super().__init__(word, caption, tooltip)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setMinimumHeight(round(LOWEST * scale))
        self.setMaximumHeight(round(self.high * scale))
        self.updateGeometry()

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt override)
        return QSize(round(LOWEST * self.scale), round(self.high * self.scale))


class SignButton(SideButton):
    """− or +, alone and large. It repeats while the mouse holds it."""

    def __init__(self, sign: str, name: str) -> None:
        super().__init__("", "", high=ROW_H)
        self.sign = sign
        self.setAccessibleName(name)
        self.setAutoRepeat(True)

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().paintEvent(event)
        painter, font, theme = QPainter(self), QFont(self.font()), current_theme()
        font.setPixelSize(max(1, round(SIGN_FONT * self.scale)))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(theme.text if self.isEnabled() else muted(theme)))
        painter.drawText(QRect(self.rect()), Qt.AlignmentFlag.AlignCenter, self.sign)


class SettingsSide(QWidget):
    stepped = pyqtSignal(str, int)          # a setting's key, and -1 or 1
    put_back = pyqtSignal(str)              # a setting to the camera's own value
    defaults = pyqtSignal()
    back = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        rows, low = QGridLayout(self), QGridLayout()
        rows.setContentsMargins(0, 0, 0, 0)
        self.rows: dict[str, tuple[SignButton, SideButton, SignButton]] = {}
        for y, (key, name) in enumerate(NAMES.items()):
            less, more = SignButton(LESS, f"{name}, less"), SignButton(MORE, f"{name}, more")
            value = SideButton(NONE, name, high=ROW_H)
            less.clicked.connect(lambda _checked=False, key=key: self.stepped.emit(key, -1))
            more.clicked.connect(lambda _checked=False, key=key: self.stepped.emit(key, 1))
            value.clicked.connect(lambda _checked=False, key=key: self.put_back.emit(key))
            self.rows[key] = less, value, more
            for x, button in enumerate(self.rows[key]):
                rows.addWidget(button, y, x)
        for x, share in enumerate((1, 3, 1)):
            rows.setColumnStretch(x, share)
        self.defaults_button = SideButton("Defaults", "The camera's own", high=ROW_H)
        self.back_button = SideButton("Back", "Keeps the values", high=ROW_H)
        self.defaults_button.clicked.connect(lambda: self.defaults.emit())
        self.back_button.clicked.connect(lambda: self.back.emit())
        low.addWidget(self.defaults_button, 0, 0)
        low.addWidget(self.back_button, 0, 1)
        rows.addLayout(low, len(NAMES), 0, 1, 3)
        rows.setRowStretch(len(NAMES) + 1, 1)
        self.show_controls(())

    def show_controls(self, controls: Iterable[Control]) -> None:
        """The values the camera has. A setting it does not have is gray."""
        found = {control.key: control for control in controls}
        for key, row in self.rows.items():
            control, value = found.get(key), row[1]
            word = control.shown if control else NONE
            if value.text() != word:
                value.setText(word)
                value.setAccessibleName(f"{word}, {NAMES[key]}")
                value.update()
            value.setToolTip("Choose it to go back to the camera's own value." if control
                             else "The camera does not report this setting.")
            for button in row:
                button.setEnabled(control is not None)
        self.defaults_button.setEnabled(bool(found))

    def first(self) -> QWidget:
        return next((row[1] for row in self.rows.values() if row[1].isEnabled()), self.back_button)
