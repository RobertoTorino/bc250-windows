# SPDX-License-Identifier: GPL-3.0-or-later
"""The keys a series presses, as Windows' SendInput gets them: scan codes, an arrow as an extended key."""

from __future__ import annotations

from game_benchmark import keys
from game_benchmark.profiles import POINTER, PROFILES, Click, If, See, flat


def test_every_key_of_a_profile_has_a_code():
    steps = [step for profile in PROFILES for way in (profile.launcher, profile.to_benchmark, profile.again, profile.quit)
             for step in flat(way)]
    used = {step[0] for step in steps if not isinstance(step, (See, Click, If))} - {POINTER}
    used |= {key for step in steps if isinstance(step, See) for key in (step.press, step.skip_key) if key}
    assert {key for name in used for key in name.split("+")} <= set(keys.CODES)


def test_a_press_is_a_down_and_an_up():
    assert keys.events("enter") == [(0x1C, keys.KEYEVENTF_SCANCODE),
                                    (0x1C, keys.KEYEVENTF_SCANCODE | keys.KEYEVENTF_KEYUP)]
    down, up = keys.events("up")
    assert down == (0x48, keys.KEYEVENTF_SCANCODE | keys.KEYEVENTF_EXTENDEDKEY)
    assert up[1] & keys.KEYEVENTF_KEYUP and up[1] & keys.KEYEVENTF_EXTENDEDKEY


def test_keys_that_go_together_are_released_the_other_way_around():
    up = keys.KEYEVENTF_KEYUP
    assert [(code, flags & up) for code, flags in keys.events("shift+f2")] == [(0x2A, 0), (0x3C, 0), (0x3C, up), (0x2A, up)]


def test_a_click_lands_on_the_same_spot_of_any_screen(monkeypatch):
    sent = []

    class User32:
        def GetSystemMetrics(self, number):  # noqa: N802 (Windows' names)
            return (3840, 2160)[number]

        def SetCursorPos(self, x, y):  # noqa: N802
            sent.append((x, y))

        def SendInput(self, _count, item, _size):  # noqa: N802
            sent.append((item._obj.type, item._obj.u.mi.dwFlags))
            return 1
    monkeypatch.setattr(keys, "_user32", User32)
    assert keys.Keys().click(100, 50, (1920, 1080), sleep=lambda _seconds: None)
    assert sent == [(200, 100), (keys.INPUT_MOUSE, keys.MOUSEEVENTF_LEFTDOWN), (keys.INPUT_MOUSE, keys.MOUSEEVENTF_LEFTUP)]


def test_nothing_is_missing_on_windows():
    assert keys.missing() == []


def test_a_key_is_held_before_its_release(monkeypatch):
    """Without the hold, Shadow of the Tomb Raider on Windows missed the Down key (18-12-2026)."""
    sent = []

    class User32:
        def SendInput(self, _count, item, _size):  # noqa: N802 (Windows' name)
            sent.append(("key", item._obj.u.ki.dwFlags))
            return 1
    monkeypatch.setattr(keys, "_user32", User32)
    assert keys.Keys().press("down", sleep=lambda seconds: sent.append(("hold", seconds)))
    down = keys.KEYEVENTF_SCANCODE | keys.KEYEVENTF_EXTENDEDKEY
    assert sent == [("key", down), ("hold", keys.HOLD), ("key", down | keys.KEYEVENTF_KEYUP)]

