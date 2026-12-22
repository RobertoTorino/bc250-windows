# SPDX-License-Identifier: GPL-3.0-or-later
"""The window against temporary folders, with every question answered by the test: the three pages, HelixSR into a game
and out again, where it goes in, a game started through Steam, the older games, and the setup with a fake release."""

from __future__ import annotations

import sys
import time
from pathlib import Path
from unittest import mock

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QLabel

from bc250_core import upstream
from upscaler import acquire, backend, main_window
from upscaler.acquire import ReleaseInfo, UpdateStatus
from upscaler.main_window import GAMES, INSTALLED, SETUP, WARN, MainWindow
from tests.conftest import FAKE_GAME_DLL, HLX
from tests.test_games import NEWER_DLL, dll_of, newer_payload


class Answers:
    """Stands in for the dialogs: *yes* is the answer to every question, and what was asked and told is kept."""

    def __init__(self):
        self.yes, self.asked, self.told = True, [], []

    def confirm(self, _window, question, facts, _yes, _no="Cancel") -> bool:
        self.asked.append(f"{question}\n{facts}")
        return self.yes

    def ask(self, dialog) -> int:
        self.told.append(f"{dialog.windowTitle()}\n{dialog.findChild(QLabel).text()}")
        return 1


@pytest.fixture
def answers():
    return Answers()


@pytest.fixture(autouse=True)
def nothing_outside():
    """No Steam of this PC, no running game, and nothing starts; a test that wants them sets them itself."""
    with mock.patch.object(backend, "steam_libraries", return_value=[]), \
            mock.patch.object(backend, "game_running", return_value=False), \
            mock.patch.object(main_window.os, "startfile", create=True) as started:
        yield started


@pytest.fixture
def library(tmp_path, game):
    """A Steam library with SomeGame, which has FSR 3.1, Plain, which has not, and a folder of Steam's own."""
    steamapps = tmp_path / "steamapps"
    (steamapps / "common" / "Plain").mkdir()
    (steamapps / "common" / "Steamworks Shared").mkdir()
    for app_id, folder in ((42, "SomeGame"), (43, "Plain")):
        (steamapps / f"appmanifest_{app_id}.acf").write_text(f'"appid" "{app_id}"\n"installdir" "{folder}"\n',
                                                             encoding="utf-8")
    with mock.patch.object(backend, "steam_libraries", return_value=[steamapps]):
        yield steamapps


def scanned(qapp, window) -> None:
    end = time.monotonic() + 10
    while window.scanner is not None and time.monotonic() < end:
        qapp.processEvents()
        time.sleep(0.005)
    assert window.scanner is None, "the game scan did not finish"


@pytest.fixture
def make(qapp, tmp_path, answers):
    made = []

    def window(payload_dir: Path) -> MainWindow:
        made.append(MainWindow(payload_dir, tmp_path / "deployments.json", tmp_path / "work", tmp_path / "HelixSR",
                               check_updates=False, ask=answers.ask, confirm=answers.confirm))
        scanned(qapp, made[-1])
        return made[-1]

    yield window
    for each in made:
        each.worker = None
        each.close()


@pytest.fixture
def window(make, library, payload):
    return make(payload)


def row(table, number: int) -> list[str]:
    return [table.item(number, x).text() for x in range(table.columnCount())]


def color(table, number: int, column: int) -> str:
    return table.item(number, column).foreground().color().name()


def texts(menu) -> list[str]:
    return [action.text() for action in menu.actions()]


def pick(menu, text: str) -> None:
    next(action for action in menu.actions() if action.text() == text).trigger()
    menu.close()


def release(version: str, **more) -> ReleaseInfo:
    return ReleaseInfo(version, f"v{version}", "u", "2030-01-02", "x.zip", "https://x/z.zip", 295_000_000, **more)


# ------------------------------------------------------------------------------------------ the pages
def test_the_three_pages(window):
    assert [page.name for page in window.pages] == ["Games", "Installed", "Setup"]
    for number in (GAMES, INSTALLED, SETUP):
        window.open_page(number)
        window.look()
    assert window.title.text() == "Win Upscaler Manager"            # the header holds nothing else


def test_the_info_text_names_the_users_folders_by_their_names(tmp_path, monkeypatch):
    """The privacy rule (owner, 03-11-2026): %LOCALAPPDATA% and %APPDATA%, never the user's name."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    text = main_window.about_text(tmp_path / "Local" / "payload", tmp_path / "Roaming" / "deployments.json",
                                  tmp_path / "Local" / "work", tmp_path / "Local" / "HelixSR")
    assert str(tmp_path) not in text and text.count("%LOCALAPPDATA%") == 3 and "%APPDATA%" in text


def test_without_steam_and_without_helixsr(make, tmp_path):
    w = make(tmp_path / "nothing")
    assert "No Steam library" in w.hint and not w.run_button.isEnabled() and not w.install_button.isEnabled()
    assert w.other_button.isEnabled()
    w.open_page(INSTALLED)
    assert w.hint == "HelixSR is in no game yet."
    assert not any(b.isEnabled() for b in (w.update_button, w.remove_button, w.open_button, w.forget_button))
    w.open_page(SETUP)
    assert (w.here_box.value, w.here_box.color) == ("None", WARN)
    assert w.network_box.value == "Not built" and w.vulkan_box.value == "None" and w.latest_box.value == "—"
    assert w.text.toPlainText().startswith("HelixSR is not on this PC yet.")


# ------------------------------------------------------------------------------------------ Games
def test_the_games_with_fsr_come_first(window, game):
    """Steam's own folders are left out, and the games without FSR 3.1 are muted, with HelixSR Scaler."""
    assert row(window.games, 0) == ["SomeGame", "Not installed", "FSR 3.1 DLL"]
    assert row(window.games, 1) == ["Plain", "Not installed", "HelixSR Scaler"] and window.games.rowCount() == 2
    assert color(window.games, 1, 0) != color(window.games, 0, 0)
    window.games.choose(window.games.keys[1])
    assert window.way_button.text() == "HelixSR Scaler"
    assert not window.install_button.isEnabled() and "network" in window.install_button.toolTip()


def test_install_and_remove(qapp, window, game, answers):
    target = dll_of(game)
    answers.yes = False
    window.install_button.click()
    assert target.read_bytes() == FAKE_GAME_DLL and not window.store.items      # Cancel changes nothing
    answers.yes = True
    window.install_button.click()
    assert target.read_bytes() == HLX and window.store.find(target) is not None
    assert "choose AMD FSR" in window.said
    scanned(qapp, window)
    assert row(window.games, 0)[1] == "HelixSR 3.4.1"
    assert not window.install_button.isEnabled() and window.run_button.isEnabled()

    window.open_page(INSTALLED)
    assert row(window.installed, 0) == ["SomeGame", "In place", "3.4.1", "FSR 3.1 DLL"]
    window.remove_button.click()
    assert target.read_bytes() == FAKE_GAME_DLL and not window.store.items and window.installed.rowCount() == 0
    scanned(qapp, window)
    assert row(window.games, 0)[1] == "Not installed"


def test_run_a_game(qapp, window, game, answers, nothing_outside):
    """HelixSR goes in first, asked for only the first time. Nothing changes while the game runs."""
    target, started = dll_of(game), nothing_outside
    window.run_button.click()
    assert len(answers.asked) == 1 and target.read_bytes() == HLX
    started.assert_called_once_with("steam://rungameid/42")
    scanned(qapp, window)

    target.write_bytes(FAKE_GAME_DLL)                       # a game update put its own DLL back
    window.read_again()
    scanned(qapp, window)
    assert row(window.games, 0)[1] == "The game put its own DLL back" and color(window.games, 0, 1) == WARN.lower()
    started.reset_mock()
    with mock.patch.object(backend, "game_running", return_value=True):
        window.run_button.click()
    assert "is running" in answers.told[-1] and not started.called and target.read_bytes() == FAKE_GAME_DLL
    window.run_button.click()                               # put back without a question
    assert len(answers.asked) == 1 and started.called and target.read_bytes() == HLX
    assert backend.original_path(target).read_bytes() == FAKE_GAME_DLL


def test_enter_on_a_game_goes_to_its_button(window):
    """A controller's A is Enter in a list: it starts nothing by itself."""
    window.resize(1280, 720)
    window.show()
    window.games.setFocus()
    QTest.keyClick(window.games, Qt.Key.Key_Return)
    assert window.focusWidget() is window.run_button and not window.store.items


def test_which_dll(qapp, window, game):
    """A game with several DLLs: the usual ones, or only the one chosen."""
    other = game / "Launcher" / backend.FIDELITYFX_DLL
    other.parent.mkdir()
    other.write_bytes(FAKE_GAME_DLL)
    window.read_again()
    scanned(qapp, window)
    menu = window.open_ways()
    only = f"Only {other.relative_to(game)}"
    assert texts(menu)[0] == "FSR 3.1 DLL" and only in texts(menu) and texts(menu)[-1] == "HelixSR Scaler"
    pick(menu, only)
    window.install_button.click()
    assert other.read_bytes() == HLX and dll_of(game).read_bytes() == FAKE_GAME_DLL


def test_helixsr_that_is_not_on_the_list_can_be_taken_out(qapp, window, game, payload):
    backend.deploy(dll_of(game), payload)
    window.read_again()
    scanned(qapp, window)
    pick(window.open_ways(), "Take HelixSR out")
    assert dll_of(game).read_bytes() == FAKE_GAME_DLL
    scanned(qapp, window)
    assert "Take HelixSR out" not in texts(window.open_ways())


def test_helixsr_scaler(qapp, window, answers, library, nothing_outside):
    plain = library / "common" / "Plain"
    record = plain / backend.SCALER_RECORD

    def install(folder, payload_dir):
        record.write_text("x")
        (folder / backend.NGX_DLL).parent.mkdir(exist_ok=True)
        (folder / backend.NGX_DLL).write_bytes((backend.scaler_release(payload_dir) / backend.NGX_DLL).read_bytes())
        return {"ok": True, "game": {"exe_folder": str(folder)}, "messages": ["Installed as dxgi.dll"]}

    with mock.patch.object(backend, "scaler_ready", return_value=True), \
            mock.patch.object(backend, "network_embedded", return_value=True), \
            mock.patch.object(backend, "scaler_install", side_effect=install), \
            mock.patch.object(backend, "scaler_remove", return_value={"ok": True}) as removed:
        window.refresh()
        window.games.choose(plain)
        window.install_button.click()
        assert "choose DLSS" in answers.told[-1] and "Installed as dxgi.dll" in answers.told[-1]
        assert window.store.find(plain).target == str(plain)
        scanned(qapp, window)
        assert row(window.games, 1) == ["Plain", "HelixSR Scaler 3.4.1", "HelixSR Scaler"]
        window.run_button.click()                           # in place: it only starts
        nothing_outside.assert_called_once_with("steam://rungameid/43")
        assert row(window.installed, 0)[1:] == ["In place", "3.4.1", "HelixSR Scaler"]
        window.remove_button.click()
        assert removed.call_args.args[0] == plain and not window.store.items


def test_a_game_from_another_folder(qapp, window, make, tmp_path, payload):
    """Listed and chosen, not started by the app, and there again the next time."""
    folder = tmp_path / "Elsewhere"
    folder.mkdir()
    (folder / backend.UPSCALER_DLL).write_bytes(FAKE_GAME_DLL)
    window.add_folder(folder)
    scanned(qapp, window)
    assert window.games.chosen() == folder and window.install_button.isEnabled()
    assert not window.run_button.isEnabled() and "Not a Steam game" in window.run_button.toolTip()
    window.settings.sync()
    assert folder in make(payload).scans


# ------------------------------------------------------------------------------------------ Installed
def test_update_older_games(qapp, window, game, payload, answers):
    target = dll_of(game)
    window.install()
    assert not window.update_button.isEnabled() and window.update_button.caption == "No older games"
    newer_payload(payload)
    window.read_again()
    scanned(qapp, window)
    assert row(window.games, 0)[1] == "HelixSR 3.4.1, older"
    assert row(window.installed, 0)[1] == backend.OLDER and window.update_button.caption == "1 older game"
    answers.yes = False
    window.update_older(ask=True)                           # after a build: only when agreed
    assert target.read_bytes() == HLX
    with mock.patch.object(backend, "game_running", return_value=True):
        window.update_button.click()
    assert "is running" in answers.told[-1] and target.read_bytes() == HLX
    window.update_button.click()
    assert target.read_bytes() == NEWER_DLL and window.store.find(target).helixsr_version == "3.5.0"
    assert not window.update_button.isEnabled()


def test_forget_leaves_the_game_alone(window, game):
    window.install()
    window.forget_button.click()
    assert not window.store.items and dll_of(game).read_bytes() == HLX


# ------------------------------------------------------------------------------------------ Setup
def test_a_newer_release(window):
    """The box says so, and the portal's notice gets it. A failed check changes nothing there."""
    window.open_page(SETUP)
    window.updates_checked({"helixsr": UpdateStatus("HelixSR", "3.4.1", release("9.0.0"))})
    assert (window.latest_box.value, window.latest_box.color) == ("9.0.0", WARN)
    text = window.text.toPlainText()
    assert text.startswith("HelixSR 9.0.0 is out, from 02-01-2030.") and "295 MB" in text
    (outside,) = upstream.read_all()["upscaler"]
    assert (outside.installed, outside.latest, outside.url) == ("3.4.1", "9.0.0", "u")
    assert "Get HelixSR" in outside.action
    window.updates_checked({"helixsr": UpdateStatus("HelixSR", "3.4.1", ReleaseInfo(error="offline"))})
    assert window.latest_box.value == "Unknown" and "offline" in window.text.toPlainText()
    assert "upscaler" in upstream.read_all()
    window.updates_checked({"helixsr": UpdateStatus("HelixSR", "3.4.1", release("3.4.1"), "4.0.0")})
    assert (window.latest_box.value, window.latest_box.color) == ("3.4.1", None) and upstream.read_all() == {}
    assert "HelixSR 4.0.0 is out too" in window.text.toPlainText()


def test_the_switches_are_kept(window, make, payload):
    assert (window.vulkan_button.text(), window.auto_button.text()) == ("Off", "On")
    window.vulkan_button.click()
    window.auto_button.click()
    window.settings.sync()
    again = make(payload)
    assert (again.vulkan_button.text(), again.auto_button.text()) == ("On", "Off")


def test_the_dlss_file(window, tmp_path):
    found = tmp_path / acquire.DLSS_DLL
    found.write_bytes(b"MZ")
    window.dlss_found([found])
    assert window.dlss == found and window.dlss_button.text() == "Your own file"
    pick(window.open_dlss_files(), "From NVIDIA")
    assert window.dlss is None and window.dlss_button.text() == "From NVIDIA"
    window.dlss_found([])
    assert window.dlss is None and "No game in Steam" in window.said


def test_the_setup_builds_and_imports(qapp, make, tmp_path, answers):
    from tests.test_acquire import prepared
    fake, _ = prepared(tmp_path)
    w = make(tmp_path / "payload")
    w.helix_data = tmp_path / "data" / "HelixSR"
    w.open_page(SETUP)
    w.updates_checked({"helixsr": UpdateStatus("HelixSR", "", fake)})
    with mock.patch.object(w, "check_for_updates"), \
            mock.patch.object(acquire.SetupWorker, "_python", return_value=sys.executable):
        w.get_button.click()
        assert w.worker is not None and w.get_button.text() == "Cancel"
        assert not w.import_button.isEnabled() and not w.check_button.isEnabled()
        end = time.monotonic() + 20
        while w.worker is not None and time.monotonic() < end:
            qapp.processEvents()
            time.sleep(0.005)
    assert w.worker is None and not answers.told
    assert w.payload.ready and w.payload.scaler and w.here_box.value == "3.4.1" and w.network_box.value == "Built"
    assert w.get_button.text() == "Get HelixSR" and "HelixSR 3.4.1 is built" in w.text.toPlainText()
    menu = w.open_imports()
    assert texts(menu)[-1] == "The release built on this PC"
    menu.close()
    answers.yes = False
    w.get_button.click()                                    # the same release again: only when agreed
    assert "again" in answers.asked[-1] and w.worker is None


def test_how_far_the_setup_is(window):
    window.set_stage("Downloading HelixSR 3.4.1")
    window.set_progress("a.zip", 30, 100)
    window.set_progress("b.zip", 30, 100)
    assert window.percent == "Downloading, 30 %"
    window.set_stage("Building the network")
    window.append("Compiling shaders, 412 of 664")
    assert window.percent == "Building, 62 %"
    window.append("Step 1 of 3")                            # too coarse to count
    assert window.percent == "Building, 62 %"


def test_closing_stops_the_setup_only_when_agreed(window, answers):
    worker = mock.Mock()
    worker.isRunning.return_value = True
    window.worker, answers.yes = worker, False
    assert not window.close() and not worker.cancel.called
    answers.yes = True
    assert window.close() and worker.cancel.called
