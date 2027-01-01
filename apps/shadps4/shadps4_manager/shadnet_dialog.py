# SPDX-License-Identifier: GPL-3.0-or-later
"""The shadNet account window: which of shadPS4's users signs in, with which account on which server; creating an
account and trying a sign-in (off the GUI thread); saving it all in shadPS4's own files, from where shadPS4 signs in
when a game starts."""

from __future__ import annotations

import logging
from pathlib import Path

from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QVBoxLayout, QWidget)

from bc250_core import applog, window_title
from bc250_core.full import design, popups
from bc250_core.theme import ring
from bc250_core.updates import UpdateChecker, failure_text
from bc250_core.widgets import accent, current_theme, hint_label

from . import APP_ID, shadnet, style, userdata

SHADNET_PAGE = "https://github.com/shadps4-emu/shadNet"


def _fields() -> str:
    """The fields and buttons in the look of popups.py, a little smaller than its text, so that all of them fit."""
    theme, px = current_theme(), popups.px
    font, high = px(design.POPUP_CAPTION), px(48)
    edge = f"border:2px solid {ring(theme)}; background:{theme.window}; color:{theme.text};"
    return (f"QLabel, QCheckBox, QLineEdit, QComboBox, QPushButton {{ font-size:{font}px; }}"
            f"QLineEdit, QComboBox {{ {edge} border-radius:{px(8)}px; min-height:{high}px; padding:0 {px(12)}px; }}"
            f"QLineEdit:focus, QComboBox:focus {{ border-color:{accent()}; }}"
            f"QComboBox::drop-down {{ border:none; width:{px(34)}px; }}"
            f"QComboBox::down-arrow {{ image:url({style.ARROW}); width:{px(18)}px; }}"
            f"QComboBox QAbstractItemView {{ font-size:{font}px; background:{theme.alt}; color:{theme.text}; "
            f"selection-background-color:{accent()}; selection-color:{theme.accent_text}; }}"
            f"QPushButton {{ min-width:{px(150)}px; min-height:{high}px; padding:0 {px(16)}px; }}")


class ShadNetDialog(QDialog):
    def __init__(self, shad_home: Path, config: dict, users: list[userdata.User], parent: QWidget | None = None,
                 connect: shadnet.Connect = shadnet._connect, running=userdata.shadps4_running):
        """*connect*: opens the connection to the server, *running*: whether shadPS4 runs (tests pass fakes)."""
        super().__init__(parent)
        self.setWindowTitle(window_title("shadNet"))
        self.shad_home = shad_home
        self.users = users
        self.connect = connect
        self.running = running
        self.worker = UpdateChecker(self)
        self.worker.finished.connect(self._done)
        self.worker.failed.connect(self._worker_failed)

        self.use = QCheckBox("Sign in to shadNet when a game starts")
        self.server = QLineEdit(userdata.shadnet_server(config))
        self.server.setPlaceholderText(shadnet.DEFAULT_SERVER)
        self.user = QComboBox()
        for n, user in enumerate(users, start=1):
            self.user.addItem(f"{user.name} (player {n})", user.user_id)
        self.npid = QLineEdit()
        self.npid.setMaxLength(16)
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.email = QLineEdit()
        self.key = QLineEdit()
        self.key.setPlaceholderText("only when the server asks for one")
        form = QFormLayout()
        form.addRow("Server", self.server)
        form.addRow("shadPS4 user", self.user)
        form.addRow("shadNet name", self.npid)
        form.addRow("Password", self.password)
        form.addRow("Email", self.email)
        form.addRow("Registration key", self.key)

        self.create_button = QPushButton("Create account")
        self.create_button.setToolTip("Create this account on the server. It needs your email address")
        self.create_button.clicked.connect(self.on_create)
        self.try_button = QPushButton("Try sign-in")
        self.try_button.setToolTip("Check this name and password. The app signs in to the server once and out again")
        self.try_button.clicked.connect(self.on_try)
        self.save_button = QPushButton("Save")
        self.save_button.setToolTip("Keep these settings in shadPS4's own files")
        self.save_button.clicked.connect(self.on_save)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        for button in (self.create_button, self.try_button):
            buttons.addWidget(button)
        buttons.addStretch(1)
        buttons.addWidget(cancel)
        buttons.addWidget(self.save_button)

        self.result_label = QLabel()
        self.result_label.setWordWrap(True)
        body = QWidget()                    # its own style: the dialog's belongs to popups.py
        body.setStyleSheet(_fields())
        outer, lay = QVBoxLayout(self), QVBoxLayout(body)
        outer.addWidget(body)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(popups.px(14))
        lay.addWidget(hint_label(
            "shadNet is shadPS4's online service. It has online trophies, friends and online play in the games it "
            "supports. shadPS4 signs in by itself when a game starts. No account yet? Fill in a name, a password "
            f"and your email. Then press Create account. {style.link(self, SHADNET_PAGE, 'About shadNet')}"))
        lay.addWidget(self.use)
        lay.addLayout(form)
        lay.addWidget(hint_label(
            "shadPS4 keeps the password as plain text in its users.json. shadNet sends it over the network "
            "unencrypted. Use a password you use nowhere else."))
        lay.addWidget(self.result_label)
        lay.addLayout(buttons)

        self.user.currentIndexChanged.connect(self._show_user)
        self.use.toggled.connect(self._update_buttons)
        for field in (self.server, self.npid, self.password, self.email):
            field.textChanged.connect(self._update_buttons)
        # The user that has an account, else player 1.
        start = next((n for n, u in enumerate(users) if u.npid), 0)
        self.user.setCurrentIndex(start)
        self._show_user()

    def chosen(self) -> userdata.User | None:
        return self.users[self.user.currentIndex()] if self.users else None

    def _show_user(self) -> None:
        user = self.chosen()
        self.use.setChecked(bool(user and user.shadnet))
        self.npid.setText(user.npid if user else "")
        self.password.setText(user.password if user else "")
        self.email.setText(user.email if user else "")
        self._update_buttons()

    def _account(self) -> tuple[shadnet.Server, str, str]:
        """The server, name and password, checked; ShadNetError with what is wrong."""
        server = shadnet.parse_server(self.server.text() or shadnet.DEFAULT_SERVER)
        npid = self.npid.text().strip()
        if why := shadnet.check_npid(npid):
            raise shadnet.ShadNetError(why)
        if not self.password.text():
            raise shadnet.ShadNetError("Fill in the password.")
        return server, npid, self.password.text()

    def _update_buttons(self) -> None:
        idle = not self.worker.running
        account = bool(self.npid.text().strip() and self.password.text())
        self.create_button.setEnabled(idle and account and bool(self.email.text().strip()))
        self.try_button.setEnabled(idle and account)
        self.save_button.setEnabled(idle and bool(self.users) and (account or not self.use.isChecked()))

    def _say(self, text: str, ok: bool = True, kind: str = applog.RESULT) -> None:
        self._log(text, ok, kind)
        self.result_label.setText(text)
        self.result_label.setStyleSheet("" if ok else f"color:{style.BAD};")

    def _log(self, text: str, ok: bool, kind: str) -> None:
        """What the window says, in the app's log. The account's name and what was typed are never written."""
        for field in (self.npid, self.email, self.password, self.key):
            typed = field.text().strip()
            if len(typed) > 2:
                text = text.replace(typed, "the account")
        applog.logger(APP_ID).log(logging.INFO if ok else logging.ERROR, "%s", text, extra={"kind": kind})

    def _start(self, text: str, job) -> None:
        if self.worker.start(job):
            self._say(text, kind=applog.ACTION)
            self._update_buttons()

    def _worker_failed(self, error: BaseException) -> None:
        """worker's job raised (in the app's log): said through _done's failure path."""
        self._done((False, failure_text(error)))

    def _done(self, result: tuple[bool, str]) -> None:
        ok, message = result
        self._say(message, ok)
        self._update_buttons()

    def on_create(self) -> None:
        try:
            server, npid, password = self._account()
        except shadnet.ShadNetError as error:
            self._say(str(error), False)
            return
        email, key, connect = self.email.text().strip(), self.key.text().strip(), self.connect

        def job() -> tuple[bool, str]:
            try:
                shadnet.create_account(server, npid, password, email, key, connect)
            except shadnet.ShadNetError as error:
                return False, str(error)
            return True, f"The account {npid} was created on {server}. Press Save to use it."
        self._start(f"Creating {npid} on {server}…", job)

    def on_try(self) -> None:
        try:
            server, npid, password = self._account()
        except shadnet.ShadNetError as error:
            self._say(str(error), False)
            return
        connect = self.connect

        def job() -> tuple[bool, str]:
            try:
                shadnet.try_sign_in(server, npid, password, connect)
            except shadnet.ShadNetError as error:
                return False, str(error)
            return True, f"{npid} signed in to {server}."
        self._start(f"Signing in to {server}…", job)

    def on_save(self) -> None:
        user = self.chosen()
        if user is None:
            return
        on = self.use.isChecked()
        try:
            server = shadnet.parse_server(self.server.text() or shadnet.DEFAULT_SERVER)
            if on and (why := shadnet.check_npid(self.npid.text().strip())):
                raise shadnet.ShadNetError(why)
        except shadnet.ShadNetError as error:
            self._say(str(error), False)
            return
        if self.running():
            self._say("shadPS4 is running. Close it first. It writes its own settings back when it ends.", False)
            return
        try:
            userdata.save_shadnet(self.shad_home, user.user_id, self.npid.text().strip(), self.password.text(),
                                  self.email.text().strip(), on, str(server))
        except userdata.UserDataError as error:
            self._say(str(error), False)
            return
        self.accept()

    def done(self, code: int) -> None:
        self.worker.stop()
        super().done(code)
