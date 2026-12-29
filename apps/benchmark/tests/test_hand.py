# SPDX-License-Identifier: GPL-3.0-or-later
"""When a series needs a hand: a notification and a repeated sound, no window over the game, and Stop at once."""

from __future__ import annotations

import pytest
from fake_game import FakeMachine
from PyQt6.QtWidgets import QApplication

from bc250_core import notify as desktop
from game_benchmark import hand
from game_benchmark.main_window import MainWindow
from game_benchmark.profiles import PROFILES


@pytest.fixture
def heard(monkeypatch):
    """What the owner hears and sees."""
    found = {"rings": 0, "messages": []}
    monkeypatch.setattr(hand, "ring", lambda: found.update(rings=found["rings"] + 1))
    monkeypatch.setattr(hand, "message", found["messages"].append)
    return found


def test_the_sound_repeats_until_somebody_is_there(qapp, heard):
    used = [True]                               # the keys of the app itself, before it starts
    alert = hand.HandAlert(used=lambda: used[0])
    alert.start("Press B.")
    used[0] = False
    assert heard == {"rings": 1, "messages": ["Press B."]}
    for _ in range(2 * hand.REPEAT):
        alert.tick()
    assert heard["rings"] == 3 and alert.timer.isActive()
    used[0] = True                              # a key or a mouse button
    alert.tick()
    assert not alert.timer.isActive() and heard["rings"] == 3 and len(heard["messages"]) == 1


def test_the_notification_names_no_window(qapp, monkeypatch):
    """With a window, core flashes its taskbar button, over the game."""
    sent = []
    monkeypatch.setattr(desktop, "notify", lambda *args: sent.append(args))
    hand.message("Press B.")
    assert sent == [("Win Game Benchmark", hand.TITLE, "Press B.", hand.LOGO_PATH)] and hand.LOGO_PATH.is_file()


def test_nothing_opens_over_the_game_and_stop_ends_it_at_once(qapp, tmp_path, heard):
    machine = FakeMachine(tmp_path / "board")
    machine.by_hand_after = 10_000
    window = MainWindow(home=tmp_path, bazzite=tmp_path / "bazzite", threaded=False, runs=tmp_path / "runs",
                        machine=machine)
    window.show()
    shown = []
    ask = window.ask_hand

    def asked(text):
        ask(text)
        shown.extend(w for w in QApplication.topLevelWidgets() if w.isVisible() and w is not window)
        assert window.stop_button.isEnabled() and window.stop_button.toolTip() == "Stop: end the series and the game now"
        window.stop_button.click()

    window.ask_hand = asked
    window.play_button.click()
    assert not shown and heard["rings"] == 1 and len(heard["messages"]) == 1
    assert window.said == "Stopped: Stopped by hand. The game was ended." and machine.killed == 1
    assert not window.waiting and not window.hand_alert.timer.isActive()
    window.close()


def test_a_notification_shows_all_the_steps():
    for profile in PROFILES:
        for steps in (profile.by_hand, profile.by_hand_again):
            text = hand.todo("Run 10 of 10", steps)
            assert steps and len(text) <= 255 and "<" not in text and text.count("\n") == len(steps)
