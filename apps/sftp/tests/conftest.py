# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, and the app's settings, profiles and log in a temp folder."""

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
if sys.platform == "win32" and os.environ.get("SystemRoot"):
    # The offscreen platform has no fonts of its own on Windows: it takes Windows' (and Windows' message font, qapp),
    # so the tests measure a window as Windows draws it.
    os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ["SystemRoot"]) / "Fonts"))
CORE = Path(__file__).resolve().parents[3] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))           # bc250_core from the checkout, as the installer bundles it
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))           # sftp_tools from the checkout


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication
    from bc250_core.theme import windows_font
    app = QApplication.instance() or QApplication([])
    if (font := windows_font()) is not None:            # Windows' own font, which the offscreen platform lacks
        qfont = QFont(font[0])
        qfont.setPointSizeF(font[1])
        app.setFont(qfont)
    yield app


@pytest.fixture(autouse=True)
def config_dirs(tmp_path, monkeypatch):
    """The suite's folders and QSettings in a temp folder, so tests never touch the user's profiles or the Windows
    registry, and the running settings start from the defaults."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "config"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "data"))
    from sftp_tools import settings
    monkeypatch.setattr(settings, "_store", None)
    monkeypatch.setattr(settings, "_current", settings.AppSettings())
    return tmp_path


@pytest.fixture(autouse=True)
def no_local_sshd(monkeypatch):
    """The Server Manager does not read this computer's sshd in tests (PowerShell, the service, the firewall)."""
    from sftp_tools import server_tab
    monkeypatch.setattr(server_tab, "supported", lambda: False)


@pytest.fixture(autouse=True)
def no_windows_left():
    """Every window a test opened is closed and deleted when the test ends, by Qt, in its own order. Left to
    Python's garbage collector, the windows of earlier tests were taken apart in the middle of a later test, in
    any order, and that crashed the run (a segmentation fault while collecting, 17-11-2026)."""
    yield
    from PyQt6 import sip
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is not None:
        for widget in QApplication.topLevelWidgets():
            if not sip.isdeleted(widget):
                widget.close()
                sip.delete(widget)
