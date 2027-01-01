# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, in core's full-screen template (owner, 22-12-2026), on four pages:

  Files       this PC's folder and the server's side by side: connect, upload, download, delete.
  Transfers   what waits, what failed and what is done.
  Connection  the host, the user and the key, and the saved profiles. Files and Server both connect with these.
  Server      the SSH server of a Linux host and its settings, and the SSH server of this PC."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QWidget

from bc250_core import SUITE_MANUAL_URL
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import Page, PagedWindow
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import open_path, private
from bc250_core.widgets import about

from . import APP_NAME, INFO, __version__
from .client_tab import SftpClientTab
from .common import SERVER_PROFILES_FILE, ErrorWatch, default_profile_store
from .connection_page import ConnectionPage
from .server_tab import ServerManagerTab
from .settings import config_dir, log_file
from .settings_dialog import SettingsDialog
from .transfer_page import TransferPage

FILES, TRANSFERS, CONNECTION, SERVER = range(4)         # the pages
WIKI_URL = f"{SUITE_MANUAL_URL}apps/sftp/"
HINTS = ("A opens a folder. Upload and Download copy what you chose. They never move it.",
         "Closing the app cancels the transfers that run or wait. It asks first.",
         "A on a profile fills in its details. A password is never saved.",
         "Save keeps the old settings as sshd_config.bak on the host.")


def about_text(log_path: Path) -> str:
    """The info symbol's: what the app does and where its files are, the user's folders by their names."""
    return ("Moves files between this PC and another computer over SSH. It also manages the SSH server of a Linux host."
            "<br><br>You can also drag files onto the server's list, from the list of this PC or from another window. "
            "Hold Ctrl or Shift to choose more than one. A right click on a file has a menu.<br><br>"
            "<b>Start here</b>, on the Server page, turns on the SSH server of this PC, so another computer can "
            "connect to it. The server then starts with Windows, and the firewall lets it through. <b>Stop here</b> "
            "stops the server, and it no longer starts with Windows. The firewall stays as it is.<br><br>"
            f"<b>Settings and profiles</b>: {private(config_dir())}<br><b>The log</b>: {private(log_path)}<br><br>"
            f"<a href='{WIKI_URL}'>{APP_NAME} in the wiki</a><br><br>License: GPL-3.0-or-later.")


class MainWindow(PagedWindow):
    FULL_WIDTH = 1880

    def __init__(self, log_path: Path | None = None, confirm: Callable[..., bool] = popups.confirm) -> None:
        super().__init__(INFO, WIKI_URL)
        self.log_path, self.confirm = log_path or log_file(), confirm
        self.connection_page = ConnectionPage(default_profile_store(), default_profile_store(SERVER_PROFILES_FILE))
        self.sftp_tab = SftpClientTab(self.connection_page)
        self.transfer_page = TransferPage(self.sftp_tab.queue)
        self.server_tab = ServerManagerTab(self.connection_page)
        self.log_symbols: list[SymbolButton] = []
        self.set_pages(*(Page(name, self._symbols(again), page, hint) for name, again, page, hint in (
            ("Files", ("Read both folders again", self.sftp_tab.refresh), self.sftp_tab, HINTS[FILES]),
            ("Transfers", None, self.transfer_page, HINTS[TRANSFERS]),
            ("Connection", None, self.connection_page, HINTS[CONNECTION]),
            ("Server", ("Read the state of both SSH servers again", self.server_tab.refresh), self.server_tab,
             HINTS[SERVER]))))
        for number, page in ((FILES, self.sftp_tab), (CONNECTION, self.connection_page), (SERVER, self.server_tab)):
            page.said.connect(lambda text, number=number: self._page_said(number, text))
        for page in (self.sftp_tab, self.server_tab):
            page.details_wanted.connect(self.ask_details)
        self.errors = ErrorWatch(self)
        self.errors.logged.connect(lambda: self.light_log(True))

    def _symbols(self, again: tuple[str, Callable[[], None]] | None) -> list[QWidget]:
        found: list[QWidget] = []
        if again is not None:
            refresh = SymbolButton(glyphs.refresh, again[0])
            refresh.clicked.connect(lambda: again[1]())
            found.append(refresh)
        log = SymbolButton(glyphs.log, "Open the log")
        log.clicked.connect(lambda: self.open_log())
        self.log_symbols.append(log)
        return [*found, log, InfoSymbol(about(APP_NAME, __version__, about_text(self.log_path)))]

    def rescale(self, px: Callable[[int], int]) -> None:
        super().rescale(px)
        self.sftp_tab.set_scale(self.scale)

    def open_page(self, number: int) -> None:
        super().open_page(number)
        if number == CONNECTION and self.connection_page.problem:
            self.say(self.connection_page.problem)

    def _page_said(self, number: int, text: str) -> None:
        if number == self.page:
            self.say(text)

    def ask_details(self) -> None:
        self.open_page(CONNECTION)
        if not self.connection_page.problem:
            self.say("Fill in a host, or choose a profile with A. Then connect.")
        (self.connection_page.table if self.connection_page.profiles else self.connection_page.host_button).setFocus()

    # ------------------------------------------------------------------ the log
    def light_log(self, on: bool) -> None:
        """The log's symbol in the accent after an error was logged, until the log is opened."""
        for symbol in self.log_symbols:
            symbol.set_lit(on)
            symbol.setToolTip("Open the log. It has an error" if on else "Open the log")

    def open_log(self) -> None:
        self.light_log(False)
        if not self.log_path.is_file():
            self.say("The log is still empty.")
        elif not open_path(self.log_path):
            self.say(f"{private(self.log_path)} could not be opened.")

    # ------------------------------------------------------------------ the window
    def fill_menu(self, menu: popups.Menu) -> None:
        menu.add(glyphs.edit, "Settings of the app…", self.open_settings)

    def open_settings(self) -> None:
        if popups.ask(SettingsDialog(self)):
            self.sftp_tab.settings_changed()
            self.transfer_page.refresh()

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        tab = self.sftp_tab
        if tab.has_running_tasks or self.server_tab.has_running_tasks or tab.queue.jobs_in("queued"):
            if not self.confirm(self, "Close while the app is busy?", "The connection ends. This cancels the transfers "
                                "that run or wait.", "Close"):
                event.ignore()
                return
        tab.queue.shutdown()
        if tab._sftp is not None:
            tab._sftp.close()
        for ssh in (tab._ssh, self.server_tab._ssh):
            if ssh is not None:
                ssh.close()
        super().closeEvent(event)
