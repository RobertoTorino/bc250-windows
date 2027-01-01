# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, on core's full-screen template: three pages with a box and a switch per setting, and Apply and Undo all
under them (owner, 20-12-2026 and 31-12-2026). A switch changes nothing by itself. Apply writes those of all pages, with
one question of Windows. The page Startup shows what is found on the PC."""

from __future__ import annotations

import logging
import threading

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QApplication, QFrame, QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from bc250_core import applog, elevated
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import design, glyphs
from bc250_core.full.pages import ActionButton
from bc250_core.full.view import InfoSymbol, PageButton, SymbolButton
from bc250_core.full.window import FullWindow
from bc250_core.platform import app_data, open_path
from bc250_core.widgets import about

from . import APP_ID, APP_NAME, INFO, ROOT, __version__, keepoff, restart
from .board import ABSENT, OFF_LATER, ON_LATER, Board, arguments
from .box import SettingBox
from .catalog import PAGES, STARTUP, Setting

WIKI = f"{SUITE_MANUAL_URL}apps/settings/"
ABOUT = ("Turns off what can slow down a game. It turns off parts of Windows, and programs that start with Windows."
         "<br>Set the switches, then choose Apply. When a change needs an administrator, Windows asks once. "
         "Most changes to Windows' services need a restart."
         "<br>The pin of a box keeps a setting off. If the setting comes back, the app turns it off again after you sign in."
         "<br>Undo all puts back what this app turned off."
         f'<br><a href="{WIKI}">The wiki</a> says what each setting does.')
LEGEND = "A / Enter  On or off    X  Apply    Y  Undo all    View / P  Keep off    LB / RB  Page    ☰  Settings    B / Esc  Close"
ACTION_W = 400
DONE = "Done. Restart Windows to finish."
DONE_NOW = "Done."                          # nothing that needs a restart
STORE = "ms-windows-store://pdp/?ProductId="
NOTHING = "No other program starts with Windows."
WAITS = {ON_LATER, OFF_LATER}


class MainWindow(FullWindow):
    own_written = pyqtSignal()              # from the thread that writes the user's own values
    found = pyqtSignal()                    # from the thread that looks what starts with Windows

    def __init__(self, board: Board | None = None, runner: elevated.Runner | None = None) -> None:
        super().__init__(INFO, WIKI, LEGEND)
        self.board = board or Board(app_data(APP_ID))
        self.runner = runner or elevated.Runner(self)
        self.changes: dict[str, int | None] = {}            # what Apply is writing now
        self.columns = 0
        self.page = PAGES[0]
        self.linking = threading.Lock()
        self.looked = False                 # whether what starts with Windows is known
        self._build()
        self.runner.ended.connect(lambda _code: self.write_own())
        self.own_written.connect(self.written)
        self.found.connect(self.show_found)
        self.runner.declined.connect(lambda: self.refused("Nothing changed: no administrator."))
        self.runner.failed.connect(lambda why: self.refused(f"Nothing changed: {why}."))
        self.refresh()
        self.start_looking()
        self.tick()
        self.resize(1280, 800)
        self.find()

    def _build(self) -> None:
        self.refresh_button = SymbolButton(glyphs.refresh, "Refresh: read the settings again")
        self.info_button = InfoSymbol(about(APP_NAME, __version__, ABOUT))
        self.log_button = SymbolButton(glyphs.log, "Log: what this app changed")
        self.contents = QWidget()
        self.boxes = [self.make_box(setting) for setting in self.board.settings]
        self.apply_button = ActionButton("Apply", "Nothing to change", colored=True)
        self.undo_button = ActionButton("Undo all", "Back to how it was", colored=True)
        self.restart_button = ActionButton("Restart", "Finishes the change")
        for button, action in ((self.refresh_button, self.refresh), (self.log_button, self.open_log),
                               (self.apply_button, self.apply), (self.undo_button, self.undo),
                               (self.restart_button, self.ask_restart)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        for button in (self.apply_button, self.undo_button, self.restart_button):
            button.moved.connect(self.moved)
        self.page_buttons = [PageButton(page) for page in PAGES]
        for button in self.page_buttons:
            button.set_lit(button.text() == self.page)
            button.clicked.connect(lambda _checked=False, page=button.text(): self.open_page(page))
        whole, self.grid, self.actions = QVBoxLayout(self.contents), QGridLayout(), QHBoxLayout()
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
        self.scroll.setWidget(self.contents)
        self.build([self.refresh_button, self.info_button, self.log_button], self.scroll, self.page_buttons)
        QApplication.instance().focusChanged.connect(self.show_focus)

    def make_box(self, setting: Setting) -> SettingBox:
        box = SettingBox(setting)
        box.setParent(self.contents)        # else it shows as a window of its own
        box.moved.connect(self.moved)
        box.toggled.connect(lambda _on: self.show_buttons())
        box.pinned.connect(lambda: self.keep_off(box))
        return box

    # --- The window -------------------------------------------------------------------------------------------

    def first(self) -> QWidget:
        return next((box for box in self.shown() if box.isEnabled()), self.refresh_button)

    def set_scale(self, scale: float) -> None:
        super().set_scale(scale)
        self.place_boxes()

    def rescale(self, px) -> None:
        self.grid.setSpacing(px(design.GAP))
        self.actions.setSpacing(px(design.GAP))
        self.contents.layout().setSpacing(px(design.GAP))
        for box in self.boxes:
            box.set_scale(self.scale)
        for button in (self.apply_button, self.undo_button, self.restart_button):
            button.set_scale(self.scale)
            button.setFixedWidth(px(ACTION_W))

    def shown(self) -> list[SettingBox]:
        """The boxes of the open page."""
        return [box for box in self.boxes if box.setting.page == self.page]

    def place_boxes(self, again: bool = False) -> None:
        """The boxes of the open page in as many columns as fit. *again*: also when their number is the same."""
        gap = self.grid.spacing()
        room = self.width() - 2 * round(design.MARGIN * self.scale) + gap
        columns = max(1, room // (self.boxes[0].width() + gap))
        if columns == self.columns and not again:
            return
        self.columns = columns
        while self.grid.count():
            self.grid.takeAt(0)
        shown = self.shown()
        for number, box in enumerate(shown):
            self.grid.addWidget(box, number // columns, number % columns)
        for box in self.boxes:
            box.setVisible(box in shown)

    def open_page(self, page: str) -> None:
        held = self.focusWidget()
        self.page = page
        for button in self.page_buttons:
            button.set_lit(button.text() == page)
        self.place_boxes(again=True)
        self.show_hint()
        self.scroll.verticalScrollBar().setValue(0)
        if self.isVisible() and (held is None or not held.isVisible()):
            self.first().setFocus()

    def step_page(self, step: int) -> None:
        """LB and RB (core's exit_keys)."""
        self.open_page(PAGES[(PAGES.index(self.page) + step) % len(PAGES)])

    def show_hint(self) -> None:
        self.hint = NOTHING if self.page == STARTUP and self.looked and not self.shown() else ""
        self.show_message()

    def show_focus(self, _old: QWidget | None, new: QWidget | None) -> None:
        """A long page follows the focus."""
        if new is not None and self.contents.isAncestorOf(new):
            self.scroll.ensureWidgetVisible(new)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().closeEvent(event)
        if event.isAccepted():
            try:
                QApplication.instance().focusChanged.disconnect(self.show_focus)
            except TypeError:               # silent: a second close
                pass

    def pad_button(self, name: str) -> None:
        super().pad_button(name)
        if name == "x":
            self.apply_button.click()           # does nothing while the button is off
        elif name == "y":
            self.undo_button.click()
        elif name == "view" and isinstance(self.focusWidget(), SettingBox):
            self.focusWidget().pinned.emit()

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
            if self.looked:                 # not while the window is being made
                self.find()

    def find(self) -> None:
        """In a thread: Windows takes a third of a second to list its tasks."""
        def work() -> None:
            self.board.find()
            self.found.emit()
        self.looked = False
        threading.Thread(target=work, name="what starts with Windows", daemon=True).start()

    def show_found(self) -> None:
        """The boxes of the page Startup, for what is there now. One that stays keeps its switch."""
        self.looked = True
        boxes = {box.setting.key: box for box in self.boxes}
        self.boxes = [boxes.pop(setting.key, None) or self.make_box(setting) for setting in self.board.settings]
        for box in boxes.values():
            self.grid.removeWidget(box)
            box.hide()
            box.deleteLater()
        for box in self.boxes:
            if box.scale != self.scale:
                box.set_scale(self.scale or 1.0)
        if self.page == STARTUP or boxes:
            self.open_page(self.page)
        else:
            self.place_boxes(again=True)
        self.show_states(keep=True)
        if bool(self.board.kept) != keepoff.shortcut().is_file():       # the app was removed and is back
            self.set_shortcut()

    def keep_off(self, box: SettingBox) -> None:
        """The pin. It counts at once, and changes nothing now."""
        key, name = box.setting.key, box.setting.name
        if self.changes or not self.looked or box.state == ABSENT:
            return
        on = key not in self.board.kept
        if on and box.is_on():
            self.say(f"{name} is on. Turn it off first, then choose the pin.")
            return
        try:
            self.board.keep_off(key, on)
        except OSError as error:
            self.say(f"The change to the pin was not saved: {error.strerror}.", logging.ERROR)
            return
        applog.action(f"Keep off: {name} {'on' if on else 'off'}")
        self.say(f"{name} stays off. If it comes back, the app turns it off again after you sign in." if on else
                 f"The app no longer keeps {name} off.")
        box.set_kept(on)
        self.set_shortcut()

    def set_shortcut(self) -> None:
        """In a thread: Windows writes the shortcut, which takes a moment."""
        def work() -> None:
            with self.linking:              # one at a time, and each writes what holds then
                try:
                    keepoff.set_shortcut(bool(self.board.kept))
                except OSError as error:
                    applog.result(f"Windows did not take the shortcut in the Startup folder: {error}", logging.ERROR)
        threading.Thread(target=work, name="keep off", daemon=True).start()

    def show_states(self, keep: bool) -> None:
        states = self.board.states()
        for box in self.boxes:
            if box.setting.key in states:       # else find() is just replacing the list
                box.set_state(states[box.setting.key], keep)
            box.set_kept(box.setting.key in self.board.kept)
        self.show_buttons()

    def wanted(self) -> dict[str, bool]:
        return {box.setting.key: box.isChecked() for box in self.boxes if box.waits()}

    def show_buttons(self) -> None:
        wanted, free = self.wanted(), self.looked and not self.changes
        count, later = len(wanted), any(not self.board.by_key[key].at_once for key in wanted if key in self.board.by_key)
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
        names = {box.setting.key: box.setting.name for box in self.boxes}
        applog.action(f"Apply: {', '.join(names[key] + (' on' if on else ' off') for key, on in self.wanted().items())}")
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
        if self.changes or not wanted or not self.looked:
            return
        try:
            self.changes = self.board.prepare(wanted)
        except OSError as error:                # how it was is not kept, so nothing is changed
            self.say(f"Nothing changed: {error.strerror}.", logging.ERROR)
            return
        for_all = {key: value for key, value in self.changes.items() if self.board.by_key[key].needs_administrator}
        self.show_buttons()
        if for_all:
            self.say("Windows asks for an administrator.")
            self.runner.start(elevated.command(__package__, ROOT, "--set", *arguments(for_all)))
        elif self.changes:
            self.write_own()

    def write_own(self) -> None:
        """In a thread: Windows can take a while to remove a package or put it back."""
        self.say("Windows is changing the settings. This can take a minute.")

        def work() -> None:
            self.board.write_own(self.changes)
            if any(self.board.by_key[key].page == STARTUP for key in self.changes):
                self.board.find()
            self.own_written.emit()
        threading.Thread(target=work, name="own settings", daemon=True).start()

    def written(self) -> None:
        changes, self.changes = self.changes, {}
        kept, wrong = set(self.board.kept), self.board.finish(changes)
        for key in changes:
            setting = self.board.by_key.get(key)
            if setting is not None and setting not in wrong:        # what Windows did not take is in the line below
                applog.change(f"{setting.name}: {'on' if self.board.is_on(setting) else 'off'}")
        self.show_states(keep=False)
        if self.board.kept != kept:
            self.set_shortcut()
        later = any(not self.board.by_key[key].at_once for key in changes if key in self.board.by_key)
        self.say(self.not_taken(wrong) if wrong else DONE if later else DONE_NOW, logging.ERROR if wrong else logging.INFO)

    def not_taken(self, wrong: list[Setting]) -> str:
        """What Windows did not take. A part that it has no copy of comes from the Microsoft Store."""
        text = f"Windows did not take: {', '.join(setting.name for setting in wrong)}."
        store = [setting for setting in wrong if setting.store and not self.board.is_on(setting)]
        if store and open_path(STORE + store[0].store):
            text += f" Install {store[0].name} from the Microsoft Store, which is open now."
        return text

    def refused(self, why: str) -> None:
        """Nothing was written. The switches stay as the user set them."""
        self.changes = {}
        self.board.tidy()
        self.show_states(keep=True)
        self.say(why, logging.WARNING)

    def open_log(self) -> None:
        if not open_path(applog.log_file(APP_ID)):
            self.say("Windows did not open the log.", logging.ERROR)
