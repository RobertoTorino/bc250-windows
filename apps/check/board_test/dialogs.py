# SPDX-License-Identifier: GPL-3.0-or-later
"""What opens over the window, in the template's look (core's full/popups.py) and with text to read from the couch: the
app's own dialogs, a text, a message, and the question before a test that loads the board, with its options."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence

from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QListWidget, QPlainTextEdit, QRadioButton,
    QTextBrowser, QVBoxLayout, QWidget,
)

from bc250_core import applog
from bc250_core.full import design, glyphs, popups
from bc250_core.full.pages import ActionButton
from bc250_core.widgets import accent, current_theme

TEXT_FONT, SHARE = 24, 0.92
_SIZED = {QTextBrowser: "QTextBrowser", QPlainTextEdit: "QPlainTextEdit", QListWidget: "QListWidget",
          QComboBox: "QComboBox"}


def _radio_style() -> str:
    """A radio button as large as the check boxes of popups.py."""
    side, line = popups.px(design.POPUP_GLYPH - 12), popups.px(3)
    round_ = side // 2 + line
    return (f"QRadioButton {{ font-size:{popups.px(design.POPUP_FONT)}px; spacing:{popups.px(20)}px; "
            f"min-height:{popups.px(design.POPUP_ROW)}px; }}"
            f"QRadioButton:focus {{ color:{accent()}; }}"
            f"QRadioButton::indicator {{ width:{side}px; height:{side}px; border:{line}px solid {current_theme().text}; "
            f"border-radius:{round_}px; background:transparent; }}"
            f"QRadioButton::indicator:checked {{ background:{accent()}; }}")


def show(dialog: QDialog, large: bool = True) -> int:
    """*dialog* over the darkened window. A *large* one takes most of it, for a report or a graph."""
    for kind, name in _SIZED.items():
        for widget in dialog.findChildren(kind):
            widget.setStyleSheet(f"{widget.styleSheet()} {name} {{ font-size:{popups.px(TEXT_FONT)}px; }}")
    for radio in dialog.findChildren(QRadioButton):
        radio.setStyleSheet(_radio_style())
    parent = dialog.parentWidget()
    window = parent.window() if parent is not None else None
    if hasattr(window, "moved"):
        for button in dialog.findChildren(ActionButton):            # the arrow keys move the focus here too
            button.moved.connect(window.moved)
    if large and parent is not None:
        size = parent.window().size()
        dialog.resize(round(size.width() * SHARE), round(size.height() * SHARE))
    return popups.ask(dialog)


def tell(window: QWidget, title: str, text: str) -> None:
    """A message with one button."""
    applog.shown(f"{title}: {text}", logging.WARNING)
    dialog = QDialog(window)
    dialog.setWindowTitle(title)
    label = QLabel()
    label.setTextFormat(label.textFormat().PlainText)
    label.setText(text)
    label.setWordWrap(True)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dialog.accept)
    layout = QVBoxLayout(dialog)
    layout.addWidget(label)
    layout.addWidget(buttons)
    popups.ask(dialog)


class TextDialog(QDialog):
    """A text of the app's own making. *link* gets the address of a link that is clicked; True closes the dialog."""

    def __init__(self, title: str, body: str, parent: QWidget | None = None,
                 link: Callable[[QUrl], bool] | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.view = QTextBrowser()
        self.view.setOpenLinks(False)
        self.view.setOpenExternalLinks(link is None)
        self.view.setHtml(body)
        if link is not None:
            self.view.anchorClicked.connect(lambda url: self.accept() if link(url) else None)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.accept)
        layout = QVBoxLayout(self)
        layout.addWidget(self.view, 1)
        layout.addWidget(buttons)


def holding(title: str, contents: QWidget, parent: QWidget | None = None) -> QDialog:
    """A dialog around *contents*, with a Close button."""
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dialog.accept)
    layout = QVBoxLayout(dialog)
    layout.addWidget(contents, 1)
    layout.addWidget(buttons)
    return dialog


def button(word: str, caption: str, tooltip: str = "") -> ActionButton:
    """The pages' button, at the scale of the window."""
    made = ActionButton(word, caption, tooltip)
    made.set_scale(popups.px(1000) / 1000)
    return made


class Choice(ActionButton):
    """A number to choose from a menu, which a controller can work too."""

    def __init__(self, caption: str, unit: str, values: Sequence[int], value: int, chosen: Callable[[int], None]) -> None:
        super().__init__(f"{value} {unit}", caption)
        self.unit, self.chosen = unit, chosen
        self.values, self.value = sorted({*values, value}), value
        self.set_scale(popups.px(1000) / 1000)
        self.clicked.connect(self.open_menu)

    def choose(self, value: int) -> None:
        self.value = value
        self.setText(f"{value} {self.unit}")
        self.chosen(value)

    def open_menu(self) -> None:
        menu = popups.Menu(self.window())
        for value in self.values:
            menu.add(glyphs.edit, f"{value} {self.unit}", lambda value=value: self.choose(value), on=value == self.value)
        menu.open_under(self)


class StartDialog(QDialog):
    """The question before a test that loads the board. *text* gives the title and the facts, which follow the options.
    Cancel has the focus, so a press too many starts nothing."""

    def __init__(self, text: Callable[[], tuple[str, str]], boxes: Sequence[QCheckBox], choices: Sequence[Choice],
                 changed, parent: QWidget) -> None:
        super().__init__(parent)
        self.text = text
        self.facts = QLabel()
        self.facts.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.addWidget(self.facts)
        for box in boxes:
            layout.addWidget(box)
        if choices:
            row = QHBoxLayout()
            for choice in choices:
                row.addWidget(choice)
            layout.addLayout(row)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        buttons.addButton("Start", QDialogButtonBox.ButtonRole.AcceptRole).setAutoDefault(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.setWindowTitle(text()[0])
        self.follow()
        changed.connect(self.follow)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setFocus()

    def follow(self) -> None:
        self.facts.setText(self.text()[1])
