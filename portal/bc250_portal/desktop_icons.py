# SPDX-License-Identifier: GPL-3.0-or-later
"""The apps' icons on the Desktop, which the user switches on or off in the portal (the "Icons on Desktop" pill).

Every app's installer writes a Start-menu entry, a shortcut in the suite's own folder of the Start menu
(Programs\\BC250 Windows Suite\\<app>.lnk, as the Windows Portable Suite's apps have theirs), and by default the same
shortcut on the Desktop. The portal starts every app, so the Desktop icons are optional: switched off, the portal
removes the Desktop copies of the suite's Start-menu entries; switched on, it copies every installed app's entry
there. Only files named like an entry of the suite's folder are touched, and never the portal's own icon. The
Start-menu entries always stay.

A right click on a tile offers "Shortcut to Desktop" (owner, 02-12-2026): one app's icon on the Desktop, whichever
way the pill is. Windows writes it (core's make_shortcut), named after the tile, and it starts what the tile's launch
command starts, so a quickfix's tile gets one that opens the quickfix. The portal remembers these, and switched off
it leaves them."""

from __future__ import annotations

import shlex
import subprocess
import shutil
from dataclasses import dataclass
from pathlib import Path

from bc250_core.platform import WINDOWS, expand, make_shortcut, start_menu

from . import APP_NAME

PORTAL = f"{APP_NAME}.lnk"
PATTERN = "*.lnk"
DESKTOP_FOLDER = "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}"       # Windows' known folder Desktop (FOLDERID_Desktop)


def desktop_dir() -> Path:
    """The user's Desktop folder as Windows names it (it may be moved, to OneDrive for one), else ~/Desktop."""
    if WINDOWS:
        import ctypes

        class Guid(ctypes.Structure):
            _fields_ = [("data1", ctypes.c_ulong), ("data2", ctypes.c_ushort), ("data3", ctypes.c_ushort),
                        ("data4", ctypes.c_ubyte * 8)]

        try:
            ole32, shell32 = ctypes.windll.ole32, ctypes.windll.shell32  # type: ignore[attr-defined]
            folder, found = Guid(), ctypes.c_void_p()
            ole32.CLSIDFromString(DESKTOP_FOLDER, ctypes.byref(folder))
            if shell32.SHGetKnownFolderPath(ctypes.byref(folder), 0, None, ctypes.byref(found)) == 0 and found:
                try:
                    return Path(ctypes.wstring_at(found.value))
                finally:
                    ole32.CoTaskMemFree(found)
        except (AttributeError, OSError):
            pass
    return Path.home() / "Desktop"


def menu_dir() -> Path:
    """The suite's folder of the Start menu."""
    return start_menu() / APP_NAME


def launchers(menu: Path) -> list[Path]:
    """The installed apps' Start-menu entries, the portal's own left out."""
    if not menu.is_dir():
        return []
    return sorted(p for p in menu.glob(PATTERN) if p.name != PORTAL and p.is_file())


def on_desktop(desktop: Path, menu: Path) -> list[Path]:
    """The apps' icons on the Desktop now."""
    return [desktop / p.name for p in launchers(menu) if (desktop / p.name).is_file()]


def remove(desktop: Path, menu: Path, keep: tuple[str, ...] = ()) -> list[str]:
    """Removes the apps' icons from the Desktop, those named in *keep* (the shortcuts the user chose) left."""
    removed = []
    for icon in on_desktop(desktop, menu):
        if icon.name in keep:
            continue
        icon.unlink(missing_ok=True)
        removed.append(icon.name)
    return removed


def add(desktop: Path, menu: Path) -> list[str]:
    """Copies every app's Start-menu entry to the Desktop: a shortcut holds all it needs, so the copy starts the app
    as the entry does."""
    if not desktop.is_dir():
        return []
    added = []
    for entry in launchers(menu):
        icon = desktop / entry.name
        if icon.is_file():
            continue
        shutil.copyfile(entry, icon)
        added.append(icon.name)
    return added


@dataclass(frozen=True)
class Shortcut:
    """A tile's shortcut on the Desktop: its file *name*, the *program* it starts and the *arguments*."""
    name: str
    program: Path
    arguments: str = ""


def launch_argv(command: str) -> list[str]:
    """A manifest's launch *command* as argv: the program (with ~ and %VARIABLES% expanded) and its arguments, in
    Windows' quoting, where a backslash is part of a path."""
    parts = shlex.split(command, posix=False)
    argv = [p[1:-1] if len(p) >= 2 and p[0] == p[-1] and p[0] in "\"'" else p for p in parts]
    if argv:
        argv[0] = str(expand(argv[0]))
    return argv


def shortcut(title: str, command: str) -> Shortcut | None:
    """The shortcut for a tile named *title* whose launch *command* is given, as the portal starts it (the program
    with ~ expanded); None when that program is not installed."""
    argv = launch_argv(command)
    if not argv:
        return None
    program = Path(argv[0])
    if not program.is_file():
        return None
    return Shortcut(f"{title}.lnk", program, subprocess.list2cmdline(argv[1:]))


def add_shortcut(desktop: Path, found: Shortcut, description: str = "") -> Path:
    """One app's icon on the Desktop, written by Windows. RuntimeError when it could not be written."""
    icon = desktop / found.name
    make_shortcut(icon, found.program, found.arguments, description=description)
    return icon
