# SPDX-License-Identifier: GPL-3.0-or-later
"""The window on folders made in a temp folder: the states before and after installing, the BIOS chosen and
removed, the games in the table, the game folders, installing through the worker, Steam's Clean up with a fake "close
Steam", PCSX2's settings kept at what the app owns, PCSX2's titles, each game's screen, the tabs, the log with PCSX2's
last run, the action pills and the look in the suite's accent."""

from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel

from conftest import Pads, make_bios, make_disc, put_in_steam

from bc250_core.full.popups import MessageBox
from bc250_core import builds, pcsx2_catalog as catalogue, processes, steam
from bc250_core.platform import private
from bc250_core.ps2_games import Game, elf_crc
from pcsx2_manager import APP_NAME, __version__, library, emulator, pcsx2_settings, shortcuts, style
from pcsx2_manager import memcards
from pcsx2_manager import main_window as window_module
from pcsx2_manager.main_window import MainWindow
from pcsx2_manager.userdata import bios_dir


@pytest.fixture
def folders(tmp_path):
    pcsx2 = tmp_path / "PCSX2"
    pcsx2.mkdir()
    make_disc(tmp_path / "Games" / "PS2" / "Two.iso", "SLUS_000.02")       # the app's own folder
    config = tmp_path / "Steam" / "userdata" / "1000" / "config"
    config.mkdir(parents=True)
    return {"home": tmp_path / "emulator", "pcsx2_home": pcsx2, "steam_dir": tmp_path / "Steam",
            "log_path": tmp_path / "app.log", "user_home": tmp_path, "drives": lambda: []}


def _install(home: Path) -> None:
    (home / emulator.VERSION).mkdir(parents=True)
    (home / emulator.VERSION / emulator.MEMBER).write_text("")
    (home / "current").write_text(emulator.VERSION + "\n")


def _unpack(archive: Path, folder: Path) -> None:
    """In place of Windows' tar: the program, holding the archive's bytes."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / emulator.MEMBER).write_bytes(archive.read_bytes())


def _catalogue(home: Path) -> Path:
    """The build in use's resources folder, where PCSX2 keeps its catalog."""
    folder = catalogue.resources(emulator.build_folder(home))
    folder.mkdir(parents=True, exist_ok=True)
    return folder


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
    kwargs.setdefault("tar_ready", lambda: "")
    kwargs.setdefault("runtime_missing", lambda: [])
    kwargs.setdefault("newer_release", lambda: None)                         # never GitHub in a test
    kwargs.setdefault("pcsx2_running", lambda: False)
    kwargs.setdefault("game_start", lambda command: None)                   # Start game: never a real PCSX2
    kwargs.setdefault("steam_running", lambda: False)
    return MainWindow(**folders, steam_closed=lambda change: (closed.append(1), change())[0] and False,
                      **kwargs)


def test_before_installing(qapp, folders):
    window = _window(folders)
    assert window.pill.text() == "Not installed"
    # The state alone, in the words every manager uses (owner, 07-11-2026); what Install does in the tip.
    assert window.emulator_state.text() == "Not installed. Install it with the Install button." and window.bios_state.text() == "Not installed."
    assert f"Install downloads PCSX2 {emulator.VERSION}" in window.emulator_state.toolTip()
    assert window.install_pill.isEnabled() and not window.remove_pill.isEnabled()
    assert not window.bios_remove_pill.isEnabled()                               # no dump to remove
    assert window.refresh_pill.isEnabled()
    assert window.table.rowCount() == 1                                          # the game in Games/PS2
    for name in ("bios_pill", "folder_pill", "forget_pill"):
        assert not hasattr(window, name), name                               # gone (owner, 03-11-2026): fixed folders
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == ["Your games", "Start game",
                                                                             "Memory cards", "View logs", "Clear logs"]
    # The owner's order (20-11-2026), as BC-250 shadPS4 Manager's: the version, Install, Uninstall and Refresh in the
    # header, the games' pills and Play time under it. The Your games box went.
    assert [b.caption.text() for b in window.header_pills] == ["PCSX2 version", "Install", "Uninstall",
                                                               "Click to refresh"]
    assert [b.caption.text() for b in window.second_row] == ["Uninstall", "Uninstall", "Play time", "Clean up"]
    assert not hasattr(window, "games_box") and not hasattr(window, "remove_game_button")
    # Two columns under the pills: the states, each name with a colon, and the installed version beside them
    names = [w.text() for w in window.centralWidget().findChildren(QLabel)
             if w.text().endswith(":") and w.styleSheet() == "font-weight:700;"
             and not window.tabs.isAncestorOf(w)]                    # not the Memory cards tab's own labels
    assert names == ["PCSX2:", "BIOS:", "Game folder:", "Installed version:", "Recording:",
                     "Screenshot:"]
    assert window.version_state.text() == "—"
    for name in ("play_button", "memcards_button", "nightly_check", "refresh_button",
                 "install_button", "bios_button", "folder_button"):
        assert not hasattr(window, name), name                               # gone (owner, 24-10-2026)
    # The action pills (owner, 24-10-2026): what it is for in large type, what the pill does under it, the header
    # pills' size and all one width.
    assert [(p.value.text(), p.caption.text()) for p in window.actions] == [
        ("Games", "Uninstall"), ("BIOS", "Uninstall"), ("Steam", "Clean up")]
    assert window.clean_pill.isHidden() and not any(hasattr(window, name) for name in (
        "steam_state", "steam_box", "steam_tab", "steam_button", "covers_button"))   # Steam is out (owner, 26-12-2026)
    assert [(p.value.text(), p.caption.text()) for p in window.header_pills[1:3]] == [
        ("PCSX2", "Install"), ("PCSX2", "Uninstall")]
    assert all(p.sizeHint().height() == window.refresh_pill.sizeHint().height() for p in window.actions)
    window.show()                                       # spread over the width: all one width, no gap at the end
    window.centralWidget().layout().activate()
    assert len({p.width() for p in window.second_row[:3]}) <= 2        # equal but for a pixel of rounding
    assert abs(window.time_box.width() - window.refresh_pill.width()) <= 2      # a quarter, also without Clean up
    assert abs(window.tabs.tabBar().tabRect(0).height() - window.install_pill.height()) <= 2   # tabs as big
    assert len({p.width() for p in window.header_pills}) <= 2       # the header's pills spread the same way
    assert window.refresh_pill.geometry().right() >= window.tabs.geometry().right() - 1
    window.centralWidget().layout().activate()
    # The states as round symbols, the info symbol last, at the right end (owner, 04-12-2026)
    end = window.refresh_pill.mapTo(window, window.refresh_pill.rect().topRight()).x()
    assert abs(window.about.mapTo(window, window.about.rect().topRight()).x() - end) <= 2
    assert window.pill.x() < window.controller.x() < window.about.x()
    assert "folders deep" not in window.folders_state.text()        # owner, 24-10-2026: the line went
    assert "PCSX2's release notes" in window.about.text_ and emulator.RELEASE_PAGE in window.about.text_
    assert ">Wiki</a>" in window.about.text_ and "Manual" not in window.about.text_
    window.close()


def test_installed_with_bios_and_games(qapp, folders, tmp_path):
    _install(folders["home"])
    window = _window(folders)
    assert window.pill.text() == "No BIOS" and not hasattr(window, "bios_box")       # the BIOS line says which
    assert "pcsx2.net" in window.bios_info.text_ and window.bios_state.text() == "Not installed."
    make_bios(bios_dir(folders["pcsx2_home"]))
    window.refresh()
    assert window.pill.text() == "Ready"
    assert "SCPH-70012.bin" in window.bios_state.text()
    assert str(bios_dir(folders["pcsx2_home"])) not in window.bios_state.text()    # the name, not the path
    assert private(bios_dir(folders["pcsx2_home"])) in window.bios_state.toolTip()
    assert window.emulator_box.value.text() == emulator.VERSION
    assert window.emulator_state.text() == "Installed. Uninstall with the Uninstall button."
    assert window.emulator_state.toolTip() == (f"PCSX2 {emulator.VERSION}, the nightly this version of the app "
                                               "was made with")
    assert window.table.rowCount() == 1 and window.clean_pill.isHidden()
    assert not window.install_pill.isEnabled() and window.remove_pill.isEnabled()
    assert window.bios_remove_pill.isEnabled()
    head = window.table.horizontalHeader().model()
    assert [head.headerData(c, Qt.Orientation.Horizontal) for c in range(5)] == [
        "Game title", "ID", "Type", "File name", "Screen setting"]        # owner, 24-10-2026
    assert window.table.item(0, 1).text() == "SLUS-00002"
    assert window.table.item(0, 3).text() == "Two.iso"                          # the file's name; the path as tip
    assert window.table.item(0, 3).toolTip() == private(tmp_path / "Games" / "PS2" / "Two.iso")
    window.close()


def test_the_controller_state(qapp, folders):
    """In the title row: whether a controller is connected, from SDL's list, looked at again every few seconds
    (owner, 24-10-2026: a controller switched off by its idle timer left a game without one); a reader that cannot
    read them is said too."""
    pads = Pads(())
    window = _window(folders, pads=pads)
    assert window.controller.text() == "No controller" and window.controller.kind == "warn"
    assert "wake it" in window.controller.toolTip() and window.controller_timer.isActive()
    assert window.controller_timer.interval() == window.CONTROLLER_POLL
    pads.names = ["DualSense Wireless Controller"]
    window.show_controller()                                                    # as the timer does
    assert window.controller.text() == "Controller connected" and window.controller.kind == "ok"
    assert "DualSense Wireless Controller" in window.controller.toolTip()
    assert "Select + Start together quit the game" in window.controller.toolTip()
    pads.names = ["DualSense Wireless Controller", "Xbox Wireless Controller"]
    window.show_controller()
    assert window.controller.text() == "2 controllers"
    pads.names = []
    window.show_controller()
    assert window.controller.text() == "No controller"
    window.close()
    assert not window.controller_timer.isActive() and pads.closed
    window = _window(folders, pads=Pads(None))                                  # no pygame-ce, no SDL
    assert window.controller.text() == "Controller not read" and window.controller.kind == "warn"
    window.close()


def test_the_play_time_in_the_header(qapp, folders, tmp_path):
    """The time spent in all games together, as PCSX2 counts it in playtime.dat, with each game in the tip; a dash
    while there is none."""
    _install(folders["home"])
    window = _window(folders)
    assert window.time_box.value.text() == "—" and "none yet" in window.time_box.toolTip()
    (folders["pcsx2_home"] / "inis").mkdir(exist_ok=True)
    (folders["pcsx2_home"] / "inis" / "playtime.dat").write_text(
        f"{'SLUS-00002':<32} {'1482':<20} {'1792814410':<20}\n{'SLUS-99999':<32} {'2400':<20} {'1792814849':<20}\n"
        f"{'SLUS-00000':<32} {'0':<20} {'0':<20}\nbroken line\n")
    window.refresh()
    assert window.time_box.value.text() == "1 h 4 min"
    tip = window.time_box.toolTip().splitlines()
    assert tip[1].startswith("SLUS-99999: 40 min, last played ") and tip[2].startswith("Two: 24 min 42 s, last ")
    assert len(tip) == 3                                                        # a game never played is left out
    window.close()


def test_pcsx2_updated_itself(qapp, folders):
    """PCSX2's updater wrote another build over the program the app installed, whose size build.json holds."""
    _install(folders["home"])
    emulator.program(folders["home"]).write_bytes(b"pcsx2-qt.exe as installed")
    builds.remember(folders["home"], emulator.VERSION, emulator.tested(), emulator.MEMBER)
    emulator.program(folders["home"]).write_bytes(b"another build")
    window = _window(folders)
    assert window.emulator_state.text() == "Installed. Uninstall with the Uninstall button."
    assert "updated itself" in window.emulator_state.toolTip() and window.emulator_box.value.text() == "other"
    assert window.install_pill.isEnabled()                                      # puts the pinned release back
    window.close()


def test_the_bios_is_taken_from_the_apps_folder(qapp, folders, tmp_path, monkeypatch):
    """The dump put in Games/PS2/BIOS is copied into PCSX2's bios folder with the files beside it, once PCSX2 is
    installed and while it does not run (owner, 03-11-2026), and PCSX2 uses it; an unchanged folder copies nothing
    again. Remove takes a dump out of PCSX2's folder and of Games/PS2/BIOS, with its files."""
    _install(folders["home"])
    dumps = library.bios_home(tmp_path)
    own = private(dumps)
    make_bios(dumps, "SCPH10000.BIN")
    (dumps / "SCPH10000.MEC").write_bytes(b"\0" * 4)
    (dumps / "other.txt").write_text("not the dump's")
    running = [True]
    window = _window(folders, pcsx2_running=lambda: running[0])
    assert not bios_dir(folders["pcsx2_home"]).exists() and window.pill.text() == "No BIOS"
    assert f"in {own}. The app copies it into PCSX2." in window.bios_info.text_
    running[0] = False
    window.refresh()
    folder = bios_dir(folders["pcsx2_home"])
    assert sorted(p.name for p in folder.iterdir()) == ["SCPH10000.BIN", "SCPH10000.MEC", "SCPH10000.nvm"]
    assert pcsx2_settings.chosen_bios(folders["pcsx2_home"]) == "SCPH10000.BIN"
    assert (f"BIOS taken from {own} into PCSX2: SCPH10000.BIN, SCPH10000.MEC, SCPH10000.nvm."
            in window.output.toPlainText())
    assert window.bios_state.text() == "<b>SCPH10000.BIN</b>" and window.pill.text() == "Ready"
    said = window.output.toPlainText().count("BIOS taken from")
    window.refresh()
    assert window.output.toPlainText().count("BIOS taken from") == said         # unchanged: nothing copied again
    second = make_bios(folder, "SCPH-70004.BIN")                                # one put in PCSX2's folder by hand
    window.refresh()
    assert "also holds SCPH-70004.BIN" in window.bios_state.toolTip() and "also" not in window.bios_state.text()
    running[0] = True
    window.remove_bios(second)
    assert window.running.text() == window_module.RUNNING and second.is_file()
    running[0] = False
    window.remove_bios(second)
    assert sorted(p.name for p in folder.iterdir()) == ["SCPH10000.BIN", "SCPH10000.MEC", "SCPH10000.nvm"]
    assert window.running.text() == ("SCPH-70004.BIN, SCPH-70004.nvm removed from PCSX2's BIOS folder. "
                                     "PCSX2 uses SCPH10000.BIN now.")
    window.remove_bios(folder / "SCPH10000.BIN")
    assert list(folder.iterdir()) == [] and window.running.text().endswith("PCSX2 has no BIOS now.")
    assert sorted(p.name for p in dumps.iterdir()) == ["other.txt"]             # the copy in Games/PS2/BIOS went too
    assert window.pill.text() == "No BIOS" and not window.bios_remove_pill.isEnabled()
    window.close()


def test_pcsx2_is_set_up_once_installed(qapp, folders, tmp_path):
    """Before PCSX2 is installed nothing is written; then its settings get what the app owns, and a game starts
    straight away. While PCSX2 runs they are left alone."""
    ini = pcsx2_settings.settings_path(folders["pcsx2_home"])
    window = _window(folders)
    assert not ini.exists()
    window.close()
    _install(folders["home"])
    running = [True]
    window = _window(folders, pcsx2_running=lambda: running[0])
    assert not ini.exists()
    running[0] = False
    window.refresh()
    text = ini.read_text()
    assert "SetupWizardIncomplete = false" in text and "Cross = SDL-0/FaceSouth" in text
    assert "HideMouseCursor = true" in text                                     # the mouse hidden in a game
    assert "ShutdownVM = SDL-0/Back & SDL-0/Start" in text                      # Select + Start quits, by default
    assert "PCSX2 set up: PCSX2's settings made from its own defaults" in window.output.toPlainText()
    window.close()


def test_pcsx2s_titles_name_the_games(qapp, folders, tmp_path):
    """With PCSX2's catalog in the build in use, a game is named as PCSX2 names it, in the table; a
    game PCSX2 does not know keeps its file's name, without the serial in it."""
    _install(folders["home"])
    current = _catalogue(folders["home"])
    (current / catalogue.GAME_INDEX).write_text('SLUS-00002:\n  name: "Two Of Them"\n  region: "NTSC-U"\n')
    (current / catalogue.PATCHES).write_bytes(_patches({}))
    make_disc(tmp_path / "Games" / "PS2" / "SLUS_000.07.Seven.iso", "SLUS_000.07")
    window = _window(folders)
    titles = [window.table.item(r, 0).text() for r in range(window.table.rowCount())]
    assert titles == ["Seven", "Two Of Them"]
    window.close()


def _patches(files: dict[str, str]) -> bytes:
    import io
    import zipfile
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return out.getvalue()


def test_each_games_screen(qapp, folders, tmp_path):
    """The Screen column: Widescreen only for a game PCSX2 has a widescreen patch for, the choice kept in the game's
    own settings in PCSX2; a compressed image has no choice; nothing is written while PCSX2 runs."""
    _install(folders["home"])
    program = b"\x7fELF" + bytes(range(60))
    crc = elf_crc(program)
    make_disc(tmp_path / "Games" / "PS2" / "Wide.iso", "SLUS_000.08", program=program)
    make_disc(tmp_path / "Games" / "PS2" / "Two.iso", "SLUS_000.02", program=b"\x7fELF two")    # no patch for this one
    (tmp_path / "Games" / "PS2" / "Packed.chd").write_bytes(b"MComprHD")
    current = _catalogue(folders["home"])
    (current / catalogue.GAME_INDEX).write_text("")
    (current / catalogue.PATCHES).write_bytes(_patches({f"SLUS-00008_{crc:08X}.pnach": "[Widescreen 16:9]\n"}))
    running = [False]
    window = _window(folders, pcsx2_running=lambda: running[0])
    rows = {window.table.item(r, 0).text(): r for r in range(window.table.rowCount())}
    wide, two, packed = (window.table.cellWidget(rows[t], 4) for t in ("Wide", "Two", "Packed"))
    assert [wide.itemText(i) for i in range(wide.count())] == ["Original", "Widescreen", "Fill screen"]
    assert [two.itemText(i) for i in range(two.count())] == ["Original", "Fill screen"]   # PCSX2 has no patch
    assert not packed.isEnabled()
    wide.setCurrentIndex(wide.findData(pcsx2_settings.WIDESCREEN))
    path = pcsx2_settings.game_settings(folders["pcsx2_home"], "SLUS-00008", crc)
    assert path.name == f"SLUS-00008_{crc:08X}.ini" and "EnableWideScreenPatches = true" in path.read_text()
    assert window.running.text() == "Wide: widescreen."
    running[0] = True
    wide = window.table.cellWidget(rows["Wide"], 4)
    wide.setCurrentIndex(wide.findData(pcsx2_settings.FILL))
    assert window.running.text() == window_module.RUNNING
    assert pcsx2_settings.read_screen(path) == pcsx2_settings.WIDESCREEN                     # unchanged
    assert window.table.cellWidget(rows["Wide"], 4).currentData() == pcsx2_settings.WIDESCREEN
    window.close()


def test_the_apps_own_game_folders(qapp, folders, tmp_path, monkeypatch):
    """The games are put in Games/PS2 in the home folder, made with its BIOS folder when the app opens, and in
    Games/PS2 on a removable drive that has one (owner, 03-11-2026: fixed folders, no folder choosing); no folder is
    chosen or remembered any more."""
    _install(folders["home"])
    make_disc(tmp_path / "sd" / "Games" / "PS2" / "Deep" / "One.iso", "SLUS_000.01")
    (tmp_path / "stick").mkdir()                                                # a drive without the folder
    window = _window({**folders, "drives": lambda: [tmp_path / "sd", tmp_path / "stick", tmp_path / "gone"]})
    assert window.folders == [tmp_path / "Games" / "PS2", tmp_path / "sd" / "Games" / "PS2"]
    assert (tmp_path / "Games" / "PS2" / "BIOS").is_dir()                      # made for the dump
    assert [window.table.item(r, 0).text() for r in range(2)] == ["One", "Two"]
    assert window.table.rowCount() == 2
    text = window.folders_state.text()
    games, sd = private(tmp_path / "Games" / "PS2"), private(tmp_path / "sd" / "Games" / "PS2")
    assert text == f"<b>{games}</b>, <b>{sd}</b>"                               # what goes there: the info symbol
    assert window.folders_info.text_ == (f"Put your games in {games} as .ISO, .CHD, .CSO, .ZSO or .GZ files. Put "
                                         f"your own BIOS in {private(tmp_path / 'Games' / 'PS2' / 'BIOS')}. The app "
                                         "also looks in the Games/PS2 folder of a USB drive or an SD card.")
    assert window.folders_state.toolTip() == f"{games}\n{sd}"
    assert "folders" not in window.settings.DEFAULTS
    window.close()


def test_a_compressed_image_is_marked(qapp, folders, tmp_path):
    _install(folders["home"])
    (tmp_path / "Games" / "PS2" / "Lumines.chd").write_bytes(b"MComprHD")
    window = _window(folders)
    row = [window.table.item(r, 0).text() for r in range(window.table.rowCount())].index("Lumines")
    assert window.table.item(row, 2).text() == "CHD" and "does not look into" in window.table.item(row, 2).toolTip()
    window.close()


def test_install_runs_off_the_window(qapp, folders, monkeypatch):
    payload = b"the archive"
    monkeypatch.setattr(emulator, "SHA256", hashlib.sha256(payload).hexdigest())
    monkeypatch.setattr(emulator, "SIZE", len(payload))
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.Yes)
    window = _window(folders, fetch=lambda url, dest, progress=None: dest.write_bytes(payload))
    window.on_install()
    assert not window.install_pill.isEnabled() and not window.refresh_pill.isEnabled()        # busy
    _wait(window, qapp)
    assert window.running.text() == f"PCSX2 {emulator.VERSION} is installed."
    assert window.version == emulator.VERSION and window.pill.text() == "No BIOS"
    assert window.refresh_pill.isEnabled()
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


def test_install_needs_a_tar_that_reads_7z_and_pcsx2_its_runtime(qapp, folders, monkeypatch):
    """Windows 10's tar cannot unpack PCSX2's archive: Install says so and asks nothing. An installed PCSX2 without
    the Visual C++ runtime is said once, with where Microsoft offers it."""
    asked = []
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: asked.append(1) or MessageBox.Button.Yes)
    window = _window(folders, tar_ready=lambda: "The tar of this Windows cannot unpack the emulator's archive.")
    window.on_install()
    assert window.running.text() == ("PCSX2 was not installed. The tar of this Windows cannot unpack the emulator's "
                                     "archive.")
    assert not asked and not window.worker.running
    window.close()
    _install(folders["home"])
    window = _window(folders, runtime_missing=lambda: ["msvcp140_2.dll"])
    assert window.running.text() == ("PCSX2 needs Microsoft's Visual C++ runtime, and msvcp140_2.dll is missing "
                                     f"from Windows. Install it from {emulator.RUNTIME_PAGE}")
    window.say("something else")
    window.refresh()
    assert window.running.text() == "something else"                           # said once
    window.close()


def test_the_look_in_the_suites_accent(qapp, folders):
    _install(folders["home"])
    window = _window(folders)
    OUTLINE, THEME = style.OUTLINE, style.THEME             # silver, the managers' black design
    assert style.ACCENT in window.styleSheet()
    assert style.ACCENT in window.emulator_box.styleSheet() and style.ACCENT in window.refresh_pill.styleSheet()
    for pill in (*window.header_pills, *window.actions):
        sheet = pill.styleSheet()                       # the accent's left edge only, also under the mouse
        # After core's own hover rule, which outlines all round in silver
        assert sheet.rfind(f"border-color:{THEME.edge}; border-left-color:{style.ACCENT}") > sheet.find(OUTLINE) >= 0
        assert style.HOVER_SHEEN in sheet and style.ACCENT_TINT not in sheet
    assert all(p.value.styleSheet() == window.refresh_pill.value.styleSheet() for p in window.actions)  # same type
    # The Refresh pill has the keyboard focus when the window opens; it looks as the boxes beside it all the same
    # (owner, 24-10-2026: it showed another background color).
    window.show()
    qapp.processEvents()
    assert window.focusWidget() is window.emulator_box           # the header's first pill, since 20-11-2026
    image = window.grab().toImage()
    for widget in (window.refresh_pill, window.emulator_box):
        corner = widget.mapTo(window, widget.rect().topLeft())
        samples = [image.pixelColor(corner.x() + widget.width() - 6, corner.y() + dy).name()
                   for dy in (6, widget.height() // 2, widget.height() - 6)]
        if widget is window.refresh_pill:
            refresh = samples
        else:
            assert samples == refresh
    window.close()


def test_a_newer_pcsx2_is_mentioned(qapp, folders):
    from bc250_core.updates import ReleaseInfo
    _install(folders["home"])
    release = ReleaseInfo("2.9.0", "v2.9.0", "https://github.com/PCSX2/pcsx2/releases/tag/v2.9.0", "2026-11-30")
    window = _window(folders, newer_release=lambda: release)
    deadline = time.monotonic() + 10
    while window.newer is None and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    tip = window.emulator_state.toolTip()                   # the line stays the state; the tip and the log say
    assert window.emulator_state.text() == "Installed. Uninstall with the Uninstall button."
    assert "PCSX2 2.9.0 is out (2026-11-30)" in tip and "releases/tag/v2.9.0" in tip
    assert "PCSX2 2.9.0 is out (2026-11-30)" in window.output.toPlainText()
    assert window.install_pill.isEnabled() is False                                # it never installs that one
    from bc250_core import upstream
    assert upstream.read_all() == {}                    # the release is pinned: the portal has nothing to announce
    window.close()


def test_the_log_tab(qapp, folders, tmp_path):
    """What the window says goes to the Log tab with the time, after what the log file held already."""
    folders["log_path"].write_text("23-10-2026 22:14:00 INFO Win PCSX2 Manager 0.1.0 started\n")
    _install(folders["home"])
    window = _window(folders)
    lines = window.output.toPlainText().splitlines()
    assert lines[0] == "23-10-2026 22:14:00 INFO Win PCSX2 Manager 0.1.0 started"
    assert lines[1].endswith(" | INFO | Win PCSX2 Manager | CHANGE | PCSX2 set up: PCSX2's settings made from its own defaults, its own updates off, "
                             "the mouse pointer hidden in a game, player 1 on the first controller, Select + Start "
                             "quits a game.")
    assert lines[1][:19].count("-") == 2 and lines[1][10] == " "                 # DD-MM-YYYY HH:MM:SS
    window.say("Steam was not changed: no Steam", ok=False)
    lines = window.output.toPlainText().splitlines()
    assert lines[-1].endswith(" | ERROR | Win PCSX2 Manager | RESULT | Steam was not changed: no Steam")
    assert style.BAD in window.running.styleSheet()
    assert private(folders["log_path"]) in window.tabs.widget(3).findChildren(QLabel)[0].text()     # rule 52
    window.close()


def test_clear_logs_empties_the_log(qapp, folders):
    """Clear logs, the tab beside Log that is a button (owner, 18-11-2026): the log file emptied, the older ones
    beside it removed and the Log tab emptied with them, the open page kept."""
    log = folders["log_path"]
    log.write_text("18-11-2026 10:00:00 INFO Win PCSX2 Manager started\n")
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
    its narrowest, and what is in it asks for no more; Play time the last pill of the second row but Clean up; the five tabs
    share the whole width, the last one up to the margin, with no line over them; under the header's pills the two
    links alone, in the type of a pill's caption, each still a link."""
    import re
    window = _window(folders)
    window.show()
    qapp.processEvents()
    bar = window.tabs.tabBar()
    assert window.width() == 900 == window.minimumWidth()
    assert window.centralWidget().minimumSizeHint().width() <= 900 and window.height() == 606
    assert window.time_box.caption.text() == "Play time" and window.time_box.y() == window.bios_remove_pill.y()
    assert window.time_box.x() > window.bios_remove_pill.x() and abs(window.time_box.width()
                                                                     - window.second_row[0].width()) <= 1
    assert bar.count() == 5 and len({bar.tabRect(i).width() for i in range(5)}) <= 2    # equal but for a pixel
    assert not bar.drawBase()
    assert bar.tabRect(0).left() <= 1 and abs(bar.tabRect(4).right() - (window.tabs.width() - 1)) <= 1
    # The version and the two links behind the info symbol, in silver (owner, 06-12-2026)
    lines = re.sub(r"<(?!br>)[^>]+>", "", window.about.text_).split("<br>")
    assert lines == [APP_NAME, f"Version {__version__}", "PCSX2's release notes · Wiki"]
    assert f"href='{emulator.RELEASE_PAGE}'" in window.about.text_ and style.SILVER in window.about.text_
    assert window.about.width() == 28 and window.about.border() == style.SILVER
    assert [label.text() for label in window.record_keys] == [
        "Recording:", "Alt+F8 = 30 fps. Alt+F9 = 60 fps. Alt+F10 = Stop.", "Screenshot:",
        "Alt+F11. Alt+F7 = 10 in a row."]                                                 # under Installed version
    assert all(label.isVisible() for label in window.record_keys)
    window.close()


def test_pcsx2s_window(qapp, folders):
    """PCSX2 settings, left of Games Uninstall (Remove game… until 20-11-2026; owner, 18-11-2026, as BC-250 PPSSPP
    Manager's): PCSX2's own window, the build in use with the app's data folder and without a game; off until PCSX2
    is installed."""
    started: list[list[str]] = []
    window = _window(folders, game_start=started.append)
    assert window.pcsx2_button.text() == "PCSX2 settings" and not window.pcsx2_button.isEnabled()
    window.on_open_pcsx2()                                                      # not installed yet
    assert window.running.text().startswith("PCSX2 could not be started: PCSX2 is not installed") and not started
    _install(folders["home"])
    window.refresh()
    window.show()
    qapp.processEvents()
    assert window.pcsx2_button.isEnabled() and window.exit_button.x() < window.pcsx2_button.x()
    window.pcsx2_button.click()
    assert started == [emulator.command(folders["home"])]
    assert started[0][0].endswith("pcsx2-qt.exe") and started[0][1:] == ["-datapath", str(emulator.data_parent())]
    assert window.output.toPlainText().splitlines()[-1].endswith(" | INFO | Win PCSX2 Manager | ACTION | PCSX2's own window was opened.")

    def fails(command):
        raise OSError("no such program")
    window.game_start = fails
    window.on_open_pcsx2()
    assert window.running.text() == "PCSX2 could not be started: no such program"
    window.close()


EMULOG = """\
[    0.0733] PCSX2 v2.8.2
[    0.0799] SDLInputSource: Using Controller DB from resources.
[    0.5080]   Serial: SLUS-00002
[    0.5080]   CRC: 833FE0A4
[    1.0259] SDLInputSource: Opened gamepad 1 (instance id 1, player id 0): DualSense Edge Wireless Controller
[    1.8640] Enabled patch: Widescreen 16:9
[  352.6112] Add 346 seconds play time to SLUS-00002 -> now 346
[  352.7374] Releasing host memory for virtual systems...
"""


def test_pcsx2s_last_run_is_logged_once(qapp, folders, tmp_path):
    """PCSX2's own log of its last run (the game, the play time, the controller) goes into the app's log the next
    time the window looks, once per run; a run without a game is nothing to say."""
    import os
    _install(folders["home"])
    current = _catalogue(folders["home"])
    (current / catalogue.GAME_INDEX).write_text('SLUS-00002:\n  name: "Two Of Them"\n')
    emulog = folders["pcsx2_home"] / "logs" / "emulog.txt"
    emulog.parent.mkdir()
    emulog.write_text(EMULOG)
    os.utime(emulog, (1792814849, 1792814849))
    window = _window(folders)
    until = time.strftime("%d-%m-%Y %H:%M:%S", time.localtime(1792814849))
    line = (f"Two Of Them (SLUS-00002) was played for 5 min 46 s in PCSX2 2.8.2, until {until}, with the "
            "controller DualSense Edge Wireless Controller.")
    assert window.output.toPlainText().count(line) == 1
    assert "was played" not in window.running.text()                            # not the status line: it is past
    window.refresh()
    assert window.output.toPlainText().count(line) == 1                         # once
    emulog.write_text(EMULOG.replace("[  352.6112] Add 346 seconds play time to SLUS-00002 -> now 346\n", "")
                      .replace("Opened gamepad 1 (instance id 1, player id 0): DualSense Edge Wireless Controller",
                               "Using Controller DB from resources."))
    os.utime(emulog, (1792814900, 1792814900))                                  # another run, ended by Steam
    window.refresh()
    assert "was played for about 5 min 52 s in PCSX2 2.8.2, until" in window.output.toPlainText()
    assert window.output.toPlainText().endswith("without a controller.")
    emulog.write_text("[    0.0733] PCSX2 v2.8.2\n[    0.5000] Releasing host memory for virtual systems...\n")
    os.utime(emulog, (1792814950, 1792814950))
    window.refresh()
    assert window.output.toPlainText().count("was played") == 2                 # no game: nothing said
    window.close()


def test_the_tabs_follow_pcsx2s_folder(qapp, folders):
    """The Memory cards tab reads PCSX2's folder when the window refreshes, and nothing of its is written while
    PCSX2 runs."""
    _install(folders["home"])
    running = [False]
    window = _window(folders, pcsx2_running=lambda: running[0])
    (window.memcard_page.folder).mkdir(parents=True)
    from pcsx2_manager import memcards
    memcards.new_card(window.memcard_page.folder, "Mcd001.ps2", 8)
    window.refresh()
    assert window.memcard_page.card().name == "Mcd001.ps2"
    running[0] = True
    window.refresh()
    assert not window.memcard_page.slot_combo.isEnabled() and not window.memcard_page.warning.isHidden()
    window.close()


def test_the_state_lines_links_take_a_click(qapp, folders):
    """The PCSX2 and BIOS lines hold links (the release notes, PCSX2's BIOS page): a state line takes a click on a
    link, not only a selection of its text (owner, 24-10-2026: found in BC-250 shadPS4 Manager's window, built the same
    way, where a click on a link did nothing)."""
    window = _window(folders)
    for label in (window.emulator_state, window.bios_state, window.folders_state):
        assert label.textInteractionFlags() & Qt.TextInteractionFlag.LinksAccessibleByMouse
        assert label.textInteractionFlags() & Qt.TextInteractionFlag.TextSelectableByMouse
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
    assert game.title == "Two" and window.remove_game_pill.isEnabled()
    target = tmp_path / "Games" / "PS2" / "Two.iso"
    assert target.exists()
    seen = []
    monkeypatch.setattr(KeepDialog, "exec", lambda self: (seen.append(self.items), QDialog.DialogCode.Rejected)[1])
    window.on_remove_game()
    assert [item.label for item in seen[0]] == ["Two.iso (the disc image)"] and target.exists()
    assert window.running.text() == "Nothing was deleted."

    def keep_it(self):
        self.items[0].delete = False
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(KeepDialog, "exec", keep_it)
    window.on_remove_game()
    _wait(window, qapp)
    assert target.exists() and window.running.text() == "Two: deleted nothing. Kept: Two.iso (the disc image)."
    window.table.selectRow(0)
    monkeypatch.setattr(KeepDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    window.on_remove_game()
    _wait(window, qapp)
    assert not target.exists() and window.running.text() == "Two: deleted Two.iso (the disc image)."
    assert "Two" not in [window.table.item(r, 0).text() for r in range(window.table.rowCount())]
    window.close()


def test_start_game_starts_the_chosen_game_directly(qapp, folders):
    """Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode, as Win Game Loader
    does, and waits until PCSX2 runs."""
    started: list[list] = []
    window = _window(folders, game_start=started.append)
    tabs, start = window.tabs, window.start_tab.index
    assert start == 1 and tabs.tabText(start) == "Start game" and "without Steam" in tabs.tabToolTip(start)
    window.table.clearSelection()
    window.on_start_game()
    assert window.running.text() == "Choose a game under Your games first. Start game starts the chosen one."
    window.table.selectRow(0)
    window.on_start_game()
    assert window.running.text() == "Install PCSX2 first. Start game starts the game in it."
    _install(folders["home"])
    window.refresh()
    window.table.selectRow(0)
    game = window.chosen()
    window.pcsx2_running = lambda: bool(started)
    tabs.tabBarClicked.emit(start)
    _wait(window, qapp)
    assert started == [shortcuts.command(game)]
    assert started[0][-5:] == ["--play", "-nogui", "-fullscreen", "--", str(game.file)]
    assert window.running.text() == f"{game.title} runs, started directly."
    window.table.selectRow(0)
    window.on_start_game()
    assert window.running.text() == "PCSX2 is running. Close it first, then start the game."
    assert len(started) == 1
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
    # A build of one's own is PCSX2's archive, unpacked as Install unpacks it: the program needs its folder
    (home.parent / "mine.7z").write_bytes(b"my pcsx2")
    added = dialogs[0].add_custom(home, home.parent / "mine.7z", emulator.MEMBER)
    assert dialogs[0].custom_filter == "PCSX2 archive (*.7z)"
    assert (home / added.version / emulator.MEMBER).read_bytes() == b"my pcsx2"          # through _unpack
    window.close()


def test_exit_pcsx2_is_on_while_pcsx2_runs_and_ends_it_at_once(qapp, folders):
    """Exit PCSX2 (owner, 22-11-2026): the first button beside PCSX2 settings, on only while PCSX2 runs; a click
    ends it with no question and the line under the tabs says so."""
    runs = [True]
    ended: list[int] = []

    def end() -> list[int]:
        ended.append(1)
        runs[0] = False
        return [10]

    window = _window(folders, pcsx2_running=lambda: runs[0], pcsx2_end=end)
    row = window.exit_button.parentWidget().layout()
    buttons = next(row.itemAt(i).layout() for i in range(row.count())
                   if row.itemAt(i).layout() is not None and row.itemAt(i).layout().indexOf(window.exit_button) >= 0)
    first = next(i for i in range(buttons.count()) if buttons.itemAt(i).widget() is not None
                 and buttons.itemAt(i).widget() is not window.games_info)
    assert buttons.indexOf(window.exit_button) == first
    assert buttons.indexOf(window.exit_button) < buttons.indexOf(window.pcsx2_button)
    assert window.exit_button.text() == "Exit PCSX2"
    assert "without saving" in window.exit_button.toolTip()
    assert window.exit_button.isEnabled()
    window.exit_button.click()
    assert ended == [1]
    assert window.running.text() == "PCSX2 was ended."
    assert not window.exit_button.isEnabled()
    window.pcsx2_end = lambda: []
    window.on_exit_pcsx2()
    assert window.running.text() == "PCSX2 was not running."
    window.close()


def test_pcsx2_processes_are_found_and_ended_with_what_they_started():
    """The matcher finds PCSX2's process; end() ends what it started first, then PCSX2."""
    listed = [(10, 1, "pcsx2-qt.exe"), (20, 10, "child.exe"), (30, 1, "explorer.exe")]
    sent: list[int] = []
    assert processes.find(memcards.is_pcsx2, lambda: listed) == [10]
    assert processes.end(processes.find(memcards.is_pcsx2, lambda: listed), lambda: listed, kill=sent.append)
    assert sent == [20, 10]
    assert memcards.pcsx2_running(lambda: listed) and not memcards.pcsx2_running(lambda: listed[1:])


def test_view_logs_shows_the_emulators_log_too(qapp, folders):
    """View logs (owner, 26-11-2026): two radio buttons above the log choose the app's log or what PCSX2 printed
    (emulator.log beside it, which the play mode writes with PCSX2's own log copied in: core's gamelog). The hint
    names the file shown. A line the app logs shows only while its own log is shown. Clear logs empties the log
    shown, with its older ones."""
    from pcsx2_manager import APP_NAME
    log = folders["log_path"]
    log.write_text("26-11-2026 10:00:00 INFO the app's line\n")
    emulator_log = log.with_name("emulator.log")
    emulator_log.write_text("26-11-2026 10:00:01 INFO PCSX2 started: ~/game\nprinted\n")
    older = log.with_name("emulator.log.1")
    older.write_text("old\n")
    window = _window(folders)
    page = window.log_page
    assert page.app_button.text() == APP_NAME and page.emulator_button.text() == "PCSX2"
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
    assert window.clean_pill.isHidden() and len(window.games) == 1 and first.file.is_file()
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
    make_disc(folders["user_home"] / "Games" / "PS2" / "One.iso", "SLUS_000.01")
    window = _window(folders)
    first, second = window.games
    put_in_steam(folders["steam_dir"], [first, second])
    window.refresh()
    window.table.selectRow(0)
    monkeypatch.setattr(KeepDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    window.on_remove_game()
    _wait(window, qapp)
    assert window.running.text() == "One: deleted One.iso (the disc image), its shortcut in Steam."
    assert not first.file.exists() and shortcuts.in_steam(folders["steam_dir"]) == {str(second.file)}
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
    asked = []
    monkeypatch.setattr(window, "_ask", lambda title, text: asked.append(text) and False)
    window.on_install()
    assert len(asked) == 1 and str(tmp_path) not in asked[0]
    window.close()


def test_uninstall_waits_until_the_emulator_is_closed(qapp, folders, monkeypatch):
    """Windows keeps files that are in use, so a removal beside a running PCSX2 left some and said it was removed."""
    from pcsx2_manager import emulator
    removed, said = [], []
    monkeypatch.setattr(emulator, "remove", removed.append)
    window = _window(folders, pcsx2_running=lambda: True)
    monkeypatch.setattr(window, "say", lambda text, ok=True, **_more: said.append((text, ok)))
    window.on_remove()
    assert removed == [] and said == [("PCSX2 is running. Close it first, then remove it.", False)]
    window.close()
