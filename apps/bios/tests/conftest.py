# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, settings in a temp folder, a synthetic BIOS image (fake_bios.py), a
table made from it, and a fake board: the BIOS identity Windows reports and the UEFI variables its read gives."""

from __future__ import annotations

import hashlib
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
CORE = Path(__file__).resolve().parents[3] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))           # bc250_core from the checkout, as the installer bundles it
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fake_bios  # noqa: E402

AMD_SETUP = ("3A997502-647A-4C82-998E-52EF9486A247", "AmdSetup")


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(autouse=True)
def settings_dir(tmp_path, monkeypatch):
    """The app keeps an .ini (AppInfo.settings_ini), so this also keeps the tests out of the Windows registry."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "data"))
    return tmp_path / "settings"


@pytest.fixture
def image() -> bytes:
    return fake_bios.image()


@pytest.fixture
def dump_file(tmp_path, image) -> Path:
    path = tmp_path / "bios.bin"
    path.write_bytes(image)
    return path


@pytest.fixture
def stock(monkeypatch):
    """Makes the synthetic BIOS a known stock release, P9.99."""
    from bios_reader import bios
    sha = hashlib.sha256(fake_bios.form_package()).hexdigest()
    monkeypatch.setattr(bios, "STOCK", {"P9.99": {"date": "01/02/2023", "amdsetup_size": 16,
                                                  "formsets": {str(fake_bios.FORMSET).upper(): sha}}})


class Board:
    """A running board with BIOS P9.99 (no Setup variable readable, as on the BC-250). identity() is Windows'
    record of the BIOS, read() the administrator's read, which records what it was asked."""

    def __init__(self) -> None:
        from bios_reader.bios import Dmi
        self.dmi = Dmi("Vendor Inc.", "P9.99", "01/02/2023")
        self.values = {AMD_SETUP: bytes(16), ("8BE4DF61-93CA-11D2-AA0D-00E098032B8C", "Timeout"): b"\x05\0"}
        self.asked: list = []

    def identity(self):
        return self.dmi

    def read(self, keys, folder):
        self.asked = list(keys)
        return ({key: self.values[key] for key in self.asked if key in self.values},
                [key for key in self.asked if key not in self.values])


@pytest.fixture
def board() -> Board:
    return Board()


@pytest.fixture
def tables_dir(tmp_path, dump_file) -> Path:
    from bios_reader import bios
    folder = tmp_path / "tables"
    folder.mkdir()
    name, data = bios.build_table(dump_file)
    (folder / name).write_bytes(data)
    return folder
