# SPDX-License-Identifier: GPL-3.0-or-later
"""The dashboard: the development apps of the checkout as tiles, the suite's tools after them, and what a click
does."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QImage, QKeyEvent

from nexus_dashboard import APP_NAME, CHECKOUT, LOGO_PATH, checkout, main_window
from nexus_dashboard.main_window import MainWindow


def test_the_icons_are_nexus_at_512_and_128_px():
    assert LOGO_PATH.name == "nexus-dashboard.webp"
    assert QImage(str(LOGO_PATH)).size().width() == 512
    assert QImage(str(LOGO_PATH.with_name("nexus-dashboard-128.png"))).size().width() == 128


def test_the_checkout_is_the_suite_with_its_development_apps():
    assert checkout.suite_name(CHECKOUT) == "BC250 Windows Suite"
    apps = checkout.dev_apps(CHECKOUT)
    assert [app.key for app in apps] == ["nrt", "deps", "improvements", "itests", "studio",
                                          "sounds", "text", "textcheck", "website"]   # the release tool, then by name
    assert [app.name for app in apps] == ["Nexus Release Tool", "Nexus Dependencies for Windows",
                                          "Nexus Improvements for Windows", "Nexus Installer Tests",
                                          "Nexus Remix Studio", "Nexus Sound Lab", "Nexus TTS",
                                          "Nexus Text Check for Windows", "Nexus Website for Windows"]
    assert all(app.icon is not None and app.icon.is_file() for app in apps)
    assert all(app.script.name == "run.ps1" and app.script.is_file() for app in apps)
    assert apps[1].log.name == "deps.log"


def test_the_window_lists_the_apps_then_the_suites_tools(qapp):
    window = MainWindow()

    assert window.windowTitle() == APP_NAME
    names = [tile.text() for tile in window.tiles]       # without Nexus and for Windows: the icon says Nexus
    assert names == ["Release Tool", "Dependencies", "Improvements",
                     "Installer Tests", "Remix Studio", "Sound Lab", "TTS", "Text Check", "Website",
                     "Portal video tour", "Apps video tour", "Convert icons"]
    assert window.tiles[1].data.name == "Nexus Dependencies for Windows"        # the messages keep the full name
    assert [tile.isEnabled() for tile in window.tiles] == [True] * 12
    window.close()


def test_an_app_without_run_ps1_is_off(qapp, tmp_path):
    """An app starts with its run.ps1: one without it is off and says so."""
    package = tmp_path / "dev" / "x" / "nexus_x"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text('APP_NAME = "Nexus X"\nAPP_ID = "nexus-x"\n', encoding="utf-8")
    window = MainWindow(tmp_path)
    tips = {tile.data.name: tile.toolTip() for tile in window.tiles}
    enabled = {tile.data.name for tile in window.tiles if tile.isEnabled()}
    assert "Nexus X" not in enabled and tips["Nexus X"] == "Nexus X has no run.ps1 for this system."
    window.close()


def test_a_click_on_an_app_starts_it_and_says_so(qapp, tmp_path):
    started = []
    window = MainWindow(starter=lambda app: started.append(app.key))
    tiles = {tile.data.name: tile for tile in window.tiles}

    tiles["Nexus Release Tool"].click()
    tiles["Nexus Installer Tests"].click()
    tiles["Nexus Dependencies for Windows"].click()

    assert started == ["nrt", "itests", "deps"]
    assert "Nexus Release Tool" in window.output.toPlainText() and "started from" in window.output.toPlainText()

    def refuse(app):
        raise OSError("no powershell")
    window.starter = refuse
    tiles["Nexus Release Tool"].click()
    assert "could not start (no powershell)" in window.output.toPlainText()
    window.close()


def test_a_click_on_a_tool_opens_its_dialog_on_the_suite(qapp, monkeypatch):
    opened = []
    for name in ("PortalTourDialog", "AppsTourDialog", "IconsDialog"):
        monkeypatch.setattr(main_window, name, lambda *args, name=name: type(
            "Fake", (), {"exec": lambda self: opened.append((name, args[0]))})())
    window = MainWindow()
    tiles = {tile.text(): tile for tile in window.tiles}
    for name in ("Portal video tour", "Apps video tour", "Convert icons"):
        window.click(tiles[name].data)
    assert opened == [("PortalTourDialog", CHECKOUT), ("AppsTourDialog", CHECKOUT), ("IconsDialog", CHECKOUT)]
    window.close()


def test_a_checkout_without_tools_or_apps(qapp, tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "dev").mkdir()
    window = MainWindow(tmp_path)
    assert window.apps == []
    assert [tile.text() for tile in window.tiles] == ["Portal video tour", "Apps video tour", "Convert icons"]
    for tile in window.tiles:                                           # no tour scripts, no category icons
        assert not tile.isEnabled()
    assert window.tiles[0].toolTip() == "This checkout has no tools/record-tour.sh."
    assert window.local_apps == []
    window.close()


def test_start_runs_the_apps_script_in_its_folder_with_a_log(tmp_path, monkeypatch):
    """The script really runs: PowerShell started without a console (DETACHED_PROCESS) quit at once with code 0."""
    app = checkout.DevApp(tmp_path / "x", "nexus-x", "X", None)
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "run.ps1").write_text("Write-Output \"hello $($args[0])\"\nexit 3\n", encoding="utf-8")
    monkeypatch.setattr(checkout, "LOG_DIR", tmp_path / "logs")

    process = checkout.start(app, ("--fix",))
    process.wait(30)

    assert process.returncode == 3
    assert (tmp_path / "logs" / "x.log").read_text(encoding="utf-8").strip() == "hello --fix"


def test_the_logs_are_in_the_suites_folder(monkeypatch, tmp_path):
    r"""%LOCALAPPDATA%\bc250-windows-suite\nexus-dashboard-windows (workspace rule 53)."""
    import importlib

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
    assert entry.main() == 0 and asked == [entry.INFO.app_id]


def test_the_info_names_every_development_app():
    for app in checkout.dev_apps(CHECKOUT):
        assert app.name in main_window.ABOUT


def test_the_view_is_the_portals_big_picture(qapp):
    window = MainWindow()
    window.resize(1920, 1080)
    window.show()
    qapp.processEvents()
    assert window.scale == 1.0 and window.tiles[0].width() == 244             # the portal's tile, at full size
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == ["Development", "Test local apps"]
    assert window.hint.text() == main_window.TAB_HINTS[0]
    assert window.tabs.cornerWidget().isHidden()                              # Wiki on the network: its own tab
    assert window.tiles[0].hasFocus()                                         # the first tile, as the portal's
    window.tabs.setCurrentIndex(main_window.LOCAL_TAB)
    assert window.hint.text() == main_window.TAB_HINTS[1] and not window.tabs.cornerWidget().isHidden()
    assert window.local_apps[0].hasFocus()
    window.resize(1280, 720)                                                  # a handheld's screen: smaller
    qapp.processEvents()
    assert window.scale < 1.0 and window.local_apps[0].width() == round(244 * window.scale)
    window.close()


def test_the_keys_move_the_focus_and_change_the_tab(qapp):
    started = []
    window = MainWindow(starter=lambda app: started.append(app.key))
    window.resize(1920, 1080)
    window.show()
    qapp.processEvents()

    def press(key) -> None:
        widget = qapp.focusWidget()
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            qapp.sendEvent(widget, QKeyEvent(kind, key, Qt.KeyboardModifier.NoModifier))

    press(Qt.Key.Key_Right)
    assert window.tiles[1].hasFocus()
    press(Qt.Key.Key_Return)
    assert started == ["deps"]
    press(Qt.Key.Key_E)                                                       # as RB
    assert window.tabs.currentIndex() == main_window.LOCAL_TAB
    press(Qt.Key.Key_PageUp)
    assert window.tabs.currentIndex() == 0
    window.tiles[5].setFocus()
    press(Qt.Key.Key_Up)                                                      # up to the header's symbols
    assert qapp.focusWidget() in (window.minimize_button, window.close_button, window.info)
    window.close()


def test_minimize_and_close_are_the_portals_symbols(qapp):
    window = MainWindow()
    window.resize(1920, 1080)                                                 # full size
    window.show()
    qapp.processEvents()
    assert window.minimize_button.width() == window.close_button.width() == 78
    window.close_button.click()
    assert not window.isVisible()


def test_a_short_name_drops_what_the_icon_says():
    assert main_window.short_name("Nexus Website for Windows") == "Website"
    assert main_window.short_name("Nexus TTS") == "TTS"
    assert main_window.short_name("Portal video tour") == "Portal video tour"


def test_a_tile_is_as_high_as_what_its_tab_shows(qapp):
    window = MainWindow()
    window.show()
    for size in ((1920, 1080), (1536, 864), (1280, 720)):
        window.resize(*size)
        heights = []
        for tab, tiles in ((0, window.tiles), (main_window.LOCAL_TAB, window.local_apps)):
            window.tabs.setCurrentIndex(tab)
            qapp.processEvents()
            assert {tile.height() for tile in tiles} == {max(tile.needed_height() for tile in tiles)}
            heights.append(tiles[0].height())
        assert heights[0] < heights[1]          # one line under the icon; the other tab has two and a version
        window.tabs.setCurrentIndex(0)
        qapp.processEvents()
        assert len({tile.name_height() for tile in window.tiles}) == 1          # every development app on one line
    window.close()


def _entries(menu):
    return {action.text(): action for action in menu.actions()}


def test_a_right_click_on_a_tile_opens_its_menu(qapp, tmp_path):
    """Open and Shortcut to Desktop, as the portal's tile has them (owner, 01-01-2027)."""
    started, made, asked = [], [], []
    window = MainWindow(starter=lambda app: started.append(app.key), desktop=tmp_path,
                        shortcut=lambda desktop, app, root: made.append((desktop, app.key, root)) or desktop / "x.lnk")
    tiles = {tile.data.name: tile for tile in window.tiles}
    tile = tiles["Nexus Sound Lab"]
    tile.menu_requested.connect(lambda: asked.append(1))
    tile.contextMenuEvent(None)
    assert asked == [1] and tile.hasFocus() is not None

    menu = _entries(window.tile_menu(tile))
    assert list(menu) == ["Open", "Shortcut to Desktop"] and all(entry.isEnabled() for entry in menu.values())
    menu["Open"].trigger()
    menu["Shortcut to Desktop"].trigger()
    assert started == ["sounds"] and made == [(tmp_path, "sounds", CHECKOUT)]
    assert "Nexus Sound Lab has a shortcut on the Desktop" in window.output.toPlainText()
    window.close()


def test_a_shortcut_that_cannot_be_made_is_grayed_and_says_why(qapp, tmp_path):
    def refused(_desktop, _app, _root):
        raise RuntimeError("no Desktop")
    window = MainWindow(starter=lambda app: None, desktop=tmp_path, shortcut=refused)
    tiles = {tile.data.name: tile for tile in window.tiles}
    tool = _entries(window.tile_menu(tiles["Convert icons"]))
    assert tool["Open"].isEnabled() and not tool["Shortcut to Desktop"].isEnabled()
    assert "inside the dashboard" in tool["Shortcut to Desktop"].toolTip()
    local_app = _entries(window.tile_menu(window.local_apps[0]))                # the portal from the checkout
    assert local_app["Open"].isEnabled() and not local_app["Shortcut to Desktop"].isEnabled()
    assert "The portal looks after those shortcuts" in local_app["Shortcut to Desktop"].toolTip()
    [wiki] = [tile for tile in window.local_apps if tile.data.url]
    assert "The wiki is no installed app" in _entries(window.tile_menu(wiki))["Shortcut to Desktop"].toolTip()

    (tmp_path / "Nexus Release Tool.lnk").write_bytes(b"L")                     # there already
    there = _entries(window.tile_menu(tiles["Nexus Release Tool"]))["Shortcut to Desktop"]
    assert not there.isEnabled() and there.toolTip() == "It is on the Desktop already."

    _entries(window.tile_menu(tiles["Nexus TTS"]))["Shortcut to Desktop"].trigger()
    assert "Nexus TTS: the shortcut could not be made (no Desktop)" in window.output.toPlainText()
    window.close()
