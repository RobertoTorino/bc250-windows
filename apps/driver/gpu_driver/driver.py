# SPDX-License-Identifier: GPL-3.0-or-later
"""Which driver the GPU runs: the one real part of the app. It reads three values of Windows' registry and the
driver's INF file, without an administrator, and writes nothing.

The right driver is a build of bc250-windows-driver named in BUILDS. An INF file's SHA-256 is the one in that build's
bundle.json. Windows keeps a copy of the INF of every installed driver, so the checksum tells our build apart from
another build with the same version."""

from __future__ import annotations

import hashlib
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

BUILDS = {                                  # the INF file's SHA-256 of each build, the newest first
    "59f0e4653f9a2ea1cd16648401d6b9bd257507ef935c640478bb7acde6faf5cf": "0.7.216.120-bc250.1",
    "d7d8858ab7fbc2a1ec140ad159b07c108ab1f5f1e96a86cb4507d95b86c92bdf": "0.7.216.117-bc250.1",
}
VERSION = next(iter(BUILDS.values()))
SERVICE = "bc250kmd"                        # the driver's service, in our build and in upstream's
GPU_ID = "VEN_1002&DEV_13FE"                # the BC-250's GPU, as Windows names its PCI device
NO_BOARD, NONE, OTHER, RIGHT = "no board", "none", "other", "right"


@dataclass(frozen=True)
class Gpu:
    """The BC-250's GPU as Windows knows it."""
    service: str = ""                       # the driver that runs it
    version: str = ""
    inf_sha256: str = ""                    # of the installed driver's INF file


def _read_gpu() -> Gpu | None:
    """The GPU from the registry; None on a PC without one. Read only."""
    import winreg

    def keys(key) -> list[str]:
        return [winreg.EnumKey(key, number) for number in range(winreg.QueryInfoKey(key)[0])]

    def value(key, name: str) -> str:
        try:
            return str(winreg.QueryValueEx(key, name)[0])
        except OSError:
            return ""

    machine = winreg.HKEY_LOCAL_MACHINE
    pci = r"SYSTEM\CurrentControlSet\Enum\PCI"
    with winreg.OpenKey(machine, pci) as devices:
        names = [name for name in keys(devices) if name.upper().startswith(GPU_ID)]
    for name in names:
        with winreg.OpenKey(machine, rf"{pci}\{name}") as device:
            instances = keys(device)
        for instance in instances:
            with winreg.OpenKey(machine, rf"{pci}\{name}\{instance}") as key:
                service, adapter = value(key, "Service"), value(key, "Driver")
            if not adapter:
                return Gpu(service)
            with winreg.OpenKey(machine, rf"SYSTEM\CurrentControlSet\Control\Class\{adapter}") as key:
                version, inf = value(key, "DriverVersion"), value(key, "InfPath")
            path = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "INF" / inf
            found = hashlib.sha256(path.read_bytes()).hexdigest() if inf and path.is_file() else ""
            return Gpu(service, version, found)
    return None


def read(gpu: Callable[[], Gpu | None] = _read_gpu) -> tuple[str, str]:
    """What the GPU runs (NO_BOARD, NONE, OTHER or RIGHT) and that driver's version."""
    found = gpu()
    if found is None:
        return NO_BOARD, ""
    if found.service.lower() != SERVICE:
        return NONE, ""
    if found.inf_sha256.lower() in BUILDS:
        return RIGHT, BUILDS[found.inf_sha256.lower()]
    return OTHER, found.version
