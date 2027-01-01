# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, in core's full-screen template (owner, 22-12-2026): the length, New and Copy as buttons, and the password
in large type under them.

The password is in this window and nowhere else: no file, no setting, no log. Copy puts it on the clipboard for
CLIPBOARD_SECONDS, marked with Windows' formats that keep it out of the clipboard history and the cloud clipboard. Then
the app takes it off again, as it does when a new password is made and when the window closes."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QMimeData, Qt, QTimer
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QLabel

from bc250_core import SUITE_MANUAL_URL, applog
from bc250_core.full.pages import ActionButton, Page, PagedWindow, StateButton, rows
from bc250_core.full.view import InfoSymbol
from bc250_core.theme import ring
from bc250_core.widgets import about, accent, current_theme, fixed_family

from . import APP_NAME, INFO, __version__
from .generator import LONG, SHORT, Generator

PASSWORD_FONT = 110                             # px at full size: 15 characters stay well inside the window
WIKI_URL = f"{SUITE_MANUAL_URL}apps/password/"
CLIPBOARD_SECONDS = 60
# Windows' registered clipboard formats for a secret ("Cloud Clipboard and Clipboard History Formats" in Microsoft's
# clipboard formats page): the first keeps the item out of the history and the sync to other devices with any data,
# the two others each with a serialized DWORD of zero. Qt names a raw Windows format by this MIME type.
WINDOWS_FORMAT = 'application/x-qt-windows-mime;value="{}"'
SECRET_FORMATS = {
    WINDOWS_FORMAT.format("ExcludeClipboardContentFromMonitorProcessing"): (0).to_bytes(4, "little"),
    WINDOWS_FORMAT.format("CanIncludeInClipboardHistory"): (0).to_bytes(4, "little"),
    WINDOWS_FORMAT.format("CanUploadToCloudClipboard"): (0).to_bytes(4, "little"),
}
STANDARD = (f"The rules meet the minimum of NIST SP 800-63B and OWASP. NIST accepts {SHORT} characters only for an "
            f"account that also has a second sign-in step. It asks for {LONG} characters where the password is the "
            "only step.")
ABOUT = (f"Makes a random password of {SHORT} or {LONG} characters. It has at least one capital letter, one small "
         "letter, one number and one special character.<br><br>The app keeps the password <b>nowhere</b>. It is not in "
         "a file, a setting or a log. A new password replaces it. Closing the app ends it for good.<br><br>"
         f"<b>Copy</b> puts it on the clipboard for {CLIPBOARD_SECONDS} seconds, so you can paste it where you keep "
         "your passwords. Then the app takes it off the clipboard.<br><br>" + STANDARD
         + " The special characters are OWASP's list of password special characters, without the space.<br><br>"
         f"<a href='{WIKI_URL}'>{APP_NAME} in the wiki</a>")
HINT = "The app keeps the password nowhere. Store it yourself before you make a new one or close the app."


class MainWindow(PagedWindow):
    FULL_WIDTH = 1880

    def __init__(self) -> None:
        super().__init__(INFO, WIKI_URL)
        self.generator = Generator()
        self.password, self.length = "", SHORT
        self._copied = ""               # what Copy put on the clipboard, until the app clears it
        self.seconds_left = 0
        self.timer = QTimer(self)       # runs only while the password is on the clipboard
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.count_down)

        self.length_buttons: dict[int, StateButton] = {}
        for length, where in ((SHORT, "With a second sign-in step"), (LONG, "The password is the only step")):
            button = StateButton(f"{length} characters", where,
                                 f"Makes a new password of {length} characters. The one shown now is gone for good.")
            button.clicked.connect(lambda _checked=False, length=length: self.another(length))
            self.length_buttons[length] = button
        self.new_button = ActionButton("New", "This one is gone for good", "Makes another password of the same length.")
        self.new_button.clicked.connect(lambda: self.another(self.length))
        self.copy_button = StateButton("Copy", "", f"Puts the password on the clipboard for {CLIPBOARD_SECONDS} "
                                                   "seconds, so you can paste it where you keep your passwords.")
        self.copy_button.clicked.connect(lambda: self.copy())

        self.password_label = QLabel()
        self.password_label.setTextFormat(Qt.TextFormat.PlainText)       # a password may hold <, > and &
        self.password_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.password_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.password_label.setAccessibleName("The password")
        self.password_label.setMinimumHeight(1)
        self.set_pages(Page("Password", [InfoSymbol(about(APP_NAME, __version__, ABOUT))],
                            rows((*self.length_buttons.values(), self.new_button, self.copy_button),
                                 rest=self.password_label), HINT))
        self.new_password()

    def rescale(self, px: Callable[[int], int]) -> None:
        super().rescale(px)
        theme = current_theme()
        self.password_label.setStyleSheet(
            f"QLabel {{ font-family:'{fixed_family()}'; font-size:{px(PASSWORD_FONT)}px; font-weight:700; "
            f"letter-spacing:{px(10)}px; background:{theme.button_low}; color:{theme.text}; "
            f"border:2px solid {ring(theme)}; border-radius:{px(18)}px; }}")

    def another(self, length: int) -> None:
        """A button asks for a new password. The log has that it was asked, never the password or its length."""
        applog.action("New password")
        self.new_password(length)

    def new_password(self, length: int = SHORT) -> None:
        """A new password of *length* characters in the window; the one before it leaves the clipboard too."""
        self.clear_clipboard()
        self.length = length
        self.password = self.generator.new(length)
        self.password_label.setText(self.password)
        for size, button in self.length_buttons.items():
            button.show_state(button.caption, accent() if size == length else None)

    def copy(self) -> None:
        """The password on the clipboard, marked as a secret, for CLIPBOARD_SECONDS."""
        data = QMimeData()
        data.setText(self.password)
        for name, value in SECRET_FORMATS.items():
            data.setData(name, value)
        QGuiApplication.clipboard().setMimeData(data)
        self._copied = self.password
        applog.action("Copy")
        self.seconds_left = CLIPBOARD_SECONDS
        self.timer.start()
        self._show_clipboard()

    def count_down(self) -> None:
        """A second of the clipboard's time; at the end, or when something else was copied, the countdown stops."""
        self.seconds_left -= 1
        if self.seconds_left <= 0 or not self.holds_clipboard():
            self.clear_clipboard()
        else:
            self._show_clipboard()

    def holds_clipboard(self) -> bool:
        """Whether the clipboard still holds the password Copy put there."""
        if not self._copied:
            return False
        clipboard = QGuiApplication.clipboard()
        return clipboard.ownsClipboard() or clipboard.text() == self._copied

    def clear_clipboard(self) -> None:
        """Takes the password off the clipboard. What you copied elsewhere since stays."""
        if self.holds_clipboard():
            QGuiApplication.clipboard().clear()
            applog.result("The password is off the clipboard.")
        self._copied = ""
        self.seconds_left = 0
        self.timer.stop()
        self._show_clipboard()

    def _show_clipboard(self) -> None:
        if self.seconds_left > 0:
            self.copy_button.show_state(f"On the clipboard, {self.seconds_left} s left", accent())
        else:
            self.copy_button.show_state(f"For {CLIPBOARD_SECONDS} seconds", None)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """Closing ends the password: off the clipboard, out of the window."""
        self.clear_clipboard()
        self.password = ""
        self.password_label.clear()
        super().closeEvent(event)
