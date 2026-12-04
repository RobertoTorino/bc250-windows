# SPDX-License-Identifier: GPL-3.0-or-later
"""A controller's touchpad as the mouse (owner, 05-11-2026) and the pointer it moves through Windows' SendInput."""

from __future__ import annotations

from bc250_portal import pointer
from bc250_portal.gamepad import TOUCH_ASPECT, TOUCH_SPEED, Gamepad


class FakePad:
    def __init__(self):
        self.queue = []

    def events(self):
        out, self.queue = self.queue, []
        return out

    def close(self):
        pass


def test_a_finger_moves_the_pointer_and_a_press_clicks(qapp):
    pad = FakePad()
    gamepad = Gamepad(source_factory=lambda: pad, clock=lambda: 0.0)
    moves, presses, actions = [], [], []
    gamepad.pointer_moved.connect(lambda dx, dy: moves.append((round(dx, 3), round(dy, 3))))
    gamepad.pointer_pressed.connect(lambda right, down: presses.append((right, down)))
    gamepad.action.connect(actions.append)
    assert gamepad.start()
    pad.queue = [("touch", "down", (0, 0.5, 0.5))]
    gamepad.poll()
    assert moves == []                                  # a finger put down does not move the pointer
    pad.queue = [("touch", "motion", (0, 0.6, 0.5)), ("touch", "motion", (0, 0.6, 0.4))]
    gamepad.poll()
    assert moves == [(round(0.1 * TOUCH_SPEED, 3), round(-0.1 * TOUCH_SPEED * TOUCH_ASPECT, 3))]   # once a poll
    pad.queue = [("button", "touchpad", True), ("button", "touchpad", False)]
    gamepad.poll()
    assert presses == [(False, True), (False, False)]
    pad.queue = [("touch", "down", (1, 0.2, 0.2)), ("touch", "motion", (1, 0.3, 0.2)),   # a second finger: no move,
                 ("button", "touchpad", True), ("touch", "up", (1, 0.3, 0.2)),        # and a right click, released
                 ("button", "touchpad", False)]                                      # as right
    gamepad.poll()
    assert len(moves) == 1 and presses[2:] == [(True, True), (True, False)]
    assert actions == []                                # the touchpad is no action of the view
    gamepad.stop()


def test_the_pointer_goes_through_sendinput(monkeypatch):
    """The moves of one report are one mouse input, a press or a release its own, and a mouse whose input Windows
    refused stops sending."""
    assert pointer.mouse_inputs(((pointer.EV_REL, pointer.REL_X, 3), (pointer.EV_REL, pointer.REL_Y, -2))) == \
        [(3, -2, pointer.MOUSEEVENTF_MOVE)]
    assert pointer.mouse_inputs(((pointer.EV_KEY, pointer.BTN_LEFT, 1),)) == [(0, 0, 0x0002)]
    assert pointer.mouse_inputs(((pointer.EV_KEY, pointer.BTN_RIGHT, 0),)) == [(0, 0, 0x0010)]
    sent, answers = [], [True, False]
    monkeypatch.setattr(pointer, "send_input", lambda events: sent.append(events) or answers.pop(0))
    mouse = pointer.VirtualMouse()
    mouse.move(2, 0)
    mouse.press(pointer.BTN_LEFT, True)                 # refused
    mouse.press(pointer.BTN_LEFT, False)                # so this one is not sent
    assert sent == [((pointer.EV_REL, pointer.REL_X, 2),), ((pointer.EV_KEY, pointer.BTN_LEFT, 1),)]
    assert mouse.failed


def test_the_pointer_sends_whole_pixels(monkeypatch):
    sent = []
    monkeypatch.setattr(pointer, "send_input", lambda events: sent.append(events) or True)
    mouse = pointer.VirtualMouse()
    mouse.move(0.6, 0.0)                                # a fraction of a pixel waits for the next one
    mouse.move(0.6, -1.5)
    assert sent == [((pointer.EV_REL, pointer.REL_X, 1), (pointer.EV_REL, pointer.REL_Y, -1))]
    mouse.press(pointer.BTN_LEFT, True)
    assert sent[-1] == ((pointer.EV_KEY, pointer.BTN_LEFT, 1),)


def test_pygame_ces_touch_events_are_read_with_their_finger_id(qapp):
    """pygame-ce names the finger finger_id (a DualShock 4 on the owner's board, 05-11-2026: 'finger' crashed the
    reader at the first touch); the touchpad's press is SDL's button 20."""
    from types import SimpleNamespace

    from bc250_portal.gamepad import TOUCHPAD_BUTTON, PygameSource
    kinds = SimpleNamespace(CONTROLLERDEVICEADDED=1, CONTROLLERDEVICEREMOVED=2, CONTROLLERBUTTONDOWN=3,
                            CONTROLLERBUTTONUP=4, CONTROLLERAXISMOTION=5, CONTROLLERTOUCHPADDOWN=6,
                            CONTROLLERTOUCHPADMOTION=7, CONTROLLERTOUCHPADUP=8)
    queue = [SimpleNamespace(type=6, instance_id=0, touch_id=0, finger_id=0, x=0.6, y=0.9, pressure=1.0),
             SimpleNamespace(type=7, instance_id=0, touch_id=0, finger_id=1, x=0.5, y=0.5, pressure=1.0),
             SimpleNamespace(type=3, button=TOUCHPAD_BUTTON)]
    kinds.event = SimpleNamespace(get=lambda: queue)
    source = PygameSource.__new__(PygameSource)
    source.pygame, source.buttons, source.axes = kinds, {TOUCHPAD_BUTTON: "touchpad"}, {}
    source.touches = {6: "down", 7: "motion", 8: "up"}
    assert source.events() == [("touch", "down", (0, 0.6, 0.9)), ("touch", "motion", (1, 0.5, 0.5)),
                               ("button", "touchpad", True)]


def test_the_portal_leaves_no_sdl_variables_for_the_apps_it_starts(monkeypatch):
    """An app the portal opens, and Steam that app starts, must not get SDL's dummy drivers: Steam started with them
    crashed on every window (the owner's machine, 22-11-2026)."""
    import os
    import pytest
    pytest.importorskip("pygame")
    from bc250_portal import gamepad
    names = (*gamepad.SDL_VARIABLES, *gamepad.SDL_SET_BY_PYGAME)
    for name in names:
        monkeypatch.delenv(name, raising=False)
    source = gamepad.PygameSource()
    try:
        assert not [name for name in names if name in os.environ]
    finally:
        source.close()
