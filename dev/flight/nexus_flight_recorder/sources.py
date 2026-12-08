# SPDX-License-Identifier: GPL-3.0-or-later
"""What Windows reports about the machine each second, read without an administrator and in any Windows language:

* the CPU's load from Windows' own times (GetSystemTimes), the memory and the committed memory from
  GlobalMemoryStatusEx;
* the CPU's clock, the queue of threads waiting for a CPU, the GPU's load and memory, the page file, the pages read
  from disk, the disk's busy time, the ACPI thermal zone and the busiest program from Windows' performance counters
  (PDH, by their English names, PdhAddEnglishCounterW), one query read once a second;
* the CPU's and GPU's temperature and the chip's power from AMD's driver library (ADL, atiadlxx.dll) where it is
  installed, else the GPU's temperature as Task Manager reads it (D3DKMT).

The counters, ADL and D3DKMT are Windows Portable Suite's (its core's chip.py and Smart Screen's values.py), tried
there on an AMD handheld. Every value is None where Windows has none, so its column stays empty. Standard library
only: the recorder runs it without Qt."""

from __future__ import annotations

import ctypes
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass

WINDOWS = sys.platform == "win32"
# The counters, by their English names (any Windows language)
COUNTERS = {
    "cpu_base": r"\Processor Information(_Total)\Processor Frequency",          # MHz, the base clock
    "cpu_performance": r"\Processor Information(_Total)\% Processor Performance",   # of the base: Task Manager's Speed
    "queue": r"\System\Processor Queue Length",         # threads ready to run, waiting for a CPU
    "gpu_engine": r"\GPU Engine(*)\Utilization Percentage",     # per process and engine
    "gpu_dedicated": r"\GPU Adapter Memory(*)\Dedicated Usage",  # bytes, per adapter
    "gpu_shared": r"\GPU Adapter Memory(*)\Shared Usage",
    "pagefile": r"\Paging File(_Total)\% Usage",
    "pages_in": r"\Memory\Pages Input/sec",             # pages read from disk to resolve hard faults
    "disk_idle": r"\PhysicalDisk(_Total)\% Idle Time",
    "zone_temp": r"\Thermal Zone Information(*)\High Precision Temperature",    # tenths of a kelvin
    "zone_limit": r"\Thermal Zone Information(*)\% Passive Limit",  # 100: not slowed down
    "process": r"\Process(*)\% Processor Time",         # of one CPU, so above 100 for a program on several
}
UNCAPPED = {"process", "gpu_engine"}        # a value above 100 is a real one there
PDH_FMT_DOUBLE = 0x00000200
PDH_FMT_NOCAP100 = 0x00008000
PDH_MORE_DATA = 0x800007D2
ENGINE = re.compile(r"_luid_(\w+?)_phys_(\d+)_eng_(\d+)_")
NOT_A_PROGRAM = {"_Total", "Idle"}
# ADL: ADL_PMLOG_SENSORS (adl_defines.h), the sensors read here; whole °C and W
ASIC_POWER, TEMPERATURE_GFX, TEMPERATURE_CPU = 23, 28, 32
SENSORS = 256                           # ADL_PMLOG_MAX_SENSORS
# D3DKMT: KMTQAITYPE_ADAPTERTYPE and _ADAPTERPERFDATA; the adapter type's SoftwareDevice bit (Microsoft Basic Render)
ADAPTER_TYPE, ADAPTER_PERFDATA = 15, 62
SOFTWARE = 0x4
MIB = 1 << 20


@dataclass(frozen=True)
class Reading:
    cpu_load: int | None = None             # percent, since the reading before
    cpu_mhz: int | None = None              # the CPU's clock now, as Task Manager's Speed
    cpu_temp: int | None = None             # °C (AMD's driver)
    queue: int | None = None                # threads waiting for a CPU
    gpu_load: int | None = None             # percent, the busiest engine of any adapter, as Task Manager's GPU
    gpu_temp: int | None = None             # °C
    chip_watts: int | None = None           # the whole chip's power (AMD's driver)
    zone_temp: float | None = None          # °C, the warmest ACPI thermal zone
    zone_limit: int | None = None           # percent, the lowest passive limit of the zones
    ram_used: int | None = None             # MiB
    ram_load: int | None = None             # percent
    commit_used: int | None = None          # MiB
    pagefile: int | None = None             # percent
    pages_in: int | None = None             # pages per second
    vram_used: int | None = None            # MiB, every adapter's dedicated memory in use
    shared_used: int | None = None          # MiB, the shared memory the adapters use
    disk_busy: int | None = None            # percent
    busiest: str = ""                       # the program with the most CPU time: its name only


class _Item(ctypes.Structure):          # PDH_FMT_COUNTERVALUE_ITEM_W with its PDH_FMT_COUNTERVALUE (a double)
    _fields_ = [("name", ctypes.c_wchar_p), ("status", ctypes.c_uint32), ("pad", ctypes.c_uint32),
                ("value", ctypes.c_double)]


class Counters:
    """Windows' performance counters, opened once: values() gives each counter's instances and values since the
    read before (the first read gives none: a rate needs two). Opening takes about a second, a read milliseconds."""

    def __init__(self, paths: dict[str, str] = COUNTERS):
        self._pdh = None
        self._query = ctypes.c_void_p()
        self._counters: dict[str, ctypes.c_void_p] = {}
        if not WINDOWS:
            return
        try:
            pdh = ctypes.WinDLL("pdh")
        except OSError:
            return
        if pdh.PdhOpenQueryW(None, None, ctypes.byref(self._query)):
            return
        pdh.PdhAddEnglishCounterW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_void_p]
        pdh.PdhGetFormattedCounterArrayW.argtypes = [ctypes.c_void_p, ctypes.c_uint32,
                                                     ctypes.POINTER(ctypes.c_uint32),
                                                     ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p]
        pdh.PdhCollectQueryData.argtypes = [ctypes.c_void_p]
        pdh.PdhCloseQuery.argtypes = [ctypes.c_void_p]
        for key, path in paths.items():
            counter = ctypes.c_void_p()
            if not pdh.PdhAddEnglishCounterW(self._query, path, None, ctypes.byref(counter)):
                self._counters[key] = counter
        self._pdh = pdh
        pdh.PdhCollectQueryData(self._query)

    def values(self) -> dict[str, dict[str, float]]:
        """{counter: {instance: value}}, a counter without a valid value left out."""
        if self._pdh is None or self._pdh.PdhCollectQueryData(self._query):
            return {}
        found = {}
        for key, counter in self._counters.items():
            form = PDH_FMT_DOUBLE | (PDH_FMT_NOCAP100 if key in UNCAPPED else 0)
            size, count = ctypes.c_uint32(0), ctypes.c_uint32(0)
            status = self._pdh.PdhGetFormattedCounterArrayW(counter, form, ctypes.byref(size), ctypes.byref(count),
                                                             None)
            if status & 0xFFFFFFFF != PDH_MORE_DATA or not size.value:
                continue
            buffer = ctypes.create_string_buffer(size.value)
            if self._pdh.PdhGetFormattedCounterArrayW(counter, form, ctypes.byref(size), ctypes.byref(count), buffer):
                continue
            items = ctypes.cast(buffer, ctypes.POINTER(_Item))
            found[key] = {items[n].name: items[n].value for n in range(count.value) if items[n].status in (0, 1)}
        return found

    def close(self) -> None:
        if self._pdh is not None:
            self._pdh.PdhCloseQuery(self._query)
            self._pdh = None


class _AdapterInfo(ctypes.Structure):           # ADL's AdapterInfo (Windows)
    _fields_ = [("size", ctypes.c_int), ("index", ctypes.c_int), ("udid", ctypes.c_char * 256),
                ("bus", ctypes.c_int), ("device", ctypes.c_int), ("function", ctypes.c_int), ("vendor", ctypes.c_int),
                ("name", ctypes.c_char * 256), ("display", ctypes.c_char * 256), ("present", ctypes.c_int),
                ("exist", ctypes.c_int), ("driver_path", ctypes.c_char * 256),
                ("driver_path_ext", ctypes.c_char * 256), ("pnp", ctypes.c_char * 256),
                ("os_display_index", ctypes.c_int)]


class _Sensor(ctypes.Structure):
    _fields_ = [("supported", ctypes.c_int), ("value", ctypes.c_int)]


class _PMLog(ctypes.Structure):                 # ADLPMLogDataOutput
    _fields_ = [("size", ctypes.c_int), ("sensors", _Sensor * SENSORS)]


_ALLOC = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_int)


class AmdSensors:
    """AMD's driver library, opened once: read() gives the CPU's and the GPU's temperature and the chip's power,
    None for each the driver does not report, and all None without AMD's driver."""

    def __init__(self):
        self._buffers: list = []                    # what ADL allocated through the callback: kept alive
        self._alloc = _ALLOC(self._allocate)
        self._adl = None
        self._context = ctypes.c_void_p()
        self._adapter = -1
        if WINDOWS:
            self._open()

    def _allocate(self, size: int) -> int:
        buffer = ctypes.create_string_buffer(size)
        self._buffers.append(buffer)
        return ctypes.addressof(buffer)

    def _open(self) -> None:
        try:
            adl = ctypes.CDLL("atiadlxx.dll")
        except OSError:
            return                                  # no AMD driver
        if adl.ADL2_Main_Control_Create(self._alloc, 1, ctypes.byref(self._context)):
            return
        count = ctypes.c_int()
        adl.ADL2_Adapter_NumberOfAdapters_Get(self._context, ctypes.byref(count))
        if count.value > 0:
            infos = (_AdapterInfo * count.value)()
            adl.ADL2_Adapter_AdapterInfo_Get(self._context, ctypes.byref(infos), ctypes.sizeof(infos))
            for info in infos:
                active = ctypes.c_int()
                adl.ADL2_Adapter_Active_Get(self._context, info.index, ctypes.byref(active))
                if active.value:
                    self._adapter = info.index
                    break
        if self._adapter < 0:
            adl.ADL2_Main_Control_Destroy(self._context)
            return
        self._adl = adl

    def read(self) -> tuple[int | None, int | None, int | None]:
        """(CPU °C, GPU °C, chip W)."""
        if self._adl is None:
            return None, None, None
        data = _PMLog()
        if self._adl.ADL2_New_QueryPMLogData_Get(self._context, self._adapter, ctypes.byref(data)):
            return None, None, None
        return _sensor(data, TEMPERATURE_CPU), _sensor(data, TEMPERATURE_GFX), _sensor(data, ASIC_POWER)

    def close(self) -> None:
        if self._adl is not None:
            self._adl.ADL2_Main_Control_Destroy(self._context)
            self._adl = None


def _sensor(data: _PMLog, index: int) -> int | None:
    sensor = data.sensors[index]
    return sensor.value if sensor.supported and sensor.value > 0 else None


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


class _PerfData(ctypes.Structure):              # D3DKMT_ADAPTER_PERFDATA: temperature in tenths of °C
    _fields_ = [("index", ctypes.c_uint32), ("memory_frequency", ctypes.c_uint64),
                ("max_memory_frequency", ctypes.c_uint64), ("max_memory_frequency_oc", ctypes.c_uint64),
                ("memory_bandwidth", ctypes.c_uint64), ("pcie_bandwidth", ctypes.c_uint64),
                ("fan", ctypes.c_ulong), ("power", ctypes.c_ulong), ("temperature", ctypes.c_ulong),
                ("override", ctypes.c_ubyte)]


def kmt_temperature() -> int | None:
    """The warmest hardware graphics adapter's temperature as Task Manager reads it; None when no driver says."""
    if not WINDOWS:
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
                warmest = max(warmest or 0, round(perf.temperature / 10))
        gdi.D3DKMTCloseAdapter(ctypes.byref(ctypes.c_uint32(adapter.handle)))
    return warmest


class _FileTime(ctypes.Structure):
    _fields_ = [("low", ctypes.c_ulong), ("high", ctypes.c_ulong)]

    def __int__(self) -> int:
        return self.high << 32 | self.low


def system_times() -> tuple[int, int] | None:
    """(idle, busy) time of every core together since Windows started, in 100 ns; None off Windows."""
    if not WINDOWS:
        return None
    idle, kernel, user = _FileTime(), _FileTime(), _FileTime()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        return None
    return int(idle), int(kernel) + int(user) - int(idle)          # the kernel's time counts its idle time too


class CpuLoad:
    """The CPU's load in %, as Task Manager's: the busy part of the time since the previous read (None at the first)."""

    def __init__(self, times: Callable[[], tuple[int, int] | None] = system_times):
        self._times = times
        self._last = times()

    def read(self) -> int | None:
        now = self._times()
        last, self._last = self._last, now
        if now is None or last is None:
            return None
        idle, busy = now[0] - last[0], now[1] - last[1]
        return round(100 * busy / (idle + busy)) if idle + busy > 0 else None


class _Memory(ctypes.Structure):        # MEMORYSTATUSEX
    _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32), ("total", ctypes.c_uint64),
                ("available", ctypes.c_uint64), ("total_page", ctypes.c_uint64), ("available_page", ctypes.c_uint64),
                ("total_virtual", ctypes.c_uint64), ("available_virtual", ctypes.c_uint64),
                ("available_extended", ctypes.c_uint64)]


def memory() -> tuple[int, int, int] | None:
    """(memory in use in MiB, Windows' memory load in %, committed memory in MiB); None off Windows."""
    if not WINDOWS:
        return None
    status = _Memory(length=ctypes.sizeof(_Memory))
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    return ((status.total - status.available) // MIB, status.load,
            (status.total_page - status.available_page) // MIB)


def uptime_s() -> int | None:
    """Seconds since Windows started (GetTickCount64); None off Windows."""
    if not WINDOWS:
        return None
    ticks = ctypes.windll.kernel32.GetTickCount64
    ticks.restype = ctypes.c_uint64
    return ticks() // 1000


def _one(values: dict[str, dict[str, float]], key: str) -> float | None:
    return next(iter(values[key].values()), None) if values.get(key) else None


def gpu_load(engines: dict[str, float]) -> int | None:
    """Task Manager's GPU: each engine's use added up over the programs, the busiest engine of any adapter."""
    per_engine: dict[tuple[str, ...], float] = {}
    for name, value in engines.items():
        found = ENGINE.search(name)
        if found:
            per_engine[found.groups()] = per_engine.get(found.groups(), 0.0) + value
    return round(max(0.0, min(100.0, max(per_engine.values())))) if per_engine else None


def busiest(programs: dict[str, float]) -> str:
    """The program with the most CPU time, its name without Windows' "#2" for a second copy."""
    found = [(value, name) for name, value in programs.items() if name not in NOT_A_PROGRAM and value > 0]
    return re.sub(r"#\d+$", "", max(found)[1]).replace(",", " ") if found else ""


def reading_from(values: dict[str, dict[str, float]], cpu_load: int | None,
                 memory_now: tuple[int, int, int] | None, amd: tuple[int | None, int | None, int | None],
                 kmt_temp: int | None) -> Reading:
    """A Reading from what was read: the counters' values, the CPU's load, memory() and AmdSensors.read()."""
    base, performance = _one(values, "cpu_base"), _one(values, "cpu_performance")
    queue, pagefile, pages_in, idle = (_one(values, key) for key in ("queue", "pagefile", "pages_in", "disk_idle"))
    zones, limits = values.get("zone_temp", {}), values.get("zone_limit", {})

    def mib(key: str) -> int | None:
        return round(sum(values[key].values()) / MIB) if values.get(key) else None
    used = memory_now or (None, None, None)
    return Reading(
        cpu_load=cpu_load, cpu_mhz=round(base * performance / 100) or None if base and performance else None,
        cpu_temp=amd[0], queue=None if queue is None else round(queue),
        gpu_load=gpu_load(values.get("gpu_engine", {})), gpu_temp=amd[1] or kmt_temp, chip_watts=amd[2],
        zone_temp=round(max(zones.values()) / 10 - 273.15, 1) if zones else None,
        zone_limit=round(min(limits.values())) if limits else None,
        ram_used=used[0], ram_load=used[1], commit_used=used[2],
        pagefile=None if pagefile is None else round(pagefile), pages_in=None if pages_in is None else round(pages_in),
        vram_used=mib("gpu_dedicated"), shared_used=mib("gpu_shared"),
        disk_busy=None if idle is None else round(max(0.0, min(100.0, 100 - idle))),
        busiest=busiest(values.get("process", {})))


class Sources:
    """The readers, opened once; read() once a second, close() at the end."""

    def __init__(self, counters: Counters | None = None, amd: AmdSensors | None = None, cpu: CpuLoad | None = None,
                 ram: Callable[[], tuple[int, int, int] | None] = memory,
                 kmt: Callable[[], int | None] = kmt_temperature):
        self.counters = counters or Counters()
        self.amd = amd or AmdSensors()
        self.cpu = cpu or CpuLoad()
        self._ram, self._kmt = ram, kmt

    def read(self) -> Reading:
        amd = self.amd.read()
        return reading_from(self.counters.values(), self.cpu.read(), self._ram(), amd,
                            None if amd[1] is not None else self._kmt())

    def close(self) -> None:
        self.counters.close()
        self.amd.close()
