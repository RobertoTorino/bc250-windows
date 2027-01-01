# SPDX-License-Identifier: GPL-3.0-or-later
"""The Connection page: the host, the port, the user, the password and the key, each a button that opens its own line to
type in, over the list of saved profiles. The Files page and the Server page both connect with these. A password is
kept only while the app runs."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QIntValidator
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QLabel, QLineEdit, QTableWidgetItem, QVBoxLayout,
                             QWidget)

from bc250_core import applog, presses
from bc250_core.full import popups
from bc250_core.full.pages import Table
from bc250_core.platform import private

from .app_logging import get_logger
from .common import PlainMessageBox, allow, lay_out, make_button, plain_label, show_button
from .connection import validate_password_requirements
from .profiles import ConnectionProfile, ConnectionProfileStore, merge

PASSWORD_RULES = "A good password has 8 characters, 1 capital letter, 1 number and 1 special character."
KEY_FIRST = "A password is less secure than an SSH key."
NOT_SET = "Not set"
UNREADABLE = "The saved profiles could not be read. The log says why."


class LineDialog(QDialog):
    """One line to type in, with a *note* under it that may follow what is typed."""

    def __init__(self, title: str, text: str, note: Callable[[str], str], parent: QWidget | None = None,
                 secret: bool = False) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.line = QLineEdit(text)
        if secret:
            self.line.setEchoMode(QLineEdit.EchoMode.Password)
        self.note: QLabel = plain_label(note(text))
        self.note.setVisible(bool(self.note.text()))
        self.note.setMinimumHeight(popups.px(84))           # two lines, so the dialog keeps its size
        self.line.textChanged.connect(lambda typed: self.note.setText(note(typed)))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.line)
        layout.addWidget(self.note)
        layout.addWidget(buttons)
        self.line.setFocus()


class ConnectionPage(QWidget):
    changed = pyqtSignal()
    said = pyqtSignal(str)

    def __init__(self, store: ConnectionProfileStore, old: ConnectionProfileStore | None = None,
                 ask: Callable[[QDialog], int] = popups.ask) -> None:
        """*old*: the Server Manager's own list of an earlier version."""
        super().__init__()
        self.store, self.ask = store, ask
        self.host, self.port, self.username, self.password, self.key_filename = "", 22, "", "", ""
        self.name = ""                                      # of the profile the details came from
        self.profiles: list[ConnectionProfile] = []
        self.problem = ""                                   # why the list of profiles is empty
        self.host_button = make_button(NOT_SET, "Host", self.type_host)
        self.port_button = make_button("22", "Port", self.type_port)
        self.user_button = make_button(NOT_SET, "User", self.type_user)
        self.password_button = make_button(NOT_SET, "Password", self.type_password)
        self.key_button = make_button(NOT_SET, "Private key", self.open_key_menu)
        for button in (self.host_button, self.port_button, self.user_button, self.password_button, self.key_button):
            presses.named(button, button.caption)       # their words are the user's own details
        self.save_button = make_button("Save profile", "Never the password", self.save_profile)
        self.delete_button = make_button("Delete profile", "Asks first", self.delete_profile)
        self.table = Table(("Saved profile", "Host", "Port", "User", "Private key"), wide=0)
        self.table.setMinimumHeight(1)
        self.table.activated.connect(lambda index: self.use(index.row()))
        self.table.itemSelectionChanged.connect(self.show_buttons)
        lay_out(self, [self.host_button, self.port_button, self.user_button, self.password_button, self.key_button],
                [self.save_button, self.delete_button], rest=self.table)
        if old is not None:
            try:
                merge(store, old)
            except (OSError, ValueError) as error:
                get_logger().error("Could not take over the Server Manager's profiles: %s", error)
        self.read_profiles()
        self.show_buttons()

    # ------------------------------------------------------------------ the details
    def values(self) -> tuple[str, int, str, str, str]:
        return self.host, self.port, self.username, self.password, self.key_filename

    @property
    def label(self) -> str:
        """What the Connect buttons say they connect to."""
        return self.name or self.host

    def set_details(self, **details: object) -> None:
        """Another detail by hand: it is no longer the saved profile."""
        for key, value in details.items():
            if value != getattr(self, key):
                setattr(self, key, value)
                if key != "password":
                    self.name = ""
        self.show_buttons()
        self.changed.emit()

    def show_buttons(self) -> None:
        show_button(self.host_button, self.host or NOT_SET, "Host")
        show_button(self.port_button, str(self.port), "Port")
        show_button(self.user_button, self.username or NOT_SET, "User")
        show_button(self.password_button, "Set" if self.password else NOT_SET,
                    "Password of the key" if self.key_filename else "Password")
        self.password_button.setToolTip("The app keeps the password only while the app is open. It never saves it. "
                                        "With a private key, this is the key's passphrase.")
        show_button(self.key_button, Path(self.key_filename).name or NOT_SET, "Private key")
        self.key_button.setToolTip(private(self.key_filename)
                                   or "Without one, the app uses your SSH agent and your default keys.")
        allow(self.save_button, "" if self.host and self.username else "Fill in a host and a user first.",
              "Saves the host, the port, the user and the key's path")
        allow(self.delete_button, "" if self.chosen() else "Choose a profile in the list.")

    def _type(self, title: str, text: str, note: Callable[[str], str] = lambda _typed: "", secret: bool = False,
              number: bool = False) -> str | None:
        dialog = LineDialog(title, text, note, self, secret)
        if number:
            dialog.line.setValidator(QIntValidator(1, 65535, dialog))
        return dialog.line.text() if self.ask(dialog) == QDialog.DialogCode.Accepted else None

    def type_host(self) -> None:
        text = self._type("Host", self.host, lambda _typed: "Its address, such as 192.168.1.20, or its name.")
        if text is not None:
            self.set_details(host=text.strip())

    def type_port(self) -> None:
        text = self._type("Port", str(self.port), lambda _typed: "SSH uses 22, unless the host is set to another port.",
                          number=True)
        if text and 1 <= int(text) <= 65535:
            self.set_details(port=int(text))

    def type_user(self) -> None:
        text = self._type("User", self.username, lambda _typed: "Your account's name on the host.")
        if text is not None:
            self.set_details(username=text.strip())

    def password_note(self, typed: str) -> str:
        if self.key_filename:
            return "The passphrase of the private key. Leave it empty when the key has none."
        if not typed:
            return f"{PASSWORD_RULES} {KEY_FIRST}"
        valid, message = validate_password_requirements(typed)
        if valid:
            return f"The password meets the rules. {KEY_FIRST}"
        missing = message.partition("(")[0].removeprefix("Password must have: ").replace("at least ", "").strip()
        return f"Missing: {missing}. {KEY_FIRST}"

    def type_password(self) -> None:
        text = self._type("Passphrase of the key" if self.key_filename else "Password", self.password,
                          self.password_note, secret=True)
        if text is not None:
            self.set_details(password=text)

    def open_key_menu(self) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        menu.add(None, "Choose a file…", self.choose_key)
        menu.add(None, "Type the path…", self.type_key)
        if self.key_filename:
            menu.add(None, "No key", lambda: self.set_details(key_filename=""))
        menu.open_under(self.key_button)
        return menu

    def choose_key(self) -> None:
        filename, _filter = QFileDialog.getOpenFileName(self, "Private key", str(Path.home() / ".ssh"))
        if filename:
            self.set_details(key_filename=filename)

    def type_key(self) -> None:
        text = self._type("Private key", private(self.key_filename),
                          lambda _typed: "The full path, such as C:\\Users\\you\\.ssh\\id_ed25519.")
        if text is not None and text.strip() != private(self.key_filename):
            self.set_details(key_filename=text.strip())

    # ------------------------------------------------------------------ the profiles
    def read_profiles(self) -> None:
        self.problem = ""
        try:
            self.profiles = sorted(self.store.list_profiles(), key=lambda profile: profile.name.casefold())
        except (OSError, ValueError) as error:
            get_logger().error("Could not read profiles: %s", error)
            self.profiles, self.problem = [], UNREADABLE
        self.table.setRowCount(len(self.profiles))
        for y, profile in enumerate(self.profiles):
            for x, text in enumerate((profile.name, profile.host, str(profile.port), profile.username,
                                      private(profile.key_filename))):
                self.table.setItem(y, x, QTableWidgetItem(text))
        if self.profiles:
            self.table.selectRow(next((y for y, profile in enumerate(self.profiles) if profile.name == self.name), 0))

    def chosen(self) -> ConnectionProfile | None:
        row = self.table.currentRow()
        return self.profiles[row] if 0 <= row < len(self.profiles) else None

    def use(self, row: int) -> None:
        if not 0 <= row < len(self.profiles):
            return
        profile = self.profiles[row]
        self.host, self.port, self.username = profile.host, profile.port, profile.username
        self.key_filename, self.password, self.name = profile.key_filename, "", profile.name
        self.show_buttons()
        self.changed.emit()
        self.said.emit(f"{profile.name} is filled in. Connect is on the Files page and on the Server page.")

    def save_profile(self) -> None:
        if not self.save_button.isEnabled():
            return
        name = self._type("Save profile", self.name or self.host, lambda _typed: "If the name is in the list already, "
                                                                                 "that profile gets these details.")
        if not (name := (name or "").strip()):
            return
        try:
            self.store.save(ConnectionProfile(name, self.host, self.port, self.username, self.key_filename))
        except (OSError, ValueError) as error:
            get_logger().error("Could not save profile: %s", error)
            PlainMessageBox.critical(self, "Could not save profile", private(str(error)))
            return
        applog.change("A profile is saved.")            # never its name, its host or its user
        self.name = name
        self.read_profiles()
        self.show_buttons()
        self.changed.emit()

    def delete_profile(self) -> None:
        profile = self.chosen()
        if profile is None or not popups.confirm(self, f"Delete {profile.name}?", "Only the saved profile goes. The "
                                                 "host and the key stay as they are.", "Delete"):
            return
        try:
            self.store.delete(profile.name)
        except (OSError, ValueError) as error:
            get_logger().error("Could not delete profile: %s", error)
            PlainMessageBox.critical(self, "Could not delete profile", private(str(error)))
            return
        applog.change("A profile is deleted.")
        if self.name == profile.name:
            self.name = ""
        self.read_profiles()
        self.show_buttons()
        self.changed.emit()
