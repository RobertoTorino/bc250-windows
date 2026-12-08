# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, a card (core's card.py): the name, the symbols at the right end (the state, refresh and info), the
boxes and pills on the row under the title (five on a row at most) and the page below it. The header holds no words
beside the name: a click on the state's symbol opens them."""

from __future__ import annotations

from bc250_core.card import CardWindow
from bc250_core.symbols import StateInfo, board
from bc250_core.theme import GREEN, GREY, ORANGE
from bc250_core.widgets import MetricBox, hint_label

from . import APP_NAME, __version__


class MainWindow(CardWindow):
    def __init__(self) -> None:
        super().__init__(APP_NAME, __version__, "Read-only diagnostics of the board. Always installed.",
                         state=StateInfo("Board test", board, GREEN, ORANGE))
        self.status_box = MetricBox("Status")
        self.set_rows([self.status_box])        # a second list is a second row
        self.page.addWidget(hint_label("Read-only diagnostics of the board. Always installed."))
        self.page.addStretch(1)
        self.refresh()

    def refresh(self) -> None:
        """Reads what the window shows; the state and the status box follow it. The refresh symbol calls it."""
        self.state.set_status("Ready", "ok")
        self.status_box.set_value("\u2014", "Nothing to show yet.")
        self.status_box.set_colour(GREY)
