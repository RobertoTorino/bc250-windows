# SPDX-License-Identifier: GPL-3.0-or-later
"""Test catalog, grouped the same way as the categories in the wiki and in the Bazzite suite's Board Test.

It holds the tests board-test.ps1 has, with their numbers: 00 to 60 are the Bazzite engine's, 70 and up exist on
Windows only. A category without a test is not shown. tests/test_catalog.py compares it with the engine's -List."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TestDef:
    id: str
    name: str
    checks: str


@dataclass(frozen=True)
class Category:
    key: str
    title: str
    tests: list[TestDef] = field(default_factory=list)

    @property
    def test_ids(self) -> list[str]:
        return [t.id for t in self.tests]


_ALL: list[Category] = [
    Category("system", "System", [
        TestDef("00", "Platform Identification",
                "Confirms the board really is a BC-250 and reports the BIOS and the Windows build. "
                "It says whether the BIOS is stock or modded."),
        TestDef("03", "System Uptime", "Time since the last start, and whether Fast Startup keeps the kernel."),
        TestDef("74", "Device Problems", "Devices Windows could not start."),
    ]),
    Category("network", "Network"),
    Category("storage", "Storage and memory", [
        TestDef("09", "Disk Configuration", "Drives and volumes, with their free space."),
    ]),
    Category("logs", "System logs"),
    Category("gpu", "GPU and graphics", [
        TestDef("17", "GPU Driver", "The graphics driver of the BC-250 and the state of its device."),
        TestDef("20", "Vulkan", "The Vulkan device programs get."),
        TestDef("71", "GPU Driver Install",
                "What the driver needs around it: the signing mode and the tasks that confirm its starts."),
        TestDef("72", "Desktop Size", "The size of the desktop the driver offers."),
    ]),
    Category("cpu", "CPU and firmware", [
        TestDef("25", "CPU Core and Thread Count", "Six cores are stock, eight are unlocked."),
        TestDef("26", "CPU Power Management",
                "Frequency steps and idle states. Both need the ACPI fix (bc250acpi.efi)."),
        TestDef("70", "Pre-boot Program (bc250acpi.efi)",
                "Whether this start went through bc250acpi.efi, and what it did. Needs an administrator's rights."),
    ]),
    Category("stability", "Stability and thermals", [
        TestDef("73", "Background Load",
                "A program that keeps a processor thread busy while the board should idle."),
    ]),
    Category("crash", "Crash forensics", [
        TestDef("34", "Previous Boot Shutdown Integrity", "Starts that followed a loss of power or a hang."),
        TestDef("35", "GPU Hang and Reset History", "Times Windows had to reset the graphics driver."),
        TestDef("36", "Kernel Panic, Lockup and Crash Dump", "Stop errors (blue screens) and their dumps."),
    ]),
    Category("gaming", "Gaming"),
    Category("performance", "Performance"),
    Category("updates", "Updates"),
]

CATEGORIES: list[Category] = [c for c in _ALL if c.tests]
TESTS: dict[str, TestDef] = {t.id: t for c in CATEGORIES for t in c.tests}
CATEGORY_OF: dict[str, Category] = {t.id: c for c in CATEGORIES for t in c.tests}
