# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, bc250_core from the checkout and settings in a temp folder."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# The PyQt6 modules the app and its tests import later, imported before a widget exists: Python crashed when
# the garbage collector destroyed a leftover widget inside such an import (tools/tests/test_qt_imports.py).
for module in ("QtNetwork", "QtTest"):
    try:
        importlib.import_module(f"PyQt6.{module}")
    except ImportError:                 # not in this environment: the code that imports it says so
        pass
CORE = Path(__file__).resolve().parents[3] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))           # bc250_core from the checkout, as the installer bundles it


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(autouse=True)
def settings_dir(tmp_path):
    """The app keeps an .ini (AppInfo.settings_ini), so this also keeps the tests out of the Windows registry."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    return tmp_path / "settings"


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    """The runs folder, the Bazzite runs and the saved series in a temp folder, never the board's own."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "data"))
    return tmp_path / "data"


@pytest.fixture(autouse=True)
def gog(monkeypatch):
    """GOG's games as its installers list them in the registry: none, until a test fills the list."""
    from bc250_core import pc_games
    entries: list[dict[str, str]] = []
    monkeypatch.setattr(pc_games, "registered", lambda: entries)
    return entries


@pytest.fixture(autouse=True)
def ubisoft(monkeypatch):
    """No game of Ubisoft Connect, whatever this machine has."""
    from game_benchmark import games
    monkeypatch.setattr(games, "_ubisoft_folder", lambda _number: "")


@pytest.fixture(autouse=True)
def board_readers(monkeypatch):
    """The window's line with the board's values asks nothing of the machine the tests run on."""
    from bc250_core.full import window
    from bc250_core.sensors import Reading

    class Quiet:
        def read(self):
            return Reading()

        def close(self):
            pass
    monkeypatch.setattr(window.FullWindow, "open_sensors", lambda _window: Quiet())


@pytest.fixture(autouse=True)
def nothing_open(monkeypatch):
    """No test sees or closes a program of the machine it runs on."""
    from bc250_core.full import before
    monkeypatch.setattr(before, "open_programs", lambda: [])
    monkeypatch.setattr(before.flight, "runs", lambda: False)


@pytest.fixture
def steam(tmp_path, monkeypatch):
    """Steam's folder in a temp folder, where the tests install their games."""
    from game_benchmark import games, names
    folder = tmp_path / "Steam"
    monkeypatch.setattr(games, "windows_steam", lambda: folder)
    monkeypatch.setattr(names, "windows_steam", lambda: folder)
    return folder
