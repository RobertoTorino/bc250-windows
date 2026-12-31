# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, bc250_core from the checkout and settings in a temp folder."""

from __future__ import annotations

import hashlib
import importlib
import json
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


STOCK, UNLOCKED = 24, 40
MASKS = "0x1f,0x1f,0x0f,0x1f"


def answer(mode: int | None, off: int = 0x4000) -> str:
    """What bc250kmd_cli.exe prints."""
    record = {"status": "absent" if mode is None else "ok", "value": mode}
    return json.dumps({"items": [{"path": "", "name": "CuModeLastApplied", "kind": "record", "record": record},
                                 {"path": "", "name": "CuDisableWgp", "kind": "setting", "effective": {"status": "ok", "value": off}}]})


@pytest.fixture
def results_file(tmp_path):
    """Makes a results file as BC-250 CU Unlock does."""
    def make(runs=(("SE1.SH0.WGP4", "ABORTED"), ("SE1.SH0.WGP4", "ERRORS"), ("SE1.SH0.WGP4", "FAULT"), ("SE0.SH0.WGP3", "PASS"),
                   ("SE0.SH1.WGP3", "PASS"), ("SE0.SH1.WGP3", "HANG")), together="PASS", **change):
        def line(item, masks, end):
            return f"2026-11-27 09:44:23\tboot\t1\t{item}\t{masks}\t{end}\t0\n"
        tests = (("control", "PASS"), *runs)
        files = {"bisect-runs.tsv": "".join(line(item, "0x07,0x07,0x07,0x0b", end) for item, end in tests),
                 "umr-config": f"BASE={MASKS}\nROUNDS=1\n", "umr-runs.tsv": line("control", MASKS, together)}
        body = {"board": "board-9", "files": files}
        body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        path = tmp_path / "bc250-cu-unlock-results-board-9.json"
        path.write_text(json.dumps({**body, **change}), encoding="utf-8")
        return path
    return make


@pytest.fixture(autouse=True)
def kept(tmp_path, monkeypatch):
    """The app's copy of the results file, in a temp folder."""
    from cu_unlock import results
    monkeypatch.setattr(results, "app_data", lambda app: tmp_path / "own" / app)
    return results.kept_file()
