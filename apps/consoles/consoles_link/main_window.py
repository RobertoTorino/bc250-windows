# SPDX-License-Identifier: AGPL-3.0-or-later
"""The window, in core's full-screen template, on three pages:

  Play      the registered consoles: stream one, wake it, its settings, its Steam entry.
  Register  the consoles on the network, and the account ID and the PIN to register the board with one.
  Tests     a session, a stream without a picture and the controllers, over the log.

Every network step runs off the GUI thread (jobs.py through core's UpdateChecker) and reports back in the line over
the keys and in the log; Stream shows the picture in its own window (stream_view.py) until that window closes. The
personal details (account ID, online ID, addresses) are masked until Show personal details is on (the menu), and the
log is always copied masked (privacy.py)."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from types import ModuleType

from PyQt6.QtCore import QMimeData, Qt
from PyQt6.QtGui import QCloseEvent, QGuiApplication
from PyQt6.QtWidgets import QDialog, QTableWidgetItem, QVBoxLayout, QWidget

from bc250_core import SUITE_MANUAL_URL, applog, presses
from bc250_core.full import design, glyphs, popups
from bc250_core.full.pages import Output, Page, PagedWindow, StateButton, Table, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import app_data, private
from bc250_core.settings import SettingsStore
from bc250_core.updates import UpdateChecker, failure_text
from bc250_core.widgets import about

from . import (APP_ID, APP_NAME, INFO, LOGO_PATH, __version__, jobs, privacy, steam_settings, steam_shortcuts,
               stream_stats)
from .consoles import ConsoleStore, RegisteredConsole, parse_account_id, parse_login_pin, parse_pin
from .controller_test import ControllerTest
from .dialogs import AccountDialog, LineDialog
from .discovery import Console
from .history import HistoryStore
from .history_dialog import HistoryDialog
from .jobs import Outcome
from .options_dialog import StreamOptionsDialog
from .stream_options import AUTO, StreamOptions
from .stream_view import StreamWindow
from .target import rp_version, software_version

PLAY, REGISTER, TESTS = range(3)            # the pages
WIKI_URL = f"{SUITE_MANUAL_URL}apps/consoles/"
STATES = {"ready": "On", "standby": "Rest mode", "unknown": "Unknown"}
NONE, NOT_SET = "—", "Not set"
HINTS = ("A on a console starts its stream. The controllers on the board play.",
         "Register a console once. Its Remote Play has to be on.",
         "What the app did, newest last. Your account ID and the addresses stay masked.")
WHERE = ("The console shows the PIN for a few minutes.\n"
         "PS5: Settings > System > Remote Play > Link Device\n"
         "PS4: Settings > Remote Play Connection Settings > Add Device\n"
         "The account ID is a number, not your online name. The app can find it for you.")
WHERE_H = 152                               # px the lines of WHERE need at full size
STEAM_CLOSES = "Steam closes for it and starts again right after."
Runner = Callable[[Callable[[], Outcome], Callable[[Outcome], None]], bool]


def about_text(folder: Path) -> str:
    """The info symbol's: what the app does, its two settings and where its files are."""
    return ("Remote Play with your own PS4 or PS5 on the BC-250, over your home network. The app talks to consoles and "
            "PSN only when you press a button.<br><br>"
            "<b>Show personal details</b>, in the settings, shows the account ID, the PSN online ID and the consoles' "
            "addresses in full until you turn it off. They are masked at every start, and always in what you copy from "
            "the log.<br><br>"
            "<b>Steam opens on the PS button</b> is Steam's own setting Guide Button Focus Steam. Turn it off so the "
            "PS button only goes to the console.<br><br>"
            "<b>Remove</b> forgets a console's keys on this board. A PS5 also lists the board under Link Device, where "
            "you can remove it.<br><br>"
            f"<b>Keys, history and log</b>: {private(folder)}<br><br>"
            f"<a href='{WIKI_URL}'>{APP_NAME} in the wiki</a><br><br>License: AGPL-3.0.")


class RemotePlaySettings(SettingsStore):
    DEFAULTS = {"account_id": "", "address": ""}


class MaskedLog(Output):
    """The log: copied text is always masked, whatever the window shows."""

    def __init__(self, masker: privacy.Masker):
        super().__init__("Messages appear here.")
        self.setLineWrapMode(self.LineWrapMode.WidgetWidth)         # no focus, so nothing scrolls it sideways
        self.masker = masker

    def createMimeDataFromSelection(self) -> QMimeData:
        data = QMimeData()
        data.setText(self.masker.mask(self.textCursor().selectedText().replace("\N{PARAGRAPH SEPARATOR}", "\n")))
        return data


def make_button(word: str, caption: str, action: Callable[[], object], tooltip: str = "") -> StateButton:
    button = StateButton(word, caption, tooltip)
    button.clicked.connect(lambda: action())
    return button


def show_button(button: StateButton, word: str, caption: str) -> None:
    """Only what changed is painted again."""
    if button.text() != word:
        button.setText(word)
        button.setAccessibleName(f"{word}, {caption}")
        button.update()
    button.show_state(caption, None)


def fill(table: Table, lines: list[tuple[str, ...]], chosen: int) -> None:
    table.setRowCount(len(lines))
    for y, line in enumerate(lines):
        for x, text in enumerate(line):
            table.setItem(y, x, QTableWidgetItem(text))
    if lines:
        table.selectRow(chosen)


def summary(options: StreamOptions) -> str:
    """The stream settings in their button's caption."""
    return f"{'Automatic' if options.resolution == AUTO else f'{options.resolution}p'}, {options.fps} fps"


class MainWindow(PagedWindow):
    FULL_WIDTH = 1880
    controller_test_options: dict = {}           # the tests give the dialog a stand-in for SDL

    def __init__(self, config_dir: Path | None = None, ops: ModuleType = jobs, run: Runner | None = None,
                 confirm: Callable[..., bool] = popups.confirm, ask: Callable[[QDialog], int] = popups.ask):
        super().__init__(INFO, WIKI_URL)
        self.confirm, self.ask = confirm, ask
        self.store = ConsoleStore(config_dir / APP_ID if config_dir else app_data(APP_ID))
        self.history = HistoryStore(self.store.path.parent)
        self.ops = ops
        self.details = RemotePlaySettings(INFO, self)
        self.checker = UpdateChecker(self)
        self.checker.finished.connect(self._finished)
        self.checker.failed.connect(self._checker_failed)
        self._after: Callable[[Outcome], None] | None = None
        self.busy = False
        self.run = run or self._run_threaded
        self.pad = None                             # core's Keys, which lets go of the controllers for a stream
        self.found: list[Console] = []
        self.console_info: dict[str, dict[str, str]] = {}      # per registered console: server_type, network
        self.registered: list[RegisteredConsole] = self.store.load()
        self.account, self.address, self.pin = self.details.get("account_id"), self.details.get("address"), ""
        self.masker = privacy.Masker()
        self.masker.remember(account=self.account, address=self.address)
        for console in self.registered:
            self.masker.remember(address=console.address)
        self.names = {console.nickname for console in self.registered}      # kept out of the app's log
        self.revealed = False
        self.log_lines: list[str] = []
        self.last = ""                              # the newest message, not masked
        self.steam = steam_settings.find_steam()
        self.stream_window: StreamWindow | None = None
        self._stream_stop: threading.Event | None = None
        self.set_pages(Page("Play", self._symbols(search=True), self._play_page(), HINTS[PLAY]),
                       Page("Register", self._symbols(), self._register_page(), HINTS[REGISTER]),
                       Page("Tests", self._symbols(copy=True), self._tests_page(), HINTS[TESTS]))
        self._show_found()
        self._show_registered()
        if not self.registered:
            self.open_page(REGISTER)

    # --- The pages --------------------------------------------------------------------------------------------

    def _symbols(self, search: bool = False, copy: bool = False) -> list[QWidget]:
        found: list[QWidget] = []
        if search:
            self.refresh_symbol = SymbolButton(glyphs.refresh, "Search the network again")
            self.refresh_symbol.clicked.connect(lambda: self.search())
            found.append(self.refresh_symbol)
        if copy:
            self.copy_symbol = SymbolButton(glyphs.save, "Copy the log, with your personal details masked")
            self.copy_symbol.clicked.connect(lambda: self.copy_log())
            found.append(self.copy_symbol)
        return [*found, InfoSymbol(about(APP_NAME, __version__, about_text(self.store.path.parent)))]

    def _play_page(self) -> QWidget:
        self.state_box, self.console_box = ValueBox("State"), ValueBox("Console type")
        self.found_box, self.session_box = ValueBox("On the network"), ValueBox("Last session")
        self.watch_button = make_button("Stream", "", self.watch, "Shows the console's picture and plays its sound "
                                        "until you close the window. The controllers on the board play.")
        self.wake_button = make_button("Wake", "From rest mode", self.wake, "Turns the console on from rest mode")
        self.rest_button = make_button("Rest mode", "Puts it to sleep", self.rest_mode, "Puts the console in rest mode")
        self.options_button = make_button("Stream settings", "", self.edit_options, "Resolution, frame rate, bitrate, "
                                          "the picture's fit, audio delay and low latency for this console's streams")
        self.passcode_button = make_button("Login passcode", NOT_SET, self.set_passcode, "The 4-digit passcode of the "
                                           "PSN account on the console, if it has one")
        self.history_button = make_button("History", "Games and time played", self.show_history,
                                          "The games played through the app and the time played")
        self.steam_button = make_button("Add to Steam", "Asks first", self.add_to_steam, "A Steam entry for this "
                                        "console. It starts the stream full screen, and wakes the console when needed.")
        self.remove_button = make_button("Remove", "Asks first", self.remove, "Forgets this console's keys on the board")
        self.registered_table = Table(("Registered console", "Model", "Address", "Remote Play", "Login passcode"), wide=0)
        self.registered_table.setMinimumHeight(1)
        self.registered_table.itemSelectionChanged.connect(self.show_buttons)
        self.registered_table.activated.connect(lambda _index: self.watch_button.click())
        return rows([self.state_box, self.console_box, self.found_box, self.session_box],
                    [self.watch_button, self.wake_button, self.rest_button, self.options_button],
                    [self.passcode_button, self.history_button, self.steam_button, self.remove_button],
                    rest=self.registered_table)

    def _register_page(self) -> QWidget:
        self.search_button = make_button("Search", "The whole network", self.search,
                                         "Asks every PS4 and PS5 on the network to answer")
        self.address_button = make_button("Search address", "For one console", self.search_address,
                                          "Asks one address, for networks that do not pass broadcasts")
        self.account_button = make_button(NOT_SET, "Account ID", self.open_account_menu)
        self.pin_button = make_button(NOT_SET, "PIN of the console", self.type_pin, "The 8-digit PIN the console shows")
        for button in (self.account_button, self.pin_button):       # their words are the account and the PIN
            presses.named(button, button.caption)
        self.register_button = make_button("Register", "", self.register,
                                           "Registers the board with the console chosen in the list")
        self.found_table = Table(("Console on the network", "Model", "Address", "State", "System", "Registered"), wide=0)
        self.found_table.setMinimumHeight(1)
        self.found_table.itemSelectionChanged.connect(self.show_buttons)
        self.where = Output()
        self.where.setPlainText(WHERE)
        rest = QWidget()
        self.lists = QVBoxLayout(rest)
        self.lists.setContentsMargins(0, 0, 0, 0)
        self.lists.addWidget(self.found_table, 1)
        self.lists.addWidget(self.where)
        return rows([self.search_button, self.address_button, self.account_button, self.pin_button,
                     self.register_button], rest=rest)

    def _tests_page(self) -> QWidget:
        self.test_button = make_button("Test session", "3 seconds", self.test_session,
                                       "Starts a session, keeps it a few seconds and closes it")
        self.stream_button = make_button("Test stream", "5 seconds, no picture", self.test_stream, "Starts a session, "
                                         "tests the network, runs the stream for a few seconds and counts the video "
                                         "and audio that arrive, without showing them")
        self.controller_button = make_button("Controller test", "Buttons, sticks, motors", self.test_controller,
                                             "Every button, stick, trigger and the touchpad live, the motors and the "
                                             "light bar, and whether a Sony controller is genuine or fake")
        self.log = MaskedLog(self.masker)
        return rows([self.test_button, self.stream_button, self.controller_button], rest=self.log)

    def rescale(self, px: Callable[[int], int]) -> None:
        super().rescale(px)
        self.where.setFixedHeight(px(WHERE_H))
        self.lists.setSpacing(px(design.GAP))

    def open_page(self, number: int) -> None:
        super().open_page(number)
        if self.busy:                               # why the buttons are muted
            self.say(self.shown(self.last))

    def tick(self) -> None:
        """No look at the board while a stream needs it."""
        if self.stream_window is None:
            super().tick()
        else:
            self.close_sensors()

    # --- The menu ---------------------------------------------------------------------------------------------

    def fill_menu(self, menu: popups.Menu) -> None:
        menu.add(glyphs.view, "Show personal details", lambda: self.set_revealed(not self.revealed), on=self.revealed)
        on = self.steam_opens()
        if on is not None:
            entry = menu.add(glyphs.play, "Steam opens on the PS button", lambda: self.set_steam_guide(not on), on=on)
            entry.setEnabled(not self.busy)

    def steam_opens(self) -> bool | None:
        """Steam's own setting; None without Steam or without a Steam user."""
        try:
            return steam_settings.guide_focus(steam_settings.user_configs(self.steam)) if self.steam else None
        except OSError:
            return None

    def set_steam_guide(self, on: bool) -> None:
        steam = self.steam
        if self.busy or steam is None:
            return
        if steam_settings.steam_running() and not self.confirm(self, "Close and restart Steam now?", STEAM_CLOSES,
                                                               "Restart Steam"):
            return
        self.start("Changing Steam's PS button setting…", lambda: self.ops.steam_guide_focus(on, steam))

    # --- Personal details -------------------------------------------------------------------------------------

    def shown(self, text: str) -> str:
        return text if self.revealed else self.masker.mask(text)

    def set_revealed(self, revealed: bool) -> None:
        self.revealed = revealed
        self._show_found()
        self._show_registered()
        self._show_log()

    def remember(self, **details: str) -> None:
        """A personal detail to mask from now on; what is shown already is masked again."""
        if self.masker.remember(**details):
            self._show_log()

    def _show_log(self) -> None:
        self.log.set_text("\n".join(self.shown(line) for line in self.log_lines))
        if self.said:
            self.say(self.shown(self.last))

    def copy_log(self) -> None:
        if not self.log_lines:
            self.say("The log is still empty.")
            return
        QGuiApplication.clipboard().setText(self.masker.mask("\n".join(self.log_lines)))
        self.say("The log is copied, with your personal details masked.")

    def _address(self, address: str) -> str:
        return address if self.revealed else privacy.mask_address(address)

    def _account(self) -> str:
        """The account ID for its button: masked, six dots and its end, so that the end always fits."""
        if self.revealed or len(self.account) <= privacy.KEEP:
            return self.shown(self.account)
        return privacy.DOT * 6 + self.account[-privacy.KEEP:]

    # --- Jobs -------------------------------------------------------------------------------------------------

    def _run_threaded(self, job: Callable[[], Outcome], after: Callable[[Outcome], None]) -> bool:
        if not self.checker.start(job):
            return False
        self._after = after
        return True

    def _checker_failed(self, error: BaseException) -> None:
        """checker's job raised (in the app's log): said through _finished's failure path."""
        self._finished(Outcome(False, failure_text(error)))

    def _finished(self, outcome: Outcome) -> None:
        after, self._after = self._after, None
        if after is not None:
            after(outcome)

    def start(self, busy: str, job: Callable[[], Outcome], after: Callable[[Outcome], None] | None = None) -> None:
        held = self.focusWidget()                   # muted while the job runs, so the focus leaves it

        def done(outcome: Outcome) -> None:
            self.busy = False
            self.masker.remember(online_id=getattr(outcome.value, "online_id", ""))     # before a message has them
            self.names.add(getattr(outcome.value, "nickname", ""))
            for line in outcome.log:
                self.write(f"  {line}")
            self.tell(outcome.message, logging.INFO if outcome.ok else logging.ERROR)
            if after is not None:
                after(outcome)
            self.show_buttons()
            if held is not None and held.isVisible() and held.isEnabled():
                held.setFocus()

        self.busy = True
        self.tell(busy)
        self.show_buttons()
        if not self.run(job, done):
            self.busy = False
            self.show_buttons()

    def write(self, text: str, level: int = logging.INFO) -> None:
        """A line in the log alone, and in the app's own log: there without a console's name, and always masked."""
        self.names.update(each.host_name for each in self.found)
        applog.result(self.masker.mask(privacy.without_names(text.strip(), self.names)), level)
        self.log_lines.append(text)
        self.log.appendPlainText(self.shown(text))

    def tell(self, text: str, level: int = logging.INFO) -> None:
        """A message: in the log, and in the line over the keys."""
        self.write(text, level)
        self.last = text
        self.say(self.shown(text))

    # --- The lists and the buttons ----------------------------------------------------------------------------

    def selected_found(self) -> Console | None:
        return self._selected(self.found_table, self.found)

    def selected_registered(self) -> RegisteredConsole | None:
        return self._selected(self.registered_table, self.registered)

    @staticmethod
    def _selected(table: Table, consoles: list):
        chosen = table.selectionModel().selectedRows()
        return consoles[chosen[0].row()] if chosen and chosen[0].row() < len(consoles) else None

    def _registered_for(self, console: Console) -> RegisteredConsole | None:
        for registered in self.registered:
            if (console.host_id and registered.host_id == console.host_id) or registered.address == console.address:
                return registered
        return None

    def _found_for(self, console: RegisteredConsole) -> Console | None:
        """The search's answer from a registered console (by host id, else address)."""
        for found in self.found:
            if (console.host_id and found.host_id == console.host_id) or found.address == console.address:
                return found
        return None

    def _show_found(self, new: bool = False) -> None:
        """The consoles on the network. After a *new* search the first one that is not registered yet is chosen."""
        chosen = max(0, self.found_table.currentRow())
        if new:
            chosen = next((y for y, console in enumerate(self.found) if self._registered_for(console) is None), 0)
        fill(self.found_table, [
            (console.host_name or NONE, console.model, self._address(console.address), STATES[console.state],
             software_version(console.system_version, console.ps5) or console.system_version or NONE,
             "yes" if self._registered_for(console) else "no") for console in self.found], chosen)
        self.found_box.set_value(str(len(self.found)))
        self.show_buttons()

    def _show_registered(self, key: str = "") -> None:
        """The registered consoles, with the one of *key* chosen, else the row that was."""
        row = min(max(0, self.registered_table.currentRow()), max(0, len(self.registered) - 1))
        chosen = next((y for y, console in enumerate(self.registered) if console.key == key), row)
        fill(self.registered_table, [
            (console.nickname or NONE, console.target.console, self._address(console.address),
             rp_version(console.target) or "unknown", "set" if console.login_pin else "none")
            for console in self.registered], chosen)
        self.show_buttons()

    def show_buttons(self) -> None:
        """Every button as the chosen consoles and the running job allow, and the boxes of the chosen console."""
        idle, found, console = not self.busy, self.selected_found(), self.selected_registered()
        for button in (self.refresh_symbol, self.search_button, self.address_button, self.account_button,
                       self.pin_button, self.controller_button):
            button.setEnabled(idle)
        self.register_button.setEnabled(idle and found is not None)
        for button in (self.watch_button, self.wake_button, self.rest_button, self.options_button,
                       self.passcode_button, self.remove_button, self.test_button, self.stream_button):
            button.setEnabled(idle and console is not None)
        self.steam_button.setEnabled(idle and console is not None and self.steam is not None)
        show_button(self.watch_button, "Stream", self.shown(console.nickname or console.address) if console else
                    "No console yet")
        show_button(self.options_button, "Stream settings", summary(console.options if console else StreamOptions()))
        show_button(self.passcode_button, "Login passcode", "Set" if console and console.login_pin else NOT_SET)
        show_button(self.steam_button, "Update in Steam" if console and self._in_steam(console) else "Add to Steam",
                    "Asks first" if self.steam is not None else "Steam is not installed")
        show_button(self.account_button, self._account() or NOT_SET, "Account ID")
        self.account_button.setToolTip(self.shown(self.account) or "Your PSN account ID. The app can find it for you.")
        show_button(self.pin_button, f"{self.pin[:4]} {self.pin[4:]}" if self.pin else NOT_SET, "PIN of the console")
        show_button(self.register_button, "Register",
                    self.shown(found.host_name or found.address) if found else "Choose a console")
        self._show_console(console)

    def _show_console(self, console: RegisteredConsole | None) -> None:
        """The boxes of the chosen registered console: its state, and its model (exact once a session said it, PS4
        Pro) and system software; the tooltip what the last search and session told about it."""
        if console is None:
            self.state_box.set_value(NONE)
            self.console_box.set_value(NONE, "Register the board with a console first.")
            return
        info = self.console_info.get(console.key, {})
        found = self._found_for(console)
        self.state_box.set_value(STATES[found.state] if found else NONE, "" if found else "Search to see it.")
        model = info.get("server_type") or console.target.console
        version = software_version(found.system_version, console.ps5) if found else ""
        lines = [f"{console.nickname or 'Console'}: {model}"]
        if found is None:
            lines.append("System software, state and what runs: Search to see them.")
        else:
            if version:
                lines.append(f"System software: {version}")
            else:
                lines.append(f"System software: not reported (the console says {found.system_version or 'nothing'})")
            lines.append("State: " + STATES[found.state])
            if found.state == "ready":
                running = (f"{found.running_app} ({found.running_title_id})" if found.running_app else
                           found.running_title_id or "nothing (the home screen)")
                lines.append(f"Running: {running}")
        lines.append(f"Remote Play: {rp_version(console.target) or 'unknown'}")
        if info.get("network"):
            lines.append(f"Last network test: {info['network']}")
        self.console_box.set_value(f"{model} · {version}" if version else model, self.shown("\n".join(lines)))

    # --- Searching and registering ----------------------------------------------------------------------------

    def search(self) -> None:
        self.start("Searching…", lambda: self.ops.find(), self._found)

    def _type(self, title: str, text: str, note: str, **options) -> str | None:
        dialog = LineDialog(title, text, note, self, **options)
        return dialog.line.text().strip() if self.ask(dialog) == QDialog.DialogCode.Accepted else None

    def _type_detail(self, title: str, value: str, masked: str, note: str) -> str | None:
        """A personal detail. While it is masked the line is empty, and stands for the *value* there is."""
        hidden = bool(value) and not self.revealed
        typed = self._type(title, "" if hidden else value, f"{note} Leave it empty for {masked}." if hidden else note)
        return value if hidden and typed == "" else typed

    def search_address(self) -> None:
        address = self._type_detail("Search address", self.address, privacy.mask_address(self.address),
                                    "The console's address, such as 192.168.1.20.")
        if address is None:
            return
        if not address:
            self.say("Enter the console's address first.")
            return
        self.address = address
        self.details.set("address", address)
        self.remember(address=address)
        self.start(f"Asking {address}…", lambda: self.ops.find(address), self._found)

    def _found(self, outcome: Outcome) -> None:
        if not outcome.ok:
            return
        self.found = list(outcome.value)
        for console in self.found:
            self.remember(address=console.address)
        changed = False
        for console in self.found:                      # a registered console that got another address (DHCP)
            registered = self._registered_for(console)
            if registered is not None and registered.address != console.address:
                self.registered = self.store.put(replace(registered, address=console.address))
                changed = True
        if changed:
            chosen = self.selected_registered()
            self._show_registered(chosen.key if chosen else "")
        self._show_found(new=True)

    def open_account_menu(self) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        menu.add(None, "Find my account ID…", self.find_account_id)
        menu.add(None, "Type it in…", self.type_account_id)
        menu.open_under(self.account_button)
        return menu

    def ask_redirect(self) -> str | None:
        """The address the PlayStation sign-in ended on, or None when canceled."""
        dialog = AccountDialog(self)
        if self.ask(dialog) != QDialog.DialogCode.Accepted:
            return None
        return dialog.redirect_edit.text()

    def find_account_id(self) -> None:
        redirect = self.ask_redirect()
        if redirect is None:
            return
        self.start("Asking PSN for the account ID…", lambda: self.ops.psn_account(redirect), self._account_done)

    def _account_done(self, outcome: Outcome) -> None:
        if outcome.ok:
            self.remember(account=outcome.value.code, online_id=outcome.value.online_id)
            self.remember(account=str(outcome.value.number))
            self.set_account(outcome.value.code)

    def set_account(self, account: str) -> None:
        self.account = account
        self.details.set("account_id", account)
        self.remember(account=account)
        self.show_buttons()

    def type_account_id(self) -> None:
        account = self._type_detail("Account ID", self.account, self._account(),
                                    "Your PSN account ID is a number, or the 12-character code that ends with =.")
        if account is None or account == self.account:
            return
        try:
            parse_account_id(account)
        except ValueError as error:
            self.say(str(error))
            return
        self.set_account(account)

    def type_pin(self) -> None:
        text = self._type("PIN of the console", self.pin, "The 8 digits the console shows for a few minutes.", longest=9)
        if text is None:
            return
        try:
            self.pin = f"{parse_pin(text):08d}"
        except ValueError as error:
            self.say(str(error))
            return
        self.show_buttons()

    def register(self) -> None:
        console = self.selected_found()
        if console is None:
            return
        try:
            account_id = parse_account_id(self.account)
            pin = parse_pin(self.pin)
        except ValueError as error:
            self.say(str(error))
            return
        self.start(f"Registering with {console.host_name or console.address}…",
                   lambda: self.ops.register(console, account_id, pin), self._registered_done)

    def _registered_done(self, outcome: Outcome) -> None:
        if outcome.ok:
            self.pin = ""
            self.registered = self.store.put(outcome.value)
            applog.change("A console is registered")
            self._show_registered(outcome.value.key)
            self._show_found()

    # --- The chosen console -----------------------------------------------------------------------------------

    def wake(self) -> None:
        console = self.selected_registered()
        if console is not None:
            self.start(f"Waking {console.nickname or console.address}…", lambda: self.ops.wake(console))

    def rest_mode(self) -> None:
        console = self.selected_registered()
        if console is not None:
            self.start(f"Putting {console.nickname or console.address} in rest mode…",
                       lambda: self.ops.rest_mode(console),
                       lambda outcome: self._session_done(outcome, console))

    def test_session(self) -> None:
        console = self.selected_registered()
        if console is not None:
            self.start(f"Starting a session with {console.nickname or console.address}…",
                       lambda: self.ops.test_session(console),
                       lambda outcome: self._session_done(outcome, console))

    def test_stream(self) -> None:
        console = self.selected_registered()
        if console is not None:
            self.start(f"Starting a stream with {console.nickname or console.address}…",
                       lambda: self.ops.test_stream(console),
                       lambda outcome: self._session_done(outcome, console))

    def _session_done(self, outcome: Outcome, console: RegisteredConsole) -> None:
        self.session_box.set_value("OK" if outcome.ok else "Failed", self.shown(outcome.message))
        for name in ("server_type", "network"):
            value = getattr(outcome.value, name, "")
            if value:
                self.console_info.setdefault(console.key, {})[name] = value

    def watch(self) -> None:
        console = self.selected_registered()
        if console is None:
            return
        name = self.shown(console.nickname or console.address)
        stop = threading.Event()
        window = StreamWindow(f"{name} · {APP_NAME}", stop.set, self, console.options)
        if self.steam_opens():
            self.write("Steam comes to the front when you press PS. Turn off \"Steam opens on the PS button\" in the "
                       "settings so the PS button only goes to the console.")
        self.stream_window, self._stream_stop = window, stop
        window.destroyed.connect(self._stream_window_gone)
        window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        window.show()
        window.bring_forward()
        self.lend_controllers(True)

        def done(outcome: Outcome) -> None:
            self._session_done(outcome, console)
            if self.stream_window is not None:                 # still open: the stream ended on its own
                self.stream_window.status.setText(outcome.message)
            self._stream_stop = None
            self.lend_controllers(False)

        self.start(f"Streaming from {name}…",
                   lambda: self.ops.watch_stream(console, window.deliver, window.wanted, stop, window.play,
                                                 figures=window.figures, stats_dir=stream_stats.folder(),
                                                 played=self.history), done)

    def _stream_window_gone(self) -> None:
        self.stream_window = None

    def lend_controllers(self, on: bool) -> None:
        """The controllers belong to a stream and to the controller test, which read them with SDL3: until those end,
        they work no window here."""
        if self.pad is not None:
            (self.pad.stop if on else self.pad.start)()

    def test_controller(self) -> None:
        """The controller test, modal: no stream or other job starts while it reads the controllers."""
        self.lend_controllers(True)
        applog.action("Controller test")
        try:
            self.ask(ControllerTest(self, **self.controller_test_options))
        finally:
            self.lend_controllers(False)

    def show_history(self) -> None:
        self.ask(HistoryDialog(self.history, self, self.confirm))

    def edit_options(self) -> None:
        console = self.selected_registered()
        if console is None:
            return
        name = self.shown(console.nickname or console.address)
        dialog = StreamOptionsDialog(console, name, self)
        if self.ask(dialog) != QDialog.DialogCode.Accepted:
            return
        options = dialog.options()
        self.registered = self.store.put(replace(console, options=options))
        self._show_registered(console.key)
        self.tell(f"Stream settings for {name}: {options.describe(console.ps5)}.")

    def set_passcode(self) -> None:
        console = self.selected_registered()
        if console is None:
            return
        text = self._type("Login passcode", "", "The 4-digit login passcode of the PSN account on the console. Leave it "
                          "empty when it has none.", secret=True, longest=4)
        if text is None:
            return
        try:
            passcode = parse_login_pin(text)
        except ValueError as error:
            self.say(str(error))
            return
        self.registered = self.store.put(replace(console, login_pin=passcode))
        self._show_registered(console.key)
        self.tell(f"Login passcode {'saved' if passcode else 'removed'} for {console.nickname or console.address}.")

    def remove(self) -> None:
        console = self.selected_registered()
        if console is None:
            return
        name = console.nickname or console.address
        if not self.confirm(self, f"Remove {self.shown(name)}?", "The board forgets its keys. It has to be registered "
                            "again to use it.", "Remove"):
            return
        self.registered = self.store.remove(console.key)
        self._show_registered()
        self._show_found()
        applog.change("A registered console is removed")
        self.tell(f"Removed {name}.")
        self._remove_from_steam(console)

    # --- The Steam entry --------------------------------------------------------------------------------------

    def add_to_steam(self) -> None:
        console, steam = self.selected_registered(), self.steam
        if console is None or steam is None:
            return
        name = self.shown(console.nickname or console.address)
        facts = "Steam's library gets an entry that streams this console full screen, and wakes it when needed."
        if steam_settings.steam_running():
            facts += f" {STEAM_CLOSES}"
        there = self._in_steam(console)
        if self.confirm(self, f"Update {name} in Steam?" if there else f"Add {name} to Steam?", facts,
                        "Update" if there else "Add"):
            self.start("Adding the Steam entry…", lambda: self.ops.steam_entry(console, steam, LOGO_PATH))

    def _in_steam(self, console: RegisteredConsole) -> bool:
        """Whether the console has a Steam entry, for any Steam user; not when Steam's files cannot be read."""
        try:
            return self.steam is not None and console.key in steam_shortcuts.in_steam(self.steam)
        except (OSError, ValueError):
            return False

    def _remove_from_steam(self, console: RegisteredConsole) -> None:
        """After Remove: the console's Steam entry, which would start a console no longer registered, goes too
        when the user agrees (Steam closes for it)."""
        steam = self.steam
        if steam is None or not self._in_steam(console):
            return
        facts = f"\"{steam_shortcuts.shortcut_name(console)}\" is still in Steam."
        if steam_settings.steam_running():
            facts += f" {STEAM_CLOSES}"
        if self.confirm(self, "Remove it from Steam too?", facts, "Remove", "Keep it"):
            self.start("Removing the Steam entry…",
                       lambda: self.ops.steam_entry(console, steam, LOGO_PATH, remove=True))

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        if self._stream_stop is not None:
            self._stream_stop.set()
        if self.stream_window is not None:
            self.stream_window.close()
        self.checker.stop()
        self.details.sync()
        super().closeEvent(event)
