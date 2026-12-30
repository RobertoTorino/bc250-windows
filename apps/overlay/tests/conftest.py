# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication with Windows' fonts, bc250_core from the checkout, settings and the
suite's folders in a temp folder (so no test touches the user's settings or the Windows registry), and fake readers
in place of Windows' counters, AMD's driver and the drives."""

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
APP_ROOT = Path(__file__).resolve().parents[1]
CORE = Path(__file__).resolve().parents[3] / "core"
for folder in (CORE, APP_ROOT):                 # bc250_core from the checkout, as the installer bundles it
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication
    from bc250_core.theme import windows_font
    app = QApplication.instance() or QApplication(["win-system-overlay-test"])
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


class FakeCounters:
    """Windows' counters on a machine with an AMD GPU: the first read gives no rates yet, as PDH's."""

    def __init__(self):
        self.reads = 0

    def values(self):
        self.reads += 1
        found = {"cpu_base": {"_Total": 2800.0}, "cpu_performance": {"_Total": 107.15},
                 "gpu_dedicated": {"luid_0x0_0x1_phys_0": 900_000_000.0}}
        if self.reads > 1:
            found.update({"gpu_engine": {"pid_1_luid_0x0_0x1_phys_0_eng_0_engtype_3D": 45.5},
                          "net_down": {"Ethernet": 2_100_000.0}, "net_up": {"Ethernet": 80_000.0},
                          "disk_read": {"_Total": 150_000_000.0}, "disk_write": {"_Total": 0.0}})
        return found

    def close(self):
        pass


class FakeAmd:
    def __init__(self, values=(72, 91, 95)):
        self.answers = values

    def read(self):
        return self.answers

    def close(self):
        pass


class FakeDriver:
    """The board's GPU driver: nothing, as on a machine without it, or the values it is given."""

    def __init__(self, values=None):
        from bc250_core.sensors import DriverValues
        self.answers = values or DriverValues()

    def read(self):
        return self.answers

    def close(self):
        pass


@pytest.fixture
def machine():
    """A Sensors over the fakes: AMD's driver with its temperatures and power, 6 GB of VRAM, an NVMe at 40 °C."""
    from bc250_core.sensors import CpuLoad, Sensors
    times = iter([(9000, 1000)] + [(9000 + 150 * n, 1000 + 50 * n) for n in range(1, 1000)])
    return Sensors(FakeCounters(), FakeAmd(), CpuLoad(lambda: next(times)), ram=lambda: (4_700_000_000, 9_400_000_000),
                   kmt=lambda: None, vram=lambda: 6_000_000_000, nvme=lambda: [40], driver=FakeDriver())
