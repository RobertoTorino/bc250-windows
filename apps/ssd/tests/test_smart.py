# SPDX-License-Identifier: GPL-3.0-or-later
"""Windows' answers turned into drives: the recorded NVMe drive's values, other drives and links, the firmware page
and the free space; SATA and USB drives are not listed."""

from __future__ import annotations

import struct

import pytest
from fakes import FakeSource, Usage, generic, health, hynix, samsung, setups, usage
from recorded import DESCRIPTOR

from ssd_check import disks, smart


def test_the_recorded_drive():
    """A Samsung SSD 9100 PRO 2TB as Windows gave it on 07-12-2026: percentage used 1, so health 99."""
    [drive] = smart.read_drives(FakeSource(), clock=lambda: 1796680000.0)
    assert (drive.model, drive.device, drive.path) == ("Samsung SSD 9100 PRO 2TB", "Disk 0", r"\\.\PhysicalDrive0")
    assert (drive.health, drive.power_cycles, drive.hours, drive.warnings) == (99, 211, 1928, [])
    assert (drive.firmware, drive.serial, drive.interface) == ("1B2QNXH7", "S0TESTSERIAL0000000X", "NVMe 2.0")
    assert drive.data_read == 25_674_897 * 512_000 and drive.data_written == 39_628_700 * 512_000
    assert (drive.speed, drive.speed_tip) == ("PCIe 3.0 x4", "The drive can do PCIe 5.0 x4")
    assert (drive.link_mbps, drive.drive_mbps) == (3940, 15752)
    assert drive.board_link == "" and drive.board_mbps is None and smart.held_back(drive) is None
    assert (drive.rated_read, drive.rated_write) == (14700, 13400)
    assert drive.mounts == ["C:\\"] and drive.updated == 1796680000.0 and not drive.error


def test_the_serial_is_not_in_the_drives_repr():
    [drive] = smart.read_drives(FakeSource())
    assert "SERIAL" not in repr(drive)


def test_the_label_never_holds_the_serial():
    [drive] = smart.read_drives(FakeSource())
    assert drive.serial and drive.serial not in drive.label and "SERIAL" not in drive.label


@pytest.mark.parametrize("size, text", [(999, "999 B"), (500107862016, "500.1 GB"), (2000398934016, "2.0 TB"),
                                        (16 * 10**15, "16000.0 TB")])
def test_sizes_in_decimal_units(size, text):
    assert smart.size_text(size) == text


@pytest.mark.parametrize("speed, width, text, mbps", [(2, 2, "PCIe 2.0 x2", 1000), (3, 4, "PCIe 3.0 x4", 3940),
                                                      (4, 4, "PCIe 4.0 x4", 7876), (5, 4, "PCIe 5.0 x4", 15752),
                                                      (None, 4, "", None), (3, None, "", None), (0, 0, "", None)])
def test_a_pcie_links_name_and_what_it_carries(speed, width, text, mbps):
    assert smart.pcie(speed, width) == text and smart.pcie_mbps(speed, width) == mbps


def test_only_nvme_drives_are_listed_by_their_number():
    """The owner, 07-12-2026: NVMe only. The SATA SSD and the USB stick are left out."""
    drives = smart.read_drives(FakeSource([generic(), hynix(), samsung()] + setups().found[3:]))
    assert [d.device for d in drives] == ["Disk 0", "Disk 1", "Disk 2"]


def test_a_port_that_reports_its_link():
    drives = smart.read_drives(setups())
    p41, other = drives[1], drives[2]
    assert (p41.board_link, p41.board_mbps, p41.speed_tip) == ("PCIe 4.0 x4", 7876, "As fast as the drive goes")
    assert smart.held_back(p41) is False                                # rated 7,000 MB/s read
    assert (other.speed, other.board_link, other.rated_read) == ("PCIe 3.0 x2", "PCIe 3.0 x2", None)
    assert smart.held_back(other) is True                               # its fastest link carries 3,940 MB/s


def test_health_stops_at_zero_and_warnings_are_named():
    drive = smart.Drive(path="", model="")
    smart.health_values(drive, health(used=120, warning=0b1001))
    assert drive.health == 0 and drive.warnings == ["spare", "readonly"]


def test_a_health_log_windows_does_not_give():
    disk = samsung()
    disk.health, disk.health_error = None, "Windows did not answer (error 1)"
    [drive] = smart.read_drives(FakeSource([disk]))
    assert drive.health is None and drive.hours is None and drive.error == "Windows did not answer (error 1)"
    assert drive.firmware == "1B2QNXH7" and drive.speed == "PCIe 3.0 x4"


def test_windows_listing_nothing_is_an_error():
    with pytest.raises(smart.SmartError, match="did not list"):
        smart.read_drives(FakeSource(down=True))
    assert smart.read_drives(FakeSource([])) == []


def test_the_descriptor_and_the_nvme_version():
    assert smart.descriptor(DESCRIPTOR) == ("", "Samsung SSD 9100 PRO 2TB", "1B2QNXH7", "S0TESTSERIAL0000000X", 17)
    assert smart.nvme_version(None) == "" and smart.nvme_version(bytes(512)) == ""


def test_the_makers_firmware_page_or_a_search():
    assert smart.firmware_page("Samsung SSD 9100 PRO 2TB")[0] == "Samsung"
    assert smart.firmware_page("SHPP41-2000GM") == ("SK hynix", "https://ssd.skhynix.com/download/")
    maker, url = smart.firmware_page("Generic NVMe SSD 512GB")
    assert maker == "" and url == smart.SEARCH + "Generic+NVMe+SSD+512GB+SSD+firmware+update"


def test_the_free_space_counts_each_volume_once():
    """A volume mounted at D:\\ and in a folder counts once, by its first mount path."""
    drives = smart.read_drives(setups())
    assert drives[1].file_systems == ["D:\\"] and drives[1].mounts == ["D:\\", "C:\\Mount\\Games\\"]
    assert smart.free_space(drives[1].file_systems, usage) == (1000_000_000_000, 2000_000_000_000)
    assert smart.free_space(["Z:\\"], usage) is None
    assert smart.free_space(["C:\\", "D:\\"], lambda p: Usage(10, 4, 6)) == (12, 20)


def test_the_protocol_query_and_its_answer():
    query = disks.protocol_query(disks.NVME_LOG_PAGE, disks.HEALTH_LOG, disks.HEALTH_SIZE)
    assert struct.unpack_from("<IIIIIIII", query) == (50, 0, 3, 2, 2, 0, 40, 512) and len(query) == 48
    answer = struct.pack("<II", 1, 48) + struct.pack("<IIIIII", 3, 2, 2, 0, 40, 4) + bytes(16) + b"data"
    assert disks.protocol_data(answer) == b"data"
