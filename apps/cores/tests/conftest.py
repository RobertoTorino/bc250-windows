# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, bc250_core from the checkout, and the user's folders and settings in a
temp folder, so the tests never touch your results, your Desktop, your Startup folder or the Windows registry. The
start, the cores and the board's events come from fakes, and the test's files are written for the window and the gate
to read."""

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
APP = Path(__file__).resolve().parents[1]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

# The owner's boards: cores 0-2 and 4-6 are on at stock, the unlock adds 3 and 7.
BASE_CORES, NEW_CORES = "0 1 2 4 5 6", "3 7"
BOOT = "40"                                 # this start, as the registry's BootId would give it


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
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    return tmp_path / "settings"


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    """%LOCALAPPDATA%, %APPDATA% and %USERPROFILE% in the temp folder, with a Desktop for the report."""
    home = tmp_path / "home"
    (home / "Desktop").mkdir(parents=True)
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("LOCALAPPDATA", str(home / "AppData" / "Local"))
    monkeypatch.setenv("APPDATA", str(home / "AppData" / "Roaming"))
    return home


@pytest.fixture(autouse=True)
def board(monkeypatch):
    """This start's ID, no hardware error events, no busy system and no restart, whatever machine runs the tests."""
    from core_unlock import cpu
    monkeypatch.setattr(cpu, "boot_id", lambda: BOOT)
    monkeypatch.setattr(cpu, "whea_events", lambda since, run=None: [])
    monkeypatch.setattr(cpu, "busy_threads", lambda seconds=1.0: 0)
    monkeypatch.setattr(cpu, "cpu_temp", lambda run=None: 60)
    monkeypatch.setattr(cpu, "cpu_freq", lambda thread: 3200)
    monkeypatch.setattr(cpu, "keep_awake", lambda on: None)
    restarts = []
    monkeypatch.setattr(cpu, "restart", lambda run=None: restarts.append(1) or True)
    return restarts


def thread_cores(cores: list[int]) -> list[int]:
    """The core of each thread for these cores online, as CPUID gives it: 2 threads per core, in order."""
    return [c for c in sorted(cores) for _ in range(2)]


@pytest.fixture
def state(tmp_path):
    """Writes the test's state (config, runs.tsv, pending) into a folder for gate.check()."""
    folder = tmp_path / "state"
    folder.mkdir()

    def write(phase: str | None = "bisect", rounds: int = 2, runs: list[tuple] = (), pending: bool = False,
              time: int = 600) -> Path:
        if phase is not None:
            (folder / "config").write_text(f"PHASE={phase}\nBASE_CORES={BASE_CORES}\nNEW_CORES={NEW_CORES}\n"
                                           f"ROUNDS={rounds}\nTIME={time}\n")
        if runs:
            # The columns of the test's record(): time, start, round, item, threads, outcome, WHEA events,
            # verify errors, max temp, max MHz, note, load secs, load tool, a column kept empty.
            lines = []
            for r, item, outcome, *load in runs:          # an optional 4th value: the attempt's load seconds
                lines.append(f"2026-12-10 10:00:00\t39\t{r}\t{item}\t0-15\t{outcome}\t0\t0\t70\t3200\t-\t"
                             f"{load[0] if load else time}\tstress-ng\t-")
            (folder / "runs.tsv").write_text("\n".join(lines) + "\n")
        if pending:
            (folder / "pending").write_text("1 core3\n")
        return folder
    return write


def all_passed(rounds: int = 2) -> list[tuple]:
    """Every item of a finished test, PASS in every round."""
    items = ["control", "post-control", "core3", "core7", "combined"]
    return [(r, item, "PASS") for r in range(1, rounds + 1) for item in items]
