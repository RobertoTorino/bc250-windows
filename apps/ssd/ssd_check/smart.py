# SPDX-License-Identifier: GPL-3.0-or-later
"""The NVMe drives' SMART values as Windows gives them to a user without administrator rights (owner, 04-11-2026:
much simpler than CrystalDiskInfo, only the health percentage, the power cycle count and the power-on hours). disks.py
asks Windows; this turns its answers into drives.

NVMe only (owner, 07-12-2026): Windows gives a SATA drive's SMART values to an administrator only. The values come
from the drive's health log (NVMe log page 02h): the hours, the power cycles and "percentage used"; health is 100
minus that (it passes 100 when the drive outlives its rated endurance, so health stops at 0). Its critical warning
lists what the drive itself flags (spare, temperature, degraded, readonly, ...).

The specs come from the same places: the firmware and the serial from the drive's descriptor, the data read and written
from the health log (in units of 1,000 sectors of 512 bytes), the NVMe version from Identify Controller and the PCIe
link from the drive's controller and the port above it. Windows has no firmware catalog: the Update pill names the
drive's maker and opens the maker's firmware page (owner, 07-12-2026), or a web search for one.

A drive's serial number is personal data: never logged, and the window shows it only when asked (owner, 05-11-2026)."""

from __future__ import annotations

import re
import shutil
import struct
import time
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from . import disks, rated

BUS_NVME = 17                   # STORAGE_BUS_TYPE's BusTypeNvme
DATA_UNIT = 512_000             # the health log counts data in thousands of 512-byte units
# What a PCIe link carries at most, in MB/s, after its line code: per lane by generation
PCIE_LANE_MBPS = {1: 250, 2: 500, 3: 985, 4: 1969, 5: 3938, 6: 7563}
# The critical warning's bits, by udisks' names for them (main_window.WARNINGS words them)
WARNING_BITS = ("spare", "temperature", "degraded", "readonly", "volatile_mem", "pmr_readonly")

# The makers' own firmware pages, by the model as the drive reports it: checked 07-12-2026 to offer the firmware
SEARCH = "https://www.google.com/search?q="
FIRMWARE_PAGES = (
    (r"Samsung\b", "Samsung", "https://semiconductor.samsung.com/consumer-storage/support/tools/"),
    (r"SH[GP]P\d", "SK hynix", "https://ssd.skhynix.com/download/"),
)


class Source(Protocol):
    """Where the answers come from: disks.Windows, or recorded ones in the tests."""

    def disks(self) -> list[disks.Disk]: ...

    def volumes(self) -> list[tuple[list[str], list[int]]]: ...


class SmartError(RuntimeError):
    pass


@dataclass
class Drive:
    path: str                               # \\.\PhysicalDriveN: the drive while the app runs
    model: str
    device: str = ""                        # "Disk 0", as Disk Management numbers it
    size: int = 0                           # bytes
    bus: str = "NVMe"
    health: int | None = None               # percent of its life left; None: not reported
    health_source: str = ""                 # where the health comes from
    power_cycles: int | None = None
    hours: int | None = None
    warnings: list[str] = field(default_factory=list)   # what the drive itself flags
    updated: float = 0                      # when the values were read (Unix time); 0: unknown
    error: str = ""                         # the health log could not be read: what Windows said
    firmware: str = ""                      # the firmware's version
    serial: str = field(default="", repr=False)     # personal data: shown only when asked, never logged
    interface: str = ""                     # "NVMe 2.0"
    speed: str = ""                         # the link now: "PCIe 3.0 x4"
    speed_tip: str = ""                     # what the link could do
    link_mbps: int | None = None            # what the link now carries at most, MB/s
    drive_mbps: int | None = None           # what the drive's own fastest link carries
    board_link: str = ""                    # the board's port: the most it offers ("PCIe 3.0 x4")
    board_mbps: int | None = None           # what that carries at most, MB/s
    rated_read: int | None = None           # the maker's rated speeds, MB/s (rated.py); None: not in the list
    rated_write: int | None = None
    mounts: list[str] = field(default_factory=list, repr=False)  # where its volumes are mounted
    file_systems: list[str] = field(default_factory=list, repr=False)   # one mount path per mounted volume
    data_read: int | None = None            # bytes the host read and wrote in all
    data_written: int | None = None
    maker: str = ""                         # the maker with a firmware page; "": unknown
    firmware_url: str = ""                  # the maker's firmware page, or a web search for one

    @property
    def label(self) -> str:
        """The drive as the window names it: model, device and size (never the serial)."""
        parts = [p for p in (self.device, size_text(self.size) if self.size else "") if p]
        return f"{self.model or 'Unknown drive'} ({', '.join(parts)})" if parts else (self.model or "Unknown drive")


def size_text(size: int) -> str:
    """Bytes as a drive's label gives them: decimal units (a 2 TB drive is 2.0 TB)."""
    value = float(size)
    for unit in ("B", "kB", "MB", "GB", "TB"):
        if value < 1000 or unit == "TB":
            return f"{value:.0f} {unit}" if unit in ("B", "kB") else f"{value:.1f} {unit}"
        value /= 1000
    return f"{value:.1f} TB"


def text_at(raw: bytes, offset: int) -> str:
    """A string the descriptor points to at *offset*; "" when it gives none."""
    if not offset or offset >= len(raw):
        return ""
    end = raw.find(b"\0", offset)
    return raw[offset:end if end >= 0 else len(raw)].decode("ascii", errors="replace").strip()


def descriptor(raw: bytes) -> tuple[str, str, str, str, int]:
    """STORAGE_DEVICE_DESCRIPTOR: (vendor, model, firmware, serial, bus type)."""
    vendor, product, revision, serial, bus = struct.unpack_from("<IIIII", raw, 12)
    return text_at(raw, vendor), text_at(raw, product), text_at(raw, revision), text_at(raw, serial), bus


def health_values(drive: Drive, log: bytes) -> None:
    """The NVMe health log (02h): critical warning (byte 0), percentage used (5) and 16-byte counters."""
    def counter(at: int) -> int:
        return int.from_bytes(log[at:at + 16], "little")

    drive.warnings = [name for bit, name in enumerate(WARNING_BITS) if log[0] & (1 << bit)]
    drive.health, drive.health_source = max(0, 100 - log[5]), "100 minus percentage used"
    drive.data_read, drive.data_written = counter(32) * DATA_UNIT, counter(48) * DATA_UNIT
    drive.power_cycles, drive.hours = counter(112), counter(128)


def nvme_version(identify: bytes | None) -> str:
    """The NVMe version Identify Controller gives (VER, byte 80): "2.0"; "" when there is none."""
    if not identify or len(identify) < 84:
        return ""
    version = struct.unpack_from("<I", identify, 80)[0]
    return f"{version >> 16}.{(version >> 8) & 0xff}" if version else ""


def pcie(speed: int | None, width: int | None) -> str:
    """"PCIe 3.0 x4" from Windows' speed (the generation's number) and width; "" when unknown."""
    return f"PCIe {speed}.0 x{width}" if speed in PCIE_LANE_MBPS and width else ""


def pcie_mbps(speed: int | None, width: int | None) -> int | None:
    """What a PCIe link carries at most, MB/s: its lanes times a lane of its generation."""
    lane = PCIE_LANE_MBPS.get(speed or 0)
    return lane * width if lane and width else None


def link(drive: Drive, controller: disks.Link, port: disks.Link) -> None:
    """The drive's link, from its controller, and the most the board's port offers, from the port above it. Windows
    does not report every port's link: then the board's side stays unknown."""
    now, most = pcie(controller.speed, controller.width), pcie(controller.max_speed, controller.max_width)
    if now:
        drive.speed = now
        drive.speed_tip = f"The drive can do {most}" if most and most != now else "As fast as the drive goes"
        drive.link_mbps = pcie_mbps(controller.speed, controller.width)
        drive.drive_mbps = pcie_mbps(controller.max_speed, controller.max_width)
    if pcie(port.max_speed, port.max_width):
        drive.board_link = pcie(port.max_speed, port.max_width)
        drive.board_mbps = pcie_mbps(port.max_speed, port.max_width)


def held_back(drive: Drive) -> bool | None:
    """Whether the board's port carries less than the drive can do (its rated read, else its fastest link); None
    when either is unknown."""
    can = drive.rated_read or drive.drive_mbps
    return None if not (can and drive.board_mbps) else drive.board_mbps < can


def firmware_page(model: str) -> tuple[str, str]:
    """(maker, its firmware page) for *model*; ("", a web search for the model's firmware) for another maker."""
    for pattern, maker, url in FIRMWARE_PAGES:
        if re.match(pattern, model, re.IGNORECASE):
            return maker, url
    return "", SEARCH + urllib.parse.quote_plus(f"{model} SSD firmware update")


def free_space(points: list[str], usage: Callable = shutil.disk_usage) -> tuple[int, int] | None:
    """The space free for files and the size of the volumes mounted at *points*, in bytes (the space this user may
    still fill); None when none can be read."""
    free = total = 0
    read = False
    for point in points:
        try:
            stats = usage(point)
        except OSError:
            continue
        free += stats.free
        total += stats.total
        read = True
    return (free, total) if read else None


def read_drives(source: Source | None = None, clock: Callable[[], float] = time.time) -> list[Drive]:
    """Every NVMe drive Windows lists, by its disk number. SmartError when Windows lists no disks; a drive whose
    health log fails keeps its error and the specs it has."""
    source = source or disks.Windows()
    try:
        found, volumes = source.disks(), source.volumes()
    except OSError as exc:
        raise SmartError(exc.strerror or str(exc)) from exc
    drives = []
    for disk in sorted(found, key=lambda d: d.number):
        if not disk.descriptor:
            continue
        vendor, product, firmware, serial, bus = descriptor(disk.descriptor)
        if bus != BUS_NVME:
            continue
        model = " ".join(p for p in (vendor, product) if p)
        drive = Drive(path=rf"\\.\PhysicalDrive{disk.number}", model=model, device=f"Disk {disk.number}",
                      size=disk.size, firmware=firmware, serial=serial, updated=clock())
        for mounts, numbers in volumes:
            if disk.number in numbers:
                drive.mounts += mounts
                drive.file_systems.append(mounts[0])
        drive.rated_read, drive.rated_write = rated.speeds(model) or (None, None)
        if disk.health and len(disk.health) >= 144:
            health_values(drive, disk.health)
        else:
            drive.error = disk.health_error or "Windows gave no health log"
        version = nvme_version(disk.identify)
        drive.interface = f"NVMe {version}" if version else "NVMe"
        link(drive, disk.controller, disk.port)
        drive.maker, drive.firmware_url = firmware_page(model)
        drives.append(drive)
    return drives
