# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, on core's full-screen template: a box with a switch per setting, and Apply and Undo all under them (owner,
20-12-2026). A switch changes nothing by itself. Apply writes them all, with one question of Windows."""

from __future__ import annotations

import logging
import threading

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from bc250_core import applog, elevated
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import design, glyphs, marks
from bc250_core.full.pages import ActionButton
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.full.window import FullWindow
from bc250_core.platform import app_data, open_path
from bc250_core.widgets import about

from . import APP_ID, APP_NAME, INFO, ROOT, __version__, restart
from .board import OFF_LATER, ON_LATER, Board, arguments, needs_administrator
from .box import SettingBox
from .catalog import BY_KEY, SETTINGS

WIKI = f"{SUITE_MANUAL_URL}apps/settings/"
ABOUT = ("Turns off parts of Windows that a game does not need.<br>Set the switches, then choose Apply. Windows asks for an "
         "administrator once. The change counts after a restart. The power button's counts at once, and Game Bar's from the next game."
         "<br>Undo all puts back what this app turned off."
         f'<br><a href="{WIKI}">The wiki</a> says what each setting does.')
LEGEND = "A / Enter  On or off    X  Apply    Y  Undo all    ☰  Settings    B / Esc  Close"
ACTION_W = 400
DONE = "Done. Restart Windows to finish."
DONE_NOW = "Done."                          # nothing that needs a restart
WAITS = {ON_LATER, OFF_LATER}


class MainWindow(FullWindow):
    own_written = pyqtSignal()              # from the thread that writes the user's own values

    def __init__(self, board: Board | None = None, runner: elevated.Runner | None = None) -> None:
        super().__init__(INFO, WIKI, LEGEND)
        self.board = board or Board(app_data(APP_ID))
        self.runner = runner or elevated.Runner(self)
        self.changes: dict[str, int | None] = {}            # what Apply is writing now
        self.columns = 0
        self._build()
        self.runner.ended.connect(lambda _code: self.write_own())
        self.own_written.connect(self.written)
        self.runner.declined.connect(lambda: self.refused("Nothing changed: no administrator."))
        self.runner.failed.connect(lambda why: self.refused(f"Nothing changed: {why}."))
        self.refresh()
        self.start_looking()
        self.tick()
        self.resize(1280, 800)

    def _build(self) -> None:
        self.refresh_button = SymbolButton(glyphs.refresh, "Refresh: read the settings again")
        self.info_button = InfoSymbol(about(APP_NAME, __version__, ABOUT))
        self.log_button = SymbolButton(glyphs.log, "Log: what this app changed")
        self.boxes = [SettingBox(setting) for setting in SETTINGS]
        self.apply_button = ActionButton("Apply", "Nothing to change", kinds=(marks.BOARD, marks.ADMINISTRATOR))
        self.undo_button = ActionButton("Undo all", "Back to how it was", kinds=(marks.BOARD, marks.ADMINISTRATOR))
        self.restart_button = ActionButton("Restart", "Finishes the change", kinds=(marks.RISK,))
        for button, action in ((self.refresh_button, self.refresh), (self.log_button, self.open_log),
                               (self.apply_button, self.apply), (self.undo_button, self.undo),
                               (self.restart_button, self.ask_restart)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        for box in (*self.boxes, self.apply_button, self.undo_button, self.restart_button):
            box.moved.connect(self.moved)
        for box in self.boxes:
            box.toggled.connect(lambda _on: self.show_buttons())
        self.page = QWidget()
        whole, self.grid, self.actions = QVBoxLayout(self.page), QGridLayout(), QHBoxLayout()
        whole.setContentsMargins(0, 0, 0, 0)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.actions.addWidget(self.apply_button)
        self.actions.addWidget(self.undo_button)
        self.actions.addWidget(self.restart_button)
        self.actions.addStretch(1)
        whole.addLayout(self.grid)
        whole.addLayout(self.actions)
        whole.addStretch(1)
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.page)
        self.build([self.refresh_button, self.info_button, self.log_button], self.scroll)

    # --- The window -------------------------------------------------------------------------------------------

    def first(self) -> QWidget:
        return next((box for box in self.boxes if box.isEnabled()), self.refresh_button)

    def set_scale(self, scale: float) -> None:
        super().set_scale(scale)
        self.place_boxes()

    def rescale(self, px) -> None:
        self.grid.setSpacing(px(design.GAP))
        self.actions.setSpacing(px(design.GAP))
        self.page.layout().setSpacing(px(design.GAP))
        for box in self.boxes:
            box.set_scale(self.scale)
        for button in (self.apply_button, self.undo_button, self.restart_button):
            button.set_scale(self.scale)
            button.setFixedWidth(px(ACTION_W))

    def place_boxes(self) -> None:
        """The boxes in as many columns as fit."""
        gap = self.grid.spacing()
        room = self.width() - 2 * round(design.MARGIN * self.scale) + gap
        columns = max(1, room // (self.boxes[0].width() + gap))
        if columns != self.columns:
            self.columns = columns
            for number, box in enumerate(self.boxes):
                self.grid.addWidget(box, number // columns, number % columns)

    def pad_button(self, name: str) -> None:
        super().pad_button(name)
        if name == "x":
            self.apply_button.click()           # does nothing while the button is off
        elif name == "y":
            self.undo_button.click()

    # --- The settings -----------------------------------------------------------------------------------------

    def look(self) -> None:
        """At every tick. A switch the user has set stays."""
        if not self.changes:
            self.show_states(keep=True)

    def refresh(self) -> None:
        """Reads the settings again, and puts every switch to what the PC has."""
        if not self.changes:
            self.say("")
            self.show_states(keep=False)

    def show_states(self, keep: bool) -> None:
        states = self.board.states()
        for box in self.boxes:
            box.set_state(states[box.setting.key], keep)
        self.show_buttons()

    def wanted(self) -> dict[str, bool]:
        return {box.setting.key: box.isChecked() for box in self.boxes if box.waits()}

    def show_buttons(self) -> None:
        wanted, free = self.wanted(), not self.changes
        count, later = len(wanted), any(not BY_KEY[key].at_once for key in wanted)
        caption = (f"{count} change{'s' * (count != 1)}{', then a restart' * later}" if count else "Nothing to change")
        if caption != self.apply_button.caption:
            self.apply_button.caption = caption
            self.apply_button.setAccessibleName(f"Apply, {caption}")
            self.apply_button.update()
        self.apply_button.setEnabled(bool(count) and free)
        self.undo_button.setEnabled(bool(self.board.before) and free)
        self.restart_button.setEnabled(free and any(box.state in WAITS for box in self.boxes))
        self.log_button.setEnabled(applog.log_file(APP_ID).is_file())

    def apply(self) -> None:
        applog.action(f"Apply: {', '.join(BY_KEY[key].name + (' on' if on else ' off') for key, on in self.wanted().items())}")
        self.write(self.wanted())

    def undo(self) -> None:
        applog.action("Undo all")
        self.write({key: True for key in self.board.before})

    def ask_restart(self) -> None:
        answer = restart.ask(self)
        if answer == restart.YES:
            applog.action("Restart Windows")
            try:
                restart.restart_windows()
            except OSError as error:
                self.say(f"Windows did not restart: {error.strerror}.", logging.ERROR)
        elif answer == restart.NO:
            self.close()

    def write(self, wanted: dict[str, bool]) -> None:
        if self.changes or not wanted:
            return
        try:
            self.changes = self.board.prepare(wanted)
        except OSError as error:                # how it was is not kept, so nothing is changed
            self.say(f"Nothing changed: {error.strerror}.", logging.ERROR)
            return
        for_all = {key: value for key, value in self.changes.items() if needs_administrator(key)}
        self.show_buttons()
        if for_all:
            self.say("Windows asks for an administrator.")
            self.runner.start(elevated.command(__package__, ROOT, "--set", *arguments(for_all)))
        elif self.changes:
            self.write_own()

    def write_own(self) -> None:
        """In a thread: Windows can take a while to remove a package or put it back."""
        self.say("Windows is changing it. This can take a minute.")

        def work() -> None:
            self.board.write_own(self.changes)
            self.own_written.emit()
        threading.Thread(target=work, name="own settings", daemon=True).start()

    def written(self) -> None:
        changes, self.changes = self.changes, {}
        wrong = self.board.finish(changes)
        for key in changes:
            name = BY_KEY[key].name
            if name not in wrong:               # what Windows did not take is in the line below
                applog.change(f"{name}: {'on' if self.board.is_on(BY_KEY[key]) else 'off'}")
        self.show_states(keep=False)
        later = any(not BY_KEY[key].at_once for key in changes)
        self.say(f"Windows did not take: {', '.join(wrong)}." if wrong else DONE if later else DONE_NOW,
                 logging.ERROR if wrong else logging.INFO)

    def refused(self, why: str) -> None:
        """Nothing was written. The switches stay as the user set them."""
        self.changes = {}
        self.board.tidy()
        self.show_states(keep=True)
        self.say(why, logging.WARNING)

    def open_log(self) -> None:
        if not open_path(applog.log_file(APP_ID)):
            self.say("Windows did not open the log.", logging.ERROR)
