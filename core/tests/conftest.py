# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, settings in a temporary folder and a test AppInfo."""

from __future__ import annotations

import gc
import importlib
import os
import sys
import uuid
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# The PyQt6 modules the code and its tests import later, imported before a widget exists: Python crashed when
# the garbage collector destroyed a leftover widget inside such an import (tools/tests/test_qt_imports.py).
for module in ("QtNetwork", "QtSvg", "QtTest"):
    try:
        importlib.import_module(f"PyQt6.{module}")
    except ImportError:                 # not in this environment: the code that imports it says so
        pass

SUITE = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app
    # create_app() installs the tooltip filter on this app, and no aboutToQuit takes it off without an event loop:
    # left on, it saw the events of the widgets pytest's final garbage collection destroyed, and crashed it now and
    # then (CI, 06-11-2026). Off before that collection, and the leftover widgets collected while the app is whole.
    from bc250_core.widgets import RoundedToolTip, WheelGuard
    RoundedToolTip.uninstall()
    WheelGuard.uninstall()
    gc.collect()


@pytest.fixture
def desktop():
    """For a test with a real window or the real screens: skipped where Windows shows none, as in an SSH session."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    class Flags(ctypes.Structure):                      # USEROBJECTFLAGS
        _fields_ = [("inherit", wintypes.BOOL), ("reserved", wintypes.BOOL), ("flags", wintypes.DWORD)]
    user32 = ctypes.WinDLL("user32")
    user32.GetProcessWindowStation.restype = wintypes.HANDLE
    user32.GetUserObjectInformationW.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                                 ctypes.c_void_p]
    found = Flags()
    told = user32.GetUserObjectInformationW(user32.GetProcessWindowStation(), 1, ctypes.byref(found),    # UOI_FLAGS
                                            ctypes.sizeof(found), None)
    if told and not found.flags & 1:                    # WSF_VISIBLE
        pytest.skip("this session has no desktop")


@pytest.fixture
def settings_dir(tmp_path, qapp, monkeypatch):
    """Point QSettings files at tmp_path for the duration of a test."""
    from PyQt6.QtCore import QSettings
    for fmt in (QSettings.Format.NativeFormat, QSettings.Format.IniFormat):
        QSettings.setPath(fmt, QSettings.Scope.UserScope, str(tmp_path))
    yield tmp_path


@pytest.fixture(autouse=True)
def own_folders(tmp_path, monkeypatch):
    """No test writes in the machine's own folders (workspace rule 37). The suite's folders on Windows
    (%LOCALAPPDATA%, and %APPDATA% with the Start menu) are in tmp_path, and a QSettings without a format is an .ini
    there, never the registry. settings_dir points the .ini files at tmp_path itself."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    before = QSettings.defaultFormat()
    if sys.platform == "win32":                     # Qt's own format is the registry there
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    yield
    QSettings.setDefaultFormat(before)


@pytest.fixture
def info(tmp_path):
    """A test AppInfo with a unique id, so no test sees another's settings. It keeps an .ini, as every app of the
    suite does: QSettings(org, app) is the registry on Windows whatever the default format."""
    from bc250_core.appinfo import AppInfo
    return AppInfo(app_id=f"bc250-test-app-{uuid.uuid4().hex[:8]}", name="BC-250 Test App", version="1.2.3",
                   tag_prefix="test-app-v", settings_ini=True)
