# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path

from bc250_core.platform import WINDOWS, start_menu
from bc250_portal import APP_NAME, desktop_icons

PORTAL = f"{APP_NAME}.lnk"


def menu_with(tmp_path, *names):
    menu = tmp_path / "Programs" / APP_NAME
    menu.mkdir(parents=True)
    for name in names:
        (menu / name).write_bytes(f"shortcut {name}".encode())
    return menu


def test_add_and_remove_only_the_apps_icons(tmp_path, desktop):
    menu = menu_with(tmp_path, PORTAL, "Win Fan Control.lnk", "Win Board Test.lnk", "notes.txt")
    (desktop / PORTAL).write_text("portal")
    (desktop / "Firefox.lnk").write_text("mine")
    assert desktop_icons.add(desktop, menu) == ["Win Board Test.lnk", "Win Fan Control.lnk"]
    icon = desktop / "Win Fan Control.lnk"
    assert icon.read_bytes() == (menu / "Win Fan Control.lnk").read_bytes()         # the entry itself, copied
    assert desktop_icons.add(desktop, menu) == []                                   # already there
    assert desktop_icons.remove(desktop, menu) == ["Win Board Test.lnk", "Win Fan Control.lnk"]
    assert sorted(p.name for p in desktop.iterdir()) == sorted(["Firefox.lnk", PORTAL])
    assert (desktop / PORTAL).read_text() == "portal"                               # the portal's own stays


def test_an_icon_without_a_menu_entry_is_not_the_suites(tmp_path, desktop):
    menu = menu_with(tmp_path)
    (desktop / "Win Something Else.lnk").write_text("not installed by the suite")
    assert desktop_icons.remove(desktop, menu) == [] and (desktop / "Win Something Else.lnk").exists()


def test_no_menu_or_desktop_folder(tmp_path):
    assert desktop_icons.launchers(tmp_path / "none") == []
    assert desktop_icons.add(tmp_path / "no-desktop", menu_with(tmp_path, "Win Fan Control.lnk")) == []


def test_the_menu_is_the_suites_folder_of_the_start_menu():
    assert desktop_icons.menu_dir() == start_menu() / "BC250 Windows Suite"
    assert desktop_icons.PORTAL == "BC250 Windows Suite.lnk"


def test_the_desktop_is_the_folder_windows_names(monkeypatch, tmp_path):
    """Windows says where the Desktop is (it may be moved); elsewhere, and when Windows has no answer, ~/Desktop."""
    import importlib
    real = importlib.reload(desktop_icons).desktop_dir          # the one conftest replaced for every test
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    if WINDOWS:
        assert real().is_dir() and real().is_absolute()
    else:
        assert real() == tmp_path / "Desktop"
    monkeypatch.setattr(desktop_icons, "WINDOWS", False)
    assert real() == tmp_path / "Desktop"


def test_remove_leaves_the_shortcuts_the_user_chose(tmp_path, desktop):
    menu = menu_with(tmp_path, "Win Fan Control.lnk", "Win Board Test.lnk")
    desktop_icons.add(desktop, menu)
    assert desktop_icons.remove(desktop, menu, ("Win Fan Control.lnk",)) == ["Win Board Test.lnk"]
    assert [p.name for p in desktop.iterdir()] == ["Win Fan Control.lnk"]


def test_a_shortcut_starts_the_tiles_program(tmp_path, desktop, monkeypatch):
    """Named after the tile, for the program of its launch command with its arguments (owner, 02-12-2026); none
    while that program is not there."""
    program = tmp_path / "bc250-quickfix"
    assert desktop_icons.shortcut("MangoHud Config", f"{program} mangohud") is None
    program.write_text("")
    found = desktop_icons.shortcut("MangoHud Config", f"{program} mangohud")
    assert found == desktop_icons.Shortcut("MangoHud Config.lnk", program, "mangohud")
    written = []
    monkeypatch.setattr(desktop_icons, "make_shortcut", lambda *a, **k: written.append((a, k)))
    assert desktop_icons.add_shortcut(desktop, found, "Quickfixes") == desktop / "MangoHud Config.lnk"
    assert written == [((desktop / "MangoHud Config.lnk", program, "mangohud"), {"description": "Quickfixes"})]


def test_a_launch_command_is_read_as_windows_writes_it(monkeypatch):
    """A backslash is part of a path, quotes hold a path with spaces, and %VARIABLES% are filled in for the program
    only."""
    monkeypatch.setenv("LOCALAPPDATA", "C:\\Users\\me\\AppData\\Local")
    monkeypatch.setattr(desktop_icons, "expand", lambda text: text.replace("%LOCALAPPDATA%", "C:\\Local"))
    assert desktop_icons.launch_argv('"%LOCALAPPDATA%\\suite\\my app\\app.exe" --page "two words" %LOCALAPPDATA%') == \
        ["C:\\Local\\suite\\my app\\app.exe", "--page", "two words", "%LOCALAPPDATA%"]
    assert desktop_icons.launch_argv("") == []
