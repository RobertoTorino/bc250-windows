# SPDX-License-Identifier: GPL-3.0-or-later
"""A notice at the top of every screen, on top of a game, without taking the focus or a press (Windows'
notifications are held back while a game runs full screen): the play mode's "Closing the game" (play.py). In the
suite's design. show() puts it up for a number of seconds; tick() lets Qt draw it and takes it down when its time is
over. NoController is the one notice about controllers, for the play mode and Win Game Loader. After the Windows Portable Suite's heat banner (Nexus's core, heat.py), without its temperature watch."""

from __future__ import annotations

import sys
from collections.abc import Callable

SECONDS = 8.0                   # s the notice shows, unless told otherwise
TOP = 24                        # px from the top of the screen
RADIUS = 8
LOOK_AFTER = 2.0                # s after a game's start before its controllers count: SDL needs a moment to find them
NO_CONTROLLER = ("No controller connected", "Switch your controller on, or wake it.")


class Banner:
    def __init__(self, seconds: float = SECONDS):
        from PyQt6.QtWidgets import QApplication

        from .theme import load_fonts
        self.app = QApplication.instance() or QApplication([sys.argv[0]])
        load_fonts()
        self.seconds = seconds
        self.windows: list = []
        self.until: float | None = None

    def show(self, now: float, title: str, line: str) -> None:
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

        from .theme import THEME
        self.hide()
        for screen in self.app.screens():
            area = screen.availableGeometry()
            window = QWidget(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                             | Qt.WindowType.Tool | Qt.WindowType.WindowDoesNotAcceptFocus
                             | Qt.WindowType.WindowTransparentForInput)
            window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
            window.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            window.setScreen(screen)
            outer = QVBoxLayout(window)
            outer.setContentsMargins(0, 0, 0, 0)
            panel = QFrame()
            panel.setObjectName("notice")
            panel.setStyleSheet(f"#notice {{ background: {THEME.base}; border: 2px solid {THEME.accent}; "
                                f"border-radius: {RADIUS}px; }}")
            column = QVBoxLayout(panel)
            column.setContentsMargins(20, 12, 20, 12)
            column.setSpacing(2)
            head = QLabel(title)
            head.setStyleSheet(f"color: {THEME.accent}; font-size: 16pt; font-weight: 800; background: transparent;")
            body = QLabel(line)
            body.setStyleSheet(f"color: {THEME.text}; background: transparent;")
            column.addWidget(head)
            column.addWidget(body)
            outer.addWidget(panel)
            window.adjustSize()
            window.move(area.x() + (area.width() - window.width()) // 2, area.y() + TOP)
            window.show()
            window.raise_()
            self.windows.append(window)
        self.until = now + self.seconds
        self.app.processEvents()

    def tick(self, now: float) -> None:
        if self.until is not None and now >= self.until:
            self.hide()
        if self.windows:
            self.app.processEvents()

    def hide(self) -> None:
        for window in self.windows:
            window.close()
            window.deleteLater()
        self.windows.clear()
        self.until = None
        self.app.processEvents()


class NoController:
    """Says over a game, once, that no controller is connected (the owner, 30-12-2026, as the Bazzite suite does when a
    game starts). It goes when one connects, or after SECONDS. *source* is the controller reader, whose events the
    caller reads. Without a reader, or with one that fails, nothing is said."""

    def __init__(self, source, log: Callable[[str], None], make: Callable[[], Banner] = Banner) -> None:
        self.names, self.log, self.make = getattr(source, "names", None), log, make
        self.began: float | None = None
        self.until = 0.0
        self.banner: Banner | None = None

    def tick(self, now: float) -> None:
        if self.names is None:
            return
        self.began = now if self.began is None else self.began
        if now - self.began < LOOK_AFTER:
            return
        try:
            if self.names() or (self.banner is not None and now >= self.until):
                self.close()
            elif self.banner is None:
                self.log("No controller was connected when the game started.")
                self.banner, self.until = self.make(), now + SECONDS
                self.banner.show(now, *NO_CONTROLLER)
            else:
                self.banner.tick(now)
        except Exception as error:  # noqa: BLE001  (the game runs all the same)
            self.log(f"The notice about the controller cannot show ({error}).")
            self.close()

    def close(self) -> None:
        banner, self.banner, self.names = self.banner, None, None
        if banner is not None:
            banner.hide()
