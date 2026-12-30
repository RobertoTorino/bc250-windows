# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, settings and the app's folders in a temp folder, and PS3 games made
here: a PARAM.SFO written in the PS3's layout, disc games (PS3_DISC.SFB and PS3_GAME) and installed games, and RPCS3's
own folder as the pinned build leaves it on Windows."""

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


def make_sfo(fields: dict[str, str | int]) -> bytes:
    """A PARAM.SFO: header, one 16-byte index entry per field, the key table, then the data table."""
    keys = b"".join(name.encode() + b"\0" for name in fields)
    keys += b"\0" * (-len(keys) % 4)
    index, data, key_at = b"", b"", 0
    for name, value in fields.items():
        if isinstance(value, int):
            raw, kind, room = struct.pack("<I", value), 0x0404, 4
        else:
            raw = value.encode() + b"\0"
            kind, room = 0x0204, len(raw) + (-len(raw) % 4)
        index += struct.pack("<HHIII", key_at, kind, len(raw), room, len(data))
        data += raw + b"\0" * (room - len(raw))
        key_at += len(name) + 1
    key_start = 20 + len(index)
    return b"\0PSF" + struct.pack("<4I", 0x101, key_start, key_start + len(keys), len(fields)) + index + keys + data


def _content(content: Path, title: str, title_id: str, version: str, category: str, pictures: bool,
             eboot: bool = True) -> Path:
    (content / "USRDIR").mkdir(parents=True)
    if eboot:
        (content / "USRDIR" / "EBOOT.BIN").write_bytes(b"SCE\0")
    (content / "PARAM.SFO").write_bytes(make_sfo(
        {"APP_VER": version, "ATTRIBUTE": 0, "CATEGORY": category, "TITLE": title, "TITLE_ID": title_id,
         "VERSION": "01.00"}))
    if pictures:
        from PyQt6.QtGui import QColor, QImage
        for name, size, colour in (("ICON0.PNG", (320, 176), "#ff0000"), ("PIC1.PNG", (1920, 1080), "#00ff00")):
            image = QImage(*size, QImage.Format.Format_ARGB32)
            image.fill(QColor(colour))
            image.save(str(content / name), "PNG")
    return content / "USRDIR" / "EBOOT.BIN"


def make_disc_game(folder: Path, title: str = "Game", title_id: str = "BLUS30001", version: str = "01.00",
                   sfb: bytes | None = b".SFB\0\0\0\x01", pictures: bool = False) -> Path:
    """A disc game copied from its disc: PS3_DISC.SFB (None: without it) and PS3_GAME. Returns EBOOT.BIN."""
    eboot = _content(folder / "PS3_GAME", title, title_id, version, "DG", pictures)
    if sfb is not None:
        (folder / "PS3_DISC.SFB").write_bytes(sfb + b"\0" * 32)
    return eboot


def make_hdd_game(folder: Path, title: str = "Game", title_id: str = "NPUB30001", version: str = "01.00",
                  category: str = "HG", pictures: bool = False, eboot: bool = True) -> Path:
    """A game installed from a package (or, with category "GD", an update). Returns EBOOT.BIN."""
    return _content(folder, title, title_id, version, category, pictures, eboot)


def write_rpcs3_files(home: Path, firmware: str | None = "release:04.9200:\nbuild:...\n",
                      games: dict[str, str] | None = None, vfs: str | None = None) -> Path:
    """RPCS3's folder as the pinned build leaves it on Windows: vfs.yml as it writes it and games.yml with the disc
    games it knows, both in its config folder, and the firmware's version.txt (None: no firmware installed)."""
    (home / "config").mkdir(parents=True, exist_ok=True)
    (home / "config" / "vfs.yml").write_text(vfs if vfs is not None else (
        '$(EmulatorDir): ""\n/dev_hdd0/: $(EmulatorDir)dev_hdd0/\n/dev_hdd1/: $(EmulatorDir)dev_hdd1/\n'
        "/dev_flash/: $(EmulatorDir)dev_flash/\n/dev_flash2/: $(EmulatorDir)dev_flash2/\n"
        "/dev_flash3/: $(EmulatorDir)dev_flash3/\n/dev_bdvd/: $(EmulatorDir)dev_bdvd/\n"
        '/games/: $(EmulatorDir)games/\n/app_home/: ""\n/dev_usb***/:\n  /dev_usb000:\n'
        "    Path: $(EmulatorDir)dev_usb000/\n"))
    (home / "config" / "games.yml").write_text("".join(f"{key}: {value}\n" for key, value in (games or {}).items()))
    if firmware is not None:
        version = home / "dev_flash" / "vsh" / "etc" / "version.txt"
        version.parent.mkdir(parents=True)
        version.write_text(firmware)
    (home / "dev_hdd0" / "game").mkdir(parents=True)
    return home


def put_in_steam(steam_dir: Path, games, others=()) -> Path:
    """The games as shortcuts in Steam, as versions of the app before 26-12-2026 made them, beside *others*. Returns
    Steam's shortcuts.vdf."""
    from bc250_core import play, steam
    from rpcs3_manager import ROOT
    program = play.launcher(ROOT)[0]
    items = [steam.shortcut_entry(f'"{program}"', f"[PS3] {game.title}", "", "",
                                  f'--play --no-gui --fullscreen "{game.eboot}"', ("PS3",))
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
    from rpcs3_manager import style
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
    app's folders (Windows' %LOCALAPPDATA% and %APPDATA%) are in the temp folder."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "data"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "config"))
    monkeypatch.delenv("RPCS3_CONFIG_DIR", raising=False)
    return tmp_path / "settings"


@pytest.fixture
def rpcs3_files(tmp_path):
    return write_rpcs3_files(tmp_path / "rpcs3")


class FakeRpcn:
    """An RPCN server on one end of a socket pair (no TLS: connect() stands in for the app's own): sends ServerInfo
    (*version*), then answers each request with *error* after a notification, and keeps what it got, the command
    and its texts. connect() is what rpcn.request() takes."""

    def __init__(self, error: int = 0, version: int = 34, first: int = 3):
        self.error, self.version, self.first = error, version, first
        self.requests: list[tuple[int, list[str]]] = []
        self.addresses: list[tuple[str, int]] = []

    def connect(self, address, timeout):
        import socket
        import threading
        self.addresses.append(address)
        mine, theirs = socket.socketpair()
        threading.Thread(target=self._serve, args=(mine,), daemon=True).start()
        return theirs

    def _serve(self, sock) -> None:
        header = struct.Struct("<BHIQ")
        with sock:
            sock.sendall(header.pack(self.first, 0, 19, 0) + struct.pack("<I", self.version))
            data = b""
            while len(data) < header.size:
                chunk = sock.recv(64)
                if not chunk:
                    return
                data += chunk
            kind, command, total, number = header.unpack(data[:header.size])
            while len(data) < total:
                data += sock.recv(total - len(data))
            self.requests.append((command, [t.decode() for t in data[header.size:total].split(b"\0")[:-1]]))
            sock.sendall(header.pack(2, 7, header.size + 1, 0) + b"\0")             # a notification first
            sock.sendall(header.pack(1, command, header.size + 1, number) + bytes([self.error]))
            sock.recv(64)                                                         # until the client closes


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
    from rpcs3_manager.main_window import MainWindow
    sent: list[tuple] = []
    monkeypatch.setattr(MainWindow, "notify_desktop", staticmethod(lambda *args: sent.append(args) or True))
    return sent
