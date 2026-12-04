# SPDX-License-Identifier: GPL-3.0-or-later
"""The mouse pointer moved by a controller's touchpad (owner, 05-11-2026: as Steam Input does it for the Steam
Controller, now for a DualShock 4 or a DualSense the portal reads itself).

The moves and the clicks go to Windows itself (user32's SendInput), as any program may send them. A mouse whose
input Windows refused stops sending, and the rest of the controller works as before."""

from __future__ import annotations

REL_X, REL_Y = 0x00, 0x01                   # an event's axis
BTN_LEFT, BTN_RIGHT = 0x110, 0x111          # and its button
EV_KEY, EV_REL = 0x01, 0x02                 # an event is (kind, code, value): a press or a move


class VirtualMouse:
    """move(dx, dy) in pixels (fractions add up), press(button, down) with BTN_LEFT or BTN_RIGHT. Fails silently
    after the first failure."""

    def __init__(self):
        self.failed = False
        self.rest = [0.0, 0.0]                  # the fractions of a pixel not moved yet

    def _send(self, *events: tuple[int, int, int]) -> None:
        if not self.failed:
            self.failed = not send_input(events)

    def move(self, dx: float, dy: float) -> None:
        self.rest[0] += dx
        self.rest[1] += dy
        x, y = int(self.rest[0]), int(self.rest[1])
        if not x and not y:
            return
        self.rest[0] -= x
        self.rest[1] -= y
        self._send(*[(EV_REL, axis, value) for axis, value in ((REL_X, x), (REL_Y, y)) if value])

    def press(self, button: int, down: bool) -> None:
        self._send((EV_KEY, button, int(down)))


# winuser.h: the mouse events SendInput takes, by the event they stand for
MOUSEEVENTF_MOVE = 0x0001
_BUTTON_FLAGS = {(BTN_LEFT, 1): 0x0002, (BTN_LEFT, 0): 0x0004, (BTN_RIGHT, 1): 0x0008, (BTN_RIGHT, 0): 0x0010}
INPUT_MOUSE = 0


def mouse_inputs(events: tuple[tuple[int, int, int], ...]) -> list[tuple[int, int, int]]:
    """*events* as SendInput's mouse inputs, (dx, dy, flags) each: the moves of one report as one input, a press or a
    release as its own."""
    inputs = []
    dx = sum(value for kind, code, value in events if kind == EV_REL and code == REL_X)
    dy = sum(value for kind, code, value in events if kind == EV_REL and code == REL_Y)
    if dx or dy:
        inputs.append((dx, dy, MOUSEEVENTF_MOVE))
    inputs += [(0, 0, _BUTTON_FLAGS[code, value]) for kind, code, value in events
               if kind == EV_KEY and (code, value) in _BUTTON_FLAGS]
    return inputs


def send_input(events: tuple[tuple[int, int, int], ...]) -> bool:
    """*events* sent to Windows as mouse input. False when Windows took none of them, or elsewhere."""
    import ctypes
    windll = getattr(ctypes, "windll", None)
    inputs = mouse_inputs(events)
    if windll is None:
        return False
    if not inputs:
        return True

    class MouseInput(ctypes.Structure):                 # MOUSEINPUT
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("data", ctypes.c_ulong),
                    ("flags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("extra", ctypes.c_void_p)]

    class Input(ctypes.Structure):                      # INPUT, with the mouse's part of its union
        _fields_ = [("type", ctypes.c_ulong), ("mouse", MouseInput)]

    batch = (Input * len(inputs))(*[Input(INPUT_MOUSE, MouseInput(dx, dy, 0, flags, 0, None))
                                    for dx, dy, flags in inputs])
    return windll.user32.SendInput(len(inputs), batch, ctypes.sizeof(Input)) == len(inputs)
