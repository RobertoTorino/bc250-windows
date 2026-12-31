# SPDX-License-Identifier: GPL-3.0-or-later
"""Every button that is pressed and every entry of a menu that is chosen, in the app's log (owner, 31-12-2026): what
the user did just before something went wrong. core's create_app() switches it on, so an app does nothing for it.

A widget is followed from its first look on, which Qt says with a Polish event; widgets.py's WheelGuard sees it, so
there is no filter of its own and nothing runs between two presses. The line comes before what the button does, so it
is there too when that goes wrong.

Only the words on the button are written, never what was typed. A button whose words are somebody's data, such as a
host, has another name for the log: named(button, "Host"). In an app with private_messages the line under the word
stays out."""

from __future__ import annotations

import html
import re

from PyQt6.QtCore import QObject, pyqtSlot
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QAbstractButton, QLabel, QMenu, QWidget

from . import applog

NAME, FOLLOWED = "log_name", "log_followed"         # properties of a widget
_follower: _Follower | None = None


def named(widget: QWidget, name: str) -> None:
    """*name* for the log, in place of the words on *widget*; for a menu, in place of the words of each entry."""
    widget.setProperty(NAME, name)


def words(text: str) -> str:
    """One line, without the & of a shortcut key."""
    return " ".join(re.sub(r"&(\S)", r"\1", text).split())


def name_of(widget: QWidget) -> str:
    """What the log calls *widget*: its own name for it, its words, or what its tooltip says before the colon."""
    if own := widget.property(NAME):
        return str(own)
    text = widget.text() if callable(getattr(widget, "text", None)) else ""
    under = getattr(widget, "caption", "")              # a button's own words, or the label of a pill
    under = under.text() if isinstance(under, QLabel) else under if isinstance(under, str) else ""
    if text and applog.keeps_messages_out():
        under = ""
    found = ", ".join(part for part in (words(text), words(under)) if part)
    tip = html.unescape(re.sub(r"<[^>]*>", "", widget.toolTip().split("</p>")[0]))       # its title, when it has one
    return (found or words(widget.accessibleName()) or words(re.split(r":\s|\n|\. ", tip)[0])
            or f"a button without a name ({type(widget).__name__})")


class _Follower(QObject):
    """Holds no widget: Qt says which one sent the signal."""

    @pyqtSlot()
    def pressed(self) -> None:
        button = self.sender()
        if isinstance(button, QWidget):
            turned = isinstance(button, QAbstractButton) and button.isCheckable() and not button.autoExclusive()
            state = "" if not turned else ", off" if button.isChecked() else ", on"     # what the press makes of it
            applog.action(f"Pressed: {name_of(button)}{state}")

    @pyqtSlot(QAction)
    def chosen(self, action: QAction) -> None:
        menu = self.sender()
        if isinstance(menu, QMenu) and action in menu.actions():        # the menu above it says the same
            applog.action(f"Chosen: {menu.property(NAME) or words(action.text()) or 'an entry without a name'}")


def follow(widget: QWidget) -> None:
    """The log has each press of *widget* from now on: a button, a menu, or a pill with a pressed signal."""
    global _follower
    if widget.property(FOLLOWED):
        return
    widget.setProperty(FOLLOWED, True)
    if _follower is None:
        _follower = _Follower()
    if isinstance(widget, QMenu):
        widget.triggered.connect(_follower.chosen)
    else:
        widget.pressed.connect(_follower.pressed)
