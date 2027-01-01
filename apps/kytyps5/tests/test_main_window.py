# SPDX-License-Identifier: GPL-3.0-or-later
"""The window on folders made in a temp folder: the states before and after installing, the games in the table, the
game folders, installing through the worker, Steam's Clean up with a fake "close Steam", a newer KytyPS5 build, the
Screen setting column, Memory cards, the Log tab, Start game, and the look in the suite's accent, laid out as the other
managers."""

from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QLabel

from conftest import Pads, make_game, put_in_steam

from bc250_core.full.popups import MessageBox
from bc250_core import processes, steam
from bc250_core import ps5_screen as screen
from bc250_core.platform import private
from bc250_core.ps5_games import Game
from kytyps5_manager import APP_NAME, __version__, emulator, shortcuts, style
from kytyps5_manager.main_window import MainWindow


@pytest.fixture
def folders(tmp_path):
    make_game(tmp_path / "Games" / "PS5" / "one", "One")                    # the app's own folder
    make_game(tmp_path / "Games" / "PS5" / "two", "Two", "PPSA00002")
    config = tmp_path / "Steam" / "userdata" / "1000" / "config"
    config.mkdir(parents=True)
    log = tmp_path / "data" / "win-kytyps5" / "win-kytyps5.log"
    log.parent.mkdir(parents=True)
    return {"home": tmp_path / "emulator", "steam_dir": tmp_path / "Steam", "user_home": tmp_path,
            "drives": lambda: [], "log_path": log}


def _install(home: Path) -> None:
    (home / emulator.VERSION).mkdir(parents=True)
    (home / emulator.VERSION / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")


def _unpack(archive: Path, folder: Path) -> None:
    """In place of Windows' tar: the program, holding the archive's bytes."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / emulator.MEMBER).write_bytes(archive.read_bytes())


def _wait(window, qapp) -> None:
    deadline = time.monotonic() + 10
    while window.worker.running and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def _window(folders, **kwargs) -> MainWindow:
    closed = kwargs.pop("closed", [])
    kwargs.setdefault("pads", Pads(()))                                      # no controller, never SDL
    kwargs.setdefault("unpack", _unpack)                                     # never Windows' tar
    kwargs.setdefault("newer_release", lambda: None)                         # never GitHub in a test
    kwargs.setdefault("kyty_running", lambda: False)
    kwargs.setdefault("steam_running", lambda: False)
    kwargs.setdefault("runtime_missing", lambda: [])
    return MainWindow(**folders, steam_closed=lambda change: (closed.append(1), change())[0] and False,
                      **kwargs)


def _titles(window) -> list[str]:
    return [window.table.item(r, 0).text() for r in range(window.table.rowCount())]


def test_before_installing(qapp, folders):
    window = _window(folders)
    assert window.pill.text() == "Not installed"
    # The state alone, in the words every manager uses (owner, 07-11-2026); what Install does in the tip.
    assert window.emulator_state.text() == "Not installed. Install it with the Install button."
    assert f"Install downloads KytyPS5 {emulator.VERSION}" in window.emulator_state.toolTip()
    assert window.install_pill.isEnabled() and not window.remove_pill.isEnabled()
    assert not hasattr(window, "play_button")
    for name in ("folder_button", "forget_button"):
        assert not hasattr(window, name), name                               # gone (owner, 03-11-2026): fixed folders
    assert window.table.rowCount() == 2                                          # the games in Games/PS5
    window.close()


def test_installed_with_games(qapp, folders, tmp_path):
    _install(folders["home"])
    window = _window(folders)
    assert window.pill.text() == "Ready"                                       # the games in Games/PS5
    assert window.pill.text() == "Ready" and window.emulator_box.value.text() == emulator.VERSION[:10]   # its date
    assert window.emulator_box.toolTip().startswith(f"KytyPS5 {emulator.VERSION}. ")     # in full in the tip
    assert window.version_state.text() == emulator.VERSION
    assert window.emulator_state.text() == "Installed. Uninstall with the Uninstall button."
    assert "the build this version of the app installs" in window.emulator_state.toolTip()
    assert window.table.rowCount() == 2 and window.clean_pill.isHidden()
    assert not window.install_pill.isEnabled() and window.remove_pill.isEnabled()
    assert not window.remove_game_pill.isEnabled()                              # nothing chosen yet
    window.table.selectRow(0)
    assert window.remove_game_pill.isEnabled() and window.chosen().title == "One"
    assert [window.table.item(r, 1).text() for r in range(2)] == ["PPSA00001", "PPSA00002"]
    assert [window.table.item(r, 2).text() for r in range(2)] == ["01.000.000", "01.000.000"]
    assert [window.table.item(r, 3).text() for r in range(2)] == ["one", "two"]     # the folder's name
    assert window.table.item(0, 3).toolTip() == private(tmp_path / "Games" / "PS5" / "one")
    window.close()


def test_a_missing_runtime_is_said_once(qapp, folders):
    """An installed KytyPS5 without the Visual C++ runtime, with where Microsoft offers it."""
    _install(folders["home"])
    window = _window(folders, runtime_missing=lambda: ["msvcp140_2.dll"])
    assert window.running.text() == ("KytyPS5 needs Microsoft's Visual C++ runtime, and msvcp140_2.dll is missing "
                                     f"from Windows. Install it from {emulator.RUNTIME_PAGE}")
    window.say("something else")
    window.refresh()
    assert window.running.text() == "something else"
    window.close()


def test_an_older_build_is_offered_the_pinned_one(qapp, folders):
    (folders["home"] / "f42147a").mkdir(parents=True)
    (folders["home"] / "f42147a" / emulator.MEMBER).write_text("")
    (folders["home"] / "current").write_text("f42147a\n")
    window = _window(folders)
    assert window.emulator_state.text() == "Installed. Uninstall with the Uninstall button."
    assert (f"KytyPS5 f42147a is in use. This version of the app installs {emulator.VERSION}. Install puts that build "
            "back in use") in window.emulator_state.toolTip()
    assert window.install_pill.isEnabled()
    window.refresh()
    assert window.output.toPlainText().count("KytyPS5 f42147a is in use") == 1           # logged once
    window.close()


def test_the_apps_own_game_folders(qapp, folders, tmp_path, monkeypatch):
    """The games are put in Games/PS5 in the home folder, made when the app opens, and in Games/PS5 on a
    removable drive that has one (owner, 03-11-2026: fixed folders, no folder choosing); no folder is chosen or
    remembered any more."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))                          # the home folder on Windows
    _install(folders["home"])
    (tmp_path / "sd" / "Games" / "PS5").mkdir(parents=True)
    (tmp_path / "stick").mkdir()                                                # a drive without the folder
    window = _window({**folders, "drives": lambda: [tmp_path / "sd", tmp_path / "stick", tmp_path / "gone"]})
    assert window.folders == [tmp_path / "Games" / "PS5", tmp_path / "sd" / "Games" / "PS5"]
    text = window.folders_state.text()
    games, sd = private(tmp_path / "Games" / "PS5"), private(tmp_path / "sd" / "Games" / "PS5")
    assert text == f"<b>{games}</b>, <b>{sd}</b>"                               # what goes there: the info symbol
    assert window.folders_info.text_ == (f"Drop your games in {games}, each in a folder of its own (with eboot.bin). "
                                         "A USB drive or an SD card with a Games/PS5 folder is also checked for "
                                         "content.")
    assert str(tmp_path) not in text and "folders" not in window.settings.DEFAULTS
    window.close()


def test_install_runs_off_the_window(qapp, folders, monkeypatch):
    payload = b"the archive"
    monkeypatch.setattr(emulator, "SHA256", hashlib.sha256(payload).hexdigest())
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.Yes)
    window = _window(folders, fetch=lambda url, dest, progress=None: dest.write_bytes(payload))
    window.on_install()
    assert not window.install_pill.isEnabled()                                    # busy
    _wait(window, qapp)
    assert window.running.text() == f"KytyPS5 {emulator.VERSION} is installed."
    assert window.version == emulator.VERSION and window.pill.text() == "Ready"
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


def test_a_failed_install_says_so(qapp, folders, monkeypatch):
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.Yes)
    window = _window(folders, fetch=lambda url, dest, progress=None: dest.write_bytes(b"other"))
    window.on_install()
    _wait(window, qapp)
    assert "KytyPS5 was not installed:" in window.running.text() and "SHA-256 differs" in window.running.text()
    assert not window.version
    window.close()


def test_remove(qapp, folders, monkeypatch):
    _install(folders["home"])
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.Yes)
    window = _window(folders)
    window.on_remove()
    assert not window.version and not window.home.exists() and window.pill.text() == "Not installed"
    window.close()


def test_the_look_in_the_suites_accent(qapp, folders):
    """BC-250 RPCS3 Manager's design (owner, 07-11-2026): the Refresh pill and the boxes in the header, the action pills
    under the header's, a quarter of the width each, the tabs."""
    _install(folders["home"])
    window = _window(folders)
    OUTLINE, THEME = style.OUTLINE, style.THEME             # silver, the managers' black design
    assert style.ACCENT in window.styleSheet()
    assert style.ACCENT in window.emulator_box.styleSheet() and style.ACCENT in window.refresh_pill.styleSheet()
    assert [(p.value.text(), p.caption.text()) for p in window.actions] == [
        ("Games", "Uninstall"), ("Steam", "Clean up")]
    assert not any(hasattr(window, name) for name in (                           # Steam is out (owner, 26-12-2026)
        "steam_state", "steam_box", "steam_tab", "steam_button", "covers_button"))
    assert [(p.value.text(), p.caption.text()) for p in window.header_pills[1:3]] == [
        ("KytyPS5", "Install"), ("KytyPS5", "Uninstall")]
    for pill in (*window.header_pills, *window.actions):
        sheet = pill.styleSheet()                       # the accent's left edge only, also under the mouse
        # After core's own hover rule, which outlines all round in silver
        assert sheet.rfind(f"border-color:{THEME.edge}; border-left-color:{style.ACCENT}") > sheet.find(OUTLINE) >= 0
        assert style.HOVER_SHEEN in sheet and style.ACCENT_TINT not in sheet
    assert "QTabBar::tab" in window.styleSheet() and "QComboBox" in window.styleSheet()
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == ["Your games", "Start game",
                                                                            "Memory cards", "View logs", "Clear logs"]
    window.show()
    qapp.processEvents()
    above = window.header_pills
    assert all(abs(p.width() - q.width()) <= 1 and abs(p.x() - q.x()) <= 1
               for p, q in zip(window.actions[:1], above))                        # as wide as the one above it
    window.clean_pill.setVisible(True)
    qapp.processEvents()
    assert all(abs(p.width() - q.width()) <= 1 and abs(p.x() - q.x()) <= 1 for p, q in zip(window.actions, above))
    window.close()


def test_a_newer_build_is_mentioned(qapp, folders):
    from bc250_core.updates import ReleaseInfo
    _install(folders["home"])
    release = ReleaseInfo("0a1b2c3", "0a1b2c3", "https://github.com/kyty-canary/kyty-canary/releases/tag/0a1b2c3",
                          "2026-11-30")
    window = _window(folders, newer_release=lambda: release)
    deadline = time.monotonic() + 10
    while window.newer is None and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    tip = window.emulator_state.toolTip()                   # the line stays the state; the tip and the log say
    assert window.emulator_state.text() == "Installed. Uninstall with the Uninstall button."
    assert "KytyPS5 0a1b2c3 is out (2026-11-30)" in tip and "releases/tag/0a1b2c3" in tip
    assert "KytyPS5 0a1b2c3 is out (2026-11-30)" in window.output.toPlainText()
    assert window.install_pill.isEnabled() is False                                # it never installs that one
    window.close()


def test_the_log_tab(qapp, folders):
    """What the window says goes to the Log tab with the time, after what the log file held already."""
    folders["log_path"].write_text("07-11-2026 22:14:00 INFO BC-250 KytyPS5 Manager 2.2.0 started\n")
    window = _window(folders)
    assert window.output.toPlainText().splitlines() == ["07-11-2026 22:14:00 INFO BC-250 KytyPS5 Manager 2.2.0 started"]
    window.say("Steam was not changed: no Steam", ok=False)
    lines = window.output.toPlainText().splitlines()
    assert lines[-1][:19].count("-") == 2 and lines[-1][10] == " "               # DD-MM-YYYY HH:MM:SS
    assert lines[-1].endswith(" | ERROR | Win KytyPS5 Manager | RESULT | Steam was not changed: no Steam")
    assert style.BAD in window.running.styleSheet()
    assert private(folders["log_path"]) in window.tabs.widget(3).findChildren(QLabel)[0].text()     # rule 52
    window.close()


def test_clear_logs_empties_the_log(qapp, folders):
    """Clear logs, the tab beside Log that is a button (owner, 18-11-2026): the log file emptied, the older ones
    beside it removed and the Log tab emptied with them, the open page kept."""
    log = folders["log_path"]
    log.write_text("18-11-2026 10:00:00 INFO BC-250 KytyPS5 Manager started\n")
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


def test_the_blueprint_layout(qapp, folders):
    """The managers' design (owner, 18-11-2026, BC-250 PPSSPP Manager's): the window 900 wide when it opens, which is also
    its narrowest, and what is in it asks for no more (no Play time: KytyPS5 counts none); the five tabs
    share the whole width, the last one up to the margin, with no line over them; under the header's pills the two
    links alone, in the type of a pill's caption, each still a link."""
    import re
    window = _window(folders)
    window.show()
    qapp.processEvents()
    bar = window.tabs.tabBar()
    assert window.width() == 900 == window.minimumWidth()
    assert window.centralWidget().minimumSizeHint().width() <= 900 and window.height() == 606
    assert window.tabs.tabText(2) == "Memory cards" and window.saves_tab.index == 2    # a tab that is a button
    assert window.tabs.tabText(3) == "View logs" and window.tabs.widget(3) is window.log_page
    assert not hasattr(window, "settings_page") and not hasattr(window, "settings_scroll")    # a button now
    assert not hasattr(window, "time_box")
    assert bar.count() == 5 and len({bar.tabRect(i).width() for i in range(5)}) <= 2    # equal but for a pixel
    assert not bar.drawBase()
    assert bar.tabRect(0).left() <= 1 and abs(bar.tabRect(4).right() - (window.tabs.width() - 1)) <= 1
    # The version and the two links behind the info symbol, in silver (owner, 06-12-2026)
    lines = re.sub(r"<(?!br>)[^>]+>", "", window.about.text_).split("<br>")
    assert lines == [APP_NAME, f"Version {__version__}", "KytyPS5's release notes · Wiki"]
    assert f"href='{emulator.RELEASE_PAGE}'" in window.about.text_ and style.SILVER in window.about.text_
    assert window.about.width() == 28 and window.about.border() == style.SILVER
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
    target = tmp_path / "Games" / "PS5" / "one"
    assert target.exists()
    seen = []
    monkeypatch.setattr(KeepDialog, "exec", lambda self: (seen.append(self.items), QDialog.DialogCode.Rejected)[1])
    window.on_remove_game()
    assert [item.label for item in seen[0]] == ["one (the game's folder)"] and target.exists()
    assert window.running.text() == "Nothing was deleted."

    def keep_it(self):
        self.items[0].delete = False
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(KeepDialog, "exec", keep_it)
    window.on_remove_game()
    _wait(window, qapp)
    assert target.exists() and window.running.text() == "One: deleted nothing. Kept: one (the game's folder)."
    window.table.selectRow(0)
    monkeypatch.setattr(KeepDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    window.on_remove_game()
    _wait(window, qapp)
    assert not target.exists() and window.running.text() == "One: deleted one (the game's folder)."
    assert "One" not in [window.table.item(r, 0).text() for r in range(window.table.rowCount())]
    window.close()


def test_start_game_starts_the_chosen_game_directly(qapp, folders):
    """Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode, as Win Game
    Loader does, and waits until KytyPS5 runs."""
    started: list[list[str]] = []
    window = _window(folders, game_start=started.append)
    tabs, start = window.tabs, window.start_tab.index
    assert start == 1 and tabs.tabText(start) == "Start game" and "without Steam" in tabs.tabToolTip(start)
    window.table.clearSelection()
    tabs.tabBarClicked.emit(start)                                           # no game chosen
    assert window.running.text() == "Choose a game under Your games first: Start game starts the chosen one."
    window.table.selectRow(0)
    window.on_start_game()
    assert window.running.text() == "Install KytyPS5 first: Start game starts the game in it."
    _install(folders["home"])
    window.refresh()
    window.table.selectRow(0)
    window.kyty_running = lambda: bool(started)
    game = window.chosen()
    window.on_start_game()
    _wait(window, qapp)
    assert started == [shortcuts.command(game)]
    assert started[0][-4:] == ["--play", "--game", str(game.folder), "--fullscreen"]
    assert window.running.text() == f"{game.title} runs, started directly."
    window.on_start_game()
    assert window.running.text() == "KytyPS5 is running. Close it first, then start the game."
    assert len(started) == 1
    window.close()


def test_the_controller_state_beside_the_title(qapp, folders, tmp_path):
    """Controller connected or No controller (owner, 18-11-2026: as the other managers show it), from SDL's list of
    controllers, looked at again every few seconds; a reader that cannot read them is said too."""
    pads = Pads(())
    window = _window(folders, pads=pads)
    assert window.controller.text() == "No controller" and window.controller.kind == "warn"
    assert window.controller_timer.isActive() and window.controller_timer.interval() == window.CONTROLLER_POLL
    pads.names = ["DualSense Wireless Controller"]
    window.show_controller()
    assert window.controller.text() == "Controller connected" and window.controller.kind == "ok"
    assert "DualSense Wireless Controller." in window.controller.toolTip()
    pads.names = ["DualSense Wireless Controller", "Xbox Wireless Controller"]
    window.show_controller()
    assert window.controller.text() == "2 controllers"
    pads.names = []
    window.show_controller()
    assert window.controller.text() == "No controller"
    window.show()
    qapp.processEvents()
    assert window.pill.x() < window.controller.x()                              # after the app's own state
    window.close()
    assert not window.controller_timer.isActive() and pads.closed
    window = _window(folders, pads=Pads(None))                                  # no pygame-ce, no SDL
    assert window.controller.text() == "Controller not read" and window.controller.kind == "warn"
    window.close()


def test_the_controller_reader_asks_sdl():
    from kytyps5_manager import controllers

    class Source:
        def __init__(self):
            self.asked, self.pads, self.closed = 0, ["Xbox Wireless Controller", ""], False

        def events(self):
            self.asked += 1
            return []

        def names(self):
            return list(self.pads)

        def close(self):
            self.closed = True

    reader = controllers.Reader(Source)
    source = reader.source
    assert reader.connected() == ["Xbox Wireless Controller", "a controller"] and source.asked == 1
    source.pads = []
    assert reader.connected() == []
    reader.close()
    assert source.closed and reader.connected() is None

    def missing():
        raise ImportError("pygame")
    assert controllers.Reader(missing).connected() is None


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
    assert window.version == "other" and window.running.text().endswith(f"is in use. This version of the app installs {emulator.VERSION}.")
    assert window.install_pill.isEnabled()                                      # puts the tested build back
    opened = []
    monkeypatch.setattr(builds_dialog.BuildsDialog, "exec",
                        lambda dialog: opened.append((dialog.home, dialog.tested.version, dialog.member)) or 0)
    actions[-1].trigger()
    assert opened == [(home, emulator.VERSION, emulator.MEMBER)]
    window.close()


def test_exit_kyty_is_on_while_kyty_runs_and_ends_it_at_once(qapp, folders):
    """Exit KytyPS5 (owner, 22-11-2026): the first button beside KytyPS5 settings, on only while KytyPS5 runs; a click
    ends it with no question and the line under the tabs says so."""
    runs = [True]
    ended: list[int] = []

    def end() -> list[int]:
        ended.append(1)
        runs[0] = False
        return [10]

    window = _window(folders, kyty_running=lambda: runs[0], kyty_end=end)
    row = window.exit_button.parentWidget().layout()
    buttons = next(row.itemAt(i).layout() for i in range(row.count())
                   if row.itemAt(i).layout() is not None and row.itemAt(i).layout().indexOf(window.exit_button) >= 0)
    first = next(i for i in range(buttons.count()) if buttons.itemAt(i).widget() is not None
                 and buttons.itemAt(i).widget() is not window.games_info)
    assert buttons.indexOf(window.exit_button) == first
    assert window.exit_button.text() == "Exit KytyPS5"
    assert "without saving" in window.exit_button.toolTip()
    assert window.exit_button.isEnabled()
    window.exit_button.click()
    assert ended == [1]
    assert window.running.text() == "KytyPS5 was ended."
    assert not window.exit_button.isEnabled()
    window.kyty_end = lambda: []
    window.on_exit_kyty()
    assert window.running.text() == "KytyPS5 was not running."
    window.close()


def test_kyty_processes_are_found_and_ended_with_what_they_started():
    """The matcher finds KytyPS5's process; end() ends what it started first, then KytyPS5."""
    listed = [(10, 1, "kyty_emulator.exe"), (20, 10, "child.exe"), (30, 1, "explorer.exe")]
    sent: list[int] = []
    assert processes.find(emulator.is_kyty, lambda: listed) == [10]
    assert processes.end(processes.find(emulator.is_kyty, lambda: listed), lambda: listed, kill=sent.append)
    assert sent == [20, 10]


def test_view_logs_shows_the_emulators_log_too(qapp, folders):
    """View logs (owner, 26-11-2026): two radio buttons above the log choose the app's log or what KytyPS5 printed
    (emulator.log beside it, which the play mode writes with KytyPS5's own log copied in: core's gamelog). The hint
    names the file shown. A line the app logs shows only while its own log is shown. Clear logs empties the log shown, with its older ones."""
    from kytyps5_manager import APP_NAME
    log = folders["log_path"]
    log.write_text("26-11-2026 10:00:00 INFO the app's line\n")
    emulator_log = log.with_name("emulator.log")
    emulator_log.write_text("26-11-2026 10:00:01 INFO KytyPS5 started: ~/game\nprinted\n")
    older = log.with_name("emulator.log.1")
    older.write_text("old\n")
    window = _window(folders)
    page = window.log_page
    assert page.app_button.text() == APP_NAME and page.emulator_button.text() == "KytyPS5"
    assert page.app_button.isChecked() and "the app's line" in window.output.toPlainText()
    assert log.name in page.hint.text() and "emulator.log" not in page.hint.text()
    page.emulator_button.click()
    assert window.output.toPlainText().endswith("printed") and "emulator.log" in page.hint.text()
    assert page.hint.text().endswith("which turns over at 1 MB.")
    window.note("a line of the app's")
    assert "a line of the app's" not in window.output.toPlainText()
    window.tabs.tabBarClicked.emit(window.clear_tab.index)
    assert emulator_log.read_text() == "" and not older.exists() and window.output.toPlainText() == ""
    assert log.read_text().startswith("26-11-2026 10:00:00 INFO the app's line")          # the app's log kept
    page.app_button.click()
    assert "the app's line" in window.output.toPlainText()
    window.close()


def test_each_games_screen_setting(qapp, folders):
    """The Screen setting column: full screen until another is chosen, kept in the app's settings per game, and on
    Start game's line at once."""
    _install(folders["home"])
    started: list[list[str]] = []
    window = _window(folders, game_start=started.append)
    box = window.table.cellWidget(0, 4)
    assert [box.itemText(i) for i in range(box.count())] == ["Full screen", "Window 1280x720"]
    assert box.currentData() == screen.FULL and window.screen_of(window.games[0]) == screen.FULL
    game = window.games[0]
    box.setCurrentIndex(1)
    assert window.screen_of(game) == screen.WINDOW
    assert window.running.text() == "One: Window 1280x720."
    window.table.selectRow(0)
    window.kyty_running = lambda: bool(started)
    window.on_start_game()
    _wait(window, qapp)
    assert started[0][-6:] == ["--game", str(game.folder), "--screen-width", "1280", "--screen-height", "720"]
    assert window.table.cellWidget(0, 4).currentData() == screen.WINDOW           # kept over a refresh
    window.close()


def test_memory_cards_opens_the_save_folder(qapp, folders, tmp_path):
    """Memory cards, a tab that is a button: the folder with KytyPS5's saves in Explorer, once there is one."""
    opened = []
    window = _window(folders, kyty_home=tmp_path / "KytyPS5", open_url=lambda url: opened.append(url) or True)
    tabs, saves = window.tabs, window.saves_tab.index
    tabs.tabBarClicked.emit(saves)
    assert opened == [] and window.running.text().startswith("There are no saves yet. KytyPS5 keeps them in ")
    (tmp_path / "KytyPS5" / "_SaveData").mkdir(parents=True)
    tabs.tabBarClicked.emit(saves)
    assert opened == [str(tmp_path / "KytyPS5" / "_SaveData")]
    window.open_url = lambda url: False
    window.on_memory_cards()
    assert window.running.text() == "The save folder could not be opened."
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
    put_in_steam(folders["steam_dir"], [first, first, Game(Path("/old/gone/eboot.bin"), "Gone")], [other])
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
    assert asked[0].startswith("The app takes 3 shortcuts out of Steam.") and "Steam closes for it" in asked[0]
    answer[0] = MessageBox.Button.Yes
    window.clean_pill.clicked.emit()
    _wait(window, qapp)
    assert closed == [1] and window.running.text() == "3 shortcuts taken out of Steam."
    assert steam.shortcuts(folders["steam_dir"]) == [other]
    assert window.clean_pill.isHidden() and len(window.games) == 2 and first.eboot.is_file()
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
    assert window.running.text() == "One: deleted one (the game's folder), its shortcut in Steam."
    assert not first.eboot.exists() and shortcuts.in_steam(folders["steam_dir"]) == {str(second.eboot)}
    window.close()


def test_a_window_without_a_controller_says_so_on_the_desktop_once(qapp, folders, notifications):
    """Opened without a controller, the window sends one desktop notification (owner, 28-11-2026); a controller
    gone later, a window opened with one, or controllers that cannot be read, sends none."""
    pads = Pads(["DualSense"])
    window = _window(folders, pads=pads)
    window.show_controller()
    pads.names = []
    window.show_controller()
    assert not window.controllers and notifications == []
    window.close()
    window = _window(folders, pads=Pads(None))
    assert notifications == []
    window.close()
    window = _window(folders, pads=pads)
    window.show_controller()
    assert [args[1] for args in notifications] == ["No controller connected"]
    assert "wake it" in notifications[0][2] and notifications[0][4] is window
    window.close()


def test_what_the_window_says_shows_no_user_name(qapp, folders, tmp_path, monkeypatch):
    """A path in the line under the tabs has the user's folder as Windows writes it for anyone."""
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    window = _window(folders)
    window.say(f"A file in {tmp_path / 'Games'} could not be read.", ok=False)
    assert str(tmp_path) not in window.running.text() and "%USERPROFILE%" in window.running.text()
    window.close()


def test_nothing_of_kytyps5_is_changed_while_it_runs(qapp, folders, monkeypatch):
    """Uninstall, another version and Games Uninstall wait until KytyPS5 is closed."""
    _install(folders["home"])
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.Yes)
    window = _window(folders, kyty_running=lambda: True)
    window.on_remove()
    assert window.version == emulator.VERSION
    assert window.running.text() == "KytyPS5 is running. Close it first, then remove it."
    window.use_build(emulator.VERSION)
    assert window.running.text() == "KytyPS5 is running. Close it first, then change the version."
    window.table.selectRow(0)
    window.on_remove_game()
    assert window.running.text() == "KytyPS5 is running. Close it first, then remove the game."
    window.close()
