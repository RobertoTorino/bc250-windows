# SPDX-License-Identifier: GPL-3.0-or-later
"""Smoke tests for the window: construct it against temporary paths and drive the pages through their signals,
with QMessageBox answered automatically."""

from __future__ import annotations

import sys
from unittest import mock

import pytest
from PyQt6.QtWidgets import QMessageBox

from upscaler import backend
from upscaler.main_window import MainWindow
from tests.conftest import HLX


@pytest.fixture(autouse=True)
def no_steam():
    """The window reads the Steam libraries of this PC; tests that want some patch them themselves."""
    with mock.patch.object(backend, "steam_libraries", return_value=[]):
        yield


@pytest.fixture
def window(qapp, payload, tmp_path):
    w = MainWindow(payload, tmp_path / "deployments.json", tmp_path / "work", tmp_path / "HelixSR", check_updates=False)
    yield w
    w.close()


def test_pages_render_and_refresh(window):
    for row in range(window.nav.count()):
        window.nav.setCurrentRow(row)
    window.refresh()
    assert window.windowTitle()


def test_only_the_latest_helixsr(window):
    """The latest HelixSR only (owner, 08-12-2026): no helixsr.ini page, no version choice, one pill for the DLL."""
    pages = [window.nav.item(row).text() for row in range(window.nav.count())]
    assert pages == ["Overview", "Setup", "Games", "Deploy", "Help"]
    assert not hasattr(window.setup_page, "version") and not hasattr(window.deploy_page, "mode_folder")
    assert window.overview.dll_pill.text() == "HLX FSR 4"
    assert window.box_payload.value.text() == "3.4.1" and window.box_network.value.text() == "Not built"


def test_deploy_and_remove_through_deploy_page(window, game, payload, tmp_path):
    target = game / "Engine" / "Plugins" / "FSR3" / "ThirdParty" / "Win64" / backend.UPSCALER_DLL
    with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes), \
         mock.patch.object(QMessageBox, "information"), mock.patch.object(QMessageBox, "warning"), \
         mock.patch.object(QMessageBox, "critical"):
        window.deploy_page.scan_requested.emit(game)
        found = backend.find_game_dlls(game, payload)
        window.deploy_page.deploy_requested.emit(found[0], backend.MODE_REPLACE)
        assert target.read_bytes() == HLX
        assert window.store.find(target) is not None
        window.refresh()
        window.deploy_page.remove_requested.emit(backend.find_game_dlls(game, payload)[0], backend.MODE_REPLACE)
        assert target.read_bytes() != HLX
        assert window.store.find(target) is None


def test_setup_page_builds_and_imports(qapp, tmp_path):
    """Setup page -> SetupWorker (fake release over file://) -> payload imported, Overview updated."""
    from PyQt6.QtCore import QEventLoop, QTimer
    from upscaler import acquire
    from upscaler.acquire import UpdateStatus
    from tests.test_acquire import prepared

    release, _ = prepared(tmp_path)
    w = MainWindow(tmp_path / "payload", tmp_path / "dep.json", tmp_path / "work", tmp_path / "data" / "HelixSR",
                   check_updates=False)
    try:
        w._updates_checked({"helixsr": UpdateStatus("HelixSR", "", release)})
        assert w.setup_page.release is release
        with mock.patch.object(w, "check_for_updates"), mock.patch.object(QMessageBox, "critical"), \
                mock.patch.object(acquire.SetupWorker, "_python", return_value=sys.executable):
            w.setup_page.start_requested.emit(None)
            assert w._setup_worker is not None and not w.setup_page.start.isEnabled()
            loop = QEventLoop()
            w._setup_worker.finished_with.connect(lambda *_: QTimer.singleShot(0, loop.quit))
            QTimer.singleShot(20000, loop.quit)
            loop.exec()
        assert w._setup_worker is None
        status = backend.payload_status(tmp_path / "payload")
        assert status.ready and status.scaler and status.version == "3.4.1"
        assert w.setup_page.built is not None and w.setup_page.import_built.isEnabled()
        assert "HelixSR 3.4.1 is built" in w.setup_page.stage.text()
        assert w.box_network.value.text() == "Ready"
    finally:
        w.close()


def test_update_hint_on_overview(window):
    from upscaler.acquire import ReleaseInfo, UpdateStatus
    newer = ReleaseInfo("9.0.0", "v9.0.0", "u", "2030-01-01", "HelixSR-9.0.0.zip", "https://x/z.zip", 10)
    from bc250_core import upstream
    window._updates_checked({"helixsr": UpdateStatus("HelixSR", "3.4.1", newer)})
    assert "9.0.0" in window.overview.update_hint.text() and window.setup_page.helix_pill.text() == "Update"
    assert not hasattr(window.setup_page, "app_pill")                  # the portal updates this app
    # The portal's notice gets it too, and loses it once the payload is the newest.
    (outside,) = upstream.read_all()["upscaler"]
    assert (outside.installed, outside.latest, outside.url) == ("3.4.1", "9.0.0", "u")
    assert "Get HelixSR" in outside.action
    window._updates_checked({"helixsr": UpdateStatus("HelixSR", "3.4.1", ReleaseInfo(error="offline"))})
    assert "upscaler" in upstream.read_all()                                # a failed check changes nothing
    window._updates_checked({"helixsr": UpdateStatus("HelixSR", "3.4.1", ReleaseInfo("3.4.1", "v3.4.1", "u", "d"))})
    assert window.overview.update_hint.text() == "" and window.setup_page.helix_pill.text() == "Up to date"
    assert upstream.read_all() == {}


def test_scan_keeps_steam_selection(window, tmp_path):
    games = [tmp_path / "lib" / "steamapps" / "common" / n for n in ("Alpha", "Beta")]
    window.deploy_page.set_games(games)
    window.deploy_page.games_combo.setCurrentIndex(2)
    assert window.deploy_page.game_dir() == games[1]
    window.deploy_page.scan.click()
    assert window.deploy_page.games_combo.currentIndex() == 2
    window.deploy_page.set_games(list(reversed(games)))
    assert window.deploy_page.games_combo.currentText() == "Beta"


# ------------------------------------------------------------------------------------------ games page
def wait_for_scan(qapp, window, seconds: float = 10) -> None:
    import time
    deadline = time.monotonic() + seconds
    while window._game_scanner is not None and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    assert window._game_scanner is None, "the game scan did not finish"


def test_games_page_runs_a_game_with_helixsr(qapp, payload, game, tmp_path):
    from tests.test_games import dll_of
    from tests.conftest import FAKE_GAME_DLL
    library = tmp_path / "steamapps"
    plain = library / "common" / "Plain"
    plain.mkdir()
    (library / "common" / "Steamworks Shared").mkdir()                    # Steam's own, not a game
    (library / "appmanifest_42.acf").write_text('"appid" "42"\n"installdir" "SomeGame"\n', encoding="utf-8")
    with mock.patch.object(backend, "steam_libraries", return_value=[library]):
        w = MainWindow(payload, tmp_path / "deployments.json", tmp_path / "work", tmp_path / "HelixSR",
                       check_updates=False)
    try:
        wait_for_scan(qapp, w)
        page, target = w.games_page, dll_of(game)
        assert page.rows == [game, plain]                                  # games with FSR 3.1 first
        assert page.table.item(1, 1).text() == "No AMD FSR 3.1 DLL: HelixSR cannot be used"
        page.table.selectRow(1)                                            # grayed out: only the Deploy page
        assert not page.run.isEnabled() and page.open_deploy.isEnabled()
        assert page.table.item(0, 1).text() == "Not installed"
        page.table.selectRow(0)
        assert page.run.isEnabled()
        with mock.patch.object(backend, "game_running", return_value=False), \
                mock.patch("upscaler.main_window.os.startfile") as popen, \
                mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes) as asked:
            page.run.click()
        assert asked.called and target.read_bytes() == HLX and w.store.find(target) is not None
        assert popen.call_args.args[0] == "steam://rungameid/42"
        wait_for_scan(qapp, w)
        assert page.table.item(0, 1).text() == "HelixSR 3.4.1 installed"

        target.write_bytes(FAKE_GAME_DLL)                                  # a game update put its own DLL back
        w._scan_games([game])
        wait_for_scan(qapp, w)
        assert page.scans[game].state()[1] == "The game put its own DLL back"
        page.table.selectRow(0)
        with mock.patch.object(backend, "game_running", return_value=True), \
                mock.patch("upscaler.main_window.os.startfile") as popen, \
                mock.patch.object(QMessageBox, "information") as info:
            page.run.click()                                               # running: nothing changes
        assert info.called and not popen.called and target.read_bytes() == FAKE_GAME_DLL
        with mock.patch.object(backend, "game_running", return_value=False), \
                mock.patch("upscaler.main_window.os.startfile") as popen, \
                mock.patch.object(QMessageBox, "question") as asked:
            page.run.click()                                               # put back without asking
        assert not asked.called and popen.called and target.read_bytes() == HLX
        assert backend.original_path(target).read_bytes() == FAKE_GAME_DLL

        page.table.selectRow(0)
        page.open_deploy.click()
        assert w.nav.currentRow() == w.page_rows[w.deploy_page] and w.deploy_page.game_dir() == game
    finally:
        w.close()


def test_update_older_games_from_the_overview(window, game, payload):
    from tests.test_games import NEWER_DLL, dll_of, newer_payload
    target = dll_of(game)
    with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
        window.deploy_page.deploy_requested.emit(backend.find_game_dlls(game, payload)[0], backend.MODE_REPLACE)
    assert target.read_bytes() == HLX and not window.overview.update_older.isEnabled()
    newer_payload(payload)
    window.refresh()
    assert window.overview.update_older.isEnabled() and window.overview.update_older.text().endswith("(1)")
    with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
        window._update_older(ask=True)                                     # after a build: only when agreed
    assert target.read_bytes() == HLX
    window.overview.update_older.click()
    assert target.read_bytes() == NEWER_DLL and window.store.find(target).helixsr_version == "3.5.0"
    assert not window.overview.update_older.isEnabled()
