# SPDX-License-Identifier: GPL-3.0-or-later
"""bc250_core from the checkout, as run.ps1 puts it on the path, and the app's package."""

from __future__ import annotations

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
APP = Path(__file__).resolve().parents[1]
CORE = APP.parents[1] / "core"
for path in (CORE, APP):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@pytest.fixture(scope="session", autouse=True)
def qapp():
    """The application with Nexus's theme, as create_app() sets it for this app."""
    from bc250_core import widgets
    from bc250_core.nexus import NEXUS
    from PyQt6.QtWidgets import QApplication
    widgets.set_theme(NEXUS)
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def settings_in_a_temp_folder(tmp_path, monkeypatch):
    """The .ini settings in a temp folder: no test reads the user's own.
    The suite's folders on Windows (%LOCALAPPDATA%, and %APPDATA% with the Start menu) are there too, and a
    QSettings without a format is an .ini there, never the registry (workspace rule 37)."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "config"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    before = QSettings.defaultFormat()
    if sys.platform == "win32":                     # Qt's own format is the registry there
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    yield
    QSettings.setDefaultFormat(before)


@pytest.fixture(autouse=True)
def nothing_real_goes(monkeypatch):
    """No test empties the real Recycle Bin or measures it: the Shell's calls answer an empty bin. A PIP_CACHE_DIR of
    the machine that runs the tests does not count."""
    from nexus_garbage_remover import garbage
    monkeypatch.delenv("PIP_CACHE_DIR", raising=False)
    monkeypatch.setattr(garbage, "recycle_bin", lambda: (0, 0))
    monkeypatch.setattr(garbage, "empty_recycle_bin", lambda: 0)


@pytest.fixture(autouse=True)
def no_tooltip_left():
    """The rounded tooltip lets go of the app after each test (create_app() is not called here)."""
    yield
    from bc250_core.widgets import RoundedToolTip
    RoundedToolTip.uninstall()
