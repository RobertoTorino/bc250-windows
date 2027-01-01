# SPDX-License-Identifier: GPL-3.0-or-later
"""The portal window with the installers, downloads and dialogs replaced by fakes."""

from __future__ import annotations

import json
import shutil
import sys
from dataclasses import replace
from html import escape
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace

import pytest
from PyQt6.QtCore import QEventLoop, QTimer
from bc250_core.full import popups
from bc250_core.full.popups import MessageBox

from bc250_portal import main_window as mw
from bc250_portal.manifest import load
from bc250_portal.sources import Records, Sources
from bc250_core import platform
from bc250_core.platform import expand
from bc250_core.updates import ReleaseInfo
from conftest import SAMPLE, install_program

YES, CANCEL = MessageBox.Button.Yes, MessageBox.Button.Cancel
INSTALL = "powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1"         # the fixture's installer
CHECK = 'if ($LASTEXITCODE -ne 0) { throw "ended with exit status $LASTEXITCODE" }'    # after each command


class FakeSources(Sources):
    def __init__(self, work: Path):
        super().__init__(work)
        self.prepared: list[str] = []

    def prepare(self, entry, program=True):
        self.prepared.append(entry.key)
        folder = self.folder(entry)
        folder.mkdir(parents=True, exist_ok=True)
        return folder


@pytest.fixture
def launched(monkeypatch):
    calls = []
    monkeypatch.setattr(mw, "launch_hidden", lambda line, **kw: calls.append((line, kw.get("exit_file"))))
    return calls


@pytest.fixture
def window(qapp, home, settings_dir, tmp_path, launched):
    w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    yield w
    w.close()


def wait_for(predicate, ms=5000):
    loop = QEventLoop()
    timer = QTimer()
    timer.timeout.connect(lambda: predicate() and loop.quit())
    timer.start(20)
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    timer.stop()
    return predicate()


def entry_of(window, key):
    return next(e for e in window.entries if e.key == key)


def menu_texts(window, key) -> list[str]:
    return [a.text() for a in window.tile_menu(entry_of(window, key)).actions() if not a.isSeparator()]


def test_board_test_first_without_uninstall(window):
    keys = list(window.states)
    assert keys[0] == "check"
    assert "Uninstall" not in menu_texts(window, "check")
    assert "Uninstall" in menu_texts(window, "gpu")
    assert "Open" in menu_texts(window, "acpi")
    assert menu_texts(window, "cores")[0] == "Open"                                     # Core Unlock: one window
    assert menu_texts(window, "compute")[0] == "Open"                                   # CU Unlock: one window


def test_every_app_has_its_icon(qapp, home, settings_dir, tmp_path, launched):
    entries = load(SAMPLE)
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    for key, state in w.states.items():
        assert (mw.APP_ICONS / f"{state.entry.key}.webp").is_file(), key       # a quickfix's tile: its app's icon
        assert state.has_icon, key
        assert not w.big.tiles[key].pixmap.isNull(), key
    w.close()


def test_the_quickfixes_are_tiles_of_their_own(window, home, launched, monkeypatch):
    """Win Quickfix: a tile per quickfix in System, none of its own (owner, 15-11-2026); each opens its quickfix,
    and the board warning names the quickfix that changes the board."""
    quickfixes = entry_of(window, "quickfix")
    tiles = [key for key in window.big.tiles if key.startswith("quickfix")]
    assert tiles == [f"quickfix/{h.key}" for h in quickfixes.quickfixes] and "quickfix" not in window.big.tiles
    assert {window.big.entries[key].category for key in tiles} == {"system"}
    tools, metrics = window.states["quickfix/tools"], window.states["quickfix/metrics"]
    assert tools.title == "Quickfix" and "Changes the board" not in tools.tooltip
    assert "Changes the board" in metrics.tooltip and "config.toml" in metrics.tooltip
    install_program("quickfix")
    window.records.set("quickfix", quickfixes.tag)
    window.refresh()
    assert tools.status == metrics.status == "Installed" and tools.opens
    assert menu_texts(window, "quickfix") == ["Open", "Reinstall", "Shortcut to Desktop"]   # no Uninstall: it comes
    # with the portal
    opened, asked = [], []
    monkeypatch.setattr(window, "open_app", lambda entry, command: opened.append((entry.name, command)))
    window.big.tiles["quickfix/tools"].click()
    assert opened == [("Quickfix", "%LOCALAPPDATA%\\bc250-windows-suite\\win-quickfix\\app\\Win-Quickfix.exe tools")]
    monkeypatch.undo()
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: (asked.append(f"{a[1]}\n\n{a[2]}"), CANCEL)[1])
    monkeypatch.setattr(mw.subprocess, "Popen", lambda *a, **k: pytest.fail("canceled: nothing starts"))
    window.big.tiles["quickfix/metrics"].click()
    assert asked and "Fix GPU Metrics changes how your BC-250 runs" in asked[0]


def test_a_quickfixes_tile_installs_its_app(window, launched, monkeypatch, home):
    """Reinstall on a quickfix's tile reinstalls Win Quickfix: one install, recorded under the app's key."""
    install_program("quickfix")
    window.refresh()
    tile = window.big.entries["quickfix/crashdump"]
    assert window.states["quickfix/crashdump"].reinstall                 # installed, but not by this portal
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: pytest.fail("installing changes nothing"))
    assert window.update_action(tile)
    assert wait_for(lambda: launched)
    assert window.pending.entry is entry_of(window, "quickfix")
    assert {window.states[k].status for k in window.states if k.startswith("quickfix/")} == {"Installing…"}


def test_open_menu_shows_each_window_icon(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    """An app opened two ways lists both, each with an icon: its own from LAUNCH_ICON_FILES, else the app's."""
    entries = [replace(e, launch=(("Bisect", "%LOCALAPPDATA%\\a.exe"), ("Unlock", "%LOCALAPPDATA%\\b.exe")))
               if e.key == "cores" else e for e in load(SAMPLE)]
    monkeypatch.setattr(mw, "LAUNCH_ICON_FILES", {("cores", "Unlock"): "cores"})
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    try:
        menu = w.tile_menu(entry_of(w, "cores"))
        actions = menu.actions()[:2]
        assert [a.text() for a in actions] == ["Bisect", "Unlock"]
        assert all(not menu.glyphs[a].isNull() for a in actions)
    finally:
        w.close()


def test_an_app_without_an_icon_file_still_has_a_tile(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    monkeypatch.setattr(mw, "APP_ICONS", tmp_path / "no-icons")
    w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    assert all(not state.has_icon for state in w.states.values())
    assert all(not tile.pixmap.isNull() for tile in w.big.tiles.values())      # the category's icon
    w.close()


def test_short_names_drop_the_suite_prefix(window):
    assert mw.short_name("Win Board Test") == "Board Test"
    assert mw.short_name("Media Tool") == "Media Tool"
    assert window.states["gpu"].title == "GPU Manager"
    assert "Win GPU Manager" in window.states["gpu"].tooltip     # the full name on hover
    assert window.big.tiles["gpu"].toolTip() == window.states["gpu"].tooltip
    assert window.states["cec"].title == "CEC Manager"
    assert window.states["datstation"].title == "DatStation"                 # apps.toml's short


def test_a_tile_opens_only_an_installed_program(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    entries = [replace(e, launch=()) if e.key == "gpu" else e for e in load(SAMPLE)]
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    acpi = w.states["acpi"]
    assert not acpi.opens and "Not installed" in acpi.tooltip
    for key in ("gpu", "acpi"):
        install_program(key)
    w.refresh()
    assert acpi.opens and "Press it to open it." in acpi.tooltip
    assert not w.states["gpu"].opens                                   # not a program
    assert "Open" not in menu_texts(w, "gpu")
    opened = []
    monkeypatch.setattr(w, "open_app", lambda entry, command: opened.append(command))
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: YES)
    w.big.tiles["acpi"].click()
    assert opened == ["%LOCALAPPDATA%\\bc250-windows-suite\\win-acpi\\app\\Win-Persistent-ACPI.exe"]
    w.close()


def test_icon_is_greyed_until_installed(window, home):
    tile = window.big.tiles["overlay"]
    grey = tile.pixmap.cacheKey()
    assert grey == window.big.art("sustainable", "overlay", False).cacheKey()
    install_program("overlay")
    window.refresh()
    assert tile.pixmap.cacheKey() == window.big.art("sustainable", "overlay", True).cacheKey() != grey


def test_an_app_that_changes_the_board_has_a_triangle(window, home):
    assert window.big.tiles["gpu"].board                        # installed or not
    install_program("gpu")
    window.records.set("gpu", entry_of(window, "gpu").tag)
    window.refresh()
    assert window.big.tiles["gpu"].board and window.big.tiles["gpu"].marker == ""
    assert not window.big.tiles["overlay"].board
    # On hover, what the app changes and how that is undone (apps.toml's board_change), in orange
    assert f"<p style='color:{mw.ORANGE};'><b>Changes the board.</b> " + \
        escape(entry_of(window, "gpu").board_change) in window.states["gpu"].tooltip
    assert "Changes the board." not in window.states["overlay"].tooltip


def test_states_follow_detection_and_records(window, home):
    state = window.states["gpu"]
    assert state.status == "Not installed" and state.action == "Install"
    assert "Uninstall" in menu_texts(window, "gpu")
    assert not [a for a in window.tile_menu(state.entry).actions() if a.text() == "Uninstall"][0].isEnabled()
    install_program("gpu")
    window.refresh()
    assert state.status == "Reinstall needed" and state.action == "Reinstall"
    assert [a for a in window.tile_menu(state.entry).actions() if a.text() == "Uninstall"][0].isEnabled()
    window.records.set("gpu", entry_of(window, "gpu").tag)
    window.refresh()
    assert state.status == "Installed" and state.action == "Reinstall"
    window.records.set("gpu", "gpu-v0.0.9")
    window.refresh()
    assert state.status == "Update" and state.action == "Update"


def test_board_test_has_only_reinstall(window, home):
    """With the arrow into a tray, as every app (owner, 14-10-2026), and the version it reinstalls."""
    state = window.states["check"]
    install_program("check")
    window.records.set("check", state.entry.tag)
    window.refresh()
    assert state.action_tip == f"Reinstall Win Board Test v{state.entry.version}"
    assert menu_texts(window, "check") == ["Open", "Reinstall", "Shortcut to Desktop"]
    assert not state.reinstall
    window.records.set("check", "")                                      # not installed by the portal
    window.refresh()
    assert state.reinstall and window.big.tiles["check"].marker == "reinstall"


def test_board_change_needs_confirmation(window, launched, monkeypatch):
    asked = []
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: (asked.append(f"{a[1]}\n\n{a[2]}"), CANCEL)[1])
    window.install(entry_of(window, "acpi"))
    assert asked and "changes how your BC-250 runs" in asked[0]
    assert window.sources.prepared == [] and launched == []                 # canceled: nothing happens


def test_no_warning_for_board_test(window, launched, monkeypatch):
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: pytest.fail("no board warning expected"))
    window.install(window.entries[0])
    assert wait_for(lambda: launched)
    line, exit_file = launched[0]
    assert line.endswith(f"; {INSTALL}; {CHECK}") and "local-check" not in line
    assert window.pending is not None and window.states["check"].status == "Installing…"
    assert window.big.tiles["check"].marker in ("installing", "updating")
    install = [a for a in window.tile_menu(entry_of(window, "gpu")).actions() if a.text() == "Install"][0]
    assert not install.isEnabled()                                      # one action at a time


def test_install_success_records_tag(window, launched, monkeypatch, home):
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: YES)
    entry = entry_of(window, "gpu")
    window.install(entry)
    assert wait_for(lambda: launched)
    _, exit_file = launched[0]
    install_program("gpu")
    exit_file.write_text("0\n")
    old = window.sources.work / "gpu-v0.0.9"                          # the release it updates from
    old.mkdir(parents=True)
    window._check_pending()
    assert window.pending is None
    assert window.records.get("gpu") == entry.tag
    assert not old.exists() and window.sources.folder(entry).is_dir()      # only the installed release stays
    assert window.states["gpu"].status == "Installed"


def test_failed_install_warns_and_records_nothing(window, launched, monkeypatch):
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: YES)
    entry = entry_of(window, "upscaler")
    window.install(entry)
    assert wait_for(lambda: launched)
    shown = []
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: shown.append(f"{a[1]}\n\n{a[2]}"))
    launched[0][1].write_text("1\n")
    window._check_pending()
    assert window.records.get("upscaler") == "" and shown and "exit status 1" in shown[0]


def test_uninstall_forgets_release(window, launched, monkeypatch, home):
    entry = entry_of(window, "upscaler")
    install_program("upscaler")
    window.records.set("upscaler", entry.tag)
    window.refresh()
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: YES)
    [a for a in window.tile_menu(entry).actions() if a.text() == "Uninstall"][0].trigger()
    assert wait_for(lambda: launched)
    line, exit_file = launched[0]
    assert line.endswith(f"; {INSTALL} --uninstall; {CHECK}")
    exit_file.write_text("0\n")
    window._check_pending()
    assert window.records.get("upscaler") == ""
    assert not window.sources.folder(entry).exists()


def test_an_installer_that_does_not_end_can_be_abandoned(window, launched, monkeypatch):
    window.install(window.entries[0])
    assert wait_for(lambda: launched)
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: YES)
    window._on_refresh()
    assert window.pending is None
    assert [a for a in window.tile_menu(entry_of(window, "gpu")).actions() if a.text() == "Install"][0].isEnabled()


def test_ps_line_quotes_the_folder_and_checks_each_command():
    line = mw.ps_line(PureWindowsPath("C:\\it's here"), ("one.exe", "two.exe"))
    assert line == f"Set-Location -LiteralPath 'C:\\it''s here'; one.exe; {CHECK}; two.exe; {CHECK}"


def tab_text(window, category: str) -> str:
    return window.big.bar.tabText(window.big.categories.index(category))


def test_orange_dot_and_count_for_updates(window, home):
    for key in ("gpu", "upscaler"):
        install_program(key)
    window.records.set("gpu", "gpu-v0.0.9")              # older than the pin: an update
    window.records.set("upscaler", entry_of(window, "upscaler").tag)   # the pinned one
    window.refresh()
    assert window.states["gpu"].update and window.big.tiles["gpu"].marker == "update"
    assert not window.states["upscaler"].update
    assert "gpu-v0.0.9" in window.states["gpu"].tooltip
    assert window.big.notice.text() == "● 1 update" and window.big.notice.isVisibleTo(window.big)
    assert window.notice_lines == [("gpu", "GPU Manager (Sustainable): update to v"
                                    f"{entry_of(window, 'gpu').version}, installed from gpu-v0.0.9")]
    assert [a.text() for a in window.notice_menu().actions()] == [window.notice_lines[0][1]]
    assert "HelixSR" not in window.big.notice.text()
    assert tab_text(window, "sustainable") == "Sustainable  ● 1"                # the count on its tab
    assert tab_text(window, "graphics") == "Graphics"
    bar = window.big.bar                                # orange, also on the open tab (owner, 02-12-2026)
    assert bar.currentIndex() == window.big.categories.index("sustainable") and f"color:{mw.RED};" in bar.styleSheet()
    window.records.set("gpu", entry_of(window, "gpu").tag)
    window.refresh()
    assert "color:white;" in bar.styleSheet()
    assert not window.states["gpu"].update and window.big.notice.isHidden() and window.notice_lines == []
    assert tab_text(window, "sustainable") == "Sustainable"
    assert "No updates" in window.updates_button.toolTip()


def test_the_installed_line_counts_installed_of_listed(qapp, home, settings_dir, tmp_path, launched):
    """Installed apps: installed / listed, a withdrawn app not counted (owner, 21-10-2026)."""
    entries = [replace(e, withdrawn="test") if e.key == "sftp" else e for e in load(SAMPLE)]
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    listed = len(entries) - 1
    assert w.big.installed.text() == f"0/{listed} installed"
    for key in ("gpu", "upscaler"):
        install_program(key)
    w.refresh()
    assert w.big.installed.text() == f"2/{listed} installed" and f"2 of the {listed} apps" in w.big.installed.toolTip()
    w.close()


def test_install_all_updates_one_after_the_other(window, launched, monkeypatch, home):
    """Install all updates: one question for every app the notice names (owner, 21-10-2026), with the board warning
    when one changes the board; then one after the other, the next only when the one before ended (an installer
    still running holds the batch); one message at the end names those that failed."""
    for key in ("gpu", "upscaler", "acpi"):
        install_program(key)
    window.records.set("gpu", "gpu-v0.0.9")                  # an update
    window.records.set("upscaler", "upscaler-v0.0.1")        # an update
    window.refresh()                                         # acpi: installed, not recorded: a reinstall
    keys = [entry.key for entry, _ in window.marked]
    assert set(keys) == {"gpu", "upscaler", "acpi"}
    assert window.big.notice.text() == "● 2 updates, 1 reinstall"
    pill = window.updates_button
    assert pill.badge == "3" and pill.isEnabled() and "all 3" in pill.toolTip()
    asked = []
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: (asked.append(f"{a[1]}\n\n{a[2]}"), CANCEL)[1])
    pill.click()
    assert "Install these 3 updates" in asked[0] and "change how your BC-250 runs" in asked[0]   # acpi
    assert window.batch is None and launched == []                          # canceled: nothing happens
    assert "<li>" in asked[0]
    window._start_batch([entry for entry, _ in window.marked] * 3, "apps", pill)
    assert "<li>" not in asked[1] and "Install these 9 apps" in asked[1]     # a long list fits as a sentence
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: YES)
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: pytest.fail("one question only"))
    pill.click()
    assert wait_for(lambda: len(launched) == 1)
    assert window.sources.prepared == [keys[0]] and pill.badge == "1/3" and not pill.isEnabled()
    # Its installer still runs: no exit file yet, so the batch waits too.
    window._check_pending()
    assert window.pending is not None and len(launched) == 1
    launched[0][1].write_text("0\n")
    window._check_pending()
    assert wait_for(lambda: len(launched) == 2) and window.records.get(keys[0]) != ""
    launched[1][1].write_text("1\n")                          # a failure: the batch goes on
    window._check_pending()
    assert wait_for(lambda: len(launched) == 3) and pill.badge == "3/3"
    shown = []
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: shown.append(f"{a[1]}\n\n{a[2]}"))
    launched[2][1].write_text("0\n")
    window._check_pending()
    assert window.batch is None and not window.busy() and window.sources.prepared == keys
    assert len(shown) == 1 and "1 of the 3 updates did not install" in shown[0] and "exit status 1" in shown[0]
    failed = entry_of(window, keys[1])
    assert failed.name in shown[0] and [e.key for e, _ in window.marked] == [keys[1]]
    assert pill.badge == "1" and pill.isEnabled() and "1 the notice names" in pill.toolTip()


def test_stop_waiting_ends_the_batch(window, launched, monkeypatch, home):
    for key in ("gpu", "upscaler"):
        install_program(key)
    window.records.set("gpu", "gpu-v0.0.9")
    window.records.set("upscaler", "upscaler-v0.0.1")
    window.refresh()
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: YES)
    asked = []
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: (asked.append(f"{a[1]}\n\n{a[2]}"), YES)[1])
    window.install_all()
    assert wait_for(lambda: launched)
    window._on_refresh()                                     # its installer hangs
    assert "The rest of the batch (1) is not installed then." in asked[-1]
    assert window.batch is None and window.pending is None and len(launched) == 1
    assert window.updates_button.badge == "2" and window.updates_button.isEnabled()


def test_install_all_apps_is_a_symbol_that_fills_the_open_category(window, launched, monkeypatch, qapp):
    """Install all apps (owner, 26-10-2026; in the header since the tabs went, 01-11-2026, a big symbol since
    05-11-2026, the number of apps of the open category not installed yet in its tooltip). A click installs them as
    one batch with one question; its badge shows the batch's progress; it is disabled once every app of the category
    is installed."""
    pill = window.apps_button
    expected = [e for e in window.entries if e.category == "sustainable"]
    assert window.shown_category() == "sustainable" and window.missing("sustainable") == expected
    assert pill.badge == "" and pill.toolTip().startswith("Install all apps.") and pill.isEnabled()
    assert pill.colour == window.updates_button.colour == mw.ORANGE       # orange with something to install
    assert f"all {len(expected)} apps on Sustainable" in pill.toolTip()
    asked = []
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: (asked.append(f"{a[1]}\n\n{a[2]}"), CANCEL)[1])
    pill.click()
    assert f"Install these {len(expected)} apps on Sustainable" in asked[0] and "change how your BC-250 runs" in asked[0]
    assert "Fan Control" in asked[0] and "Upscaler" not in asked[0]
    assert window.batch is None and launched == []
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: YES)
    pill.click()
    assert wait_for(lambda: len(launched) == 1)
    assert window.sources.prepared == [expected[0].key]
    assert pill.badge == f"1/{len(expected)}" and not pill.isEnabled()
    assert window.updates_button.badge == "" and not window.updates_button.isEnabled()
    done: set[str] = set()                                   # some detect paths are under /opt: not writable here
    monkeypatch.setattr(mw, "is_installed", lambda entry: entry.key in done)
    for i, entry in enumerate(expected):
        launched[i][1].write_text("0\n")
        done.add(entry.key)
        window._check_pending()
        if i + 1 < len(expected):
            assert wait_for(lambda i=i: len(launched) == i + 2)
    assert window.batch is None and not window.busy()
    assert window.sources.prepared == [e.key for e in expected]
    assert pill.badge == "" and not pill.isEnabled()
    assert pill.toolTip() == "Install all apps. Every app on Sustainable is installed."
    window.big.bar.setCurrentIndex(window.big.categories.index("graphics"))
    assert pill.isEnabled() and "on Graphics" in pill.toolTip()
    monkeypatch.setattr(window, "shown_category", lambda: "development")        # a tab without apps
    window._show_apps_button()
    assert not pill.isEnabled() and "There are no apps on " in pill.toolTip()
    monkeypatch.undo()
    monkeypatch.setattr(mw, "is_installed", lambda entry: entry.key in done)
    window.big.bar.setCurrentIndex(0)
    pill.click()
    assert window.batch is None and len(launched) == len(expected)         # disabled: nothing happens


def test_no_updates_no_batch(window, launched):
    assert window.updates_button.badge == "" and not window.updates_button.isEnabled()
    assert "No updates" in window.updates_button.toolTip()
    window.install_all()
    assert window.batch is None and launched == []


def test_updates_outside_the_suite(window, home):
    """The update's dot on the app's tile, and its name on hover (owner, 16-12-2026: no text on a tile)."""
    from bc250_core import upstream
    helix = upstream.Outside("HelixSR", "1.8.1", "1.9.3", "2026-10-16", "https://x/v1.9.3",
                             "Get HelixSR… on the Setup page updates it.")
    upstream.publish("upscaler", [helix])
    upstream.publish("pcsx2", [upstream.Outside("PCSX2 nightly", "2.9.127", "2.9.128")])
    window.refresh()
    assert not hasattr(window.big, "outside")
    assert window.big.tiles["upscaler"].marker == ""                            # neither app is installed
    install_program("upscaler")
    window.records.set("upscaler", entry_of(window, "upscaler").tag)
    window.refresh()
    assert window.big.notice.isHidden()                                         # the notice is the suite's updates
    tile = window.big.tiles["upscaler"]
    assert tile.marker == "update" and "HelixSR 1.9.3 is out" in tile.toolTip()
    assert not any("●" in tab_text(window, c) for c in window.big.categories)   # the dots are the suite's updates
    # Beside an update of the suite's own:
    install_program("gpu")
    window.records.set("gpu", "gpu-v0.0.9")
    window.refresh()
    assert window.big.notice.text() == "● 1 update"
    assert window.big.tiles["gpu"].marker == "update"
    # The app found nothing more to install; the portal sees it when its window is active again.
    upstream.publish("upscaler", [])
    window.show_notice(window.marked)
    assert tile.marker == "" and "is out" not in tile.toolTip()


def test_circular_arrow_and_count_for_reinstalls(window, home):
    # Installed but not recorded: by hand, or under an earlier key that RENAMED does not know (shadps4 became
    # shadps4-manager before RENAMED existed).
    for key in ("gpu", "upscaler"):
        install_program(key)
    window.records.set("upscaler", "upscaler-v0.0.1")                          # an update, for the count
    window.refresh()
    state = window.states["gpu"]
    assert state.status == "Reinstall needed" and state.reinstall and not state.update
    assert "Reinstall needed" in state.tooltip and "version is unknown" in state.tooltip
    assert state.action_tip.startswith("Reinstall ") and window.big.tiles["gpu"].marker == "reinstall"
    assert not window.states["upscaler"].reinstall and window.states["upscaler"].update
    assert window.big.notice.text() == "● 1 update, 1 reinstall"
    assert ("gpu", "GPU Manager (Sustainable): reinstall needed, its version is unknown") in window.notice_lines
    window.records.remove("upscaler")
    expand(entry_of(window, "upscaler").detect[0]).unlink()
    window.refresh()
    assert window.big.notice.text() == "● 1 reinstall"
    window.records.set("gpu", entry_of(window, "gpu").tag)
    window.refresh()
    assert not state.reinstall and state.status == "Installed" and window.big.notice.isHidden()


def test_not_installed_and_withdrawn_need_no_reinstall(qapp, home, settings_dir, tmp_path, launched):
    entries = [replace(e, withdrawn="test") if e.key == "gpu" else e for e in load(SAMPLE)]
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    install_program("gpu")
    w.refresh()
    assert not w.states["gpu"].reinstall                                # the portal removes it instead
    assert not w.states["overlay"].reinstall                             # not installed
    w.close()


def test_local_build_banner(qapp, home, settings_dir, tmp_path, launched, window):
    assert window.big.banner.isHidden()                         # a published release: no banner
    w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      local_build=Path("/home/me/bc250-windows-suite"))
    assert not w.big.banner.isHidden()
    assert f"checkout {Path('/home/me/bc250-windows-suite')}" in w.big.banner.text()     # the system's separators
    w.close()


def portal_window(tmp_path, release):
    return mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                         portal_check=lambda: release)


def test_the_portal_downloads_progress_reads_the_zip_coming_in(qapp, home, settings_dir, tmp_path, launched):
    """The progress reads <tag>.zip.part, the file the download writes (sources.fetch_portal)."""
    release = ReleaseInfo(version="99.0.0", tag="portal-v99.0.0", url="https://example.invalid/r")
    w = portal_window(tmp_path, release)
    assert wait_for(lambda: w.portal_update is not None)
    assert w.portal_downloaded() == ""
    w.portal_work().mkdir(parents=True, exist_ok=True)
    (w.portal_work() / "portal-v99.0.0.zip.part").write_bytes(b"x" * 3_000_000)
    assert w.portal_downloaded() == " 3 MB"
    w.close()


def test_newer_portal_release_is_offered(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    """The orange banner beside the category strip (owner, 04-11-2026, as the Windows Portable Suite's portal); a
    click on it updates the portal, as Y does."""
    release = ReleaseInfo(version="99.0.0", tag="portal-v99.0.0", url="https://example.invalid/r", published="2030-01-01")
    w = portal_window(tmp_path, release)
    banner = w.big.update_banner
    assert wait_for(lambda: not banner.isHidden())
    assert banner.text() == "UPDATE AVAILABLE, PRESS Y TO UPDATE"
    assert "Portal 99.0.0 is available. Released 2030-01-01." in banner.toolTip() and "Press Y" in banner.toolTip()
    assert banner in w.big.controls                                     # the focus reaches it, Enter presses it
    started = []
    monkeypatch.setattr(w, "install_portal_update", lambda: started.append(1))
    banner.click()
    assert started == [1]
    w._gamepad_action("update")                                         # Y, on any tile or none
    assert started == [1]                                               # not while the window is not active
    monkeypatch.setattr(mw.QApplication, "activeWindow", staticmethod(lambda: w))
    w._gamepad_action("update")
    assert started == [1, 1]
    w.close()


def test_a_new_build_of_this_version_is_offered(qapp, home, settings_dir, tmp_path, launched):
    """A release built again under the portal's own version (owner, 03-11-2026): offered when its zip's sha256
    differs from the build this portal came from; not from a checkout, not for the same build."""
    from bc250_portal import __version__
    from bc250_portal.portal_update import PortalUpdate
    same = ReleaseInfo(version=__version__, tag=f"portal-v{__version__}", url="https://example.invalid/r")
    update = PortalUpdate(same, [], "a" * 64)
    for build, shown in ((None, False), ("a" * 64, False), ("b" * 64, True), ("", True)):
        w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                          portal_check=lambda: update, build=build)
        assert wait_for(lambda w=w: not w.portal_checker.running, 3000)
        assert w.big.update_banner.isHidden() is not shown, build
        if shown:
            assert w.big.update_banner.toolTip().startswith(f"Portal {__version__}: a new build of this version.")
        w.close()
    w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      portal_check=lambda: PortalUpdate(same, [], ""), build="b" * 64)   # no SHA256SUMS: no offer
    assert wait_for(lambda: not w.portal_checker.running, 3000) and w.big.update_banner.isHidden()
    w.close()


def test_a_download_counts_its_megabytes(window, tmp_path):
    """The tile says how far a download is (owner, 03-11-2026: Downloading… for a 90 MB release looked like a hang):
    the part file's size, read every PROGRESS_MS while the job runs."""
    entry = entry_of(window, "gpu")
    part = tmp_path / "work" / f".{entry.tag}.part" / entry.asset
    window._job = (entry, "install")
    window.refresh()
    assert window.states["gpu"].busy == "Downloading…"
    part.parent.mkdir(parents=True)
    with part.open("wb") as fh:
        fh.truncate(40_000_000)
    window.refresh()
    assert window.states["gpu"].busy == "Downloading… 40 MB"
    window._job = None
    window.refresh()
    assert window.states["gpu"].busy == ""


def test_the_exit_asks_nothing(window, monkeypatch):
    """Escape (B) and the close symbol close the portal without a question (owner, 12-11-2026). Only while a download
    or an install runs they ask, No the default, and say what exiting does to it."""
    closed, asked = [], []
    window.close = lambda: closed.append(1)
    answer = [MessageBox.Button.No]
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: (asked.append(a), answer[0])[1])
    window.escape()
    assert closed == [1] and asked == [] and window.exit_confirmed
    window.close_button.click()
    assert closed == [1, 1] and asked == []
    window.big.show_settings(True)
    window.escape()                                             # on the Settings page B goes back ...
    assert closed == [1, 1] and not window.big.in_settings()
    window.big.show_settings(True)
    window.close_button.click()                                 # ... and the close symbol closes
    assert closed == [1, 1, 1]
    window.big.show_settings(False)
    window._job = (entry_of(window, "gpu"), "install")
    window.escape()
    assert closed == [1, 1, 1] and asked[-1][1:3] == (mw.EXIT_QUESTION, "The download stops.")
    assert asked[-1][3] == MessageBox.Button.Yes | MessageBox.Button.No
    assert asked[-1][4] == MessageBox.Button.No
    answer[0] = YES
    window.close_button.click()
    assert closed == [1, 1, 1, 1] and len(asked) == 2
    window._job = None


def test_another_app_can_ask_the_portal_to_close(window, monkeypatch):
    """Win Game Benchmark before a series: no question, since core asks only while nothing runs."""
    monkeypatch.setattr(window, "confirm_exit", lambda: pytest.fail("asked"))
    window.show()
    window.quit_when_asked()
    assert not window.isVisible() and window.exit_confirmed


def test_the_desktops_close_asks_only_while_something_runs(window, monkeypatch):
    from PyQt6.QtGui import QCloseEvent
    asked = []
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: (asked.append(a), MessageBox.Button.No)[1])
    window._job = (entry_of(window, "gpu"), "install")
    event = QCloseEvent()
    monkeypatch.setattr(event, "spontaneous", lambda: True)
    window.closeEvent(event)
    assert asked and not event.isAccepted()
    asked.clear()
    window._job = None
    event = QCloseEvent()
    monkeypatch.setattr(event, "spontaneous", lambda: True)
    window.closeEvent(event)                                    # Alt+F4 with nothing running: no question
    assert asked == [] and event.isAccepted()


def test_a_shortcut_starts_its_program(window, monkeypatch, tmp_path):
    """The header's shortcuts (owner, 12-11-2026): the file manager, Steam, Discord, YouTube and Twitch in Brave
    Browser, GitHub, Windows' Bluetooth, network, sound and display settings, and Snipping Tool (owner, 02-12-2026).
    A program is started with its
    arguments; a folder, an address and a page of Settings are opened as Windows opens them. One whose program is
    missing says what is needed and starts nothing."""
    from bc250_portal import shortcuts
    started, opened, said = [], [], []
    window.launch = lambda argv: (started.append(argv), True)[1]
    window.open_target = lambda target: (opened.append(target), True)[1]
    monkeypatch.setattr(MessageBox, "information", lambda *a, **k: said.append(f"{a[1]}\n\n{a[2]}"))
    monkeypatch.setattr(MessageBox, "critical", lambda *a, **k: said.append(f"{a[1]}\n\n{a[2]}"))
    (tmp_path / "steam.exe").write_bytes(b"")
    brave = tmp_path / "brave.exe"
    monkeypatch.setattr(shortcuts.core_steam, "windows_steam", lambda: tmp_path)
    monkeypatch.setattr(shortcuts, "app_path", lambda program: tmp_path / program)
    for button in window.shortcut_buttons:
        button.click()
    assert started == [[str(tmp_path / "steam.exe")],
                       [str(brave), "--start-maximized", "https://discord.com/app"],
                       [str(brave), "--start-maximized", "https://www.youtube.com/"],
                       [str(brave), "--start-maximized", "https://www.twitch.tv/"],
                       [str(tmp_path / "SnippingTool.exe")]]
    assert opened == [str(Path.home()), "https://github.com/", "ms-settings:bluetooth", "ms-settings:network",
                      "ms-settings:sound", "ms-settings:display"] and said == []
    started.clear()
    opened.clear()
    monkeypatch.setattr(shortcuts, "app_path", lambda program: None)        # Brave Browser is not installed
    window.youtube_button.click()
    assert started == [] and "Brave Browser is required" in said[-1]
    window.discord_button.click()
    assert started == [] and "to open Discord" in said[-1]
    window.twitch_button.click()
    assert started == [] and "to open Twitch" in said[-1]
    monkeypatch.setattr(shortcuts, "_snipping_tool", lambda: None)
    window.screenshot_button.click()
    assert started == [] and "Snipping Tool could not be found" in said[-1]
    monkeypatch.setattr(shortcuts.core_steam, "windows_steam", lambda: None)
    window.steam_button.click()
    assert started == [] and "Steam is not installed" in said[-1]
    window.open_target = lambda target: False                   # Windows could not open it
    window.files_button.click()
    assert "The file manager could not be started" in said[-1]
    window.bluetooth_button.click()
    assert "The Bluetooth settings could not be started\n\nms-settings:bluetooth" in said[-1]


def test_a_key_for_each_controller_action(window, monkeypatch):
    """Steam's desktop layout turns a pad's buttons into keys (owner, 05-11-2026): U, S, K and M do what Y, ☰, R3 and
    X do, for the buttons it gives no key of their own."""
    done = []
    monkeypatch.setattr(window, "act", done.append)
    for shortcut in window.action_shortcuts:
        shortcut.activated.emit()
    assert [s.key().toString() for s in window.action_shortcuts] == ["U", "S", "K", "M"]
    assert done == ["update", "settings", "keyboard", "menu"]
    assert sorted(mw.ACTION_KEYS.values()) == ["keyboard", "menu", "settings", "update"]


def test_the_s_key_opens_the_settings(window):
    window.act("settings")
    assert window.big.in_settings()
    window.act("settings")
    assert not window.big.in_settings()


def test_the_arrow_keys_move_between_a_questions_buttons(window, qapp, monkeypatch):
    """With Steam's desktop layout a controller is the arrow keys and Enter: the portal's questions take them as they
    are. No has the focus at first, and Escape is no."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QPushButton

    def shown(dialog):
        popups.dress(dialog)
        dialog.show()
        qapp.processEvents()
        return {button.text(): button for button in dialog.findChildren(QPushButton)}

    def enter(dialog):
        buttons = shown(dialog)
        assert buttons["Stay"].hasFocus()
        for key, now in ((Qt.Key.Key_Left, "Exit"), (Qt.Key.Key_Right, "Stay"), (Qt.Key.Key_Up, "Exit")):
            QTest.keyClick(qapp.focusWidget(), key)
            qapp.processEvents()
            assert qapp.focusWidget() is buttons[now]
        QTest.keyClick(buttons["Exit"], Qt.Key.Key_Return)              # Enter (A) presses the focused button

    monkeypatch.setattr(window, "busy", lambda: True)
    monkeypatch.setattr(popups, "ask", enter)
    assert window.confirm_exit()
    monkeypatch.setattr(popups, "ask", lambda dialog: QTest.keyClick(shown(dialog)["Stay"], Qt.Key.Key_Escape))
    assert not window.confirm_exit()


@pytest.mark.parametrize("release", [ReleaseInfo(version="0.0.1", tag="portal-v0.0.1"),
                                     ReleaseInfo(error="no connection (offline)"), ReleaseInfo()])
def test_no_portal_offer_when_not_newer_or_offline(qapp, home, settings_dir, tmp_path, launched, release):
    w = portal_window(tmp_path, release)
    assert wait_for(lambda: not w.portal_checker.running, 3000)
    assert w.big.update_banner.isHidden() and w.portal_update is None
    w.close()


def test_tiles_flow_in_file_order(window, qapp):
    window.show()
    big = window.big
    for category in ("sustainable", "gaming"):
        big.bar.setCurrentIndex(big.categories.index(category))
        tiles = [big.tiles[e.key] for e in window.entries if e.category == category]
        for width in (1400, 700, 1400):
            window.resize(width, 900)
            qapp.processEvents()
            columns = big.columns[category]
            grid = big.grids[category]
            places = [grid.getItemPosition(grid.indexOf(tile))[:2] for tile in tiles]
            assert places == [(i // columns, i % columns) for i in range(len(tiles))], width   # file order, by rows


def test_a_category_per_tab_in_order(window):
    assert [window.big.bar.tabText(i) for i in range(window.big.bar.count())] == [
        "Sustainable", "Graphics", "System", "Management", "Gaming", "Development"]     # Development last, no action tab
    assert window.big.categories == ["sustainable", "graphics", "system", "management", "gaming", "development"]
    for key, tile in window.big.tiles.items():
        inside = [c for c, grid in window.big.grids.items() if grid.indexOf(tile) >= 0]
        assert inside in ([window.states[key].entry.category], []), key    # laid out once its category opens
    assert {k for k, s in window.states.items() if s.entry.category == "graphics"} == {"upscaler", "ace", "mesh"}
    assert window.big.bar.currentIndex() == 0                               # the first category, the first time


def test_board_test_is_the_first_tile_on_sustainable(window):
    """Board Test is pinned as the first tile on Sustainable (owner, 20-10-2026)."""
    assert window.big.current_tiles()[0] is window.big.tiles["check"]
    assert window.big.grids["sustainable"].itemAtPosition(0, 0).widget() is window.big.tiles["check"]


def test_the_portal_always_opens_on_the_first_category(qapp, home, settings_dir, tmp_path, launched):
    """Whatever category was open last (owner, 20-10-2026)."""
    w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    w.big.bar.setCurrentIndex(w.big.categories.index("gaming"))
    w.close()
    again = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    assert again.big.bar.currentIndex() == 0 and again.big.current_category() == "sustainable"
    again.close()


def test_a_line_of_the_notice_goes_to_the_tile_of_its_app(window, home, qapp):
    window.show()
    qapp.processEvents()
    install_program("rpcs3")
    window.records.set("rpcs3", "rpcs3-v0.0.1")
    window.refresh()
    assert window.notice_lines[0][0] == "rpcs3" and "RPCS3 Manager (Gaming)" in window.notice_lines[0][1]
    window.notice_menu().actions()[0].trigger()
    assert window.big.current_category() == "gaming" and window.focusWidget() is window.big.tiles["rpcs3"]
    window.show_app("check")                                                    # on Sustainable
    assert window.big.current_category() == "sustainable" and window.focusWidget() is window.big.tiles["check"]


def test_the_development_tab_holds_only_the_dashboards_tile(window):
    """The Development tab (owner, 05-12-2026): one tile, Development Board, that starts Nexus Dashboard. It is not an
    app: no state, no menu, no update, and no app of the manifest is on it."""
    assert "package" not in window.states                         # Nexus Deps, a Nexus app since 07-11-2026
    assert not [e for e in window.tile_entries if e.category == "development"]
    assert window.big.bar.tabToolTip(window.big.categories.index("system")) == mw.CATEGORY_HINTS["system"]
    window.big.bar.setCurrentIndex(window.big.categories.index("development"))
    assert window.big.current_tiles() == [window.big.dashboard]
    assert window.big.dashboard not in window.big.tiles.values()
    assert window.big.dashboard.name == "Development Board"
    assert window.big.hint.full == "Dashboard for development only."
    assert window.big.bar.tabToolTip(window.big.categories.index("development")) == \
        mw.CATEGORY_HINTS["development"]
    window.big.dashboard.setFocus()
    assert window.big.focused_tile() is None                       # Y and M have no app to act on
    window.act("menu")
    assert not window.apps_button.isEnabled()                      # no app to install on the tab


def test_the_dashboards_tile_without_its_start_menu_entry(window, monkeypatch):
    """Without Nexus Dashboard's Start-menu entry the tile is gray, and a press says how to install it."""
    opened, told = [], []
    window.open_target = lambda target: (opened.append(target), True)[1]
    monkeypatch.setattr(mw.MessageBox, "information", lambda *a, **k: told.append(f"{a[1]}\n\n{a[2]}"))
    assert window.big.dashboard.toolTip() == mw.DASHBOARD_MISSING
    window.big.dashboard.click()
    assert told == [f"{mw.DASHBOARD_NAME} is missing\n\n{mw.DASHBOARD_MISSING}"] and opened == []


def test_the_dashboards_tile_opens_its_start_menu_entry(window, monkeypatch):
    """With the Start-menu entry dev\\dash\\install.ps1 writes, a press opens it as Windows opens a shortcut, and lets
    the dashboard's window take the front."""
    entry = mw.start_menu() / f"{mw.DASHBOARD_NAME}.lnk"
    entry.parent.mkdir(parents=True)
    entry.write_bytes(b"")
    opened, fronted = [], []
    window.open_target = lambda target: (opened.append(target), True)[1]
    monkeypatch.setattr(mw, "allow_foreground", lambda: fronted.append(True))
    window.refresh()
    assert window.big.dashboard.toolTip() == mw.DASHBOARD_FOUND
    window.big.bar.setCurrentIndex(window.big.categories.index("development"))
    window.big.dashboard.setFocus()
    window.act("accept")                                          # A or Enter, as on an app's tile
    assert opened == [entry] and fronted == [True]


def test_the_dashboard_that_cannot_be_opened_says_so(window, monkeypatch):
    entry = mw.start_menu() / f"{mw.DASHBOARD_NAME}.lnk"
    entry.parent.mkdir(parents=True)
    entry.write_bytes(b"")
    told = []
    window.open_target = lambda target: False                    # Windows could not open it
    monkeypatch.setattr(mw.MessageBox, "critical", lambda *a, **k: told.append(f"{a[1]}\n\n{a[2]}"))
    window.refresh()
    window.open_dashboard()
    assert told and told[0].startswith("Nexus Dashboard for Windows could not be started\n\n")


def test_no_category_without_its_apps(qapp, home, settings_dir, tmp_path, launched):
    entries = [e for e in load(SAMPLE) if e.category != "gaming"]
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    assert w.big.categories == ["sustainable", "graphics", "system", "management", "development"]
    w.close()


def test_portal_offer_names_the_app_updates(qapp, home, settings_dir, tmp_path, launched):
    from bc250_portal.portal_update import AppChange, PortalUpdate
    release = ReleaseInfo(version="99.0.0", tag="portal-v99.0.0", url="https://example.invalid/r", published="2030-01-01")
    update = PortalUpdate(release, [AppChange("Win ACE Queues", "0.1.0", "0.1.1"),
                                    AppChange("Win Memory Manager", "0.1.0", "0.1.1")])
    w = portal_window(tmp_path, update)
    assert wait_for(lambda: not w.big.update_banner.isHidden())
    tip = w.big.update_banner.toolTip()
    assert tip.startswith("Portal 99.0.0: updates ACE Queues and Memory Manager.")
    assert "App updates come with the portal" in tip and "Win Memory Manager: 0.1.0 → 0.1.1" in tip
    w.close()
    same = portal_window(tmp_path, PortalUpdate(release, []))
    assert wait_for(lambda: not same.big.update_banner.isHidden())
    assert "same app versions" in same.big.update_banner.toolTip()
    same.close()


def _portal_zip(folder: Path, tag: str) -> Path:
    import zipfile
    archive = folder / f"{tag}.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr(f"{tag}/install.ps1", "exit 0\n")
    return archive


def test_y_downloads_checks_and_installs_the_portal_then_restarts(qapp, home, settings_dir, tmp_path, launched,
                                                                  monkeypatch):
    """Y (or the banner) while a newer portal is out (owner, 04-11-2026, as the Windows Portable Suite's portal):
    its zip downloaded and checked, unpacked with the zip beside it (install.ps1 records the build), then the portal
    closes and PowerShell without a window runs its install.ps1 and starts the new portal. Windows does not replace a running
    program."""
    import hashlib
    from bc250_portal.portal_update import PortalUpdate
    tag = "portal-v99.0.0"
    archive = _portal_zip(tmp_path, tag)
    sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    exe = str(tmp_path / "app" / "Windows-Suite.exe")
    w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"), exe=exe)
    w.show()
    asked = []
    w.sources.download = lambda url, dest: (asked.append(url), shutil.copy(archive, dest))
    w._portal_checked(PortalUpdate(ReleaseInfo("99.0.0", tag, "https://example.invalid/r"), [], sha))
    monkeypatch.setattr(mw.QApplication, "activeWindow", staticmethod(lambda: w))
    w.pending = object()                                     # an app installs: the portal waits for it
    told = []
    monkeypatch.setattr(mw.MessageBox, "information", lambda *a, **k: told.append(f"{a[1]}\n\n{a[2]}"))
    w._gamepad_action("update")
    assert told == [f"The update waits\n\n{mw.WAIT_UPDATE}"] and asked == []
    w.pending = None
    quit_asked = []
    monkeypatch.setattr(mw.QCoreApplication, "quit", staticmethod(lambda: quit_asked.append(True)))
    w._gamepad_action("update")
    assert w.portal_stage == "download" and w.busy()
    assert wait_for(lambda: launched)
    assert asked == [f"{w.sources.repo_url}/releases/download/{tag}/{tag}.zip"]       # its sha256 was known
    folder = w.portal_work() / tag
    assert (folder / "install.ps1").is_file() and (w.portal_work() / f"{tag}.zip").is_file()
    line, _exit_file = launched[-1]
    assert line == mw.restart_line(folder, exe, w.update_failed)
    assert not w.isVisible() and quit_asked == [True] and not w.portal_stage


def test_the_restart_line_runs_the_installer_after_the_portal_has_ended(tmp_path):
    folder, exe = tmp_path / "it's here", r"C:\Users\x\Windows-Suite.exe"
    line = mw.restart_line(folder, exe, tmp_path / "failed")
    order = [f"Wait-Process -Id {mw.os.getpid()} -ErrorAction SilentlyContinue",
             f"Set-Location -LiteralPath '{str(folder).replace(chr(39), chr(39) * 2)}'",
             "powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1", "Set-Content -LiteralPath",
             f"Start-Process -FilePath '{exe}'"]
    assert [line.index(step) for step in order] == sorted(line.index(step) for step in order)
    assert "Start-Process" not in mw.restart_line(folder, "", tmp_path / "failed")    # from a checkout: nothing to start


@pytest.mark.skipif(shutil.which("powershell") is None, reason="Windows PowerShell")
@pytest.mark.parametrize("code", [0, 3])
def test_the_portal_starts_again_after_its_update_also_when_that_failed(tmp_path, monkeypatch, code):
    """The real PowerShell with a stand-in installer and portal: no window can say that it failed, so the file does."""
    folder, failed, log = tmp_path / "it's here", tmp_path / "failed", tmp_path / "update.log"
    folder.mkdir()
    (folder / "install.ps1").write_text(f"Write-Host 'installing \u00e9'\nexit {code}\n", encoding="utf-8-sig")
    portal, started = tmp_path / "portal.cmd", tmp_path / "started"
    portal.write_text(f'@echo started> "{started}"\n')
    monkeypatch.setattr(mw.os, "getpid", lambda: 999_999_999)                 # the portal has ended
    process = platform.launch_hidden(mw.restart_line(folder, str(portal), failed), log=log)
    assert process.wait(60) == bool(code) and wait_for(started.is_file, 10000)
    assert failed.is_file() == bool(code) and "installing \u00e9" in mw.last_lines(log)
    assert ("exit status 3" in mw.last_lines(log)) == bool(code)


def test_the_portal_says_once_that_its_update_failed(window, monkeypatch):
    shown = []
    monkeypatch.setattr(MessageBox, "critical", lambda *a, **k: shown.append(f"{a[1]}\n\n{a[2]}"))
    window.say_failed_update()
    assert shown == []
    window.update_failed.write_text("failed")
    window.update_log.write_text("==> Installing\n\nERROR: the disk is full\n")
    window.say_failed_update()
    window.say_failed_update()
    assert shown == ["The portal's update failed\n\n==> Installing\nERROR: the disk is full\n\nPress Y to try again."]


def test_a_failed_install_shows_its_last_lines(window, monkeypatch, tmp_path):
    """The installer has no window (owner, 31-12-2026), so the message has what it printed last. One that was ended
    from outside leaves no exit file: the portal does not wait for it."""
    shown = []
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: shown.append(a[2]))
    running = SimpleNamespace(code=None, poll=lambda: running.code)

    def pend():
        log = tmp_path / "x.log"
        log.write_text("\n".join(f"line {n}" for n in range(20)))
        window.pending = mw.Pending(window.entries[0], "install", tmp_path / "x.exit", "tag", log, running)
        window._check_pending()
    pend()
    assert window.pending is not None and shown == []                         # it still runs
    (tmp_path / "x.exit").write_text("1\n")
    running.code = 1
    window._check_pending()
    assert shown[0].startswith("line 12\n") and shown[0].endswith("line 19\n\nIt ended with exit status 1.")
    assert list(tmp_path.glob("x.*")) == []                                   # nothing stays behind
    running.code = 5
    pend()
    assert window.pending is None and shown[1].endswith("It ended with exit status 5.")


def test_a_portal_update_that_fails_says_so(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    from bc250_portal.portal_update import PortalUpdate
    tag = "portal-v99.0.0"
    archive = _portal_zip(tmp_path, tag)
    w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      launch=lambda argv: True)
    w.sources.download = lambda url, dest: shutil.copy(archive, dest)
    w._portal_checked(PortalUpdate(ReleaseInfo("99.0.0", tag, "https://example.invalid/r"), [], "0" * 64))
    errors = []
    monkeypatch.setattr(mw.MessageBox, "critical", lambda *a, **k: errors.append(f"{a[1]}\n\n{a[2]}"))
    w.portal_update_action()
    assert wait_for(lambda: not w.portal_stage)
    assert "does not match its checksum" in errors[0] and launched == []
    assert w.big.update_banner.text() == "UPDATE AVAILABLE, PRESS Y TO UPDATE"   # Y tries again
    w.portal_update = PortalUpdate(w.portal_update.release, [], "")         # the sha256 from SHA256SUMS then
    sums = tmp_path / "SHA256SUMS"
    import hashlib
    sums.write_text(f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {tag}.zip\n")
    w.sources.download = lambda url, dest: shutil.copy(sums if url.endswith("SHA256SUMS") else archive, dest)

    def no_window(line, **kw):
        raise OSError("no PowerShell")
    monkeypatch.setattr(mw, "launch_hidden", no_window)
    w.portal_update_action()
    assert wait_for(lambda: len(errors) == 2)
    assert "could not be started" in errors[1] and "install.ps1" in errors[1]
    assert not w.portal_stage and not w.big.update_banner.isHidden()        # the portal stays, Y tries again
    w.close()


def icons_window(tmp_path, desktop, names=("Win HDMI-CEC.lnk", "Win GPU Manager.lnk")):
    menu = tmp_path / "Programs" / "BC250 Windows Suite"
    menu.mkdir(parents=True, exist_ok=True)
    for name in ("BC250 Windows Suite.lnk", *names):
        (menu / name).write_text("shortcut\n")
        (desktop / name).write_text("shortcut\n")
    return mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                         desktop=desktop, menu=menu)


def test_first_start_asks_about_app_icons(qapp, home, settings_dir, tmp_path, launched, desktop, monkeypatch):
    asked = []
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: (asked.append(f"{a[1]}\n\n{a[2]}"),
                                                                  MessageBox.Button.No)[1])
    w = icons_window(tmp_path, desktop)
    w.settle_icons()
    assert len(asked) == 1 and "Keep the app icons on the Desktop?" in asked[0]
    assert sorted(p.name for p in desktop.iterdir()) == ["BC250 Windows Suite.lnk"]         # the portal's stays
    assert not w.icons_box.isChecked()
    w.settle_icons()
    assert len(asked) == 1                                                                   # asked once
    w.icons_box.setChecked(True)
    assert (desktop / "Win HDMI-CEC.lnk").is_file() and (desktop / "Win GPU Manager.lnk").is_file()
    w.close()


def test_keeping_the_icons(qapp, home, settings_dir, tmp_path, launched, desktop, monkeypatch):
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: YES)
    w = icons_window(tmp_path, desktop)
    w.settle_icons()
    assert w.icons_box.isChecked() and (desktop / "Win HDMI-CEC.lnk").is_file()
    w.close()


def test_no_question_without_app_icons(qapp, home, settings_dir, tmp_path, launched, desktop, monkeypatch):
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: pytest.fail("nothing to ask"))
    w = icons_window(tmp_path, desktop, names=())
    w.settle_icons()
    assert not w.icons_box.isChecked()
    w.close()


def test_an_install_with_icons_off_removes_the_new_icon(qapp, home, settings_dir, tmp_path, launched, desktop,
                                                        monkeypatch):
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.No)
    w = icons_window(tmp_path, desktop)
    w.settle_icons()
    entry = next(e for e in w.entries if e.key == "cec")
    w.install(entry)
    assert wait_for(lambda: launched)
    (desktop / "Win HDMI-CEC.lnk").write_text("shortcut\n")                               # the installer's icon
    launched[0][1].write_text("0\n")
    w._check_pending()
    assert not (desktop / "Win HDMI-CEC.lnk").exists() and (desktop / "BC250 Windows Suite.lnk").exists()
    w.close()


def test_a_shortcut_to_desktop_stays_with_icons_off(qapp, home, settings_dir, tmp_path, launched, desktop,
                                                     monkeypatch):
    """A tile's menu puts one app on the Desktop (owner, 02-12-2026), apart from the "Icons on Desktop" pill: off,
    the portal leaves the shortcut. Windows writes it (core's make_shortcut), named after the app, for the program its
    launch command starts. Once there, the entry is grayed out. The app's removal takes it along."""
    from bc250_portal import desktop_icons
    written = []
    monkeypatch.setattr(desktop_icons, "make_shortcut", lambda link, target, arguments="", **kw: (
        written.append((link.name, target, arguments, kw["description"])), link.write_text("shortcut"))[0])
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: MessageBox.Button.No)
    w = icons_window(tmp_path, desktop, names=("Win CEC Manager.lnk",))
    program = install_program("cec")
    entry = entry_of(w, "cec")
    w.records.set("cec", entry.tag)
    w.refresh()
    w.settle_icons()
    icon = desktop / "Win CEC Manager.lnk"
    assert not icon.exists()
    shortcut = lambda: [a for a in w.tile_menu(entry).actions() if a.text() == "Shortcut to Desktop"][0]  # noqa: E731
    assert shortcut().isEnabled()
    shortcut().trigger()
    assert icon.is_file() and not shortcut().isEnabled()
    assert written == [("Win CEC Manager.lnk", program, "", entry.summary)]
    w.settle_icons()                                            # the next start: the pill is off
    w.icons_box.setChecked(True)
    w.icons_box.setChecked(False)
    assert icon.is_file()
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: YES)
    w.uninstall(entry)
    assert wait_for(lambda: launched)
    launched[-1][1].write_text("0\n")
    w._check_pending()
    assert not icon.exists() and w.kept_shortcuts() == ()
    w.close()


def _withdrawn_window(home, tmp_path, installed: bool):
    entries = [replace(e, withdrawn="Privacy: shows the account ID.") if e.key == "upscaler" else e
               for e in load(SAMPLE)]
    if installed:
        install_program("upscaler")
    return mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))


def test_a_withdrawn_app_is_not_available(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    w = _withdrawn_window(home, tmp_path, installed=False)
    try:
        state = w.states["upscaler"]
        tile = w.big.tiles["upscaler"]
        assert state.status == "App not available" and "App not available" in tile.toolTip()
        assert tile.marker == "" and not tile.board             # the gray icon says enough (owner, 16-12-2026)
        assert tile.pixmap.cacheKey() == w.big.art(state.entry.category, "upscaler", False).cacheKey()
        install = [a for a in w.tile_menu(state.entry).actions() if a.text() == "Install"][0]
        assert not install.isEnabled() and "Privacy: shows the account ID." in install.toolTip()
        assert "It cannot be installed." in state.tooltip
        assert w.states["gpu"].status != "App not available"
        w.remove_withdrawn()                                # not installed: nothing to remove
        assert launched == []
        w.big.tiles["upscaler"].click()                     # nothing to open or install
        assert launched == [] and w.sources.prepared == []
    finally:
        w.close()


def test_the_portal_removes_a_withdrawn_app(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    told = []
    monkeypatch.setattr(MessageBox, "information", lambda *a, **k: told.append(f"{a[1]}\n\n{a[2]}"))
    w = _withdrawn_window(home, tmp_path, installed=True)
    try:
        assert wait_for(lambda: launched)                   # at start, after telling why
        assert told and "is not available anymore" in told[0] and "Privacy: shows the account ID." in told[0]
        line, exit_file = launched[0]
        assert line.endswith(f"; {INSTALL} --uninstall; {CHECK}")
        state = w.states["upscaler"]
        assert not state.opens and not state.update          # no opening, no update
        expand(state.entry.detect[0]).unlink()
        exit_file.write_text("0\n")
        w._check_pending()
        assert state.status == "App not available" and "It cannot be installed." in state.tooltip
        w.remove_withdrawn()
        assert len(launched) == 1 and len(told) == 1        # removed: not again
    finally:
        w.close()


def test_a_withdrawn_app_that_could_not_be_removed_stays_removable(qapp, home, settings_dir, tmp_path, launched,
                                                                     monkeypatch):
    monkeypatch.setattr(MessageBox, "information", lambda *a, **k: None)
    warned = []
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: warned.append(f"{a[1]}\n\n{a[2]}"))
    w = _withdrawn_window(home, tmp_path, installed=True)
    try:
        assert wait_for(lambda: launched)
        launched[0][1].write_text("1\n")
        w._check_pending()
        assert warned and "exit status 1" in warned[0]
        state = w.states["upscaler"]
        uninstall = [a for a in w.tile_menu(state.entry).actions() if a.text() == "Uninstall"][0]
        assert uninstall.isEnabled()                        # the user can try again by hand
        assert "The portal removes it from the board." in state.tooltip
        assert len(launched) == 1                           # tried once per start, not in a loop
    finally:
        w.close()


def test_one_theme_for_every_app(window, home):
    """The theme pill shows the chosen theme; a click takes the next one, for every app; its tooltip says when it
    shows."""
    from bc250_core import theme
    pill = window.theme_pill
    assert theme.theme_name() == "portable" and pill.value.text() == "Portable"
    assert pill.caption.text() == "Theme switcher" and "next time it starts" in pill.toolTip()
    # The portal shows it at once and stays open (owner, 15-11-2026: it showed only after a restart): the
    # application's palette, the view's style sheets and the tiles' muted line are the new theme's.
    from PyQt6.QtGui import QPalette
    from PyQt6.QtWidgets import QApplication
    from bc250_core import widgets
    from bc250_core.app import switch_theme
    qapp = QApplication.instance()
    before = widgets.current_theme()
    seen = []
    try:
        for _ in range(5):
            pill.click()
            qapp.processEvents()                # a window not shown yet takes the palette on its next event
            name = theme.theme_name()
            now = theme.PORTAL_THEMES[name]                    # the portal's own (owner, 05-12-2026)
            seen.append((name, pill.value.text()))
            assert widgets.current_theme() is now
            assert qapp.palette().color(QPalette.ColorRole.Window).name() == now.window
            assert window.big.palette().color(QPalette.ColorRole.WindowText).name() == now.text
            assert now.window in pill.styleSheet()
            # the open tab: a white border and white text in every theme (owner, 02-12-2026)
            assert "color:white; border:2px solid white" in window.big.bar.styleSheet()
            assert f"color:{now.text}; font-weight:700" in window.big.hint.styleSheet()   # owner, 24-11-2026
            assert f"color:{now.text};" in window.big.powered.words.styleSheet()
            assert theme.outline(now) in window.big.info.styleSheet()      # its frame (owner, 29-11-2026)
    finally:
        switch_theme(before)                    # the session's QApplication, as the other tests found it
    assert seen == [("gunmetal", "Gunmetal"), ("gunmetal-waves", "Gunmetal Waves"), ("silver", "Silver"),
                    ("warm", "Warm"), ("portable", "Portable")]
    assert theme.theme_file().is_relative_to(home)


def test_the_header_is_an_apps_header_with_symbols(window):
    """The name from the left edge (owner, 04-12-2026: no icon), ☰ and the close symbol at the top right and the
    row of big symbols (owner, 05-11-2026, in place of the pills): Refresh, Sys info, Install all apps and Install all
    updates, then the shortcuts (owner, 12-11-2026): Files, Steam, Discord, YouTube, Twitch, GitHub, Bluetooth,
    Network, Volume, Screen and Screenshot (owner, 02-12-2026), what each does in its tooltip, between the wiki, the
    Portal Tour and the website and the changelog (owner, 02-12-2026). The Desktop icons, Sound, the theme, the
    wallpaper, the clock and the weather on the Settings page behind ☰ (owner, 04-11-2026 and 05-11-2026)."""
    symbols = window.header_buttons
    listed = len(window.entries)
    sound = "Yes" if window.sounds.available() else "No"             # No on a machine without an audio output
    assert symbols == [window.refresh_button, window.sysinfo_button, window.apps_button, window.updates_button,
                       window.files_button, window.steam_button, window.discord_button, window.youtube_button,
                       window.twitch_button, window.github_button, window.bluetooth_button, window.network_button, window.volume_button,
                       window.screen_button, window.screenshot_button]
    assert window.big.status.weather.isHidden()                         # no place chosen: no weather
    corner = [window.settings_button, window.minimize_button, window.close_button]
    assert all(isinstance(s, mw.SymbolButton) for s in [*symbols, *corner])
    assert [s.toolTip().split(":")[0].split(".")[0] for s in [*symbols, *corner]] == [
        "Refresh", "Sys info", "Install all apps", "Install all updates", "Files", "Steam", "Discord", "YouTube",
        "Twitch", "GitHub", "Bluetooth", "Network", "Volume", "Screen", "Screenshot", "Settings", "Minimize",
        "Exit"]
    assert [window.big.symbol_row.indexOf(s) for s in symbols] == list(range(3, 18))
    assert [window.big.symbol_row.indexOf(s) for s in window.big.links] == [0, 1, 2, 18]
    upper = window.big.upper                                            # the top right: ☰, minimize, close
    assert [upper.indexOf(s) for s in corner] == [upper.count() - 3, upper.count() - 2, upper.count() - 1]
    assert window.big.installed.text() == f"0/{listed} installed"
    assert " | " in window.big.status.text()
    assert [(p.value.text(), p.caption.text()) for p in window.setting_pills] == [
        ("No", "Icons on Desktop"), (sound, "Sound"), (sound, "Music"), ("Built-in", "Music track"),
        ("Portable", "Theme switcher"), ("None", "Wallpaper"), ("No", "Particles"), ("No", "Particles II"),
        ("12 h", "Clock"), ("None", "Weather"), ("100 %", "Touchpad"),
        ("No", "Start at login")]
    assert "verified using checksums" in window.source_text


def test_the_sys_info_symbol_opens_one_window_read_each_time(window, qapp, monkeypatch):
    """Sys info (owner, 20-10-2026): a small window with what the system reports, read again each time it opens;
    Copy puts it on the clipboard as text."""
    reads = iter([[("Board", [("Board", "ASRock AMD BC-250")])],
                  [("Board", [("Board", "ASRock AMD BC-250")]), ("BIOS", [("Version", "P5.00")])]])
    monkeypatch.setattr(mw.sysinfo, "collect", lambda **_: next(reads))
    window.sysinfo_button.click()
    first = window.sysinfo_window
    assert first.isVisible() and [h for h, _ in first.sections] == ["Board"]
    from PyQt6.QtCore import Qt
    assert first.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)    # semi-transparent (owner, 20-10-2026)
    picture = first.grab().toImage()
    assert picture.pixelColor(2, 2).alphaF() == pytest.approx(mw.SYSINFO_OPACITY / 100, abs=0.01)
    window.sysinfo_button.click()
    assert window.sysinfo_window is first and [h for h, _ in first.sections] == ["Board", "BIOS"]
    first.copy()
    assert qapp.clipboard().text() == "Board\n  Board: ASRock AMD BC-250\nBIOS\n  Version: P5.00"
    first.close()


def test_the_wallpaper(window, home, tmp_path, monkeypatch):
    """A picture of at least 1920 x 1080 in 16:9 becomes the wallpaper (a WebP copy in the portal's state folder,
    owner 14-12-2026); another is refused, with the rules (owner, 20-10-2026)."""
    from PyQt6.QtGui import QColor, QImage
    from bc250_portal import state_dir, wallpaper

    def picture(name: str, width: int, height: int) -> Path:
        image = QImage(width, height, QImage.Format.Format_RGB32)
        image.fill(QColor("#ff0000"))
        path = tmp_path / name
        image.save(str(path))
        return path

    small, square, good = picture("small.png", 1280, 720), picture("square.png", 2000, 2000), \
        picture("good.jpg", 2560, 1440)
    assert "smaller than 1920 x 1080" in wallpaper.problem(small)
    assert "not 16:9" in wallpaper.problem(square)
    assert wallpaper.problem(picture("odd.png", 1920, 1082)) == ""          # a few pixels off
    assert "not a PNG" in wallpaper.problem(tmp_path / "notes.txt")
    warned = []
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: warned.append(f"{a[1]}\n\n{a[2]}"))
    assert not window.apply_wallpaper(small) and window.apply_wallpaper(good)
    assert len(warned) == 1 and "smaller than" in warned[0] and wallpaper.RULES in warned[0]
    # kept as WebP at quality 85 (owner, 14-12-2026), with where it came from
    assert wallpaper.current() == state_dir() / "wallpaper.webp" and state_dir().is_relative_to(home)
    assert QImage(str(wallpaper.current())).size() == QImage(str(good)).size()
    assert wallpaper.source() == good and good.is_file()     # the user's own file stays as it is
    assert window.wallpaper_pill.value.text() == "Custom" and not window.big.picture.isNull()
    good.unlink()                                           # the portal keeps its own copy
    window.resize(900, 700)
    window.show()
    assert QColor(window.big.grab().toImage().pixel(10, 350)).red() > 60       # red under the veil, in the margin
    window.remove_wallpaper()
    assert wallpaper.current() is None and window.wallpaper_pill.value.text() == "None"
    assert window.big.picture.isNull()


def test_the_example_wallpaper(window):
    """The portal ships an example wallpaper (owner, 20-10-2026) and starts without a wallpaper (owner, 04-12-2026).
    The example and No wallpaper are remembered. The example meets the portal's own rules."""
    from PyQt6.QtGui import QColor, QImage
    from bc250_portal import wallpaper

    def menu() -> dict[str, tuple[bool, bool]]:
        return {a.text(): (a.isChecked(), a.isEnabled()) for a in window.wallpaper_menu().actions()}

    assert wallpaper.EXAMPLE.is_file() and wallpaper.problem(wallpaper.EXAMPLE) == ""
    assert wallpaper.shown() is None and wallpaper.current() is None                           # none at first
    assert window.wallpaper_pill.value.text() == "None" and window.big.picture.isNull()
    window.example_wallpaper()
    assert (wallpaper.state_dir() / wallpaper.USE_EXAMPLE).is_file()  # remembered, past a restart
    assert wallpaper.shown() == wallpaper.EXAMPLE and not window.big.picture.isNull()
    window.remove_wallpaper()
    assert wallpaper.shown() is None and window.wallpaper_pill.value.text() == "None"
    assert window.big.picture.isNull() and menu()["Example wallpaper"] == (False, True)
    assert not menu()["No wallpaper"][1]
    assert (wallpaper.state_dir() / wallpaper.NONE).is_file()  # remembered, past a restart
    window.example_wallpaper()
    assert wallpaper.shown() == wallpaper.EXAMPLE and wallpaper.current() is None
    assert window.wallpaper_pill.value.text() == "Example" and not window.big.picture.isNull()
    assert menu()["Example wallpaper"] == (True, False) and menu()["No wallpaper"] == (False, True)
    assert wallpaper.source() is None                       # not a picture of the user's
    window.remove_wallpaper()
    assert wallpaper.shown() is None and window.wallpaper_pill.value.text() == "None"
    window.example_wallpaper()
    picture = wallpaper.state_dir().parent / "mine.png"
    image = QImage(1920, 1080, QImage.Format.Format_RGB32)
    image.fill(QColor("#00ff00"))
    image.save(str(picture))
    window.apply_wallpaper(picture)                         # a picture of one's own replaces the example
    assert wallpaper.current() is not None and window.wallpaper_pill.value.text() == "Custom"
    assert menu()["Example wallpaper"] == (False, True)
    window.example_wallpaper()
    assert wallpaper.current() is None and wallpaper.shown() == wallpaper.EXAMPLE
    assert window.wallpaper_pill.value.text() == "Example"


def test_a_webp_wallpaper_is_copied_as_it_is(window, tmp_path):
    """A WebP picture is copied as it is, not encoded again."""
    from bc250_portal import state_dir, wallpaper

    picture = tmp_path / "mine.webp"
    picture.write_bytes(wallpaper.EXAMPLE.read_bytes())
    assert window.apply_wallpaper(picture)
    assert wallpaper.current() == state_dir() / "wallpaper.webp"
    assert wallpaper.current().read_bytes() == picture.read_bytes()


def test_the_wallpaper_without_webp(window, tmp_path, monkeypatch):
    """A picture that cannot be written as WebP is copied as it is, and no half-written file stays."""
    from PyQt6.QtGui import QColor, QImage
    from bc250_portal import state_dir, wallpaper

    image = QImage(1920, 1080, QImage.Format.Format_RGB32)
    image.fill(QColor("#0000ff"))
    picture = tmp_path / "mine.png"
    image.save(str(picture))
    monkeypatch.setattr(wallpaper, "to_webp", lambda path, target: False)
    assert window.apply_wallpaper(picture)
    assert wallpaper.current() == state_dir() / "wallpaper.png"
    assert wallpaper.current().read_bytes() == picture.read_bytes()
    assert not list(state_dir().glob(".wallpaper-new*"))


def test_the_wallpapers_folder(home, tmp_path):
    """The portal makes Wallpapers in the Pictures folder with its two pictures in it (owner, 14-12-2026), once: a
    folder that is there already, or a picture deleted from it, stays as the user left it."""
    from bc250_portal import wallpaper

    folder = wallpaper.prepare()
    assert folder == home / "Pictures" / "Wallpapers"
    assert [p.name for p in wallpaper.pictures(folder)] == ["wallpaper-braila-christmas.webp",
                                                             "wallpaper-example.webp"]
    for picture in wallpaper.SHIPPED:                       # each one a wallpaper by the portal's own rules
        assert wallpaper.problem(picture) == ""
        assert (folder / picture.name).read_bytes() == picture.read_bytes()
    for picture in wallpaper.pictures(folder):
        picture.unlink()
    (folder / "notes.txt").write_text("not a picture")
    wallpaper.prepare()
    assert wallpaper.pictures(folder) == []                 # not put back
    for name in ("b.PNG", "a.jpg", "C.webp", "d.gif"):
        (folder / name).write_bytes(b"")
    assert [p.name for p in wallpaper.pictures(folder)] == ["a.jpg", "b.PNG", "C.webp"]
    assert wallpaper.pictures(tmp_path / "missing") == []


def test_the_wallpaper_picker(window, home, monkeypatch):
    """The picker (owner, 14-12-2026): the folder's pictures one at a time, ◀ ▶ round the end, a picture that breaks
    the rules says why, a click asks Apply this wallpaper? and Yes applies it, the current one is marked. The
    controller's left and right go to the picture before and after. Open folder opens the folder."""
    from PyQt6.QtGui import QColor, QImage
    from PyQt6.QtWidgets import QApplication
    from bc250_portal import wallpaper

    folder = wallpaper.prepare()
    for name, width, height in (("blue.jpg", 2560, 1440), ("small.png", 1280, 720)):
        image = QImage(width, height, QImage.Format.Format_RGB32)
        image.fill(QColor("#0000ff"))
        image.save(str(folder / name))
    menu = [a.text() for a in window.wallpaper_menu().actions()]
    assert menu[:3] == ["Choose a wallpaper…", "Example wallpaper", "No wallpaper"] and "Used before" not in menu
    dialog = window.wallpaper_picker()
    assert [p.name for p in dialog.pictures] == ["blue.jpg", "small.png", "wallpaper-braila-christmas.webp",
                                                 "wallpaper-example.webp"]
    assert dialog.index == 0 and dialog.name.text() == "blue.jpg   1 of 4" and dialog.preview.isEnabled()
    assert not dialog.preview.icon().isNull()
    dialog.next_button.click()
    assert dialog.index == 1 and not dialog.preview.isEnabled() and "smaller than" in dialog.hint.text()
    dialog.back_button.click()
    dialog.back_button.click()                              # round the start
    assert dialog.index == 3 and dialog.name.text() == "wallpaper-example.webp   4 of 4"
    answers = [MessageBox.Button.No, MessageBox.Button.Yes]
    asked = []
    monkeypatch.setattr(MessageBox, "question", lambda *a, **k: (asked.append(f"{a[1]}\n\n{a[2]}"), answers.pop(0))[1])
    dialog.preview.click()                                  # No: nothing changes
    assert asked[0].startswith("Apply this wallpaper?\n\nwallpaper-example.webp goes behind")
    assert wallpaper.current() is None
    dialog.step(-3)
    dialog.preview.click()                                  # Yes
    assert wallpaper.source() == folder / "blue.jpg" and window.wallpaper_pill.value.text() == "Custom"
    assert dialog.hint.text() == "This is the wallpaper now." and not dialog.preview.isEnabled()
    again = window.wallpaper_picker()                       # opens on the current one
    assert again.index == 0 and again.current == folder / "blue.jpg"
    # the controller: left and right step through the pictures, down moves the focus as in other dialogs
    sent = []
    with monkeypatch.context() as patch:
        patch.setattr(QApplication, "activeWindow", staticmethod(lambda: window))
        patch.setattr(QApplication, "activePopupWidget", staticmethod(lambda: None))
        patch.setattr(QApplication, "activeModalWidget", staticmethod(lambda: again))
        patch.setattr(QApplication, "sendEvent", staticmethod(lambda target, event: sent.append(event.key()) or True))
        window._gamepad_action("right")
        assert again.index == 1 and sent == []
        window._gamepad_action("left")
        window._gamepad_action("left")
        assert again.index == 3 and sent == []
        window._gamepad_action("down")
    assert sent == [mw.Qt.Key.Key_Tab, mw.Qt.Key.Key_Tab]  # press and release
    opened = []
    monkeypatch.setattr(mw, "allow_foreground", lambda: True)
    window.open_target = lambda target: opened.append(target) or True
    again.folder_button.click()                             # in Explorer
    assert opened == [str(folder)]
    again.close()


def test_an_empty_wallpapers_folder(window, home):
    """A wallpaper folder without pictures: the picker says where to put them, and nothing can be applied."""
    from bc250_portal import wallpaper

    folder = home / "Pictures" / "Wallpapers"
    folder.mkdir(parents=True)
    dialog = window.wallpaper_picker()
    assert dialog.pictures == [] and dialog.name.text() == "No pictures"
    assert not dialog.preview.isEnabled() and not dialog.next_button.isEnabled()
    assert "Put PNG, JPEG or WebP pictures in" in dialog.hint.text()
    dialog.preview.click()                                  # nothing to ask
    assert wallpaper.current() is None


def test_the_wallpapers_transparency(window):
    """A slider in the Wallpaper pill's menu sets how much of the theme's color lies over the picture, while it moves
    and for the next start (owner, 20-10-2026): 60 % at first, as before, up to 90 %; off without a wallpaper."""
    from PyQt6.QtGui import QColor, QPalette

    def slider_action():
        return next(a for a in window.wallpaper_menu().actions() if a.text() == "Transparency")

    assert window.transparency() == mw.VEIL == 60 and not slider_action().isEnabled()  # no wallpaper at first: off
    window.example_wallpaper()
    action = slider_action()
    assert action.isEnabled() and window.transparency_slider.value() == 60
    assert "Transparency 60 %" in window.wallpaper_pill.toolTip()
    assert window.transparency_slider.maximum() == mw.VEIL_MAX == 90
    window.resize(900, 700)
    window.show()
    veil = QColor(window.palette().color(QPalette.ColorRole.Window))

    def distance() -> int:
        pixel = QColor(window.big.grab().toImage().pixel(10, 350))
        return sum(abs(a - b) for a, b in zip(pixel.getRgb()[:3], veil.getRgb()[:3]))

    before = distance()
    window.transparency_slider.setValue(88)                 # rounded to the step
    assert window.big.veil == 90 and window.settings.value(mw.VEIL_KEY, type=int) == 90
    assert distance() < before                              # nearer the theme's own color
    assert "Transparency 90 %" in window.wallpaper_pill.toolTip()
    window.settings.setValue(mw.VEIL_KEY, 250)              # a value from elsewhere: kept within the slider's range
    assert window.transparency() == 90


# ------------------------------------------------------------------------- an app to the front (owner, 05-11-2026)
class FakeProcess:
    count = 100

    def __init__(self, argv, **_kw):
        FakeProcess.count += 1
        self.pid, self.argv, self.ended = FakeProcess.count, argv, False

    def poll(self):
        return 0 if self.ended else None


def test_a_running_app_comes_to_the_front_without_a_second_warning(qapp, home, settings_dir, tmp_path, launched,
                                                                   monkeypatch):
    """Pressing the tile of an app that runs (behind the portal) starts it again, which asks it to show itself, and
    the portal lets it take the front each time. The board warning comes when it is opened, not each time it comes
    back to the front."""
    allowed = []
    monkeypatch.setattr(mw, "allow_foreground", lambda: allowed.append(True))
    w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    started = []
    monkeypatch.setattr(mw.subprocess, "Popen", lambda argv, **kw: started.append(FakeProcess(argv, **kw))
                        or started[-1])
    warnings = []
    monkeypatch.setattr(MessageBox, "warning", lambda *a, **k: warnings.append(f"{a[1]}\n\n{a[2]}") or YES)
    gpu = w.states["gpu"].entry
    command = gpu.launch[0][1]
    w.open_app(gpu, command)
    first = started[0]
    assert len(warnings) == 1 and len(allowed) == 1 and w.started[command] is first
    w.open_app(gpu, command)                            # it runs: to the front, no second warning
    assert len(warnings) == 1 and len(started) == 2 and len(allowed) == 2 and w.started[command] is first
    first.ended = True                                  # closed since: opening it warns again
    w.open_app(gpu, command)
    assert len(warnings) == 2 and len(allowed) == 3 and w.started[command] is started[2]
    w.close()


# -------------------------------------------------------------------------- clock and weather (owner, 05-11-2026)
class FakeMouse:
    def __init__(self):
        self.moves, self.presses = [], []

    def move(self, dx, dy):
        self.moves.append((dx, dy))

    def press(self, button, down):
        self.presses.append((button, down))


def test_the_clock_pill_sets_the_hours_the_seconds_and_the_zone(window):
    assert window.clock_style() == mw.status.ClockStyle()        # as the clock always was
    menu = window.clock_menu()
    texts = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert texts[:3] == ["12-hour clock (AM/PM)", "24-hour clock", "Seconds"]
    assert texts[-2:] == ["CET, Central European Time (CEST in summer)", "UTC"] and texts[-3].startswith("The board's")
    for action in menu.actions():
        if action.data() in (("hours", 24), ("seconds", True), ("zone", "utc")):
            window._clock_action(action)
    menu.deleteLater()
    assert window.clock_style() == mw.status.ClockStyle(24, True, "utc")
    assert window.clock_pill.value.text() == "24 h" and "UTC" in window.clock_pill.toolTip()
    line = window.big.status.text().replace("\n", " | ")
    assert line.endswith(" UTC") and line.count(":") == 2                    # 18:44:07 UTC: with the seconds
    window.settings.setValue(mw.CLOCK_KEYS[2], "mars")                      # an unknown zone: the board's
    assert window.clock_style().zone == "local"


def test_the_status_is_one_line(qapp):
    """One line (owner, 02-12-2026): the weather first with a place chosen (its symbol, the place, the temperature
    and the sky), then the loads and the date and time; without a place it starts with the loads."""
    from bc250_portal import glyphs
    from bc250_portal.bigpicture import PLACE_W, StatusLine
    status = StatusLine()
    status.show()
    status.set_parts("CPU 12% 54°C | GPU 3% 61°C", "Thursday 11/5/26 | 07:44:05 PM CEST")
    assert status.text() == "CPU 12% 54°C | GPU 3% 61°C | Thursday 11/5/26 | 07:44:05 PM CEST"
    assert status.lines.text() == status.text() and status.weather.isHidden()
    one = status.sizeHint().height()
    assert "font-weight:500" in status.styleSheet()                                # lighter than the title's line
    status.set_weather("Amsterdam", "8°C  Overcast", glyphs.weather("cloudy"), True, "Amsterdam: Overcast, 8°C.")
    assert status.text().split(" | ")[0] == "Amsterdam  8°C  Overcast" == status.sky.text()
    assert status.lines.text() == "| CPU 12% 54°C | GPU 3% 61°C | Thursday 11/5/26 | 07:44:05 PM CEST"
    assert not status.weather.isHidden() and not status.symbol.pixmap().isNull()
    assert status.weather.toolTip() == "Amsterdam: Overcast, 8°C." and status.sizeHint().height() == one
    assert status.weather.x() < status.lines.x()                                   # the weather first
    status.set_weather("Amsterdam", "", glyphs.weather("cloudy"), False, "")          # on its way: the place alone
    assert status.sky.text() == "Amsterdam"
    status.set_weather("Llanfairpwllgwyngyllgogerychwyrndrobwllllantysiliogogogoch", "8°C  Overcast",
                       glyphs.weather("cloudy"), True, "")
    place = status.sky.text().split("  ")[0]
    assert place.endswith("…") and status.sky.fontMetrics().horizontalAdvance(place) <= PLACE_W
    status.set_weather("", "", None, False, "")
    assert status.weather.isHidden() and status.text() == status.lines.text() and not status.text().startswith("|")
    status.close()


def test_the_weather_shows_once_a_place_is_chosen(qapp, home, settings_dir, tmp_path, launched):
    """No place: no weather, nothing asked. A place: its weather from Open-Meteo at the start of the status' line (owner,
    02-12-2026), the symbol, the name, the temperature and the sky; Open-Meteo down keeps the last weather and says
    why in the tooltip; No weather removes it."""
    asked = []

    def fetch(url, params):
        asked.append(url)
        if fetch.down:
            raise mw.weather.WeatherError("Open-Meteo is unavailable for now (503: overloaded).")
        return {"current": {"temperature_2m": 8.2, "weather_code": 3, "is_day": 1}}
    fetch.down = False
    w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      weather_fetch=fetch)
    line = w.big.status
    assert line.weather.isHidden() and w.weather_pill.value.text() == "None" and asked == []
    w.set_place(mw.weather.Place("Amsterdam", "North Holland", "Netherlands", 52.37, 4.89))
    assert wait_for(lambda: w.weather is not None)
    assert asked == [mw.weather.FORECAST_URL] and w.weather_timer.isActive()
    assert not line.weather.isHidden() and line.sky.text() == "Amsterdam  8°C  Overcast" and line.known
    assert "Overcast, 8°C" in line.weather.toolTip() and w.weather_pill.full_value == "Amsterdam"
    assert mw.weather.Place.from_json(w.settings.value(mw.PLACE_KEY)).name == "Amsterdam"
    fetch.down = True
    w.update_weather()
    assert wait_for(lambda: w.weather_error != "")
    assert w.weather is not None and "unavailable for now" in line.weather.toolTip()
    assert line.sky.text() == "Amsterdam  8°C  Overcast"                       # the last weather stays
    menu = w.weather_menu()
    assert [a.text() for a in menu.actions()] == ["Choose a place…", "Update the weather now", "No weather"]
    w._weather_action(menu.actions()[2])
    menu.deleteLater()
    assert line.weather.isHidden() and not w.weather_timer.isActive() and w.settings.value(mw.PLACE_KEY) == ""
    w.close()


def test_a_click_on_the_weather_opens_its_forecast(window, monkeypatch):
    """The place's forecast at yr.no in Brave Browser (owner, 02-12-2026); without Brave the portal says so."""
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QMouseEvent
    from PyQt6.QtWidgets import QApplication

    from bc250_portal import shortcuts
    started, said = [], []
    window.launch = lambda argv: (started.append(argv), True)[1]
    monkeypatch.setattr(MessageBox, "information", lambda *a, **k: said.append(f"{a[1]}\n\n{a[2]}"))
    installed = [Path("brave.exe")]
    monkeypatch.setattr(shortcuts, "app_path", lambda program: installed[0])
    monkeypatch.setattr(window, "update_weather", lambda: None)            # nothing is asked of Open-Meteo
    window.set_place(mw.weather.Place("Amsterdam", "North Holland", "Netherlands", 52.37, 4.89))
    line = window.big.status.weather

    def click():
        for kind in (QMouseEvent.Type.MouseButtonPress, QMouseEvent.Type.MouseButtonRelease):
            QApplication.sendEvent(line, QMouseEvent(kind, QPointF(5, 5), QPointF(5, 5), Qt.MouseButton.LeftButton,
                                                     Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    click()
    assert started == [["brave.exe", "https://www.yr.no/en/forecast/daily-table/52.3700,4.8900"]] and said == []
    assert "Click for the forecast at yr.no in Brave Browser" in line.toolTip()
    installed[0] = None                                                     # Brave Browser is not installed
    click()
    assert len(started) == 1 and "Brave Browser is required" in said[-1]
    window.set_place(None)


def test_a_long_place_name_ends_in_an_ellipsis_on_its_pill(window):
    name = "Llanfairpwllgwyngyllgogerychwyrndrobwllllantysiliogogogoch"
    window.set_place(mw.weather.Place(name, "Wales", "United Kingdom", 53.2, -4.2))
    pill = window.weather_pill
    assert pill.full_value == name and pill.value.text().endswith("…")
    assert pill.value.fontMetrics().horizontalAdvance(pill.value.text()) < pill.width()
    window.set_place(None)


def test_the_touchpad_moves_the_pointer_only_while_the_portal_has_the_focus(qapp, home, settings_dir, tmp_path,
                                                                             launched, monkeypatch):
    mouse = FakeMouse()
    w = mw.MainWindow(load(SAMPLE), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      mouse=mouse)
    monkeypatch.setattr(mw.QApplication, "activeWindow", staticmethod(lambda: None))
    w.gamepad.pointer_moved.emit(10.0, 5.0)
    w.gamepad.pointer_pressed.emit(False, True)
    assert mouse.moves == [] and mouse.presses == []                    # a game has the focus: not ours
    w.gamepad.pointer_pressed.emit(False, False)
    assert mouse.presses == [(mw.pointer.BTN_LEFT, False)]              # a release always goes through
    monkeypatch.setattr(mw.QApplication, "activeWindow", staticmethod(lambda: w))
    w.gamepad.pointer_moved.emit(10.0, 5.0)
    w.gamepad.pointer_pressed.emit(True, True)
    assert mouse.moves == [(10.0, 5.0)] and mouse.presses[-1] == (mw.pointer.BTN_RIGHT, True)
    w.close()


def test_the_touchpad_pill_steps_through_the_speeds(window):
    """The Touchpad pill (owner, 05-11-2026): a click for the next speed, at once and kept, round to the slowest."""
    assert window.touch_speed() == 100 and window.gamepad.touch_speed == mw.TOUCH_SPEED
    window.touch_pill.click()
    assert window.touch_speed() == 125 and window.gamepad.touch_speed == mw.TOUCH_SPEED * 1.25
    assert window.touch_pill.full_value == "125 %" and window.settings.value(mw.TOUCH_KEY, type=int) == 125
    window.touch_pill.click()
    window.touch_pill.click()
    assert window.touch_speed() == 50 and window.touch_pill.full_value == "50 %"
    window.settings.setValue(mw.TOUCH_KEY, 333)                 # not a step: the normal speed
    assert window.touch_speed() == 100



def test_minimize_hides_the_portal_in_the_tray(window, monkeypatch):
    """The minimize symbol (owner, 25-11-2026): the portal hides and its icon shows in the system tray; a click on
    that icon, or a second launch, brings the portal back as it was, and the tray icon goes. A desktop without a
    system tray gets a plain minimize."""
    from PyQt6.QtWidgets import QApplication, QSystemTrayIcon
    from bc250_core import instance
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", staticmethod(lambda: True))
    window.show()
    QApplication.processEvents()
    window.minimize_button.click()
    QApplication.processEvents()
    assert not window.isVisible() and window.tray.isVisible()
    assert [a.text() for a in window.tray.contextMenu().actions()] == ["Show the portal", "Exit"]
    window.tray.activated.emit(QSystemTrayIcon.ActivationReason.Trigger)
    QApplication.processEvents()
    assert window.isVisible() and not window.tray.isVisible()
    window.minimize_button.click()
    instance.raise_window(window)                       # a second launch of the portal
    QApplication.processEvents()
    assert window.isVisible() and not window.tray.isVisible()
    window.tray = None
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", staticmethod(lambda: False))
    minimized = []
    monkeypatch.setattr(window, "showMinimized", lambda: minimized.append(True))
    window.minimize_button.click()
    assert minimized == [True] and window.tray is None and window.isVisible()


def test_an_unexpected_error_while_preparing_frees_the_window(window, monkeypatch):
    def broken(entry, program=True):
        raise RuntimeError("no folder")
    said = []
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the portal's log takes it: not in a test
    monkeypatch.setattr(MessageBox, "critical", lambda _parent, title, text: said.append(f"{title}\n\n{text}"))
    monkeypatch.setattr(window, "_confirm_board_change", lambda *args: True)
    window.sources.prepare = broken
    entry = entry_of(window, "rpcs3")
    window.install(entry)
    assert window.busy()
    assert wait_for(lambda: not window.worker.running and said)
    assert said == [f"{entry.name} could not be prepared\n\nIt stopped on an error: no folder. The app's log has "
                    "the details."]
    assert not window.busy() and not window.progress_timer.isActive()
