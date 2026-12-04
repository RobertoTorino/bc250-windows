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
