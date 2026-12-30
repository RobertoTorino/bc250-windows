# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication with Windows' fonts, settings and the suite's folders in a temp folder (so
no test touches the user's settings or the Windows registry) and no Steam."""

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
if sys.platform == "win32" and os.environ.get("SystemRoot"):
    # The offscreen platform has no fonts of its own on Windows: it takes Windows' (and Windows' message font, qapp),
    # so the tests measure a window as Windows draws it.
    os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ["SystemRoot"]) / "Fonts"))
APP_ROOT = Path(__file__).resolve().parents[1]
CORE = Path(__file__).resolve().parents[3] / "core"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
for folder in (CORE, APP_ROOT):                 # bc250_core from the checkout, as the installer bundles it
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication
    from bc250_core.theme import windows_font
    app = QApplication.instance() or QApplication(["win-datstation-test"])
    if (font := windows_font()) is not None:            # Windows' own font, which the offscreen platform lacks
        qfont = QFont(font[0])
        qfont.setPointSizeF(font[1])
        app.setFont(qfont)
    yield app


@pytest.fixture(autouse=True)
def settings_dir(tmp_path, monkeypatch):
    """The app keeps an .ini, so this keeps the tests out of the user's settings (and the Windows registry)."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "config"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "data"))
    return tmp_path / "settings"


@pytest.fixture(autouse=True)
def no_real_steam(tmp_path, monkeypatch):
    """Keeps every test away from a Steam on the machine: Steam's folder is a temp folder without users, so
    find_steam() finds none, no Steam runs, and with_steam_closed() starts no Steam command. Its defaults were bound
    when core was imported, so patching steam.steam_running alone does not reach them."""
    import time

    from bc250_core import steam

    def no_command(command):
        pytest.fail(f"a test started a Steam command: {command}")

    monkeypatch.setattr(steam, "windows_steam", lambda: tmp_path / "no-steam")
    monkeypatch.setattr(steam, "steam_running", lambda take=None: False)
    monkeypatch.setattr(steam.with_steam_closed, "__defaults__",
                        (no_command, lambda: False, steam.SHUTDOWN_TIMEOUT, time.sleep))

