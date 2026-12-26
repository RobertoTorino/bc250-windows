# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: its four pages, what the chosen row shows, the text that scrolls, the links that open the browser, the
news with a test feed, and Steam in the menu."""

from __future__ import annotations

import time

import pytest
from conftest import FIXTURES
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest

from bc250_core import steam
from bc250_core.full import popups
from bc250_core.full.view import InfoSymbol
from datstation import KEYS, __version__, history, news, versions
from datstation.main_window import GUIDES_URL, HINTS, HISTORY, NEWS, REGIONS, STEAM_CLOSES, VERSIONS, MainWindow
from datstation.text import TextKeys


def wait(qapp, worker):
    end = time.monotonic() + 10
    while worker.running and time.monotonic() < end:
        qapp.processEvents()
        time.sleep(0.005)
    assert not worker.running


@pytest.fixture
def opened():
    return []


@pytest.fixture
def window(qapp, tmp_path, opened):
    steam_dir = tmp_path / "Steam" / "userdata" / "1000" / "config"
    steam_dir.mkdir(parents=True)
    launcher = tmp_path / "app" / "Win-DatStation.exe"
    launcher.parent.mkdir()
    launcher.write_bytes(b"MZ")
    win = MainWindow(steam_dir=tmp_path / "Steam", opener=lambda url: opened.append(url) or True, launcher=launcher,
                     feed_url=(FIXTURES / "feed.xml").resolve().as_uri(), confirm=lambda *_: pytest.fail("a question"))
    win.resize(1920, 1080)
    win.show()
    win.timer.stop()
    qapp.processEvents()
    yield win
    win.close()


def test_the_pages_and_the_info_symbol(window, qapp):
    assert [page.name for page in window.pages] == ["History", "Versions", "Regions", "News"]
    for number, page in enumerate(window.pages):
        window.open_page(number)
        assert window.hint == HINTS[number]
        text = next(symbol for symbol in page.symbols if isinstance(symbol, InfoSymbol)).text_
        assert "apps/datstation/" in text and __version__ in text and history.UPDATED in text
    wait(qapp, window.news_worker)


def test_a_console_tells_its_story_and_opens_pictures(window, opened):
    assert window.page == HISTORY and window.console_table.rowCount() == len(history.CONSOLES)
    window.console_table.selectRow(1)
    text = window.console_text.toPlainText()
    assert "PlayStation 2" in text and "2000, 160M sold" in text and "best-selling console" in text
    QTest.keyClick(window.console_table, Qt.Key.Key_Return)
    assert opened == [history.search_url("PlayStation 2 (2000)")]
    assert window.message.text() == "Searching the web for pictures of PlayStation 2 (2000)."
    window.opener = lambda url: False
    window.search_console()
    assert window.message.text() == "No browser could be started."


def test_a_version_says_what_changed(window):
    window.open_page(VERSIONS)
    assert window.system_table.item(window.system_table.currentRow(), 0).text() == "PlayStation 5"
    assert window.version_table.rowCount() == len(window.entries) and window.version_table.isColumnHidden(1)
    window.version_table.selectRow(1)
    entry = window.entries[1][1]
    text = window.version_text.toPlainText()
    assert entry.short_version in text and entry.release_date in text and entry.notes[-1] in text
    window.system_table.selectRow(len(versions.PAGES) - 1)
    assert window.version_table.rowCount() == 46 and not window.version_table.isColumnHidden(1)
    assert window.version_table.currentRow() == 0
    text = window.version_text.toPlainText()
    assert "Model: DTL-H1000" in text and "Region: Japan [NTSC-J]" in text and "Region Free: Yes" in text


def test_without_data_the_page_says_so(qapp, tmp_path):
    window = MainWindow(folder=tmp_path)
    assert window.version_table.rowCount() == 0
    assert window.version_text.toPlainText() == "No system software data available."
    window.close()


def test_the_region_codes(window):
    window.open_page(REGIONS)
    assert "PPSA" in window.region_text.toPlainText()
    window.region_table.selectRow(0)
    assert "Coming soon" in window.region_text.toPlainText()
    window.region_table.selectRow(5)
    assert "2B: United Kingdom" in window.region_text.toPlainText()


def test_a_long_text_takes_the_focus_and_scrolls(window, qapp):
    keys = TextKeys(qapp, controller=False)
    window.moved.connect(keys.move)
    window.activateWindow()
    window.open_page(VERSIONS)
    window.version_table.selectRow(1)                   # the longest notes of the PS5
    window.resize(1280, 720)
    qapp.processEvents()
    bar = window.version_text.verticalScrollBar()
    assert bar.maximum() > 0 and window.version_text.focusPolicy() == Qt.FocusPolicy.StrongFocus
    window.version_table.setFocus()
    QTest.keyClick(window.version_table, Qt.Key.Key_Right)
    assert window.focusWidget() is window.version_text
    QTest.keyClick(window.version_text, Qt.Key.Key_Down)
    assert bar.value() > 0 and window.focusWidget() is window.version_text
    keys.move("up")                                     # as the controller's d-pad
    assert bar.value() == 0
    QTest.keyClick(window.version_text, Qt.Key.Key_Left)
    assert window.focusWidget() is window.version_table
    window.version_table.selectRow(3)
    qapp.processEvents()
    assert bar.maximum() == 0 and window.version_text.focusPolicy() == Qt.FocusPolicy.NoFocus
    qapp.removeEventFilter(keys)


def test_the_news(window, qapp, opened):
    window.open_page(NEWS)
    assert not window.refresh_symbol.isEnabled() and window.message.text().startswith("Loading")
    wait(qapp, window.news_worker)
    assert window.refresh_symbol.isEnabled() and window.message.text() == HINTS[NEWS]
    assert window.news_table.rowCount() == len(window.items) == 10
    assert "Example Racing" in window.news_table.item(0, 0).text() and "Oct 2026" in window.news_table.item(0, 1).text()
    QTest.keyClick(window.news_table, Qt.Key.Key_Return)
    assert opened == [window.items[0].link]
    window.open_link("https://example.com/")
    assert len(opened) == 1 and window.message.text() == "Blocked unexpected link."
    for button in window.links:
        button.click()
    assert opened[1:] == [news.UPCOMING_URL, news.NEW_RELEASES_URL, GUIDES_URL]


def test_news_that_cannot_be_loaded(window, qapp, tmp_path):
    window.feed_url = (tmp_path / "gone.xml").as_uri()
    window.open_page(NEWS)
    wait(qapp, window.news_worker)
    said = window.message.text()
    assert said.startswith("Could not load announcements.") and said.endswith("Refresh tries again.")
    assert window.refresh_symbol.isEnabled() and window.news_table.rowCount() == 0
    window.feed_url = (FIXTURES / "feed.xml").resolve().as_uri()
    window.refresh_symbol.click()
    wait(qapp, window.news_worker)
    assert window.news_table.rowCount() == 10


def test_a_launch_with_page_opens_that_page(window, qapp, opened):
    """The portal's PlayStation News symbol starts DatStation with --page news; the open window takes it too."""
    from datstation.__main__ import build_parser, open_pages
    assert build_parser().parse_known_args(["--page", "news"])[0].page == "news"
    with pytest.raises(SystemExit):
        build_parser().parse_known_args(["--page", "nowhere"])
    open_pages(window, ["nowhere", "news"])
    assert window.page == NEWS
    wait(qapp, window.news_worker)
    for number, key in enumerate(key for key in KEYS if key != "guides"):
        open_pages(window, [key])
        assert window.page == number
    open_pages(window, ["guides"])
    assert opened == [GUIDES_URL]


def entries(window):
    menu = popups.Menu(window)
    window.fill_menu(menu)
    return [action.text() for action in menu.actions()]


def test_adding_to_steam_and_removing(window, qapp, monkeypatch):
    monkeypatch.setattr("datstation.steam_shortcut.add.__defaults__",
                        (None, None, lambda change: bool(change()) and False, False))
    monkeypatch.setattr("datstation.steam_shortcut.remove.__defaults__",
                        (None, None, lambda change: bool(change()) or True))
    window.confirm = lambda *_: True
    assert entries(window) == ["Add to Steam"]
    window.add_to_steam()
    wait(qapp, window.steam_worker)
    assert window.message.text() == "Win DatStation was added to Steam." and entries(window) == ["Remove from Steam"]
    window.remove_from_steam()
    wait(qapp, window.steam_worker)
    assert window.message.text() == "Win DatStation was removed from Steam. Steam was started again."
    assert entries(window) == ["Add to Steam"]


def test_adding_without_the_program_says_so(window, qapp, tmp_path):
    window.launcher, window.confirm = tmp_path / "gone.exe", lambda *_: True
    window.add_to_steam()
    wait(qapp, window.steam_worker)
    assert "does not exist" in window.message.text()


def test_the_question_says_that_a_running_steam_closes(window, monkeypatch):
    monkeypatch.setattr(steam, "steam_running", lambda: True)
    asked = []
    window.confirm = lambda *words: asked.append(words[2]) and False
    window.add_to_steam()
    assert not window.steam_worker.running and STEAM_CLOSES in asked[0]


def test_without_steam_the_menu_does_not_name_it(qapp):
    window = MainWindow()
    assert entries(window) == []
    window.close()


def test_no_column_is_cut_off(window, qapp):
    for size in ((1920, 1080), (1280, 720), (1024, 768)):
        window.resize(*size)
        window.open_page(VERSIONS)
        for row in range(len(versions.PAGES)):
            window.system_table.selectRow(row)
            qapp.processEvents()
            table = window.version_table
            assert table.columnWidth(0) >= table.sizeHintForColumn(0), (size, row)
            assert table.horizontalScrollBar().maximum() == 0, (size, row)
        window.open_page(HISTORY)
        qapp.processEvents()
        assert window.console_table.columnWidth(0) >= window.console_table.sizeHintForColumn(0), size
