# SPDX-License-Identifier: GPL-3.0-or-later
"""The main window, in core's full-screen template, on two pages:

  Quiz    the categories, a round and its results (quiz_page.py).
  Scores  the ten best rounds and the trophies (scores_page.py).

Escape and a controller's B leave a round for the categories, and the Scores page for a round that waits. Else they
close the window. The settings menu has the music, and adds the app to Steam (a non-Steam game, for Big Picture Mode)
and takes it out again."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent, QKeyEvent
from PyQt6.QtWidgets import QWidget

from bc250_core import SUITE_MANUAL_URL, steam
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import LEGEND_PAGES, Page, PagedWindow
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.updates import UpdateChecker, failure_text
from bc250_core.widgets import about

from . import APP_NAME, INFO, LOGO_PATH, __version__, parts, steam_shortcut
from .quiz import BONUS, PENALTY, ROUND_QUESTIONS, START_TIME
from .quiz_page import CHOOSING, RESULTS, QuizPage
from .scores import ScoreStore
from .scores_page import ScoresPage

QUIZ, SCORES = range(2)                             # the pages
MANUAL_URL = f"{SUITE_MANUAL_URL}apps/quiz/"
CLOCK = f"A right answer adds {BONUS} seconds. A wrong one takes {PENALTY}."
HINT_CHOOSING = f"Ten questions in {START_TIME} seconds. {CLOCK}"
HINT_RESULTS = "The round after a perfect one has five questions more. A quick quiz has no next round."
HINT_SCORES = "Your ten best rounds, and a trophy for every perfect round. A quick quiz does not count."
HINT_EMPTY = "No scores yet. Every finished round appears here. A quick quiz does not count."
STEAM_CLOSES = "Steam closes while its shortcut file changes and starts again afterward."
ABOUT = (f"PlayStation questions in rounds of {ROUND_QUESTIONS}, against the clock. The app keeps your scores and the "
         "trophies of perfect rounds.<br><br>"
         f"<a href='{MANUAL_URL}'>{APP_NAME} in the wiki</a><br><br>License: GPL-3.0-or-later.")


class MainWindow(PagedWindow):
    FULL_WIDTH = 1600

    def __init__(self, store: ScoreStore | None = None, steam_dir: Path | None = None, launcher: Path | None = None,
                 confirm: Callable[..., bool] = popups.confirm) -> None:
        """Tests pass their own scores, Steam folder, program and answers to the questions."""
        super().__init__(INFO, MANUAL_URL)
        self.steam_dir, self.launcher, self.confirm = steam_dir, launcher, confirm
        self.steam_worker = UpdateChecker(self)         # Steam closes for it, which takes a while
        self.steam_worker.finished.connect(lambda told: self.say(*told))
        self.steam_worker.failed.connect(lambda error: self.say(failure_text(error), logging.ERROR))
        store = store or ScoreStore()
        self.quiz, self.scores = QuizPage(store, self.settings), ScoresPage(store)
        info = about(APP_NAME, __version__, ABOUT)
        self.clear_symbol = SymbolButton(glyphs.delete, "Remove every score and trophy")
        self.clear_symbol.clicked.connect(self.clear_scores)
        self.set_pages(Page("Quiz", [InfoSymbol(info)], self.quiz, HINT_CHOOSING),
                       Page("Scores", [self.clear_symbol, InfoSymbol(info)], self.scores, HINT_SCORES))
        self.quiz.changed.connect(self.show_words)

    # --- The pages --------------------------------------------------------------------------------------------

    def open_page(self, number: int) -> None:
        if number == SCORES:
            self.quiz.leave()                           # a round waits, paused
            self.show_scores()
        super().open_page(number)
        self.show_words()
        self.quiz.play_music()

    def first(self) -> QWidget:
        return self.quiz.first() if self.page == QUIZ else self.scores.scores_table

    def rescale(self, px: Callable[[int], int]) -> None:
        super().rescale(px)
        self.quiz.set_scale(self.scale)

    def show_words(self) -> None:
        """The hint and the keys: what they say depends on the round."""
        if self.page == SCORES:
            self.hint = HINT_EMPTY if self.scores.empty else HINT_SCORES
            back = "Quiz" if self.quiz.in_game else "Close"
        else:
            self.hint = {CHOOSING: HINT_CHOOSING, RESULTS: HINT_RESULTS}.get(self.quiz.screen_, CLOCK)
            back = "Categories" if self.quiz.in_game else "Close"
        self.keys.setText(LEGEND_PAGES.replace("Close", back))
        self.say("")

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 (Qt override)
        """Escape, and a controller's B, one step back. Without a round core's keys close the window."""
        if event.key() == Qt.Key.Key_Escape and self.quiz.in_game:
            if self.page == SCORES:
                self.open_page(QUIZ)
            else:
                self.quiz.show_categories()
            event.accept()
            return
        super().keyPressEvent(event)

    # --- The scores -------------------------------------------------------------------------------------------

    def show_scores(self) -> None:
        self.scores.refresh()
        self.clear_symbol.setEnabled(not self.scores.empty)

    def clear_scores(self) -> None:
        if self.confirm(self, "Remove every score and trophy?", "This cannot be undone.", "Remove"):
            self.scores.scores_table.setFocus()         # the symbol is muted without scores
            self.scores.store.clear()
            self.show_scores()
            self.show_words()
            self.say("The scores and trophies are removed.")

    # --- The settings menu ------------------------------------------------------------------------------------

    def fill_menu(self, menu: popups.Menu) -> None:
        menu.add(parts.music, "Music", self.quiz.toggle_mute, on=not self.quiz.muted)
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
        self.quiz.close_down()
        self.steam_worker.stop()
        super().closeEvent(event)
