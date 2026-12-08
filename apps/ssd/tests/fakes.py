# SPDX-License-Identifier: GPL-3.0-or-later
"""Windows' answers about the disks: a Samsung SSD 9100 PRO recorded on a laptop (07-12-2026, recorded.py, its serial
replaced) and other setups built the same way: an SK hynix P41 in a port that reports its link, a drive SSD Check has
no rated speeds for in a port of fewer lanes, a SATA SSD and a USB stick (neither is listed)."""

from __future__ import annotations

import struct
from collections import namedtuple

from recorded import DESCRIPTOR, HEALTH, IDENTIFY

from ssd_check.disks import Disk, Link

BUS_USB, BUS_SATA, BUS_NVME = 7, 11, 17
Usage = namedtuple("Usage", "total used free")


def descriptor(vendor: str, product: str, revision: str, serial: str, bus: int) -> bytes:
    """A STORAGE_DEVICE_DESCRIPTOR: its 40-byte header, then the strings it points to."""
    strings, offsets = b"", []
    for text in (vendor, product, revision, serial):
        offsets.append(40 + len(strings) if text else 0)
        strings += text.encode() + b"\0" if text else b""
    header = struct.pack("<IIBBBBIIIIII", 1, 40 + len(strings), 0, 0, 0, 1, *offsets, bus, 0)
    return header + b"\0" * 4 + strings             # RawDeviceProperties, padded: the strings start at 40


def health(used: int = 0, cycles: int = 0, hours: int = 0, read: int = 0, written: int = 0, warning: int = 0) -> bytes:
    """An NVMe health log: the critical warning, percentage used and the counters SSD Check reads."""
    log = bytearray(512)
    log[0], log[5] = warning, used
    for at, count in ((32, read), (48, written), (112, cycles), (128, hours)):
        log[at:at + 16] = count.to_bytes(16, "little")
    return bytes(log)


def identify(major: int, minor: int) -> bytes:
    log = bytearray(512)
    struct.pack_into("<I", log, 80, (major << 16) | (minor << 8))
    return bytes(log)


def samsung(number: int = 0) -> Disk:
    """The recorded drive: PCIe 3.0 x4 now of 5.0 x4, in a port that reports no link."""
    return Disk(number, DESCRIPTOR, 2000398934016, HEALTH, "", IDENTIFY, Link(3, 4, 5, 4), Link())


def hynix(number: int = 1) -> Disk:
    return Disk(number, descriptor("", "SHPP41-2000GM", "51060A20", "HYNIX-SERIAL", BUS_NVME), 2000398934016,
                health(used=3, cycles=412, hours=9000, read=40_000_000, written=30_000_000), "",
                identify(1, 4), Link(4, 4, 4, 4), Link(4, 4, 4, 4))


def generic(number: int = 2) -> Disk:
    """A drive without rated speeds, PCIe 3.0 x4, in a port of two lanes."""
    return Disk(number, descriptor("", "Generic NVMe SSD 512GB", "1.0", "", BUS_NVME), 512110190592,
                health(used=120, cycles=50, hours=100), "", identify(1, 3), Link(3, 2, 3, 4), Link(3, 2, 3, 2))


def sata(number: int = 3) -> Disk:
    return Disk(number, descriptor("", "CT500MX500SSD1", "M3CR046", "CRUCIAL-SERIAL", BUS_SATA), 500107862016,
                None, "Windows did not answer (error 1)")


def stick(number: int = 4) -> Disk:
    return Disk(number, descriptor("SanDisk", "Cruzer", "1.00", "", BUS_USB), 32000000000, None,
                "Windows did not answer (error 1)")


VOLUMES = [(["C:\\"], [0]), (["D:\\", "C:\\Mount\\Games\\"], [1]), (["E:\\"], [3])]
USAGE = {"C:\\": Usage(2000_000_000_000, 700_000_000_000, 1300_000_000_000),
         "D:\\": Usage(2000_000_000_000, 1000_000_000_000, 1000_000_000_000)}


def usage(point: str) -> Usage:
    """The volumes' space; any other mount path cannot be read."""
    if point not in USAGE:
        raise OSError(2, "The system cannot find the path specified")
    return USAGE[point]


class FakeSource:
    """disks.Windows with these answers; *down* fails as Windows would when it lists nothing."""

    def __init__(self, found: list[Disk] | None = None, volumes=None, down: bool = False):
        self.found = [samsung()] if found is None else found
        self.volume_list = VOLUMES if volumes is None else volumes
        self.down = down

    def disks(self) -> list[Disk]:
        if self.down:
            raise OSError(0, "Windows did not list the disks")
        return self.found

    def volumes(self):
        return self.volume_list


def setups() -> FakeSource:
    return FakeSource([samsung(), hynix(), generic(), sata(), stick()])
