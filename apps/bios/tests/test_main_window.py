# SPDX-License-Identifier: GPL-3.0-or-later
import fake_bios
import pytest

from bios_reader import APP_NAME, __version__
from bios_reader.main_window import MainWindow
from bios_reader.screen import ABOUT, BIOS, BOARD, HIDDEN_ITEMS, OPEN, READ


@pytest.fixture
def window(qapp, board, tables_dir, stock):
    w = MainWindow(board.identity, tables_dir, board.read)
    w.load_board()
    yield w
    w.close()


def tabs(w) -> list[str]:
    return [w.screen.tabs.tabText(i) for i in range(w.screen.tabs.count())]


def rows(w) -> list[tuple[str, str]]:
    items = w.screen.items
    return [(items.topLevelItem(i).text(0), items.topLevelItem(i).text(1)) for i in range(items.topLevelItemCount())]


def open_row(w, text):
    items = w.screen.items
    item = next(items.topLevelItem(i) for i in range(items.topLevelItemCount()) if items.topLevelItem(i).text(0) == text)
    items.setCurrentItem(item)
    w.screen._activate(item)


def menu(w) -> list[str]:
    return [w.screen.menu.tabText(i) for i in range(w.screen.menu.count())]


def test_running_board(window):
    assert window.verdict.title == "Stock BIOS P9.99"
    assert ("Shown", "This board") in window.bios_lines()
    assert window.about_lines()[-1][0].startswith("The values are not read yet.")
    assert ("Values", "Not read yet") in window.bios_lines()
    assert tabs(window) == ["Main"]                               # the hidden tab is not listed
    assert ("BIOS Vendor", "Vendor Inc.") in rows(window)         # filled from Windows' record
    assert ("Mode", "[?]") in rows(window)                        # not read yet
    assert not window.screen.menu.isTabEnabled(BOARD)


def test_the_apps_own_row(window):
    """The row above the BIOS's tabs: two pages, three actions and the switch (owner, 03-12-2026)."""
    assert menu(window) == ["About", "BIOS", "This board", "Open dump", "Read values", "Show hidden items [Off]"]
    assert window.findChildren(type(window.screen.menu)) == [window.screen.menu, window.screen.tabs]
    assert not window.screen.menu.usesScrollButtons() and not window.screen.tabs.usesScrollButtons()
    setup = rows(window)
    window.screen.menu.activated.emit(ABOUT)
    assert rows(window)[:3] == [(APP_NAME, ""), ("Version", __version__), ("Core", window.about_lines()[2][1])]
    assert rows(window)[-1][0].startswith("The values are not read yet.")
    assert window.screen.crumbs.text() == "About"
    window.screen.menu.activated.emit(BIOS)
    assert ("Installed version", "P9.99") in rows(window) and ("Verdict", "Stock BIOS P9.99") in rows(window)
    assert ("From the version string only. Open a dump of the BIOS chip for proof.", "") in rows(window)
    window.screen.menu.activated.emit(HIDDEN_ITEMS)                 # the page stays open over the switch
    assert menu(window)[HIDDEN_ITEMS] == "Show hidden items [On]" and window.screen.page == BIOS
    window.screen.menu.activated.emit(HIDDEN_ITEMS)
    window.screen.tabs.activated.emit(0)                            # a click on the open tab leaves the page
    assert window.screen.page is None and rows(window) == setup
    window.screen.open_page(ABOUT)
    window.screen.go_back()                                         # and so does Esc
    assert window.screen.page is None and rows(window) == setup


def test_the_rows_actions(window, dump_file, monkeypatch):
    called = []
    monkeypatch.setattr(window, "open_dump", lambda: called.append("open"))
    monkeypatch.setattr(window, "read_values", lambda: called.append("read"))
    window.screen.open_requested.disconnect()
    window.screen.read_requested.disconnect()
    window.screen.open_requested.connect(window.open_dump)
    window.screen.read_requested.connect(window.read_values)
    window.screen.menu.activated.emit(OPEN)
    window.screen.menu.activated.emit(READ)
    assert called == ["open", "read"]
    assert window.load_dump_file(dump_file)
    assert window.screen.menu.isTabEnabled(BOARD)
    assert ("Shown", "Dump bios.bin") in window.bios_lines() and ("Version", "P9.99") in window.bios_lines()
    window.screen.open_page(BIOS)
    window.screen.menu.activated.emit(BOARD)                        # the BIOS page follows what is shown
    assert window.bios.source == "running" and ("Shown", "This board") in rows(window)


def test_read_values_asks_first_and_reads_through_the_prompt(window, board, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    asked = []
    answer = QMessageBox.StandardButton.No
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: asked.append(a[2]) or answer)
    window.read_values()
    assert asked[0].startswith("Read the values of the BIOS settings from this board?")
    assert asked[0].endswith("Windows will ask for an administrator's approval.")
    assert board.asked == [] and window.values is None                 # no means no read
    answer = QMessageBox.StandardButton.Yes
    window.read_values()
    assert board.asked == [(str(fake_bios.SETUP_GUID).upper(), "Setup")]
    assert window.values == {} and ("Values", "From the UEFI variables Windows can read") in window.bios_lines()
    assert window.about_lines()[-1][0].startswith("The BIOS does not let Windows read Setup.")


def test_a_declined_prompt_says_so(window, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    from bios_reader import device
    shown = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: shown.append(a[2]))

    def declined(keys, folder):
        raise device.DeviceError("Windows' prompt was declined. The values were not read.")
    window.reader = declined
    window.read_values()
    assert shown == ["Windows' prompt was declined. The values were not read."] and window.values is None


def test_hidden_items_and_tabs(window):
    window.screen.set_show_hidden(True)
    assert tabs(window) == ["Main", "Hidden tab (hidden)", "Not linked (hidden)"]
    window.screen.tabs.setCurrentIndex(2)
    assert rows(window)[1][0] == "▶ Orphan"
    open_row(window, "▶ Orphan")
    assert rows(window)[0][0] == "Lost"
    assert window.screen.crumbs.text() == "Not linked  ›  Orphan"
    window.screen.go_back()
    assert window.screen.crumbs.text() == "Not linked"


def test_submenu_and_help(window, dump_file):
    assert window.load_dump_file(dump_file)
    assert window.verdict.title == "Stock BIOS P9.99"
    assert ("Mode", "[On]") in rows(window)
    assert ("Level", "[0x1234]") in rows(window)
    open_row(window, "▶ Sub")
    assert rows(window) == [("Deep", "[Disabled]")]
    html = window.screen.help_html(window.bios.formsets[0], window.bios.formsets[0].form(2).statements[2])
    assert "Pick a mode" in html and "Default" in html and "Setup + 0x0" in html
    window.load_board()
    assert ("Shown", "This board") in window.bios_lines()


def test_bad_dump_file(window, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    shown = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: shown.append(a))
    bad = tmp_path / "x.bin"
    bad.write_bytes(bytes(100))
    assert not window.load_dump_file(bad)
    assert shown and window.bios.source == "running"
    assert not window.load_dump_file(tmp_path / "gone.bin")
    assert "gone.bin" in shown[-1][-1] and tmp_path.name not in shown[-1][-1]        # no folder: it has the user's name


def test_show_hidden_is_remembered(qapp, board, tables_dir, stock):
    w = MainWindow(board.identity, tables_dir, board.read)
    w.screen.menu.activated.emit(HIDDEN_ITEMS)
    w.close()
    again = MainWindow(board.identity, tables_dir, board.read)
    assert again.screen.show_hidden
    again.close()


def statement(window, form_id: int, prompt: str):
    return next(st for st in window.bios.formsets[0].form(form_id).statements if st.prompt == prompt)


def test_a_link_without_a_name_takes_its_menus(window, dump_file):
    """A link the BIOS names while it runs (its prompt AMI's placeholder, read as ""): named by the menu it opens."""
    assert window.load_dump_file(dump_file)
    statement(window, 2, "Sub").prompt = ""
    window.screen._fill()
    assert rows(window)[-1] == ("▶ Sub", "")
    open_row(window, "▶ Sub")
    assert rows(window) == [("Deep", "[Disabled]")]


def test_a_line_without_a_name_is_left_out(window, dump_file):
    """A setting or a text the BIOS names while it runs has no line; a blank subtitle stays a spacer."""
    assert window.load_dump_file(dump_file)
    before = rows(window)
    statement(window, 2, "Level").prompt = ""
    statement(window, 2, "BIOS Vendor").prompt = ""
    window.screen._fill()
    after = rows(window)
    assert ("Level", "[0x1234]") in before and ("BIOS Vendor", "Vendor Inc.") in before
    assert after == [row for row in before if row[0] not in ("Level", "BIOS Vendor")]
    statement(window, 2, "BIOS Info").prompt = " "
    window.screen._fill()
    assert rows(window)[0] == ("", "")


def test_a_long_subtitle_wraps_over_both_columns(window, dump_file):
    """AMD's overclocking warning, 184 characters in the P5.00 table: wrapped over the whole list, not cut off at
    the prompt column's edge (owner, 01-11-2026, from the Windows Portable Suite's BIOS Reader)."""
    assert window.load_dump_file(dump_file)
    window.resize(1100, 720)
    window.show()
    items = window.screen.items
    one_line = items.visualItemRect(items.topLevelItem(0)).height()
    statement(window, 2, "BIOS Info").prompt = "WARNING: " + "Changes made here may damage the processor. " * 5
    window.screen._fill()
    assert items.isFirstColumnSpanned(0, items.rootIndex())
    assert items.visualItemRect(items.topLevelItem(0)).height() >= 2 * one_line
    assert items.visualItemRect(items.topLevelItem(1)).height() == one_line
