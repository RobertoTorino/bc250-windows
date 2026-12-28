# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template (full/pages.py) with a page per quickfix (pages.py). In the portal each
quickfix is a tile of its own, which opens the window on its page (Win-Quickfix.exe <key>)."""

from __future__ import annotations

import logging
from collections.abc import Sequence

from bc250_core.full.pages import Page, PagedWindow

from . import INFO
from .catalog import BY_KEY
from .pages import PAGES, WIKI_URL, QuickfixPage


class MainWindow(PagedWindow):
    def __init__(self, quickfix: str = "", pages: Sequence[QuickfixPage] | None = None) -> None:
        """Opens on the page of *quickfix*, a key of the catalog, else on the first one."""
        super().__init__(INFO, WIKI_URL)
        self.quickfixes = list(pages) if pages is not None else [make() for make in PAGES.values()]
        for page in self.quickfixes:
            page.say = self.say
            page.refresh_button.clicked.connect(lambda _checked=False: self.refresh())
        self.set_pages(*(Page(page.quickfix.page, page.symbols, page.contents) for page in self.quickfixes))
        if quickfix:
            self.open_quickfix(quickfix)

    def say(self, text: str, level: int = logging.INFO) -> None:
        """What a page did can change its hint too."""
        self.hint = self.quickfixes[self.page].hint
        super().say(text, level)

    def read(self) -> None:
        """Reads the open page. What the last step said stays."""
        page = self.quickfixes[self.page]
        page.refresh()
        self.hint = page.hint
        self.show_message()

    def refresh(self) -> None:
        self.say("")
        self.read()

    def open_page(self, number: int) -> None:
        super().open_page(number)
        self.read()

    def open_quickfix(self, key: str) -> None:
        """A tile of the portal, also while the window is open."""
        if key in BY_KEY:
            self.open_page([page.quickfix.key for page in self.quickfixes].index(key))

    def set_active(self, active: bool) -> None:
        """Back from the terminal that installed a tool, the page reads again."""
        back = active and not self.active
        super().set_active(active)
        if back:
            self.read()
