# SPDX-License-Identifier: GPL-3.0-or-later
"""The Base and Extended System Score: each item read from the engine's report lines or from what Windows gives, the
score as a share of the weights, and the dialog. The reports are in the engine's line format, the lines of a run on
the BC-250 (09-12-2026) where it could run without an administrator, and from the engine's code where not."""

from __future__ import annotations

import ctypes
import sys

import pytest

from board_test import sysscore
from board_test.hardware import BUS_NVME, Drive, Smbios
from board_test.sysscore import (SHADER_ARRAYS, Section, SystemScoreDialog, acpi_fix, balanced_cus, bios_version,
                                 compute, cpu_topology, cu_count, iommu_off, mitigations_off, page_file,
                                 read_sections, read_speed, sections_of)

# A run on the board without an administrator: tests 00, 14, 21, 23, 24, 25 and 70.
STOCK = """\ufeffStarting Win Board Test - 2026-12-09 17:28:52
2026-12-09 17:28:52 - NOTE: Not run as administrator. Some tests can read less and say so.
2026-12-09 17:28:52 - [TEST 00] Platform Identification Test
2026-12-09 17:28:52 - Verify this is a BC-250 board running Windows
2026-12-09 17:28:53 - INFO: Board: ASRock AMD BC-250
2026-12-09 17:28:53 - SUCCESS: BC-250 board detected.
2026-12-09 17:28:53 - INFO: BIOS: American Megatrends Inc. version 'P5.00' (date: 2022-05-03, release: 5.13)
2026-12-09 17:28:53 - SUCCESS: Stock BIOS P5.00, the version the tools are tested with.
2026-12-09 17:29:00 - [TEST 14] Memory and Swap Test
2026-12-09 17:29:00 - Check memory and the page file
2026-12-09 17:29:00 - INFO: Memory: 7.7 GB, 1.6 GB free
2026-12-09 17:29:00 - INFO: Page file C:\\pagefile.sys: 5,781 MB, 547 MB in use, peak 818 MB
2026-12-09 17:29:00 - SUCCESS: A page file is active, its size managed by Windows.
2026-12-09 17:29:00 - [TEST 21] Compute Unit (CU) Count Test
2026-12-09 17:29:00 - INFO: Not run as administrator: the driver's log with the live WGP masks cannot be read.
2026-12-09 17:29:00 - INFO: Active Compute Units: 24 of 40, read from the CU mode the driver applied (CuModeLastApplied).
2026-12-09 17:29:00 - SUCCESS: 24 CUs active. This is the stock BC-250 configuration, not unlocked.
2026-12-09 17:29:00 - [TEST 23] IOMMU Disabled Test
2026-12-09 17:29:00 - INFO: Security properties Windows reports: 1, 5, 7
2026-12-09 17:29:00 - SUCCESS: IOMMU is not active: Windows reports no DMA protection, which needs it.
2026-12-09 17:29:00 - [TEST 24] CPU Mitigations Test
2026-12-09 17:29:00 - INFO: FeatureSettingsOverride: not set, FeatureSettingsOverrideMask: not set
2026-12-09 17:29:00 - ERROR: The CPU mitigations are on: the registry values that turn them off are not set.
2026-12-09 17:29:00 - Cross-check Windows' speculation control state
2026-12-09 17:29:02 - INFO: Branch target injection (CVE-2017-5715): mitigation on
2026-12-09 17:29:02 - [TEST 25] CPU Core and Thread Count Test
2026-12-09 17:29:03 - INFO: AMD BC-250: 6 cores, 12 threads
2026-12-09 17:29:03 - SUCCESS: 6 cores: the stock state of the board.
2026-12-09 17:29:03 - [TEST 70] Pre-boot Program Test (bc250acpi.efi)
2026-12-09 17:29:03 - WARNING: Not run as administrator: the firmware variables cannot be read.
2026-12-09 17:29:03 - All tests completed. Review results in %LOCALAPPDATA%\\bc250-windows-suite\\win-check\\reports.
2026-12-09 17:29:03 - [SUMMARY] Test Results
2026-12-09 17:29:03 - FAILURE: Errors were found. Please review the report for more details.
"""

# A later run as administrator, its lines from the engine's code: an uneven CU unlock, the mitigations off, the
# ACPI fix in place, a disk speed and a benchmark.
UPGRADED = """\
2026-12-10 09:00:00 - [TEST 21] Compute Unit (CU) Count Test
2026-12-10 09:00:00 - INFO: CUs per shader array (WGP masks): 10, 8, 8, 8
2026-12-10 09:00:00 - WARNING: CUs are not evenly distributed over the shader arrays (10 8 8 8 CUs per array).
2026-12-10 09:00:00 - INFO: Active Compute Units: 34 of 40, read from the CUs the driver counted at its start.
2026-12-10 09:00:01 - [TEST 24] CPU Mitigations Test
2026-12-10 09:00:01 - INFO: FeatureSettingsOverride: 3, FeatureSettingsOverrideMask: 3
2026-12-10 09:00:01 - SUCCESS: The registry values that turn off the CPU mitigations are set.
2026-12-10 09:00:02 - [TEST 42] Performance Benchmark (CPU and GPU score)
2026-12-10 09:00:40 - BENCH: cpu_single=812.4 cpu_multi=7321.9 gpu_fp32=6100.2 gpu_copy=310.5 cpu_score=104 \
cpu1_score=101 gpu_score=118 cores=8 threads=16 cus=34 gpu_mhz=1890
2026-12-10 09:01:00 - [TEST 43] Disk Speed Test (read, write, SLC cache)
2026-12-10 09:01:05 - SUCCESS: Sequential read: 871 MB/s (4096 MiB, 4 MiB blocks, unbuffered).
2026-12-10 09:01:30 - [TEST 70] Pre-boot Program Test (bc250acpi.efi)
2026-12-10 09:01:30 - INFO: Status: bc250=1 err=0x0 pm=1 cores=already
2026-12-10 09:01:30 - SUCCESS: The processor power tables of bc250acpi.efi are installed for this start.
2026-12-10 09:01:30 - SUCCESS: Core unlock: all cores are up.
"""

STOCK_FIRMWARE = Smbios(bios_vendor="American Megatrends Inc.", bios_version="P5.00")
NVME_1TB = Drive(0, "SAMSUNG MZVL21T0HCLR-00BH1", "", BUS_NVME, 1024209543168)


def section(test_id: str, *lines: str) -> Section:
    return Section(test_id, "2026-12-09 17:00:00", list(lines))


@pytest.fixture
def reports(tmp_path):
    (tmp_path / "20261209-172852_all.log").write_text(STOCK, encoding="utf-8")
    (tmp_path / "20261210-090000_all.log").write_text(UPGRADED, encoding="utf-8")
    return sorted(tmp_path.glob("*.log"), reverse=True)             # newest first, as logstore.list_logs()


# --- The report lines ---------------------------------------------------------------------------------------------

def test_sections_of_a_report():
    found = sections_of(STOCK.splitlines())
    assert [s.test_id for s in found] == ["00", "14", "21", "23", "24", "25", "70"]
    assert found[0].when == "2026-12-09 17:28:52"
    assert found[0].lines[3] == "INFO: BIOS: American Megatrends Inc. version 'P5.00' (date: 2022-05-03, release: 5.13)"
    assert found[-1].lines == ["WARNING: Not run as administrator: the firmware variables cannot be read."]


def test_read_sections_puts_the_newest_first(reports):
    found = read_sections(reports)
    assert [s.when for s in found["21"]] == ["2026-12-10 09:00:00", "2026-12-09 17:29:00"]
    assert len(found["00"]) == 1 and "43" in found


def test_read_sections_skips_a_report_it_cannot_read(tmp_path):
    assert read_sections([tmp_path / "gone.log"]) == {}


def test_cu_count_from_test_21_and_the_benchmark(reports):
    found = read_sections(reports)
    assert cu_count(found["21"][0]) == (34, [10, 8, 8, 8])
    assert cu_count(found["21"][1]) == (24, [])
    assert cu_count(found["42"][0]) == (34, [])
    assert cu_count(section("42", "BENCH: cpu_single= cpu_multi= cores=6 threads=12 cus= gpu_mhz=")) is None


def test_cpu_topology_from_test_25_and_the_benchmark(reports):
    found = read_sections(reports)
    assert cpu_topology(found["25"][0]) == (6, 12)
    assert cpu_topology(found["42"][0]) == (8, 16)


def test_bios_version_and_disk_read():
    assert bios_version(sections_of(STOCK.splitlines())[0]) == "P5.00"
    assert read_speed(section("43", "SUCCESS: Sequential read: 871 MB/s (4096 MiB, 4 MiB blocks, unbuffered).")) == 871
    assert read_speed(section("43", "INFO: Skipped. Start test 43 (Storage and memory page) to measure read speed.")) \
        is None


def test_acpi_fix_from_test_70_and_test_26():
    assert acpi_fix(section("70", "SUCCESS: The processor power tables of bc250acpi.efi are installed for this "
                                  "start.")) is True
    assert acpi_fix(section("70", "WARNING: This start did not go through bc250acpi.efi: no processor power tables, "
                                  "6 cores.")) is False
    assert acpi_fix(section("70", "WARNING: bc250acpi.efi ran but did not install its tables.")) is False
    assert acpi_fix(section("70", "WARNING: Not run as administrator: the firmware variables cannot be read.")) is None
    both = ("SUCCESS: The processor changes its frequency.", "SUCCESS: The processor uses the idle state C2.")
    assert acpi_fix(section("26", *both)) is True
    # A busy board shows no C2 time: that says nothing either way
    assert acpi_fix(section("26", both[0], "WARNING: No time in C2 in any sample: no deeper idle state, or the board "
                                           "was busy.")) is None


@pytest.mark.parametrize(("line", "off"), [
    ("INFO: FeatureSettingsOverride: not set, FeatureSettingsOverrideMask: not set", False),
    ("INFO: FeatureSettingsOverride: 3, FeatureSettingsOverrideMask: 3", True),
    ("INFO: FeatureSettingsOverride: 72, FeatureSettingsOverrideMask: 3", False),
    ("INFO: FeatureSettingsOverride: 8267, FeatureSettingsOverrideMask: 3", True),
    ("INFO: FeatureSettingsOverride: 3, FeatureSettingsOverrideMask: not set", False),
])
def test_mitigations_off_by_tests_24_rule(line, off):
    assert mitigations_off(section("24", line)) is off


def test_iommu_and_page_file():
    assert iommu_off(section("23", "SUCCESS: IOMMU is not active: Windows reports no DMA protection, which needs "
                                   "it.")) is True
    assert iommu_off(section("23", "ERROR: IOMMU is ENABLED: Windows reports DMA protection, which needs it. Turn it "
                                   "off in the BIOS.")) is False
    assert iommu_off(section("23", "INFO: Windows does not report its security properties, so the IOMMU cannot be "
                                   "read.")) is None
    assert page_file(section("14", "INFO: Page file C:\\pagefile.sys: 5,781 MB, 547 MB in use, peak 818 MB")) is True
    assert page_file(section("14", "WARNING: No page file is active at all.")) is False


# --- The score ----------------------------------------------------------------------------------------------------

def test_balanced_cus():
    assert balanced_cus(34, [10, 8, 8, 8]) == 32
    assert balanced_cus(40, [10, 10, 10, 10]) == 40
    assert balanced_cus(34, []) == 32 and balanced_cus(24, None) == 24
    assert SHADER_ARRAYS == 4


def test_a_stock_board_set_up_as_recommended_scores_100():
    lines = STOCK.replace("FeatureSettingsOverride: not set, FeatureSettingsOverrideMask: not set",
                          "FeatureSettingsOverride: 3, FeatureSettingsOverrideMask: 3")
    lines += ("2026-12-09 17:30:00 - [TEST 70] Pre-boot Program Test (bc250acpi.efi)\n"
              "2026-12-09 17:30:00 - SUCCESS: The processor power tables of bc250acpi.efi are installed for this "
              "start.\n"
              "2026-12-09 17:31:00 - [TEST 43] Disk Speed Test (read, write, SLC cache)\n"
              "2026-12-09 17:31:05 - SUCCESS: Sequential read: 850 MB/s (4096 MiB, 4 MiB blocks, unbuffered).\n")
    found = {}
    for s in sections_of(lines.splitlines()):
        found.setdefault(s.test_id, []).insert(0, s)
    half_tb = Drive(0, "drive", "", BUS_NVME, 500_107_862_016)
    result = compute(found, 100, STOCK_FIRMWARE, (6, 12), [half_tb], ("Ethernet", 1000))
    assert not result.missing and not result.warnings
    assert (result.base, result.extended) == (100, 100)
    assert result.weight == 90                                  # no VRAM split: its 10 points are not counted


def test_the_board_from_its_reports(reports):
    """The stock report alone: no disk speed, no ACPI fix and the mitigations on."""
    result = compute(read_sections(reports[1:]), 90, STOCK_FIRMWARE, (6, 12), [NVME_1TB], ("Ethernet", 1000))
    factors = {f.label: f for f in result.factors}
    assert {f.label for f in result.missing} == {"NVMe read speed", "ACPI fix"}
    assert factors["NVMe capacity"].value == "1.02 TB" and factors["NVMe capacity"].extended == 6.25
    assert factors["CPU mitigations"].value == "on" and factors["CPU mitigations"].base == 0
    assert factors["BIOS"].value == "P5.00" and factors["BIOS"].note == "Latest stock BIOS."
    assert factors["Page file"].value == "active" and factors["IOMMU"].value == "disabled"
    assert factors["Health score"].base == 4.5
    assert (result.base, result.extended) == (71, 73)           # 64.5 and 65.75 of 90


def test_upgrades_count_in_the_extended_score_only(reports):
    two_tb = Drive(1, "big", "", BUS_NVME, 2_000_398_934_016)
    result = compute(read_sections(reports), 100, STOCK_FIRMWARE, (8, 16), [two_tb], ("Ethernet", 2500))
    factors = {f.label: f for f in result.factors}
    cu = factors["GPU compute units"]
    assert cu.value == "34 CUs → 32" and cu.extended == pytest.approx(20 * 32 / 24)
    assert result.warnings and "34 CUs are not spread evenly" in result.warnings[0]
    assert factors["CPU cores / threads"].value == "8C/16T"
    assert factors["NVMe read speed"].value == "871 MB/s"
    assert factors["ACPI fix"].value == "applied" and factors["CPU mitigations"].value == "off"
    assert result.base == 100 < result.extended


def test_the_report_lines_stand_in_where_windows_has_no_answer(reports):
    result = compute(read_sections(reports), None, Smbios(), None, [], None)
    factors = {f.label: f for f in result.factors}
    assert factors["CPU cores / threads"].value == "8C/16T"     # the newest: the benchmark's
    assert factors["BIOS"].value == "P5.00"                    # test 00's line
    assert {f.label for f in result.missing} == {"NVMe capacity", "Network link", "Health score"}


def test_nothing_measured():
    result = compute({}, None, Smbios(), None, [], None)
    assert len(result.missing) == len(result.factors) and result.base == result.extended == 0


def test_a_drive_that_is_not_nvme_is_no_system_disk():
    sata = Drive(0, "sata", "", 11, 1_000_204_886_016)
    assert sysscore.system_disk([sata]) is None
    assert sysscore.system_disk([sata, NVME_1TB]) == ("SAMSUNG MZVL21T0HCLR-00BH1", 1024209543168)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows' network table")
def test_link_speed_reads_windows():
    assert ctypes.sizeof(sysscore._IfRow) == 1352 and sysscore._IfRow.receive_speed.offset == 1200
    link = sysscore.link_speed()
    assert link is None or (isinstance(link[0], str) and link[1] > 0)


# --- The dialog ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("extended", [False, True])
def test_dialog_builds(qapp, reports, extended):
    result = compute(read_sections(reports), 80, STOCK_FIRMWARE, (8, 16), [NVME_1TB], None)
    dialog = SystemScoreDialog(result, extended)
    assert dialog.windowTitle().endswith("System Score")
    dialog.show()
    qapp.processEvents()
    dialog.close()
