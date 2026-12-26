# SPDX-License-Identifier: GPL-3.0-or-later
"""The window on folders made in a temp folder: the states before and after installing, the games in the table, the
game folders, the plan for Steam, installing through the worker, Steam's shortcuts changed with a fake "close
Steam", a newer KytyPS5 build, the Screen setting column, Memory cards, the Log tab, Start game and Start in Steam,
and the look in the suite's accent, laid out as the other managers."""

from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QMessageBox

from conftest import Pads, make_game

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
    # Start game: Steam takes the address at once and the game runs (never the real Steam in a test)
    kwargs.setdefault("steam_play", lambda url, open_url, started: steam.play(
        url, open_url, lambda: True, ready=lambda: True, sleep=lambda seconds: None))
    return MainWindow(**folders, steam_closed=lambda change: (closed.append(1), change())[0] and False,
                      steam_running=lambda: False, **kwargs)


def _titles(window) -> list[str]:
    return [window.table.item(r, 1).text() for r in range(window.table.rowCount())]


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
    assert window.table.rowCount() == 2 and window.steam_box.value.text() == "0"
    assert not window.install_pill.isEnabled() and window.remove_pill.isEnabled()
    assert not window.remove_game_pill.isEnabled()                              # nothing chosen yet
    window.table.selectRow(0)
    assert window.remove_game_pill.isEnabled() and window.chosen().title == "One"
    assert not window.steam_button.isEnabled()                                    # nothing to change
    assert [window.table.item(r, 2).text() for r in range(2)] == ["PPSA00001", "PPSA00002"]
    assert [window.table.item(r, 3).text() for r in range(2)] == ["01.000.000", "01.000.000"]
    assert [window.table.item(r, 4).text() for r in range(2)] == ["one", "two"]     # the folder's name
    assert window.table.item(0, 4).toolTip() == private(tmp_path / "Games" / "PS5" / "one")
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
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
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
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    window = _window(folders)
    window.on_install()
    _wait(window, qapp)
    assert window.running.text() == "It stopped on an error: no network. The View logs tab has the details."
    assert style.BAD in window.running.styleSheet()
    assert window.install_pill.isEnabled() and not window.worker.running
    window.close()


def test_a_failed_install_says_so(qapp, folders, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    window = _window(folders, fetch=lambda url, dest, progress=None: dest.write_bytes(b"other"))
    window.on_install()
    _wait(window, qapp)
    assert "KytyPS5 was not installed:" in window.running.text() and "SHA-256 differs" in window.running.text()
    assert not window.version
    window.close()


def test_remove(qapp, folders, monkeypatch):
    _install(folders["home"])
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    window = _window(folders)
    window.on_remove()
    assert not window.version and not window.home.exists() and window.pill.text() == "Not installed"
    window.close()


def test_the_steam_link(qapp, folders):
    """The info symbol under the games (owner, 18-11-2026, in place of the line of text): a click shows what the
    boxes and Start game do, and Steam in it is a link the app opens itself."""
    import re
    opened = []
    window = _window(folders, open_url=lambda url: opened.append(url) or True)
    assert not hasattr(window, "steam_hint")
    window.show()
    window.steam_info.click()
    label = window.steam_info.popup.findChild(QLabel)
    assert re.sub(r"<[^>]+>", "", label.text()) == (
        "A checkmark before a game adds the game to Steam. Screen setting sets how it fills the screen. When you "
        "click Start in Steam, the game starts from Steam. Start game starts it directly, without Steam.")
    assert ">Steam</a>" in label.text() and not label.openExternalLinks()
    label.linkActivated.emit("steam://open/games")
    assert opened == ["steam://open/games"] and "Steam was opened." in window.output.toPlainText()
    window.close()


def test_steam_added_and_taken_out(qapp, folders, tmp_path, monkeypatch):
    _install(folders["home"])
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    closed = []
    window = _window(folders, closed=closed)
    window.table.item(1, 0).setCheckState(Qt.CheckState.Checked)
    assert window.steam_button.isEnabled()
    add, remove = window.steam_plan()
    assert [g.title for g in add] == ["Two"] and remove == []
    window.on_update_steam()
    _wait(window, qapp)
    assert closed == [1] and window.running.text().startswith("1 game(s) in Steam")
    assert list(shortcuts.in_steam(folders["steam_dir"]).values()) == ["[PS5] Two"]
    assert window.steam_box.value.text() == "1" and window.table.item(1, 0).checkState() == Qt.CheckState.Checked
    window.table.item(1, 0).setCheckState(Qt.CheckState.Unchecked)
    add, remove = window.steam_plan()
    assert add == [] and [g.title for g in remove] == ["Two"]
    window.on_update_steam()
    _wait(window, qapp)
    assert shortcuts.in_steam(folders["steam_dir"]) == {} and "1 taken out" in window.running.text()
    window.close()


def test_a_shortcut_of_a_game_no_longer_found_is_taken_out(qapp, folders):
    _install(folders["home"])
    gone = Game(Path("/old/games/gone/eboot.bin"), "Gone")
    steam.write_shortcuts(folders["steam_dir"], shortcuts.changes([gone], [], Path("/i.png"), {},
                                                                  art=False))
    window = _window(folders)
    add, remove = window.steam_plan()
    assert add == [] and [(str(g.eboot), g.title) for g in remove] == [(str(gone.eboot), "[PS5] Gone")]
    assert window.steam_button.isEnabled()
    window.close()


def test_games_in_steam_need_kyty(qapp, folders, tmp_path):
    window = _window(folders)
    window.table.item(0, 0).setCheckState(Qt.CheckState.Checked)
    window.on_update_steam()
    assert "Install KytyPS5 first" in window.running.text() and not window.worker.running
    window.close()


def test_no_steam(qapp, folders, tmp_path, monkeypatch):
    _install(folders["home"])
    monkeypatch.setattr(steam, "find_steam", lambda: None)                       # None: looked up, and not found
    window = _window({**folders, "steam_dir": None})
    window.table.item(0, 0).setCheckState(Qt.CheckState.Checked)
    assert not window.steam_button.isEnabled() and "never started" in window.steam_button.toolTip()
    window.close()


def test_the_look_in_the_suites_accent(qapp, folders):
    """BC-250 RPCS3 Manager's design (owner, 07-11-2026): the Refresh pill and the boxes in the header, the action pills
    under the header's, a third of the width each, the tabs."""
    _install(folders["home"])
    window = _window(folders)
    OUTLINE, THEME = style.OUTLINE, style.THEME             # silver, the managers' black design
    assert style.ACCENT in window.styleSheet()
    assert window.covers_button.property("primary") is None and window.steam_button.property("primary")
    assert style.ACCENT in window.emulator_box.styleSheet() and style.ACCENT in window.refresh_pill.styleSheet()
    assert [(p.value.text(), p.caption.text()) for p in window.actions] == [("Games", "Uninstall")]
    assert [(p.value.text(), p.caption.text()) for p in window.header_pills[1:3]] == [
        ("KytyPS5", "Install"), ("KytyPS5", "Uninstall")]
    for pill in (*window.header_pills, *window.actions):
        sheet = pill.styleSheet()                       # the accent's left edge only, also under the mouse
        # After core's own hover rule, which outlines all round in silver
        assert sheet.rfind(f"border-color:{THEME.edge}; border-left-color:{style.ACCENT}") > sheet.find(OUTLINE) >= 0
        assert style.HOVER_SHEEN in sheet and style.ACCENT_TINT not in sheet
    assert "QTabBar::tab" in window.styleSheet() and "QComboBox" in window.styleSheet()
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == ["Your games", "Start game",
                                                                            "Start in Steam", "Memory cards",
                                                                            "View logs", "Clear logs"]
    window.show()
    qapp.processEvents()
    third = window.centralWidget().width() // 3
    assert all(abs(p.width() - third) < 12 for p in window.actions)               # the last third empty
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
    assert lines[-1].endswith(" ERROR Steam was not changed: no Steam") and style.BAD in window.running.styleSheet()
    assert private(folders["log_path"]) in window.tabs.widget(4).findChildren(QLabel)[0].text()     # rule 52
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
    its narrowest, and what is in it asks for no more (no Play time: KytyPS5 counts none); the six tabs
    share the whole width, the last one up to the margin, with no line over them; under the header's pills the two
    links alone, in the type of a pill's caption, each still a link."""
    import re
    window = _window(folders)
    window.show()
    qapp.processEvents()
    bar = window.tabs.tabBar()
    assert window.width() == 900 == window.minimumWidth()
    assert window.centralWidget().minimumSizeHint().width() <= 900 and window.height() == 606
    assert window.tabs.tabText(3) == "Memory cards" and window.saves_tab.index == 3    # a tab that is a button
    assert window.tabs.tabText(4) == "View logs" and window.tabs.widget(4) is window.log_page
    assert not hasattr(window, "settings_page") and not hasattr(window, "settings_scroll")    # a button now
    assert not hasattr(window, "time_box")
    assert bar.count() == 6 and len({bar.tabRect(i).width() for i in range(6)}) <= 2    # equal but for a pixel
    assert not bar.drawBase()
    assert bar.tabRect(0).left() <= 1 and abs(bar.tabRect(5).right() - (window.tabs.width() - 1)) <= 1
    # The version and the two links behind the info symbol, in silver (owner, 06-12-2026)
    lines = re.sub(r"<(?!br>)[^>]+>", "", window.about.text_).split("<br>")
    assert lines == [APP_NAME, f"Version {__version__}", "KytyPS5's release notes · Wiki"]
    assert f"href='{emulator.RELEASE_PAGE}'" in window.about.text_ and style.SILVER in window.about.text_
    assert window.about.width() == 28 and window.about.border() == style.SILVER
    assert [label.text() for label in window.record_keys] == [
        "Recording:", "Alt+F8 = 30 fps. Alt+F9 = 60 fps. Alt+F10 = Stop.", "Screenshot:",
        "Alt+F11."]                                                     # under Installed version
    assert all(label.isVisible() for label in window.record_keys)
    window.close()



def test_covers_with_the_suites_key(qapp, folders, monkeypatch, tmp_path):
    """Steam artwork… keeps the suite's key; Update Steam then looks up the game by its title and puts
    SteamGridDB's cover in place of the drawn portrait, and a game in Steam not looked up yet makes the button do
    something again."""
    import json

    from PyQt6.QtGui import QColor, QImage
    from PyQt6.QtWidgets import QInputDialog

    from kytyps5_manager import LOGO_PATH

    picture = QImage(600, 900, QImage.Format.Format_ARGB32)
    picture.fill(QColor("#0000ff"))
    picture.save(str(tmp_path / "blue.png"))
    asked = []

    def get(url: str, headers: dict[str, str]) -> bytes:
        asked.append(url)
        if "search/" in url:
            return json.dumps({"success": True, "data": [{"id": 1, "name": "Two"}]}).encode()
        if "/game/1?" in url:
            return json.dumps({"success": True, "data": [{"score": 1, "mime": "image/png",
                                                          "url": "https://cdn2.steamgriddb.com/x.png"}]}).encode()
        return (tmp_path / "blue.png").read_bytes()
    _install(folders["home"])
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    key = tmp_path / "key"
    window = _window(folders, covers_home=tmp_path / "covers", covers_get=get, covers_key=key)
    row = _titles(window).index("Two")
    window.table.item(row, 0).setCheckState(Qt.CheckState.Checked)
    window.on_update_steam()
    _wait(window, qapp)
    assert asked == [] and not window.steam_button.isEnabled()                  # no key: nothing asked
    monkeypatch.setattr(QInputDialog, "exec", lambda self: (self.setTextValue("0123456789abcdef"), 1)[1])
    window.on_covers()
    assert key.read_text() == "0123456789abcdef\n"
    game = window.games[row]
    assert window.no_cover == {str(game.eboot)} and window.steam_button.isEnabled()
    window.on_update_steam()
    _wait(window, qapp)
    assert window.running.text().startswith("Covers: SteamGridDB had pictures for 1 of 1 game(s).\n1 game(s) in")
    assert asked[0].endswith("search/autocomplete/Two")
    assert not any("heroes/" in url or "logos/" in url for url in asked)       # the portrait alone
    assert "0123456789abcdef" not in window.output.toPlainText()
    name = shortcuts.names([game])[game.eboot]
    number = shortcuts.entry(game, name, LOGO_PATH)["appid"] & 0xFFFFFFFF
    grid = steam.user_folders(folders["steam_dir"])[0] / "grid"
    image = QImage(str(grid / f"{number}p.png"))
    assert image.pixelColor(image.width() // 2, image.height() // 2).name() == "#0000ff"
    assert (grid / f"{number}.png").is_file() and (grid / f"{number}_hero.png").is_file()     # drawn by the app
    assert window.no_cover == set() and not window.steam_button.isEnabled()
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
    assert "One" not in [window.table.item(r, 1).text() for r in range(window.table.rowCount())]
    window.close()


def test_start_game_starts_the_chosen_game_directly(qapp, folders):
    """Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode with what the game's
    shortcut in Steam gives it, not through Steam, and waits until KytyPS5 runs; a game need not be in Steam."""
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


def test_start_in_steam_starts_the_chosen_game_through_steam(qapp, folders, monkeypatch):
    """The Start in Steam tab (Start game until 29-11-2026), a tab that is a button: a click starts the game chosen
    under Your games through Steam, by its shortcut's number, and the open tab stays open. Without a chosen game, or
    with one that is not in Steam yet, it says what to do first and starts nothing."""
    _install(folders["home"])
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    opened = []
    window = _window(folders, open_url=lambda url: opened.append(url) or True)
    tabs, start = window.tabs, window.steam_tab.index
    assert start == 2 and tabs.tabText(start) == "Start in Steam" and "Steam" in tabs.tabToolTip(start)
    window.table.clearSelection()
    tabs.tabBarClicked.emit(start)                                           # no game chosen
    assert opened == [] and window.running.text().startswith("Choose a game under Your games first")
    window.table.selectRow(1)
    title = window.chosen().title
    tabs.tabBarClicked.emit(start)                                           # chosen, but not in Steam yet
    assert opened == [] and window.running.text() == (f"{title} is not in Steam yet: check it and press Update Steam "
                                                      "first.")
    window.table.item(1, 0).setCheckState(Qt.CheckState.Checked)
    window.on_update_steam()
    _wait(window, qapp)
    window.table.selectRow(1)
    (name,) = shortcuts.in_steam(folders["steam_dir"]).values()
    tabs.setCurrentIndex(4)
    tabs.tabBarClicked.emit(start)                                           # a click on the tab
    tabs.setCurrentIndex(start)                                              # as the click goes on to select it
    assert window.running.text().startswith(f"Starting {title} through Steam")      # off the window's thread
    _wait(window, qapp)
    assert opened == [steam.play_url(steam.appid(shortcuts.entry(window.chosen(), name, Path("/i.png"))["Exe"], name))]
    assert opened[0].startswith("steam://rungameid/")
    assert window.running.text() == f"{title} runs, started through Steam."
    assert tabs.currentIndex() == 4                                          # View logs is still open
    window.table.selectRow(1)
    window.open_url = lambda url: False
    window.on_start_in_steam()
    _wait(window, qapp)
    assert window.running.text() == f"{title} was not started: Windows could not open the game's address in Steam."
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


def test_start_in_steam_waits_for_a_steam_that_does_not_run(qapp, folders, monkeypatch):
    """Start in Steam with Steam closed (owner, 20-11-2026, first in BC-250 shadPS4 Manager: Steam came up and the game never
    started, while the line said it did): Steam is started and waited for before the game's address is given, and
    what went wrong is said. While KytyPS5 runs, no second one is started."""
    _install(folders["home"])
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    opened, ran, ready = [], [], iter([False, False, True])
    window = _window(folders, open_url=lambda url: opened.append(url) or True,
                     steam_play=lambda url, open_url, started: steam.play(
                         url, open_url, lambda: bool(opened), run=ran.append, running=lambda: False,
                         ready=lambda: next(ready), sleep=lambda seconds: None))
    window.table.item(0, 0).setCheckState(Qt.CheckState.Checked)
    window.on_update_steam()
    _wait(window, qapp)
    window.table.selectRow(0)
    title = window.chosen().title
    window.on_start_in_steam()
    _wait(window, qapp)
    assert ran == [steam.start_command()] and len(opened) == 1
    assert window.running.text() == f"{title} runs, started through Steam."

    def never(url, open_url, started):
        raise steam.SteamError("Steam did not start within 120 seconds.")
    window.steam_play = never
    window.table.selectRow(0)
    window.on_start_in_steam()
    _wait(window, qapp)
    assert window.running.text() == f"{title} was not started: Steam did not start within 120 seconds."
    window.kyty_running = lambda: True
    window.table.selectRow(0)
    window.on_start_in_steam()
    assert window.running.text() == "KytyPS5 is running. Close it first, then start the game."
    window.close()


def test_a_game_in_steam_more_than_once_is_said_and_update_steam_leaves_one(qapp, folders, monkeypatch):
    """Owner, 20-11-2026 (first in BC-250 shadPS4 Manager: "multiple entries for the same game in Steam ... a check for
    that and a feature to fix it"): the window says which game is there more than once, the box's tooltip too, and
    Update Steam, lit for it, leaves one shortcut."""
    _install(folders["home"])
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    window = _window(folders)
    window.table.item(0, 0).setCheckState(Qt.CheckState.Checked)
    window.on_update_steam()
    _wait(window, qapp)
    assert window.doubles == {} and not window.steam_button.isEnabled()
    (path,) = folders["steam_dir"].glob("userdata/*/config/shortcuts.vdf")
    values = steam.read_vdf(path.read_bytes())
    items = list(values["shortcuts"].values())
    ours = next(item for item in items if shortcuts.ours(item))
    lower = {("exe" if k == "Exe" else "launchoptions" if k == "LaunchOptions" else k): v for k, v in ours.items()}
    path.write_bytes(steam.write_vdf({"shortcuts": {str(n): i for n, i in enumerate([*items, lower])}}))
    window.refresh()
    title = window.games[0].title
    assert list(window.doubles.values()) == [1]
    assert window.running.text() == f"In Steam more than once: {title} (2 times). Update Steam leaves one of each."
    assert window.table.item(0, 0).toolTip() == "In Steam 2 times: Update Steam leaves one"
    assert window.steam_button.isEnabled() and window.steam_box.value.text() == "1"
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: (asked.append(a[2]),
                                                                  QMessageBox.StandardButton.Yes)[1])
    window.on_update_steam()
    _wait(window, qapp)
    assert "1 double shortcut(s) taken out" in asked[0]
    left = [i for i in steam.read_vdf(path.read_bytes())["shortcuts"].values() if shortcuts.ours(i)]
    assert len(left) == 1 and window.doubles == {} and not window.steam_button.isEnabled()
    assert window.table.item(0, 0).toolTip() == "In Steam"
    window.close()


def test_the_steam_state_follows_the_sign_in(qapp, folders, monkeypatch):
    """Steam in the title row (owner, 22-11-2026), a round symbol since 06-12-2026: green while Steam runs and is
    signed in, orange otherwise, looked at again with the controller."""
    import kytyps5_manager.main_window as module
    signed = [False]
    monkeypatch.setattr(module.steam, "signed_in", lambda folder: signed[0])
    window = _window(folders)
    assert window.steam_state.colour() == style.BAD and window.steam_state.kind == "bad"
    assert window.steam_state.toolTip() == "Steam not signed in\n" + module.STEAM_OFF
    assert window.pill.name == "KytyPS5" and window.controller.name == "Controller"
    signed[0] = True
    window.show_steam()
    assert window.steam_state.kind == "ok" and window.steam_state.toolTip() == "Steam signed in\n" + module.STEAM_ON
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
                 and buttons.itemAt(i).widget() is not window.steam_info)
    assert buttons.indexOf(window.exit_button) == first
    assert buttons.indexOf(window.exit_button) < buttons.indexOf(window.covers_button)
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


def test_each_games_screen_setting(qapp, folders, monkeypatch):
    """The Screen setting column: full screen until another is chosen, kept in the app's settings per game, on Start
    game's line at once and on a game in Steam's with Update Steam, which lights up for it."""
    _install(folders["home"])
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    started: list[list[str]] = []
    window = _window(folders, game_start=started.append)
    box = window.table.cellWidget(0, 5)
    assert [box.itemText(i) for i in range(box.count())] == ["Full screen", "Window 1280x720"]
    assert box.currentData() == screen.FULL and window.screen_of(window.games[0]) == screen.FULL
    window.table.item(0, 0).setCheckState(Qt.CheckState.Checked)
    window.on_update_steam()
    _wait(window, qapp)
    assert not window.steam_button.isEnabled() and window.old_lines == set()
    game = window.games[0]
    window.table.cellWidget(0, 5).setCurrentIndex(1)
    assert window.screen_of(game) == screen.WINDOW
    assert window.running.text() == "One: Window 1280x720. Click Update Steam to give the game in Steam the same."
    assert window.old_lines == {str(game.eboot)} and window.steam_button.isEnabled()
    window.table.selectRow(0)
    window.kyty_running = lambda: bool(started)
    window.on_start_game()
    _wait(window, qapp)
    assert started[0][-6:] == ["--game", str(game.folder), "--screen-width", "1280", "--screen-height", "720"]
    window.on_update_steam()
    _wait(window, qapp)
    (item,) = [i for i in steam.shortcuts(folders["steam_dir"]) if shortcuts.ours(i)]
    assert item["LaunchOptions"].endswith(f'--game "{game.folder}" --screen-width 1280 --screen-height 720')
    assert window.old_lines == set() and not window.steam_button.isEnabled()
    assert window.table.cellWidget(0, 5).currentData() == screen.WINDOW           # kept over a refresh
    window.table.cellWidget(1, 5).setCurrentIndex(1)                              # a game that is not in Steam
    assert window.running.text() == "Two: Window 1280x720."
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
