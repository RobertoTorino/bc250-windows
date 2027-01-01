# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the title with the batteries, the way back to the portal and the window's symbols, what the board does now, the big symbols, the app's
own part, and the lines with a message and the keys.

It is light on the board, because a game needs all of it. Nothing is animated. One timer reads the board, and it stops
while another window has the focus, unless the app still watches something then (watching())."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QLayout, QVBoxLayout, QWidget

from .. import applog, portal_link
from ..appinfo import AppInfo
from ..platform import open_path
from ..sensors import Sensors
from ..settings import open_settings
from ..theme import header_font, muted
from ..widgets import accent, current_theme
from . import design, glyphs, popups, status
from .view import BatteryMark, SymbolButton

FULL_KEY = "full_screen"
SMALLEST_WINDOW = (640, 480)
EVERY = 3000                            # ms between two looks at the board
EVERY_AWAY = 10000                      # the same while another window has the focus and the app still watches
BATTERY_LOOKS = 20                      # the batteries are read once in this many looks: a minute


class FullWindow(QWidget):
    moved = pyqtSignal(str)             # an arrow key: up, down, left or right
    FULL_WIDTH = 0                      # px the app's own part needs at full size; 0: only the height sets the scale

    def __init__(self, info: AppInfo, wiki: str, legend: str = "", batteries: bool = False) -> None:
        """Without a *legend* there is no line of keys. With *batteries* those of the connected devices show in the title row."""
        super().__init__()
        self.setWindowTitle(info.name)
        self.wiki, self.batteries = wiki, batteries
        self.settings = open_settings(info, self)
        self.sensors: Sensors | None = None                         # open only while the window is looked at
        self.scale, self.looks = 0.0, 0
        self.active, self.closed, self.looking = True, False, False
        self.aside = False                                          # minimized for a game, until it is looked at again
        self.said, self.hint = "", ""
        self.title, self.status = QLabel(info.name), QLabel()
        self.message, self.keys = QLabel(), QLabel(legend)
        # Back to the portal (owner, 27-12-2026). Hidden without an installed portal.
        self.portal_button = SymbolButton(glyphs.home, "Portal: back to the portal")
        self.menu_button = SymbolButton(glyphs.menu, "Settings")
        self.minimize_button = SymbolButton(glyphs.minimize, "Minimize")
        self.close_button = SymbolButton(glyphs.close, "Close")
        self.battery_row, self.symbol_row, self.whole = QHBoxLayout(), QHBoxLayout(), QVBoxLayout(self)
        self.whole.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)     # the view's size follows the window's
        self.setMinimumSize(*SMALLEST_WINDOW)
        self.symbols: list[QWidget] = []
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)

    def build(self, row: Sequence[QWidget], contents: QWidget, right: Sequence[QWidget] = ()) -> None:
        """The symbols of *row*, with *right* at the end of their line, and the app's own part under them."""
        self.symbols = [*row, *right, self.portal_button, self.menu_button, self.minimize_button, self.close_button]
        for button, action in ((self.portal_button, self.open_portal),
                               (self.menu_button, self.open_menu), (self.minimize_button, self.showMinimized),
                               (self.close_button, self.close)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        for button in self.symbols:
            button.moved.connect(self.moved)
        self.battery_row.setSpacing(0)
        header = self.header = QHBoxLayout()
        header.addWidget(self.title)
        header.addStretch(1)
        header.addLayout(self.battery_row)
        for button in (self.portal_button, self.menu_button, self.minimize_button, self.close_button):
            header.addWidget(button)
        self.portal_button.setVisible(portal_link.program() is not None)
        for button in row:
            self.symbol_row.addWidget(button)
        self.symbol_row.addStretch(1)
        for button in right:
            self.symbol_row.addWidget(button)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background:{current_theme().text};")
        for label in (self.message, self.keys):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message.setWordWrap(True)
        self.whole.addLayout(header)
        self.whole.addWidget(self.status)
        self.whole.addLayout(self.symbol_row)
        self.whole.addWidget(line)
        self.whole.addWidget(contents, 1)
        self.whole.addWidget(self.message)
        self.whole.addWidget(self.keys)
        self.keys.setVisible(bool(self.keys.text()))

    def start_looking(self) -> None:
        """From now on the window reads the board. A second call does nothing."""
        if self.looking:
            return
        self.looking = True
        self.timer.start(EVERY)
        QApplication.instance().applicationStateChanged.connect(
            lambda state: self.set_active(state == Qt.ApplicationState.ApplicationActive))

    # --- What an app fills in ---------------------------------------------------------------------------------

    def look(self) -> None:
        """What the app itself reads, at every tick."""

    def watching(self) -> bool:
        """Whether look() is still needed while another window has the focus."""
        return False

    def first(self) -> QWidget:
        """What has the focus when the window opens."""
        return self.menu_button

    def rescale(self, px: Callable[[int], int]) -> None:
        """The app's own part at another scale: px() gives a size at it."""

    def fill_menu(self, menu: popups.Menu) -> None:
        """The app's own settings in the menu."""

    def portal_stays_closed(self) -> str:
        """Why the portal may not open now, "" when it may. An app that closed the portal for its own work says
        so here (Win Game Benchmark, during a series)."""
        return ""

    def pad_button(self, name: str) -> None:
        """The controller's buttons that core leaves to the app (keys.py)."""
        if name == "start":
            self.open_menu()

    # --- The window -------------------------------------------------------------------------------------------

    def full(self) -> bool:
        return self.settings.value(FULL_KEY, True, type=bool)

    def open(self) -> None:
        if self.full():
            self.showFullScreen()
        else:
            super().showNormal()
        if self.focusWidget() is None:
            self.first().setFocus()

    def showNormal(self) -> None:  # noqa: N802 (Qt override)
        """A second launch restores a minimized window with this: full screen again when it was."""
        self.open()

    def step_aside(self) -> None:
        """Out of the way of a game. Minimized, not hidden: it stays on the taskbar and in Alt+Tab."""
        self.aside = True
        self.showMinimized()

    def come_back(self) -> None:
        """After the game the window stepped aside for."""
        if self.aside and not self.closed:
            self.aside = False
            self.open()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.closed = True
        self.timer.stop()
        self.close_sensors()
        super().closeEvent(event)

    def set_full(self, on: bool) -> None:
        self.settings.setValue(FULL_KEY, on)
        self.settings.sync()
        self.open()

    def open_portal(self) -> None:
        """The portal to the front, started when it is closed. This window stays open."""
        applog.action("Portal")
        why = self.portal_stays_closed()
        if why:
            self.say(why)
            return
        try:
            how = portal_link.open()
        except OSError as error:
            self.say(f"The portal did not start: {error}", logging.ERROR)
            return
        if how:
            applog.result("The portal came to the front." if how == portal_link.SHOWN else "The portal was started.")
        else:
            self.say("The portal is not installed.", logging.WARNING)

    def open_menu(self) -> None:
        menu = popups.Menu(self)
        menu.add(glyphs.full, "Full screen", lambda: self.set_full(not self.full()), on=self.full())
        self.fill_menu(menu)
        menu.add(glyphs.wiki, "The wiki", lambda: open_path(self.wiki))
        menu.open_under(self.menu_button)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        wide = self.width() / self.FULL_WIDTH if self.FULL_WIDTH else 1.0
        self.set_scale(max(design.SMALLEST, min(1.0, self.height() / design.FULL_HEIGHT, wide)))

    def set_scale(self, scale: float) -> None:
        if scale == self.scale:
            return
        self.scale = scale
        popups.set_scale(scale)

        def px(size: int) -> int:
            return round(size * scale)

        self.whole.setContentsMargins(px(design.MARGIN), px(design.MARGIN_TOP), px(design.MARGIN), px(design.MARGIN_BOTTOM))
        self.whole.setSpacing(px(design.ROW_GAP))
        self.symbol_row.setSpacing(px(design.SYMBOL_GAP))
        self.title.setStyleSheet(header_font() + f"font-size:{px(design.TITLE_FONT)}px; font-weight:800;")
        self.status.setStyleSheet(f"font-size:{px(design.STATUS_FONT)}px; font-weight:500;")
        self.keys.setStyleSheet(f"font-size:{px(design.KEYS_FONT)}px; font-weight:700; color:{muted(current_theme())};")
        for button in self.symbols:
            button.set_scale(scale)
        self.rescale(px)
        self.show_message()
        self.show_batteries()

    # --- What the board does ----------------------------------------------------------------------------------

    def set_active(self, active: bool) -> None:
        """Another window has the focus, or this one again."""
        if active == self.active:
            return
        self.active = active
        self.timer.start(EVERY if active else EVERY_AWAY)
        if active:
            self.aside = False
            self.looks = 0
            self.tick()
        else:
            self.close_sensors()

    def tick(self) -> None:
        if self.active:
            if self.sensors is None:
                self.sensors = self.open_sensors()
            self.status.setText(status.line(self.sensors.read()))
            if self.batteries and self.looks % BATTERY_LOOKS == 0:
                self.show_batteries(status.batteries())
            self.looks += 1
            self.look()
        elif self.watching():
            self.look()
        else:
            self.timer.stop()                       # nothing to watch until the window has the focus again

    def show_batteries(self, found: list[status.Battery] | None = None) -> None:
        """Without *found* the same batteries, at another scale."""
        marks = [self.battery_row.itemAt(i).widget() for i in range(self.battery_row.count())]
        wanted = [mark.battery for mark in marks] if found is None else found
        if [(mark.battery, mark.scale) for mark in marks] == [(battery, self.scale) for battery in wanted]:
            return
        for mark in marks:
            self.battery_row.removeWidget(mark)
            mark.deleteLater()
        for battery in wanted:
            self.battery_row.addWidget(BatteryMark(battery, self.scale or 1.0))

    def open_sensors(self) -> Sensors:
        return Sensors()

    def close_sensors(self) -> None:
        if self.sensors is not None:
            self.sensors.close()
            self.sensors = None

    def say(self, text: str, level: int = logging.INFO) -> None:
        """What the app has to say, in the window and in its log. *level* ERROR when something failed."""
        applog.shown(text, level)
        self.said = text
        self.show_message()

    def show_message(self) -> None:
        """The line over the keys: what the app has to say, in the accent, else its hint."""
        color = accent() if self.said else muted(current_theme())
        style = f"font-size:{round(design.MESSAGE_FONT * (self.scale or 1.0))}px; color:{color};"
        if self.message.styleSheet() != style:
            self.message.setStyleSheet(style)
        self.message.setText(self.said or self.hint)
