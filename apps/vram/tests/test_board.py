# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app reads without an administrator."""

from __future__ import annotations

import time

import pytest

from memory_manager import board


@pytest.mark.parametrize(("own", "split"), [
    (8355053568, 8192),                     # Windows on BC-250, 31-12-2026: the driver has 7968 MB of the 8192
    (8192 * board.MB, 8192), (5920 * board.MB, 6144), (300 * board.MB, 512), (0, None), (None, None),
    (15000 * board.MB, None)])              # no split the board can have
def test_the_split_is_what_the_driver_has_rounded_up(own, split):
    assert board.split_of(own) == split


def test_a_reading():
    now = board.read(lambda: 7968 * board.MB, lambda: ["AMD", "BC250_"], lambda: 60.0)
    assert now.split == 8192 and now.program and now.started == pytest.approx(time.time() - 60, abs=5)
    assert not board.read(lambda: None, lambda: ["AMD"], lambda: 0.0).program
