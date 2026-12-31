# SPDX-License-Identifier: GPL-3.0-or-later
"""What the board says about its memory, read without an administrator: the split, what is in use, when Windows started and
whether EFI Bootloader's program ran before it. Read only.

The BC-250 has 16 GB for the GPU and Windows together. The VRAM split is what the GPU keeps for itself. The driver gives the
games a little less, since it keeps some for itself, so the split is that number rounded up to a step of 512 MB."""

from __future__ import annotations

import ctypes
import time
from collections.abc import Callable
from dataclasses import dataclass

from bc250_core import sensors

MB = 1 << 20
WHOLE = 16384                               # MB on the board
STEP = 512
SMALLEST, LARGEST = 512, 10240              # MB, the splits EFI Bootloader's program writes
TABLE_OEM = "BC250_"                        # the OEM ID of the CPU tables that program installs at every start
COUNTERS = {"dedicated": sensors.COUNTERS["gpu_dedicated"]}


@dataclass(frozen=True)
class Board:
    split: int | None = None                # MB, None when no driver of the GPU says
    program: bool = False                   # this start went through EFI Bootloader's program
    started: float = 0.0                    # when Windows started, in time.time()'s seconds


def split_of(own: int | None) -> int | None:
    """The split in MB, from the bytes the GPU's driver has of its own."""
    split = -(-(own or 0) // (STEP * MB)) * STEP
    return split if SMALLEST <= split <= LARGEST else None


def tables() -> list[str]:
    """The makers of the CPU tables Windows loaded at this start, as the registry names them."""
    import winreg
    makers: list[str] = []

    def under(key) -> list[str]:
        return [winreg.EnumKey(key, number) for number in range(winreg.QueryInfoKey(key)[0])]
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\ACPI") as acpi:
            for table in under(acpi):
                if table.upper().startswith("SSD"):
                    with winreg.OpenKey(acpi, table) as key:
                        makers += under(key)
    except OSError:
        pass                                # a table without a name to read: the others are enough
    return makers


def uptime() -> float:
    """Seconds since Windows started."""
    count = ctypes.WinDLL("kernel32").GetTickCount64
    count.restype = ctypes.c_uint64
    return count() / 1000


def read(own: Callable[[], int | None] = sensors.vram_total, makers: Callable[[], list[str]] = tables,
         up: Callable[[], float] = uptime) -> Board:
    return Board(split_of(own()), TABLE_OEM in makers(), time.time() - up())


class Use:
    """The memory in use now, in bytes: the GPU's own and the RAM. None for what Windows does not say."""

    def __init__(self) -> None:
        self.counters = sensors.Counters(COUNTERS)

    def read(self) -> tuple[int | None, int | None]:
        dedicated, ram = self.counters.values().get("dedicated"), sensors.memory()
        return round(sum(dedicated.values())) if dedicated else None, ram[0] if ram else None

    def close(self) -> None:
        self.counters.close()
