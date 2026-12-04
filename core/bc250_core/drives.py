# SPDX-License-Identifier: GPL-3.0-or-later
"""The removable drives of Windows, for the game managers' own game folders (owner, 03-11-2026, from the Windows
Portable Suite's managers: fixed folders, no folder choosing): a USB drive or an SD card is a drive letter Windows
names removable (GetLogicalDrives, GetDriveTypeW). A game folder of an app (Games\\PS2, Games\\PSP, ...) lies in the
user's folder and, when the user made one, on such a drive."""

from __future__ import annotations

import string
from collections.abc import Callable
from pathlib import Path

DRIVE_REMOVABLE = 2                     # GetDriveTypeW's answer for a USB drive or an SD card
Letters = Callable[[], list[tuple[str, int]]]


def drive_types() -> list[tuple[str, int]]:
    """Every drive letter Windows has now, with its kind (GetDriveTypeW); [] off Windows."""
    import ctypes
    try:
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]  # Windows only
    except AttributeError:
        return []
    mask = kernel32.GetLogicalDrives()
    return [(letter, int(kernel32.GetDriveTypeW(f"{letter}:\\")))
            for n, letter in enumerate(string.ascii_uppercase) if mask & (1 << n)]


def removable_drives(letters: Letters = drive_types) -> list[Path]:
    """The removable drives' roots (an SD card, a USB drive), by letter."""
    return [Path(f"{letter}:\\") for letter, kind in letters() if kind == DRIVE_REMOVABLE]


def game_folders(home: Path, games_home: Path, drives: Callable[[], list[Path]] = removable_drives,
                 make: tuple[str, ...] = ()) -> list[Path]:
    """An app's own game folders: *games_home* (Games/PS2) in the home folder, made with the subfolders *make* when
    it is missing, then the same folder on each removable drive that has one."""
    own = home / games_home
    try:
        own.mkdir(parents=True, exist_ok=True)
        for name in make:
            (own / name).mkdir(exist_ok=True)
    except OSError:
        pass
    return [own, *[d / games_home for d in drives() if _is_dir(d / games_home)]]


def _is_dir(place: Path) -> bool:
    # A removable drive without a card (an empty SD slot keeps its letter) makes Windows raise, and is no place
    try:
        return place.is_dir()
    except OSError:
        return False
