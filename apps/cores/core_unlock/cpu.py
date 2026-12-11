# SPDX-License-Identifier: GPL-3.0-or-later
"""What the core test reads from Windows, without an administrator, and what it asks of Windows:

  * each thread's physical core: the core ID the processor itself reports (CPUID leaf 0x8000001E, EBX bits 7..0),
    read on that thread. On this board, unlocked, threads 6 and 7 are core 3 and threads 14 and 15 are core 7.
  * this start's number: Windows' BootId, a counter it raises at every start
  * the temperature: the TSI temperature of the driver's hardware monitor (bc250kmd_cli telemetry), as Board Test
  * a thread's clock: CallNtPowerInformation's current MHz
  * how busy the system is: GetSystemTimes over one second, as threads at full load
  * the hardware error events: the WHEA-Logger's events in the System log, through wevtutil
  * no sleep while a test runs: SetThreadExecutionState
  * the restart: shutdown /r, a warm restart that keeps the unlock
  * a load on chosen threads: the program starts suspended in a job, gets its affinity, then runs. Its children
    inherit both, and closing the job ends them all.

Every reader returns a neutral value when Windows gives nothing, so a test goes on."""

from __future__ import annotations

import ctypes
import os
import re
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

CORE_COUNT = 8                                  # the SoC's physical cores, 2 threads each
CLI = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "amdgpu-wddm" / "tools" / "bc250kmd_cli.exe"
BOOT_KEY = r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters"
WHEA = "Microsoft-Windows-WHEA-Logger"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# --- The threads and their cores ---------------------------------------------------------------------------------

# push rbx; mov eax, 0x8000001E; cpuid; mov eax, ebx; pop rbx; ret
_CPUID_CORE = bytes([0x53, 0xB8, 0x1E, 0x00, 0x00, 0x80, 0x0F, 0xA2, 0x89, 0xD8, 0x5B, 0xC3])


def _windows_thread_cores() -> list[int]:
    """The core ID of each logical processor, read on that processor; [] when Windows or the processor gives none."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.VirtualAlloc.restype = ctypes.c_void_p
    kernel.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
    kernel.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD]
    kernel.GetCurrentThread.restype = wintypes.HANDLE
    kernel.SetThreadAffinityMask.restype = ctypes.c_size_t
    kernel.SetThreadAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
    memory = kernel.VirtualAlloc(None, 4096, 0x3000, 0x40)         # MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE
    if not memory:
        return []
    try:
        ctypes.memmove(memory, _CPUID_CORE, len(_CPUID_CORE))
        read = ctypes.CFUNCTYPE(ctypes.c_uint32)(memory)
        thread = kernel.GetCurrentThread()
        threads = os.cpu_count() or 0
        found = []
        before = kernel.SetThreadAffinityMask(thread, 1)
        try:
            for number in range(min(threads, 64)):
                if not kernel.SetThreadAffinityMask(thread, 1 << number):
                    return []
                time.sleep(0.002)                   # Windows moves the thread at its next turn
                found.append(read() & 0xFF)
        finally:
            if before:
                kernel.SetThreadAffinityMask(thread, before)
        return found
    finally:
        kernel.VirtualFree(memory, 0, 0x8000)                       # MEM_RELEASE


def thread_cores(read=_windows_thread_cores) -> list[int]:
    """The core ID of each thread, thread 0 first; [] when it can't be read. All threads on one core means the
    processor gave no core IDs, which counts as not read."""
    try:
        found = read()
    except (OSError, AttributeError, ValueError):
        return []
    return found if len(set(found)) > 1 else []


def online_core_ids(cores: list[int]) -> list[int]:
    """The physical cores Windows runs, sorted and once each."""
    return sorted(set(cores))


def core_threads(cores: list[int], core: int) -> list[int]:
    """The threads of one physical core."""
    return [thread for thread, owner in enumerate(cores) if owner == core]


def mask(threads: list[int]) -> int:
    """The affinity mask of these threads."""
    return sum(1 << thread for thread in threads)


def thread_list(threads: list[int]) -> str:
    """Threads as the script's comma list: "6,7"."""
    return ",".join(map(str, threads))


# --- This start ----------------------------------------------------------------------------------------------------

def boot_id() -> str:
    """Windows' BootId, which counts the starts; "unknown" when it can't be read."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, BOOT_KEY) as key:
            return str(winreg.QueryValueEx(key, "BootId")[0])
    except (OSError, ImportError):
        return "unknown"


# --- Temperature, clock, load ----------------------------------------------------------------------------------------

_TSI = re.compile(r"\btsi_c=([\d.]+)")


def cpu_temp(run=subprocess.run) -> int:
    """The TSI temperature of the driver's hardware monitor, °C; 0 without the driver's tool or a reading."""
    if not CLI.is_file():
        return 0
    try:
        out = run([str(CLI), "telemetry"], capture_output=True, text=True, timeout=10, creationflags=NO_WINDOW).stdout
    except (OSError, subprocess.SubprocessError):
        return 0
    found = _TSI.search(out or "")
    return int(float(found[1])) if found else 0


class _PowerInfo(ctypes.Structure):
    """PROCESSOR_POWER_INFORMATION"""
    _fields_ = [("number", wintypes.ULONG), ("max_mhz", wintypes.ULONG), ("current_mhz", wintypes.ULONG),
                ("limit_mhz", wintypes.ULONG), ("max_idle", wintypes.ULONG), ("current_idle", wintypes.ULONG)]


def cpu_freq(thread: int) -> int:
    """The current clock of a thread in MHz, as Windows' power information reports it; 0 when it can't."""
    try:
        count = os.cpu_count() or 1
        infos = (_PowerInfo * count)()
        status = ctypes.WinDLL("powrprof").CallNtPowerInformation(11, None, 0, infos, ctypes.sizeof(infos))
        if status != 0 or not 0 <= thread < count:
            return 0
        return int(infos[thread].current_mhz)
    except (OSError, AttributeError):
        return 0


def _system_times() -> tuple[int, int]:
    idle, kernel, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
    if not ctypes.WinDLL("kernel32").GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        raise OSError("GetSystemTimes")

    def value(t: wintypes.FILETIME) -> int:
        return (t.dwHighDateTime << 32) | t.dwLowDateTime
    return value(idle), value(kernel) + value(user)     # the kernel time holds the idle time


def busy_threads(seconds: float = 1.0) -> int:
    """How many threads the system kept busy over *seconds*, rounded down, from the system's idle and busy times.
    0 when it can't be read."""
    try:
        idle0, total0 = _system_times()
        time.sleep(seconds)
        idle1, total1 = _system_times()
    except (OSError, AttributeError):
        return 0
    total = total1 - total0
    if total <= 0:
        return 0
    return int((1 - (idle1 - idle0) / total) * (os.cpu_count() or 1))


# --- Hardware error events ---------------------------------------------------------------------------------------------

def whea_events(since: float, run=subprocess.run) -> list[str]:
    """The WHEA-Logger's events in the System log since *since* (a time.time()), one line each: the time, the event
    ID and the level. [] when there are none or the log can't be read."""
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(since))
    query = (f"*[System[Provider[@Name='{WHEA}'] and TimeCreated[@SystemTime>='{stamp}.000Z']]]")
    try:
        out = run(["wevtutil", "qe", "System", f"/q:{query}", "/f:text"], capture_output=True, text=True,
                  timeout=30, creationflags=NO_WINDOW).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    events, current = [], {}
    for line in (out or "").splitlines():
        line = line.strip()
        if line.startswith("Event["):
            if current:
                events.append(current)
            current = {}
        elif ":" in line:
            key, _, value = line.partition(":")
            current.setdefault(key.strip(), value.strip())
    if current:
        events.append(current)
    return [f"{e.get('Date', '?')} WHEA event {e.get('Event ID', '?')} ({e.get('Level', '?')})" for e in events]


# --- Sleep, restart -------------------------------------------------------------------------------------------------

ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001


def keep_awake(on: bool) -> None:
    """While on, Windows doesn't put the board to sleep. The screen may still turn off. It ends with the process."""
    try:
        ctypes.WinDLL("kernel32").SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0))
    except (OSError, AttributeError):
        pass


def restart(run=subprocess.run) -> bool:
    """A warm restart, at once. False when Windows refused it."""
    try:
        return run(["shutdown", "/r", "/t", "0"], capture_output=True, creationflags=NO_WINDOW).returncode == 0
    except OSError:
        return False


# --- A load on chosen threads -------------------------------------------------------------------------------------------

CREATE_SUSPENDED = 0x00000004
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000


class _JobLimits(ctypes.Structure):
    """JOBOBJECT_EXTENDED_LIMIT_INFORMATION, x64"""
    _fields_ = [("per_process_time", ctypes.c_int64), ("per_job_time", ctypes.c_int64),
                ("flags", wintypes.DWORD), ("min_ws", ctypes.c_size_t), ("max_ws", ctypes.c_size_t),
                ("active", wintypes.DWORD), ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD),
                ("scheduling", wintypes.DWORD), ("io", ctypes.c_uint64 * 6), ("process_memory", ctypes.c_size_t),
                ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t), ("peak_job", ctypes.c_size_t)]


class PinnedLoad:
    """A program on chosen threads, with its children. close() gives its exit code, stop() ends them all."""

    def __init__(self, argv: list[str], threads: list[int], cwd: Path, log: Path):
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateJobObjectW.restype = wintypes.HANDLE
        self.kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                                        wintypes.DWORD]
        self.kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.kernel.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
        self.kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.job = self.kernel.CreateJobObjectW(None, None)
        if not self.job:
            raise OSError(ctypes.get_last_error(), "CreateJobObject")
        limits = _JobLimits(flags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
        self.kernel.SetInformationJobObject(self.job, 9, ctypes.byref(limits), ctypes.sizeof(limits))
        self.out = log.open("ab")
        try:
            self.proc = subprocess.Popen(argv, cwd=str(cwd), stdin=subprocess.DEVNULL, stdout=self.out,
                                         stderr=subprocess.STDOUT, creationflags=CREATE_SUSPENDED | NO_WINDOW)
        except OSError:
            self.out.close()
            self.kernel.CloseHandle(self.job)
            raise
        handle = wintypes.HANDLE(int(self.proc._handle))                 # noqa: SLF001 (Popen's process handle)
        ok = (self.kernel.AssignProcessToJobObject(self.job, handle)
              and self.kernel.SetProcessAffinityMask(handle, mask(threads)))
        if not ok:
            error = ctypes.get_last_error()
            self.proc.kill()                        # still suspended: it never ran off its threads
            self.close()
            raise OSError(error, "the load could not be pinned to its threads")
        ctypes.WinDLL("ntdll").NtResumeProcess(handle)

    def poll(self) -> int | None:
        return self.proc.poll()

    def pid(self) -> int:
        return self.proc.pid

    def stop(self) -> None:
        """Ends the program and every child it started."""
        if self.job:
            self.kernel.TerminateJobObject(self.job, 1)

    def close(self) -> int:
        """Waits for the program and gives its exit code."""
        try:
            code = self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.stop()
            code = self.proc.wait()
        if self.job:
            self.kernel.CloseHandle(self.job)
            self.job = None
        self.out.close()
        return code


def close_windows(pid: int) -> bool:
    """Asks the top-level windows of a process to close (WM_CLOSE), as a click on their close button. False without
    a window."""
    if sys.platform != "win32":
        return False
    user = ctypes.WinDLL("user32")
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _param):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True
    user.EnumWindows(each, 0)
    for hwnd in found:
        user.PostMessageW(hwnd, 0x0010, 0, 0)                      # WM_CLOSE
    return bool(found)
