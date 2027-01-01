# SPDX-License-Identifier: GPL-3.0-or-later
"""What the GPU's driver says about the Compute Units (CUs): whether the board is stock or unlocked. Read only.

Core's kmd_settings.py reads the driver's own store, without the driver's tool and without an administrator (owner,
01-01-2027). CuModeLastApplied is what the driver put on when Windows started: 24 for a stock board, 40 for an unlocked
one. In that mode CuDisableWgp has a bit for each WGP that stays off, 5 bits for each row."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from bc250_core import kmd_settings

from .results import Masks

STOCK, UNLOCKED = 24, 40


@dataclass(frozen=True)
class Board:
    unlocked: bool
    masks: Masks | None = None              # what is on. None for a stock board: only the results file says which 24


def read(store: Callable[[], kmd_settings.Store] = kmd_settings.read) -> Board:
    """OSError when the driver does not say."""
    found = store()
    mode, off = found.record("CuModeLastApplied"), found.value("CuDisableWgp") or 0
    if mode == STOCK:
        return Board(False)
    if mode == UNLOCKED:
        return Board(True, tuple(31 & ~(off >> 5 * row) for row in range(4)))
    raise OSError("the driver did not say how many Compute Units it put on")
