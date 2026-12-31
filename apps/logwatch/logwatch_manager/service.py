# SPDX-License-Identifier: GPL-3.0-or-later
"""Logwatch Service itself: the program started by Windows with --service. Windows' service manager tells it to stop, and
the window sends it two numbers of its own: the settings changed, and purge. Any user of the board may send those, and no
more than that: they carry no text.

A CRITICAL line starts the app with --notify in the user's own session and with the user's own rights. The message waits
there until the game is over (notify.py).

When nothing could be recorded for five minutes, the service ends itself, and Windows starts it again. That a service failed
is in Windows' own System log, and a task of Windows tells the user (control.py)."""

from __future__ import annotations

import ctypes
import json
import logging
import os
import subprocess
import threading
import time
from collections.abc import Callable
from ctypes import wintypes as w
from pathlib import Path

from bc250_core import applog
from bc250_core.platform import SUITE

from . import APP_ID, EXE_NAME, coverage, events, places, programs, sources, startlog
from .recorder import Recorder

NAME = "LogwatchService"
STOP, INTERROGATE, SHUTDOWN, SESSION, PRESHUTDOWN = 1, 4, 5, 14, 15
CHANGED, PURGE = 128, 129               # the window's own numbers: 128 to 255 are free
STOPPED, START_PENDING, STOP_PENDING, RUNNING = 1, 2, 3, 4
ACCEPTED = 0x1 | 0x4 | 0x80 | 0x100     # stop, shutdown, a session, and time before Windows closes
LOGON = 5
TICK = 10                               # s between two looks at the recording. They are counted, so a sleeping board is no failure
STUCK, FIRST = 30, 180                  # looks without a good one; the first reading takes in weeks of Windows' events
BELOW_NORMAL = 0x4000
WHY = {STOP: "it was turned off", SHUTDOWN: "Windows closes", PRESHUTDOWN: "Windows closes"}


def windows_folder() -> Path:
    """Asked of Windows itself: the service does not trust the environment (places.py)."""
    room = ctypes.create_unicode_buffer(260)
    ctypes.WinDLL("kernel32").GetWindowsDirectoryW(room, 260)
    return Path(room.value)


def make_recorder(log: logging.Logger, notify=lambda: None) -> Recorder:
    """The recorder with the sources of this board, for the user the service was turned on for."""
    told = json.loads(places.install().read_text(encoding="utf-8"))
    home, config = Path(told["home"]), Path(told["config"])
    everyone = places.data().parents[1]                     # %ProgramData%
    reports = everyone / "Microsoft" / "Windows" / "WER"
    drawing = everyone / "amdgpu-wddm" / "logs" / "games"

    def sensors():
        from bc250_core.sensors import DriverTool, Sensors
        return Sensors(driver=DriverTool(interval=5))           # the driver's tool costs 75 ms: not each second

    def more():
        from bc250_core.sensors import Counters
        return Counters(sources.MORE)
    makers = {
        "driver": lambda memory, _o: sources.DriverLog(memory, sources.booted),
        "drawing": lambda memory, _o: sources.DrawingLogs(drawing, memory),
        "log check": lambda memory, _o: coverage.LogCheck(memory),
        "sbl": lambda memory, _o: startlog.StartLog(memory, sources.booted),
        "system": lambda memory, o: events.Events(memory, o.full, o.weeks),
        "apps": lambda memory, _o: sources.AppLogs(home, memory),
        "reports": lambda memory, _o: sources.CrashReports(reports, memory),
        "counters": lambda _m, _o: sources.Counters(sensors, more),
        "network": lambda _m, _o: sources.Network(),
        "windows": lambda memory, _o: sources.WindowLines(home, memory, Helper(log)),
        "programs": lambda memory, _o: programs.ThreeDMark(home.parents[1], memory),
        "last lines": lambda _m, _o: programs.LastLines(home.parents[1]),
        "installs": lambda memory, _o: programs.DriverInstalls(windows_folder(), everyone, memory),
    }
    return Recorder(places.days(), places.state(), home, config / SUITE / f"{APP_ID}.ini", makers, sources.versions, notify)


class Loop:
    """The recorder's thread of work, and what the service manager's thread tells it."""

    def __init__(self, recorder: Recorder, log: logging.Logger) -> None:
        self.recorder, self.log = recorder, log
        self.wake = threading.Event()
        self.lock = threading.Lock()
        self.told: list[int] = []
        self.ended = threading.Event()
        self.looks, self.most = 0, FIRST

    def watch(self, end: Callable[[int], object] = os._exit) -> None:
        """Beside the recording: ends the service when it hangs or keeps failing. Windows starts it again."""
        while not self.ended.wait(TICK):
            self.looks += 1
            if self.looks >= self.most:
                self.log.error("Nothing could be recorded for %s minutes: the service ends, and Windows starts it again",
                               self.most * TICK // 60)
                end(1)
                return

    def tell(self, code: int) -> None:
        if code in WHY:
            self.ended.set()
        with self.lock:
            self.told.append(code)
        self.wake.set()

    def run(self) -> None:
        self.recorder.start(time.time())
        while True:
            with self.lock:
                told, self.told = self.told, []
                self.wake.clear()
            for code in told:
                if code in WHY:
                    try:
                        self.recorder.stop(time.time(), WHY[code])
                    except OSError:                     # turned off is no failure, also when the disk takes nothing
                        self.log.exception("The last lines were not recorded")
                    return
                if code == CHANGED:
                    self.recorder.changed(time.time())
                elif code == PURGE:
                    self.recorder.purge(time.time())
            try:
                wait = self.recorder.step(time.time())
                self.looks, self.most = 0, STUCK
            except Exception:
                self.log.exception("The recording failed, and goes on in 30 seconds")
                wait = 30
            self.wake.wait(wait)


class _Status(ctypes.Structure):
    _fields_ = [("type", w.DWORD), ("state", w.DWORD), ("accepts", w.DWORD), ("code", w.DWORD), ("own", w.DWORD),
                ("point", w.DWORD), ("hint", w.DWORD)]


class _Entry(ctypes.Structure):
    _fields_ = [("name", w.LPWSTR), ("main", ctypes.c_void_p)]


def main() -> int:
    """Started by Windows' service manager. Started by hand it says so and ends."""
    applog.setup(SERVICE_LOG, places.data() / "service.log", private=True)
    log = applog.logger(SERVICE_LOG)
    advapi, kernel = ctypes.WinDLL("advapi32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
    handler_type = ctypes.WINFUNCTYPE(w.DWORD, w.DWORD, w.DWORD, ctypes.c_void_p, ctypes.c_void_p)
    main_type = ctypes.WINFUNCTYPE(None, w.DWORD, ctypes.c_void_p)
    advapi.RegisterServiceCtrlHandlerExW.restype = ctypes.c_void_p
    advapi.RegisterServiceCtrlHandlerExW.argtypes = [w.LPCWSTR, handler_type, ctypes.c_void_p]
    advapi.SetServiceStatus.argtypes = [ctypes.c_void_p, ctypes.POINTER(_Status)]
    kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.SetPriorityClass.argtypes = [w.HANDLE, w.DWORD]
    kernel.SetPriorityClass(kernel.GetCurrentProcess(), BELOW_NORMAL)       # a game comes first
    kept: list = []
    answer = [1]

    def service_main(_count, _arguments) -> None:
        loop: Loop | None = None
        waiting = threading.Event()

        def report(state: int, code: int = 0) -> None:
            status = _Status(0x10, state, ACCEPTED if state == RUNNING else 0, code, 0, 0,
                             20000 if state in (START_PENDING, STOP_PENDING) else 0)
            advapi.SetServiceStatus(handle, ctypes.byref(status))

        def control(code: int, kind: int, _data, _context) -> int:
            if code in WHY and loop is not None:
                report(STOP_PENDING)
                loop.tell(code)
            elif code in (CHANGED, PURGE) and loop is not None:
                loop.tell(code)
            elif code == SESSION and kind == LOGON and waiting.is_set():
                waiting.clear()
                threading.Thread(target=notify, name="notify", daemon=True).start()
            return 0

        def notify() -> None:
            if not show_message(log):
                waiting.set()                           # nobody is signed in: at the next sign-in
        handler = handler_type(control)
        kept.append(handler)
        handle = advapi.RegisterServiceCtrlHandlerExW(NAME, handler, None)
        report(START_PENDING)
        try:
            loop = Loop(make_recorder(log, notify), log)
            report(RUNNING)
            threading.Thread(target=loop.watch, name="watch", daemon=True).start()
            loop.run()
            answer[0] = 0
            report(STOPPED)
        except Exception:
            log.exception("The service ended by itself")
            report(STOPPED, 1)
    entry = main_type(service_main)
    table = (_Entry * 2)(_Entry(NAME, ctypes.cast(entry, ctypes.c_void_p)), _Entry(None, None))
    if not advapi.StartServiceCtrlDispatcherW(ctypes.byref(table)):
        log.error("Only Windows starts the service (error %s)", ctypes.get_last_error())
        return 1
    return answer[0]


SERVICE_LOG = "logwatch-service"


class Helper:
    """The program that looks at the windows (windows.py), in the user's session. It is the service's own copy, which only an
    administrator can change, and it has the user's rights."""

    AGAIN = 30                          # s before a helper that ended, or a user who was not there, is tried again

    def __init__(self, log: logging.Logger) -> None:
        self.log, self.process, self.next = log, 0, 0.0

    def keep(self, now: float) -> None:
        kernel = _kernel()
        if self.process and kernel.WaitForSingleObject(self.process, 0) == 0:       # it ended
            kernel.CloseHandle(self.process)
            self.process = 0
        if not self.process and now >= self.next:
            self.next = now + self.AGAIN
            self.process = in_session(places.program() / f"{EXE_NAME}.exe", "--watch", self.log) or 0

    def stop(self) -> None:
        if self.process:
            kernel = _kernel()
            kernel.TerminateProcess(self.process, 0)            # it only adds whole lines to a file
            kernel.WaitForSingleObject(self.process, 3000)
            kernel.CloseHandle(self.process)
            self.process = 0


def _kernel():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
    return kernel


def show_message(log: logging.Logger) -> bool:
    """The app with --notify, as the user who is signed in. False when nobody is."""
    told = json.loads(places.install().read_text(encoding="utf-8"))
    process = in_session(Path(told["home"]) / SUITE / APP_ID / "app" / f"{EXE_NAME}.exe", "--notify", log)
    if process:
        _kernel().CloseHandle(process)
    return process is not None


def in_session(program: Path, argument: str, log: logging.Logger) -> int | None:
    """Starts *program* as the user who is signed in, and gives its handle. None when nobody is, 0 when it did not start."""
    kernel, terminal = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("wtsapi32", use_last_error=True)
    advapi, userenv = ctypes.WinDLL("advapi32", use_last_error=True), ctypes.WinDLL("userenv", use_last_error=True)

    class Startup(ctypes.Structure):
        _fields_ = [("cb", w.DWORD), ("reserved", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR),
                    ("numbers", w.DWORD * 8), ("show", w.WORD), ("more", w.WORD), ("data", ctypes.c_void_p),
                    ("handles", w.HANDLE * 3)]

    class Process(ctypes.Structure):
        _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]
    kernel.WTSGetActiveConsoleSessionId.restype = w.DWORD
    terminal.WTSQueryUserToken.argtypes = [w.ULONG, ctypes.POINTER(w.HANDLE)]
    userenv.CreateEnvironmentBlock.argtypes = [ctypes.POINTER(ctypes.c_void_p), w.HANDLE, w.BOOL]
    userenv.DestroyEnvironmentBlock.argtypes = [ctypes.c_void_p]
    advapi.CreateProcessAsUserW.argtypes = [w.HANDLE, w.LPCWSTR, w.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, w.BOOL, w.DWORD,
                                            ctypes.c_void_p, w.LPCWSTR, ctypes.POINTER(Startup), ctypes.POINTER(Process)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    token, room = w.HANDLE(), ctypes.c_void_p()
    if not terminal.WTSQueryUserToken(kernel.WTSGetActiveConsoleSessionId(), ctypes.byref(token)):
        return None
    try:
        if not program.is_file():
            return 0
        userenv.CreateEnvironmentBlock(ctypes.byref(room), token, False)
        start, made = Startup(cb=ctypes.sizeof(Startup), desktop="winsta0\\default"), Process()
        line = ctypes.create_unicode_buffer(subprocess.list2cmdline([str(program), argument]))
        if advapi.CreateProcessAsUserW(token, str(program), line, None, None, False, 0x400, room, os.path.dirname(program),
                                       ctypes.byref(start), ctypes.byref(made)):        # a Unicode environment
            kernel.CloseHandle(made.thread)
            return made.process
        log.error("%s could not be started for the user (error %s)", argument, ctypes.get_last_error())
        return 0
    finally:
        if room:
            userenv.DestroyEnvironmentBlock(room)
        kernel.CloseHandle(token)
