# SPDX-License-Identifier: GPL-3.0-or-later
"""The color of a button that changes the board or asks for an administrator."""

from __future__ import annotations

from PyQt6.QtGui import QColor

from bc250_core.full import glyphs
from bc250_core.full.pages import ActionButton
from bc250_core.full.view import SymbolButton
from bc250_core.widgets import accent


def lit(button) -> int:
    """How many points have the accent color."""
    image, color = button.grab().toImage(), QColor(accent()).rgb()
    return sum(image.pixelColor(x, y).rgb() == color for x in range(image.width()) for y in range(image.height()))


def test_a_colored_button_has_the_accent_only_while_it_can_do_something(qapp):
    button = ActionButton("Apply", "It")
    button.resize(400, button.height())
    assert not lit(button)
    button.set_colored(True)
    assert lit(button) > 200
    button.setEnabled(False)
    assert not lit(button)


def test_a_colored_symbol_too(qapp):
    play = SymbolButton(glyphs.play, "Play")
    assert not lit(play)
    play.set_lit(True)
    assert lit(play) > 100
    play.setEnabled(False)
    assert not lit(play)
