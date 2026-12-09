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
        TestDef("01", "Running Services", "Lists every service that runs."),
        TestDef("02", "Failed Units", "Warns on each service that failed since this start."),
        TestDef("03", "System Uptime", "Time since the last start, and whether Fast Startup keeps the kernel."),
        TestDef("11", "Resource Consumption", "The memory in use, and the processes with the most processor time and memory."),
        TestDef("31", "File and Directory Integrity",
                "The event logs, and the health of the system files. The health needs an administrator's rights."),
        TestDef("12", "Boot Time",
                "How long the last start took, and what slowed it. Needs an administrator's rights."),
        TestDef("74", "Device Problems", "Devices Windows could not start."),
        TestDef("75", "AMD Software", "What AMD's installers put on the board, and the AMD drivers its devices use."),
    ]),
    Category("network", "Network", [
        TestDef("04", "Network Connectivity", "Pings an external host."),
        TestDef("05", "DNS Resolution", "Resolves a known hostname."),
        TestDef("06", "Public Internet Access", "Fetches a URL over HTTPS."),
        TestDef("07", "Open Ports", "Lists the ports that listen, and who may connect to them."),
        TestDef("08", "NTP Synchronization", "Whether Windows synchronizes the clock, and when it last did."),
        TestDef("30", "SSH Service", "Whether the OpenSSH server runs, and whether its port answers on this board. Windows does not install it by default."),
        TestDef("44", "Internet Speed",
                "Opt-in, with -SpeedTest. Download and upload speed and the latency under load, with Ookla speedtest."),
    ]),
    Category("storage", "Storage and memory", [
        TestDef("09", "Disk Configuration", "Drives and volumes, with their free space."),
        TestDef("10", "NVMe Devices",
                "Each NVMe drive's PCIe link and health. The wear and the temperature need an administrator's rights."),
        TestDef("14", "Memory and Swap", "The memory and the page file."),
        TestDef("37", "Unified Memory and VRAM Pressure", "The VRAM split and its use, and times Windows ran out of memory."),
        TestDef("49", "CPU Memory Bandwidth",
                "A memory copy on 1 thread and on all threads. Shows the GDDR6 latency cost the CPU pays."),
        TestDef("43", "Disk Speed (read, write, SLC cache)",
                "Opt-in, with -DiskBench. Read speed of the system drive, and with -DiskWrite its write speed and SLC "
                "cache. Reading needs an administrator's rights."),
    ]),
    Category("logs", "System logs", [
        TestDef("15", "Boot Logs", "Errors in the System log since this start, with known harmless events left out."),
        TestDef("16", "System Journal", "Errors and warnings in the System log of the last 7 days, the same way."),
    ]),
    Category("gpu", "GPU and graphics", [
        TestDef("17", "GPU Driver", "The graphics driver of the BC-250 and the state of its device."),
        TestDef("18", "GPU Governor", "Verifies the driver's clock governor runs. Without it the GPU runs at a fixed clock."),
        TestDef("19", "GPU Frequency Scaling", "Reads the GPU clock to confirm the governor sets it."),
        TestDef("20", "Vulkan", "The Vulkan device programs get."),
        TestDef("21", "Compute Unit Count",
                "The CUs the driver applied. With an administrator's rights also the CUs per shader array."),
        TestDef("71", "GPU Driver Install",
                "The signing mode and the tasks that confirm the driver's starts."),
        TestDef("72", "Desktop Size", "The desktop size, the sizes the driver offers, and the boot option for the firmware's largest picture mode."),
        TestDef("29", "Display Session, DisplayPort and HDMI", "The screens, how they are connected, and the desktop."),
        TestDef("47", "Vulkan Futureproof Matrix",
                "The Vulkan API level, ray tracing, mesh shaders and the other features modern games need, and the VRAM."),
        TestDef("50", "Video Decode and Encode (VCN)", "Which of H.264, HEVC, VP9 and AV1 the GPU decodes and encodes."),
    ]),
    Category("cpu", "CPU and firmware", [
        TestDef("23", "IOMMU Disabled", "Passes when Windows reports no DMA protection, which needs an active IOMMU."),
        TestDef("24", "CPU Mitigations", "Passes when the registry values that turn off the CPU mitigations are set."),
        TestDef("25", "CPU Core and Thread Count", "Six cores are stock, eight are unlocked."),
        TestDef("26", "CPU Power Management",
                "Frequency steps and idle states. Both need the ACPI fix (bc250acpi.efi)."),
        TestDef("46", "CPU Voltage",
                "The CPU voltage, its temperature and the clock of each core. Needs an administrator's rights."),
        TestDef("70", "Pre-boot Program (bc250acpi.efi)",
                "Whether this start went through bc250acpi.efi, and what it did. Needs an administrator's rights."),
    ]),
    Category("stability", "Stability and thermals", [
        TestDef("73", "Background Load",
                "A program that keeps a processor thread busy while the board should idle."),
        TestDef("22", "Hardware Sensors", "The fan and the GPU temperature, from the board's hardware monitor."),
        TestDef("28", "Suspend Targets", "Which sleep states the board offers."),
        TestDef("40", "Power Delivery and Throttling", "The power, the governor's ceiling, and throttling."),
        TestDef("41", "CPU + GPU Stress and Telemetry",
                "Opt-in, with -Stress. Loads the board and records clocks, temperatures, power and fans throughout."),
    ]),
    Category("crash", "Crash forensics", [
        TestDef("34", "Previous Boot Shutdown Integrity", "Starts that followed a loss of power or a hang."),
        TestDef("35", "GPU Hang and Reset History", "Times Windows had to reset the graphics driver."),
        TestDef("36", "Kernel Panic, Lockup and Crash Dump", "Stop errors (blue screens) and their dumps."),
    ]),
    Category("gaming", "Gaming", [
        TestDef("38", "Steam and Gaming Stack", "Steam, its libraries with their free space, the overlay and the test tools."),
        TestDef("39", "Audio Stack", "The audio services of Windows and the sound devices."),
        TestDef("48", "Real-Game Frametime (PresentMon logs)",
                "FPS, 1% and 0.1% lows and stutter of the last PresentMon captures."),
    ]),
    Category("performance", "Performance", [
        TestDef("42", "Performance Benchmark (CPU / GPU score)",
                "Opt-in, with -Bench. CPU single and multi-thread and GPU FP32 compute (vkpeak), scored against a "
                "stock BC-250 baseline."),
        TestDef("60", "VKCube (Vulkan on the screen)", "Draws the Vulkan cube in a window for five seconds."),
    ]),
    Category("updates", "Updates", [
        TestDef("13", "Security Configuration", "The firewall and Microsoft Defender."),
        TestDef("32", "OSTree Deployment", "A staged change of Windows that waits for a restart."),
        TestDef("33", "Update and Patch", "Updates that wait for a restart, and the ones Windows Update offers."),
        TestDef("45", "Installed Packages", "Installed programs per source, with their names and versions."),
    ]),
]

CATEGORIES: list[Category] = [c for c in _ALL if c.tests]
TESTS: dict[str, TestDef] = {t.id: t for c in CATEGORIES for t in c.tests}
CATEGORY_OF: dict[str, Category] = {t.id: c for c in CATEGORIES for t in c.tests}
