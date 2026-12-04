# SPDX-License-Identifier: GPL-3.0-or-later
"""The removable drives and an app's own game folders (drives.py; owner, 03-11-2026)."""

from __future__ import annotations

import sys
from pathlib import Path

from bc250_core import drives


def test_removable_drives_are_the_letters_windows_names_removable():
    """A fixed disk (3), a network drive (4) and an optical drive (5) are not; nothing off Windows."""
    letters = [("C", 3), ("D", 5), ("E", 2), ("F", 2), ("Z", 4)]
    assert [str(d) for d in drives.removable_drives(lambda: letters)] == ["E:\\", "F:\\"]
    assert drives.removable_drives(lambda: []) == []
    if sys.platform != "win32":
        assert drives.drive_types() == []


def test_game_folders_are_made_and_found(tmp_path):
    games = Path("Games") / "PS2"
    (tmp_path / "sd" / games).mkdir(parents=True)
    (tmp_path / "stick").mkdir()
    found = drives.game_folders(tmp_path, games, lambda: [tmp_path / "sd", tmp_path / "stick", tmp_path / "gone"],
                                make=("BIOS",))
    assert found == [tmp_path / games, tmp_path / "sd" / games]
    assert (tmp_path / games / "BIOS").is_dir()
    assert drives.game_folders(tmp_path, games, lambda: []) == [tmp_path / games]
