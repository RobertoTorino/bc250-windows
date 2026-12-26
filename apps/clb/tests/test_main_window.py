# SPDX-License-Identifier: GPL-3.0-or-later
"""The main window: signing in with a code, the consoles and cloud games, the buttons, waking and streaming."""

from __future__ import annotations

import sys
import time

import pytest
from conftest import USER_TOKEN, FakeTransport, signed_in_routes
from PyQt6.QtCore import QCoreApplication, QEvent, Qt
from PyQt6.QtWidgets import QDialog, QWidget
from test_xbox import CONSOLES, DEVICES

from bc250_core.full import popups
from bc250_core.full.view import InfoSymbol
from console_linkb import __version__, auth, main_window, xbox
from console_linkb.auth import Account
from console_linkb.main_window import (ACCOUNT, CLOUD, HINTS, HOW_TO_SIGN_IN, ONLY_FREE, SIGN_IN_FIRST, MainWindow,
                                       locale_name)
from console_linkb.net import Client

TITLES = "https://weu.core.gssv-play-prod.xboxlive.com/v2/titles"
LOGIN = "https://login.microsoftonline.com/consumers/oauth2/v2.0"


def routes() -> dict:
    found = signed_in_routes()
    found[("GET", DEVICES)] = (200, CONSOLES)
    found[("GET", TITLES)] = (200, {"results": [
        {"titleId": "FORTNITE", "details": {"productId": "9P1", "hasEntitlement": True}},
        {"titleId": "HALO", "details": {"productId": "9P2", "hasEntitlement": True}},
        {"titleId": "LOCKED", "details": {"productId": "9P3", "hasEntitlement": False}}]})
    found[("POST", xbox.CATALOG)] = (200, {"Products": {"9P1": {"StoreId": "9P1", "ProductTitle": "Fortnite"},
                                                        "9P2": {"StoreId": "9P2", "ProductTitle": "Halo Infinite"}}})
    found[("POST", "https://xccs.xboxlive.com/commands")] = (200, {})
    return found


class FakeView(QWidget):
    made: list = []

    def __init__(self, stream, title):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)        # as the stream's window
        self.stream, self.title = stream, title
        FakeView.made.append(self)

    def showFullScreen(self):  # noqa: N802 (Qt override)
        self.show()


def wait(qapp, window, condition=None, timeout=5.0) -> None:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        qapp.processEvents()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        if (condition() if condition else not window.worker.running):
            return
        time.sleep(0.01)
    raise AssertionError("timed out")


@pytest.fixture
def signed_in(qapp, tmp_path):
    transport = FakeTransport(routes())
    auth.save_refresh_token("RT-1", tmp_path / "a.json")
    window = MainWindow(Account(Client(transport), tmp_path / "a.json"), stream_window=FakeView)
    wait(qapp, window)
    yield window, transport
    window.close()


def test_locale_name():
    assert "-" in locale_name()


def test_signed_out_window(qapp, tmp_path):
    window = MainWindow(Account(Client(FakeTransport()), tmp_path / "none.json"), stream_window=FakeView)
    assert window.page == ACCOUNT and window.output.toPlainText() == HOW_TO_SIGN_IN
    assert window.sign_in_button.isEnabled() and not window.sign_out_button.isEnabled()
    assert not any(symbol.isEnabled() for symbol in window.refresh_symbols)
    assert not window.stream_console_button.isEnabled() and window.stream_console_button.caption == "Sign in first"
    assert not window.find_button.isEnabled() and window.open_button.isHidden()
    assert window.account_box.value == "—" and window.hint == HINTS[ACCOUNT]
    assert window.first() is window.sign_in_button
    for page in (main_window.CONSOLES, CLOUD):
        window.open_page(page)
        assert window.hint == SIGN_IN_FIRST
    window.close()


def test_the_info_symbol_says_what_the_app_does(qapp, tmp_path):
    window = MainWindow(Account(Client(FakeTransport()), tmp_path / "none.json"), stream_window=FakeView)
    for page in window.pages:
        about = next(symbol for symbol in page.symbols if isinstance(symbol, InfoSymbol)).text_
        assert "XBOX Cloud Gaming" in about and "apps/clb/" in about and __version__ in about
    window.close()


def test_signed_in_window_lists_consoles_and_games(qapp, signed_in):
    window, _transport = signed_in
    assert window.page == main_window.CONSOLES and window.account_box.value == "Player One"
    assert window.sign_out_button.isEnabled() and not window.sign_in_button.isEnabled()
    assert window.console_table.rowCount() == 2
    assert window.console_table.item(0, 0).text() == "Living room"
    assert window.console_table.item(0, 2).text() == "Sleep"
    assert window.console_table.item(1, 3).text() == "Off"
    assert [window.title_table.item(r, 0).text() for r in range(window.title_table.rowCount())] == \
        ["Fortnite", "Halo Infinite"]                   # sorted; the one without entitlement left out
    assert window.cloud_box.value == "Game Pass" and window.consoles_box.value == "2"
    assert window.chosen_console().name == "Living room" and window.chosen_title().name == "Fortnite"   # the first
    assert "Player One" not in window.output.toPlainText()          # the gamertag stays out of the log


def typing(text):
    """What the user does in Find a game; None is Cancel."""
    def ask(dialog):
        if text is None:
            return QDialog.DialogCode.Rejected
        dialog.line.setText(text)
        return QDialog.DialogCode.Accepted
    return ask


def test_find_a_game(qapp, signed_in):
    window, _transport = signed_in
    window.ask = typing(" halo ")
    window.find_button.click()
    assert window.title_table.rowCount() == 1 and window.title_table.item(0, 0).text() == "Halo Infinite"
    assert window.find_button.caption == "halo" and window.stream_title_button.caption == "Halo Infinite"
    window.ask = typing(None)
    window.find_button.click()
    assert window.words == "halo"
    window.ask = typing("nothing like it")
    window.find_button.click()
    assert window.title_table.rowCount() == 0 and not window.stream_title_button.isEnabled()
    assert window.message.text() == 'No game has "nothing like it" in its name.'
    window.ask = typing("")
    window.find_button.click()
    assert window.title_table.rowCount() == 2 and window.find_button.caption == "All games"


def test_a_refresh_keeps_what_was_chosen(qapp, signed_in):
    window, _transport = signed_in
    window.console_table.selectRow(1)
    window.title_table.selectRow(1)
    window.refresh_symbols[0].click()
    wait(qapp, window)
    assert window.chosen_console().name == window.consoles[1].name and window.chosen_title().name == "Halo Infinite"


def test_buttons_follow_the_chosen_console(qapp, signed_in):
    window, _transport = signed_in
    assert window.wake_button.isEnabled() and window.stream_console_button.isEnabled()
    window.console_table.selectRow(1)                   # off, no remote features
    assert not window.wake_button.isEnabled()


def test_wake(qapp, signed_in):
    window, transport = signed_in
    window.console_table.selectRow(0)
    window.on_wake()
    wait(qapp, window)
    assert transport.sent("POST", "https://xccs.xboxlive.com/commands")[0]["command"] == "WakeUp"
    assert "Living room is waking up" in window.last


def test_streaming_a_console_with_remote_play_off_is_refused(qapp, signed_in):
    window, _transport = signed_in
    window.console_table.selectRow(1)
    FakeView.made.clear()
    window.stream_console_button.click()
    assert not FakeView.made and "Remote play is off" in window.last


def test_streaming_opens_the_window_and_closing_it_frees_the_buttons(qapp, signed_in, monkeypatch):
    window, _transport = signed_in
    started = []
    monkeypatch.setattr("console_linkb.stream.Stream.start", lambda self: started.append((self.kind, self.target)))
    FakeView.made.clear()
    window.console_table.selectRow(0)
    window.on_stream_console()
    assert started == [("home", "F4001234ABCD5678")]
    view = FakeView.made[0]
    assert view.title == "Living room"
    assert not window.stream_title_button.isEnabled() and not window.sign_out_button.isEnabled()
    window.on_stream_title()                            # one stream at a time
    assert len(FakeView.made) == 1
    view.stream.ended.emit("the connection to the stream was lost")
    assert "connection to the stream was lost" in window.last
    view.close()
    wait(qapp, window, lambda: window.stream_view is None)
    assert window.stream_console_button.isEnabled()
    window.title_table.selectRow(0)
    window.on_stream_title()
    assert started[-1] == ("cloud", "FORTNITE")
    FakeView.made[-1].close()


def test_signing_in_with_a_code(qapp, tmp_path, monkeypatch):
    transport = FakeTransport(routes())
    transport.add("POST", f"{LOGIN}/devicecode", (200, {"user_code": "ABCD-EFGH", "device_code": "DC",
                                                        "verification_uri": "https://www.microsoft.com/link",
                                                        "expires_in": 900, "interval": 1}))
    transport.add("POST", f"{LOGIN}/token", (200, USER_TOKEN))
    window = MainWindow(Account(Client(transport), tmp_path / "a.json"), stream_window=FakeView)
    window.on_sign_in()
    wait(qapp, window, lambda: window.code is not None)
    assert (window.account_box.caption, window.account_box.value) == ("Your code", "ABCD-EFGH")
    assert window.consoles_box.value == "microsoft.com/link" and window.cloud_box.isHidden()
    assert window.sign_in_button.text() == "Cancel" and not window.open_button.isHidden()
    assert window.message.text() == "The code is valid for 15 minutes. This window goes on by itself."
    assert "ABCD-EFGH" not in window.output.toPlainText()
    opened = []
    monkeypatch.setattr(main_window, "open_path", opened.append)
    window.open_button.click()
    assert opened == ["https://www.microsoft.com/link"]
    wait(qapp, window, lambda: window.account.signed_in and not window.worker.running and window.consoles, 10)
    assert window.code is None and window.open_button.isHidden()
    assert (window.account_box.caption, window.account_box.value) == ("Account", "Player One")
    assert auth.load_refresh_token(tmp_path / "a.json") == "RT-1"
    window.close()


def test_cancelling_the_sign_in(qapp, tmp_path):
    transport = FakeTransport(routes())
    transport.add("POST", f"{LOGIN}/devicecode", (200, {"user_code": "ABCD-EFGH", "device_code": "DC",
                                                        "verification_uri": "https://www.microsoft.com/link",
                                                        "expires_in": 900, "interval": 1}))
    transport.add("POST", f"{LOGIN}/token", (400, {"error": "authorization_pending"}))
    window = MainWindow(Account(Client(transport), tmp_path / "a.json"), stream_window=FakeView)
    window.on_sign_in()
    wait(qapp, window, lambda: window.code is not None)
    window.on_sign_in()                                 # Cancel
    wait(qapp, window, lambda: window.code is None, 5)
    assert not window.account.signed_in and "canceled" in window.last
    assert window.sign_in_button.text() == "Sign in"
    window.close()


def test_an_unexpected_error_in_a_job_is_shown(qapp, tmp_path, monkeypatch):
    def broken(*args):
        raise RuntimeError("no answer")
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the app's log takes it: not in a test
    monkeypatch.setattr(auth, "start_sign_in", broken)
    window = MainWindow(Account(Client(FakeTransport(routes())), tmp_path / "a.json"), stream_window=FakeView)
    window.on_sign_in()
    wait(qapp, window)
    assert window.last == "It stopped on an error: no answer. The app's log has the details."
    assert window.sign_in_button.isEnabled() and window.sign_in_button.text() == "Sign in"

    monkeypatch.setattr(auth, "start_sign_in", lambda client: auth.DeviceCode("ABCD-EFGH", "DC",
                                                                              "https://www.microsoft.com/link", 900, 1))
    monkeypatch.setattr(auth, "wait_for_sign_in", broken)
    window.on_sign_in()
    wait(qapp, window, lambda: window.last.startswith("Not signed in"))
    assert window.last == "Not signed in: It stopped on an error: no answer. The app's log has the details."
    assert not window.account.signed_in and window.code is None and window.sign_in_button.text() == "Sign in"
    window.close()


def test_sign_out(qapp, signed_in, tmp_path):
    window, _transport = signed_in
    asked = []
    window.confirm = lambda *words: asked.append(words) and False
    window.sign_out_button.click()
    assert window.account.signed_in and asked[0][1] == "Sign out?"
    window.confirm = lambda *words: True
    window.sign_out_button.click()
    assert not window.account.signed_in and window.console_table.rowCount() == 0
    assert window.sign_in_button.isEnabled() and not (tmp_path / "a.json").exists()


def test_without_cloud_gaming_the_consoles_still_show(qapp, tmp_path):
    found = routes()
    for offering in ("xgpuweb", "xgpuwebf2p"):
        found[("POST", f"https://{offering}.gssv-play-prod.xboxlive.com/v2/login/user")] = (403, b"")
    auth.save_refresh_token("RT-1", tmp_path / "a.json")
    window = MainWindow(Account(Client(FakeTransport(found)), tmp_path / "a.json"), stream_window=FakeView)
    wait(qapp, window)
    assert window.console_table.rowCount() == 2 and window.title_table.rowCount() == 0
    window.open_page(CLOUD)
    assert window.hint.startswith("No cloud games") and window.cloud_box.value == "—"
    window.close()


def test_a_refused_sign_in_signs_out(qapp, tmp_path):
    found = routes()
    found[("POST", f"{LOGIN}/token")] = (400, {"error": "invalid_grant"})
    auth.save_refresh_token("RT-1", tmp_path / "a.json")
    window = MainWindow(Account(Client(FakeTransport(found)), tmp_path / "a.json"), stream_window=FakeView)
    wait(qapp, window)
    assert not window.account.signed_in and window.sign_in_button.isEnabled()
    assert "Sign in again" in window.last
    window.close()


def test_without_game_pass_the_cloud_page_says_why_the_list_is_short(qapp, signed_in):
    window, _transport = signed_in
    window.account.cloud_offering = auth.CLOUD_FREE
    window.open_page(CLOUD)
    assert window.hint == ONLY_FREE and window.message.text() == ONLY_FREE


class Pad:
    """core's Keys, as the window uses them: whether they read the controllers."""

    def __init__(self):
        self.reads, self.active_since = True, 0.0

    def clock(self):
        return 7.0

    def stop(self):
        self.reads = False

    def start(self):
        self.reads = True
        return True


def test_the_controllers_are_the_streams_while_it_is_open(qapp, signed_in, monkeypatch):
    window, _transport = signed_in
    monkeypatch.setattr("console_linkb.stream.Stream.start", lambda self: None)
    reads = []

    class View(FakeView):
        def __init__(self, stream, title):
            super().__init__(stream, title)
            reads.append(window.pad.reads)              # let go before the stream's window takes them

    class Sensors:
        closed = False

        def close(self):
            self.closed = True

    window.pad, window.make_stream_window = Pad(), View
    window.sensors = sensors = Sensors()
    window.stream_console_button.click()
    window.tick()
    assert reads == [False] and sensors.closed and window.sensors is None      # nothing reads the board meanwhile
    window.stream_view.close()
    wait(qapp, window, lambda: window.stream_view is None)
    assert window.pad.reads and window.pad.active_since == 7.0      # buttons still held to leave do nothing here


def test_the_focus_comes_back_after_a_job(qapp, signed_in):
    window, _transport = signed_in
    window.resize(1280, 720)
    window.show()
    window.timer.stop()
    window.wake_button.setFocus()
    window.wake_button.click()
    assert not window.wake_button.isEnabled()
    wait(qapp, window)
    assert window.focusWidget() is window.wake_button


def test_the_menu_has_no_settings_of_its_own(qapp, signed_in):
    window, _transport = signed_in
    menu = popups.Menu(window)
    window.fill_menu(menu)
    assert not menu.actions()


def test_no_word_is_cut_off(qapp, signed_in):
    from PyQt6.QtGui import QFont, QFontMetrics
    from bc250_core.full import design
    window, _transport = signed_in
    for size in ((1920, 1080), (1280, 720), (1024, 768)):
        window.resize(*size)
        window.show()
        window.timer.stop()
        for page in range(3):
            window.open_page(page)
            qapp.processEvents()
            for button in window.pages[page].contents.findChildren(type(window.wake_button)):
                font = QFont(button.font())
                font.setPixelSize(round(design.ACTION_FONT * button.scale))
                font.setBold(True)
                if button.isVisible():
                    assert QFontMetrics(font).horizontalAdvance(button.text()) <= button.width() - 24 * button.scale
