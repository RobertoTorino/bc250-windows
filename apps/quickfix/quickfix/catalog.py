# SPDX-License-Identifier: GPL-3.0-or-later
"""The quickfixes: a page of the window each, for one job. The portal shows each as a tile of its own in System, from
the [[apps.quickfix.quickfixes]] tables of its apps.toml, which name the same keys, names and summaries
(tests/test_catalog.py keeps the two the same)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Quickfix:
    key: str                    # "tools": Win-Quickfix.exe tools opens its page
    name: str                   # "Quickfix"
    page: str                   # "Tools": the word on its page's button in the window
    summary: str                # one line, on its tile
    changes_board: bool = False


QUICKFIXES: tuple[Quickfix, ...] = (
    Quickfix("tools", "Quickfix", "Tools",
             "Shows the optional tools Board Test's tests use and which of them are there. "
             "It installs the missing ones."),
    Quickfix("perflog", "Logging", "Frame rate",
             "Adds you to Windows' Performance Log Users group, so PresentMon can record a game's frame rate.",
             changes_board=True),
    Quickfix("rescue", "Rescue", "Rescue",
             "Hold PS and Create on the controller to end a frozen game or restart the board.",
             changes_board=True),
    Quickfix("vc", "Virtual Controller", "VC",
             "Lets games that don't know the DualSense use it, with its rumble.",
             changes_board=True),
)

BY_KEY = {quickfix.key: quickfix for quickfix in QUICKFIXES}
