# SPDX-License-Identifier: GPL-3.0-or-later
"""The line on the right of the portal's header (owner, 05-11-2026): the CPU's and the GPU's load and temperature,
then the date and the time, as in "CPU 12% 54°C | GPU 3% 61°C | Thursday 11/5/26 | 07:44 PM CEST". The clock is set
on the Settings page (ClockStyle, owner 05-11-2026): a 12- or 24-hour clock, with or without the seconds, in the
board's own time zone, Central European Time (CET, CEST in summer) or UTC.

Read from Windows without administrator rights and in any Windows language, a sample every 2 s (the window skips
them while it is minimized). The load is the change since the sample before, so the first sample has none.

CPU load: GetSystemTimes, as Task Manager's. GPU load: the performance counter Utilization Percentage of each GPU
Engine, by its English name, summed per engine over the processes, the busiest engine counted, as Task Manager's. GPU
temperature: the graphics driver's performance data (D3DKMT), the warmest hardware adapter's. CPU temperature: the
board's GPU driver, through its tool (core's sensors.py), which needs no administrator. What the board does not report
is left out of the line, never shown as a guess."""

from __future__ import annotations

import ctypes
import datetime
import re
import sys
import threading
import time
import zoneinfo
from collections.abc import Callable
from dataclasses import dataclass

from bc250_core.sensors import DriverTool, driver_values

# D3DKMT: KMTQAITYPE_ADAPTERTYPE and _ADAPTERPERFDATA; the adapter type's SoftwareDevice bit (Microsoft Basic Render)
ADAPTER_TYPE, ADAPTER_PERFDATA = 15, 62
SOFTWARE = 0x4
# PDH: the counter of every GPU engine of every process, its English name; values as doubles
ENGINE_COUNTER = r"\GPU Engine(*)\Utilization Percentage"
PDH_FMT_DOUBLE = 0x00000200
PDH_MORE_DATA = 0x800007D2
# An instance is "pid_<pid>_luid_<luid>_phys_<n>_eng_<n>_engtype_<type>": the engine is all but the process
ENGINE = re.compile(r"luid_(\w+?)_phys_(\d+)_eng_(\d+)")
CPU_EVERY = 6.0         # seconds between two reads of the CPU's temperature: each starts the driver's tool


class _Luid(ctypes.Structure):
    _fields_ = [("low", ctypes.c_ulong), ("high", ctypes.c_long)]


class _KmtAdapter(ctypes.Structure):            # D3DKMT_ADAPTERINFO
    _fields_ = [("handle", ctypes.c_uint32), ("luid", _Luid), ("sources", ctypes.c_ulong),
                ("precise", ctypes.c_int)]


class _Enum2(ctypes.Structure):                 # D3DKMT_ENUMADAPTERS2
    _fields_ = [("count", ctypes.c_ulong), ("adapters", ctypes.POINTER(_KmtAdapter))]


class _Query(ctypes.Structure):                 # D3DKMT_QUERYADAPTERINFO
    _fields_ = [("handle", ctypes.c_uint32), ("type", ctypes.c_int), ("data", ctypes.c_void_p),
                ("size", ctypes.c_uint32)]


class _PerfData(ctypes.Structure):              # D3DKMT_ADAPTER_PERFDATA: the temperature in tenths of °C
    _fields_ = [("index", ctypes.c_uint32), ("memory_frequency", ctypes.c_uint64),
                ("max_memory_frequency", ctypes.c_uint64), ("max_memory_frequency_oc", ctypes.c_uint64),
                ("memory_bandwidth", ctypes.c_uint64), ("pcie_bandwidth", ctypes.c_uint64),
                ("fan", ctypes.c_ulong), ("power", ctypes.c_ulong), ("temperature", ctypes.c_ulong),
                ("override", ctypes.c_ubyte)]


class _FileTime(ctypes.Structure):
    _fields_ = [("low", ctypes.c_ulong), ("high", ctypes.c_ulong)]

    def __int__(self) -> int:
        return self.high << 32 | self.low


class _CounterValue(ctypes.Structure):          # PDH_FMT_COUNTERVALUE with a double
    _fields_ = [("status", ctypes.c_ulong), ("value", ctypes.c_double)]


class _ItemW(ctypes.Structure):                 # PDH_FMT_COUNTERVALUE_ITEM_W
    _fields_ = [("name", ctypes.c_wchar_p), ("value", _CounterValue)]


def system_times() -> tuple[int, int] | None:
    """(busy, total) time of every core together since Windows started, in 100 ns; None when Windows does not say."""
    if sys.platform != "win32":
        return None
    idle, kernel, user = _FileTime(), _FileTime(), _FileTime()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        return None
    total = int(kernel) + int(user)                 # the kernel's time counts the idle time too
    return total - int(idle), total


def gpu_temperature() -> float | None:
    """The warmest hardware graphics adapter's temperature in °C, as Task Manager reads it; None when no driver
    says."""
    if sys.platform != "win32":
        return None
    gdi = ctypes.WinDLL("gdi32")
    found = _Enum2()
    if gdi.D3DKMTEnumAdapters2(ctypes.byref(found)) or not found.count:
        return None
    adapters = (_KmtAdapter * found.count)()
    found.adapters = adapters
    if gdi.D3DKMTEnumAdapters2(ctypes.byref(found)):
        return None
    warmest = None
    for adapter in adapters[:found.count]:
        kind, perf = ctypes.c_uint32(), _PerfData()
        query = _Query(adapter.handle, ADAPTER_TYPE, ctypes.cast(ctypes.byref(kind), ctypes.c_void_p),
                       ctypes.sizeof(kind))
        if not gdi.D3DKMTQueryAdapterInfo(ctypes.byref(query)) and not kind.value & SOFTWARE:
            query = _Query(adapter.handle, ADAPTER_PERFDATA, ctypes.cast(ctypes.byref(perf), ctypes.c_void_p),
                           ctypes.sizeof(perf))
            if not gdi.D3DKMTQueryAdapterInfo(ctypes.byref(query)) and perf.temperature:
                warmest = max(warmest or 0.0, perf.temperature / 10)
        gdi.D3DKMTCloseAdapter(ctypes.byref(ctypes.c_uint32(adapter.handle)))
    return warmest


class CpuTemperature:
    """The CPU's temperature in °C, called at every sample. The driver's tool is asked at most every CPU_EVERY seconds,
    on a thread, so its answer never holds up the window: a call gives the last value. None before the first answer,
    when the last one is old (the portal was minimized) and without the driver."""

    def __init__(self, tool: DriverTool | None = None, clock: Callable[[], float] = time.monotonic):
        self.tool = tool or DriverTool()
        self.clock = clock
        self._value: float | None = None
        self._read_at = self._asked_at = float("-inf")
        self.thread: threading.Thread | None = None

    def _ask(self) -> None:
        self._value = driver_values(self.tool.lines("telemetry", "1", "1"), []).cpu_temp
        self._read_at = self.clock()

    def __call__(self) -> float | None:
        now = self.clock()
        busy = self.thread is not None and self.thread.is_alive()
        if not busy and now - self._asked_at >= CPU_EVERY - 0.1 and self.tool.cli.is_file():
            self._asked_at = now
            self.thread = threading.Thread(target=self._ask, name="cpu-temperature", daemon=True)
            self.thread.start()
        return self._value if now - self._read_at < 2 * CPU_EVERY else None


class EngineCounters:
    """Windows' GPU Engine counters, opened once. read() is each instance's utilization in % since the read before:
    {} at the first read, and where Windows has no such counters."""

    def __init__(self):
        self._pdh = self._query = self._counter = None
        if sys.platform != "win32":
            return
        pdh = ctypes.WinDLL("pdh")
        query, counter = ctypes.c_void_p(), ctypes.c_void_p()
        if pdh.PdhOpenQueryW(None, None, ctypes.byref(query)):
            return
        if pdh.PdhAddEnglishCounterW(query, ENGINE_COUNTER, None, ctypes.byref(counter)):
            pdh.PdhCloseQuery(query)
            return
        self._pdh, self._query, self._counter = pdh, query, counter
        self._primed = False                        # a rate needs two samples: the first read has none

    def read(self) -> dict[str, float]:
        if self._pdh is None or self._pdh.PdhCollectQueryData(self._query):
            return {}
        if not self._primed:
            self._primed = True
            return {}
        size, count = ctypes.c_ulong(0), ctypes.c_ulong(0)
        status = self._pdh.PdhGetFormattedCounterArrayW(self._counter, PDH_FMT_DOUBLE, ctypes.byref(size),
                                                        ctypes.byref(count), None)
        if status & 0xFFFFFFFF != PDH_MORE_DATA or not size.value:
            return {}
        buffer = ctypes.create_string_buffer(size.value)
        if self._pdh.PdhGetFormattedCounterArrayW(self._counter, PDH_FMT_DOUBLE, ctypes.byref(size),
                                                  ctypes.byref(count), buffer):
            return {}
        items = ctypes.cast(buffer, ctypes.POINTER(_ItemW))
        return {items[i].name: items[i].value.value for i in range(count.value) if items[i].value.status == 0}


def busiest_engine(instances: dict[str, float]) -> float | None:
    """The busiest engine's utilization, its processes summed, as Task Manager's GPU load; None without engines."""
    engines: dict[tuple[str, ...], float] = {}
    for name, value in instances.items():
        if match := ENGINE.search(name):
            engines[match.groups()] = engines.get(match.groups(), 0.0) + value
    return max(0.0, min(100.0, max(engines.values()))) if engines else None


# The clock's time zones: the board's own, Central European Time (summer time included) or UTC.
ZONES = {"local": "The board's", "cet": "CET", "utc": "UTC"}
CET = "Europe/Amsterdam"        # CET in winter, CEST in summer, as every Central European zone


@dataclass(frozen=True)
class ClockStyle:
    """How the clock reads: 12 or 24 hours, the seconds or not, and the zone (a key of ZONES). The default is the
    clock as it always was."""
    hours: int = 12
    seconds: bool = False
    zone: str = "local"


def zone_of(style: ClockStyle) -> datetime.tzinfo | None:
    """The style's time zone; None for the board's own (and when the system lacks the zone's data)."""
    try:
        return datetime.timezone.utc if style.zone == "utc" else zoneinfo.ZoneInfo(CET) if style.zone == "cet" \
            else None
    except zoneinfo.ZoneInfoNotFoundError:
        return None


# The weekday and AM or PM stay English in any locale: %A and %p follow it, and Dutch or German has no AM or PM.
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def clock_text(now: datetime.datetime | None = None, style: ClockStyle = ClockStyle()) -> str:
    """'Thursday 11/5/26 | 07:44 PM CEST': the weekday, month/day/year, the time and its zone, in the style's time
    zone (the board's own by default); '19:44:05 CEST' with 24 hours and the seconds."""
    zone = zone_of(style)
    now = now or datetime.datetime.now().astimezone()       # the board's own, as it always was
    if zone is not None:
        now = now.astimezone(zone)
    name = now.tzname() or ""
    form = ("%H:%M" if style.hours == 24 else "%I:%M") + (":%S" if style.seconds else "")
    half = f" {'AM' if now.hour < 12 else 'PM'}" if style.hours != 24 else ""
    return f"{WEEKDAYS[now.weekday()]} {now.month}/{now.day}/{now:%y} | {now:{form}}{half}{' ' + name if name else ''}"


def _part(name: str, load: float | None, temperature: float | None) -> str:
    values = [f"{load:.0f}%" if load is not None else "", f"{temperature:.0f}°C" if temperature is not None else ""]
    values = [v for v in values if v]
    return f"{name} {' '.join(values)}" if values else ""


class Status:
    """Reads the CPU's and the GPU's load and temperature; line() is the header's line at this moment."""

    def __init__(self, times: Callable[[], tuple[int, int] | None] = system_times,
                 engines: Callable[[], dict[str, float]] | None = None,
                 temperature: Callable[[], float | None] = gpu_temperature,
                 cpu_temperature: Callable[[], float | None] | None = None):
        self.times, self.temperature = times, temperature
        self.cpu_temperature = cpu_temperature or CpuTemperature()
        self.engines = engines or EngineCounters().read
        self._cpu_prev: tuple[int, int] | None = None

    def cpu_load(self) -> float | None:
        now = self.times()
        prev, self._cpu_prev = self._cpu_prev, now
        if not now or not prev or now[1] <= prev[1]:
            return None
        return max(0.0, min(100.0, 100 * (now[0] - prev[0]) / (now[1] - prev[1])))

    def gpu_load(self) -> float | None:
        return busiest_engine(self.engines())

    def loads(self) -> str:
        """The CPU's and the GPU's part of the line, sampled now: 'CPU 12% 54°C | GPU 3% 61°C'."""
        cpu = _part("CPU", self.cpu_load(), self.cpu_temperature())
        gpu = _part("GPU", self.gpu_load(), self.temperature())
        return " | ".join(part for part in (cpu, gpu) if part)

    def line(self, now: datetime.datetime | None = None, style: ClockStyle = ClockStyle()) -> str:
        return " | ".join(part for part in (self.loads(), clock_text(now, style)) if part)
