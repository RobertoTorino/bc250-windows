# SPDX-License-Identifier: GPL-3.0-or-later
"""The dashboard: the development apps of the checkout as tiles, the suite's tools after them, and what a click
does."""

from __future__ import annotations

import sys

import pytest

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage

from bc250_core import SUITE_MANUAL_URL
from nexus_dashboard import APP_NAME, CHECKOUT, LOGO_PATH, checkout, main_window
from nexus_dashboard.main_window import MainWindow


def test_the_icons_are_nexus_at_512_and_128_px():
    assert LOGO_PATH.name == "nexus-dashboard.webp"
    assert QImage(str(LOGO_PATH)).size().width() == 512
    assert QImage(str(LOGO_PATH.with_name("nexus-dashboard-128.png"))).size().width() == 128


def test_the_checkout_is_the_suite_with_its_development_apps(monkeypatch):
    monkeypatch.setattr(checkout, "WINDOWS", False)
    assert checkout.suite_name(CHECKOUT) == "BC250 Windows Suite"
    apps = checkout.dev_apps(CHECKOUT)
    assert [app.key for app in apps] == ["nrt", "deps", "flight", "garbage", "itests", "marketing",
                                          "studio", "sounds", "text", "textcheck"]   # the release tool, then by name
    assert [app.name for app in apps] == ["Nexus Release Tool", "Nexus Dependencies for Windows",
                                          "Nexus Flight Recorder", "Nexus Garbage Remover", "Nexus Installer Tests",
                                          "Nexus Marketing for Windows", "Nexus Remix Studio", "Nexus Sound Lab",
                                          "Nexus TTS", "Nexus Text Check for Windows"]
    assert all(app.icon is not None and app.icon.is_file() for app in apps)
    assert all(app.script.is_file() for app in apps)
    assert apps[1].log.name == "deps.log"


def test_the_window_lists_the_apps_then_the_suites_tools(qapp, monkeypatch):
    monkeypatch.setattr(checkout, "WINDOWS", False)
    monkeypatch.setattr(main_window, "WINDOWS", False)
    window = MainWindow()

    assert window.windowTitle() == APP_NAME
    names = [window.tiles.item(i).text() for i in range(window.tiles.count())]
    assert names == ["Nexus Release Tool", "Nexus Dependencies for Windows", "Nexus Flight Recorder",
                     "Nexus Garbage Remover", "Nexus Installer Tests", "Nexus Marketing for Windows",
                     "Nexus Remix Studio", "Nexus Sound Lab", "Nexus TTS", "Nexus Text Check for Windows",
                     "Portal video tour", "Apps video tour", "Convert icons", "Close issues"]
    enabled = [bool(window.tiles.item(i).flags() & Qt.ItemFlag.ItemIsEnabled) for i in range(window.tiles.count())]
    assert enabled == [True] * 14
    window.close()


def test_on_windows_an_app_without_run_ps1_and_the_tours_are_off(qapp, monkeypatch):
    """On Windows an app starts with its run.ps1: one without it is off and says so. The tours' scripts are bash
    scripts, so they are off too. Convert icons and Close issues run with Python and stay on."""
    monkeypatch.setattr(checkout, "WINDOWS", True)
    monkeypatch.setattr(main_window, "WINDOWS", True)
    window = MainWindow()

    tips = {window.tiles.item(i).text(): window.tiles.item(i).toolTip() for i in range(window.tiles.count())}
    enabled = {window.tiles.item(i).text() for i in range(window.tiles.count())
               if window.tiles.item(i).flags() & Qt.ItemFlag.ItemIsEnabled}
    assert enabled == {"Nexus Sound Lab", "Convert icons", "Close issues"}
    assert tips["Nexus Release Tool"] == "Nexus Release Tool has no run.ps1 for this system."
    assert tips["Portal video tour"] == tips["Apps video tour"] == "The video tours are recorded on Linux."
    window.close()


def test_a_click_on_an_app_starts_it_and_says_so(qapp, tmp_path):
    started = []
    window = MainWindow(starter=lambda app: started.append(app.key))
    tiles = {window.tiles.item(i).text(): window.tiles.item(i) for i in range(window.tiles.count())}

    window.click(tiles["Nexus Release Tool"].data(Qt.ItemDataRole.UserRole))
    window.click(tiles["Nexus Installer Tests"].data(Qt.ItemDataRole.UserRole))
    window.click(tiles["Nexus Dependencies for Windows"].data(Qt.ItemDataRole.UserRole))

    assert started == ["nrt", "itests", "deps"]
    assert "Nexus Release Tool" in window.output.toPlainText() and "started from" in window.output.toPlainText()

    def refuse(app):
        raise OSError("no bash")
    window.starter = refuse
    window.click(tiles["Nexus Release Tool"].data(Qt.ItemDataRole.UserRole))
    assert "could not start (no bash)" in window.output.toPlainText()
    window.close()


def test_a_click_on_a_tool_opens_its_dialog_on_the_suite(qapp, monkeypatch):
    opened = []
    for name in ("PortalTourDialog", "AppsTourDialog", "IconsDialog"):
        monkeypatch.setattr(main_window, name, lambda *args, _name=name: type(
            "Fake", (), {"exec": lambda self: opened.append((_name, args[:-1]))})())
    window = MainWindow()
    tiles = {window.tiles.item(i).text(): window.tiles.item(i) for i in range(window.tiles.count())}
    for name in ("Portal video tour", "Apps video tour", "Convert icons"):
        tile = tiles[name].data(Qt.ItemDataRole.UserRole)
        tile.off = ""                                    # whatever the system: the dialogs are what is tested
        window.click(tile)

    suite = CHECKOUT
    assert opened == [("PortalTourDialog", (suite, window.open_file)), ("AppsTourDialog", (suite, window.open_file)),
                      ("IconsDialog", (CHECKOUT,))]
    window.close()


def test_a_checkout_without_tools_or_apps(qapp, tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "dev").mkdir()
    window = MainWindow(tmp_path)
    assert window.apps == []
    assert [window.tiles.item(i).text() for i in range(window.tiles.count())] == ["Portal video tour",
                                                                                  "Apps video tour", "Convert icons",
                                                                                  "Close issues"]
    assert all(not window.tiles.item(i).flags() & Qt.ItemFlag.ItemIsEnabled for i in range(3))
    assert window.tiles.item(3).flags() & Qt.ItemFlag.ItemIsEnabled          # the repository's
    assert window.local_apps.count() == 0
    window.close()


def test_start_runs_the_apps_script_in_its_folder_with_a_log(tmp_path, monkeypatch):
    app = checkout.DevApp(tmp_path / "x", "nexus-x", "X", None)
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "run.sh").write_text("echo hello $1\n", encoding="utf-8")
    monkeypatch.setattr(checkout, "LOG_DIR", tmp_path / "logs")

    process = checkout.start(app, ("--fix",))
    process.wait(10)

    assert process.returncode == 0
    assert (tmp_path / "logs" / "x.log").read_text(encoding="utf-8") == "hello --fix\n"


@pytest.mark.skipif(sys.platform != "win32", reason="PowerShell, on Windows")
def test_start_runs_the_apps_powershell_script_on_windows(tmp_path, monkeypatch):
    """The script really runs: PowerShell started without a console (DETACHED_PROCESS) quit at once with code 0."""
    app = checkout.DevApp(tmp_path / "x", "nexus-x", "X", None)
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "run.ps1").write_text("Write-Output \"hello $($args[0])\"\nexit 3\n", encoding="utf-8")
    monkeypatch.setattr(checkout, "LOG_DIR", tmp_path / "logs")

    process = checkout.start(app, ("--fix",))
    process.wait(30)

    assert process.returncode == 3
    assert (tmp_path / "logs" / "x.log").read_text(encoding="utf-8").strip() == "hello --fix"


def test_the_logs_are_in_the_suites_folder_on_windows(monkeypatch, tmp_path):
    """%LOCALAPPDATA%\\bc250-windows-suite\\nexus-dashboard-windows on Windows (workspace rule 52), the cache folder
    elsewhere."""
    import importlib

    from bc250_core import platform
    monkeypatch.setattr(platform, "WINDOWS", True)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    try:
        windows = importlib.reload(checkout)
        assert windows.LOG_DIR == tmp_path / "Local" / "bc250-windows-suite" / "nexus-dashboard-windows" / "apps"
    finally:
        monkeypatch.undo()
        importlib.reload(checkout)



def test_a_second_launch_opens_no_window(qapp, monkeypatch):
    """A double-click on the Desktop icon starts the app twice: the second launch hands over to the first."""
    import nexus_dashboard.__main__ as entry
    asked = []
    monkeypatch.setattr(entry, "create_app", lambda *a, **k: qapp)
    monkeypatch.setattr(entry.instance, "already_running", lambda app_id: asked.append(app_id) or True)
    monkeypatch.setattr("sys.argv", ["nexus_dashboard"])
    assert entry.main() == 0 and asked == [entry.APP_ID]


def test_a_click_on_the_header_icon_opens_the_suites_wiki(qapp, monkeypatch):
    opened = []
    monkeypatch.setattr(main_window, "open_url", opened.append)
    window = MainWindow()

    assert window.header.logo.cursor().shape() == Qt.CursorShape.PointingHandCursor
    window.header.logo.clicked.emit()

    assert opened == [SUITE_MANUAL_URL] and window.header.logo.toolTip() == "Open the BC250 Windows Suite's wiki"
    window.close()
