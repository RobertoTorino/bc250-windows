# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations


import sys
import time

import pytest
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QDialog

from bc250_core import presses
from bc250_core.full import popups

from consoles_link import APP_NAME, jobs, psn, steam_settings
from consoles_link.consoles import ConsoleStore, RegisteredConsole
from consoles_link.discovery import Console
from consoles_link.jobs import Outcome
from consoles_link.dialogs import AccountDialog, LineDialog
from consoles_link.main_window import PLAY, REGISTER, TESTS, MainWindow, summary
from consoles_link.psn import Account
from consoles_link.session import SessionInfo
from consoles_link.stream_options import StreamOptions
from consoles_link.target import Target
from consoles_link.video import Picture
from fake_console import AMBASSADOR, MAC, REGIST_KEY, RP_KEY, RegistConsole, SessionConsole

PS5 = Console("192.168.1.20", True, "ready", host_name="Living room PS5", host_id="AABBCCDDEEFF", host_type="PS5",
              system_version="08050001")
PS4 = Console("192.168.1.21", False, "standby", host_name="PS4-Pro", host_id="001122334455", host_type="PS4",
              system_version="11008001")


def _registered(console: Console = PS5, **changes) -> RegisteredConsole:
    data = dict(host_id=console.host_id, nickname=console.host_name, address=console.address, target=console.target,
                regist_key=REGIST_KEY, rp_key=RP_KEY, mac=MAC)
    return RegisteredConsole(**{**data, **changes})


class FakeOps:
    """jobs.py as the window calls it; records the calls."""

    def __init__(self, found=(PS5, PS4)):
        self.found, self.calls = list(found), []

    def steam_entry(self, console, steam, logo, remove=False):
        self.calls.append(("steam_entry", console.address) + (("remove",) if remove else ()))
        return Outcome(True, "In Steam.")

    def steam_guide_focus(self, on, steam):
        self.calls.append(("steam_guide_focus", on))
        return jobs.steam_guide_focus(on, steam, run=lambda c: None, running=lambda: False)

    def find(self, address=None):
        self.calls.append(("find", address))
        consoles = [c for c in self.found if address in (None, c.address)]
        return Outcome(True, f"{len(consoles)} found.", consoles)

    def register(self, console, account_id, pin):
        self.calls.append(("register", console.address, account_id, pin))
        return Outcome(True, "Registered.", _registered(console))

    def psn_account(self, redirect):
        self.calls.append(("psn_account", redirect))
        if "code=" not in redirect:
            return Outcome(False, "That address has no code in it.")
        return Outcome(True, "Account ID found.", Account(bytes(range(1, 9)), "player"))

    def wake(self, console):
        self.calls.append(("wake", console.address))
        return Outcome(True, "Wake-up sent.")

    def test_session(self, console):
        self.calls.append(("test_session", console.address))
        return Outcome(True, "Session started and closed.", SessionInfo(console.target, "PS5", "abc"), ["Session ID."])

    def test_stream(self, console):
        self.calls.append(("test_stream", console.address))
        return Outcome(True, "Stream ran.", SessionInfo(console.target, "PS5", "abc"), ["STREAMINFO received."])

    def watch_stream(self, console, deliver, wanted, stop, play=None, figures=None, stats_dir=None, played=None):
        """Delivers one picture, then ends as when the console stops the stream (stop not set)."""
        self.calls.append(("watch_stream", console.address, stop.is_set()))
        if wanted():
            deliver(Picture("nv12", 4, 2, bytes(12)))
        return Outcome(False, "The console ended the stream.", SessionInfo(console.target, "PS5", "abc"), [])

    def rest_mode(self, console):
        self.calls.append(("rest_mode", console.address))
        return Outcome(False, "No session.", SessionInfo(console.target), [])


def _now(job, after):
    after(job())
    return True


class Answers:
    """What the user answers: confirm() with *yes*, and every dialog with the next of *lines* typed in it (None is
    Cancel). The questions are kept."""

    def __init__(self, yes=True, *lines):
        self.yes, self.lines, self.asked, self.dialogs = yes, list(lines), [], []

    def confirm(self, window, question, facts, yes, no="Cancel"):
        self.asked.append(f"{question} {facts}")
        return self.yes(self.asked) if callable(self.yes) else self.yes

    def ask(self, dialog):
        self.dialogs.append(dialog)
        if isinstance(dialog, LineDialog):
            line = self.lines.pop(0)
            if line is None:
                return QDialog.DialogCode.Rejected
            dialog.line.setText(line)
        return QDialog.DialogCode.Accepted


def _window(config_dir, ops=None, run=_now, answers=None):
    answers = answers or Answers()
    w = MainWindow(config_dir=config_dir, ops=ops or FakeOps(), run=run, confirm=answers.confirm, ask=answers.ask)
    w.answers, w.ops_fake = answers, w.ops
    return w


def _menu(window, text):
    """The menu's entry that starts with *text*; None without it."""
    menu = popups.Menu(window)
    window.fill_menu(menu)
    return next((action for action in menu.actions() if action.text().startswith(text)), None)


@pytest.fixture(autouse=True)
def no_real_steam(monkeypatch):
    """The window looks for Steam: never the real one here."""
    monkeypatch.setattr(steam_settings, "find_steam", lambda: None)
    monkeypatch.setattr(steam_settings, "steam_running", lambda: False)


@pytest.fixture
def window(qapp, config_dir):
    w = _window(config_dir)
    yield w
    w.close()


def test_opens_empty(window):
    assert window.found_table.rowCount() == 0 and window.registered_table.rowCount() == 0
    assert window.found_box.value == "0" and window.state_box.value == "—"
    assert window.page == REGISTER                                 # nothing is registered yet
    assert window.watch_button.caption == "No console yet" and window.register_button.caption == "Choose a console"
    assert not window.register_button.isEnabled() and not window.test_button.isEnabled()
    assert window.search_button.isEnabled()


def test_search_lists_both_consoles(window):
    window.search_button.click()
    assert window.found_table.rowCount() == 2
    assert window.found_table.item(0, 0).text() == "Living room PS5"
    assert window.found_table.item(1, 3).text() == "Rest mode"
    assert window.found_table.item(0, 5).text() == "no"
    assert window.found_box.value == "2"
    assert "2 found." in window.log.toPlainText() and window.message.text() == "2 found."
    assert window.selected_found() == PS5 and window.register_button.caption == "Living room PS5"


def test_an_unexpected_error_in_a_job_is_shown(qapp, config_dir, monkeypatch):
    ops = FakeOps()

    def broken(*args, **kwargs):
        raise RuntimeError("no socket")
    ops.find = broken
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the app's log takes it: not in a test
    w = MainWindow(config_dir=config_dir, ops=ops)                 # the real thread
    w.search_button.click()
    deadline = time.monotonic() + 10
    while w.checker.running and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()
    assert w.log.toPlainText().splitlines()[-1] == "It stopped on an error: no socket. The app's log has the details."
    assert not w.busy and w.search_button.isEnabled()
    w.close()


def test_search_at_an_address_is_remembered(window, config_dir):
    window.answers.lines = ["192.168.1.21"]
    window.address_button.click()
    assert window.ops_fake.calls[-1] == ("find", "192.168.1.21")
    assert window.found_table.rowCount() == 1
    assert window.details.get("address") == "192.168.1.21"
    calls = len(window.ops_fake.calls)
    window.answers.lines = [None, ""]
    window.address_button.click()                                   # Cancel: nothing is asked
    assert len(window.ops_fake.calls) == calls
    window.address_button.click()                                   # empty: the address there is, which stays masked
    assert window.ops_fake.calls[-1] == ("find", "192.168.1.21")
    note = window.answers.dialogs[-1].findChildren(type(window.message))[0].text()
    assert note.endswith("Leave it empty for •••.•••.•••.21.")


def test_search_at_no_address(window):
    window.answers.lines = [""]
    window.address_button.click()
    assert window.ops_fake.calls == [] and window.message.text() == "Enter the console's address first."


def test_register_needs_a_selection_and_valid_input(window):
    assert not window.register_button.isEnabled()
    window.search_button.click()
    assert window.register_button.isEnabled()
    window.register_button.click()
    assert "account ID" in window.message.text()
    window.answers.lines = ["my_online_name", "1234", "0234 5678"]
    window.type_account_id()
    assert "account ID" in window.message.text() and window.account == ""
    window.pin_button.click()
    assert "8 digits" in window.message.text() and window.pin == ""
    window.pin_button.click()
    assert window.pin == "02345678" and window.pin_button.text() == "0234 5678"       # its first 0 stays
    assert not any(call[0] == "register" for call in window.ops_fake.calls)


def test_register_stores_the_console(window, config_dir):
    window.search_button.click()
    window.answers.lines = ["AAECAwQFBgc=", "1234 5678"]
    window.type_account_id()
    window.pin_button.click()
    window.register_button.click()
    assert window.ops_fake.calls[-1] == ("register", PS5.address, bytes(range(8)), 12345678)
    assert window.registered_table.rowCount() == 1
    assert window.registered_table.item(0, 3).text() == "1.0"
    assert window.found_table.item(0, 5).text() == "yes"
    assert window.pin == "" and window.pin_button.text() == "Not set"
    assert window.details.get("account_id") == "AAECAwQFBgc="
    assert ConsoleStore(config_dir / "win-console-link").load() == [_registered(PS5)]
    assert window.watch_button.caption == "Living room PS5" and window.watch_button.isEnabled()     # chosen at once
    window.search_button.click()
    assert window.selected_found() == PS4                           # the first one that is not registered yet


def test_registered_consoles_are_loaded(qapp, config_dir):
    ConsoleStore(config_dir / "win-console-link").put(_registered(PS4, login_pin="1234"))
    w = _window(config_dir)
    try:
        assert w.registered_table.rowCount() == 1
        assert w.registered_table.item(0, 1).text() == "PS4"
        assert w.registered_table.item(0, 4).text() == "set" and w.passcode_button.caption == "Set"
        assert w.page == PLAY and w.watch_button.isEnabled()            # the first one is chosen
    finally:
        w.close()


def test_a_console_with_a_new_address_is_updated(qapp, config_dir):
    store = ConsoleStore(config_dir / "win-console-link")
    store.put(_registered(PS5, address="192.168.1.99"))
    w = _window(config_dir)
    try:
        w.search_button.click()
        assert store.load()[0].address == PS5.address
        assert w.registered_table.item(0, 2).text() == "•••.•••.•••.20"            # masked, the new address
    finally:
        w.close()


def test_personal_details_are_masked_until_shown(window, monkeypatch):
    monkeypatch.setattr(window, "ask_redirect", lambda: "https://x/redirect?code=abc")
    window.find_account_id()                                               # account ID and online ID "player"
    window.answers.lines = ["192.168.1.21"]
    window.address_button.click()
    log = window.log.toPlainText()
    assert "192.168.1.21" not in log and "•••.•••.•••.21" in log
    assert "AQIDBAUGBwg=" not in log and "player" not in log
    assert window.found_table.item(0, 2).text() == "•••.•••.•••.21"
    assert window.account_button.text() == "••••••Bwg=" and "AQID" not in window.account_button.toolTip()

    _menu(window, "Show personal details").trigger()
    log = window.log.toPlainText()
    assert "192.168.1.21" in log
    assert window.found_table.item(0, 2).text() == "192.168.1.21"
    assert window.account_button.text() == "AQIDBAUGBwg="
    window.answers.lines = ["AQIDBAUGBwg="]
    window.type_account_id()
    assert "empty" not in window.answers.dialogs[-1].findChildren(type(window.message))[0].text()
    # Copied from the log, the details are masked all the same.
    window.log.selectAll()
    copied = window.log.createMimeDataFromSelection().text()
    assert "192.168.1.21" not in copied and "•••.•••.•••.21" in copied and "Asking" in copied
    window.copy_symbol.click()
    copied = QGuiApplication.clipboard().text()
    assert "192.168.1.21" not in copied and "•••.•••.•••.21" in copied and "Asking" in copied

    _menu(window, "Show personal details").trigger()                       # hidden again
    assert window.account_button.text() == "••••••Bwg=" and "192.168.1.21" not in window.log.toPlainText()


def test_wake_test_and_rest(qapp, config_dir):
    ConsoleStore(config_dir / "win-console-link").put(_registered(PS5))
    ops = FakeOps()
    w = _window(config_dir, ops)
    try:
        w.wake_button.click()
        w.test_button.click()
        assert w.session_box.value == "OK" and w.console_box.value == "PS5"
        assert "  Session ID." in w.log.toPlainText()
        w.stream_button.click()
        assert "  STREAMINFO received." in w.log.toPlainText()
        w.rest_button.click()
        assert w.session_box.value == "Failed" and w.message.text() == "No session."
        assert [call[0] for call in ops.calls] == ["wake", "test_session", "test_stream", "rest_mode"]
    finally:
        w.close()


def test_stream_window(qapp, config_dir):
    ConsoleStore(config_dir / "win-console-link").put(_registered(PS5))
    ops = FakeOps()
    w = _window(config_dir, ops)
    try:
        w.registered_table.selectRow(0)
        w.watch_button.click()
        window = w.stream_window
        assert window is not None and window.isVisible() and "Living room PS5" in window.windowTitle()
        assert ops.calls == [("watch_stream", PS5.address, False)]
        assert window.slot.take().format == "nv12"                       # the picture reached the window
        # The stream ended on its own: the window stays and says so; the buttons are back.
        assert window.status.text() == "The console ended the stream." and w.watch_button.isEnabled()
        stop = []
        window.on_close = lambda: stop.append(True)
        window.close()
        qapp.processEvents()
        assert stop == [True]
    finally:
        w.close()


class Pad:
    """core's Keys, as the window uses them: whether they read the controllers."""

    def __init__(self):
        self.reads = True

    def stop(self):
        self.reads = False

    def start(self):
        self.reads = True


def test_the_controllers_are_the_streams_while_it_runs(qapp, config_dir):
    ConsoleStore(config_dir / "win-console-link").put(_registered(PS5))
    ended = []
    w = _window(config_dir, run=lambda job, after: ended.append(lambda: after(job())) or True)
    w.pad = Pad()
    try:
        w.sensors = Sensors = type("Sensors", (), {"closed": False, "close": lambda self: setattr(self, "closed", True)})()
        w.watch_button.click()
        w.tick()
        assert not w.pad.reads and Sensors.closed and w.sensors is None       # nor does the window read the board
        ended[0]()
        assert w.pad.reads                                          # the stream ended: B closes its window
    finally:
        w.close()


def test_closing_the_main_window_stops_the_stream(qapp, config_dir):
    ConsoleStore(config_dir / "win-console-link").put(_registered(PS5))
    w = _window(config_dir, run=lambda job, after: True)       # the stream runs on
    w.registered_table.selectRow(0)
    w.watch_button.click()
    stop, window = w._stream_stop, w.stream_window
    assert stop is not None and not stop.is_set() and not w.watch_button.isEnabled()
    w.close()
    assert stop.is_set() and not window.isVisible()


def test_passcode_and_remove(qapp, config_dir):
    store = ConsoleStore(config_dir / "win-console-link")
    store.put(_registered(PS5))
    w = _window(config_dir, answers=Answers(True, "43", "4321"))
    try:
        w.passcode_button.click()
        assert store.load()[0].login_pin == "" and "4 digits" in w.message.text()
        w.passcode_button.click()
        assert store.load()[0].login_pin == "4321"
        assert w.registered_table.item(0, 4).text() == "set" and w.passcode_button.caption == "Set"
        w.answers.yes = False
        w.remove_button.click()
        assert len(store.load()) == 1
        w.answers.yes = True
        w.remove_button.click()
        assert store.load() == [] and w.registered_table.rowCount() == 0
        assert not w.watch_button.isEnabled() and w.watch_button.caption == "No console yet"
    finally:
        w.close()


def test_stream_settings_are_kept_with_the_console(qapp, config_dir, monkeypatch):
    from consoles_link.options_dialog import StreamOptionsDialog
    store = ConsoleStore(config_dir / "win-console-link")
    store.put(_registered(PS5))
    w = _window(config_dir)
    try:
        assert w.options_button.isEnabled() and w.options_button.caption == "Automatic, 60 fps"
        chosen = StreamOptions(resolution=720, fps=30, screen="fill")
        monkeypatch.setattr(StreamOptionsDialog, "options", lambda self: chosen)
        w.options_button.click()
        assert store.load()[0].options == chosen
        assert w.options_button.caption == "720p, 30 fps" == summary(chosen)
        assert "Stream settings for Living room PS5: 720p, 30 fps, 10 Mbit/s (automatic), fill." in w.log.toPlainText()
        monkeypatch.setattr(StreamOptionsDialog, "options", lambda self: StreamOptions())
        w.ask = lambda dialog: QDialog.DialogCode.Rejected
        w.options_button.click()                                            # Cancel: nothing changes
        assert store.load()[0].options == chosen
    finally:
        w.close()


def test_buttons_are_off_while_a_job_runs(window):
    seen = []

    def later(job, after):
        seen.append((window.search_button.isEnabled(), window.message.text()))
        return True                                     # never finishes in this test

    window.run = later
    window.search_button.click()
    assert seen == [(False, "Searching…")]
    assert not window.search_button.isEnabled()
    window.open_page(TESTS)
    assert window.message.text() == "Searching…"                    # why the buttons are muted
    _menu(window, "Show personal details").trigger()
    assert not window.search_button.isEnabled()


def test_jobs_against_the_fake_console():
    """jobs.py end to end: registration and a test session against the fake console on localhost."""
    reg = RegistConsole(target=Target.PS5_1)
    try:
        outcome = jobs.register(PS5.__class__("127.0.0.1", True, "ready", host_id="X", system_version="08050001"),
                                bytes(range(8)), 12345678, port=reg.port, timeout=2.0, pause=0,
                                random=lambda n: AMBASSADOR[:n])
    finally:
        reg.close()
    assert outcome.ok and outcome.value.regist_key == REGIST_KEY and outcome.value.address == "127.0.0.1"
    console = SessionConsole()
    try:
        tested = jobs.test_session(outcome.value, seconds=0.1, port=console.port, timeout=2.0)
    finally:
        console.close()
    assert tested.ok and tested.value.server_type == "PS5", tested.message
    closed = SessionConsole()
    closed.close()
    failed = jobs.test_session(outcome.value, seconds=0.1, port=closed.port, timeout=1.0)
    assert not failed.ok and "rest mode" in failed.message


def test_find_account_id_fills_the_field(window, monkeypatch):
    monkeypatch.setattr(window, "ask_redirect", lambda: "https://x/redirect?code=abc")
    window.find_account_id()
    assert window.account == "AQIDBAUGBwg=" and window.details.get("account_id") == "AQIDBAUGBwg="
    assert window.account_button.text() == "••••••Bwg="                       # masked
    assert window.ops_fake.calls[-1] == ("psn_account", "https://x/redirect?code=abc")
    monkeypatch.setattr(window, "ask_redirect", lambda: "nonsense")
    window.find_account_id()
    assert window.account == "AQIDBAUGBwg=" and "no code" in window.log.toPlainText()
    monkeypatch.setattr(window, "ask_redirect", lambda: None)                 # canceled: nothing happens
    calls = len(window.ops_fake.calls)
    window.find_account_id()
    assert len(window.ops_fake.calls) == calls


def test_account_dialog(qapp):
    dialog = AccountDialog()
    assert dialog.url == psn.login_url() and "redirect" in dialog.redirect_edit.placeholderText()
    dialog.close()


def test_account_dialog_takes_the_redirect_from_the_clipboard(qapp):
    clipboard = QGuiApplication.clipboard()
    old = f"{psn.REDIRECT_URI}?code=old"
    clipboard.setText(old)                                  # there before the dialog: left alone
    dialog = AccountDialog()
    accepted = []
    dialog.accepted.connect(lambda: accepted.append(dialog.redirect_edit.text()))
    dialog._clipboard()
    clipboard.setText("https://example.org/?code=elsewhere")    # another page: left alone
    dialog._clipboard()
    assert accepted == [] and dialog.redirect_edit.text() == ""
    clipboard.setText(f"{psn.REDIRECT_URI}?code=v3.abc&cid=1")
    dialog._clipboard()
    assert accepted == [f"{psn.REDIRECT_URI}?code=v3.abc&cid=1"]
    clipboard.setText(f"{psn.REDIRECT_URI}?code=later")      # closed: no longer watched
    assert accepted == [f"{psn.REDIRECT_URI}?code=v3.abc&cid=1"]


def test_the_account_button_has_a_menu(window, monkeypatch):
    opened = []
    monkeypatch.setattr(popups.Menu, "open_under", lambda self, button: opened.append(button))
    menu = window.open_account_menu()
    assert opened == [window.account_button]
    assert [action.text() for action in menu.actions()] == ["Find my account ID…", "Type it in…"]


def test_steam_ps_button_setting(qapp, config_dir, tmp_path, monkeypatch):
    from test_steam_settings import _steam
    steam = _steam(tmp_path, "1")
    monkeypatch.setattr(steam_settings, "find_steam", lambda: steam)
    ops = FakeOps()
    w = _window(config_dir, ops, answers=Answers(False))
    try:
        assert _menu(w, "Steam opens").isChecked()
        _menu(w, "Steam opens").trigger()                           # Steam not running: no question
        assert ops.calls[-1] == ("steam_guide_focus", False) and w.answers.asked == []
        assert steam_settings.guide_focus(steam_settings.user_configs(steam)) is False
        assert not _menu(w, "Steam opens").isChecked() and "no longer comes to the front" in w.log.toPlainText()
        # Steam running and the question answered No: nothing changes.
        monkeypatch.setattr(steam_settings, "steam_running", lambda: True)
        _menu(w, "Steam opens").trigger()
        assert ops.calls[-1] == ("steam_guide_focus", False) and len(w.answers.asked) == 1
        assert not _menu(w, "Steam opens").isChecked() and _menu(w, "Steam opens").isEnabled()
        w.busy = True                                               # a stream or another job runs
        assert not _menu(w, "Steam opens").isEnabled() and _menu(w, "Show personal details").isEnabled()
    finally:
        w.close()


def test_steam_setting_hidden_without_steam(window):
    assert _menu(window, "Steam opens") is None and _menu(window, "Show personal details") is not None
    assert window.steam_button.caption == "Steam is not installed"


def test_controller_test_opens_from_the_window(window, monkeypatch):
    from fake_gamepad import FakeSdl
    from consoles_link.controller_test import ControllerTest
    opened = []
    window.pad = Pad()
    window.ask = lambda dialog: opened.append((dialog, window.pad.reads))
    monkeypatch.setattr(type(window), "controller_test_options", {"backend": FakeSdl(), "check": lambda p: None})
    assert window.controller_button.isEnabled()
    window.controller_button.click()
    [(dialog, reads)] = opened
    assert isinstance(dialog, ControllerTest) and not reads and window.pad.reads       # they are the test's meanwhile
    dialog.close()
    window.busy = True
    window.show_buttons()
    assert not window.controller_button.isEnabled()                # not during a stream or another job



def test_history_opens_from_the_window(window, config_dir):
    from consoles_link.history_dialog import HistoryDialog
    assert window.history.path == config_dir / "win-console-link" / "history.json"
    window.history_button.click()
    [dialog] = window.answers.dialogs
    assert isinstance(dialog, HistoryDialog) and dialog.store is window.history
    dialog.close()


def test_add_to_steam(qapp, config_dir, tmp_path, monkeypatch):
    from consoles_link import steam_shortcuts
    from test_steam_settings import _steam
    steam = _steam(tmp_path, "0")
    monkeypatch.setattr(steam_settings, "find_steam", lambda: steam)
    store = ConsoleStore(config_dir / "win-console-link")
    ops = FakeOps()
    w = _window(config_dir, ops, answers=Answers(False))
    try:
        assert not w.steam_button.isEnabled()                       # no console registered
        w.registered = store.put(_registered(PS4))
        w._show_registered()
        assert w.steam_button.isEnabled() and w.steam_button.text() == "Add to Steam"
        w.steam_button.click()                                      # it asks first, and says when Steam closes
        assert ("steam_entry", PS4.address) not in ops.calls and "Steam closes" not in w.answers.asked[-1]
        monkeypatch.setattr(steam_settings, "steam_running", lambda: True)
        w.steam_button.click()
        assert ("steam_entry", PS4.address) not in ops.calls and "Steam closes" in w.answers.asked[-1]
        w.answers.yes = True
        monkeypatch.setattr(steam_shortcuts, "in_steam", lambda s: {PS4.host_id})
        w.steam_button.click()
        assert ops.calls[-1] == ("steam_entry", PS4.address) and "In Steam." in w.log.toPlainText()
        assert w.steam_button.text() == "Update in Steam"
    finally:
        w.close()


def test_remove_offers_to_remove_the_steam_entry(qapp, config_dir, tmp_path, monkeypatch):
    from consoles_link import steam_shortcuts
    from test_steam_settings import _steam
    steam = _steam(tmp_path, "0")
    monkeypatch.setattr(steam_settings, "find_steam", lambda: steam)
    store = ConsoleStore(config_dir / "win-console-link")
    ops = FakeOps()
    for has_shortcut, yes, removed in ((False, True, False), (True, False, False), (True, True, True)):
        store.put(_registered(PS4))
        monkeypatch.setattr(steam_shortcuts, "in_steam", lambda s, has=has_shortcut: {PS4.host_id} if has else set())
        ops.calls.clear()
        # Remove's own question: yes; the Steam entry's: *yes*
        w = _window(config_dir, ops, answers=Answers(lambda asked, yes=yes: yes or len(asked) == 1))
        try:
            w.remove_button.click()
            assert store.load() == []
            # The first question is Remove's own; the second one, only with a shortcut, asks about Steam.
            assert len(w.answers.asked) == 1 + has_shortcut
            assert not has_shortcut or "is still in Steam" in w.answers.asked[1]
            assert (("steam_entry", PS4.address, "remove") in ops.calls) is removed
        finally:
            w.close()


def test_console_box_shows_model_software_and_what_runs(qapp, config_dir):
    store = ConsoleStore(config_dir / "win-console-link")
    store.put(_registered(PS4))
    running = Console(PS4.address, False, "ready", host_name="PS4-Pro", host_id=PS4.host_id, host_type="PS4",
                      system_version="14008001", running_app="Lumines Remastered", running_title_id="CUSA12345")
    ops = FakeOps(found=(running,))
    w = _window(config_dir, ops)
    try:
        assert w.console_box.caption == "Console type" and w.state_box.value == "—"
        assert w.console_box.value == "PS4"                     # not searched yet: no software version
        assert "Search to see them" in w.console_box.toolTip()
        w.search_button.click()
        assert w.found_table.item(0, 4).text() == "14.00"               # the System column, decoded
        assert w.console_box.value == "PS4 · 14.00" and w.state_box.value == "On"
        tooltip = w.console_box.toolTip()
        assert "System software: 14.00" in tooltip and "Running: Lumines Remastered (CUSA12345)" in tooltip
        w.test_button.click()                                           # the session names the exact model
        assert w.console_box.value == "PS5 · 14.00"              # (the fake session says PS5)
    finally:
        w.close()


def test_the_window_is_cores_full_screen_template(qapp, config_dir):
    """Three pages, the menu with the app's own settings, and A on a registered console streams it."""
    from bc250_core.full.pages import PagedWindow
    ConsoleStore(config_dir / "win-console-link").put(_registered(PS5))
    w = _window(config_dir)
    try:
        assert isinstance(w, PagedWindow) and w.title.text() == APP_NAME
        assert [page.name for page in w.pages] == ["Play", "Register", "Tests"]
        watched = []
        w.watch_button.clicked.disconnect()
        w.watch_button.clicked.connect(lambda: watched.append(True))
        w.registered_table.activated.emit(w.registered_table.model().index(0, 0))
        assert watched == [True]
    finally:
        w.close()


def test_the_focus_comes_back_after_a_job(qapp, config_dir):
    ended = []
    w = _window(config_dir, run=lambda job, after: ended.append(lambda: after(job())) or True)
    try:
        w.show()
        w.search_button.setFocus()
        w.search_button.click()
        assert not w.search_button.hasFocus()
        ended[0]()
        assert w.focusWidget() is w.search_button
    finally:
        w.close()


def test_no_word_is_cut_off(qapp, config_dir):
    """At the smallest size a TV has, every button shows its words whole."""
    from PyQt6.QtGui import QFontMetrics
    from bc250_core.full import design
    from bc250_core.full.pages import ActionButton
    ConsoleStore(config_dir / "win-console-link").put(_registered(PS5))
    w = _window(config_dir)
    try:
        w.resize(1280, 720)
        w.show()
        for number in (PLAY, REGISTER, TESTS):
            w.open_page(number)
            qapp.processEvents()
            for button in w.pages[number].contents.findChildren(ActionButton):
                for text, size, bold in ((button.text(), design.ACTION_FONT, True),
                                         (button.caption, design.ACTION_CAPTION, False)):
                    font = button.font()
                    font.setPixelSize(round(size * w.scale))
                    font.setBold(bold)
                    assert QFontMetrics(font).horizontalAdvance(text) <= button.width() - 2 * round(12 * w.scale), text
    finally:
        w.close()


def test_the_log_names_the_account_and_the_pin_and_never_what_they_are(window):
    for button, name in ((window.account_button, "Account ID"), (window.pin_button, "PIN of the console")):
        button.setText("1234 5678")
        assert presses.name_of(button) == name
