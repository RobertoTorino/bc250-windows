# SPDX-License-Identifier: GPL-3.0-or-later
"""--watch: what happens to the windows, which Windows itself writes in no log (owner, 29-12-2026: 3DMark lost the front to a
window nobody could name). Which program comes to the front or is minimized, a message a program opens, a program that does not
answer, one that ended and with which code, and a screen, sound output, controller or USB device that came or went.

The service starts it in the user's session and with the user's own rights, since a service sees no windows itself. It is the
service's own copy of the program, without Qt. Windows calls it when something changes, so it costs nothing in between. Every
five seconds it asks whether the program in front still answers, whether the scale of the screen is the same, and whether the
service still runs: it ends with the service.

Windows keeps the resolution and the scale for each description (EDID) a screen gives of itself. With another description the same
TV is a new screen, with settings Windows picks (29-12-2026: 1920x1080 at 100% became 3840x2160 at 300%). So each description is
kept whole, after GAVE.

It writes a file in the app's folder, a line of JSON for each, which the service reads (sources.WindowLines). A title and a
message's text stand at the end of a line, after TITLE and SAYS: the masked table leaves them out (records.without_free_text)."""

from __future__ import annotations

import ctypes
import json
import os
import re
import sys
import time
from collections import deque
from collections.abc import Callable
from ctypes import wintypes as w
from dataclasses import dataclass
from pathlib import Path

from bc250_core.platform import local_data

from . import APP_ID, SUITE
from .records import ERROR, GAVE, INFO, SAYS, TITLE, WARNING

FILE = "windows.log"
SCREENS = "screens.json"                # each screen's last description, so another one shows after a restart too
LARGEST = 1 << 20                       # bytes; then the file turns over, as the apps' logs do
LOOK = 5                                # s between two looks at the program in front and at the service
MOST, WITHIN = 60, 10.0                 # lines, and in how many seconds: two windows can fight for the front
HANGS = 2                               # looks before a program counts as hanging: loading a level takes a moment too
FOLLOWED = 50                           # programs whose end is waited for: Windows waits for 63 at once
SOUND = {1: "on", 2: "turned off", 4: "not there", 8: "unplugged"}
KINDS = {"SWD#MMDEVAPI": "", "DISPLAY": "Monitor", "HID": "Controller, keyboard or mouse", "USB": "USB device",
         "BTHENUM": "Bluetooth device", "BTHLE": "Bluetooth device"}      # "": the sound has its own look
SAME = 3.0                              # s: one device reports itself several times
ASKED_TO_STOP = {0xC000013A, 0xC0000142}        # Ctrl+C, and a program that starts while Windows closes
LANGUAGES = {0xE0434352, 0xE06D7363}            # an error that a .NET or a C++ program did not catch


def went_wrong(code: int) -> bool:
    """Whether a program's exit code is an error of Windows. Any other number is the program's own business, -1 too."""
    return 0xC0000000 <= code < 0xD0000000 and code not in ASKED_TO_STOP or code in LANGUAGES


@dataclass(frozen=True)
class Window:
    handle: int
    pid: int
    program: str
    title: str = ""
    message: bool = False               # a message of Windows' own kind, with its text in *says*
    says: str = ""


def file(home: Path) -> Path:
    return home / SUITE / APP_ID / FILE


def edid_text(data: bytes) -> str:
    """The length of a screen's description, the mode it prefers, and whether each block of 128 bytes adds up to 0."""
    text = f"{len(data)} bytes"
    if len(data) >= 128 and (clock := int.from_bytes(data[54:56], "little") * 10_000):
        wide, high = data[56] | (data[58] & 0xF0) << 4, data[59] | (data[61] & 0xF0) << 4
        whole = (wide + (data[57] | (data[58] & 0xF) << 8)) * (high + (data[60] | (data[61] & 0xF) << 8))
        text += f", prefers {wide}x{high} at {round(clock / whole) if whole else 0} Hz"
    if len(data) < 128 or len(data) % 128 or any(sum(data[at:at + 128]) % 256 for at in range(0, len(data), 128)):
        text += ", damaged"
    return text


class Story:
    """What there is to tell, without Windows. *write(level, program, text, finding)* takes each line."""

    def __init__(self, write: Callable[[int, str, str, str], None], clock: Callable[[], float] = time.monotonic,
                 described: dict[str, bytes] | None = None) -> None:
        self.put, self.clock = write, clock
        self.now: Window | None = None
        self.looks, self.hangs = 0, 0.0
        self.times: deque[float] = deque()
        self.missed = 0
        self.devices: dict[tuple[str, bool], float] = {}
        self.screens: list[str] | None = None
        self.described = dict(described or {})
        self.unread = True                      # a screen connected or changed: read its description at the next look
        self.connected = True
        self.sound: dict[str, tuple[str, int]] | None = None

    def write(self, level: int, program: str, text: str, finding: str = "") -> None:
        now = self.clock()
        while self.times and now - self.times[0] > WITHIN:
            self.times.popleft()
        if len(self.times) >= MOST:
            self.missed += 1
            return
        if self.missed:
            self.put(WARNING, "Windows", f"{self.missed} changes of windows came too fast and are not here.", "")
            self.missed = 0
        self.times.append(now)
        self.put(level, program, text, finding)

    def front(self, window: Window) -> None:
        if self.now is not None and self.now.handle == window.handle:
            return
        self._answers()
        self.now = window
        end = (TITLE + window.title if window.title else "") + (SAYS + window.says if window.says else "")
        self.write(INFO, window.program, f"{window.program} " + ("opened a message" if window.message else "came to the front") + end)

    def minimized(self, window: Window, back: bool) -> None:
        self.write(INFO, window.program, f"{window.program} was " + ("opened again from the taskbar" if back else "minimized")
                   + (TITLE + window.title if window.title else ""))

    def look(self, hangs: bool) -> None:
        """Whether the program in front answers Windows."""
        if not hangs:
            self._answers()
        elif self.now is not None:
            self.looks += 1
            if self.looks == HANGS:
                self.hangs = self.clock()
                self.write(WARNING, self.now.program, f"{self.now.program} does not answer.", "Stopped responding")

    def _answers(self) -> None:
        if self.looks >= HANGS and self.now is not None:
            seconds = round(self.clock() - self.hangs) + HANGS * LOOK
            self.write(INFO, self.now.program, f"{self.now.program} did not answer for about {seconds} seconds.")
        self.looks = 0

    def ended(self, program: str, code: int) -> None:
        self.looks = 0
        bad = went_wrong(code)
        shown = f"0x{code:X}" if code > 0xFFFF else str(code)
        self.write(ERROR if bad else INFO, program, f"{program} ended with code {shown}.", f"Ended with error {shown}" if bad else "")

    def device(self, path: str, there: bool, name: Callable[[str], str]) -> None:
        kind = next((text for start, text in KINDS.items() if path.upper().startswith(start)), "")
        if not kind:
            return
        called, now = name(path) or "without a name", self.clock()
        if now - self.devices.get((called, there), -SAME) < SAME:
            return
        self.devices[(called, there)] = now
        if there:
            if kind == "Monitor":
                self.unread = self.connected = True
            self.write(INFO, "Devices", f"{kind} is there: {called}")
        else:
            self.write(WARNING, "Devices", f"{kind} is gone: {called}", f"{called} is gone")

    def show_screens(self, found: list[str]) -> None:
        if self.screens is None:
            self.write(INFO, "Screen", f"The screen is {', '.join(found) or 'none'}.")
        elif found != self.screens:
            self.write(INFO if found else WARNING, "Screen", f"The screen changed from {', '.join(self.screens) or 'none'} to "
                                                             f"{', '.join(found) or 'none'}.")
            self.unread = True
        self.screens = found

    def show_descriptions(self, found: dict[str, bytes]) -> None:
        """*found*: the name of each screen in use, and the description Windows has of it."""
        if not found:                           # no screen yet: the next look tries again
            return
        for name, data in found.items():
            old = self.described.get(name)
            if old == data and not self.connected:
                continue
            self.described[name] = data
            about, whole = edid_text(data), GAVE + data.hex().upper()
            if old is None:
                self.write(INFO, "Screen", f"The description of {name}: {about}{whole}")
            elif old == data:
                self.write(INFO, "Screen", f"{name} connected with the same description as before: {about}{whole}")
            else:
                self.write(WARNING, "Screen", f"{name} has another description than before: {about}. It was: {edid_text(old)}{whole}",
                           "The screen has another description")
        self.unread = self.connected = False

    def show_sound(self, found: dict[str, tuple[str, int]]) -> None:
        """*found*: each sound output, its name and its state."""
        before, self.sound = self.sound, found
        if before is None:
            return
        for key, (name, state) in found.items():
            old = before.get(key, (name, 4))[1]
            if old != state:
                self.write(WARNING if old == 1 else INFO, "Sound", f"The sound output {name} was {SOUND.get(old, old)} and is now "
                                                                   f"{SOUND.get(state, state)}.")
        if any(state == 1 for _name, state in before.values()) and not any(state == 1 for _name, state in found.values()):
            self.write(WARNING, "Sound", "There is no sound output left.")


class Log:
    """The file. Each line is on the disk at once: the board can stop at any moment."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def write(self, level: int, program: str, text: str, finding: str) -> None:
        line = json.dumps({"time": time.time(), "level": level, "name": program, "text": text, "finding": finding})
        try:
            if self.path.is_file() and self.path.stat().st_size > LARGEST:
                os.replace(self.path, self.path.with_name(self.path.name + ".1"))
            with self.path.open("a", encoding="utf-8", newline="\n") as out:
                out.write(line + "\n")
        except OSError:                         # the service reads it at this moment, or the disk is full
            pass


# --- Windows ----------------------------------------------------------------------------------------------------------

FOREGROUND, MINIMIZED, RESTORED = 0x0003, 0x0016, 0x0017
DISPLAYCHANGE, DEVICECHANGE = 0x007E, 0x0219
ARRIVED, REMOVED, INTERFACE = 0x8000, 0x8004, 5
LIMITED, SYNCHRONIZE = 0x1000, 0x100000
RENDER = r"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render"
SOUND_NAME, SOUND_CARD = "{a45c254e-df1c-4efd-8020-67d146a850e0},2", "{b3f8fa53-0004-438e-9003-51a46e139bfc},6"
_INTERFACE = re.compile(r"^\\\\[?.]\\")


def device_name(path: str) -> str:
    """What Windows calls the device of an interface: HID#VID_054C&PID_0CE6#7&1&0&0000#{class}."""
    import winreg
    key = "SYSTEM\\CurrentControlSet\\Enum\\" + "\\".join(path.split("#")[:3])
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as opened:
            for value in ("FriendlyName", "DeviceDesc"):
                try:
                    name = str(winreg.QueryValueEx(opened, value)[0]).rpartition(";")[2]
                    return name[1:-1] if name.startswith("(") and name.endswith(")") else name      # a monitor: (Mi TV)
                except OSError:
                    continue
    except OSError:
        pass
    return ""


def description(path: str) -> bytes:
    """The EDID Windows has of a screen, with the path of its interface: DISPLAY#XMD0030#5&1&0&UID1#{class}."""
    import winreg
    key = "SYSTEM\\CurrentControlSet\\Enum\\" + "\\".join(path.split("#")[:3]) + "\\Device Parameters"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as opened:
            return bytes(winreg.QueryValueEx(opened, "EDID")[0] or b"")
    except OSError:
        return b""


def sound_outputs() -> dict[str, tuple[str, int]]:
    import winreg
    found: dict[str, tuple[str, int]] = {}
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, RENDER) as top:
            for place in range(winreg.QueryInfoKey(top)[0]):
                key = winreg.EnumKey(top, place)
                try:
                    with winreg.OpenKey(top, key) as one, winreg.OpenKey(one, "Properties") as about:
                        names = [str(winreg.QueryValueEx(about, value)[0]) for value in (SOUND_NAME, SOUND_CARD)]
                        found[key] = (" on ".join(names), int(winreg.QueryValueEx(one, "DeviceState")[0]) & 0xF)
                except OSError:
                    continue
    except OSError:
        pass
    return found


class Board:
    """Windows' side of it, on one thread with a message loop."""

    def __init__(self, story: Story, alive: Callable[[], bool], keep: Callable[[dict[str, bytes]], None] = lambda _found: None) -> None:
        self.story, self.alive, self.keep = story, alive, keep
        self.user, self.kernel = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
        self.advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        self.followed: dict[int, tuple[int, str]] = {}          # a program's id: its handle and its name
        self.kept: list = []
        user, kernel, pointer = self.user, self.kernel, ctypes.c_void_p
        for call in (user.GetForegroundWindow, user.CreateWindowExW, user.RegisterDeviceNotificationW, user.SetWinEventHook,
                     kernel.OpenProcess, kernel.CreateEventW, kernel.GetModuleHandleW):
            call.restype = pointer
        user.DefWindowProcW.restype = ctypes.c_ssize_t
        user.DefWindowProcW.argtypes = [pointer, w.UINT, w.WPARAM, w.LPARAM]
        user.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, *[ctypes.c_int] * 4, pointer, pointer, pointer, pointer]
        user.RegisterDeviceNotificationW.argtypes = [pointer, pointer, w.DWORD]
        user.GetWindowThreadProcessId.argtypes = [pointer, pointer]
        user.GetWindowTextW.argtypes = user.GetClassNameW.argtypes = [pointer, w.LPWSTR, ctypes.c_int]
        user.SendMessageTimeoutW.argtypes = [pointer, w.UINT, w.WPARAM, pointer, w.UINT, w.UINT, pointer]
        user.FindWindowExW.restype = pointer
        user.FindWindowExW.argtypes = [pointer, pointer, w.LPCWSTR, w.LPCWSTR]
        user.IsHungAppWindow.argtypes = [pointer]
        user.MonitorFromPoint.restype, user.MonitorFromPoint.argtypes = pointer, [w.POINT, w.DWORD]
        self.scale = ctypes.WinDLL("shcore").GetDpiForMonitor
        self.scale.argtypes = [pointer, ctypes.c_int, pointer, pointer]
        user.MsgWaitForMultipleObjects.argtypes = [w.DWORD, pointer, w.BOOL, w.DWORD, w.DWORD]
        kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        kernel.QueryFullProcessImageNameW.argtypes = [pointer, w.DWORD, w.LPWSTR, pointer]
        kernel.GetExitCodeProcess.argtypes = [pointer, pointer]
        kernel.WaitForSingleObject.argtypes = [pointer, w.DWORD]
        kernel.CloseHandle.argtypes = [pointer]
        kernel.CreateEventW.argtypes = [pointer, w.BOOL, w.BOOL, w.LPCWSTR]
        self.advapi.RegNotifyChangeKeyValue.argtypes = [pointer, w.BOOL, w.DWORD, pointer, w.BOOL]

    # --- What Windows says about a window -------------------------------------------------------------------------

    def window(self, handle: int) -> Window:
        pid, room = w.DWORD(), ctypes.create_unicode_buffer(512)
        self.user.GetWindowThreadProcessId(handle, ctypes.byref(pid))
        self.user.GetClassNameW(handle, room, 512)
        message = room.value == "#32770"
        self.user.GetWindowTextW(handle, room, 512)             # for another program Windows gives it without asking that program
        return Window(handle, pid.value, self.follow(pid.value), " ".join(room.value.split()), message,
                      self.text(handle) if message else "")

    def text(self, handle: int) -> str:
        """The words in a message."""
        found, child, room, got = [], None, ctypes.create_unicode_buffer(1024), ctypes.c_size_t()
        for _ in range(8):
            child = self.user.FindWindowExW(handle, child, "Static", None)
            if not child:
                break
            if self.user.SendMessageTimeoutW(child, 0x000D, 1024, room, 0x2, 100, ctypes.byref(got)) and room.value.strip():
                found.append(" ".join(room.value.split()))      # WM_GETTEXT, and no waiting for a program that hangs
        return " ".join(found)[:1000]

    def follow(self, pid: int) -> str:
        """The program's name. Its handle stays open, so its end and its exit code are seen."""
        if pid in self.followed:
            return self.followed[pid][1]
        for rights in (LIMITED | SYNCHRONIZE, LIMITED):         # one with more rights than the user does not let itself be waited for
            handle = self.kernel.OpenProcess(rights, False, pid)
            if handle:
                break
        else:
            return "a program of Windows"
        room, size = ctypes.create_unicode_buffer(1024), w.DWORD(1024)
        self.kernel.QueryFullProcessImageNameW(handle, 0, room, ctypes.byref(size))
        name = room.value.rpartition("\\")[2] or "a program of Windows"
        if rights & SYNCHRONIZE and pid != os.getpid():
            if len(self.followed) >= FOLLOWED:
                oldest = next(iter(self.followed))
                self.kernel.CloseHandle(self.followed.pop(oldest)[0])
            self.followed[pid] = (handle, name)
        else:
            self.kernel.CloseHandle(handle)
        return name

    def screens(self) -> list[str]:
        found = []
        for number in range(16):
            about = ctypes.create_string_buffer(840)                    # DISPLAY_DEVICEW: its size, name, text and flags
            ctypes.c_uint32.from_buffer(about).value = 840
            if not self.user.EnumDisplayDevicesW(None, number, about, 0):
                break
            name = about.raw[4:68].decode("utf-16-le").partition("\0")[0]
            mode = ctypes.create_string_buffer(220)                     # DEVMODEW
            ctypes.c_uint16.from_buffer(mode, 68).value = 220
            if int.from_bytes(about.raw[324:328], "little") & 1 and self.user.EnumDisplaySettingsW(ctypes.c_wchar_p(name), -1, mode):
                wide, high, hertz = (int.from_bytes(mode.raw[at:at + 4], "little") for at in (172, 176, 184))
                left, top = (int.from_bytes(mode.raw[at:at + 4], "little", signed=True) for at in (76, 80))
                dots, same = w.UINT(), w.UINT()
                screen = self.user.MonitorFromPoint(w.POINT(left, top), 0)
                known = screen and self.scale(screen, 0, ctypes.byref(dots), ctypes.byref(same)) == 0
                found.append(f"{wide}x{high} at {hertz} Hz" + (f", scale {round(dots.value / 0.96)}%" if known else ""))
        return found

    def descriptions(self) -> dict[str, bytes]:
        """Of each screen in use."""
        found: dict[str, bytes] = {}
        for card in range(16):
            about = ctypes.create_string_buffer(840)
            ctypes.c_uint32.from_buffer(about).value = 840
            if not self.user.EnumDisplayDevicesW(None, card, about, 0):
                break
            name = about.raw[4:68].decode("utf-16-le").partition("\0")[0]
            for number in range(16):
                ctypes.c_uint32.from_buffer(about).value = 840
                if not self.user.EnumDisplayDevicesW(ctypes.c_wchar_p(name), number, about, 1):         # 1: with the path
                    break
                path = _INTERFACE.sub("", about.raw[328:584].decode("utf-16-le").partition("\0")[0])
                if int.from_bytes(about.raw[324:328], "little") & 1 and (data := description(path)):
                    called = device_name(path) or "The screen"
                    found[f"{called} ({len(found) + 1})" if called in found else called] = data
        return found

    # --- The loop ---------------------------------------------------------------------------------------------------

    def _listen(self) -> None:
        hook = ctypes.WINFUNCTYPE(None, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, w.LONG, w.LONG, w.DWORD, w.DWORD)

        def changed(_hook, event, handle, thing, _child, _thread, _time) -> None:
            if not handle or thing:                                     # 0: the window itself
                return
            if event == FOREGROUND:
                self.story.front(self.window(handle))
            elif event in (MINIMIZED, RESTORED):
                self.story.minimized(self.window(handle), event == RESTORED)
        self.kept.append(hook(changed))
        self.user.SetWinEventHook.argtypes = [w.UINT, w.UINT, ctypes.c_void_p, hook, w.DWORD, w.DWORD, w.UINT]
        for first, last in ((FOREGROUND, FOREGROUND), (MINIMIZED, RESTORED)):
            self.user.SetWinEventHook(first, last, None, self.kept[0], 0, 0, 0x2)       # not for its own windows

        procedure = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_void_p, w.UINT, w.WPARAM, w.LPARAM)

        class Class(ctypes.Structure):
            _fields_ = [("style", w.UINT), ("call", procedure), ("extra", ctypes.c_int), ("more", ctypes.c_int),
                        ("instance", ctypes.c_void_p), ("icon", ctypes.c_void_p), ("cursor", ctypes.c_void_p),
                        ("back", ctypes.c_void_p), ("menu", w.LPCWSTR), ("name", w.LPCWSTR)]

        def called(handle, message, what, about):
            if message == DISPLAYCHANGE:
                self.story.show_screens(self.screens())
            elif message == DEVICECHANGE and what in (ARRIVED, REMOVED) and about:
                if ctypes.c_uint32.from_address(about + 4).value == INTERFACE:
                    path = _INTERFACE.sub("", ctypes.wstring_at(about + 28))
                    self.story.device(path, what == ARRIVED, device_name)
            return self.user.DefWindowProcW(handle, message, what, about)
        self.kept.append(procedure(called))
        made = Class(call=self.kept[1], instance=self.kernel.GetModuleHandleW(None), name="bc250-logwatch-watch")
        self.user.RegisterClassW(ctypes.byref(made))
        # A hidden window of its own: Windows tells only those about the screen
        window = self.user.CreateWindowExW(0, made.name, None, 0, 0, 0, 0, 0, None, None, made.instance, None)
        wanted = ctypes.create_string_buffer(32)
        ctypes.c_uint32.from_buffer(wanted, 0).value, ctypes.c_uint32.from_buffer(wanted, 4).value = 32, INTERFACE
        self.user.RegisterDeviceNotificationW(window, wanted, 0x4)      # every kind of device

    def run(self) -> None:
        import winreg
        self._listen()
        self.story.show_screens(self.screens())
        self.story.show_sound(sound_outputs())
        if front := self.user.GetForegroundWindow():
            self.story.front(self.window(front))
        sound = self.kernel.CreateEventW(None, False, False, None)
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, RENDER, 0, winreg.KEY_READ)
        except OSError:
            key = None

        def wait_for_sound() -> None:
            if key is not None:
                self.advapi.RegNotifyChangeKeyValue(int(key), True, 0x1 | 0x4, sound, True)
        wait_for_sound()
        due, message = time.monotonic() + LOOK, w.MSG()
        while True:
            programs = list(self.followed.items())
            handles = (ctypes.c_void_p * (len(programs) + 1))(sound, *(handle for _pid, (handle, _name) in programs))
            left = max(0, int((due - time.monotonic()) * 1000))
            got = self.user.MsgWaitForMultipleObjects(len(handles), handles, False, left, 0x04FF)
            if got == 0:
                self.story.show_sound(sound_outputs())
                wait_for_sound()
            elif 0 < got < len(handles):
                pid, (handle, name) = programs[got - 1]
                code = w.DWORD()
                self.kernel.GetExitCodeProcess(handle, ctypes.byref(code))
                self.kernel.CloseHandle(handle)
                del self.followed[pid]
                self.story.ended(name, code.value)
            while self.user.PeekMessageW(ctypes.byref(message), None, 0, 0, 1):
                self.user.DispatchMessageW(ctypes.byref(message))
            if time.monotonic() >= due:
                due = time.monotonic() + LOOK
                if not self.alive():
                    return
                front = self.user.GetForegroundWindow()
                self.story.look(bool(front) and bool(self.user.IsHungAppWindow(front)))
                self.story.show_screens(self.screens())                 # a new scale alone comes with no message
                if self.story.unread:
                    self.story.show_descriptions(self.descriptions())
                    self.keep(self.story.described)


def remembered(path: Path) -> dict[str, bytes]:
    try:
        return {str(name): bytes.fromhex(data) for name, data in json.loads(path.read_text(encoding="utf-8")).items()}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def remember(path: Path, found: dict[str, bytes]) -> None:
    if found == remembered(path):
        return
    fresh = path.with_name(path.name + ".new")
    try:
        fresh.write_text(json.dumps({name: data.hex() for name, data in found.items()}), encoding="utf-8")
        os.replace(fresh, path)
    except OSError:                             # the disk is full: only a restart forgets
        pass


def main() -> int:
    if sys.platform != "win32":
        return 1
    from . import control
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    mutex = kernel.CreateMutexW(None, True, "Local\\bc250-logwatch-watch")
    if not mutex or ctypes.get_last_error() == 183:             # one is there already
        return 0
    ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))      # else Windows gives the scale of the sign-in
    path = file(Path(local_data()))
    path.parent.mkdir(parents=True, exist_ok=True)
    service = control.process()
    screens = path.with_name(SCREENS)
    Board(Story(Log(path).write, described=remembered(screens)), lambda: service != 0 and control.process() == service,
          lambda found: remember(screens, found)).run()
    return 0
