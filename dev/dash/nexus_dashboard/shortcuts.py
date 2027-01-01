# SPDX-License-Identifier: GPL-3.0-or-later
"""A development app's shortcut on the Desktop, from a right click on its tile (owner, 01-01-2027: Open and Shortcut
to Desktop, as the portal's tiles have them). It is the shortcut the app's own install.ps1 puts there: the same name,
the checkout's pythonw with tools/start.pyw, so no terminal shows, and the app's icon in its folder under the suite's.
Nothing else of install.ps1 happens: no Start-menu entry, and no venv is made."""

from __future__ import annotations

import struct
from collections.abc import Callable
from pathlib import Path

from bc250_core.platform import WINDOWS, app_data, make_shortcut

from .checkout import DevApp

DESKTOP_FOLDER = "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}"       # Windows' known folder Desktop (FOLDERID_Desktop)
ICON_PX = 128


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


def link(desktop: Path, app: DevApp) -> Path:
    """Where *app*'s shortcut is on the Desktop: named as the app, as its install.ps1 names it."""
    return desktop / f"{app.name}.lnk"


def icon(app: DevApp, home: Path | None = None) -> Path | None:
    """The shortcut's icon, %LOCALAPPDATA%\\bc250-windows-suite\\<app id>\\<app id>.ico: the app's 128 px PNG as it is
    (Windows reads a PNG in an .ico), written when install.ps1 has not written it yet. None for an app without one."""
    found = (home or app_data(app.app_id)) / f"{app.app_id}.ico"
    if found.is_file():
        return found
    pictures = sorted((app.folder / "images").glob(f"*-{ICON_PX}.png"))
    if not pictures:
        return None
    data = pictures[0].read_bytes()
    found.parent.mkdir(parents=True, exist_ok=True)
    # An icon with one image: the header, the image's entry (128 by 128, 32 bits, its size and where it begins)
    found.write_bytes(struct.pack("<HHHBBBBHHII", 0, 1, 1, ICON_PX, ICON_PX, 0, 0, 1, 32, len(data), 22) + data)
    return found


def add(desktop: Path, app: DevApp, root: Path, make: Callable[..., None] = make_shortcut,
        home: Path | None = None) -> Path:
    """Puts *app*'s shortcut on the Desktop; it starts the app in the checkout *root*. RuntimeError or OSError when it
    could not be written."""
    found = link(desktop, app)
    make(found, root / ".venv-windows" / "Scripts" / "pythonw.exe", f'"{root / "tools" / "start.pyw"}" "{app.folder}"',
         workdir=app.folder, icon=icon(app, home), description=f"{app.name} ({root})")
    return found
