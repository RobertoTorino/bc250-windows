# SPDX-License-Identifier: GPL-3.0-or-later
"""Parts the pages and dialogs share: message boxes, the background task thread, the buttons, the watch on the log and
the profile stores."""

from __future__ import annotations

import weakref
from collections.abc import Callable
from typing import Any

import paramiko
from PyQt6 import sip
from PyQt6.QtCore import QObject, Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QGridLayout, QLabel, QMessageBox, QVBoxLayout, QWidget

from bc250_core.full import popups
from bc250_core.full.pages import ActionButton, StateButton
from bc250_core.platform import private

from .app_logging import ErrorCallbackHandler, get_logger
from .connection import UnknownHostKeyError, is_connection_lost, save_trusted_host_key
from .profiles import ConnectionProfileStore
from .settings import config_dir


def make_button(word: str, caption: str, action: Callable[[], object], tooltip: str = "") -> StateButton:
    button = StateButton(word, caption, tooltip)
    button.clicked.connect(lambda: action())
    return button


def show_button(button: StateButton, word: str, caption: str, color: str | None = None) -> None:
    """Only what changed is painted again."""
    if button.text() != word:
        button.setText(word)
        button.setAccessibleName(f"{word}, {caption}")
        button.update()
    button.show_state(caption, color)


def allow(button: ActionButton, reason: str, tooltip: str = "") -> None:
    """Muted while there is a *reason* against it, which its tooltip then gives."""
    button.setEnabled(not reason)
    button.setToolTip(reason or tooltip)


def lay_out(page: QWidget, *lines: list[QWidget], rest: QWidget) -> None:
    """pages.rows() for a page that is a class of its own: rows of equal places, *rest* in the height that is left."""
    whole, grid = QVBoxLayout(page), QGridLayout()
    for y, line in enumerate(lines):
        for x, widget in enumerate(line):
            grid.addWidget(widget, y, x)
    for x in range(max(len(line) for line in lines)):
        grid.setColumnStretch(x, 1)
    whole.addLayout(grid)
    whole.addWidget(rest, 1)


def plain_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


class PlainMessageBox:
    """Questions and messages in the look of the full-screen window. They never read server-supplied text as HTML."""

    @staticmethod
    def _show(parent, title, text, buttons, default) -> QMessageBox.StandardButton:
        dialog = QDialog(parent)
        dialog.setWindowTitle(title)
        box = QDialogButtonBox(QDialogButtonBox.StandardButton(buttons.value))
        chosen: list[int] = []

        def clicked(button) -> None:
            chosen.append(box.standardButton(button).value)
            dialog.accept()
        box.clicked.connect(clicked)
        layout = QVBoxLayout(dialog)
        layout.addWidget(plain_label(text))
        layout.addWidget(box)
        if default != QMessageBox.StandardButton.NoButton:
            first = box.button(QDialogButtonBox.StandardButton(default.value))
            first.setDefault(True)
            first.setFocus()
        popups.ask(dialog)
        return QMessageBox.StandardButton(chosen[0]) if chosen else QMessageBox.StandardButton.Cancel

    @staticmethod
    def critical(parent, title, text, buttons=QMessageBox.StandardButton.Ok,
                 default=QMessageBox.StandardButton.NoButton):
        return PlainMessageBox._show(parent, title, text, buttons, default)

    information = critical

    @staticmethod
    def question(parent, title, text,
                 buttons=QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                 default=QMessageBox.StandardButton.No):
        return PlainMessageBox._show(parent, title, text, buttons, default)


# The list of profiles. Until 0.9.0 the Server Manager had a list of its own (profiles.merge()).
SFTP_PROFILES_FILE = "profiles.json"
SERVER_PROFILES_FILE = "server-profiles.json"


def default_profile_store(file_name: str = SFTP_PROFILES_FILE) -> ConnectionProfileStore:
    return ConnectionProfileStore(config_dir() / file_name)


def trust_unknown_host(parent: QWidget, error: UnknownHostKeyError) -> bool:
    answer = PlainMessageBox.question(
        parent,
        "Trust SSH server?",
        "Do you trust this server and do you want to add this server to known_hosts?\n\n"
        f"Server: {error.known_hosts_name}\n"
        f"Host key fingerprint: {error.key.get_fingerprint().hex(':')}",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    if answer != QMessageBox.StandardButton.Yes:
        PlainMessageBox.information(
            parent,
            "Server not trusted",
            "The server was not added to known_hosts. No connection was made.",
        )
        return False
    try:
        known_hosts = save_trusted_host_key(error)
    except (OSError, paramiko.SSHException, ValueError) as save_error:
        get_logger().error("Could not save host key", exc_info=True)
        PlainMessageBox.critical(parent, "Could not save host key", str(save_error))
        return False
    PlainMessageBox.information(
        parent,
        "Server trusted",
        f"Host key added to {private(known_hosts)}. Retrying connection.",
    )
    return True


class ErrorWatch(QObject):
    """Says when an error has been logged. The logger outlives the window: a handler left behind would signal a deleted
    object. It holds the watch weakly and goes with it, also when Python's garbage collector deleted the window before
    destroyed ran."""

    logged = pyqtSignal()

    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        watch = weakref.ref(self)

        def error_logged() -> None:
            alive = watch()
            if alive is None or sip.isdeleted(alive):
                # A new list: logging goes on through the one it walks now, so the next handler still gets the line
                logger = get_logger()
                logger.handlers = [item for item in logger.handlers if item is not handler]
            else:
                alive.logged.emit()
        handler = ErrorCallbackHandler(error_logged)
        get_logger().addHandler(handler)
        self.destroyed.connect(lambda _obj=None: get_logger().removeHandler(handler))


class TaskRunner(QThread):
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(
        self, operation: Callable[[], Any], parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.operation = operation

    def run(self) -> None:
        try:
            self.succeeded.emit(self.operation())
        except Exception as error:
            if is_connection_lost(error):
                # The server or the network dropped the session: not a fault of the app, so no ERROR.
                get_logger().warning("Connection lost: %s", str(error) or type(error).__name__)
            else:
                get_logger().error("Background task failed", exc_info=True)
            self.failed.emit(str(error) or type(error).__name__)
