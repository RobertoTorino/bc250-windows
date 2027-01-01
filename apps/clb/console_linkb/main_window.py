# SPDX-License-Identifier: GPL-3.0-or-later
"""The main window, in core's full-screen template, on three pages:

  Consoles  the account's XBOX consoles: stream one, or wake it.
  Cloud     the games of XBOX Cloud Gaming the account may play.
  Account   the Microsoft account: signing in with a code, signing out, and the log.

Every call to Microsoft runs off the GUI thread. The stream opens in a window of its own, and the controllers belong
to it until it closes."""

from __future__ import annotations

import logging
from collections.abc import Callable

from PyQt6.QtCore import QLocale
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QDialog, QTableWidgetItem, QWidget

from bc250_core import SUITE_MANUAL_URL, applog
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import Output, Page, PagedWindow, StateButton, Table, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import open_path
from bc250_core.updates import UpdateChecker, failure_text
from bc250_core.widgets import about

from . import APP_NAME, INFO, __version__, auth, privacy, xbox
from .auth import Account, AuthError, DeviceCode, SignedOut
from .dialogs import LineDialog
from .net import HttpError
from .stream import Stream
from .stream_window import StreamWindow

CONSOLES, CLOUD, ACCOUNT = range(3)         # the pages
MANUAL_URL = f"{SUITE_MANUAL_URL}apps/clb/"
OFFERINGS = {auth.CLOUD: "Game Pass", auth.CLOUD_FREE: "Free to play"}
NONE = "—"
LEAVE = "Hold View and Menu for 2 seconds to leave it."
HINTS = (f"A on a console starts its stream. {LEAVE}",
         f"A on a game starts it. {LEAVE}",
         "Your Microsoft account, for your own XBOX and for XBOX Cloud Gaming.")
SIGN_IN_FIRST = "Sign in on the Account page first."
ONLY_FREE = "Without Game Pass Ultimate, the list has only the free-to-play games."
HOW_TO_SIGN_IN = ("Sign in gives you a code. Enter it on Microsoft's page, on a phone or any computer.\n"
                  "You sign in on Microsoft's own page. The app never sees your password.")
WAITING = "Waiting for you to enter the code on Microsoft's page…"
ABOUT = ("Stream your own XBOX to the BC-250 (Remote Play), or play a game from XBOX Cloud Gaming. Sign in with your "
         "Microsoft account. The app never sees your password.<br><br>"
         "<b>To leave a stream</b>, hold View and Menu on the controller for 2 seconds, or press Ctrl+Q.<br><br>"
         f"<a href='{MANUAL_URL}'>{APP_NAME} in the wiki</a><br><br>License: GPL-3.0-or-later.")


def locale_name() -> str:
    """The system's language for the games, as the service wants it (en-US)."""
    name = QLocale.system().name().replace("_", "-")
    return name if "-" in name else "en-US"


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


def show_box(box: ValueBox, caption: str, value: str) -> None:
    """The boxes of the Account page show the code while one is waited for."""
    if box.caption != caption:
        box.caption = caption
        box.setAccessibleName(caption)
        box.update()
    box.set_value(value)


def fill(table: Table, lines: list[tuple[str, ...]], chosen: int) -> None:
    table.setRowCount(len(lines))
    for y, line in enumerate(lines):
        for x, text in enumerate(line):
            table.setItem(y, x, QTableWidgetItem(text))
    if lines:
        table.selectRow(chosen)


def chosen_row(table: Table) -> int:
    chosen = table.selectionModel().selectedRows()
    return chosen[0].row() if chosen else -1


def chosen_name(table: Table) -> str:
    row = chosen_row(table)
    return table.item(row, 0).text() if row >= 0 else ""


class MainWindow(PagedWindow):
    FULL_WIDTH = 1400

    def __init__(self, account: Account | None = None, stream_window: Callable[[Stream, str], QWidget] = StreamWindow,
                 confirm: Callable[..., bool] = popups.confirm, ask: Callable[[QDialog], int] = popups.ask):
        """*account*: the Microsoft account (tests give one with recorded answers); *stream_window*: makes the
        stream's window; *confirm* and *ask*: the questions."""
        super().__init__(INFO, MANUAL_URL)
        self.account = account or Account()
        self.make_stream_window = stream_window
        self.confirm, self.ask = confirm, ask
        self.worker = UpdateChecker(self)               # one call to Microsoft at a time, off the GUI thread
        self.worker.finished.connect(self._job_done)
        self.worker.failed.connect(self._worker_failed)
        self.sign_in_worker = UpdateChecker(self)       # waiting for the code to be entered: up to 15 minutes
        self.sign_in_worker.finished.connect(self._signed_in)
        self.sign_in_worker.failed.connect(self._sign_in_worker_failed)
        self.pad = None                                 # core's Keys, which lets go of the controllers for a stream
        self.code: DeviceCode | None = None
        self.cancel_sign_in = False
        self.gamertag = ""
        self.names: set[str] = set()                    # the consoles' names, kept out of the app's log
        self.consoles: list[xbox.Console] = []
        self.titles: list[xbox.CloudTitle] = []
        self.words = ""                                 # what Find a game looks for
        self.cloud_note = ""                            # why there are no cloud games, when there are none
        self.stream_view: QWidget | None = None
        self.last = ""                                  # the newest message
        self.held: QWidget | None = None                # what had the focus when the job began
        self.refresh_symbols: list[SymbolButton] = []
        self.set_pages(Page("Consoles", self._symbols(), self._consoles_page(), HINTS[CONSOLES]),
                       Page("Cloud", self._symbols(), self._cloud_page(), HINTS[CLOUD]),
                       Page("Account", self._symbols(), self._account_page(), HINTS[ACCOUNT]))
        self._show_state()
        if self.account.signed_in:
            self.refresh()
        else:
            self.output.setPlainText(HOW_TO_SIGN_IN)
            self.open_page(ACCOUNT)

    # --- The pages --------------------------------------------------------------------------------------------

    def _symbols(self) -> list[QWidget]:
        symbol = SymbolButton(glyphs.refresh, "Ask XBOX Live again for the consoles and the cloud games")
        symbol.clicked.connect(lambda: self.refresh())
        self.refresh_symbols.append(symbol)
        return [symbol, InfoSymbol(about(APP_NAME, __version__, ABOUT))]

    def _consoles_page(self) -> QWidget:
        self.stream_console_button = make_button("Stream", "", self.on_stream_console,
                                                 "Stream the console to the board")
        self.wake_button = make_button("Wake", "From sleep", self.on_wake, "Wake the console from sleep. Its power "
                                       "mode must be Sleep, and remote features must be on")
        self.console_table = Table(("Console", "Model", "Power", "Remote play"), wide=0)
        self.console_table.setMinimumHeight(1)
        self.console_table.itemSelectionChanged.connect(self._update_buttons)
        self.console_table.activated.connect(lambda _index: self.stream_console_button.click())
        return rows([self.stream_console_button, self.wake_button], rest=self.console_table)

    def _cloud_page(self) -> QWidget:
        self.stream_title_button = make_button("Stream", "", self.on_stream_title,
                                               "Play the game from XBOX Cloud Gaming")
        self.find_button = make_button("Find a game", "", self.find_game, "Show only the games with these words in "
                                       "their name")
        self.title_table = Table(("Game",), wide=0)
        self.title_table.setMinimumHeight(1)
        self.title_table.itemSelectionChanged.connect(self._update_buttons)
        self.title_table.activated.connect(lambda _index: self.stream_title_button.click())
        return rows([self.stream_title_button, self.find_button], rest=self.title_table)

    def _account_page(self) -> QWidget:
        self.account_box, self.consoles_box = ValueBox("Account"), ValueBox("Consoles")
        self.cloud_box = ValueBox("Cloud")
        self.sign_in_button = make_button("Sign in", "With a code", self.on_sign_in, "Sign in with your Microsoft "
                                          "account. You get a code to enter on microsoft.com/link")
        self.sign_out_button = make_button("Sign out", "Asks first", self.on_sign_out,
                                           "Forget the account on this board")
        self.open_button = make_button("Open the page", "In the browser here", self.open_code_page,
                                       "Open Microsoft's page in the browser of this board")
        self.output = Output("Messages appear here.")
        self.output.setLineWrapMode(Output.LineWrapMode.WidgetWidth)    # no focus, so nothing scrolls it sideways
        return rows([self.account_box, self.consoles_box, self.cloud_box],
                    [self.sign_in_button, self.sign_out_button, self.open_button], rest=self.output)

    def open_page(self, number: int) -> None:
        super().open_page(number)
        self._show_hint()
        if self.code is not None:
            self.say("" if number == ACCOUNT else WAITING)
        elif self.worker.running:                       # why the buttons are muted
            self.say(self.last)

    def first(self) -> QWidget:
        """Without an account, signing in is all there is to do."""
        return self.sign_in_button if self.page == ACCOUNT and self.sign_in_button.isEnabled() else super().first()

    def _show_hint(self) -> None:
        """The line over the keys while there is no message."""
        hint = HINTS[self.page]
        if self.page == ACCOUNT and self.code is not None:
            hint = f"The code is valid for {self.code.expires_in // 60} minutes. This window goes on by itself."
        elif self.page != ACCOUNT and not self.account.signed_in:
            hint = SIGN_IN_FIRST
        elif self.page == CLOUD and not self.titles and self.cloud_note:
            hint = self.cloud_note
        elif self.page == CLOUD and self.titles and self.account.cloud_offering == auth.CLOUD_FREE:
            hint = ONLY_FREE
        if hint != self.hint:
            self.hint = hint
            self.show_message()

    def tick(self) -> None:
        """No look at the board while a stream needs it."""
        if self.stream_view is None:
            super().tick()
        else:
            self.close_sensors()

    def log(self, text: str, level: int = logging.INFO) -> None:
        """A line in the window's log, and in the app's own log: there without a console's name."""
        masked = privacy.mask(text, [self.gamertag], [c.id for c in self.consoles])
        self.names.update(c.name for c in self.consoles)
        applog.result(privacy.without_names(masked, self.names), level)
        self.output.appendPlainText(masked)

    def tell(self, text: str, level: int = logging.INFO) -> None:
        """A message: in the log, and in the line over the keys."""
        self.last = text
        self.log(text, level)
        self.say(text)

    # --- State ------------------------------------------------------------------------------------------------

    def _show_state(self) -> None:
        signed = self.account.signed_in
        if self.code is not None:
            show_box(self.account_box, "Your code", self.code.user_code)
            show_box(self.consoles_box, "Enter it on this page",
                     self.code.verification_uri.removeprefix("https://").removeprefix("www."))
        else:
            show_box(self.account_box, "Account", self.gamertag or ("Signed in" if signed else NONE))
            show_box(self.consoles_box, "Consoles", str(len(self.consoles)) if signed else NONE)
        self.cloud_box.set_value(OFFERINGS.get(self.account.cloud_offering, NONE))
        self.cloud_box.setVisible(self.code is None)
        self.open_button.setVisible(self.code is not None)
        self._fill_consoles()
        self._fill_titles()
        self._update_buttons()
        self._show_hint()

    def _fill_consoles(self) -> None:
        name, names = chosen_name(self.console_table), [c.name for c in self.consoles]
        fill(self.console_table, [(c.name, c.type_name, c.power_name, "On" if c.streaming_enabled else "Off")
                                  for c in self.consoles], names.index(name) if name in names else 0)

    def shown_titles(self) -> list[xbox.CloudTitle]:
        words = self.words.lower().split()
        return [t for t in self.titles if all(w in t.name.lower() for w in words)]

    def _fill_titles(self) -> None:
        name, names = chosen_name(self.title_table), [t.name for t in self.shown_titles()]
        fill(self.title_table, [(text,) for text in names], names.index(name) if name in names else 0)

    def chosen_console(self) -> xbox.Console | None:
        row = chosen_row(self.console_table)
        return self.consoles[row] if 0 <= row < len(self.consoles) else None

    def chosen_title(self) -> xbox.CloudTitle | None:
        row, titles = chosen_row(self.title_table), self.shown_titles()
        return titles[row] if 0 <= row < len(titles) else None

    def _update_buttons(self) -> None:
        idle = not self.worker.running and self.code is None
        signed = self.account.signed_in
        free = self.stream_view is None
        console, title = self.chosen_console(), self.chosen_title()
        for symbol in self.refresh_symbols:
            symbol.setEnabled(idle and signed)
        self.sign_in_button.setEnabled(self.code is not None or (idle and not signed))
        self.sign_out_button.setEnabled(idle and signed and free)
        self.wake_button.setEnabled(idle and signed and console is not None and console.can_wake)
        self.stream_console_button.setEnabled(idle and signed and free and console is not None)
        self.stream_title_button.setEnabled(idle and signed and free and title is not None)
        self.find_button.setEnabled(signed and bool(self.titles))
        if self.code is not None:
            show_button(self.sign_in_button, "Cancel", "Stops waiting")
        else:
            show_button(self.sign_in_button, "Sign in", "With a code")
        first = "" if signed else "Sign in first"
        show_button(self.stream_console_button, "Stream", first or (console.name if console else "No console"))
        show_button(self.stream_title_button, "Stream", first or (title.name if title else "No game"))
        show_button(self.find_button, "Find a game", self.words or "All games")

    # --- Jobs -------------------------------------------------------------------------------------------------

    def _start(self, text: str, job: Callable[[], object]) -> None:
        held = self.focusWidget()                       # muted while the job runs, so the focus leaves it
        if self.worker.start(job):
            self.held = held
            self.tell(text)
            self._update_buttons()

    def _focus_again(self) -> None:
        """The focus back where it was before the job; when that can do nothing anymore, on the page's first symbol."""
        held, self.held = self.held, None
        if held is not None and held.isVisible():
            (held if held.isEnabled() else self.first()).setFocus()

    def _worker_failed(self, error: BaseException) -> None:
        """worker's job raised (in the app's log): said through _job_done's failure path."""
        self._job_done(("", False, failure_text(error)))

    def _job_done(self, result) -> None:
        kind, ok, payload = result
        if kind == "code" and ok:
            self._wait_for_code(payload)
            return
        if kind == "refresh" and ok:
            self.gamertag, self.consoles, self.titles, self.cloud_note, notes = payload
            self.tell(f"{len(self.consoles)} console(s) and {len(self.titles)} cloud game(s) on the account.")
            for note in notes:
                self.log(note)
        else:
            self.tell(payload, logging.INFO if ok else logging.ERROR)
        if not self.account.signed_in:
            self.gamertag, self.consoles, self.titles = "", [], []
        self._show_state()
        self._focus_again()

    def refresh(self) -> None:
        if not self.account.signed_in:
            return
        account = self.account

        def job():
            notes = []
            try:
                web = account.web_token()
                consoles = xbox.consoles(account.client, web)
            except SignedOut as error:
                return "refresh", False, f"{error}"
            except (AuthError, HttpError) as error:
                return "refresh", False, f"The app could not read the account: {error}"
            titles, cloud_note = [], ""
            try:
                cloud = account.cloud_token()
                titles = xbox.cloud_titles(account.client, cloud)
                try:
                    xbox.name_titles(account.client, cloud, titles, locale_name())
                except HttpError as error:
                    notes.append(f"The app could not read the games' names ({error}). It shows their IDs instead.")
                titles.sort(key=lambda t: t.name.lower())
            except (AuthError, HttpError) as error:
                cloud_note = f"No cloud games: {error}"
            return "refresh", True, (web.gamertag, consoles, [t for t in titles if t.entitled], cloud_note, notes)
        self._start("Asking XBOX Live for the consoles and the cloud games…", job)

    def on_sign_in(self) -> None:
        if self.code is not None:
            self.cancel_sign_in = True
            self.tell("Canceling the sign-in…")
            return
        account = self.account

        def job():
            try:
                return "code", True, auth.start_sign_in(account.client)
            except (AuthError, HttpError) as error:
                return "code", False, f"Signing in could not start: {error}"
        self._start("Asking Microsoft for a sign-in code…", job)

    def _wait_for_code(self, code: DeviceCode) -> None:
        self.code = code
        self.cancel_sign_in = False
        account = self.account

        def wait():
            try:
                return True, auth.wait_for_sign_in(account.client, code, lambda: self.cancel_sign_in)
            except (AuthError, HttpError) as error:
                return False, f"{error}"
        self.sign_in_worker.start(wait)
        self.tell(WAITING)
        self._show_state()
        if self.page == ACCOUNT:
            self.say("")                                # the hint says how long the code is valid
            if self.isVisible():
                self.open_button.setFocus()

    def open_code_page(self) -> None:
        if self.code is not None:
            open_path(self.code.verification_uri)

    def _sign_in_worker_failed(self, error: BaseException) -> None:
        """sign_in_worker's job raised (in the app's log): said through _signed_in's failure path."""
        self._signed_in((False, failure_text(error)))

    def _signed_in(self, result) -> None:
        ok, payload = result
        self.code = None
        if self.isVisible() and self.page == ACCOUNT:
            self.sign_in_button.setFocus()              # Open the page goes away
        if ok:
            self.account.signed_in_with(payload)
            self.tell("Signed in.")
            self._show_state()
            self.refresh()
        else:
            self.tell(f"Not signed in: {payload}", logging.INFO if self.cancel_sign_in else logging.ERROR)
            self._show_state()

    def on_sign_out(self) -> None:
        if not self.confirm(self, "Sign out?", "The app forgets the account on this board. Sign in again with a "
                            "new code to use it.", "Sign out"):
            return
        self.account.sign_out()
        self.gamertag, self.consoles, self.titles, self.words, self.cloud_note = "", [], [], "", ""
        self.tell("Signed out. The account is forgotten on this board.")
        self._show_state()
        if self.isVisible():
            self.sign_in_button.setFocus()

    def find_game(self) -> None:
        dialog = LineDialog("Find a game", self.words, "Part of the name. Leave it empty to see all games.", self)
        if self.ask(dialog) != QDialog.DialogCode.Accepted:
            return
        self.words = dialog.line.text().strip()
        self._fill_titles()
        self._update_buttons()
        self.say("" if self.shown_titles() else f"No game has \"{self.words}\" in its name.")

    def on_wake(self) -> None:
        console = self.chosen_console()
        if console is None:
            return
        account = self.account

        def job():
            try:
                xbox.wake(account.client, account.web_token(), console.id)
            except (AuthError, HttpError) as error:
                return "wake", False, f"The app could not wake {console.name}: {error}"
            return "wake", True, (f"{console.name} is waking up. Give it a few seconds, then refresh or press Stream.")
        self._start(f"Waking {console.name}…", job)

    # --- Streams ----------------------------------------------------------------------------------------------

    def on_stream_console(self) -> None:
        console = self.chosen_console()
        if console is None or self.stream_view is not None:
            return
        if not console.streaming_enabled:
            self.tell(f"Remote play is off on {console.name}. Turn it on in the XBOX's Settings, Devices & "
                     "connections, Remote features.", logging.WARNING)
            return
        self.open_stream("home", console.id, console.name)

    def on_stream_title(self) -> None:
        title = self.chosen_title()
        if title is None or self.stream_view is not None:
            return
        self.open_stream("cloud", title.title_id, title.name)

    def open_stream(self, kind: str, target: str, name: str) -> None:
        stream = Stream(self.account, kind, target, locale_name(), parent=self)
        stream.log.connect(self.log)
        stream.ended.connect(lambda reason: self._stream_ended(name, reason))
        self.lend_controllers(True)
        view = self.make_stream_window(stream, name)
        view.destroyed.connect(lambda _obj=None: self._stream_closed())
        self.stream_view = view
        view.showFullScreen()
        stream.start()
        self.tell(f"Streaming {name}.")
        self._show_state()

    def _stream_ended(self, name: str, reason: str) -> None:
        if reason:
            self.tell(f"The stream of {name} ended: {reason}", logging.WARNING)
        else:
            self.tell(f"The stream of {name} ended.")

    def _stream_closed(self) -> None:
        self.stream_view = None
        if self.closed:
            return
        self.lend_controllers(False)
        self._show_state()

    def lend_controllers(self, on: bool) -> None:
        """The controllers belong to a stream until its window is gone: until then they work no window here."""
        if self.pad is None:
            return
        if on:
            self.pad.stop()
        elif self.pad.start():
            self.pad.active_since = self.pad.clock()    # View and Menu, still held to leave the stream, do nothing here

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        self.closed = True
        if self.stream_view is not None:
            self.stream_view.close()
        self.cancel_sign_in = True
        self.worker.stop()
        self.sign_in_worker.stop(10000)
        super().closeEvent(event)
