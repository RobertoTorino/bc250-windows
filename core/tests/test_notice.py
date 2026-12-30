# SPDX-License-Identifier: GPL-3.0-or-later
"""notice: the banner the play mode shows over a game, up for its seconds and down again."""

from __future__ import annotations

from bc250_core import notice


def test_the_banner_shows_on_every_screen_and_goes_after_its_time(qapp):
    banner = notice.Banner(seconds=3.0)
    banner.show(10.0, "Closing the game", "View, LB and RB were held.")
    assert len(banner.windows) == len(qapp.screens()) >= 1 and banner.until == 13.0
    window = banner.windows[0]
    from PyQt6.QtWidgets import QLabel
    assert [label.text() for label in window.findChildren(QLabel)] == ["Closing the game",
                                                                       "View, LB and RB were held."]
    banner.tick(12.0)
    assert banner.windows                                           # still up before its time
    banner.tick(13.0)
    assert banner.windows == [] and banner.until is None


def test_a_second_show_replaces_the_first(qapp):
    banner = notice.Banner()
    banner.show(0.0, "One", "first")
    banner.show(1.0, "Two", "second")
    assert len(banner.windows) == len(qapp.screens()) and banner.until == 1.0 + notice.SECONDS
    banner.hide()
    assert banner.windows == []


class Shown:
    """A banner that opens no window."""

    def __init__(self):
        self.said, self.hidden = [], False

    def show(self, now, title, line):
        self.said.append((title, line))

    def tick(self, now):
        pass

    def hide(self):
        self.hidden = True


def no_controller(names):
    from types import SimpleNamespace
    banners, lines = [], []

    def make():
        banners.append(Shown())
        return banners[-1]
    return notice.NoController(SimpleNamespace(names=names), lines.append, make), banners, lines


def test_a_game_without_a_controller_is_told_once():
    names: list[str] = []
    warning, banners, lines = no_controller(lambda: names)
    for now in (0.0, 1.0):
        warning.tick(now)
    assert banners == []                                # SDL gets a moment to find them
    for now in (2.0, 5.0, 9.9):
        warning.tick(now)
    assert len(banners) == 1 and banners[0].said == [notice.NO_CONTROLLER] and not banners[0].hidden
    assert lines == ["No controller was connected when the game started."]
    warning.tick(2.0 + notice.SECONDS)
    warning.tick(60.0)
    assert banners[0].hidden and len(banners) == 1


def test_a_controller_that_connects_takes_the_notice_away():
    names: list[str] = []
    warning, banners, _lines = no_controller(lambda: names)
    warning.tick(0.0)
    warning.tick(2.0)
    names.append("DualSense")
    warning.tick(3.0)
    assert banners[0].hidden


def test_nothing_is_said_with_a_controller_or_without_a_reader():
    warning, banners, lines = no_controller(lambda: ["DualSense"])
    for now in (0.0, 2.0, 5.0):
        warning.tick(now)
    silent = notice.NoController(None, lines.append)
    silent.tick(5.0)
    silent.close()
    assert banners == lines == []


def test_a_notice_that_cannot_show_does_not_stop_the_game():
    def names():
        raise OSError("gone")
    warning, banners, lines = no_controller(names)
    warning.tick(0.0)
    warning.tick(2.0)
    warning.tick(3.0)
    assert banners == [] and lines == ["The notice about the controller cannot show (gone)."]
