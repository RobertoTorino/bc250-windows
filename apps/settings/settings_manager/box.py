# SPDX-License-Identifier: GPL-3.0-or-later
"""A setting's box: its name, what the user loses, a switch with the state beside it, and the pin that keeps it off."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPen, QPolygonF
from PyQt6.QtWidgets import QAbstractButton

from bc250_core.full import design
from bc250_core.full.view import _Focusable, _painter, surface
from bc250_core.theme import muted, ring
from bc250_core.widgets import accent, current_theme, hide_tooltip

from . import board
from .catalog import Setting

W, H = 440, 220                         # four beside each other on a Full HD screen, so the buttons stay in sight
EDGE, SWITCH_W, SWITCH_H, BOTTOM = 26, 84, 44, 22
PIN = 64                                # the corner at the bottom right that takes a click on the pin
PIN_SHAPE = [QPointF(*at) for at in ((-7, -15), (7, -15), (5, -3), (10, 3), (-10, 3), (-5, -3))]
PIN_TIP = "Keep off: when this setting has come back, the app turns it off again after you sign in"
NAME_FONT, LOSS_FONT, STATE_FONT = 28, 21, 24
WORDS = {board.ON: "On", board.OFF: "Off", board.ON_LATER: "On after a restart", board.OFF_LATER: "Off after a restart",
         board.STAYS: "Off, but it still runs", board.ABSENT: "Not on this PC"}
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


class SettingBox(_Focusable, QAbstractButton):
    moved = pyqtSignal(str)
    pinned = pyqtSignal()

    def __init__(self, setting: Setting) -> None:
        super().__init__()
        self.setting, self.state = setting, board.ON
        self.kept = False
        self.setMouseTracking(True)             # for the hover text of the pin
        self.setCheckable(True)                 # checked: the setting is on, or will be after Apply
        self.setChecked(True)                   # as its state, so a new box is no change to apply
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggled.connect(lambda _on: self.name_it())
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(round(W * scale), round(H * scale))
        self.update()

    def pin_place(self) -> QRectF:
        side = PIN * self.scale
        return QRectF(self.width() - side, self.height() - side, side, side)

    def set_kept(self, on: bool) -> None:
        if on != self.kept:
            self.kept = on
            self.name_it()
            self.update()

    def hitButton(self, pos) -> bool:  # noqa: N802 (Qt override)
        """The pin is not the switch."""
        return super().hitButton(pos) and not self.pin_place().contains(QPointF(pos))

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.button() == Qt.MouseButton.LeftButton and not self.isDown() and self.pin_place().contains(event.position()):
            self.pinned.emit()
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.key() == Qt.Key.Key_P and not event.isAutoRepeat():
            self.pinned.emit()
        else:
            super().keyPressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """Only the pin has a hover text, which core shows in the suite's look."""
        text = PIN_TIP if self.pin_place().contains(event.position()) else ""
        if text != self.toolTip():
            self.setToolTip(text)
            if not text:
                hide_tooltip()
        super().mouseMoveEvent(event)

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
        self.setAccessibleName(f"{self.setting.name}, {self.words()}. Off: {self.setting.loss}{'. Kept off' * self.kept}")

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
        p.drawText(QRectF(EDGE * s, 18 * s, wide, 40 * s), LEFT,
                   QFontMetrics(p.font()).elidedText(self.setting.name, Qt.TextElideMode.ElideRight, round(wide)))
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
        color = QColor(accent() if self.kept else gray)
        p.translate(self.width() - 46 * s, self.height() - 44 * s)
        p.rotate(30)
        p.scale(1.15 * s, 1.15 * s)
        p.setPen(QPen(color, 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(color if self.kept else Qt.BrushStyle.NoBrush)
        p.drawPolygon(QPolygonF(PIN_SHAPE))
        p.drawLine(QPointF(0, 3), QPointF(0, 16))
