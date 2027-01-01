# SPDX-License-Identifier: GPL-3.0-or-later
"""The board's GPU driver (bc250kmd, of bc250-windows-driver) asked directly, without its tool bc250kmd_cli.exe (owner,
01-01-2027: the suite does not depend on the driver developer's tool). One call of Windows, D3DKMTEscape with the
driver's private data, reads what the driver publishes: its clock governor (RUN_DPM), the board's hardware monitor
(RUN_HWMON) and its own log (GET_LOG). All are reads every user may do. The driver answers them from a copy it keeps, so a call touches no
hardware: it took 0.02 ms on Windows on BC-250 (01-01-2027), where the tool took 19 ms and a new program each time.

The layouts are upstream's: driver/kmd/bc250kmd_escape.h of D-Ogi/amdgpu-wddm at the commit bc250-windows-driver pins
(e5210d3, driver 0.7.216). Each has an ABI number of its own, which the driver checks, so an answer in another layout
is refused and read as no values, never as wrong ones. When the pin moves, compare that file with the structures here.

Only the BC-250's own GPU is asked (PCI 1002:13FE): no other maker's driver ever gets this question."""

from __future__ import annotations

import ctypes
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass

from . import applog

WINDOWS = sys.platform == "win32"
MAGIC = 0x30353242                      # BC250_ESCAPE_MAGIC, "B250"
RUN_DPM, RUN_HWMON = 23, 27             # BC250_ESCAPE_RUN_DPM, BC250_ESCAPE_RUN_HWMON
GET_LOG = 12                            # BC250_ESCAPE_GET_LOG: the driver's log, a page of LOG_LINES from a line on
LOG_LINES, LOG_TEXT = 64, 160           # BC250_LOG_MAX_LINES, BC250_LOG_TEXT
LOG_PAGES = 1024                        # pages one read takes at most: eight times the driver's whole log
DONE = 0                                # BC250_ESCAPE_STATUS_DONE
DPM_ABI, HWMON_ABI = 3, 1               # the governor with the SMU's metrics table (248 bytes), the monitor (216)
NO_SYNC = 0x8                           # D3DDDI_ESCAPEFLAGS.NoAdapterSynchronization: the only flag both reads take
DPM_TEMPERATURE, DPM_POWER = 128, 8192  # BC250_DPM_FLAG_*: the temperature is this tick's, the metrics are fresh
HWMON_VALID, HWMON_FRESH = 1, 4         # BC250_HWMON_FLAG_*: the chip is the known one and reads, the sample is new
SOURCE_CPU, SOURCE_BOARD = 0x46, (0x08, 0x09)       # the CPU over SB-TSI, the board's two thermistors
BOARD_GPU = (0x1002, 0x13FE)            # the BC-250's GPU
DEVICE_IDS = 31                         # KMTQAITYPE_PHYSICALADAPTERDEVICEIDS
RETRY = 10.0                            # s before a machine without the driver is looked at again
# What only Win Board Test's board-test.ps1 asks, in C# of its own. Its places in the answers are tested against the
# layouts here: the governor's clock steps with their voltage, and the CPU's own readback
RUN_DPM_CURVE, RUN_CPU = 28, 29         # BC250_ESCAPE_RUN_DPM_CURVE, BC250_ESCAPE_RUN_CPU
CURVE_ABI, CPU_ABI = 1, 1               # 360 and 296 bytes
CURVE_POINTS, CPU_SLOTS = 11, 8         # BC250_DPM_CURVE_POINTS: 1000 to 2000 MHz. BC250_CPU_CORE_SLOTS
CURVE_VALID = 1                         # BC250_DPM_CURVE_FLAG_VALID: the governor's state was read
CPU_READBACK = 1                        # BC250_CPU_OP_READBACK: the driver asks the chip, and sets nothing
CPU_TEMPERATURE = 4096                  # BC250_CPU_FLAG_TEMP_VALID: the temperature was read on this message
HARDWARE = 0x1                          # D3DDDI_ESCAPEFLAGS.HardwareAccess: what the readback takes, and an administrator

# Windows' ULONG and LONG are 32 bits. ctypes' c_ulong is 64 on Linux, where the wiki's job imports this module
_U, _L, _Q = ctypes.c_uint32, ctypes.c_int32, ctypes.c_uint64
_HEAD = [("magic", _U), ("command", _U), ("status", _U), ("version", _U), ("nt_status", _U), ("abi", _U), ("op", _U),
         ("flags", _U)]


class Dpm(ctypes.Structure):                    # BC250_ESCAPE_DPM_EX, ABI 3
    _fields_ = [*_HEAD, ("mode", _U), ("requested", _U), ("reason", _U), ("throttle", _U),
                ("max_mhz", _U), ("cap_mhz", _U), ("target_mhz", _U), ("want_mhz", _U),
                ("current_mhz", _U), ("current_mv", _U), ("observed_mhz", _U), ("observed_vid", _U),
                ("temperature_mc", _L), ("busy", _U), ("busy_avg", _U),
                ("raises", _U), ("lowers", _U), ("thermal_events", _U), ("errors", _U), ("resyncs", _U),
                ("ticks", _Q), ("busy_time", _Q), ("uptime_ms", _Q), ("generation", _Q), ("expected_generation", _Q),
                ("submit_busy", _U), ("sdma_busy", _U),
                ("idle_mhz", _U), ("idle_hold_ms", _U), ("idle_busy", _U), ("idle_entries", _U), ("idle_exits", _U),
                ("idle_refusals", _U), ("idle_ms", _Q),
                # BC250_DPM_METRICS, the SMU's own table
                ("metrics_state", _U), ("metrics_age_ms", _U), ("metrics_reads", _U), ("metrics_failures", _U),
                ("socket_mw", _U), ("socket_avg_mw", _U), ("gfx_mw", _U), ("soc_mw", _U), ("gfx_mv", _U), ("soc_mv", _U),
                ("gfx_mhz", _U), ("gfx_temperature_cc", _U), ("soc_temperature_cc", _U), ("throttler", _U)]


class Hwmon(ctypes.Structure):                  # BC250_ESCAPE_HWMON, ABI 1
    _fields_ = [*_HEAD, ("base_port", _U), ("customer", _U), ("ec_version", _U), ("ec_build", _U), ("fan_mask", _U),
                ("duty_mask", _U), ("mode", _U), ("rpm", _U * 8), ("duty", _U * 8), ("temperature_mc", _L * 4),
                ("source", _U * 4), ("age_ms", _U), ("samples", _Q), ("errors", _Q), ("retries", _Q), ("generation", _Q),
                ("reason", _U), ("engine", _U), ("rpm_valid", _U), ("duty_valid", _U), ("refusals", _Q)]


class _LogLine(ctypes.Structure):               # BC250_LOG_LINE
    _fields_ = [("sequence", _U), ("milliseconds", _U), ("text", ctypes.c_char * LOG_TEXT)]


class Log(ctypes.Structure):                    # BC250_ESCAPE_LOG: its head has no layout number and no operation
    _fields_ = [("magic", _U), ("command", _U), ("status", _U), ("version", _U), ("nt_status", _U), ("flags", _U),
                ("first", _U), ("total", _U), ("lost", _U), ("above", _U), ("returned", _U), ("next", _U),
                ("head_lines", _U), ("ring_lines", _U), ("summary_from", _U), ("lines", _LogLine * LOG_LINES)]


class Curve(ctypes.Structure):                  # BC250_ESCAPE_DPM_CURVE, ABI 1
    _fields_ = [*_HEAD, ("trial_ms", _U), ("trial_left_ms", _U), ("serial", _U), ("applied", _U), ("error", _U),
                ("error_level", _U), ("first_mhz", _U), ("step_mhz", _U), ("points", _U),
                ("candidate_mv", _U * CURVE_POINTS), ("active_mv", _U * CURVE_POINTS), ("stored_mv", _U * CURVE_POINTS),
                ("default_mv", _U * CURVE_POINTS), ("floor_mv", _U * CURVE_POINTS),
                ("level", _U), ("level_mhz", _U), ("level_mv", _U), ("observed_mhz", _U), ("observed_vid", _U),
                ("temperature_mc", _L), ("ceiling_mhz", _U), ("mode", _U),
                ("sets", _U), ("keeps", _U), ("cancels", _U), ("reverts", _U),
                ("generation", _Q), ("expected_generation", _Q), ("reserved", _U * 2)]


class Cpu(ctypes.Structure):                    # BC250_ESCAPE_CPU, ABI 1
    _fields_ = [*_HEAD, ("trial_ms", _U), ("trial_left_ms", _U), ("serial", _U), ("error", _U), ("given", _U),
                ("max_mhz", _U), ("uv_steps", _U), ("temp_c", _U),
                ("applied_max_mhz", _U), ("applied_uv_steps", _U), ("applied_temp_c", _U),
                ("stored_max_mhz", _U), ("stored_uv_steps", _U), ("stored_temp_c", _U),
                ("baseline_max_mhz", _U), ("baseline_uv_steps", _U), ("baseline_temp_c", _U),
                ("voltage_mv", _U), ("gpu_voltage_mv", _U), ("cap_c", _U), ("features", _U),
                ("core_mhz", _U * CPU_SLOTS), ("pstate_mhz", _U * CPU_SLOTS), ("cores", _U), ("threads", _U),
                ("core_mask", _U), ("core_mask_stored", _U),
                ("last_queue", _U), ("last_message", _U), ("last_status", _U), ("last_parameter", _U),
                ("temperature_mc", _L), ("search_step", _U), ("search_best", _U), ("search_fail", _U),
                ("search_tested", _U), ("reads", _U), ("writes", _U), ("refusals", _U), ("reverts", _U),
                ("revert_retries", _U), ("revert_failures", _U), ("whea_events", _U), ("checksum_errors", _U),
                ("loaded", _U), ("generation", _Q), ("expected_generation", _Q), ("reserved", _U * 2)]


# what the driver takes, to the byte
assert ctypes.sizeof(Dpm) == 248 and ctypes.sizeof(Hwmon) == 216 and ctypes.sizeof(Log) == 10812
assert ctypes.sizeof(Curve) == 360 and ctypes.sizeof(Cpu) == 296


class _Adapter(ctypes.Structure):               # D3DKMT_ADAPTERINFO
    _fields_ = [("handle", ctypes.c_uint32), ("luid_low", ctypes.c_uint32), ("luid_high", ctypes.c_int32),
                ("sources", ctypes.c_ulong), ("precise", ctypes.c_int)]


class _Enum2(ctypes.Structure):                 # D3DKMT_ENUMADAPTERS2
    _fields_ = [("count", ctypes.c_ulong), ("adapters", ctypes.POINTER(_Adapter))]


class _Query(ctypes.Structure):                 # D3DKMT_QUERYADAPTERINFO
    _fields_ = [("handle", ctypes.c_uint32), ("type", ctypes.c_int), ("data", ctypes.c_void_p),
                ("size", ctypes.c_uint32)]


class _DeviceIds(ctypes.Structure):             # D3DKMT_QUERY_DEVICE_IDS
    _fields_ = [("index", ctypes.c_uint32), ("vendor", ctypes.c_uint32), ("device", ctypes.c_uint32),
                ("sub_vendor", ctypes.c_uint32), ("sub_system", ctypes.c_uint32), ("revision", ctypes.c_uint32),
                ("bus", ctypes.c_uint32)]


class _Escape(ctypes.Structure):                # D3DKMT_ESCAPE; type 0 is D3DKMT_ESCAPE_DRIVERPRIVATE
    _fields_ = [("adapter", ctypes.c_uint32), ("device", ctypes.c_uint32), ("type", ctypes.c_int),
                ("flags", ctypes.c_uint32), ("data", ctypes.c_void_p), ("size", ctypes.c_uint32),
                ("context", ctypes.c_uint32)]


@dataclass(frozen=True)
class Governor:
    """What the clock governor publishes. A value the driver has no fresh reading of is None."""
    version: int                            # the driver's own: 0x000700D8 is 0.7.216
    mhz: int | None                         # the GPU clock the governor set
    temperature: float | None               # the chip, °C
    busy: float                             # the GPU's load in the last tick, percent
    gpu_mv: int | None = None               # the graphics rail as the SMU measures it
    soc_mv: int | None = None               # the processor's rail
    chip_watts: float | None = None         # the whole chip, processor and graphics
    gpu_watts: float | None = None
    soc_watts: float | None = None
    busy_avg: float = 0.0                   # the load's running average, percent
    max_mhz: int | None = None              # the highest clock the governor goes to
    smu_temp: float | None = None           # the graphics part as the SMU's table has it, °C: Bazzite's edge sensor


@dataclass(frozen=True)
class Monitor:
    """What the board's hardware monitor reads."""
    cpu_temp: float | None                  # the CPU's own sensor (TSI), °C
    board_temp: float | None                # the warmer of the board's two thermistors, °C
    fans: tuple[tuple[int, int], ...] = ()  # each fan that turns: its number from 1 and its RPM


@dataclass(frozen=True)
class LogLine:
    number: int                             # counted from 0 since the driver was loaded
    seconds: float                          # since the driver was loaded
    text: str


@dataclass(frozen=True)
class DriverLog:
    """The driver's own log from a line on. It is in the driver's memory only, so it is gone after a crash."""
    total: int                              # lines written since the driver was loaded
    lost: int                               # lines its ring has overwritten
    lines: tuple[LogLine, ...]


def governor_of(data: Dpm) -> Governor:
    fresh = bool(data.flags & DPM_POWER)

    def metric(value: int, scale: float = 1) -> float | None:
        return value / scale if fresh and value else None
    millivolts = [round(found) if (found := metric(value)) else None for value in (data.gfx_mv, data.soc_mv)]
    return Governor(data.version, data.current_mhz or None,
                    data.temperature_mc / 1000 if data.flags & DPM_TEMPERATURE else None, data.busy / 10,
                    millivolts[0], millivolts[1], metric(data.socket_mw, 1000), metric(data.gfx_mw, 1000),
                    metric(data.soc_mw, 1000), data.busy_avg / 10, data.max_mhz or None,
                    metric(data.gfx_temperature_cc, 100))


def monitor_of(data: Hwmon) -> Monitor:
    """Nothing when the driver marks the sample not valid or not fresh: then its numbers are no readings."""
    if data.flags & (HWMON_VALID | HWMON_FRESH) != HWMON_VALID | HWMON_FRESH:
        return Monitor(None, None)
    found = [(data.source[slot], data.temperature_mc[slot] / 1000) for slot in range(4) if data.source[slot]]
    board = [degrees for source, degrees in found if source in SOURCE_BOARD]
    fans = tuple((slot + 1, data.rpm[slot]) for slot in range(8)
                 if data.fan_mask >> slot & 1 and data.rpm_valid >> slot & 1 and data.rpm[slot])
    return Monitor(next((degrees for source, degrees in found if source == SOURCE_CPU), None),
                   max(board) if board else None, fans)


class Driver:
    """The BC-250's GPU, opened at the first question and kept open. Every answer is None on a machine without the
    board's driver, which is looked for again every RETRY seconds."""

    def __init__(self, gdi=None, clock: Callable[[], float] = time.monotonic):
        self._gdi = gdi
        self._clock = clock
        self._handle = 0
        self._looked: float | None = None

    def _library(self):
        if self._gdi is None:
            self._gdi = ctypes.WinDLL("gdi32")
        return self._gdi

    def _open(self) -> int:
        """The handle of the BC-250's GPU, 0 when this machine has none."""
        gdi, found = self._library(), _Enum2()
        if gdi.D3DKMTEnumAdapters2(ctypes.byref(found)) or not found.count:
            return 0
        adapters = (_Adapter * found.count)()
        found.adapters = adapters
        if gdi.D3DKMTEnumAdapters2(ctypes.byref(found)):
            return 0
        kept = 0
        for adapter in adapters[:found.count]:
            ids = _DeviceIds()
            query = _Query(adapter.handle, DEVICE_IDS, ctypes.cast(ctypes.byref(ids), ctypes.c_void_p), ctypes.sizeof(ids))
            if not kept and not gdi.D3DKMTQueryAdapterInfo(ctypes.byref(query)) and (ids.vendor, ids.device) == BOARD_GPU:
                kept = adapter.handle
            else:
                gdi.D3DKMTCloseAdapter(ctypes.byref(ctypes.c_uint32(adapter.handle)))
        return kept

    def ask(self, data: ctypes.Structure) -> bool:
        """*data* sent to the driver and filled with its answer; False when it gave none."""
        if not WINDOWS and self._gdi is None:
            return False
        if not self._handle:
            now = self._clock()
            if self._looked is not None and now - self._looked < RETRY:
                return False
            self._looked = now
            try:
                self._handle = self._open()
            except OSError:
                self._handle = 0
            if not self._handle:
                return False
        call = _Escape(self._handle, 0, 0, NO_SYNC, ctypes.cast(ctypes.byref(data), ctypes.c_void_p),
                       ctypes.sizeof(data), 0)
        status = self._library().D3DKMTEscape(ctypes.byref(call))
        if status:                      # the driver was installed again, or it takes another layout
            applog.once(f"The GPU driver gave no values. Windows answered {status & 0xFFFFFFFF:#010x}.")
            self.close()
            self._looked = self._clock()
            return False
        if data.status != DONE:
            applog.once(f"The GPU driver gave no values. It answered with status {data.status}.")
            return False
        return True

    def governor(self) -> Governor | None:
        data = Dpm(magic=MAGIC, command=RUN_DPM, abi=DPM_ABI)
        return governor_of(data) if self.ask(data) else None

    def monitor(self) -> Monitor | None:
        data = Hwmon(magic=MAGIC, command=RUN_HWMON, abi=HWMON_ABI)
        return monitor_of(data) if self.ask(data) else None

    def log(self, first: int = 0) -> DriverLog | None:
        """The driver's log from line *first* on, read a page at a time. A line the ring has overwritten is not in it:
        the numbers show the gap. None without the driver."""
        found: list[LogLine] = []
        data = Log()
        for _page in range(LOG_PAGES):
            data = Log(magic=MAGIC, command=GET_LOG, first=first)
            if not self.ask(data):
                return None
            found += [LogLine(line.sequence, line.milliseconds / 1000, line.text.decode("utf-8", "replace").rstrip())
                      for line in data.lines[:min(data.returned, LOG_LINES)]]
            if not data.returned:
                break
            first = data.next
        return DriverLog(data.total, data.lost, tuple(found))

    def close(self) -> None:
        if self._handle:
            self._library().D3DKMTCloseAdapter(ctypes.byref(ctypes.c_uint32(self._handle)))
            self._handle = 0
