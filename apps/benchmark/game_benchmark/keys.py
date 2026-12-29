# SPDX-License-Identifier: GPL-3.0-or-later
"""Keys for a game, as a keyboard types them. Windows' SendInput sends each as its scan code, which a game that reads
the keyboard directly gets too. The game's window is found by its title and brought to the front first."""

from __future__ import annotations

import ctypes
import re
import time
from ctypes import wintypes

# Scan codes; an arrow key is an extended key
CODES = {"enter": 0x1C, "esc": 0x01, "down": 0x50, "up": 0x48, "left": 0x4B, "right": 0x4D, "space": 0x39, "r": 0x13,
         "b": 0x30, "3": 0x04, "shift": 0x2A, "f2": 0x3C, "ctrl": 0x1D, "w": 0x11}
EXTENDED = {"down", "up", "left", "right"}
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY, KEYEVENTF_KEYUP, KEYEVENTF_SCANCODE = 0x0001, 0x0002, 0x0008
SW_RESTORE = 9
INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0002, 0x0004
AIM = 0.15                              # s between the pointer's move and the click: a menu follows the pointer first
HOLD = 0.05                             # s between a key's press and release: the game missed a key without it (18-12-2026)


class _Key(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class _Mouse(ctypes.Structure):           # the union's largest member, so the size is Windows' own
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class _Union(ctypes.Union):
    _fields_ = [("ki", _Key), ("mi", _Mouse)]


class _Input(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _Union)]


def missing() -> list[str]:
    return []                           # Windows has it all


def _user32():
    return ctypes.WinDLL("user32", use_last_error=True)  # type: ignore[attr-defined]  # Windows only


def events(name: str) -> list[tuple[int, int]]:
    """The scan code and flags of the key's press and release. Keys that go together, such as shift+f2, are pressed in
    their order and released the other way around."""
    held = [(CODES[key], KEYEVENTF_SCANCODE | (KEYEVENTF_EXTENDEDKEY if key in EXTENDED else 0)) for key in name.split("+")]
    return held + [(code, flags | KEYEVENTF_KEYUP) for code, flags in reversed(held)]


class Keys:
    def start(self) -> bool:
        return True

    def press(self, name: str, sleep=time.sleep) -> bool:
        """The key's press, HOLD, and its release: Shadow of the Tomb Raider reads the keyboard once a frame, so a
        release that follows its press at once is never seen."""
        sent, wanted = 0, events(name)
        for n, (code, flags) in enumerate(wanted):
            if n:
                sleep(HOLD)
            item = _Input(type=INPUT_KEYBOARD)
            item.u.ki = _Key(0, code, flags, 0, 0)
            try:
                sent += _user32().SendInput(1, ctypes.byref(item), ctypes.sizeof(_Input))
            except OSError:
                return False
        return sent == len(wanted)

    def click(self, x: int, y: int, size: tuple[int, int], sleep=time.sleep) -> bool:
        """A click of the left button at *x*, *y* of a screen of *size*, wherever that is on this one."""
        try:
            user32 = _user32()
            wide, high = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
            user32.SetCursorPos(round(x * wide / size[0]), round(y * high / size[1]))
            sent = 0
            for wait, flags in ((AIM, MOUSEEVENTF_LEFTDOWN), (HOLD, MOUSEEVENTF_LEFTUP)):
                sleep(wait)
                item = _Input(type=INPUT_MOUSE)
                item.u.mi = _Mouse(0, 0, 0, flags, 0, 0)
                sent += user32.SendInput(1, ctypes.byref(item), ctypes.sizeof(_Input))
        except OSError:
            return False
        return sent == 2

    def pointer_away(self) -> None:
        """The pointer to the lower right corner: Windows stops a place beyond the screen at its edge."""
        try:
            _user32().SetCursorPos(100000, 100000)
        except OSError:
            pass

    def stop(self) -> None:
        pass


def _windows(title: str) -> list[int]:
    """The visible top windows whose title fits the pattern *title*, in Windows' order: the front one first."""
    user32 = _user32()
    found: list[int] = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def each(hwnd, _param):
        if user32.IsWindowVisible(hwnd):
            size = user32.GetWindowTextLengthW(hwnd)
            text = ctypes.create_unicode_buffer(size + 1)
            user32.GetWindowTextW(hwnd, text, size + 1)
            if re.search(title, text.value):
                found.append(hwnd)
        return True

    user32.EnumWindows(callback(each), 0)
    return found


def window(title: str) -> tuple[int, int] | None:
    """The size of the front window with *title*, None when there is none."""
    try:
        found = _windows(title)
    except OSError:
        return None
    if not found:
        return None
    rect = wintypes.RECT()
    _user32().GetWindowRect(found[0], ctypes.byref(rect))
    return rect.right - rect.left, rect.bottom - rect.top


def focus(title: str) -> str:
    """Brings the game's window to the front, restored when it was minimized. What it found, for the steps log: the
    window's state and its size after (owner, 18-12-2026: the game was minimized at a series' start)."""
    try:
        found = _windows(title)
        if not found:
            return "Game window: not found"
        user32 = _user32()
        minimized = bool(user32.IsIconic(found[0]))
        if minimized:                              # a full-screen game keeps its size: only a minimized one changes
            user32.ShowWindow(found[0], SW_RESTORE)
        user32.SetForegroundWindow(found[0])
    except OSError:
        return ""
    size = window(title)
    shown = f"{size[0]}x{size[1]}" if size else "no size"
    return f"Game window: minimized, restored to {shown}" if minimized else f"Game window: {shown}, brought to the front"
