# SPDX-License-Identifier: GPL-3.0-or-later
"""The window on folders made in a temp folder: the states before and after installing, the games in the table, the
game folders, installing through the worker, Steam's Clean up with a fake "close Steam", the Screen setting, Start
game and the Log tab, and the look in the suite's accent."""

from __future__ import annotations

import hashlib
import re
import sys
import time
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QLabel

from conftest import Pads, make_disc, make_memstick, make_pbp, put_in_steam

from bc250_core.full.popups import MessageBox
from bc250_core import steam
from bc250_core.platform import private
from bc250_core.psp_games import Game, memstick_game
from ppsspp_manager import APP_NAME, __version__, emulator, shortcuts, style, userdata
from ppsspp_manager.main_window import FILE, MainWindow


@pytest.fixture
def folders(tmp_path):
    memstick = make_memstick(tmp_path / "ppsspp")
    make_pbp(memstick_game(memstick) / "HOMEBREW", "Two")
    make_disc(tmp_path / "Games" / "PSP" / "one.iso", "One", "ULUS00001")       # the app's own folder
    config = tmp_path / "Steam" / "userdata" / "1000" / "config"
    config.mkdir(parents=True)
    log = tmp_path / "logs" / "win-ppsspp.log"
    log.parent.mkdir(parents=True)
    return {"home": tmp_path / "emulator", "memstick": memstick, "steam_dir": tmp_path / "Steam",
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


def _window(folders, **kwargs) -> MainWindow:
    closed = kwargs.pop("closed", [])
    kwargs.setdefault("pads", Pads(()))                                      # no controller, never SDL
    kwargs.setdefault("newer_release", lambda: None)                         # never GitHub in a test
    kwargs.setdefault("ppsspp_running", lambda: False)
    kwargs.setdefault("steam_running", lambda: False)
    kwargs.setdefault("game_start", lambda command: None)                    # never a real PPSSPP in a test
    return MainWindow(**folders, steam_closed=lambda change: (closed.append(1), change())[0] and False,
                      **kwargs)


def test_ppsspp_is_set_up_once_installed(qapp, folders):
    """Once PPSSPP is installed, and while it does not run, the app turns its notice of a newer release off in
    ppsspp.ini (owner, 03-11-2026); the Log tab says so once, and nothing is written while PPSSPP runs."""
    ini = folders["memstick"] / "PSP" / "SYSTEM" / "ppsspp.ini"
    window = _window(folders)
    assert ini.read_text() == "[General]\n"                                           # not installed: left alone
    window.close()
    _install(folders["home"])
    running = [True]
    window = _window(folders, ppsspp_running=lambda: running[0])
    assert ini.read_text() == "[General]\n"                                           # PPSSPP runs: left alone
    running[0] = False
    window.refresh()
    assert ini.read_text() == "[General]\nCheckForNewVersion = False\n"
    assert window.output.toPlainText().splitlines()[-1].endswith(" | INFO | Win PPSSPP Manager | CHANGE | PPSSPP set up: its notice of a newer release off.")
    lines = len(window.output.toPlainText().splitlines())
    window.refresh()
    assert len(window.output.toPlainText().splitlines()) == lines                      # said once
    window.close()


def test_no_user_name_on_the_screen(qapp, folders, tmp_path):
    """No user name on the screen (owner, 03-11-2026: the privacy rule, core's private): the memory stick and the
    game folders on the first step, and a message with a path in it."""
    window = _window(folders)
    games, stick = private(tmp_path / "Games" / "PSP"), private(tmp_path / "ppsspp" / "PSP" / "GAME")
    assert window.folders_state.text() == f"<b>{games}</b>"
    assert window.folders_state.toolTip() == f"{games}\nGames on PPSSPP's memory stick: 1, in {stick}."
    assert str(tmp_path) not in window.folders_info.text_
    window._job_done((False, f"PPSSPP could not be installed: {tmp_path / 'emulator'} is read-only"))
    assert window.running.text() == f"PPSSPP could not be installed: {private(tmp_path / 'emulator')} is read-only"
    window.close()

def test_before_installing(qapp, folders):
    window = _window(folders)
    assert window.pill.text() == "Not installed"
    # The state alone, in the words every manager uses (owner, 07-11-2026); what Install does in the tip.
    assert window.emulator_state.text() == "Not installed. Install it with the Install button."
    assert f"Install downloads PPSSPP {emulator.VERSION}" in window.emulator_state.toolTip()
    assert window.install_pill.isEnabled() and not window.remove_pill.isEnabled()
    assert not window.ppsspp_button.isEnabled()
    for name in ("folder_button", "forget_button"):
        assert not hasattr(window, name), name                               # gone (owner, 03-11-2026): fixed folders
    assert [window.table.item(r, 0).text() for r in range(window.table.rowCount())] == ["One", "Two"]   # Games/PSP and the memory stick
    window.close()


def test_installed_with_games(qapp, folders):
    _install(folders["home"])
    window = _window(folders)
    assert window.pill.text() == "Ready" and window.emulator_box.value.text() == emulator.VERSION
    assert window.table.rowCount() == 2 and window.clean_pill.isHidden()
    assert window.emulator_state.text() == "Installed. Uninstall with the Uninstall button."
    assert window.emulator_state.toolTip() == f"PPSSPP {emulator.VERSION}, the release this version of the app installs"
    assert not window.install_pill.isEnabled() and window.remove_pill.isEnabled()
    assert not hasattr(window, "play_button")                   # a game is started from Steam (owner, 07-11-2026)
    assert not window.remove_game_pill.isEnabled()                            # nothing chosen yet
    window.table.selectRow(0)
    assert window.remove_game_pill.isEnabled() and window.chosen().title == "One"
    assert window.table.item(0, 2).text() == "ISO" and window.table.item(1, 2).text() == "Memory Stick"
    window.close()


def test_the_apps_own_game_folders(qapp, folders, tmp_path):
    """The games are put in Games/PSP in the home folder, made when the app opens, and in Games/PSP on a
    removable drive that has one (owner, 03-11-2026: fixed folders, no folder choosing); no folder is chosen or
    remembered any more."""
    _install(folders["home"])
    (tmp_path / "sd" / "Games" / "PSP").mkdir(parents=True)
    (tmp_path / "stick").mkdir()                                                # a drive without the folder
    window = _window({**folders, "drives": lambda: [tmp_path / "sd", tmp_path / "stick", tmp_path / "gone"]})
    assert window.folders == [tmp_path / "Games" / "PSP", tmp_path / "sd" / "Games" / "PSP"]
    text = window.folders_state.text()
    games, sd = private(tmp_path / "Games" / "PSP"), private(tmp_path / "sd" / "Games" / "PSP")
    assert text == f"<b>{games}</b>, <b>{sd}</b>"                               # what goes there: the info symbol
    assert window.folders_info.text_ == (f"Put your games in {games}. These are .ISO, .CSO or .CHD files, or folders "
                                         "with an EBOOT.PBP. The app also looks in the Games\\PSP folder of a USB "
                                         "drive or an SD card.")
    assert str(tmp_path) not in text and "folders" not in window.settings.DEFAULTS
    window.close()

def test_rename_files_needs_a_disc_image(qapp, folders, tmp_path):
    _install(folders["home"])
    (tmp_path / "Games" / "PSP" / "one.iso").unlink()
    window = _window(folders)
    assert not window.rename_pill.isEnabled()                                   # only the memory stick game (a PBP)
    make_disc(tmp_path / "Games" / "PSP" / "one.iso", "One", "ULUS00001")
    window.refresh()
    assert window.rename_pill.isEnabled()
    window.close()


def test_a_chd_is_marked(qapp, folders, tmp_path):
    _install(folders["home"])
    (tmp_path / "Games" / "PSP" / "Lumines.chd").write_bytes(b"MComprHD")
    window = _window(folders)
    row = [window.table.item(r, 0).text() for r in range(window.table.rowCount())].index("Lumines")
    assert window.table.item(row, 2).text() == "CHD" and "does not look into" in window.table.item(row, 2).toolTip()
    window.close()


def test_install_runs_off_the_window(qapp, folders, monkeypatch):
    """Install downloads PPSSPP's zip off the window's thread and unpacks it into the build's folder."""
    import io
    import zipfile
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as archive:
        archive.writestr(emulator.MEMBER, b"PPSSPP")
        archive.writestr("assets/flash0/font/ltn0.pgf", b"font")
    payload = packed.getvalue()
    monkeypatch.setattr(emulator, "SHA256", hashlib.sha256(payload).hexdigest())
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.Yes)
    window = _window(folders, fetch=lambda url, dest, progress=None: dest.write_bytes(payload))
    window.on_install()
    assert not window.install_pill.isEnabled()                                  # busy
    _wait(window, qapp)
    assert window.running.text() == f"PPSSPP {emulator.VERSION} is installed."
    assert window.version == emulator.VERSION and window.pill.text() == "Ready"
    assert (folders["home"] / emulator.VERSION / "assets" / "flash0" / "font" / "ltn0.pgf").is_file()
    window.close()

def test_an_unexpected_error_frees_the_window(qapp, folders, monkeypatch):
    """A job that raises what it does not catch: the window says so and is free again; the app's log has it."""
    def broken(*args, **kwargs):
        raise RuntimeError("no network")
    monkeypatch.setattr(emulator, "install", broken)
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the app's log takes it: not in a test
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.Yes)
    window = _window(folders)
    window.on_install()
    _wait(window, qapp)
    assert window.running.text() == "It stopped on an error: no network. The View logs tab has the details."
    assert style.BAD in window.running.styleSheet()
    assert window.install_pill.isEnabled() and not window.worker.running
    window.close()


def test_ppsspps_window(qapp, folders):
    """PPSSPP settings: PPSSPP's own window, the build in use pointed at the app's memory stick and without a game;
    off until PPSSPP is installed."""
    started: list[list[str]] = []
    window = _window(folders, game_start=started.append)
    assert window.ppsspp_button.text() == "PPSSPP settings" and not window.ppsspp_button.isEnabled()
    window.on_open_ppsspp()                                                     # not installed yet
    assert window.running.text().startswith("PPSSPP could not be started: PPSSPP is not installed") and not started
    _install(folders["home"])
    window.refresh()
    assert window.ppsspp_button.isEnabled()
    window.ppsspp_button.click()
    exe = folders["home"] / emulator.VERSION / emulator.MEMBER
    assert started == [[str(exe)]]
    assert (exe.parent / emulator.POINTER).read_bytes() == b"\xef\xbb\xbf" + str(folders["memstick"]).encode()
    assert window.output.toPlainText().splitlines()[-1].endswith(" | INFO | Win PPSSPP Manager | ACTION | PPSSPP's own window was opened.")

    def fails(command):
        raise OSError("no such program")
    window.game_start = fails
    window.on_open_ppsspp()
    assert window.running.text() == "PPSSPP could not be started: no such program"
    window.close()

def test_the_look_in_the_suites_accent(qapp, folders):
    """The managers' design (owner, 07-11-2026): the Refresh pill and the boxes in the header, the action pills
    under the header's, the tabs, in the suite's accent."""
    _install(folders["home"])
    window = _window(folders)
    OUTLINE, THEME = style.OUTLINE, style.THEME         # silver, the managers' black design
    assert style.ACCENT in window.styleSheet()
    assert window.ppsspp_button.property("primary") is None
    assert style.ACCENT in window.emulator_box.styleSheet() and style.ACCENT in window.refresh_pill.styleSheet()
    assert [(p.value.text(), p.caption.text()) for p in window.actions] == [
        ("Games", "Rename"), ("Games", "Uninstall"), ("Steam", "Clean up")]
    assert not any(hasattr(window, name) for name in (                           # Steam is out (owner, 26-12-2026)
        "steam_state", "steam_box", "steam_tab", "steam_button", "covers_button"))
    assert [(p.value.text(), p.caption.text()) for p in window.header_pills[1:3]] == [
        ("PPSSPP", "Install"), ("PPSSPP", "Uninstall")]
    for pill in (*window.header_pills, *window.actions):
        sheet = pill.styleSheet()                       # the accent's left edge only, also under the mouse
        # After core's own hover rule, which outlines all round in silver
        assert sheet.rfind(f"border-color:{THEME.edge}; border-left-color:{style.ACCENT}") > sheet.find(OUTLINE) >= 0
        assert style.HOVER_SHEEN in sheet and style.ACCENT_TINT not in sheet
    assert "QTabBar::tab" in window.styleSheet() and "QComboBox" in window.styleSheet()
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == ["Your games", "Start game",
                                                                            "Memory cards", "View logs", "Clear logs"]
    window.close()

def test_a_newer_ppsspp_is_mentioned(qapp, folders):
    from bc250_core.updates import ReleaseInfo
    _install(folders["home"])
    release = ReleaseInfo("1.21.0", "v1.21", "https://github.com/hrydgard/ppsspp/releases/tag/v1.21", "2026-11-30")
    window = _window(folders, newer_release=lambda: release)
    deadline = time.monotonic() + 10
    while window.newer is None and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    tip = window.emulator_state.toolTip()                   # the line stays the state; the tip and the log say
    assert window.emulator_state.text() == "Installed. Uninstall with the Uninstall button."
    assert "PPSSPP 1.21.0 is out (2026-11-30)" in tip and "releases/tag/v1.21" in tip
    assert "PPSSPP 1.21.0 is out (2026-11-30)" in window.output.toPlainText()
    assert window.install_pill.isEnabled() is False                                # it never installs that one
    window.close()


def test_another_ppsspp_is_installed(qapp, folders):
    """Another release than the app brings: the line stays the state, the tip says Install puts the app's in, and
    the log says it once."""
    home = folders["home"]
    (home / "1.19.3").mkdir(parents=True)
    (home / "1.19.3" / emulator.MEMBER).write_text("")
    (home / "current").write_text("1.19.3\n")
    window = _window(folders)
    assert window.version == "1.19.3" and window.emulator_box.value.text() == "1.19.3"
    assert window.emulator_state.text() == "Installed. Uninstall with the Uninstall button."
    assert window.emulator_state.toolTip() == (f"PPSSPP 1.19.3 is in use. This version of the app installs "
                                               f"{emulator.VERSION}. Install puts that release back in use.")
    assert window.install_pill.isEnabled()
    window.refresh()
    assert window.output.toPlainText().count("PPSSPP 1.19.3 is in use") == 1
    window.close()


def test_the_log_tab(qapp, folders):
    """What the window says goes to the Log tab with the time, after what the log file held already."""
    folders["log_path"].write_text("07-11-2026 22:14:00 INFO Win PPSSPP Manager 0.1.0 started\n")
    window = _window(folders)
    lines = window.output.toPlainText().splitlines()
    assert lines == ["07-11-2026 22:14:00 INFO Win PPSSPP Manager 0.1.0 started"]
    window.say("Steam was not changed: no Steam", ok=False)
    lines = window.output.toPlainText().splitlines()
    assert lines[-1][:19].count("-") == 2 and lines[-1][10] == " "               # DD-MM-YYYY HH:MM:SS
    assert lines[-1].endswith(" | ERROR | Win PPSSPP Manager | RESULT | Steam was not changed: no Steam")
    assert style.BAD in window.running.styleSheet()
    assert private(folders["log_path"]) in window.tabs.widget(3).findChildren(QLabel)[0].text()     # rule 52
    window.close()


def test_clear_logs_empties_the_log(qapp, folders):
    """Clear logs, the tab beside Log that is a button (owner, 18-11-2026): the log file emptied, the older ones
    beside it removed and the Log tab emptied with them, the open page kept."""
    log = folders["log_path"]
    log.write_text("18-11-2026 10:00:00 INFO Win PPSSPP Manager started\n")
    older = log.with_name(log.name + ".1")
    older.write_text("17-11-2026 10:00:00 INFO older\n")
    window = _window(folders)
    tabs, clear = window.tabs, window.clear_tab.index
    assert tabs.tabText(clear) == "Clear logs" and tabs.tabText(clear - 1) == "View logs"
    assert clear == tabs.count() - 1 and "Manager started" in window.output.toPlainText()
    tabs.setCurrentIndex(clear - 1)
    tabs.tabBarClicked.emit(clear)
    tabs.setCurrentIndex(clear)
    assert tabs.currentIndex() == clear - 1                                     # the Log tab stays open
    assert log.read_text() == "" and not older.exists() and window.output.toPlainText() == ""
    assert window.running.text() == "The log was cleared."
    window.close()


def test_the_play_time_ppsspp_counts(qapp, folders):
    """Play time, the last pill of the second row (owner, 18-11-2026: the header is full): all games together, from
    [PlayTime] in PPSSPP's settings, each game's time in the tip under its title."""
    window = _window(folders)
    # The owner's order (20-11-2026), as BC-250 shadPS4 Manager's: the version, Install, Uninstall and Refresh in the
    # header, the games' pills and Play time under it. The Your games box went.
    assert [b.caption.text() for b in window.header_pills] == ["PPSSPP version", "Install", "Uninstall",
                                                               "Click to refresh"]
    assert [b.caption.text() for b in window.second_row] == ["Rename", "Uninstall", "Play time", "Clean up"]
    assert not hasattr(window, "games_box") and not hasattr(window, "remove_game_button")
    # Two columns under the pills: the states, each name with a colon, and the installed version beside them
    names = [w.text() for w in window.centralWidget().findChildren(QLabel)
             if w.text().endswith(":") and w.styleSheet() == "font-weight:700;"]
    assert names == ["PPSSPP:", "Game folder:", "Installed version:", "Recording:",
                     "Screenshot:"]
    assert window.version_state.text() == "—"
    window.show()
    qapp.processEvents()
    assert window.time_box.caption.text() == "Play time" and window.time_box.y() == window.rename_pill.y()
    assert window.time_box.x() > window.rename_pill.x() and abs(window.time_box.width()
                                                                - window.second_row[0].width()) <= 1
    assert window.time_box.value.text() == "—" and "none yet" in window.time_box.toolTip()
    ini = folders["memstick"] / "PSP" / "SYSTEM" / "ppsspp.ini"
    ini.write_text("\ufeff[General]\nFirstRun = False\n[PlayTime]\nULUS00001 = 5400,1795000000\nNPUH10000 = 65,0\n"
                   "broken = soon\n[Graphics]\nVSync = 3,4\n", encoding="utf-8")
    window.refresh()
    assert window.time_box.value.text() == "1 h 31 min"
    tip = window.time_box.toolTip().splitlines()
    assert tip[1].startswith("One: 1 h 30 min, last played ") and tip[2] == "NPUH10000: 1 min 5 s"
    window.close()


def test_the_window_keeps_its_width(qapp, folders):
    """The window's width (owner, 18-11-2026): 900 when it opens, which is also its narrowest, and what is in it
    asks for no more than the header's four pills do; the five tabs share the whole width, the last one up to the
    margin; under the header's pills the two links alone, in the type of a pill's caption, each still a link."""
    window = _window(folders)
    window.show()
    qapp.processEvents()
    bar = window.tabs.tabBar()
    assert window.width() == 900 == window.minimumWidth() and window.height() == 606
    assert window.centralWidget().minimumSizeHint().width() <= 900
    assert bar.count() == 5 and len({bar.tabRect(i).width() for i in range(5)}) <= 2    # equal but for a pixel
    assert not bar.drawBase()                                                   # no line over the tabs
    assert bar.tabRect(0).left() <= 1 and abs(bar.tabRect(4).right() - (window.tabs.width() - 1)) <= 1
    # The version and the two links behind the info symbol, in silver (owner, 06-12-2026)
    lines = re.sub(r"<(?!br>)[^>]+>", "", window.about.text_).split("<br>")
    assert lines == [APP_NAME, f"Version {__version__}", "PPSSPP's release notes · Wiki"]
    assert f"href='{emulator.RELEASE_PAGE}'" in window.about.text_ and style.SILVER in window.about.text_
    assert window.about.width() == 28 and window.about.border() == style.SILVER
    assert window.tabs.tabText(2) == "Memory cards" and window.tabs.widget(2) is window.saves_page
    assert [label.text() for label in window.record_keys] == [
        "Recording:", "Alt+F8 = 30 fps. Alt+F9 = 60 fps. Alt+F10 = Stop.", "Screenshot:",
        "Alt+F11. Alt+F7 = 10 in a row."]                                                 # under Installed version
    assert all(label.isVisible() for label in window.record_keys)
    window.close()


def test_remove_game_asks_what_to_keep(qapp, folders, monkeypatch, tmp_path):
    """Games Uninstall (Remove game… until 20-11-2026; owner, 03-11-2026): the keep window lists what would go; Cancel deletes nothing, Delete marked
    deletes the rows still ticked off the window's thread and says what went and what stayed."""
    from PyQt6.QtWidgets import QDialog
    from bc250_core.keep_dialog import KeepDialog
    _install(folders["home"])
    window = _window(folders)
    assert not window.remove_game_pill.isEnabled()                            # nothing chosen yet
    window.table.selectRow(0)
    game = window.chosen()
    assert game.title == "One" and window.remove_game_pill.isEnabled()
    target = tmp_path / "Games" / "PSP" / "one.iso"
    assert target.exists()
    seen = []
    monkeypatch.setattr(KeepDialog, "exec", lambda self: (seen.append(self.items), QDialog.DialogCode.Rejected)[1])
    window.on_remove_game()
    assert [item.label for item in seen[0]] == ["one.iso (the disc image)"] and target.exists()
    assert window.running.text() == "Nothing was deleted."

    def keep_it(self):
        self.items[0].delete = False
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(KeepDialog, "exec", keep_it)
    window.on_remove_game()
    _wait(window, qapp)
    assert target.exists() and window.running.text() == "One: deleted nothing. Kept: one.iso (the disc image)."
    window.table.selectRow(0)
    monkeypatch.setattr(KeepDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    window.on_remove_game()
    _wait(window, qapp)
    assert not target.exists() and window.running.text() == "One: deleted one.iso (the disc image)."
    assert "One" not in [window.table.item(r, 0).text() for r in range(window.table.rowCount())]
    window.close()


def test_the_screen_setting(qapp, folders):
    """The Screen setting column (owner, 29-11-2026): Original or Fill screen per game, in the game's own settings
    beside ppsspp.ini; a game without one follows ppsspp.ini. A new file brings the controller mapping and the
    shaders along, as PPSSPP reads them from it. A game without a disc ID has no box to change, and nothing is
    written while PPSSPP runs."""
    system = folders["memstick"] / "PSP" / "SYSTEM"
    (system / "ppsspp.ini").write_text("[General]\n[DisplayLayout.Landscape]\nDisplayStretch = True\n"
                                       "[PostShaderList]\nPostShader1 = Natural\n")
    (system / "controls.ini").write_text("[ControlMapping]\nUp = 10-19\n")
    running = [False]
    window = _window(folders, ppsspp_running=lambda: running[0])
    titles = [window.table.item(r, 0).text() for r in range(window.table.rowCount())]
    one, two = window.table.cellWidget(titles.index("One"), 4), window.table.cellWidget(titles.index("Two"), 4)
    assert window.table.horizontalHeaderItem(4).text() == "Screen setting"
    assert one.currentText() == "Fill screen" and one.isEnabled()               # from ppsspp.ini
    assert not two.isEnabled() and "disc ID" in two.toolTip()                   # homebrew without one
    one.setCurrentIndex(one.findData(userdata.ORIGINAL))
    game = system / "ULUS00001_ppsspp.ini"
    lines = game.read_text(encoding="utf-8").removeprefix("\ufeff").splitlines()
    assert lines == ["[ControlMapping]", "Up = 10-19", "", "[PostShaderList]", "PostShader1 = Natural", "",
                     "[DisplayLayout.Landscape]", "DisplayStretch = False"]
    assert window.running.text() == "One: original." and userdata.read_screen(folders["memstick"], "ULUS00001") == "original"
    running[0] = True
    window.table.cellWidget(titles.index("One"), 4).setCurrentIndex(1)
    assert "DisplayStretch = False" in game.read_text(encoding="utf-8")
    assert window.running.text() == "PPSSPP is running. Close it first, then change the screen."
    assert window.table.cellWidget(titles.index("One"), 4).currentText() == "Original"
    window.close()


def test_start_game_starts_the_chosen_game_directly(qapp, folders):
    """Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode, as Win Game Loader
    does, and waits until PPSSPP runs."""
    started: list[list[str]] = []
    window = _window(folders, game_start=started.append)
    tabs = window.tabs
    assert tabs.tabText(window.start_tab.index) == "Start game" and "without Steam" in tabs.tabToolTip(1)
    window.table.clearSelection()
    window.on_start_game()
    assert window.running.text() == "Choose a game under Your games first. Start game starts the chosen one."
    window.table.selectRow(0)
    window.on_start_game()
    assert window.running.text() == "Install PPSSPP first. Start game starts the game in it."
    _install(folders["home"])
    window.refresh()
    window.table.selectRow(0)
    game = window.chosen()
    window.ppsspp_running = lambda: bool(started)
    window.on_start_game()
    _wait(window, qapp)
    assert started == [shortcuts.command(game)]
    assert started[0][-4:] == ["--play", "--fullscreen", "--pause-menu-exit", str(game.file)]
    assert window.running.text() == f"{game.title} runs, started directly."
    window.on_start_game()
    assert window.running.text() == "PPSSPP is running. Close it first, then start the game." and len(started) == 1
    window.close()


def test_the_controller_state_beside_the_title(qapp, folders):
    """Controller connected or No controller (owner, 18-11-2026: as the other managers show it), from SDL's list,
    looked at again every few seconds; a reader that cannot read them is said too."""
    pads = Pads(())
    window = _window(folders, pads=pads)
    assert window.controller.text() == "No controller" and window.controller.kind == "warn"
    assert "wake it" in window.controller.toolTip()
    assert window.controller_timer.isActive() and window.controller_timer.interval() == window.CONTROLLER_POLL
    pads.names = ["DualSense Wireless Controller"]
    window.show_controller()                                                    # as the timer does
    assert window.controller.text() == "Controller connected" and window.controller.kind == "ok"
    assert "DualSense Wireless Controller." in window.controller.toolTip()
    pads.names = ["DualSense Wireless Controller", "Xbox Wireless Controller"]
    window.show_controller()
    assert window.controller.text() == "2 controllers"
    window.show()
    qapp.processEvents()
    assert window.pill.x() < window.controller.x()                              # after the app's own state
    window.close()
    assert not window.controller_timer.isActive() and pads.closed
    window = _window(folders, pads=Pads(None))                                  # no pygame-ce, no SDL
    assert window.controller.text() == "Controller not read" and window.controller.kind == "warn"
    window.close()

def test_the_version_pill(qapp, folders, monkeypatch):
    """The version is a pill (owner, 20-11-2026, as shadPS4's own launcher): its menu lists the builds installed and
    puts another in use; Manage versions… opens the version manager (core's BuildsDialog) on the same folder."""
    from bc250_core import builds_dialog
    home = folders["home"]
    for folder in (emulator.VERSION, "other"):
        (home / folder).mkdir(parents=True, exist_ok=True)
        (home / folder / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")
    window = _window(folders)
    assert window.emulator_box.isEnabled()
    window.on_versions_menu()
    actions = [a for a in window.versions_menu.actions() if not a.isSeparator()]
    labels = [a.text() for a in actions]
    assert sorted(labels[:-1]) == sorted([f"{emulator.VERSION} (tested)", "other"]) and labels[-1] == "Manage versions…"
    assert next(a for a in actions if a.text().endswith("(tested)")).isChecked()
    window.versions_menu.hide()
    next(a for a in actions if a.text() == "other").trigger()
    assert window.version == "other" and window.running.text().endswith(
        f"is in use. This version of the app installs {emulator.VERSION}.")
    assert window.install_pill.isEnabled()                                      # puts the tested build back
    opened = []
    dialogs = []
    monkeypatch.setattr(builds_dialog.BuildsDialog, "exec",
                        lambda dialog: (opened.append((dialog.home, dialog.tested.version, dialog.member)),
                                        dialogs.append(dialog))[0] or 0)
    actions[-1].trigger()
    assert opened == [(home, emulator.VERSION, emulator.MEMBER)]
    # A build of one's own is PPSSPP's zip, unpacked as Install unpacks it: the program needs its assets
    import zipfile
    with zipfile.ZipFile(home.parent / "mine.zip", "w") as archive:
        archive.writestr(emulator.MEMBER, b"my ppsspp")
        archive.writestr("assets/ppge_atlas.zim", b"atlas")
    added = dialogs[0].add_custom(home, home.parent / "mine.zip", emulator.MEMBER)
    assert dialogs[0].custom_filter == "PPSSPP archive (*.zip)"
    assert (home / added.version / emulator.MEMBER).read_bytes() == b"my ppsspp"
    assert (home / added.version / "assets" / "ppge_atlas.zim").is_file()
    window.close()


def test_exit_ppsspp_is_on_while_ppsspp_runs_and_ends_it_at_once(qapp, folders):
    """Exit PPSSPP (owner, 22-11-2026): the first button beside PPSSPP settings, on only while PPSSPP runs; a click
    ends it with no question and the line under the tabs says so."""
    runs = [True]
    ended: list[int] = []

    def end() -> list[int]:
        ended.append(1)
        runs[0] = False
        return [10]

    window = _window(folders, ppsspp_running=lambda: runs[0], ppsspp_end=end)
    row = window.exit_button.parentWidget().layout()
    buttons = next(row.itemAt(i).layout() for i in range(row.count())
                   if row.itemAt(i).layout() is not None and row.itemAt(i).layout().indexOf(window.exit_button) >= 0)
    first = next(i for i in range(buttons.count()) if buttons.itemAt(i).widget() is not None
                 and buttons.itemAt(i).widget() is not window.games_info)
    assert buttons.indexOf(window.exit_button) == first
    assert buttons.indexOf(window.exit_button) < buttons.indexOf(window.ppsspp_button)
    assert window.exit_button.text() == "Exit PPSSPP"
    assert "without saving" in window.exit_button.toolTip()
    assert window.exit_button.isEnabled()
    window.exit_button.click()
    assert ended == [1]
    assert window.running.text() == "PPSSPP was ended."
    assert not window.exit_button.isEnabled()
    window.ppsspp_end = lambda: []
    window.on_exit_ppsspp()
    assert window.running.text() == "PPSSPP was not running."
    window.close()


def test_view_logs_shows_the_emulators_log_too(qapp, folders):
    """View logs (owner, 26-11-2026): two radio buttons above the log choose the app's log or what PPSSPP printed
    (emulator.log beside it, which the play mode writes with PPSSPP's own log copied in: core's gamelog). The hint names the file shown. A line the app logs
    shows only while its own log is shown. Clear logs empties the log shown, with its older ones."""
    from ppsspp_manager import APP_NAME
    log = folders["log_path"]
    log.write_text("26-11-2026 10:00:00 INFO the app's line\n")
    emulator_log = log.with_name("emulator.log")
    emulator_log.write_text("26-11-2026 10:00:01 INFO PPSSPP started: ~/game\nprinted\n")
    older = log.with_name("emulator.log.1")
    older.write_text("old\n")
    window = _window(folders)
    page = window.log_page
    assert page.app_button.text() == APP_NAME and page.emulator_button.text() == "PPSSPP"
    assert page.app_button.isChecked() and "the app's line" in window.output.toPlainText()
    assert log.name in page.hint.text() and "emulator.log" not in page.hint.text()
    page.emulator_button.click()
    assert window.output.toPlainText().endswith("printed") and "emulator.log" in page.hint.text()
    window.note("a line of the app's")
    assert "a line of the app's" not in window.output.toPlainText()
    window.tabs.tabBarClicked.emit(window.clear_tab.index)
    assert emulator_log.read_text() == "" and not older.exists() and window.output.toPlainText() == ""
    assert log.read_text().startswith("26-11-2026 10:00:00 INFO the app's line")          # the app's log kept
    page.app_button.click()
    assert "the app's line" in window.output.toPlainText()
    window.close()


def test_clean_up_takes_every_shortcut_of_the_app_out_of_steam(qapp, folders, monkeypatch):
    """Steam Clean up (owner, 26-12-2026: Win Game Loader starts the games): there only while Steam has shortcuts this
    app made. A double, and one of a game that is gone, count and go too. Other shortcuts and the games stay."""
    _install(folders["home"])
    closed, asked, answer = [], [], [MessageBox.Button.No]
    monkeypatch.setattr(MessageBox, "question", lambda *words, **k: (asked.append(words[2]), answer[0])[1])
    window = _window(folders, closed=closed, steam_running=lambda: True)
    assert window.clean_pill.isHidden() and "Steam" not in window.running.text()
    other = {"AppName": "Other", "Exe": '"C:\\other.exe"', "LaunchOptions": ""}
    first = window.games[0]
    put_in_steam(folders["steam_dir"], [first, first, Game(Path("/old/gone.iso"), "Gone")], [other])
    window.refresh()
    assert not window.clean_pill.isHidden() and window.clean_pill.isEnabled()
    said = ("Steam still has 3 shortcuts that this app made. Clean up takes them out. Your games stay, and Win Game Loader "
            "starts them.")
    assert window.running.text() == said
    window.say("something else")
    window.refresh()
    assert window.running.text() == "something else"                            # said once
    window.clean_pill.clicked.emit()
    assert closed == [] and window.shortcuts == 3                               # asked first, and the answer was no
    assert asked[0].startswith("Take 3 shortcuts of this app out of Steam?")
    assert "Steam closes for the change" in asked[0]
    answer[0] = MessageBox.Button.Yes
    window.clean_pill.clicked.emit()
    _wait(window, qapp)
    assert closed == [1] and window.running.text() == "3 shortcuts taken out of Steam."
    assert steam.shortcuts(folders["steam_dir"]) == [other]
    assert window.clean_pill.isHidden() and len(window.games) == 2 and first.file.is_file()
    window.close()


def test_clean_up_says_why_steam_was_not_changed(qapp, folders, monkeypatch):
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.Yes)
    window = _window(folders)
    put_in_steam(folders["steam_dir"], window.games[:1])
    window.refresh()
    assert "Steam still has 1 shortcut that this app made. Clean up takes it out." in window.running.text()

    def stuck(change):
        raise steam.SteamError("Steam did not close within 30 seconds. Nothing changed.")
    window.steam_closed = stuck
    window.on_clean_steam()
    _wait(window, qapp)
    assert window.running.text().startswith("Steam was not changed: Steam did not close") and window.shortcuts == 1
    window.close()


def test_without_steam_there_is_nothing_to_clean_up(qapp, folders, monkeypatch):
    monkeypatch.setattr(steam, "find_steam", lambda: None)                       # None: looked up, and not found
    window = _window({**folders, "steam_dir": None})
    assert window.clean_pill.isHidden() and window.shortcuts == 0
    window.close()


def test_games_uninstall_takes_the_old_shortcut_too(qapp, folders, monkeypatch):
    from PyQt6.QtWidgets import QDialog
    from bc250_core.keep_dialog import KeepDialog
    window = _window(folders)
    first, second = window.games
    put_in_steam(folders["steam_dir"], [first, second])
    window.refresh()
    window.table.selectRow(0)
    monkeypatch.setattr(KeepDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    window.on_remove_game()
    _wait(window, qapp)
    assert window.running.text() == "One: deleted one.iso (the disc image), its shortcut in Steam."
    assert not first.file.exists() and shortcuts.in_steam(folders["steam_dir"]) == {str(second.file)}
    window.close()


def test_a_rename_says_what_old_shortcuts_do(qapp, folders, monkeypatch):
    """An old shortcut in Steam names the file, so it does not start a renamed game. Said only while there are any."""
    from ppsspp_manager import rename_dialog

    class Renamed:
        renamed = True

        def __init__(self, *_args):
            pass

        def exec(self):
            return 0
    monkeypatch.setattr(rename_dialog, "RenameDialog", Renamed)
    window = _window(folders)
    window.on_rename()
    assert window.running.text() == "Files were renamed."
    put_in_steam(folders["steam_dir"], window.games[:1])
    window.on_rename()
    assert window.running.text() == ("Files were renamed. Old shortcuts in Steam do not start a renamed game. Win Game "
                                     "Loader does.")
    window.close()


def test_a_window_without_a_controller_says_so_on_the_desktop_once(qapp, folders, notifications):
    """Opened without a controller, the window sends one desktop notification (owner, 28-11-2026); a controller
    gone later, a window opened with one, or controllers that cannot be read, sends none."""
    pads = Pads(["DualSense"])
    window = _window(folders, pads=pads)
    window.show_controller()
    pads.names = []
    window.show_controller()
    assert window.controller.text() == "No controller" and notifications == []
    window.close()
    window = _window(folders, pads=Pads(None))
    window.show_controller()
    assert notifications == []
    window.close()
    window = _window(folders, pads=pads)
    window.show_controller()
    window.show_controller()
    assert [args[1] for args in notifications] == ["No controller connected"]
    assert "wake it" in notifications[0][2] and notifications[0][4] is window
    window.close()


def test_no_user_name_in_an_error_or_a_path(qapp, folders, tmp_path, monkeypatch):
    """A path the window shows has the user's folder as Windows writes it for anyone, never with the user's name."""
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    window = _window(folders)
    window.say(f"It was not changed: {tmp_path / 'one'}", ok=False)
    assert str(tmp_path) not in window.running.text() and "%USERPROFILE%" in window.running.text()
    window.refresh()
    assert window.table.rowCount()
    for row in range(window.table.rowCount()):
        assert str(tmp_path) not in window.table.item(row, FILE).text()
    window.close()


def test_uninstall_waits_until_the_emulator_is_closed(qapp, folders, monkeypatch):
    """Windows keeps files that are in use, so a removal beside a running PPSSPP left some and said it was removed."""
    from ppsspp_manager import emulator
    removed, said = [], []
    monkeypatch.setattr(emulator, "remove", removed.append)
    window = _window(folders, ppsspp_running=lambda: True)
    monkeypatch.setattr(window, "say", lambda text, ok=True, **_more: said.append((text, ok)))
    window.on_remove()
    assert removed == [] and said == [("PPSSPP is running. Close it first, then remove it.", False)]
    window.close()
