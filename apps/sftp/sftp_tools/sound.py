# SPDX-License-Identifier: GPL-3.0-or-later
"""The beep when a transfer completes."""

from __future__ import annotations

from PyQt6.QtWidgets import QApplication


def play_beep() -> None:
    """Qt's beep, which Windows plays as its default sound."""
    QApplication.beep()
