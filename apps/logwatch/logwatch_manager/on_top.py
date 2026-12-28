# SPDX-License-Identifier: GPL-3.0-or-later
"""A message on top of the portal or an app of the suite. They fill the screen, and Windows holds its own messages back
then. It takes no focus and no press. Over a game it never shows: the message waits (notify.py)."""

from __future__ import annotations

import ctypes
import os
import re
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from bc250_core.full import design, glyphs
from bc250_core.platform import SUITE, local_data
from bc250_core.theme import ORANGE
from bc250_core.widgets import accent, current_theme

HEIGHT = 1080                           # the screen the sizes below are for
TITLE, LINE, GLYPH, BOTTOM = 34, 28, 60, 100
# The suite's programs that show a console's game over the whole screen
GAMES = ("win-console-link", "win-console-linkb")


def is_ours(program: str, home: str) -> bool:
    """Whether *program* is the portal or an app of the suite: <home>\\<suite>\\<app>\\app\\<name>.exe. An emulator and
    a game are somewhere else."""
    found = re.fullmatch(re.escape(rf"{home}\{SUITE}") + r"\\([^\\]+)\\app\\[^\\]+\.exe", program, re.IGNORECASE)
    return bool(found) and found[1].lower() not in GAMES


def in_front() -> str:
    """The program of the window in front; "" when Windows does not say."""
    if sys.platform != "win32":
        return ""
    from ctypes import wintypes as w
    user, kernel = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    user.GetForegroundWindow.restype = kernel.OpenProcess.restype = w.HANDLE
    user.GetWindowThreadProcessId.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
    kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    kernel.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    pid, size, name = w.DWORD(), w.DWORD(1024), ctypes.create_unicode_buffer(1024)
    user.GetWindowThreadProcessId(user.GetForegroundWindow(), ctypes.byref(pid))
    process = kernel.OpenProcess(0x1000, False, pid.value)              # PROCESS_QUERY_LIMITED_INFORMATION
    if not process:
        return ""
    try:
        return name.value if kernel.QueryFullProcessImageNameW(process, 0, name, ctypes.byref(size)) else ""
    finally:
        kernel.CloseHandle(process)


def ours_in_front() -> bool:
    return is_ours(in_front(), os.path.normpath(str(local_data())))


class Message(QWidget):
    def __init__(self, title: str, line: str, screen=None) -> None:
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
                         | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        area = (screen or QApplication.primaryScreen()).geometry()
        scale = area.height() / HEIGHT

        def px(size: float) -> int:
            return round(size * scale)
        panel, sign = QFrame(), QLabel()
        panel.setObjectName("message")
        panel.setStyleSheet(f"#message {{ background:#000000; border:{max(2, px(3))}px solid {accent()}; "
                            f"border-radius:{px(design.SYMBOL_RADIUS)}px; }}")
        sign.setPixmap(glyphs.icon(glyphs.log, accent()).pixmap(px(GLYPH), px(GLYPH)))
        sign.setStyleSheet("background:transparent;")
        whole, row, words = QVBoxLayout(self), QHBoxLayout(panel), QVBoxLayout()
        whole.setContentsMargins(0, 0, 0, 0)
        whole.addWidget(panel)
        row.setContentsMargins(px(32), px(22), px(40), px(22))
        row.setSpacing(px(26))
        row.addWidget(sign)
        row.addLayout(words, 1)
        words.setSpacing(px(4))
        self.labels = []
        for text, size, weight, color in ((title, TITLE, 800, current_theme().text), (line, LINE, 600, ORANGE)):
            label = QLabel(text)
            label.setTextFormat(Qt.TextFormat.PlainText)            # a line of a log is no markup
            label.setStyleSheet(f"background:transparent; color:{color}; font-size:{px(size)}px; font-weight:{weight};")
            label.ensurePolished()
            most = area.width() * 2 // 3
            if label.sizeHint().width() > most:
                label.setWordWrap(True)
                label.setFixedWidth(most)
            words.addWidget(label)
            self.labels.append(label)
        self.adjustSize()
        self.move(area.x() + (area.width() - self.width()) // 2, area.y() + area.height() - self.height() - px(BOTTOM))


_shown: list[Message] = []              # kept while it shows


def show(title: str, line: str) -> None:
    hide()
    _shown.append(Message(title, line))
    _shown[0].show()
    _shown[0].raise_()


def hide() -> None:
    while _shown:
        message = _shown.pop()
        message.close()
        message.deleteLater()
