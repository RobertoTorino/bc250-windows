# SPDX-License-Identifier: GPL-3.0-or-later
"""The board's values from PowerShell, read before every run, with the game on the screen."""

from __future__ import annotations

from types import SimpleNamespace

from bc250_core.platform import NO_WINDOW
from game_benchmark import board


def test_powershell_opens_no_window_over_the_game():
    """Its window minimized Cyberpunk 2077 before every run (18-12-2026)."""
    asked = []

    def run(argv, **options):
        asked.append(options)
        return SimpleNamespace(stdout='{"cores": 8, "threads": 16}')

    assert board.read(run, SimpleNamespace(governor=lambda: None))["Cores"] == "8 cores, 16 threads"
    assert asked[0]["creationflags"] == NO_WINDOW
