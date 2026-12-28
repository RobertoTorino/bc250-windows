# SPDX-License-Identifier: GPL-3.0-or-later
"""The controllers connected, as SDL lists them: core's controller reader (bc250_core.gamepad, pygame-ce), which the
play mode reads too. The window says when there is none (owner, 24-10-2026: a controller switched off by its idle
timer left a game without one), since a game reads the controller that is there when it starts.

The names are also the ones player 1 is written under (userdata.write_pads). RPCS3 names a controller by SDL's
gamepad name too, with SDL 3.4 built in, where pygame-ce has SDL 2.32. Both name PlayStation, Xbox and Switch Pro
controllers the same, read in both versions' sources. SDL3 names a few newer models that SDL2 names otherwise (owner,
07-12-2026: SDL2's names all the same, no SDL3 library in the app); RPCS3's own Pads settings set those.

A Reader is opened once and asked again and again: SDL tells it of a controller that comes or goes. Without the
reader (no pygame-ce, no SDL) there is no answer, and the window says so."""

from __future__ import annotations

from collections.abc import Callable

from bc250_core import applog


def _source():
    from bc250_core.gamepad import PygameSource
    return PygameSource()


class Reader:
    def __init__(self, source: Callable[[], object] = _source):
        try:
            self.source = source()
        except Exception as error:  # noqa: BLE001  (no pygame-ce or no SDL: the window still opens)
            applog.once(f"The controllers cannot be read: {error}")
            self.source = None

    def connected(self) -> list[str] | None:
        """The names of the controllers connected, in SDL's order; [] without one, None when they cannot be read."""
        if self.source is None:
            return None
        try:
            self.source.events()                        # SDL's news: a controller that came or went
            return [name or "a controller" for name in self.source.names()]
        except Exception as error:  # noqa: BLE001  (a reader that fails is no reader)
            applog.once(f"The controllers cannot be read: {error}")
            return None

    def close(self) -> None:
        if self.source is not None:
            self.source.close()
            self.source = None
