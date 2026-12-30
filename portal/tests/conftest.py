# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: bc250_core from the checkout, an offscreen QApplication, and a sandboxed home folder."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# The PyQt6 modules the portal and its tests import later, imported before a widget exists: Python crashed when
# the garbage collector destroyed a leftover widget inside such an import (tools/tests/test_qt_imports.py).
for module in ("QtMultimedia", "QtMultimediaWidgets", "QtNetwork", "QtSvg", "QtTest"):
    try:
        importlib.import_module(f"PyQt6.{module}")
    except ImportError:                 # not in this environment: the code that imports it says so
        pass
# core reads the chosen theme when it is imported, before a fixture runs: not the one chosen on this machine
os.environ["APPDATA"] = str(Path(__file__).resolve().parent / "no-settings")

SUITE = Path(__file__).resolve().parents[2]      # the suite: the repository
# A manifest with apps for the tests of the window, the view and the updates. They need apps with keys and fields that
# the shipped manifest does not have.
SAMPLE = Path(__file__).resolve().parent / "fixtures" / "apps.toml"
sys.path.insert(0, str(SUITE / "core"))         # the release bundles core; in the checkout it is at the root


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(scope="session")
def sample_icons(tmp_path_factory):
    """The icons of SAMPLE's apps, as tools/sync_icons.py writes an app's: the 256 px icon of its category."""
    import shutil
    import tomllib
    folder = tmp_path_factory.mktemp("app-icons")
    for key, raw in tomllib.loads(SAMPLE.read_text(encoding="utf-8"))["apps"].items():
        category = raw["category"]
        shutil.copy(SUITE / "icons" / category / f"{category}-256.webp", folder / f"{key}.webp")
    return folder


@pytest.fixture(autouse=True)
def app_icons(sample_icons, monkeypatch):
    """The portal reads its app icons from sample_icons: images/apps has those of the suite's own apps only."""
    import bc250_portal
    from bc250_portal import bigpicture, main_window
    for module in (bc250_portal, bigpicture, main_window):
        monkeypatch.setattr(module, "APP_ICONS", sample_icons)


@pytest.fixture(autouse=True)
def same_folder_after():
    """The tests' process is back in its folder after every test: the portal's restart moves to the launcher's
    folder (os.chdir), which is in the test's temp folder here, and that folder goes when the test passed
    (./test.sh keeps no files of a test that passed), so the next test stood in a folder that was gone."""
    start = os.getcwd()
    yield
    os.chdir(start)


@pytest.fixture
def home(tmp_path, monkeypatch):
    """The home folder and Windows' folders inside tmp_path, so detect paths like %LOCALAPPDATA%\\x\\app\\X.exe
    resolve there."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))            # the home folder on Windows
    monkeypatch.setenv("LOCALAPPDATA", str(home / "AppData" / "Local"))         # in it, as on Windows
    monkeypatch.setenv("APPDATA", str(home / "AppData" / "Roaming"))
    return home


def install_program(key: str) -> Path:
    """SAMPLE's app *key* installed in the home fixture: its program where its detect path looks, as its installer
    leaves it."""
    import tomllib
    from bc250_core.platform import expand
    program = expand(tomllib.loads(SAMPLE.read_text(encoding="utf-8"))["apps"][key]["detect"][0])
    program.parent.mkdir(parents=True, exist_ok=True)
    program.write_bytes(b"")
    return program


@pytest.fixture
def settings_dir(tmp_path, qapp):
    """QSettings files in tmp_path."""
    from PyQt6.QtCore import QSettings
    for fmt in (QSettings.Format.NativeFormat, QSettings.Format.IniFormat):
        QSettings.setPath(fmt, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    return tmp_path / "settings"


@pytest.fixture(autouse=True)
def own_folders(tmp_path, monkeypatch):
    """No test writes in the machine's own folders (workspace rule 37). The suite's folders on Windows
    (%LOCALAPPDATA%, and %APPDATA% with the Start menu) are in tmp_path, and a QSettings without a format is an .ini
    there, never the registry. The music, the wallpaper and the theme of one test reached the next one before."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "settings"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    # Windows names the Pictures folder itself, whatever the environment says
    from bc250_portal import autostart, wallpaper
    monkeypatch.setattr(wallpaper, "pictures_home", lambda: tmp_path / "home" / "Pictures")
    monkeypatch.setattr(autostart, "startup_folder", lambda: tmp_path / "Startup")      # and the Startup folder
    before = QSettings.defaultFormat()
    if sys.platform == "win32":                     # Qt's own format is the registry there
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    yield
    QSettings.setDefaultFormat(before)


@pytest.fixture(autouse=True)
def desktop(tmp_path, monkeypatch):
    """The Desktop folder inside tmp_path for every test: the portal removes app icons from the Desktop."""
    import bc250_portal.desktop_icons as desktop_icons
    folder = tmp_path / "Desktop"
    folder.mkdir()
    monkeypatch.setattr(desktop_icons, "desktop_dir", lambda: folder)
    return folder


@pytest.fixture(autouse=True)
def no_dialog_waits(monkeypatch):
    """A question or a message nobody answers would hold the tests forever: it fails the test instead."""
    from bc250_core.full import popups
    monkeypatch.setattr(popups, "ask", lambda dialog: pytest.fail(f"nobody answers: {dialog.windowTitle()}"))


@pytest.fixture(autouse=True)
def no_touch_keyboard(monkeypatch):
    """R3's keyboard never reaches the machine's real touch keyboard: Windows' calls fail. A test that wants the
    keyboard gives it fakes."""
    from bc250_core import platform

    def refuse(*_args):
        raise OSError("the tests have no touch keyboard")
    monkeypatch.setattr(platform, "toggle_touch_keyboard", refuse)
    monkeypatch.setattr(platform, "start_touch_keyboard", refuse)


@pytest.fixture(autouse=True)
def no_machine_batteries(monkeypatch):
    """The header's batteries are never read from this machine's devices: none, unless a test gives its own."""
    from bc250_portal import batteries
    monkeypatch.setattr(batteries, "pnp_query", list)


@pytest.fixture(autouse=True)
def no_real_pointer(monkeypatch):
    """No test moves the machine's real pointer: Windows takes no input. A test that wants the pointer gives its own
    send_input."""
    from bc250_portal import pointer
    monkeypatch.setattr(pointer, "send_input", lambda _events: False)


class SilentPlayer:
    """Stands in for the music's player: it records what the portal asked and plays nothing."""

    def __init__(self):
        self.path = None
        self.playing = False
        self.calls: list[str] = []

    def set_track(self, path) -> None:
        self.path = path
        self.calls.append("track")

    def play(self) -> None:
        self.playing = True
        self.calls.append("play")

    def pause(self) -> None:
        self.playing = False
        self.calls.append("pause")

    def stop(self) -> None:
        self.playing = False
        self.calls.append("stop")


@pytest.fixture(autouse=True)
def silent_music(monkeypatch):
    """No test plays the portal's music on the machine the tests run on: a window's player is a SilentPlayer. A test
    of the player itself makes one from the class this returns."""
    from bc250_portal import music
    real = music.Player
    monkeypatch.setattr(music, "Player", SilentPlayer)
    return real


@pytest.fixture(autouse=True)
def no_machine_status(monkeypatch):
    """A window reads no status from this machine: no load and no temperature. test_status.py gives the reader
    readings of its own."""
    from bc250_portal import status
    monkeypatch.setattr(status.Status.__init__, "__defaults__", (lambda: None, dict, lambda: None, lambda: None))
