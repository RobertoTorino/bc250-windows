# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template (full/pages.py), with one page: the map of the Compute Units (CUs). The app only
shows (owner, 31-12-2026). An unlocked board shows its CUs without a file: the GPU's driver says which ones are on. The
results file says which ones are bad, and which 24 a stock board has on. No button changes anything on the board."""

from __future__ import annotations

import logging
from pathlib import Path

from PyQt6.QtWidgets import QFileDialog

from bc250_core import applog
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import Page, PagedWindow
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.text import window_title

from . import INFO, __version__, board, results
from .cu_map import CuMap

WIKI_URL = f"{SUITE_MANUAL_URL}apps/compute/"
ABOUT = ("Shows which Compute Units (CUs) of the GPU are on. A block is a WGP, which is two CUs. Green is on, gray is off, "
         "and orange failed one or more tests.<br><br>The results file of BC-250 CU Unlock on Bazzite says which ones are bad. "
         "It also says which 24 CUs a stock board has on. Choose this board's file with the folder symbol.<br><br>"
         "The app changes nothing on the board."
         f'<br><br><a href="{WIKI_URL}">More in the wiki</a>.<br><br>Version {__version__}. License: GPL-3.0-or-later.')
CHOOSE = "Choose this board's results file to see which ones."
CHOOSE_BAD = "Choose this board's results file to see which ones are bad."


def why(error: Exception) -> str:
    return str(error) if isinstance(error, ValueError) else f"{error.strerror or error}."


class MainWindow(PagedWindow):
    def __init__(self, read=board.read) -> None:
        super().__init__(INFO, WIKI_URL)
        self.read, self.map = read, CuMap()
        self.results_button = SymbolButton(glyphs.folder, "Choose this board's results file of BC-250 CU Unlock")
        self.refresh_button = SymbolButton(glyphs.refresh, "Read the Compute Units again")
        self.results_button.clicked.connect(lambda _checked=False: self.choose_results())
        self.refresh_button.clicked.connect(lambda _checked=False: self.refresh())
        self.set_pages(Page("Compute Units", (self.results_button, self.refresh_button, InfoSymbol(ABOUT)), self.map))
        self.refresh()

    def refresh(self) -> None:
        """Reads the board and the results file: at the start, after another file, and on the refresh symbol."""
        found, trouble = None, ""
        try:
            found = results.load(results.kept_file())
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as error:
            trouble = f"The results file is not used. {why(error)}"
        try:
            now = self.read()
        except FileNotFoundError:
            now, hint = None, "The BC-250 driver is not installed."
        except OSError as error:
            now, hint = None, f"The GPU's driver did not answer: {why(error)}"
        on = None
        if now is not None:
            number = results.count(now.masks) if now.unlocked else board.STOCK
            hint = f"{number} of 40 Compute Units are on. "
            on = now.masks if now.unlocked else found.stock if found else None
            if now.unlocked and found is not None and found.unlocked != on:
                found, trouble = None, f"{hint}The results file does not match this unlock, so it is not used."
            hint += CHOOSE if on is None else "One WGP is two Compute Units." if found else CHOOSE_BAD
        self.map.show_masks(on, found)
        applog.result(hint)
        self.hint = hint
        self.say(trouble, logging.WARNING if trouble else logging.INFO)

    def choose_results(self) -> None:
        name, _filter = QFileDialog.getOpenFileName(self, window_title("Choose the CU results"), str(Path.home()),
                                                    results.FILTER)
        if not name:
            return
        try:
            found = results.load(Path(name))
            if not popups.confirm(self, "Are these the results of this board?",
                                  f"The file comes from {found.board}. The bad CUs differ per board. The results count only "
                                  "for the board that ran the test.", "Use"):
                return
            results.keep(Path(name))
        except (OSError, ValueError) as error:
            self.say(f"The results file is not used. {why(error)}", logging.WARNING)
            return
        applog.change("The app uses another results file")
        self.refresh()
