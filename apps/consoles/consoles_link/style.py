# SPDX-License-Identifier: GPL-3.0-or-later
"""The app's look: the game managers' black design with the suite's amber (core's gaming), in the place of
Bazzite's gaming blue. The style sheet goes on the main window, so everything in it takes the amber. The names stay
the Bazzite app's, so the code reads the same in both suites."""

from __future__ import annotations

from bc250_core import gaming
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QPushButton, QWidget

THEME = gaming.THEME                    # the managers' black window and silver text, whatever theme the suite has
BLUE = gaming.ACCENT                    # the suite's amber, in the place of Bazzite's gaming blue
ON_BLUE = gaming.ON_ACCENT              # text on the amber: dark, as silver does not read on it
MARK = gaming.ACCENT                    # the controller test's dots

STYLESHEET = gaming.STYLESHEET + f"""
QLabel[step="true"] {{ background:{BLUE}; color:{ON_BLUE}; font-weight:800; border-radius:12px; }}
"""


def apply(window: QWidget) -> None:
    """The managers' style sheet and the step badges' rule, and the amber as the window's selection color."""
    gaming.apply(window)
    window.setStyleSheet(window.styleSheet() + STYLESHEET[len(gaming.STYLESHEET):])


def link(widget: QWidget, url: str, text: str) -> str:
    """A link in rich text, in the amber."""
    return gaming.link(widget, url, text)


def primary_button(text: str, tooltip: str = "") -> QPushButton:
    """A main action, filled with the amber."""
    return gaming.primary_button(text, tooltip)


def step_badge(number: int) -> QLabel:
    """The number of a step in an amber circle."""
    badge = QLabel(str(number))
    badge.setProperty("step", True)
    badge.setFixedSize(24, 24)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return badge
