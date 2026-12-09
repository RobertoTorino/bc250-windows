# SPDX-License-Identifier: GPL-3.0-or-later
"""The window of the Start-menu entry, as BC-250 Quickfix has it: the suite's header (the name with the version, the
state, the info symbol), then every quickfix, a pill with its summary beside it; a click opens the quickfix's own
window. In the portal each quickfix is a tile of its own, which opens it straight away (Win-Quickfix.exe <key>)."""

from __future__ import annotations

from PyQt6.QtWidgets import QGridLayout

from bc250_core.card import CardWindow
from bc250_core.symbols import StateInfo, gear
from bc250_core.theme import GREEN, ORANGE
from bc250_core.widgets import ActionPill, hint_label, same_width

from . import APP_NAME, __version__
from .catalog import QUICKFIXES
from .windows import WINDOWS, QuickfixWindow

ABOUT = ("<b>Win Quickfix</b> gives you small windows for one job each, which come with the suite. In the portal "
         "each one is a tile of its own in System. Here they are all in one list.")


class MainWindow(CardWindow):
    def __init__(self) -> None:
        super().__init__(APP_NAME, __version__, ABOUT, state=StateInfo("Quickfixes", gear, GREEN, ORANGE))
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        self.buttons: dict[str, ActionPill] = {}
        for row, quickfix in enumerate(QUICKFIXES):
            button = ActionPill(quickfix.name, "Click to open")
            button.clicked.connect(lambda _=False, k=quickfix.key: self.open_quickfix(k))
            self.buttons[quickfix.key] = button
            grid.addWidget(button, row, 0)
            board = f" <span style='color:{ORANGE};'>Changes the board.</span>" if quickfix.changes_board else ""
            grid.addWidget(hint_label(quickfix.summary + board), row, 1)
        same_width(list(self.buttons.values()))
        self.page.addLayout(grid)
        self.page.addStretch(1)
        self.open: dict[str, QuickfixWindow] = {}
        self.refresh()

    def refresh(self) -> None:
        self.state.set_status(f"{len(QUICKFIXES)} quickfix" + ("es" if len(QUICKFIXES) != 1 else ""), "ok")

    def open_quickfix(self, key: str) -> QuickfixWindow:
        window = self.open.get(key)
        if window is None or not window.isVisible():
            window = self.open[key] = WINDOWS[key]()
        window.show()
        window.raise_()
        window.activateWindow()
        return window
