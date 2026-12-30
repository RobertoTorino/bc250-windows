# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, settings and the app's folders in a temp folder, and PS5 game
folders made here (eboot.bin and sce_sys/param.json with the fields a game has)."""

from __future__ import annotations

import json
import importlib
import os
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


def make_game(folder: Path, title: str | None = None, title_id: str = "PPSA00001", version: str = "01.000.000",
              pictures: bool = False) -> Path:
    """A game folder with eboot.bin and, unless *title* is None, sce_sys/param.json. Returns eboot.bin."""
    (folder / "sce_sys").mkdir(parents=True)
    eboot = folder / "eboot.bin"
    eboot.write_bytes(b"\x7fELF")
    if title is not None:
        (folder / "sce_sys" / "param.json").write_text(json.dumps({
            "titleId": title_id, "contentVersion": version,
            "localizedParameters": {"defaultLanguage": "en-US", "en-US": {"titleName": title},
                                    "ja-JP": {"titleName": title + " (ja)"}}}))
    if pictures:
        from PyQt6.QtGui import QColor, QImage
        for name, size, colour in (("icon0.png", (512, 512), "#ff0000"), ("pic1.png", (1920, 1080), "#00ff00")):
            image = QImage(*size, QImage.Format.Format_ARGB32)
            image.fill(QColor(colour))
            image.save(str(folder / "sce_sys" / name))
    return eboot


def put_in_steam(steam_dir: Path, games, others=()) -> Path:
    """The games as shortcuts in Steam, as versions of the app before 26-12-2026 made them, beside *others*. Returns
    Steam's shortcuts.vdf."""
    from bc250_core import play, steam
    from kytyps5_manager import ROOT
    program = play.launcher(ROOT)[0]
    items = [steam.shortcut_entry(f'"{program}"', f"[PS5] {game.title}", "", "",
                                  f'--play --game "{game.folder}" --fullscreen', ("PS5",))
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
    from kytyps5_manager import style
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

    def __init__(self, names=("DualSense Wireless Controller",)):
        self.names = None if names is None else list(names)
        self.closed = False

    def connected(self):
        return None if self.names is None else list(self.names)

    def close(self):
        self.closed = True


@pytest.fixture(autouse=True)
def notifications(monkeypatch):
    """No real desktop notification from a window in the tests: what each would say is kept here."""
    from kytyps5_manager.main_window import MainWindow
    sent: list[tuple] = []
    monkeypatch.setattr(MainWindow, "notify_desktop", staticmethod(lambda *args: sent.append(args) or True))
    return sent
