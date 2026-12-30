# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, settings and XDG folders in a temp folder, and XBOX 360 games made
here: a disc image with its game partition's magic (sparse, at the partition's place), an XEX with its execution
info, and an STFS package with its content type, name and title ID."""

from __future__ import annotations

import importlib
import os
import struct
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# The PyQt6 modules the app and its tests import later, imported before a widget exists: Python crashed when
# the garbage collector destroyed a leftover widget inside such an import (tools/tests/test_qt_imports.py).
for module in ("QtNetwork",):
    try:
        importlib.import_module(f"PyQt6.{module}")
    except ImportError:                 # not in this environment: the code that imports it says so
        pass
if sys.platform == "win32" and os.environ.get("SystemRoot"):
    # The offscreen platform has no fonts of its own on Windows: it takes Windows' (and Windows' message font, qapp),
    # so the tests measure a window as Windows draws it.
    os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ["SystemRoot"]) / "Fonts"))
CORE = Path(__file__).resolve().parents[3] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))           # bc250_core from the checkout, as the installer bundles it


def make_iso(path: Path, partition: int = 0) -> Path:
    """An XBOX 360 disc image: "MICROSOFT*XBOX*MEDIA" in sector 32 of a game partition at *partition* (a sparse
    file, so a real disc's place costs no space)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as file:
        file.seek(partition + 32 * 2048)
        file.write(b"MICROSOFT*XBOX*MEDIA" + b"\0" * 2028)
    return path


def xex_bytes(title_id: int = 0x4D5307E6) -> bytes:
    """An XEX's start: the XEX2 header with two optional headers, the second the execution info."""
    data = bytearray(0x100)
    data[0:4] = b"XEX2"
    struct.pack_into(">I", data, 0x14, 2)
    struct.pack_into(">II", data, 0x18, 0x00010001, 0)
    struct.pack_into(">II", data, 0x20, 0x00040006, 0x80)
    struct.pack_into(">I", data, 0x80 + 0xC, title_id)
    return bytes(data)


def make_xex(path: Path, title_id: int = 0x4D5307E6) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(xex_bytes(title_id))
    return path


def package_bytes(name: str = "Halo 3", content_type: int = 0x00007000, title_id: int = 0x4D5307E6,
                  magic: bytes = b"LIVE") -> bytes:
    """An STFS package's header: its magic, content type, title ID and name (UTF-16, big-endian)."""
    data = bytearray(0xB000)
    data[0:4] = magic
    struct.pack_into(">I", data, 0x344, content_type)
    struct.pack_into(">I", data, 0x360, title_id)
    encoded = name.encode("utf-16-be")
    data[0x411:0x411 + len(encoded)] = encoded
    return bytes(data)


def make_package(folder: Path, name: str = "Halo 3", content_type: int = 0x00007000, title_id: int = 0x4D5307E6,
                 file: str = "A1B2C3D4E5F6") -> Path:
    """A package as the console keeps it: <title ID>/<content type>/<file>."""
    path = folder / f"{title_id:08X}" / f"{content_type:08X}" / file
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(package_bytes(name, content_type, title_id))
    return path


def put_in_steam(steam_dir: Path, games, others=()) -> Path:
    """The games as shortcuts in Steam, as versions of the app before 26-12-2026 made them, beside *others*. Returns
    Steam's shortcuts.vdf."""
    from bc250_core import play, steam
    from xenia_manager import ROOT
    program = play.launcher(ROOT)[0]
    items = [steam.shortcut_entry(f'"{program}"', f"[X360] {game.title}", "", "",
                                  f'--play --fullscreen=true "{game.file}"', ("X360",))
             for game in games]
    path = steam_dir / "userdata" / "1000" / "config" / "shortcuts.vdf"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(steam.write_vdf({"shortcuts": {str(n): item for n, item in enumerate([*others, *items])}}))
    return path


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication
    from bc250_core.theme import windows_font
    from bc250_core.widgets import set_theme
    from xenia_manager import style
    app = QApplication.instance() or QApplication([])
    set_theme(style.THEME)                              # the widgets draw in the black design, as create_app() sets it
    if (font := windows_font()) is not None:            # Windows' own font, which the offscreen platform lacks
        qfont = QFont(font[0])
        qfont.setPointSizeF(font[1])
        app.setFont(qfont)
    yield app


@pytest.fixture(autouse=True)
def settings_dir(tmp_path, monkeypatch):
    """The app keeps an .ini (AppInfo.settings_ini), so this also keeps the tests out of the Windows registry. The
    app's folders (Windows' %LOCALAPPDATA% and %APPDATA%; the XDG ones where the tests run elsewhere) are in the temp
    folder."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "data"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "config"))
    return tmp_path / "settings"


class Pads:
    """A controller reader for a window in the tests: the names it is given, never SDL."""

    def __init__(self, names=("Xbox Wireless Controller",)):
        self.names = None if names is None else list(names)
        self.closed = False

    def connected(self):
        return None if self.names is None else list(self.names)

    def close(self):
        self.closed = True


@pytest.fixture(autouse=True)
def notifications(monkeypatch):
    """No real desktop notification from a window in the tests: what each would say is kept here."""
    from xenia_manager.main_window import MainWindow
    sent: list[tuple] = []
    monkeypatch.setattr(MainWindow, "notify_desktop", staticmethod(lambda *args: sent.append(args) or True))
    return sent
