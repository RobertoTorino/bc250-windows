# SPDX-License-Identifier: GPL-3.0-or-later
"""The window on folders made in a temp folder: each page and its buttons, the states before and after installing, the
system modules, the game folders, installing through the worker, the old shortcuts taken out of
Steam with a fake "close Steam", the packages, shadNet, the logs, and the window out of a game's way."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import time
import zipfile
from pathlib import Path

import pytest

from conftest import Pads, make_game, put_in_steam

from bc250_core import play, processes, steam
from bc250_core.platform import private
from bc250_core.ps4_games import Game
from shadps4_manager import APP_NAME, __version__, emulator, library, shortcuts, style, userdata
from shadps4_manager.main_window import (GAMES, LOGS, NOT_INSTALLED, PACKAGES, RUNNING, SHADPS4, WARN,
                                         MainWindow, build_name)


@pytest.fixture
def folders(tmp_path):
    games = tmp_path / "Games" / "PS4"                                         # the app's own folder
    make_game(games / "one", "One", "CUSA00001")
    make_game(games / "two", "Two", "CUSA00002")
    shad = tmp_path / "shadPS4"
    shad.mkdir()
    (shad / "config.json").write_text(json.dumps({"General": {"install_dirs": [{"enabled": True,
                                                                                 "path": str(tmp_path / "old")}]}}))
    config = tmp_path / "Steam" / "userdata" / "1000" / "config"
    config.mkdir(parents=True)
    log = tmp_path / "local" / "bc250-windows-suite" / "win-shadps4" / "win-shadps4.log"
    log.parent.mkdir(parents=True)
    return {"home": tmp_path / "emulator", "shad_home": shad, "steam_dir": tmp_path / "Steam",
            "log_path": log, "user_home": tmp_path, "drives": lambda: []}


def _install(home: Path) -> None:
    (home / emulator.VERSION).mkdir(parents=True)
    (home / emulator.VERSION / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")


def _wait(window, qapp) -> None:
    deadline = time.monotonic() + 10
    while window.worker.running and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def _log(window) -> str:
    return window.log_path.read_text() if window.log_path.exists() else ""


def _cell(window, row: int, column: int) -> str:
    return window.table.item(row, column).text()


def _window(folders, **kwargs) -> MainWindow:
    closed = kwargs.pop("closed", [])
    kwargs.setdefault("newer_release", lambda: None)                         # never GitHub in a test
    kwargs.setdefault("newest", emulator.tested)                              # Install's build: the made-with one
    kwargs.setdefault("shad_running", lambda: False)
    kwargs.setdefault("pads", Pads([]))                                       # no controller
    kwargs.setdefault("runtime_missing", lambda: [])
    kwargs.setdefault("start_folder", lambda: folders["shad_home"].parent)
    kwargs.setdefault("ask", lambda dialog: dialog.exec())
    kwargs.setdefault("confirm", lambda *words: True)                          # yes to every question
    return MainWindow(**folders, steam_closed=lambda change: (closed.append(1), change())[0] and False,
                      steam_running=kwargs.pop("steam_running", lambda: False), **kwargs)


def test_before_installing(qapp, folders):
    """The first step is on the page that opens: Install; the rest waits for shadPS4."""
    window = _window(folders)
    assert [page.name for page in window.pages] == ["Games", "Packages", "Saves", "shadPS4", "Logs"]
    assert window.page == SHADPS4
    assert window.version_box.value == "None" and window.version_box.color == WARN
    on = [b.text() for b in (window.install_button, window.versions_button, window.settings_button,
                             window.remove_button, window.account_button) if b.isEnabled()]
    assert on == ["Install"] and window.clean_button.isHidden()
    assert "Install downloads the newest nightly" in window.text.toPlainText()
    assert window.table.rowCount() == 2                                         # the folders are read all the same
    assert not window.start_button.isEnabled() and window.start_button.toolTip() == NOT_INSTALLED
    window.close()


def test_the_pages_and_their_buttons(qapp, folders):
    _install(folders["home"])
    window = _window(folders)
    window.resize(1920, 1080)
    window.show()
    assert window.page == GAMES
    row = (window.start_button, window.screen_button, window.exit_button, window.delete_button)
    assert [b.text() for b in row] == ["Start", "Borderless", "Exit shadPS4", "Delete"]
    assert "steam" not in window.pages[GAMES].hint.lower() + window.text.toPlainText().lower()
    assert [b.text() for b in (window.unpack_button, window.unpack_all_button, window.package_button,
                               window.delete_package_button)] == ["Unpack", "Unpack all", "Another package", "Delete"]
    assert window.version_box.value == build_name(emulator.VERSION)
    info = window.pages[0].symbols[2]
    assert APP_NAME in info.text_ and __version__ in info.text_ and "Alt+F8" in info.text_
    assert emulator.RELEASE_PAGE in info.text_ and "in the wiki</a>" in info.text_
    menu = window.open_folders(window.pages[0].symbols[1])
    assert [a.text() for a in menu.actions()] == ["Games", "System modules", "shadPS4's own folder", "Logs"]
    menu.close()
    window.close()


def test_a_build_is_named_short():
    assert build_name("2026-12-17-620a7e1") == "17-12-26" and build_name("0.20.1") == "0.20.1"
    assert build_name("custom-mine") == "Custom" and build_name("a word") == "Other"


def test_installed_with_games(qapp, folders):
    _install(folders["home"])
    window = _window(folders)
    assert window.version_box.toolTip() == f"shadPS4 {emulator.VERSION} is in use."
    assert window.modules_box.value == "None" and window.modules_box.color == WARN
    assert private(folders["shad_home"] / "sys_modules") in window.modules_box.toolTip()
    assert [window.table.horizontalHeaderItem(c).text() for c in range(window.table.columnCount())] == [
        "Game", "ID", "Version", "Play time", "Screen"]
    assert [_cell(window, r, 0) for r in range(2)] == ["One", "Two"]
    assert _cell(window, 0, 1) == "CUSA00001" and _cell(window, 0, 3) == "—"
    assert private(folders["shad_home"].parent / "Games" / "PS4" / "one") in window.table.item(0, 0).toolTip()
    assert not window.install_button.isEnabled() and window.remove_button.isEnabled()
    modules = folders["shad_home"] / "sys_modules"
    modules.mkdir()
    for name in userdata.NEEDED[:3]:
        (modules / name).touch()
    window.refresh()
    assert window.modules_box.value == f"3 of {len(userdata.NEEDED)}" and window.modules_box.color == WARN
    assert "Missing system modules: " + userdata.NEEDED[3] in window.text.toPlainText()
    for name in userdata.NEEDED:
        (modules / name).touch()
    window.refresh()
    assert window.modules_box.color is None and "Missing" not in window.text.toPlainText()
    window.close()


def test_system_modules_are_taken_from_the_apps_folder(qapp, folders, tmp_path, monkeypatch):
    """The .sprx files put in Games/PS4/Modules are copied into shadPS4's module folder when the window opens and on
    Refresh, only what is new or changed (owner, 03-11-2026); the state follows at once."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))                          # the home folder on Windows
    _install(folders["home"])
    dump = library.modules_home(tmp_path)
    dump.mkdir(parents=True)
    for name in (*userdata.NEEDED[:2], "libSceNgs2.sprx"):
        (dump / name).write_bytes(b"module")
    (dump / "notes.txt").write_text("")
    window = _window(folders)
    shown = private(dump)                                                       # ~/Games/PS4/Modules
    assert window.said == f"3 system module(s) taken from {shown} into shadPS4's module folder."
    target = folders["shad_home"] / "sys_modules"
    assert sorted(p.name for p in target.iterdir()) == sorted((*userdata.NEEDED[:2], "libSceNgs2.sprx"))
    assert window.modules_box.value == "2 of 25" and shown in window.text.toPlainText()
    window.say("")
    window.refresh()
    assert window.said == ""                                          # unchanged: nothing copied again
    (dump / userdata.NEEDED[2]).write_bytes(b"module")
    window.refresh()
    assert window.said.startswith("1 system module(s) taken from")
    assert window.modules_box.value == "3 of 25"
    window.close()


def test_install_runs_off_the_window(qapp, folders, monkeypatch):
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as packed:
        packed.writestr(emulator.MEMBER, "#!/bin/sh\n")
    monkeypatch.setattr(emulator, "SHA256", hashlib.sha256(payload.getvalue()).hexdigest())
    window = _window(folders, fetch=lambda url, dest, progress=None: dest.write_bytes(payload.getvalue()))
    window.on_install()
    assert not window.install_button.isEnabled() and not window.refresh_symbols[0].isEnabled()    # busy
    assert window.message.text() == "Downloading shadPS4's newest nightly…"
    window.open_page(GAMES)
    assert window.message.text() == "Downloading shadPS4's newest nightly…"      # on every page
    _wait(window, qapp)
    assert window.said == f"shadPS4 {emulator.VERSION}, the newest nightly, is installed."
    assert window.version == emulator.VERSION and window.version_box.color is None
    assert window.refresh_symbols[0].isEnabled()
    window.close()


def test_an_unexpected_error_frees_the_window(qapp, folders, monkeypatch):
    """A job that raises what it does not catch: the window says so and is free again; the app's log has it."""
    def broken(*args, **kwargs):
        raise RuntimeError("no network")
    monkeypatch.setattr(emulator, "install", broken)
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the app's log takes it: not in a test
    window = _window(folders)
    window.on_install()
    _wait(window, qapp)
    assert window.said == "It stopped on an error: no network. The app's log has the details."
    assert window.install_button.isEnabled() and not window.worker.running
    window.close()


def test_another_version_installed_than_the_app_brings(qapp, folders):
    """Install is on when GitHub's newest nightly is another build (owner, 28-11-2026: the nightly builds)."""
    (folders["home"] / "2026-10-15-b2d7ec7").mkdir(parents=True)
    (folders["home"] / "2026-10-15-b2d7ec7" / emulator.MEMBER).write_text("")
    (folders["home"] / "current").write_text("2026-10-15-b2d7ec7\n")
    window = _window(folders)
    assert window.version_box.value == "15-10-26" and "2026-10-15-b2d7ec7" in window.version_box.toolTip()
    assert window.newest_box.value == "—" and not window.install_button.isEnabled()     # GitHub not asked
    window.close()


def test_the_apps_own_game_folders(qapp, folders, tmp_path, monkeypatch):
    """The games are put in Games/PS4 in the home folder, made with its Modules folder when the app opens, and in
    Games/PS4 on a removable drive that has one (owner, 03-11-2026: fixed folders, no folder choosing); shadPS4's
    own game folders (config.json) are made the same, so its own window lists the games too, not while it runs."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))                          # the home folder on Windows
    _install(folders["home"])
    make_game(tmp_path / "sd" / "Games" / "PS4" / "three", "Three", "CUSA00003")
    (tmp_path / "stick").mkdir()                                                # a drive without the folder
    config_path = folders["shad_home"] / "config.json"
    config = json.loads(config_path.read_text())
    config["GPU"] = {"present_mode": "Fifo"}
    config_path.write_text(json.dumps(config, indent=2))
    running = [True]
    window = _window({**folders, "drives": lambda: [tmp_path / "sd", tmp_path / "stick", tmp_path / "gone"]},
                     shad_running=lambda: running[0])
    assert window.folders == [tmp_path / "Games" / "PS4", tmp_path / "sd" / "Games" / "PS4"]
    assert (tmp_path / "Games" / "PS4" / "Modules").is_dir()                   # made for the modules
    assert [_cell(window, r, 0) for r in range(3)] == ["One", "Three", "Two"]
    assert userdata.game_folders(json.loads(config_path.read_text())) == [tmp_path / "old"]   # shadPS4 runs: kept
    running[0] = False
    window.refresh()
    saved = json.loads(config_path.read_text())
    assert userdata.game_folders(saved) == window.folders and saved["GPU"] == {"present_mode": "Fifo"}
    games, sd = private(tmp_path / "Games" / "PS4"), private(tmp_path / "sd" / "Games" / "PS4")
    assert f"3 games in {games}, {sd}." in window.text.toPlainText()
    menu = window.open_folders(window.pages[0].symbols[1])
    assert len(menu.actions()) == 5                                             # the drive's folder too
    menu.close()
    window.close()


def test_the_screen_setting_of_each_game(qapp, folders):
    """How a game fills the screen (owner, 29-11-2026: full-screen mode): what its own settings in shadPS4 hold, else
    config.json's mode; a choice is written into the game's own settings, never while shadPS4 runs."""
    _install(folders["home"])
    running = [False]
    window = _window(folders, shad_running=lambda: running[0])
    window.table.selectRow(0)
    assert _cell(window, 0, 4) == "Borderless" == window.screen_button.text()
    menu = window.open_screens()
    assert [(a.text(), a.isChecked()) for a in menu.actions()] == [("Full screen", False), ("Borderless", True),
                                                                   ("Window", False)]
    menu.actions()[2].trigger()
    menu.close()
    path = folders["shad_home"] / "custom_configs" / f"{window.games[0].config_id}.json"
    assert json.loads(path.read_text()) == {"GPU": {"full_screen": False}}
    assert window.said == f"{window.games[0].title}: Window."
    assert _cell(window, 0, 4) == "Window" == window.screen_button.text()
    running[0] = True
    window.look()
    assert not window.screen_button.isEnabled()
    window.set_screen(window.games[0], userdata.FULL)
    assert window.said == RUNNING and json.loads(path.read_text()) == {"GPU": {"full_screen": False}}
    window.close()


def test_the_play_time_of_each_game(qapp, folders):
    """As shadPS4 counts it in play_time.txt (H:MM:SS and the last start per ID), and all games together."""
    _install(folders["home"])
    window = _window(folders)
    assert _cell(window, 1, 3) == "—" and "Played in all" not in window.hint
    last = time.mktime((2026, 10, 24, 20, 15, 0, 0, 0, -1))
    (folders["shad_home"] / userdata.PLAY_TIME).write_text(
        f"CUSA00002 0:24:42 {last:.0f}\nCUSA99999 0:40:00\nCUSA00000 0:00:00 1\nbad line\n")
    window.refresh()
    assert _cell(window, 1, 3) == "24 min 42 s"
    assert "Last played 24-10-2026 20:15" in window.table.item(1, 0).toolTip()
    assert "Played in all: 1 h 4 min." in window.hint
    window.close()


def test_the_line_says_when_no_controller_is_there(qapp, folders):
    """Looked at every few seconds, only while the window has the focus (owner, 24-10-2026: a controller switched off by
    its idle timer left a game without one)."""
    _install(folders["home"])
    pads = Pads([])
    window = _window(folders, pads=pads)
    window.active = True
    assert "No controller is connected." in window.hint
    pads.names = ["DualSense Wireless Controller"]
    window.look()
    assert "controller" not in window.hint
    pads.names = None                                                           # SDL could not be read
    window.look()
    assert "The controllers could not be read." in window.hint
    pads.names, window.active = [], False                                       # another window has the focus
    window.look()
    assert window.controllers is None
    window.close()
    assert pads.closed


def test_the_missing_runtime_is_said_once(qapp, folders):
    """shadPS4's Windows build needs the Visual C++ runtime: the window names the files missing, once."""
    _install(folders["home"])
    window = _window(folders, runtime_missing=lambda: ["msvcp140.dll"])
    assert "msvcp140.dll is missing from Windows" in window.said
    assert emulator.RUNTIME_PAGE in window.said and "msvcp140.dll" in window.text.toPlainText()
    window.say("something else")
    window.refresh()
    assert window.said == "something else"
    window.close()


def test_the_quit_hotkeys_are_set_up_and_logged(qapp, folders):
    window = _window(folders)
    noted = []
    window.note = lambda text, ok=True, kind="": noted.append(text)
    path = folders["shad_home"] / "input_config" / "global.ini"
    assert all(line in path.read_text() for line in userdata.QUIT_BINDINGS)
    window.refresh()
    assert noted == []                                                          # nothing more to add
    path.unlink()
    window.refresh()
    assert len(noted) == 1 and "open its quit window" in noted[0]
    window.close()


def test_shadps4s_window(qapp, folders):
    """shadPS4 settings opens shadPS4's own window (Big Picture): the build in use, started in the folder that
    holds shadPS4's own folder."""
    started = []
    window = _window(folders, game_start=lambda command, cwd=None: started.append((command, cwd)))
    window.on_open_shadps4()
    assert window.said.startswith("shadPS4 could not be started: shadPS4 is not installed") and not started
    _install(folders["home"])
    window.refresh()
    window.on_open_shadps4()
    assert started == [([str(folders["home"] / emulator.VERSION / emulator.MEMBER), "-b"],
                        folders["shad_home"].parent)]
    window.close()


def test_the_log_page(qapp, folders):
    """What the window says goes to the Logs page with the time, after what the log file held already."""
    folders["log_path"].write_text("24-10-2026 22:14:00 INFO Win shadPS4 Manager started\n")
    window = _window(folders)
    window.open_page(LOGS)
    assert window.output.toPlainText().splitlines()[0] == "24-10-2026 22:14:00 INFO Win shadPS4 Manager started"
    window.report("Steam was not changed:\nno Steam", ok=False)
    assert window.said == "Steam was not changed: no Steam"                      # one line at the bottom
    lines = window.output.toPlainText().splitlines()
    assert lines[-2].endswith(" | ERROR | Win shadPS4 Manager | RESULT | Steam was not changed:")
    assert lines[-2][:19].count("-") == 2
    window.close()


def test_clear_empties_the_log(qapp, folders):
    """The log file emptied, the older ones beside it removed and the page emptied with them."""
    log = folders["log_path"]
    log.write_text("18-11-2026 10:00:00 INFO Win shadPS4 Manager started\n")
    older = log.with_name(log.name + ".1")
    older.write_text("17-11-2026 10:00:00 INFO older\n")
    window = _window(folders)
    window.open_page(LOGS)
    assert "Manager started" in window.output.toPlainText()
    window.clear_button.click()
    assert log.read_text() == "" and not older.exists() and window.output.toPlainText() == ""
    assert window.said == "The log was cleared."
    window.close()


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_every_page_fits(qapp, folders, size):
    """At the TV's size and the smallest one: no page asks for more room than the window has."""
    _install(folders["home"])
    window = _window(folders)
    window.resize(*size)
    window.show()
    for number in range(len(window.pages)):
        window.open_page(number)
        qapp.processEvents()
        assert (window.width(), window.height()) == size, window.pages[number].name
        needs = window.centralWidget().minimumSizeHint() if hasattr(window, "centralWidget") else window.minimumSizeHint()
        assert needs.width() <= size[0] and needs.height() <= size[1], window.pages[number].name
    window.close()


def test_a_newer_shadps4_is_mentioned(qapp, folders):
    """GitHub's newest nightly, when it is not the build in use: its box is framed, and Install puts it in."""
    from bc250_core.updates import ReleaseInfo
    _install(folders["home"])
    release = ReleaseInfo("2026-11-29-abcdef0", "Pre-release-shadPS4-2026-11-29-abcdef0",
                          "https://github.com/shadps4-emu/shadPS4/releases/tag/abcdef0", "2026-11-29")
    window = _window(folders, newer_release=lambda: release)
    deadline = time.monotonic() + 10
    while window.newer is None and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    assert window.newest_box.value == "29-11-26" and window.newest_box.color == WARN
    assert "A newer nightly is out." in window.text.toPlainText() and window.install_button.isEnabled()
    window.close()
    same = _window(folders, newer_release=lambda: ReleaseInfo(emulator.VERSION, "", "", "2026-11-28"))
    deadline = time.monotonic() + 10
    while same.newer is None and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    assert not same.install_button.isEnabled() and same.newest_box.color is None
    same.close()


def test_shadnet_set_up_from_the_window(qapp, folders, monkeypatch):
    from conftest import FakeShadNet, write_shad_files
    from shadps4_manager import shadnet_dialog
    shad_files = write_shad_files(folders["shad_home"])
    _install(folders["home"])
    fake = FakeShadNet()
    window = _window(folders, shadnet_connect=fake.connect)
    assert window.shadnet_box.value == "Off" and window.account_button.isEnabled()

    def fill_in(dialog):
        dialog.running = lambda: False
        dialog.use.setChecked(True)
        dialog.npid.setText("Player_1")
        dialog.password.setText("secret")
        dialog.email.setText("me@example.com")
        dialog.on_create()
        deadline = time.monotonic() + 10
        while dialog.worker.running and time.monotonic() < deadline:
            qapp.processEvents()
            time.sleep(0.01)
        qapp.processEvents()
        assert dialog.result_label.text().startswith("The account Player_1 was created on srv.shadps4.net:31313")
        dialog.on_save()
        return dialog.result()
    monkeypatch.setattr(shadnet_dialog.ShadNetDialog, "exec", fill_in)
    window.on_shadnet()
    assert fake.requests[0][1] == {1: "Player_1", 2: "secret", 4: "me@example.com"}
    assert _shadnet(window, qapp, "Online") and "signs in as Player_1 when a game starts" in window.text.toPlainText()
    assert userdata.shadnet_on(userdata.read_config(shad_files))
    assert window.said == "shadNet settings saved in shadPS4's own files."
    window.open_page(LOGS)
    assert "secret" not in window.output.toPlainText()
    window.close()


def test_shadnet_not_saved_while_shadps4_runs(qapp, shad_files):
    from shadps4_manager.shadnet_dialog import ShadNetDialog
    dialog = ShadNetDialog(shad_files, userdata.read_config(shad_files), userdata.read_users(shad_files),
                           running=lambda: True)
    assert not dialog.create_button.isEnabled() and dialog.save_button.isEnabled()   # off, no account: can save
    dialog.use.setChecked(True)
    assert not dialog.save_button.isEnabled()                                       # on needs an account
    dialog.npid.setText("Player_1")
    dialog.password.setText("secret")
    dialog.on_save()
    assert "Close it first" in dialog.result_label.text() and not userdata.read_users(shad_files)[0].npid
    dialog.npid.setText("x")
    dialog.on_try()
    assert dialog.result_label.text().startswith("A shadNet name has 3 to 16")
    dialog.close()


def test_shadnet_window_freed_after_an_unexpected_error(qapp, shad_files, monkeypatch):
    from shadps4_manager import shadnet
    from shadps4_manager.shadnet_dialog import ShadNetDialog

    def broken(*args, **kwargs):
        raise RuntimeError("no socket")
    monkeypatch.setattr(shadnet, "try_sign_in", broken)
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the app's log takes it: not in a test
    dialog = ShadNetDialog(shad_files, userdata.read_config(shad_files), userdata.read_users(shad_files),
                           running=lambda: False)
    dialog.npid.setText("Player_1")
    dialog.password.setText("secret")
    dialog.on_try()
    assert not dialog.try_button.isEnabled()                                    # busy
    deadline = time.monotonic() + 10
    while dialog.worker.running and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()
    assert dialog.result_label.text() == "It stopped on an error: no socket. The app's log has the details."
    assert style.BAD in dialog.result_label.styleSheet() and dialog.try_button.isEnabled()
    dialog.close()


def _shadnet_on(folders) -> Path:
    from conftest import write_shad_files
    home = write_shad_files(folders["shad_home"])
    userdata.save_shadnet(home, 1000, "Player_1", "secret", "", True, "srv.example:31313")
    return home


def _shadnet(window, qapp, word: str) -> bool:
    deadline = time.monotonic() + 10
    while window.shadnet_box.value != word and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    return window.shadnet_box.value == word


def test_shadnet_off_online_offline(qapp, folders):
    from conftest import FakeShadNet
    window = _window(folders)
    assert window.shadnet_box.value == "Off" and window.shadnet_box.color is None
    window.close()
    _shadnet_on(folders)
    fake = FakeShadNet()
    window = _window(folders, shadnet_connect=fake.connect)
    assert _shadnet(window, qapp, "Online") and window.shadnet_box.color is None
    assert "signs in as Player_1" in window.shadnet_box.toolTip() and fake.requests == []   # no sign-in
    window.close()

    def refused(address, timeout):
        raise ConnectionRefusedError(111, "Connection refused")
    window = _window(folders, shadnet_connect=refused)
    assert _shadnet(window, qapp, "Offline") and window.shadnet_box.color == WARN
    assert "could not be reached: Connection refused" in window.shadnet_box.toolTip()
    window.close()


def test_shadnet_from_shadps4_while_it_runs(qapp, folders):
    home = _shadnet_on(folders)
    (home / "log").mkdir()
    log = home / "log" / "CUSA11624.log"
    log.write_text("[ShadNet] <Info> (shadPS4:ShadNet) client.cpp:703 HandleLoginReply: Logged in npid='Player_1'\n")
    running = [True]

    def nowhere(address, timeout):
        raise AssertionError("no server check while shadPS4 runs")
    window = _window(folders, shad_running=lambda: running[0], shadnet_connect=nowhere)
    assert window.shadnet_box.value == "Signed in"
    assert window.shadnet_box.toolTip() == "shadPS4 is signed in to srv.example:31313 as Player_1."
    log.write_text("[ShadNet] <Error> (shadPS4:ShadNet) client.cpp:740 HandleLoginReply: Login rejected error code 8\n")
    window.active = True
    window.look()
    assert window.shadnet_box.value == "Offline" and "the password is wrong" in window.shadnet_box.toolTip()
    window.close()


def test_remove_game_asks_what_to_keep(qapp, folders, monkeypatch, tmp_path):
    """Delete (owner, 03-11-2026): the keep window lists what would go; Cancel deletes nothing, Delete marked
    deletes the rows still ticked off the window's thread and says what went and what stayed."""
    from PyQt6.QtWidgets import QDialog
    from bc250_core.keep_dialog import KeepDialog
    _install(folders["home"])
    window = _window(folders)
    window.table.selectRow(0)
    game = window.chosen()
    assert game.title == "One" and window.delete_button.isEnabled()
    target = tmp_path / "Games" / "PS4" / "one"
    assert target.exists()
    seen = []
    monkeypatch.setattr(KeepDialog, "exec", lambda self: (seen.append(self.items), QDialog.DialogCode.Rejected)[1])
    window.on_remove_game()
    assert [item.label for item in seen[0]] == ["one (the game's folder)"] and target.exists()
    assert window.said == "Nothing was deleted."

    def keep_it(self):
        self.items[0].delete = False
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(KeepDialog, "exec", keep_it)
    window.on_remove_game()
    _wait(window, qapp)
    assert target.exists() and window.said == "One: deleted nothing. Kept: one (the game's folder)."
    window.table.selectRow(0)
    monkeypatch.setattr(KeepDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    window.on_remove_game()
    _wait(window, qapp)
    assert not target.exists() and window.said == "One: deleted one (the game's folder)."
    assert "One" not in [_cell(window, r, 0) for r in range(window.table.rowCount())]
    window.close()


def test_delete_offers_the_package(qapp, folders, built_pkg, monkeypatch, tmp_path):
    """Delete on the Packages page (owner, 11-11-2026: a package that cannot be unpacked needs a way out): the keep window offers the .pkg file; Cancel keeps it, Delete marked deletes it and the row goes."""
    from PyQt6.QtWidgets import QDialog
    from bc250_core.keep_dialog import KeepDialog
    games = tmp_path / "Games" / "PS4"
    broken = games / "broken.pkg"
    broken.write_bytes(built_pkg.path.read_bytes()[:-1])       # cut off, a broken download: cannot be unpacked
    window = _window(folders)
    window.package_table.choose(str(broken))
    assert window.chosen_package().path == broken and window.package_table.item(0, 3).text() == "Waits"
    window.on_unpack()
    _wait(window, qapp)
    assert "PKG file size is different" in window.said and broken.exists()
    assert window.delete_package_button.isEnabled()
    seen = []
    monkeypatch.setattr(KeepDialog, "exec", lambda self: (seen.append([i.label for i in self.items]),
                                                          QDialog.DialogCode.Rejected)[1])
    window.on_remove_package()
    assert seen == [["broken.pkg (the package)"]] and broken.exists()
    assert window.said == "Nothing was deleted."
    monkeypatch.setattr(KeepDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    window.on_remove_package()
    _wait(window, qapp)
    assert not broken.exists() and window.said.endswith("deleted broken.pkg (the package).")
    assert "broken.pkg" not in [p.path.name for p in window.waiting]
    window.close()


def test_packages_in_a_game_folder_wait_as_rows_and_unpack_all_takes_the_game_first(qapp, folders, built_pkg,
                                                                                    monkeypatch, tmp_path):
    """A .pkg put in a game folder (owner, 05-11-2026, as the Windows Portable Suite's): a row on
    the Packages page. An update whose game still waits says so. Unpack all unpacks the game first and its
    update beside it, then the keep window offers the packages: kept ones read Unpacked, deleted ones are gone."""
    import shutil
    from PyQt6.QtWidgets import QDialog
    from bc250_core.keep_dialog import KeepDialog
    from pkg_builder import build_pkg, default_tree
    games = tmp_path / "Games" / "PS4"
    shutil.copy(built_pkg.path, games / "game.pkg")
    build_pkg(games / "update.pkg", default_tree(), category="gp", app_ver="01.01")
    window = _window(folders)
    assert [p.path.name for p in window.waiting] == ["game.pkg", "update.pkg"]
    table = window.package_table
    assert [(table.item(r, 1).text(), table.item(r, 3).text()) for r in range(2)] == [("Game", "Waits"),
                                                                                     ("Update 01.01", "Waits")]
    assert window.unpack_all_button.isEnabled() and window.unpack_all_button.caption == "2 packages wait"
    table.selectRow(1)
    assert window.chosen_package().path.name == "update.pkg" and window.chosen() is not None
    window.on_unpack()                                              # the update alone: its game first
    assert "is an update. Unpack its game first" in window.said and not window.worker.running
    offered = []
    monkeypatch.setattr(KeepDialog, "exec", lambda self: (offered.append([i.label for i in self.items]),
                                                          QDialog.DialogCode.Rejected)[1])
    window.on_unpack_all()
    _wait(window, qapp)
    qapp.processEvents()
    game_id = built_pkg.title_id
    assert (games / game_id / "eboot.bin").is_file() and (games / f"{game_id}-UPDATE" / "eboot.bin").is_file()
    assert offered and len(offered[0]) == 2 and "game.pkg" in offered[0][0]
    assert window.waiting == [] and (games / "game.pkg").is_file()               # kept, and no longer waiting
    assert window.unpacked_packages()
    assert [table.item(r, 3).text() for r in range(2)] == ["Unpacked", "Unpacked"]
    assert not window.unpack_button.isEnabled() and not window.unpack_all_button.isEnabled()
    # Another one, deleted after: Delete marked.
    build_pkg(games / "other.pkg", default_tree(), content_id="UP9000-CUSA77777_00-SYNTHETICPKG0002")
    window.refresh()
    assert [p.path.name for p in window.waiting] == ["other.pkg"]
    monkeypatch.setattr(KeepDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    window.unpack_packages(window.waiting)
    _wait(window, qapp)
    qapp.processEvents()
    assert not (games / "other.pkg").exists() and (games / "CUSA77777" / "eboot.bin").is_file()
    assert window.said == "Packages deleted." and not window.unpack_all_button.isEnabled()
    window.close()


def test_clean_up_steam_takes_out_every_shortcut_of_the_app(qapp, folders):
    """Clean up Steam (owner, 26-12-2026: Win Game Loader starts the games): there only while Steam has shortcuts this app
    made. A double, and one of a game that is gone, count and go too. Other shortcuts and the games stay."""
    _install(folders["home"])
    closed, asked, answer = [], [], [False]
    window = _window(folders, closed=closed, steam_running=lambda: True,
                     confirm=lambda _parent, *words: (asked.append(words), answer[0])[1])
    assert window.clean_button.isHidden() and "Steam" not in window.text.toPlainText()
    other = {"AppName": "Other", "Exe": '"C:\\other.exe"', "LaunchOptions": ""}
    first = window.games[0]
    put_in_steam(folders["steam_dir"], [first, first, Game(Path("/old/gone/eboot.bin"), "Gone")], [other])
    window.refresh()
    assert not window.clean_button.isHidden() and window.clean_button.caption == "3 old shortcuts"
    assert "Steam still has 3 shortcuts that this app made." in window.text.toPlainText()
    window.clean_button.click()
    assert closed == [] and window.shortcuts == 3                               # asked first, and the answer was no
    assert asked[0][0] == "Clean up Steam?" and "Steam closes for the change" in asked[0][1]
    answer[0] = True
    window.clean_button.click()
    _wait(window, qapp)
    assert closed == [1] and window.said == "3 shortcuts taken out of Steam."
    assert steam.shortcuts(folders["steam_dir"]) == [other]
    assert window.clean_button.isHidden() and len(window.games) == 2 and first.eboot.is_file()
    window.close()


def test_clean_up_steam_says_why_steam_was_not_changed(qapp, folders):
    window = _window(folders)
    put_in_steam(folders["steam_dir"], window.games[:1])
    window.refresh()
    assert window.clean_button.caption == "1 old shortcut"

    def stuck(change):
        raise steam.SteamError("Steam did not close within 30 seconds. Nothing changed.")
    window.steam_closed = stuck
    window.on_clean_steam()
    _wait(window, qapp)
    assert window.said.startswith("Steam was not changed: Steam did not close") and window.shortcuts == 1
    window.close()


def test_without_steam_there_is_nothing_to_clean_up(qapp, folders, monkeypatch):
    monkeypatch.setattr(steam, "find_steam", lambda: None)                       # None: looked up, and not found
    window = _window({**folders, "steam_dir": None})
    assert window.clean_button.isHidden() and window.shortcuts == 0
    window.close()


def test_delete_takes_the_games_old_shortcut_out_of_steam_too(qapp, folders):
    from PyQt6.QtWidgets import QDialog
    window = _window(folders, ask=lambda dialog: QDialog.DialogCode.Accepted)
    one, two = window.games
    put_in_steam(folders["steam_dir"], [one, two])
    window.refresh()
    window.table.selectRow(0)
    window.on_remove_game()
    _wait(window, qapp)
    assert "its shortcut in Steam" in window.said and not one.eboot.exists()
    assert shortcuts.in_steam(folders["steam_dir"]) == {str(two.eboot)}
    window.close()


def test_start_game_starts_the_chosen_game_directly(qapp, folders):
    """Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode, and waits
    until shadPS4 runs. A, Enter and a double-click on the game's row do the same (owner, 26-12-2026)."""
    started: list[list[str]] = []
    window = _window(folders, game_start=started.append)
    window.table.clearSelection()
    window.on_start_game()
    assert window.said == "Choose a game first."
    window.table.selectRow(0)
    window.on_start_game()
    assert window.said == NOT_INSTALLED
    _install(folders["home"])
    window.refresh()
    window.table.selectRow(0)
    game = window.chosen()
    window.shad_running = lambda: bool(started)
    window.start_button.click()
    assert window.aside                                                         # out of the game's way
    _wait(window, qapp)
    assert started == [shortcuts.command(game)] and started[0][-4:] == ["-f", "true", "-g", str(game.eboot)]
    assert play.FLAG in started[0]
    assert window.said == f"{game.title} runs."
    assert window.game_on and window.aside
    window.on_start_game()
    assert window.said == "shadPS4 is running. Close it first, then start the game."
    assert len(started) == 1
    window.shad_running = lambda: False                                         # the game was closed
    window.look()
    assert not window.game_on and not window.aside
    started.clear()
    window.shad_running = lambda: bool(started)
    window.table.selectRow(0)
    window.table.activated.emit(window.table.model().index(0, 0))               # A on the row
    _wait(window, qapp)
    assert started == [shortcuts.command(game)]
    window.close()


def test_the_versions_menu(qapp, folders, monkeypatch):
    """Versions lists the builds installed and puts another in use; Manage versions… opens the version manager (core's
    BuildsDialog) on the same folder, with its questions in the window's look."""
    from bc250_core import builds_dialog
    home = folders["home"]
    for folder in (emulator.VERSION, "other"):
        (home / folder).mkdir(parents=True, exist_ok=True)
        (home / folder / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")
    window = _window(folders)
    menu = window.open_versions()
    actions = menu.actions()
    labels = [a.text() for a in actions]
    assert sorted(labels[:-1]) == sorted([f"{emulator.VERSION} (tested)", "other"]) and labels[-1] == "Manage versions…"
    assert next(a for a in actions if a.text().endswith("(tested)")).isChecked()
    opened = []
    monkeypatch.setattr(builds_dialog.BuildsDialog, "exec", lambda dialog: opened.append(
        (dialog.home, dialog.tested.version, dialog.member, dialog.confirm)) or 0)
    actions[-1].trigger()
    assert opened == [(home, emulator.VERSION, emulator.MEMBER, window.confirm)]
    next(a for a in actions if a.text() == "other").trigger()
    menu.close()
    assert window.version == "other" and window.said == "shadPS4 other is in use."
    assert window.version_box.value == "Other" and not window.install_button.isEnabled()    # no newer nightly known
    window.close()


def test_uninstall_asks_first(qapp, folders):
    _install(folders["home"])
    asked = []
    window = _window(folders, confirm=lambda *words: (asked.append(words[1:]), False)[1])
    window.remove_button.click()
    assert asked[0][0] == "Uninstall shadPS4?" and window.version
    window.confirm = lambda *words: True
    window.remove_button.click()
    assert not window.version and window.said == "shadPS4 was removed." and window.version_box.value == "None"
    window.close()


def test_cancel_stops_the_unpacking(qapp, folders, built_pkg, tmp_path, monkeypatch):
    """Unpack is Cancel while packages unpack: it stops between two files, the half-made folder goes and the package
    stays, still waiting; closing the window meanwhile asks first."""
    import shutil
    from shadps4_manager import extract
    games = tmp_path / "Games" / "PS4"
    shutil.copy(built_pkg.path, games / "game.pkg")
    asked = []

    def unpack(package, folder, replace, progress, log, beside, stop, into=None):
        progress(3, 10)
        deadline = time.monotonic() + 10
        while not stop() and time.monotonic() < deadline:
            time.sleep(0.01)
        raise extract.Stopped("stopped")
    monkeypatch.setattr(extract, "unpack", unpack)
    window = _window(folders, confirm=lambda *words: (asked.append(words[1]), False)[1])
    window.package_table.selectRow(0)
    window.on_unpack()
    assert window.unpack_button.text() == "Cancel" and window.unpack_button.isEnabled()
    assert not window.close() and asked == ["Close while the app is still busy?"]
    window.unpack_button.click()
    assert window.stopping and not window.unpack_button.isEnabled()
    _wait(window, qapp)
    assert window.unpack_button.text() == "Unpack"
    assert "was stopped" in window.said and len(window.waiting) == 1 and window.unpack_button.isEnabled()
    window.close()


def test_exit_shadps4_is_on_while_shadps4_runs_and_ends_it_at_once(qapp, folders):
    """On only while shadPS4 runs (owner, 22-11-2026); a click ends it with no question and the line says so."""
    runs = [True]
    ended: list[int] = []

    def end() -> list[int]:
        ended.append(1)
        runs[0] = False
        return [10]

    _install(folders["home"])
    window = _window(folders, shad_running=lambda: runs[0], shad_end=end)
    assert window.hint.startswith("shadPS4 runs.") and not window.start_button.isEnabled()
    assert not window.delete_button.isEnabled()
    assert "without saving" in window.exit_button.toolTip()
    assert window.exit_button.isEnabled()
    window.exit_button.click()
    assert ended == [1]
    assert window.said == "shadPS4 was ended."
    assert not window.exit_button.isEnabled()
    window.shad_end = lambda: []
    window.on_exit_shadps4()
    assert window.said == "shadPS4 was not running."
    window.close()


def test_shadps4_processes_are_found_and_ended_with_what_they_started():
    """The matcher finds shadPS4's process; end() ends what it started first, then shadPS4."""
    listed = [(10, 1, "shadPS4.exe"), (20, 10, "child.exe"), (30, 1, "explorer.exe")]
    take = lambda: listed  # noqa: E731
    sent: list[int] = []
    assert processes.find(userdata.is_shadps4, take) == [10]
    assert processes.end(processes.find(userdata.is_shadps4, take), take, kill=sent.append)
    assert sent == [20, 10]


def test_the_logs_page_shows_the_emulators_log_too(qapp, folders):
    """Two buttons choose the app's log or what shadPS4 printed (owner, 26-11-2026; emulator.log beside it, which the
    play mode writes: core's gamelog). A line the app logs shows only while its own log is shown. Clear empties the log
    shown, with its older ones."""
    log = folders["log_path"]
    log.write_text("26-11-2026 10:00:00 INFO the app's line\n")
    emulator_log = log.with_name("emulator.log")
    emulator_log.write_text("26-11-2026 10:00:01 INFO shadPS4 started: %USERPROFILE%\\game\nprinted\n")
    older = log.with_name("emulator.log.1")
    older.write_text("old\n")
    window = _window(folders)
    window.open_page(LOGS)
    assert window.app_log_button.color and "the app's line" in window.output.toPlainText()
    window.emulator_log_button.click()
    assert window.output.toPlainText().endswith("printed") and window.emulator_log_button.color
    assert window.app_log_button.color is None and window.clear_button.caption == "Empties shadPS4's log"
    window.note("a line of the app's")
    assert "a line of the app's" not in window.output.toPlainText()
    window.clear_button.click()
    assert emulator_log.read_text() == "" and not older.exists() and window.output.toPlainText() == ""
    assert log.read_text().startswith("26-11-2026 10:00:00 INFO the app's line")          # the app's log kept
    window.app_log_button.click()
    assert "the app's line" in window.output.toPlainText()
    window.close()


def test_a_window_without_a_controller_says_so_on_the_desktop_once(qapp, folders, notifications):
    """Opened without a controller, the window sends one desktop notification (owner, 28-11-2026); a controller
    gone later, a window opened with one, or controllers that cannot be read, sends none."""
    pads = Pads(["DualSense"])
    window = _window(folders, pads=pads)
    window.active = True
    window.look()
    pads.names = []
    window.look()
    assert not window.controllers and notifications == []
    window.close()
    window = _window(folders, pads=Pads(None))
    assert notifications == []
    window.close()
    window = _window(folders, pads=pads)
    window.active = True
    window.look()
    assert [args[1] for args in notifications] == ["No controller connected"]
    assert "wake it" in notifications[0][2] and notifications[0][4] is window
    window.close()


def test_uninstall_waits_until_the_emulator_is_closed(qapp, folders, monkeypatch):
    """Windows keeps files that are in use, so a removal beside a running shadPS4 left some and said it was removed."""
    from shadps4_manager import emulator
    removed, said = [], []
    monkeypatch.setattr(emulator, "remove", removed.append)
    window = _window(folders, shad_running=lambda: True)
    monkeypatch.setattr(window, "report", lambda text, ok=True, **_more: said.append((text, ok)))
    window.on_remove()
    assert removed == [] and said == [("shadPS4 is running. Close it first, then remove it.", False)]
    window.close()
