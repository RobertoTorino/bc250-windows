# SPDX-License-Identifier: GPL-3.0-or-later
"""The controllers connected, as SDL lists them through core's reader (controllers.Reader), with a reader made here:
the names in SDL's order, none, and no answer when SDL cannot be read."""

from __future__ import annotations

from ppsspp_manager import controllers


class Source:
    def __init__(self, names=(), fails=False):
        self.list, self.fails, self.asked, self.closed = list(names), fails, 0, False

    def events(self):
        self.asked += 1
        if self.fails:
            raise RuntimeError("SDL went away")
        return []

    def names(self):
        return list(self.list)

    def close(self):
        self.closed = True


def test_the_controllers_sdl_lists():
    source = Source(["DualSense Wireless Controller", ""])
    reader = controllers.Reader(lambda: source)
    assert reader.connected() == ["DualSense Wireless Controller", "a controller"]   # a nameless one still counts
    assert source.asked == 1                                    # SDL's news read first: one that came or went
    source.list = []
    assert reader.connected() == []
    reader.close()
    assert source.closed and reader.connected() is None


def test_no_reader_is_no_answer():
    def broken():
        raise ImportError("no pygame-ce")
    assert controllers.Reader(broken).connected() is None
    assert controllers.Reader(lambda: Source(fails=True)).connected() is None
