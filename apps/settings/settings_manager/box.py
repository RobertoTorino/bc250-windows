# SPDX-License-Identifier: GPL-3.0-or-later
"""A setting's box: its name, what the user loses, and a switch with the state beside it."""

from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPen
from PyQt6.QtWidgets import QAbstractButton

from bc250_core.full import design
from bc250_core.full.view import _Focusable, _painter, surface
from bc250_core.theme import muted, ring
from bc250_core.widgets import accent, current_theme

from . import board
from .catalog import Setting

W, H = 440, 220                         # four beside each other on a Full HD screen, so the buttons stay in sight
EDGE, SWITCH_W, SWITCH_H, BOTTOM = 26, 84, 44, 22
NAME_FONT, LOSS_FONT, STATE_FONT = 28, 21, 24
WORDS = {board.ON: "On", board.OFF: "Off", board.ON_LATER: "On after a restart", board.OFF_LATER: "Off after a restart",
         board.STAYS: "Off, but it still runs", board.ABSENT: "Not on this PC"}
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


class SettingBox(_Focusable, QAbstractButton):
    moved = pyqtSignal(str)

    def __init__(self, setting: Setting) -> None:
        super().__init__()
        self.setting, self.state = setting, board.ON
        self.setCheckable(True)                 # checked: the setting is on, or will be after Apply
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggled.connect(lambda _on: self.name_it())
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(round(W * scale), round(H * scale))
        self.update()

    def is_on(self) -> bool:
        return self.state in (board.ON, board.ON_LATER)

    def waits(self) -> bool:
        """Whether the switch differs from the PC."""
        return self.state != board.ABSENT and self.isChecked() != self.is_on()

    def set_state(self, state: str, keep: bool = False) -> None:
        """*keep*: a switch the user has set stays as it is."""
        waited = keep and self.waits()
        if state != self.state:
            self.state = state
            self.update()
        self.setEnabled(state != board.ABSENT)
        if not waited:
            self.setChecked(self.is_on())
        self.name_it()

    def words(self) -> str:
        if self.waits():
            return "Comes back with Apply" if self.isChecked() else "Goes off with Apply"
        return WORDS[self.state]

    def name_it(self) -> None:
        self.setAccessibleName(f"{self.setting.name}, {self.words()}. Off: {self.setting.loss}")

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        theme, s, p = current_theme(), self.scale, _painter(self)
        gray, focus = muted(theme), self.hasFocus()
        p.setPen(QPen(QColor(accent() if focus else ring(theme)), 4 if focus else 2))
        p.setBrush(surface(self, self.isEnabled() and self.underMouse()))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(3, 3, -3, -3), design.BOX_RADIUS * s, design.BOX_RADIUS * s)
        wide = self.width() - 2 * EDGE * s

        def font(size: int, weight: QFont.Weight) -> None:
            used = QFont(self.font())
            used.setPixelSize(round(size * s))
            used.setWeight(weight)
            p.setFont(used)

        font(NAME_FONT, QFont.Weight.Bold)
        p.setPen(QColor(theme.text if self.isEnabled() else gray))
        p.drawText(QRectF(EDGE * s, 18 * s, wide, 40 * s), LEFT, self.setting.name)
        font(LOSS_FONT, QFont.Weight.Medium)
        p.setPen(QColor(theme.text if self.isEnabled() else gray))
        p.setOpacity(0.7)
        p.drawText(QRectF(EDGE * s, 62 * s, wide, 64 * s),
                   int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop) | int(Qt.TextFlag.TextWordWrap),
                   f"Off: {self.setting.loss}")
        p.setOpacity(1.0)
        on, w, h = self.isChecked() and self.isEnabled(), SWITCH_W * s, SWITCH_H * s
        x, y = EDGE * s, self.height() - BOTTOM * s - h
        p.setPen(QPen(QColor(accent() if on else gray), 2))
        p.setBrush(QColor(accent() if on else theme.button))
        p.drawRoundedRect(QRectF(x, y, w, h), h / 2, h / 2)
        knob, gap = h - 12 * s, 6 * s
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme.accent_text if on else theme.text))
        p.drawEllipse(QRectF(x + w - knob - gap if on else x + gap, y + gap, knob, knob))
        font(STATE_FONT, QFont.Weight.Bold)
        p.setPen(QColor(accent() if self.waits() or self.state == board.STAYS else theme.text if self.isEnabled() else gray))
        p.drawText(QRectF(x + w + 18 * s, y, wide - w - 18 * s, h), LEFT, self.words())
