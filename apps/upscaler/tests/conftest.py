# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication and a fake HelixSR 3.4.1 release and payload in a temporary folder.
HLX FSR 4's DLL is just marker bytes with its footer; nothing here needs a GPU, Steam or a real HelixSR release."""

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
    sys.path.append(str(CORE))              # bc250_core from the checkout, as the installer bundles it; last, so
                                            # tests is still this app's

FAKE_GAME_DLL = b"MZ-amd-original-dll"
# HLX FSR 4's DLL as the release has it: its name early in the file, the footer at its end
HLX = b"MZ" + b"\0" * 64 + b"HLX FSR 4 (4.1.2)" + b"\0" * 64 + b"HLXFSR4D" + b"\0" * 16
README_3 = "# HelixSR 3.4.1\n\nHelixSR runs DLSS and FSR 4 upscaling networks...\n"


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(autouse=True)
def settings_dir(tmp_path, monkeypatch):
    """The app keeps an .ini (QSettings IniFormat under the suite), so this also keeps the tests out of the Windows
    registry. The portal's notice files (bc250_core.upstream) go to tmp_path too."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "data"))
    return tmp_path / "settings"


def make_release(folder: Path, dll: bytes = HLX) -> Path:
    """An extracted HelixSR 3.4.1 release (what the user points the import at): HLX-FSR4/, the README, the license,
    HLX DLSS not built yet, the setup script and HelixSR Scaler's folder."""
    from upscaler import backend
    (folder / "HLX-FSR4").mkdir(parents=True)
    (folder / "HLX-FSR4" / backend.HLX_DLL).write_bytes(dll)
    (folder / "HLX-FSR4" / "HLX-FSR4-built.txt").write_text("HLX FSR 4 comes built")
    (folder / "README.md").write_text(README_3)
    (folder / "LICENSE").write_text("license")
    (folder / "helixsr-scaler" / "OptiScaler").mkdir(parents=True)
    (folder / "helixsr-scaler" / "OptiScaler" / backend.HLX_DLL).write_bytes(dll)
    (folder / "HelixSR").mkdir()
    (folder / "HelixSR" / "helixsr.dll").write_bytes(b"MZ helixsr")
    (folder / "helixsr-setup.ps1").write_text("# setup\n", encoding="utf-8")
    return folder


@pytest.fixture
def release(tmp_path: Path) -> Path:
    return make_release(tmp_path / "HelixSR-3.4.1")


@pytest.fixture
def payload(tmp_path: Path) -> Path:
    """A complete, imported payload."""
    from upscaler import backend
    folder = tmp_path / "payload"
    backend.import_payload(make_release(tmp_path / "imported" / "HelixSR-3.4.1"), folder)
    return folder


@pytest.fixture
def game(tmp_path: Path) -> Path:
    """A game folder with the FSR DLL in a nested Win64 folder, like Unreal games have."""
    from upscaler import backend
    root = tmp_path / "steamapps" / "common" / "SomeGame"
    win64 = root / "Engine" / "Plugins" / "FSR3" / "ThirdParty" / "Win64"
    win64.mkdir(parents=True)
    (win64 / backend.UPSCALER_DLL).write_bytes(FAKE_GAME_DLL)
    (root / "SomeGame.exe").write_bytes(b"MZ")
    return root
