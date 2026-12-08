# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, a card (core's card.py): the name with the version, the state and the info symbol beside it, the
refresh symbol at the right end, the boxes and pills on the row under the title (five on a row at
most) and the page below it."""

from __future__ import annotations

from bc250_core.card import CardWindow
from bc250_core.theme import GREY
from bc250_core.widgets import MetricBox, hint_label

from . import APP_NAME, __version__


class MainWindow(CardWindow):
    def __init__(self) -> None:
        super().__init__(APP_NAME, __version__, "Read-only diagnostics of the board. Always installed.")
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
