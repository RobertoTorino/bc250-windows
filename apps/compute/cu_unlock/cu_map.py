# SPDX-License-Identifier: GPL-3.0-or-later
"""The map: 4 rows of 5 WGPs, and a WGP is two Compute Units. Green is on, gray is off, and orange failed its test. At the
right of each row stands its mask, the same in numbers."""

from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPen
from PyQt6.QtWidgets import QGridLayout, QVBoxLayout, QWidget

from bc250_core.full import design
from bc250_core.full.pages import ValueBox, _two_lines
from bc250_core.full.view import _painter, surface
from bc250_core.theme import STATE_COLORS, muted, ring
from bc250_core.widgets import current_theme

from .results import BAD, RANDOM, ROWS, WGPS, Masks, Results


class WgpBox(ValueBox):
    """One WGP: On or Off, with bad or random behind it when it failed its test."""

    HIGH = 130

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(round(self.HIGH * scale))

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        theme, s, painter = current_theme(), self.scale, _painter(self)
        fill = QColor(self.color or ring(theme))
        fill.setAlpha(60)
        painter.setPen(QPen(QColor(self.color or ring(theme)), 3 if self.color else 2))
        painter.setBrush(fill if self.color else surface(self))
        radius = design.SYMBOL_RADIUS * s
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(3, 3, -3, -3), radius, radius)
        _two_lines(painter, self.rect(), self.font(),
                   (self.value, round(36 * s), theme.text if self.color else muted(theme)),
                   (self.caption, round(design.CAPTION_FONT * s), muted(theme)), round(6 * s))


class RowText(WgpBox):
    """The row's name or its mask, without a frame."""

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        theme, s, painter = current_theme(), self.scale, _painter(self)
        if not self.caption:
            font = QFont(self.font())
            font.setPixelSize(round(24 * s))
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(QColor(theme.text))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.value)
            return
        _two_lines(painter, self.rect(), self.font(), (self.value, round(28 * s), theme.text),
                   (self.caption, round(design.CAPTION_FONT * s), muted(theme)), round(6 * s))

    def set_texts(self, value: str, caption: str) -> None:
        self.caption = caption
        self.set_value(value)
        self.update()


class CuMap(QWidget):
    def __init__(self) -> None:
        super().__init__()
        whole, grid = QVBoxLayout(self), QGridLayout()
        self.boxes, self.mask_texts = [], []
        for row, name in enumerate(ROWS):
            title, mask = RowText(""), RowText("Mask")
            title.set_value(name)
            line = [WgpBox(f"WGP{number}") for number in range(WGPS)]
            for column, widget in enumerate((title, *line, mask)):
                grid.addWidget(widget, row, column)
            self.boxes.append(line)
            self.mask_texts.append(mask)
        for column in range(WGPS + 2):
            grid.setColumnStretch(column, 2 if 0 < column <= WGPS else 1)
        whole.addLayout(grid)
        whole.addStretch(1)

    def show_masks(self, on: Masks | None, results: Results | None) -> None:
        for row, line in enumerate(self.boxes):
            for number, box in enumerate(line):
                verdict, passed, runs = (results.verdicts if results else {}).get((row, number), ("", 0, 0))
                word = "—" if on is None else "On" if on[row] >> number & 1 else "Off"
                tips = {"—": "The app does not know whether this WGP is on.", "On": "The GPU uses this WGP.",
                        "Off": "The GPU does not use this WGP."}
                tip = tips[word]
                if verdict:
                    tip += f" It passed {passed} of {runs} tests on Bazzite."
                if verdict in (BAD, RANDOM):
                    box.set_value(verdict.capitalize() if word == "—" else f"{word}, {verdict}", tip, STATE_COLORS["warn"])
                else:
                    box.set_value(word, tip, STATE_COLORS["ok"] if word == "On" else None)
            if on is None:
                self.mask_texts[row].set_texts("—", "Mask")
            else:
                self.mask_texts[row].set_texts(f"0x{on[row]:02x}", f"{on[row]:05b}")
