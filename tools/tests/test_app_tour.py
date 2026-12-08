# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/app_tour.py, an app's video tour on Windows: which app and program it records, where the video goes, and
what keeps the app in its temporary home. Its settings are .ini files there, never the registry, and nothing it
starts runs as an administrator."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app_tour  # noqa: E402
import tour_frames  # noqa: E402

SUITE = Path(__file__).resolve().parents[2]


def test_an_app_is_found_by_its_key_or_its_folder():
    """apps.toml lists the released apps; an app it does not list yet is found by its folder under apps/."""
    for key in ("shadps4", "xenia"):
        folder, found, _entry = app_tour.find_app(key)
        assert folder == SUITE / "apps" / key and found == key
    with pytest.raises(SystemExit, match="No app 'nothing'"):
        app_tour.find_app("nothing")


def test_the_program_is_the_apps_one_package_or_the_one_asked_for(tmp_path):
    (tmp_path / "one_tool").mkdir()
    (tmp_path / "one_tool" / "__main__.py").touch()
    assert app_tour.find_package(tmp_path, None) == "one_tool"
    (tmp_path / "two_tool").mkdir()
    (tmp_path / "two_tool" / "__main__.py").touch()
    with pytest.raises(SystemExit, match="say which with --package"):
        app_tour.find_package(tmp_path, None)
    assert app_tour.find_package(tmp_path, "two_tool") == "two_tool"
    with pytest.raises(SystemExit, match="No package 'three'"):
        app_tour.find_package(tmp_path, "three")
    assert app_tour.find_package(SUITE / "apps" / "xenia", None) == "xenia_manager"


def test_the_video_is_named_after_the_app_in_the_videos_folder(tmp_path, monkeypatch):
    """The folder is the one Windows knows (tour_frames.videos_folder()), never one written in code."""
    monkeypatch.setattr(tour_frames, "videos_folder", lambda: tmp_path / "Videos")
    folder = SUITE / "apps" / "xenia"
    version = (folder / "VERSION").read_text(encoding="utf-8").strip()
    prefix = (SUITE / "TAG_PREFIX").read_text(encoding="utf-8").strip()

    assert app_tour.default_out(folder, "xenia", "xenia_manager", False, "1080p") == \
        tmp_path / "Videos" / f"{prefix}xenia-tour-v{version}.mp4"
    assert app_tour.default_out(folder, "xenia", "xenia_manager", True, "2160p") == \
        tmp_path / "Videos" / f"{prefix}xenia-xenia_manager-tour-v{version}-2160p.mp4"


def test_a_request_for_an_administrator_is_recognized():
    assert app_tour.asks_administrator(["powershell", "-Command", "Start-Process x.exe -Verb RunAs"])
    assert app_tour.asks_administrator("runas /user:Administrator cmd")
    assert app_tour.asks_administrator([Path("System32") / "runas.exe", "/user:x", "y"])
    assert not app_tour.asks_administrator(["powershell", "-Command", "Get-Process"])
    assert not app_tour.asks_administrator([Path("runner.exe"), "--runasync"])


def test_the_tour_refuses_what_asks_for_an_administrator(monkeypatch, capsys):
    monkeypatch.setattr(subprocess.Popen, "__init__", subprocess.Popen.__init__)
    if hasattr(os, "startfile"):
        monkeypatch.setattr(os, "startfile", os.startfile)
    app_tour.refuse_administrator()

    with pytest.raises(PermissionError):
        subprocess.Popen(["powershell", "-Command", "Start-Process cmd -Verb RunAs"])
    assert "Refused in the tour" in capsys.readouterr().err
    if hasattr(os, "startfile"):
        with pytest.raises(PermissionError):
            os.startfile("cmd.exe", "runas")
    done = subprocess.run([sys.executable, "-c", "print('ran')"], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "ran"                         # what asks for nothing runs as always


def test_every_settings_file_is_an_ini_in_the_home(tmp_path, monkeypatch):
    """Also a QSettings in Qt's native format, which is the registry on Windows (workspace rule 37)."""
    from PyQt6 import QtCore
    real = QtCore.QSettings
    monkeypatch.setattr(QtCore, "QSettings", real)
    before = real.defaultFormat()
    try:
        app_tour.settings_in(tmp_path)
        settings = [QtCore.QSettings("tour-org", "tour-app"),
                    QtCore.QSettings(real.Format.NativeFormat, real.Scope.UserScope, "tour-org", "native"),
                    QtCore.QSettings()]
        for each in settings:
            each.setValue("key", 1)
            each.sync()
            assert each.format() == real.Format.IniFormat
            assert Path(each.fileName()).is_relative_to(tmp_path), each.fileName()
        file = QtCore.QSettings(str(tmp_path / "own.ini"), real.Format.IniFormat)
        assert Path(file.fileName()) == tmp_path / "own.ini"                # a file named by the app stays its own
    finally:
        real.setDefaultFormat(before)
        real.setPath(real.Format.IniFormat, real.Scope.UserScope, str(tmp_path / "unused"))


def test_a_tooltip_becomes_one_short_caption(qapp_tools):
    assert app_tour.plain("<b>Install</b> Xenia. It downloads the build.") == "Install Xenia. It downloads the build."
    long = "Start the game. " + "This sentence goes on and on about what happens next. " * 4
    assert app_tour.plain(long) == "Start the game. This sentence goes on and on about what happens next."


def test_the_chapter_is_the_apps_page_in_the_wiki():
    assert app_tour.chapter_of("xenia", "Win Xenia Manager") == "apps/xenia/"
    assert app_tour.chapter_of("nothing", "No such app") == ""


@pytest.fixture
def qapp_tools():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])
