# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, settings and the app's folders in a temp folder, PS Vita games made
here (a param.sfo written in the PlayStation's layout, in ux0/app as Vita3K installs them) and Vita3K's folder as
build 4464 leaves it: fixtures/config-4464.yml is the config.yml it wrote on its first start."""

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
CONFIG_4464 = Path(__file__).resolve().parent / "fixtures" / "config-4464.yml"


def make_sfo(fields: dict[str, str | int]) -> bytes:
    """A param.sfo: header, one 16-byte index entry per field, the key table, then the data table."""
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


def make_game(vita_fs: Path, title: str = "Game", title_id: str = "PCSB00001", version: str = "01.00",
              pictures: bool = False, eboot: bool = True, folder: str | None = None) -> Path:
    """A game as Vita3K installs it: ux0/app/<title ID> with eboot.bin and sce_sys/param.sfo (and, with *pictures*,
    icon0.png and pic0.png). Returns its folder."""
    game = vita_fs / "ux0" / "app" / (folder or title_id)
    (game / "sce_sys").mkdir(parents=True)
    if eboot:
        (game / "eboot.bin").write_bytes(b"SCE\0")
    (game / "sce_sys" / "param.sfo").write_bytes(make_sfo(
        {"APP_VER": version, "ATTRIBUTE": 0, "CATEGORY": "gd", "STITLE": title[:10], "TITLE": title,
         "TITLE_ID": title_id}))
    if pictures:
        from PyQt6.QtGui import QColor, QImage
        for name, size, colour in (("icon0.png", (128, 128), "#ff0000"), ("pic0.png", (960, 544), "#00ff00")):
            image = QImage(*size, QImage.Format.Format_ARGB32)
            image.fill(QColor(colour))
            image.save(str(game / "sce_sys" / name), "PNG")
    return game


def write_vita3k_files(config: Path, pref_path: str = "") -> Path:
    """Vita3K's folder with the config.yml build 4464 writes, its pref-path set to *pref_path*."""
    config.mkdir(parents=True, exist_ok=True)
    text = CONFIG_4464.read_text(encoding="utf-8")
    if pref_path:
        text = text.replace('pref-path: ""', f"pref-path: {pref_path}")
    (config / "config.yml").write_text(text, encoding="utf-8")
    return config


def install_firmware(vita_fs: Path, system: bool = True, fonts: bool = True, preinstalled: bool = False) -> None:
    """What Vita3K leaves of the firmware's files: vs0, sa0 and pd0 with something in them."""
    for folder, wanted, inside in (("vs0", system, "vsh/shell/shell.self"), ("sa0", fonts, "data/font/pvf/ltn0.pvf"),
                                   ("pd0", preinstalled, "app/NPXS10007/eboot.bin")):
        if wanted:
            path = vita_fs / folder / inside
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"\0")


def put_in_steam(steam_dir: Path, games, others=()) -> Path:
    """The games as shortcuts in Steam, as versions of the app before 26-12-2026 made them, beside *others*. Returns
    Steam's shortcuts.vdf."""
    from bc250_core import play, steam
    from vita3k_manager import ROOT
    program = play.launcher(ROOT)[0]
    items = [steam.shortcut_entry(f'"{program}"', f"[PS Vita] {game.title}", "", "",
                                  f"--play --frontend sdl -r {game.name}", ("PS Vita",))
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
    from vita3k_manager import style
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
    from vita3k_manager.main_window import MainWindow
    sent: list[tuple] = []
    monkeypatch.setattr(MainWindow, "notify_desktop", staticmethod(lambda *args: sent.append(args) or True))
    return sent
