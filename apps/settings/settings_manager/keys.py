# SPDX-License-Identifier: GPL-3.0-or-later
"""Core's keys with two beside them: X applies what the switches say, and View keeps a setting off."""

from __future__ import annotations

from bc250_core.full import keys


class Reader(keys.Reader):
    def __init__(self) -> None:
        super().__init__()
        self.buttons[self.pygame.CONTROLLER_BUTTON_X] = "x"
        self.buttons[self.pygame.CONTROLLER_BUTTON_BACK] = "view"


class Keys(keys.Keys):
    def __init__(self, app, source_factory=Reader, **options) -> None:
        super().__init__(app, source_factory=source_factory, **options)

    def handle(self, kind: str, name: str, value, acting: bool = True) -> None:
        if kind == "button" and name in ("x", "view"):
            window = self.app.activeWindow()
            if value and acting and self.app.activePopupWidget() is None and hasattr(window, "pad_button"):
                window.pad_button(name)
            return
        super().handle(kind, name, value, acting)
