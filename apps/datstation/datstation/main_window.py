# SPDX-License-Identifier: GPL-3.0-or-later
"""The main window, in core's full-screen template, on four pages:

  History   every console; the box beside the list tells its story.
  Versions  the systems, the versions of the chosen one, and what changed in the chosen version.
  Regions   the region codes per system.
  News      the PlayStation Blog, and PlayStation's pages in the browser.

The settings menu adds the app to Steam (a non-Steam game, for Big Picture Mode) and takes it out again."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from pathlib import Path

from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QHBoxLayout, QTableWidgetItem, QWidget

from bc250_core import SUITE_MANUAL_URL, applog, steam
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, Page, PagedWindow, Table, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import open_path
from bc250_core.updates import UpdateChecker, failure_text
from bc250_core.widgets import about

from . import APP_NAME, DATA_DIR, INFO, LOGO_PATH, __version__, history, news, steam_shortcut, versions
from .regions import SECTIONS
from .text import Text, console_html, region_html, version_html

HISTORY, VERSIONS, REGIONS, NEWS = range(4)         # the pages
MANUAL_URL = f"{SUITE_MANUAL_URL}apps/datstation/"
GUIDES_URL = "https://manuals.playstation.net/document/en/products.html"
PS5 = 1                                             # its row in the lists of systems, chosen at the start
HINTS = ("A on a console shows pictures of it on the web, in the browser.",
         "Choose a system, then a version. The right side shows what changed.",
         "What the letters of a title ID say about the region and the publisher.",
         "The PlayStation Blog. A on an announcement opens it in the browser.")
STEAM_CLOSES = "Steam closes while its shortcut file changes and starts again afterward."
ABOUT = ("The PlayStation knowledge part of the DatStation Android app, on Windows. It has the PlayStation history, "
         "the system version history, the user guides and the PlayStation news. It also explains the region "
         "codes.<br><br>"
         f"The numbers on the History page come from the internet. They were last updated on {history.UPDATED}."
         "<br><br>"
         f"<a href='{MANUAL_URL}'>{APP_NAME} in the wiki</a><br>"
         "<a href='https://github.com/RobertoTorino/DatStation'>github.com/RobertoTorino/DatStation</a> "
         "(the Android app)<br><br>License: GPL-3.0-or-later.")


def beside(*parts: tuple[QWidget, int]) -> QWidget:
    """The contents of a page: each widget over the whole height, with its share of the width."""
    page = QWidget()
    line = QHBoxLayout(page)
    for widget, share in parts:
        line.addWidget(widget, share)
    return page


def fill(table: Table, lines: Sequence[tuple[str, ...]], row: int = 0) -> None:
    """The rows of *table*, with *row* chosen. The table says nothing meanwhile: the caller shows what is chosen."""
    table.blockSignals(True)
    table.setRowCount(len(lines))
    for y, line in enumerate(lines):
        for x, text in enumerate(line):
            table.setItem(y, x, QTableWidgetItem(text))
    if lines:
        table.setCurrentCell(row, 0)
    table.blockSignals(False)


class MainWindow(PagedWindow):
    FULL_WIDTH = 1600

    def __init__(self, steam_dir: Path | None = None, opener: Callable[[str], bool] = open_path,
                 launcher: Path | None = None, feed_url: str = news.FEED_URL, folder: Path = DATA_DIR,
                 confirm: Callable[..., bool] = popups.confirm) -> None:
        """Tests pass their own Steam folder, browser, program, feed and answers to the questions."""
        super().__init__(INFO, MANUAL_URL)
        self.steam_dir, self.opener, self.launcher = steam_dir, opener, launcher
        self.feed_url, self.folder, self.confirm = feed_url, folder, confirm
        self.items: list[news.NewsItem] = []
        self.entries: list[tuple[versions.Series, versions.Entry]] = []     # of the chosen system
        self.news_worker = UpdateChecker(self)
        self.news_worker.finished.connect(self._news_done)
        self.news_worker.failed.connect(lambda error: self._news_done(failure_text(error)))
        self.steam_worker = UpdateChecker(self)         # Steam closes for it, which takes a while
        self.steam_worker.finished.connect(lambda told: self.say(*told))
        self.steam_worker.failed.connect(lambda error: self.say(failure_text(error), logging.ERROR))
        info = about(APP_NAME, __version__, ABOUT)
        self.refresh_symbol = SymbolButton(glyphs.refresh, "Load the announcements again")
        self.refresh_symbol.clicked.connect(lambda: self.load_news())
        self.set_pages(Page("History", [InfoSymbol(info)], self._history_page(), HINTS[HISTORY]),
                       Page("Versions", [InfoSymbol(info)], self._versions_page(), HINTS[VERSIONS]),
                       Page("Regions", [InfoSymbol(info)], self._regions_page(), HINTS[REGIONS]),
                       Page("News", [self.refresh_symbol, InfoSymbol(info)], self._news_page(), HINTS[NEWS]))
        for text in self.texts:
            text.moved.connect(self.moved)

    @property
    def texts(self) -> tuple[Text, Text, Text]:
        return self.console_text, self.version_text, self.region_text

    # --- The pages --------------------------------------------------------------------------------------------

    def _table(self, columns: Sequence[str], chosen: Callable[[], None] | None = None,
               opened: Callable[[], None] | None = None) -> Table:
        table = Table(columns, wide=0)
        table.setMinimumHeight(1)
        if chosen is not None:
            table.itemSelectionChanged.connect(chosen)
        if opened is not None:
            table.activated.connect(lambda _index: opened())
        return table

    def _history_page(self) -> QWidget:
        self.console_table = self._table(("Console", "Year", "Sold"), self.show_console, self.search_console)
        self.console_text = Text()
        fill(self.console_table, [(c.short_name, c.year, c.sold.replace(" sold", "")) for c in history.CONSOLES])
        self.show_console()
        return beside((self.console_table, 1), (self.console_text, 1))

    def _versions_page(self) -> QWidget:
        self.system_table = self._table(("System",), self.show_system)
        self.version_table = self._table(("Version", "Model", "Released"), self.show_version)
        self.version_text = Text()
        fill(self.system_table, [(page.system,) for page in versions.PAGES], PS5)
        self.show_system()
        return beside((self.system_table, 9), (self.version_table, 17), (self.version_text, 19))

    def _regions_page(self) -> QWidget:
        self.region_table = self._table(("System",), self.show_region)
        self.region_text = Text()
        fill(self.region_table, [(section.console,) for section in SECTIONS], PS5)
        self.show_region()
        return beside((self.region_table, 5), (self.region_text, 18))

    def _news_page(self) -> QWidget:
        self.links = []
        for word, tooltip, url in (("Upcoming games", "PlayStation's page of upcoming games", news.UPCOMING_URL),
                                   ("New releases", "PlayStation's page of the newest games", news.NEW_RELEASES_URL),
                                   ("User guides", "Sony's manuals for every PlayStation product", GUIDES_URL)):
            button = ActionButton(word, "In the browser", tooltip)
            button.clicked.connect(lambda _checked=False, url=url: self.open_url(url))
            self.links.append(button)
        self.news_table = self._table(("Announcement", "Date"), opened=self.open_item)
        return rows(self.links, rest=self.news_table)

    def open_page(self, number: int) -> None:
        super().open_page(number)
        if number == NEWS and self.news_worker.running:
            self.say("Loading the PlayStation Blog…")
        elif number == NEWS and not self.items:
            self.load_news()

    def first(self) -> QWidget:
        """The page's list, so the first press of a key moves through it."""
        return (self.console_table, self.version_table, self.region_table, self.news_table)[self.page]

    def rescale(self, px: Callable[[int], int]) -> None:
        super().rescale(px)
        for text in self.texts:
            text.set_scale(self.scale)

    def open_key(self, key: str) -> None:
        """What a launch with --page asks for."""
        if key == "guides":
            self.open_url(GUIDES_URL)
        else:
            self.open_page({"history": HISTORY, "versions": VERSIONS, "regions": REGIONS, "news": NEWS}[key])

    # --- What is chosen ---------------------------------------------------------------------------------------

    def show_console(self) -> None:
        self.console_text.show_text(console_html(history.CONSOLES[max(0, self.console_table.currentRow())]))

    def search_console(self) -> None:
        name = history.CONSOLES[max(0, self.console_table.currentRow())].name
        self._browse(history.search_url(name), f"Searching the web for pictures of {name}.")

    def show_system(self) -> None:
        page = versions.PAGES[max(0, self.system_table.currentRow())]
        self.entries = [(series, entry) for series in versions.load_page(page, self.folder)
                        for entry in series.entries]
        fill(self.version_table, [(entry.short_version, entry.model, entry.release_date) for _, entry in self.entries])
        self.version_table.setColumnHidden(1, not any(entry.model for _, entry in self.entries))
        self.version_table.scrollToTop()
        self.show_version()

    def show_version(self) -> None:
        row = max(0, self.version_table.currentRow())
        if row < len(self.entries):
            self.version_text.show_text(version_html(*self.entries[row]))
        else:
            self.version_text.show_text(lambda _px, _dim: "No system software data available.")

    def show_region(self) -> None:
        self.region_text.show_text(region_html(SECTIONS[max(0, self.region_table.currentRow())]))

    # --- The news ---------------------------------------------------------------------------------------------

    def load_news(self) -> None:
        def job() -> list[news.NewsItem] | str:
            try:
                return news.load(INFO.user_agent, self.feed_url)
            except news.NewsError as error:
                return f"{error}"
        if self.news_worker.start(job):
            if self.refresh_symbol.hasFocus():
                self.news_table.setFocus()              # the symbol is muted while it loads
            self.refresh_symbol.setEnabled(False)
            self.say("Loading the PlayStation Blog…")

    def _news_done(self, result: list[news.NewsItem] | str) -> None:
        self.refresh_symbol.setEnabled(True)
        failed = isinstance(result, str)
        self.items = [] if failed else result
        now = datetime.now(timezone.utc)
        fill(self.news_table, [(item.title, news.format_date(item.published, now)) for item in self.items])
        if self.page == NEWS:
            self.say(f"Could not load announcements. {result} The symbol with the arrows tries again." if failed
                     else "" if self.items else "No announcements found.", logging.ERROR if failed else logging.INFO)
        elif failed:
            applog.result(f"Could not load announcements. {result}", logging.ERROR)
        if self.items:
            applog.result(f"Announcements loaded: {len(self.items)}")

    def open_item(self) -> None:
        row = self.news_table.currentRow()
        if 0 <= row < len(self.items):
            self.open_link(self.items[row].link)

    def open_link(self, url: str) -> None:
        """A link from the feed: only to PlayStation's own sites."""
        if news.allowed(url):
            self.open_url(url)
        else:
            self.say("Blocked unexpected link.", logging.WARNING)

    def open_url(self, url: str) -> None:
        self._browse(url, f"Opened {url} in the browser.")

    def _browse(self, url: str, done: str) -> None:
        started = self.opener(url)
        self.say(done if started else "No browser could be started.", logging.INFO if started else logging.ERROR)

    # --- Steam ------------------------------------------------------------------------------------------------

    def fill_menu(self, menu: popups.Menu) -> None:
        folder = self.steam_dir or steam.find_steam()
        if folder is None or self.steam_worker.running:
            return
        if self._in_steam(folder):
            menu.add(glyphs.remove, "Remove from Steam", self.remove_from_steam)
        else:
            menu.add(glyphs.add, "Add to Steam", self.add_to_steam)

    @staticmethod
    def _in_steam(folder: Path) -> bool:
        """Not when Steam's files cannot be read: adding then says why."""
        try:
            return steam_shortcut.in_steam(folder)
        except (steam.ShortcutError, OSError):
            return False

    def add_to_steam(self) -> None:
        self._change_steam(f"Add {APP_NAME} to Steam?", "It becomes a non-Steam game for every Steam user on this "
                           "computer. You can then start it from Big Picture Mode.", "Add", steam_shortcut.add,
                           "was added to")

    def remove_from_steam(self) -> None:
        self._change_steam(f"Remove {APP_NAME} from Steam?", "This removes the non-Steam game for every Steam user "
                           "on this computer.", "Remove", steam_shortcut.remove, "was removed from")

    def _change_steam(self, question: str, facts: str, yes: str, change: Callable[..., bool], verb: str) -> None:
        if steam.steam_running():
            facts += f" {STEAM_CLOSES}"
        if not self.confirm(self, question, facts, yes):
            return

        def job() -> tuple[str, int]:
            try:
                restarted = change(LOGO_PATH, self.launcher, self.steam_dir)
            except (steam_shortcut.NotInstalled, steam.SteamError, steam.ShortcutError, OSError) as error:
                return f"{error}", logging.ERROR
            return f"{APP_NAME} {verb} Steam." + (" Steam was started again." if restarted else ""), logging.INFO
        if self.steam_worker.start(job):
            self.say("Changing Steam's shortcuts…")

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        self.news_worker.stop()
        self.steam_worker.stop()
        super().closeEvent(event)
