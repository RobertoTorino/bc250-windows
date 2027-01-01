# SPDX-License-Identifier: GPL-3.0-or-later
"""The machine's live values as Windows gives them to a user without administrator rights, in any Windows language.
Win System Overlay reads them once a second.

* The CPU's load from Windows' own times (GetSystemTimes), the memory from GlobalMemoryStatusEx.
* The CPU's clock, the GPU's load and memory in use, the network and the disks from Windows' performance counters
  (PDH, by their English names, PdhAddEnglishCounterW), one query read once a second.
* The page files in use from EnumPageFiles.
* The memory each graphics adapter has, from D3DKMT (its segment sizes), the hardware adapters only.
* The CPU's and GPU's temperature and the chip's power from AMD's driver library (ADL, atiadlxx.dll) where it is
  installed, else the GPU's temperature as Task Manager reads it (D3DKMT).
* The NVMe drives' temperature from their health log (log page 02h), each disk opened with no access rights.
* On the board, the GPU's clock, voltage, temperature and power, the fan, the CPU's temperature (TSI) and the
  board's temperature from the board's GPU driver (bc250-windows-driver), asked directly at every read (kmd.py),
  without its tool bc250kmd_cli.exe (owner, 01-01-2027). DriverTool still runs that tool for the apps that read its
  lines, until each of them asks the driver itself.

A limit of the Windows driver: it gives nothing of the VRM. The voltage, current and temperature of the CPU's and
the GPU's rail and the board's 12 V input, which the Bazzite suite reads from the bc250_vrm module, have no answer
in the tool (asked on Windows on BC-250, 01-01-2027, driver 0x000700D8: telemetry, dpm, fan, cpu readback and
clock read). So Reading has no cpu_rail, gpu_rail, vin_mv or vrm_temp here.

Every value is None where Windows has none, so its row shows a dash."""

from __future__ import annotations

import ctypes
import os
import re
import struct
import subprocess
import sys
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import applog, kmd
from .platform import NO_WINDOW

WINDOWS = sys.platform == "win32"
# The counters, by their English names (any Windows language)
COUNTERS = {
    "cpu_base": r"\Processor Information(_Total)\Processor Frequency",          # MHz, the base clock
    "cpu_performance": r"\Processor Information(_Total)\% Processor Performance",   # of the base: Task Manager's Speed
    "gpu_engine": r"\GPU Engine(*)\Utilization Percentage",     # per process and engine
    "gpu_dedicated": r"\GPU Adapter Memory(*)\Dedicated Usage",  # bytes, per adapter
    "gpu_shared": r"\GPU Adapter Memory(*)\Shared Usage",        # the same, of the RAM
    "net_down": r"\Network Interface(*)\Bytes Received/sec",    # per network adapter; loopback is not one
    "net_up": r"\Network Interface(*)\Bytes Sent/sec",
    "disk_read": r"\PhysicalDisk(_Total)\Disk Read Bytes/sec",
    "disk_write": r"\PhysicalDisk(_Total)\Disk Write Bytes/sec",
}
UNCAPPED = {"gpu_engine", "process"}        # a value above 100 is a real one there
PDH_FMT_DOUBLE = 0x00000200
PDH_FMT_NOCAP100 = 0x00008000
PDH_MORE_DATA = 0x800007D2
ENGINE = re.compile(r"_luid_(\w+?)_phys_(\d+)_eng_(\d+)_")
# ADL: ADL_PMLOG_SENSORS (adl_defines.h), the sensors read here; whole °C and W
ASIC_POWER, TEMPERATURE_GFX, TEMPERATURE_CPU = 23, 28, 32
SENSORS = 256                           # ADL_PMLOG_MAX_SENSORS
# D3DKMT: KMTQAITYPE_GETSEGMENTSIZE, _ADAPTERTYPE and _ADAPTERPERFDATA; the adapter type's SoftwareDevice bit
SEGMENT_SIZE, ADAPTER_TYPE, ADAPTER_PERFDATA = 3, 15, 62
SOFTWARE = 0x4
# The NVMe drives: the disk class's interfaces; a disk on bus 17 (NVMe) answers log page 02h
DISK_INTERFACE = uuid.UUID("53f56307-b6bf-11d0-94f2-00a0c91efb8b")     # GUID_DEVINTERFACE_DISK
IOCTL_STORAGE_QUERY_PROPERTY = 0x2D1400
BUS_NVME = 17
# The board's GPU driver: its tool, which a user without an administrator may run. telemetry 1 1 gives one dpm, fan
# and vram line in about 50 ms, dpm the SMU's own voltage of the GPU in about 25 ms (read on the board, 15-12-2026).
DRIVER_CLI = Path(os.environ.get("ProgramFiles") or r"C:\Program Files") / "amdgpu-wddm" / "tools" / "bc250kmd_cli.exe"
DRIVER_TIMEOUT = 5
_KV = re.compile(r"(\w+)=(\S+)")
_SMU_MV = re.compile(r"\bgfx (\d+) mV\b")     # "gfx 824 mV no clock" or "gfx 824 mV 500 MHz"
_GFX_WATTS = re.compile(r"\bdpm\s.*\(gfx\s+([\d.]+) W")     # "34.1 W (gfx  7.2 W soc  2.0 W)", of a dpm line
PAGE = 4096                             # bytes in a page of Windows on this processor


@dataclass(frozen=True)
class Fan:
    label: str
    rpm: int


@dataclass(frozen=True)
class Reading:
    cpu_load: float | None = None           # percent, since the reading before
    cpu_mhz: int | None = None              # the CPU's clock now, as Task Manager's Speed
    cpu_temp: float | None = None           # °C (AMD's driver, else the board's driver: TSI)
    gpu_load: float | None = None           # percent, the busiest engine of any adapter, as Task Manager's GPU
    gpu_mhz: int | None = None              # the board's driver
    chip_watts: float | None = None         # the whole chip's power, CPU, GPU and the rest (AMD's or the board's driver)
    gpu_mv: int | None = None               # the GPU's core voltage, as the SMU reports it (the board's driver)
    gpu_temp: float | None = None           # °C
    vram: tuple[int, int | None] | None = None      # bytes in use, and the adapters' own memory (None: unknown)
    ram: tuple[int, int] | None = None      # bytes in use, total
    nvme_temp: float | None = None          # °C, the warmest NVMe drive
    net: tuple[float, float] | None = None  # bytes per second down and up, every network adapter or the chosen one
    disk: tuple[float, float] | None = None  # bytes per second read and written, every disk
    fans: tuple[Fan, ...] = ()              # spinning fans only, fastest first (the board's driver)
    board_temp: float | None = None         # °C, the board's own sensor (the board's driver); Windows only

    @property
    def fan(self) -> Fan | None:
        return self.fans[0] if self.fans else None


class _Item(ctypes.Structure):          # PDH_FMT_COUNTERVALUE_ITEM_W with its PDH_FMT_COUNTERVALUE (a double)
    _fields_ = [("name", ctypes.c_wchar_p), ("status", ctypes.c_uint32), ("pad", ctypes.c_uint32),
                ("value", ctypes.c_double)]


class Counters:
    """Windows' performance counters, opened once: values() gives each counter's instances and values since the
    read before (the first read gives none: a rate needs two)."""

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


class _SegmentSize(ctypes.Structure):           # D3DKMT_SEGMENTSIZEINFO
    _fields_ = [("dedicated_video", ctypes.c_uint64), ("dedicated_system", ctypes.c_uint64),
                ("shared_system", ctypes.c_uint64)]


def _adapters() -> list[tuple[int, int, int, int]]:
    """Each hardware graphics adapter as (its handle, its temperature in tenths of °C or 0, its own memory in bytes or
    0, the RAM it may take beside it in bytes or 0), Microsoft's software adapter left out; [] when D3DKMT gives none."""
    if not WINDOWS:
        return []
    gdi = ctypes.WinDLL("gdi32")
    found = _Enum2()
    if gdi.D3DKMTEnumAdapters2(ctypes.byref(found)) or not found.count:
        return []
    adapters = (_KmtAdapter * found.count)()
    found.adapters = adapters
    if gdi.D3DKMTEnumAdapters2(ctypes.byref(found)):
        return []

    def query(handle: int, kind: int, data) -> bool:
        return not gdi.D3DKMTQueryAdapterInfo(ctypes.byref(_Query(handle, kind, ctypes.cast(
            ctypes.byref(data), ctypes.c_void_p), ctypes.sizeof(data))))
    result = []
    for adapter in adapters[:found.count]:
        kind, perf, segments = ctypes.c_uint32(), _PerfData(), _SegmentSize()
        if query(adapter.handle, ADAPTER_TYPE, kind) and not kind.value & SOFTWARE:
            temperature = perf.temperature if query(adapter.handle, ADAPTER_PERFDATA, perf) else 0
            sized = query(adapter.handle, SEGMENT_SIZE, segments)
            result.append((adapter.handle, temperature, segments.dedicated_video if sized else 0,
                           segments.shared_system if sized else 0))
        gdi.D3DKMTCloseAdapter(ctypes.byref(ctypes.c_uint32(adapter.handle)))
    return result


def kmt_temperature() -> float | None:
    """The warmest hardware graphics adapter's temperature as Task Manager reads it; None when no driver says."""
    warmest = max((found[1] for found in _adapters()), default=0)
    return warmest / 10 if warmest else None


def vram_total() -> int | None:
    """The memory the hardware graphics adapters have of their own, in bytes; None when none says."""
    return sum(found[2] for found in _adapters()) or None


def vram_sizes() -> tuple[int, int] | None:
    """(The hardware graphics adapters' own memory, the RAM a GPU may take beside it), in bytes, as Windows has them;
    None when no adapter says."""
    found = _adapters()
    own = sum(one[2] for one in found)
    return (own, max(one[3] for one in found)) if own else None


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

    def read(self) -> float | None:
        now = self._times()
        last, self._last = self._last, now
        if now is None or last is None:
            return None
        idle, busy = now[0] - last[0], now[1] - last[1]
        return round(100 * busy / (idle + busy), 1) if idle + busy > 0 else None


class _Memory(ctypes.Structure):        # MEMORYSTATUSEX
    _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32), ("total", ctypes.c_uint64),
                ("available", ctypes.c_uint64), ("total_page", ctypes.c_uint64), ("available_page", ctypes.c_uint64),
                ("total_virtual", ctypes.c_uint64), ("available_virtual", ctypes.c_uint64),
                ("available_extended", ctypes.c_uint64)]


def memory() -> tuple[int, int] | None:
    """(memory in use, total memory) in bytes; None off Windows."""
    if not WINDOWS:
        return None
    status = _Memory(length=ctypes.sizeof(_Memory))
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    return status.total - status.available, status.total


class _PageFile(ctypes.Structure):      # ENUM_PAGE_FILE_INFORMATION, in pages
    _fields_ = [("size", ctypes.c_uint32), ("reserved", ctypes.c_uint32), ("total", ctypes.c_size_t),
                ("used", ctypes.c_size_t), ("peak", ctypes.c_size_t)]


def swap() -> tuple[int, int] | None:
    """(in use, in all) of Windows' page files in bytes, which are its swap; None without one, or off Windows."""
    if not WINDOWS:
        return None
    files = []
    kind = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(_PageFile), ctypes.c_wchar_p)
    each = kind(lambda _context, found, _name: files.append((found.contents.used, found.contents.total)) or 1)
    if not ctypes.WinDLL("psapi").EnumPageFilesW(each, None) or not files:
        return None
    return sum(used for used, _ in files) * PAGE, sum(total for _, total in files) * PAGE


def nvme_temperatures() -> list[int]:
    """Each NVMe drive's temperature in °C, from its health log; [] when there is none. A disk opens with no access
    rights: Windows then answers questions about it, and nothing reads or writes the disk."""
    if not WINDOWS:
        return []
    from ctypes import wintypes
    k, cm = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("cfgmgr32")
    k.CreateFileW.restype = wintypes.HANDLE
    k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                              wintypes.DWORD, wintypes.HANDLE]
    k.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                                  wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    guid = (ctypes.c_byte * 16).from_buffer_copy(DISK_INTERFACE.bytes_le)
    size = wintypes.ULONG()
    if cm.CM_Get_Device_Interface_List_SizeW(ctypes.byref(size), guid, None, 0) or not size.value:
        return []
    names = ctypes.create_unicode_buffer(size.value)
    if cm.CM_Get_Device_Interface_ListW(guid, None, names, size.value, 0):
        return []

    def ask(handle, query: bytes, length: int) -> bytes | None:
        buffer = ctypes.create_string_buffer(max(length, len(query)))
        ctypes.memmove(buffer, query, len(query))
        got = wintypes.DWORD()
        ok = k.DeviceIoControl(handle, IOCTL_STORAGE_QUERY_PROPERTY, buffer, len(query), buffer, len(buffer),
                               ctypes.byref(got), None)
        return buffer.raw[:got.value] if ok else None
    found = []
    for name in (n for n in names[:size.value].split("\0") if n):
        handle = k.CreateFileW(name, 0, 3, None, 3, 0, None)
        if handle in (None, wintypes.HANDLE(-1).value):
            continue
        try:
            described = ask(handle, struct.pack("<II", 0, 0) + bytes(4), 1024)      # StorageDeviceProperty
            if not described or len(described) < 32 or struct.unpack_from("<I", described, 28)[0] != BUS_NVME:
                continue
            # StorageDeviceProtocolSpecificProperty: NVMe, log page 02h, 512 bytes after the 40-byte description
            spec = struct.pack("<IIIIII", 3, 2, 2, 0, 40, 512) + bytes(16)
            answer = ask(handle, struct.pack("<II", 50, 0) + spec, 48 + 512)
            if answer:
                offset = struct.unpack_from("<I", answer, 8 + 16)[0]
                kelvin = struct.unpack_from("<H", answer, 8 + offset + 1)[0]
                if kelvin:
                    found.append(kelvin - 273)
        finally:
            k.CloseHandle(handle)
    return found


@dataclass(frozen=True)
class DriverValues:
    """What the board's GPU driver reports; all None on another machine."""
    gpu_mhz: int | None = None
    gpu_mv: int | None = None
    gpu_temp: float | None = None
    chip_watts: float | None = None         # the SMU's power: the whole chip, as Bazzite's PPT
    cpu_temp: float | None = None           # TSI, the CPU's own sensor as the board's fan controller reads it
    fans: tuple[Fan, ...] = ()
    gpu_watts: float | None = None          # the chip's graphics part alone
    board_temp: float | None = None         # the board's hardware monitor, beside its TSI reading


def _kv(lines: list[str], start: str) -> dict[str, str]:
    """The key=value pairs of the last line that starts with *start*."""
    return dict(_KV.findall(next((ln for ln in reversed(lines) if ln.startswith(f"{start} ")), "")))


def _number(values: dict[str, str], key: str) -> float | None:
    try:
        return float(values[key])
    except (KeyError, ValueError):
        return None


def _whole(values: dict[str, str], key: str) -> int | None:
    found = _number(values, key)
    return None if found is None else round(found)


def gpu_watts(dpm: list[str]) -> float | None:
    """The power of the chip's graphics part, from the newest dpm line of the tool's dpm answer that has it."""
    return next((float(found[1]) for line in reversed(dpm) if (found := _GFX_WATTS.search(line))), None)


def driver_values(telemetry: list[str], dpm: list[str]) -> DriverValues:
    """DriverValues from the tool's answers: the dpm and fan lines of telemetry 1 1, the smu metrics line of dpm. A fan
    line the driver marks not valid counts as none, and so do its two temperatures."""
    gpu, fan = _kv(telemetry, "dpm"), _kv(telemetry, "fan")
    if fan.get("valid") == "0":
        fan = {}
    volts = next((m for ln in dpm if ln.startswith("smu metrics:") and (m := _SMU_MV.search(ln))), None)
    rpm = _whole(fan, "rpm")
    return DriverValues(gpu_mhz=_whole(gpu, "gfx_mhz") or None, gpu_mv=int(volts.group(1)) if volts else None,
                        gpu_temp=_number(gpu, "temperature_c"), chip_watts=_number(gpu, "power_w"),
                        cpu_temp=_number(fan, "tsi_c"), fans=(Fan(f"Fan {fan.get('fan', 1)}", rpm),) if rpm else (),
                        gpu_watts=gpu_watts(dpm), board_temp=_number(fan, "board_c"))


class DriverReader:
    """The board's GPU driver asked directly at every read (kmd.py): no tool, no thread, 0.02 ms. All None on a machine
    without the board's driver."""

    def __init__(self, driver: kmd.Driver | None = None):
        self.driver = driver or kmd.Driver()

    def read(self) -> DriverValues:
        governor, monitor = self.driver.governor(), self.driver.monitor()
        power = governor or kmd.Governor(0, None, None, 0.0)
        board = monitor or kmd.Monitor(None, None)
        return DriverValues(gpu_mhz=power.mhz, gpu_mv=power.gpu_mv, gpu_temp=power.temperature,
                            chip_watts=power.chip_watts, cpu_temp=board.cpu_temp,
                            fans=tuple(Fan(f"Fan {number}", rpm) for number, rpm in board.fans),
                            gpu_watts=power.gpu_watts, board_temp=board.board_temp)

    def close(self) -> None:
        self.driver.close()


class DriverTool:
    """bc250kmd_cli.exe, read once a second on a thread of its own, so a slow answer never holds up a window. The first
    read() asks it at once, every later one gives the last values. All None without the tool (another GPU, or the
    driver is not installed)."""

    def __init__(self, cli: Path = DRIVER_CLI, run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
                 interval: float = 1.0):
        self.cli = cli
        self.run = run
        self.interval = interval
        self._values = DriverValues()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def lines(self, *args: str) -> list[str]:
        try:
            done = self.run([str(self.cli), *args], capture_output=True, text=True, timeout=DRIVER_TIMEOUT,
                            check=False, creationflags=NO_WINDOW)
        except (OSError, subprocess.SubprocessError) as error:
            applog.once(f"The GPU driver's tool gave no values. {type(error).__name__}.")
            return []
        if done.returncode:
            applog.once(f"The GPU driver's tool gave no values. It ended with exit code {done.returncode}.")
            return []
        return (done.stdout or "").splitlines()

    def poll(self) -> DriverValues:
        return driver_values(self.lines("telemetry", "1", "1"), self.lines("dpm"))

    def _loop(self) -> None:
        while not self._stop.wait(self.interval):
            self._values = self.poll()

    def read(self) -> DriverValues:
        if self._thread is None and not self._stop.is_set() and self.cli.is_file():
            self._values = self.poll()
            self._thread = threading.Thread(target=self._loop, name="driver-tool", daemon=True)
            self._thread.start()
        return self._values

    def close(self) -> None:
        self._stop.set()


def _one(values: dict[str, dict[str, float]], key: str) -> float | None:
    return next(iter(values[key].values()), None) if values.get(key) else None


def _total(values: dict[str, dict[str, float]], key: str) -> float | None:
    return sum(values[key].values()) if values.get(key) else None


def gpu_memory(values: dict[str, dict[str, float]]) -> int | None:
    """What the GPU uses, in bytes, from the counters: its own memory and what it takes of the RAM."""
    dedicated = _total(values, "gpu_dedicated")
    return None if dedicated is None else round(dedicated + (_total(values, "gpu_shared") or 0))


def gpu_load(engines: dict[str, float]) -> float | None:
    """Task Manager's GPU: each engine's use added up over the programs, the busiest engine of any adapter."""
    per_engine: dict[tuple[str, ...], float] = {}
    for name, value in engines.items():
        found = ENGINE.search(name)
        if found:
            per_engine[found.groups()] = per_engine.get(found.groups(), 0.0) + value
    return round(max(0.0, min(100.0, max(per_engine.values()))), 1) if per_engine else None


def reading_from(values: dict[str, dict[str, float]], cpu_load: float | None, ram: tuple[int, int] | None,
                 amd: tuple[int | None, int | None, int | None], kmt_temp: float | None, vram_size: int | None,
                 nvme: list[int], interface: str | None = None, driver: DriverValues = DriverValues()) -> Reading:
    """A Reading from what was read: the counters' values, the CPU's load, memory(), AmdSensors.read(), the
    adapters' memory, the NVMe drives' temperatures and the board's driver. AMD's driver comes first, then the
    board's, then D3DKMT's GPU temperature. The network is *interface*'s, or every adapter's for None; an adapter
    Windows does not list now gives no network value."""
    base, performance = _one(values, "cpu_base"), _one(values, "cpu_performance")
    dedicated = _total(values, "gpu_dedicated")
    if interface is None:
        down, up = _total(values, "net_down"), _total(values, "net_up")
    else:
        down, up = values.get("net_down", {}).get(interface), values.get("net_up", {}).get(interface)
    read, written = _one(values, "disk_read"), _one(values, "disk_write")
    return Reading(
        cpu_load=cpu_load, cpu_mhz=round(base * performance / 100) or None if base and performance else None,
        cpu_temp=amd[0] or driver.cpu_temp, gpu_load=gpu_load(values.get("gpu_engine", {})),
        gpu_mhz=driver.gpu_mhz, chip_watts=amd[2] or driver.chip_watts, gpu_mv=driver.gpu_mv,
        gpu_temp=amd[1] or driver.gpu_temp or kmt_temp, vram=(round(dedicated), vram_size) if dedicated is not None else None, ram=ram,
        nvme_temp=max(nvme) if nvme else None,
        net=(down, up) if down is not None and up is not None else None,
        disk=(read, written) if read is not None and written is not None else None,
        fans=tuple(sorted(driver.fans, key=lambda f: -f.rpm)), board_temp=driver.board_temp)


class Sensors:
    """The readers, opened once; read() once a second, close() at the end. Tests pass their own readers."""

    def __init__(self, counters: Counters | None = None, amd: AmdSensors | None = None, cpu: CpuLoad | None = None,
                 ram: Callable[[], tuple[int, int] | None] = memory,
                 kmt: Callable[[], float | None] = kmt_temperature,
                 vram: Callable[[], int | None] = vram_total,
                 nvme: Callable[[], list[int]] = nvme_temperatures,
                 driver: DriverReader | DriverTool | None = None):
        self.counters = counters or Counters()
        self.amd = amd or AmdSensors()
        self.driver = driver or DriverReader()
        self.cpu = cpu or CpuLoad()
        self._ram, self._kmt, self._nvme = ram, kmt, nvme
        self._vram_size = vram()                    # the adapters' own memory does not change while the app runs
        self.interface: str | None = None           # the network adapter read() measures; None: all of them
        self._interfaces: list[str] | None = None   # the adapters the last read listed
        self._values: dict[str, dict[str, float]] | None = None     # the counters at the last read

    def read(self) -> Reading:
        amd, driver = self.amd.read(), self.driver.read()
        values = self._values = self.counters.values()
        self._interfaces = sorted(values.get("net_down", {}))
        return reading_from(values, self.cpu.read(), self._ram(), amd,
                            None if amd[1] is not None or driver.gpu_temp is not None else self._kmt(),
                            self._vram_size, self._nvme(), self.interface, driver)

    def gpu_watts(self) -> float | None:
        """The power of the chip's graphics part, from the board's driver."""
        return self.driver.read().gpu_watts

    def gpu_memory(self) -> int | None:
        """What the GPU uses at the last read: its own memory and what it takes of the RAM."""
        if self._values is None:
            self.read()
        return gpu_memory(self._values or {})

    def swap(self) -> tuple[int, int] | None:
        """In use and in all; None without a page file."""
        return swap()

    def interfaces(self) -> list[str]:
        """The network adapters, as the counter Network Interface names them, in alphabetical order. Read once
        when nothing was read yet."""
        if self._interfaces is None:
            self.read()
        return list(self._interfaces or [])

    def close(self) -> None:
        self.counters.close()
        self.amd.close()
        self.driver.close()
