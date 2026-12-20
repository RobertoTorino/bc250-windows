# SPDX-License-Identifier: GPL-3.0-or-later
"""marks: the symbols of the buttons with a risk, that change the board or that need an administrator."""

from __future__ import annotations

import pytest
from PyQt6.QtGui import QColor

from bc250_core.full import marks
from bc250_core.full.pages import ActionButton
from bc250_core.widgets import accent


def lit(button, left=0.0, right=1.0) -> int:
    """How many points of the lower half, between *left* and *right*, have the accent color. Its edge is left out."""
    image, color = button.grab().toImage(), QColor(accent()).rgb()
    w, h = image.width(), image.height()
    return sum(image.pixelColor(x, y).rgb() == color for x in range(int(w * left) + 8, int(w * right) - 8)
               for y in range(h // 2, h - 8))


def shown(**values) -> ActionButton:
    button = ActionButton("Apply", "It", **values)
    button.resize(400, button.height())
    return button


def test_the_highest_kind_is_shown():
    assert marks.highest(()) == ""
    assert marks.highest((marks.ADMINISTRATOR, marks.BOARD)) == marks.BOARD
    assert marks.highest((marks.ADMINISTRATOR, marks.BOARD, marks.RISK)) == marks.RISK
    with pytest.raises(ValueError):
        marks.highest(("danger",))


@pytest.mark.parametrize("kind", marks.KINDS)
def test_the_symbol_is_in_the_lower_left_corner_while_the_button_can_do_something(qapp, kind):
    button = shown(kinds=(kind,))
    assert lit(button, 0, 0.2) > 20 and not lit(button, 0.2)
    button.setEnabled(False)
    assert not lit(button)


def test_the_symbols_differ_and_another_button_has_none(qapp):
    pictures = [shown(kinds=(kind,)).grab().toImage() for kind in marks.KINDS]
    assert pictures[0] != pictures[1] != pictures[2] != pictures[0]
    assert not lit(shown())
