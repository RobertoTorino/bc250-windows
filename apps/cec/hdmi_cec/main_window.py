# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template (full/pages.py), with one page: the TV's power, its name and the board's input,
and a button for each thing the TV can be asked. helper.py does the asking."""

from __future__ import annotations

import logging

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QGuiApplication

from bc250_core import applog
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs
from bc250_core.full.pages import ActionButton, Page, PagedWindow, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton

from . import INFO, __version__, driver
from .helper import Link

WIKI_URL = f"{SUITE_MANUAL_URL}apps/cec/"
HINT = "HDMI-CEC must be on in the TV's settings."
POWERS = {0: "On", 1: "Standby", 2: "Turning on", 3: "Turning off"}
# The word for the helper, the button's word, what it works on, its tooltip and the log's line
ACTIONS = (("on", "Turn on", "TV", "Wake the TV and switch it to this board", "Asked the TV to turn on"),
           ("standby", "Standby", "TV", "Put the TV in standby. The board stays on", "Asked the TV to go to standby"),
           ("switch", "Switch", "TV to this board", "Show this board on the TV", "Asked the TV to show this board"),
           ("down", "Down", "Volume", "Turn the TV's volume down one step", "Asked the TV to turn the volume down"),
           ("mute", "Mute", "Volume", "Turn the TV's sound off, or on again", "Asked the TV to mute or unmute"),
           ("up", "Up", "Volume", "Turn the TV's volume up one step", "Asked the TV to turn the volume up"))
AGAIN = (3000, 9000)                    # ms after a change of power: ask the TV how it is now
ABOUT = ("The buttons control the TV over the HDMI cable, with HDMI-CEC. TVs have a brand name for it, such as "
         "Anynet+, SimpLink or Bravia Sync.<br><br>The GPU driver lets only an administrator send to the TV. So Windows asks "
         "for your permission once, when the app opens. Nothing keeps running after you close the app."
         f'<br><br><a href="{WIKI_URL}">More in the wiki</a>.<br><br>Version {__version__}. License: GPL-3.0-or-later.')


def screen_name() -> str:
    """The name the TV gives of itself, as Windows has it."""
    screen = QGuiApplication.primaryScreen()
    return screen.model().strip() if screen else ""


def place(physical: int) -> str:
    """0x1000 is the TV's first input. Behind a receiver there is no input of the TV to name: 1.2.0.0."""
    if physical in (0, 0xFFFF):
        return "—"
    if not physical & 0x0FFF:
        return f"HDMI {physical >> 12}"
    return ".".join(str(physical >> shift & 15) for shift in (12, 8, 4, 0))


class MainWindow(PagedWindow):
    def __init__(self, state=driver.state, name=screen_name, link: Link | None = None) -> None:
        super().__init__(INFO, WIKI_URL)
        self.state, self.name = state, name
        self.link = link or Link(self)
        self.link.answered.connect(self.answered)
        self.link.lost.connect(self.lost)
        self.power_box, self.name_box = ValueBox("TV power"), ValueBox("Name of the TV")
        self.input_box = ValueBox("Input of this board")
        self.refresh_button = SymbolButton(glyphs.refresh, "Ask the TV again")
        self.refresh_button.clicked.connect(lambda _checked=False: self.refresh())
        self.buttons = {}
        for word, title, what, tip, _line in ACTIONS:
            self.buttons[word] = button = ActionButton(title, what, tip, colored=True)
            button.clicked.connect(lambda _checked=False, word=word: self.link.say(word))
        buttons = list(self.buttons.values())
        self.set_pages(Page("TV", (self.refresh_button, InfoSymbol(ABOUT)),
                            rows([self.power_box, self.name_box, self.input_box], buttons[:3], buttons[3:]), HINT))
        self.later = [QTimer(self) for _ms in AGAIN]
        for timer, ms in zip(self.later, AGAIN, strict=True):
            timer.setSingleShot(True)
            timer.setInterval(ms)
            timer.timeout.connect(lambda: self.link.ready and self.link.say("ask"))
        self.read()

    def read(self) -> bool:
        """What needs no message to the TV. Whether the driver can send one."""
        now = self.state()
        self.name_box.set_value(self.name() or "—")
        self.input_box.set_value(place(now.physical) if now else "—")
        for button in self.buttons.values():
            button.setEnabled(now is not None)
        if now is None:
            self.say("The GPU driver does not support HDMI-CEC. Install the suite's GPU driver, 39v10 or newer.",
                     logging.WARNING)
        return now is not None

    def refresh(self) -> None:
        """Reads and asks again: when the window opens, and on the refresh symbol."""
        if self.read():
            self.link.say("ask")

    def answered(self, word: str, power: int | None, why: str) -> None:
        if why:
            if word == "ask":
                self.power_box.set_value("—", why)
            self.say(why, logging.WARNING)
            return
        self.say("")
        if word == "ask":
            shown = POWERS.get(power, "—")
            self.power_box.set_value(shown)
            applog.result(f"The TV says: {shown.lower()}.")
            return
        applog.action(next(line for one, _title, _what, _tip, line in ACTIONS if one == word))
        if word in ("on", "standby"):
            for timer in self.later:
                timer.start()

    def lost(self, why: str, declined: bool) -> None:
        self.power_box.set_value("—", why)
        self.say(why + (" Press a button to be asked again." if declined else ""), logging.WARNING)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().closeEvent(event)
        self.link.close()
