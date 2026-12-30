# SPDX-License-Identifier: GPL-3.0-or-later
"""bc250_core from the checkout, as run.ps1 puts it on the path, the app's package, and a folder of recordings."""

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
    The suite's folders on Windows (%LOCALAPPDATA% with the recordings, and %APPDATA% with the Start menu and its
    Startup folder) are there too, and a QSettings without a format is an .ini there, never the registry (workspace
    rule 37)."""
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
def no_tooltip_left():
    """The rounded tooltip lets go of the app after each test (create_app() is not called here)."""
    yield
    from bc250_core.widgets import RoundedToolTip
    RoundedToolTip.uninstall()


@pytest.fixture
def recordings(tmp_path):
    """A day of recordings: 00:40:00 to 00:52:59, a line per second; the CPU clock rises at 00:46, Windows starts
    again at 00:50. This machine has no CPU temperature, no chip power and no thermal zone."""
    from nexus_flight_recorder.recorder import COLUMNS
    out = tmp_path / "recordings"
    out.mkdir()
    lines = [",".join(COLUMNS)]
    for minute in range(40, 53):
        for second in range(60):
            late = minute >= 46
            values = {"time": f"00:{minute:02d}:{second:02d}",
                      "boot": "2026-11-27 00:50" if minute >= 50 else "2026-11-26 18:02",
                      "cpu_load": "100" if late else "5", "cpu_mhz": "4100" if late else "2400", "queue": "3",
                      "gpu_load": "40", "gpu_temp": "50", "ram_used": "16384", "ram_load": "25",
                      "commit_used": "18000", "pagefile": "0", "pages_in": "2", "vram_used": "128",
                      "shared_used": "330", "disk_busy": "1", "busiest": "game" if late else "code"}
            lines.append(",".join(values.get(c, "") for c in COLUMNS))
    (out / "2026-11-27.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "2026-11-26.csv").write_text(",".join(COLUMNS) + "\n", encoding="utf-8")
    return out
