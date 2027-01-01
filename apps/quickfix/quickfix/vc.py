# SPDX-License-Identifier: GPL-3.0-or-later
"""The Virtual Controller: games get a controller they all know, and the DualSense in your hands works it. It lives in
Rescue's service (rescue.py), which opens one for each controller while the file ON is there.

The driver ViGEmBus plugs it in. This module talks to that driver as its own client library does (ViGEmClient, MIT:
include/ViGEm/km/BusShared.h and src/ViGEmClient.cpp), so no library comes with the app. The driver unplugs the
controller by itself when the service ends, however it ends.

Two threads serve each controller. One reads every input report and passes on what changed. The other waits for the
rumble a game asks for and gives it to the controller. Both wait in Windows, so a controller that lies still costs only
the reading of its reports."""

from __future__ import annotations

import ctypes
import struct
import threading
import time
import uuid
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path

from bc250_core import dualsense, hid, platform

from . import APP_ID

ON = "virtual-controller.on"            # in the app's folder, while it is turned on
PLUGGED = f"Local\\{APP_ID}-vc"         # this event of Windows is there while a Virtual Controller is plugged in
BUS = uuid.UUID("96e42b22-f5e9-42f8-b043-ed0f932f014f")        # GUID_DEVINTERFACE_BUSENUM_VIGEM
PLUG_IN, UNPLUG, CHECK_VERSION, WAIT_READY = 0x2AA004, 0x2AA008, 0x2AA00C, 0x2AA010
GET_RUMBLE, SUBMIT = 0x2AE804, 0x2AA808
VERSION = 1                             # VIGEM_COMMON_VERSION
VENDOR, PRODUCT = 0x045E, 0x028E        # what the driver's controller says it is
SLOTS = 16                              # VIGEM_TARGETS_MAX
READ_MS, WAIT_MS, READY_MS = 100, 250, 5000
SAY_S = 60.0                            # s between two lines in the log about a game's rumble
SYNCHRONIZE = 0x100000

# The bit each button sets, by dualsense.py's names. L2 and R2 are not here: the triggers go over as they are.
BUTTONS = {"up": 0x0001, "down": 0x0002, "left": 0x0004, "right": 0x0008, "options": 0x0010, "create": 0x0020,
           "l3": 0x0040, "r3": 0x0080, "l1": 0x0100, "r1": 0x0200, "ps": 0x0400, "cross": 0x1000, "circle": 0x2000,
           "square": 0x4000, "triangle": 0x8000}
GUIDE = BUTTONS["ps"]


def _table(index: int) -> list[int]:
    """The bits for each value of one of the report's three bytes of buttons, worked out once."""
    table = []
    for value in range(256):
        names = [name for at, bit, name in dualsense.BITS if at == index and value & bit]
        if index == 0:
            names += dualsense.HAT.get(value & 0x0F, ())
        table.append(sum(BUTTONS.get(name, 0) for name in names))
    return table


TABLES = tuple(_table(index) for index in range(3))
ACROSS = [value * 257 - 32768 for value in range(256)]          # -32768 (left) to 32767 (right)
UP = [32767 - value * 257 for value in range(256)]              # the other way around: up is positive
PACK = struct.Struct("<HBBhhhh").pack


def inputs(data: bytes, bus: str) -> bytes | None:
    """The bytes of an input report the Virtual Controller needs; None for another report. Over Bluetooth a controller
    starts with a short report 0x01 of another layout, which is left out."""
    base, report = (1, dualsense.REPORT_USB) if bus == "usb" else (2, dualsense.REPORT_BT)
    if len(data) < base + 10 or data[0] != report:
        return None
    return data[base:base + 6] + data[base + 7:base + 10]       # without the counter between them


def translate(got: bytes) -> bytes:
    """inputs() as the driver takes it (XUSB_REPORT): the buttons, the triggers and the sticks."""
    left_x, left_y, right_x, right_y, l2, r2, first, second, third = got
    return PACK(TABLES[0][first] | TABLES[1][second] | TABLES[2][third], l2, r2,
                ACROSS[left_x], UP[left_y], ACROSS[right_x], UP[right_y])


# --- The driver ---------------------------------------------------------------------------------------------------

def _kernel():
    _hid, kernel, _cm = hid.libraries()
    kernel.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                       ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p]
    kernel.OpenEventW.restype = wintypes.HANDLE
    kernel.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    return kernel


def bus_path() -> str:
    """The address of ViGEmBus; "" when it is not installed, or when its files are there without the device."""
    try:
        _hid, _k, cm = hid.libraries()
    except AttributeError:                                      # not on Windows
        return ""
    guid, size = (ctypes.c_byte * 16).from_buffer_copy(BUS.bytes_le), wintypes.ULONG()
    if cm.CM_Get_Device_Interface_List_SizeW(ctypes.byref(size), guid, None, 0) or not size.value:
        return ""
    names = ctypes.create_unicode_buffer(size.value)
    if cm.CM_Get_Device_Interface_ListW(guid, None, names, size.value, 0):
        return ""
    return names.value


class Bus:
    """The driver, opened. Closing it unplugs what was plugged in through it."""

    def __init__(self) -> None:
        path = bus_path()
        if not path:
            raise OSError(0, "ViGEmBus is not installed")
        self.k = _kernel()
        self.handle = self.k.CreateFileW(path, hid.GENERIC_READ | hid.GENERIC_WRITE, hid.SHARE_READ_WRITE, None,
                                         hid.OPEN_EXISTING, hid.FILE_FLAG_OVERLAPPED, None)
        if self.handle in (None, wintypes.HANDLE(-1).value):
            raise hid._error("Windows did not open ViGEmBus")
        try:
            self.call(CHECK_VERSION, struct.pack("<II", 8, VERSION))
        except OSError:
            self.close()
            raise

    def call(self, code: int, data: bytes, timeout_ms: int = 1000, stop: threading.Event | None = None) -> bytes:
        """One request and its answer, which comes in the same bytes. With *stop* it waits until the answer is there
        or *stop* is set, and gives b"" then."""
        buffer, done = ctypes.create_string_buffer(data, len(data)), wintypes.DWORD()
        event = self.k.CreateEventW(None, True, False, None)
        overlapped = hid._Overlapped(event=event)
        try:
            if not self.k.DeviceIoControl(self.handle, code, buffer, len(data), buffer, len(data), None,
                                          ctypes.byref(overlapped)):
                if ctypes.get_last_error() != hid.ERROR_IO_PENDING:
                    raise hid._error("ViGEmBus refused a request")
                while self.k.WaitForSingleObject(event, timeout_ms) == hid.WAIT_TIMEOUT:
                    if stop is not None and not stop.is_set():
                        continue
                    self.k.CancelIoEx(self.handle, ctypes.byref(overlapped))
                    self.k.GetOverlappedResult(self.handle, ctypes.byref(overlapped), ctypes.byref(done), True)
                    if stop is not None:
                        return b""
                    raise OSError(0, "ViGEmBus did not answer in time")
            if not self.k.GetOverlappedResult(self.handle, ctypes.byref(overlapped), ctypes.byref(done), True):
                raise hid._error("ViGEmBus refused a request")
            return buffer.raw
        finally:
            self.k.CloseHandle(event)

    def plug_in(self) -> int:
        """Plugs a controller in at the first free number and waits until Windows has it ready."""
        refused: OSError | None = None
        for number in range(1, SLOTS + 1):
            try:
                self.call(PLUG_IN, struct.pack("<IIiHH", 16, number, 0, VENDOR, PRODUCT))
            except OSError as error:                            # another program has this number
                refused = error
                continue
            self.call(WAIT_READY, struct.pack("<II", 8, number), READY_MS)
            return number
        raise refused or OSError(0, "ViGEmBus has no free number")

    def submit(self, number: int, report: bytes) -> None:
        self.call(SUBMIT, struct.pack("<II", 20, number) + report)

    def rumble(self, number: int, stop: threading.Event) -> tuple[int, int] | None:
        """The next rumble a program asks for, (strong, weak) from 0 to 255; None when *stop* was set."""
        answer = self.call(GET_RUMBLE, struct.pack("<IIBBBx", 12, number, 0, 0, 0), WAIT_MS, stop)
        return (answer[8], answer[9]) if answer else None

    def close(self) -> None:
        if self.handle is not None:
            handle, self.handle = self.handle, None
            self.k.CloseHandle(handle)


def _plugged_event():
    """Made while a Virtual Controller is plugged in, for plugged()."""
    kernel = _kernel()
    event = kernel.CreateEventW(None, True, False, PLUGGED)
    return lambda: kernel.CloseHandle(event)


# --- One controller -----------------------------------------------------------------------------------------------

class VirtualController:
    """A controller of yours and the one games get for it. It starts by itself; close() unplugs it. *failed* says why
    it stopped, when it stopped by itself."""

    def __init__(self, found: dualsense.Controller, log=print, open_bus=Bus, open_device=hid.Device,
                 mark: Callable[[], Callable[[], None]] = _plugged_event) -> None:
        self.found, self.log, self.open_bus, self.open_device, self.mark = found, log, open_bus, open_device, mark
        self.stop, self.failed, self.guide, self.said = threading.Event(), "", False, float("-inf")
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self) -> None:
        bus = device = unmark = rumbler = None
        try:
            device = self.open_device(self.found.info)
            try:
                v2 = dualsense.vibration_v2(self.found, dualsense.read_info(device))    # the full reports on Bluetooth
            except (OSError, ValueError):
                v2 = dualsense.vibration_v2(self.found, None)
            bus = self.open_bus()
            number = bus.plug_in()
            unmark = self.mark()
            self.log(f"Virtual Controller plugged in for the {self.found.name} on {self.found.connection}.")
            rumbler = threading.Thread(target=self._rumble, args=(bus, number, v2), daemon=True)
            rumbler.start()
            self._read(bus, number, device)
        except OSError as error:
            self.failed = str(error.strerror or error)
        finally:
            self.stop.set()
            if rumbler is not None:
                rumbler.join()                                  # its request ends before the driver is closed
            for part in (bus, device):
                if part is not None:
                    part.close()
            if unmark is not None:
                unmark()
                self.log("Virtual Controller unplugged.")

    def _read(self, bus, number: int, device) -> None:
        last = None
        while not self.stop.is_set():
            data = device.read(READ_MS)
            got = inputs(data, self.found.bus) if data else None
            if got is None or got == last:
                continue
            last, report = got, translate(got)
            self.guide = bool(report[1] & GUIDE >> 8)
            bus.submit(number, report)

    def _rumble(self, bus, number: int, v2: bool) -> None:
        """Gives a game's rumble to the controller, opened a second time: a device does one thing at a time."""
        device, sequence, runs = None, 0, False
        try:
            device = self.open_device(self.found.info)
            while (asked := bus.rumble(number, self.stop)) is not None:
                strong, weak = asked
                if not (strong or weak or runs):
                    continue                                    # nothing runs, so there is nothing to stop
                self._say(strong, weak, runs)
                sequence, runs = (sequence + 1) % 16, bool(strong or weak)
                device.write(dualsense.rumble_report(self.found.bus, strong, weak, v2, sequence))
            if runs:
                device.write(dualsense.rumble_report(self.found.bus, 0, 0, v2, (sequence + 1) % 16))
        except OSError as error:                                # the buttons go on without it
            if not self.stop.is_set():
                self.log(f"The Virtual Controller's rumble stopped: {error.strerror or error}")
        finally:
            if device is not None:
                device.close()

    def _say(self, strong: int, weak: int, runs: bool) -> None:
        """A rumble that starts is in the log while PS is held, and else once a minute at most."""
        if runs or not (strong or weak) or not (self.guide or time.monotonic() - self.said >= SAY_S):
            return
        self.said = time.monotonic()
        self.log(f"A program asked for a rumble, strong {strong} and weak {weak}{', while PS was held' if self.guide else ''}.")

    def close(self) -> None:
        self.stop.set()
        self.thread.join(READY_MS / 1000 + 2)


class Virtuals:
    """The Virtual Controllers of Rescue's service. look() opens and closes them with the controllers that are there
    and with the file ON; the service calls it when it looks for controllers."""

    def __init__(self, where: Path, log=print, make=VirtualController) -> None:
        self.where, self.log, self.make = where, log, make
        self.open: dict[str, VirtualController] = {}
        self.trouble = ""

    def look(self, present: dict[str, dualsense.Controller]) -> None:
        on = wanted(self.where)
        for node, virtual in list(self.open.items()):
            if virtual.failed and virtual.failed != self.trouble:
                self.trouble = virtual.failed
                self.log(f"The Virtual Controller stopped: {self.trouble}")
            if not on or node not in present or virtual.failed:
                self.gone(node)
        if not on:
            self.trouble = ""
            return
        for node, found in present.items():
            if node not in self.open:                           # one that failed is tried again at the next look
                self.open[node] = self.make(found, self.log)

    def gone(self, node: str) -> None:
        virtual = self.open.pop(node, None)
        if virtual is not None:
            virtual.close()

    def close(self) -> None:
        for node in list(self.open):
            self.gone(node)


# --- Turn on and Turn off -----------------------------------------------------------------------------------------

def wanted(where: Path | None = None) -> bool:
    return ((where or platform.app_data(APP_ID)) / ON).is_file()


def plugged() -> bool:
    """Whether a Virtual Controller is plugged in now: its event is there."""
    try:
        kernel = _kernel()
    except AttributeError:
        return False
    event = kernel.OpenEventW(SYNCHRONIZE, False, PLUGGED)
    if event:
        kernel.CloseHandle(event)
    return bool(event)


def _wait(want: bool, now: Callable[[], bool], seconds: float) -> bool:
    end = time.monotonic() + seconds
    while now() != want and time.monotonic() < end:
        time.sleep(0.1)
    return now() == want


def turn_on(where: Path | None = None, bus: Callable[[], str] = bus_path, service: Callable[[], bool] | None = None,
            find: Callable[[], list] = dualsense.find, now: Callable[[], bool] = plugged, seconds: float = 12.0) -> str:
    """Turned on now and at every sign-in, with Rescue's service; what went wrong, else ""."""
    if not bus():
        return "ViGEmBus is not installed."
    where = where or platform.app_data(APP_ID)
    where.mkdir(parents=True, exist_ok=True)
    (where / ON).write_text("", encoding="utf-8")
    if service is None:
        from . import rescue
        service = lambda: (rescue.running() and rescue.link().is_file()) or rescue.turn_on()    # noqa: E731
    if not service():
        return "Rescue's controller service did not start."
    if find() and not _wait(True, now, seconds):
        return "The Virtual Controller was not plugged in. rescue.log says why."
    return ""


def turn_off(where: Path | None = None, now: Callable[[], bool] = plugged, seconds: float = 12.0) -> str:
    """Unplugs it. Rescue's service goes on."""
    ((where or platform.app_data(APP_ID)) / ON).unlink(missing_ok=True)
    return "" if _wait(False, now, seconds) else "The Virtual Controller is still plugged in."
