# SPDX-License-Identifier: GPL-3.0-or-later
"""A mark on a screenshot: at its spot, moved as a menu that sways, and not there."""

from __future__ import annotations

import pytest
from PyQt6.QtGui import QImage, QPainter

from game_benchmark import screen
from game_benchmark.profiles import PROFILES, If, See, flat


def shot(mark: screen.Mark, right: int = 0, down: int = 0) -> QImage:
    image = QImage(screen.SIZE, QImage.Format.Format_Grayscale8)
    image.fill(20)
    painter = QPainter(image)
    painter.drawImage(mark.x + right, mark.y + down, mark.picture())
    painter.end()
    return image


def marks() -> list[screen.Mark]:
    steps = [step for profile in PROFILES for step in flat((*profile.to_benchmark, *profile.again, *profile.quit))]
    found = {mark for step in steps if isinstance(step, See) for mark in (step.mark, step.skip, step.other) if mark}
    return sorted(found | {step.mark for step in steps if isinstance(step, If)}, key=lambda mark: mark.name)


@pytest.mark.parametrize("mark", marks(), ids=lambda mark: mark.name)
def test_every_mark_has_its_picture_and_is_only_seen_where_it_is(qapp, mark):
    assert not mark.picture().isNull() and screen.seen(shot(mark), [mark]) == [mark]
    others = [other for other in marks() if other != mark]
    assert screen.seen(shot(mark), others) == [] and screen.seen(None, [mark]) == []


@pytest.mark.parametrize("right, down", [(6, 1), (0, 10), (3, -3), (-7, 5)])
def test_a_menu_that_sways_is_seen_too(qapp, right, down):
    assert screen.seen(shot(screen.SOTTR_OPTIONS, right, down), [screen.SOTTR_OPTIONS]) == [screen.SOTTR_OPTIONS]
    assert screen.seen(shot(screen.SOTTR_RESULTS, 40, down), [screen.SOTTR_RESULTS]) == []
