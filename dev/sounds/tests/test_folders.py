# SPDX-License-Identifier: GPL-3.0-or-later
"""Where Sound Lab writes on Windows: the suite's own folders (workspace rule 52), never ~\\.cache or the registry."""

from __future__ import annotations

import importlib
import sys

from bc250_core import platform

import sound_lab
from sound_lab import player


def test_the_play_folder_is_in_the_suites_folder_on_windows(monkeypatch, tmp_path):
    monkeypatch.setattr(platform, "WINDOWS", True)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    try:
        assert importlib.reload(player).CACHE == tmp_path / "Local" / "bc250-windows-suite" / "nexus-sound-lab" / "play"
    finally:
        monkeypatch.undo()
        importlib.reload(player)


def test_the_settings_go_in_the_suites_folder_on_windows(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    try:
        assert importlib.reload(sound_lab).INFO.org == "bc250-windows-suite"
    finally:
        monkeypatch.undo()
        importlib.reload(sound_lab)
    expected = "bc250-windows-suite" if sys.platform == "win32" else "nexus-sound-lab"
    assert sound_lab.INFO.org == expected                  # back to this system's own
