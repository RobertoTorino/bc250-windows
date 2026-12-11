# SPDX-License-Identifier: GPL-3.0-or-later
"""The chip's 8 physical cores of 2 threads each, large, each cell with its state in color and in words: on now, not
tested yet, testing, healthy, fails every time, fails at random, or not read yet."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QSizePolicy, QWidget

from bc250_core.theme import BLUE, GREEN, GREY, ORANGE, THEME, YELLOW

from .progress import CORES

# state -> (background, word, text color)
CELLS = {
    "on": (GREEN, "On", "white"),
    "wait": (GREY, "Not tested", "white"),
    "now": (YELLOW, "Testing", "black"),
    "ok": (BLUE, "Healthy", "white"),
    "bad": (ORANGE, "Fails", "white"),
    "random": (ORANGE, "Random", "white"),
    "unknown": (THEME.alt, "Not read", "white"),         # the theme's card color: no color of its own
}
LEGEND = (f"<span style='color:{GREEN}'>■</span> on now &nbsp; <span style='color:{GREY}'>■</span> not tested yet "
          f"&nbsp; <span style='color:{YELLOW}'>■</span> testing &nbsp; <span style='color:{BLUE}'>■</span> healthy "
          f"&nbsp; <span style='color:{ORANGE}'>■</span> fails every time &nbsp; "
          f"<span style='color:{ORANGE}'>■</span> fails at random")


class CoreMap(QWidget):
    CELL_HEIGHT = 56

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        self.cells: list[QLabel] = []
        for core in CORES:
            cell = QLabel()
            cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cell.setMinimumSize(96, self.CELL_HEIGHT)
            cell.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            grid.addWidget(cell, core // 4, core % 4)
            self.cells.append(cell)
        for column in range(4):
            grid.setColumnStretch(column, 1)
        self.states: list[str] = []
        self.set_states(["unknown"] * len(CORES))

    def set_states(self, states: list[str]) -> None:
        self.states = list(states)
        for core, state in enumerate(states):
            colour, word, ink = CELLS[state]
            cell = self.cells[core]
            cell.setText(f"core{core}\n{word}")
            cell.setStyleSheet(f"background:{colour}; color:{ink}; border-radius:6px; font-size:14px; "
                               "font-weight:700;")
