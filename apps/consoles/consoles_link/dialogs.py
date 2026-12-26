# SPDX-License-Identifier: AGPL-3.0-or-later
"""What opens over the window: the look of the fields in it, a line to type in, and the PlayStation sign-in."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QUrl
from PyQt6.QtGui import QDesktopServices, QGuiApplication
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout,
                             QWidget)

from bc250_core import gaming
from bc250_core.full import design, popups
from bc250_core.theme import ring
from bc250_core.widgets import accent, current_theme

from . import psn

PRESSED = gaming.GREEN                      # a pressed button and trigger in the controller test


def field_style() -> str:
    """The fields of a dialog in the look of popups.py, a little smaller than its text, so that all of them fit."""
    theme, px = current_theme(), popups.px
    font, high = px(design.POPUP_CAPTION), px(44)
    edge = f"border:2px solid {ring(theme)}; background:{theme.window}; color:{theme.text};"
    return (f"QLabel, QCheckBox, QComboBox, QSpinBox, QPushButton {{ font-size:{font}px; }}"
            f"QComboBox, QSpinBox {{ {edge} border-radius:{px(8)}px; min-height:{high}px; padding:0 {px(12)}px; }}"
            f"QComboBox:focus, QSpinBox:focus {{ border-color:{accent()}; }}"
            f"QComboBox::drop-down {{ border:none; width:{px(34)}px; }}"
            f"QComboBox::down-arrow {{ image:url({gaming.ARROW}); width:{px(18)}px; }}"
            f"QComboBox QAbstractItemView {{ font-size:{font}px; background:{theme.alt}; color:{theme.text}; "
            f"selection-background-color:{accent()}; selection-color:{theme.accent_text}; }}"
            "QSpinBox::up-button, QSpinBox::down-button { width:0; border:none; }"
            f"QPushButton {{ min-width:{px(110)}px; min-height:{high}px; padding:0 {px(12)}px; }}"
            f"QGroupBox {{ font-size:{font}px; font-weight:700; border:none; margin-top:{px(40)}px; }}"
            f"QGroupBox::title {{ subcontrol-origin:margin; left:0; padding:0; color:{accent()}; }}"
            f"QProgressBar {{ font-size:{font}px; {edge} border-radius:{px(8)}px; min-height:{px(32)}px; "
            f"text-align:center; }}"
            f"QProgressBar::chunk {{ background:{PRESSED}; border-radius:{px(6)}px; }}")


def _words(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class LineDialog(QDialog):
    """One line to type in, with a *note* under it."""

    def __init__(self, title: str, text: str, note: str, parent: QWidget | None = None, secret: bool = False,
                 longest: int = 0) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.line = QLineEdit(text)
        if longest:
            self.line.setMaxLength(longest)
        if secret:
            self.line.setEchoMode(QLineEdit.EchoMode.Password)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay = QVBoxLayout(self)
        lay.addWidget(self.line)
        lay.addWidget(_words(note))
        lay.addWidget(buttons)
        self.line.setFocus()


class AccountDialog(QDialog):
    """The PlayStation sign-in in the browser, then the address it ends on, copied: the way to the PSN account ID.

    While the dialog is open it watches the clipboard (when it changes, and when the dialog has the focus again)
    and takes an address of the sign-in's redirect page with a code as soon as it is copied; anything else on the
    clipboard, and what was there when the dialog opened, is left alone. The sign-in itself stays in the user's
    browser: an embedded one would have the password typed into this app."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        clipboard = QGuiApplication.clipboard()
        self._before = clipboard.text()
        self._watching = True
        clipboard.dataChanged.connect(self._clipboard)
        self.setWindowTitle("Find your account ID")
        self.url = psn.login_url()
        open_button = QPushButton("Open the PlayStation sign-in")
        open_button.setToolTip("Opens the PlayStation sign-in page in your browser")
        open_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(self.url, QUrl.ParsingMode.StrictMode)))
        copy_button = QPushButton("Copy the link")
        copy_button.setToolTip("For a browser on another device")
        copy_button.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.url))
        self.redirect_edit = QLineEdit()
        self.redirect_edit.setPlaceholderText("https://remoteplay.dl.playstation.net/remoteplay/redirect?code=…")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Get account ID")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        row = QHBoxLayout()
        row.addWidget(open_button)
        row.addWidget(copy_button)
        row.addStretch(1)
        lay = QVBoxLayout(self)
        lay.addWidget(_words("1. Sign in with the PSN account you use on the console, on the official PlayStation "
                             "page."))
        lay.addLayout(row)
        lay.addWidget(_words("2. The sign-in then shows a page that only says \"redirect\". Copy that page's address "
                             "from the address bar. The app takes it from there by itself. You can also paste it here."))
        lay.addWidget(self.redirect_edit)
        lay.addWidget(_words("The app sends the code in that address to PSN once, to read your account ID, and keeps "
                             "only the ID. The code works for a few minutes."))
        lay.addWidget(buttons)
        open_button.setFocus()

    def _clipboard(self) -> None:
        if not self._watching:
            return
        text = QGuiApplication.clipboard().text().strip()
        if text == self._before or not text.startswith(psn.REDIRECT_URI) or "code=" not in text:
            return
        self.redirect_edit.setText(text)
        self.accept()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            self._clipboard()

    def done(self, result: int) -> None:
        if self._watching:
            self._watching = False
            QGuiApplication.clipboard().dataChanged.disconnect(self._clipboard)
        super().done(result)
