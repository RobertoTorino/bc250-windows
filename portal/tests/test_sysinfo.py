# SPDX-License-Identifier: GPL-3.0-or-later
"""The Sys info window's reader: Windows' answer recorded from the owner's board (02-12-2026), and other setups (two
GPUs, a SATA drive and a USB stick, a legacy BIOS, Secure Boot, nothing reported at all). PowerShell is never started
here but in the one test that asks the machine itself, on Windows."""

from __future__ import annotations

import json
import subprocess

from bc250_core.platform import WINDOWS
from bc250_portal import sysinfo

BOARD = {'board': {'Manufacturer': 'ASRock', 'Product': 'AMD BC-250', 'Version': '                      '},
 'system': {'Manufacturer': 'Default string', 'Model': 'AMD BC-250', 'TotalPhysicalMemory': 8296665088},
 'bios': [{'Version': 'P5.00', 'Vendor': 'American Megatrends Inc.', 'Date': '05/03/2022'}],
 'firmware': 'UEFI',
 'secure_boot': '',
 'cpu': {'Name': 'AMD BC-250',
         'NumberOfCores': 8,
         'NumberOfLogicalProcessors': 16,
         'MaxClockSpeed': 3200,
         'CurrentClockSpeed': 3200},
 'gpu': [{'Name': 'BC-250 GPU (amdgpu-wddm)',
          'Processor': 'Cyan Skillfish',
          'Driver': '40.7.216.112',
          'Memory': 4294967295,
          'Ids': '1002:13FE'}],
 'os': {'Caption': 'Microsoft Windows 11 Pro Insider Preview', 'Version': '10.0.26320', 'OSArchitecture': '64-bit'},
 'pagefile': {'AllocatedBaseSize': 1920},
 'dimms': [{'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824},
           {'Capacity': 1073741824}],
 'disks': [{'FriendlyName': 'SAMSUNG MZVL21T0HCLR-00BH1',
            'MediaType': 'SSD',
            'BusType': 'NVMe',
            'Size': 1024209543168}],
 'monitors': [{'Name': 'Mi TV'}],
 'sound': {'Name': 'AMD High Definition Audio Device'},
 'net': [{'Name': 'Realtek PCIe GbE Family Controller', 'Speed': 1000000000, 'Enabled': True, 'Ids': '10EC:8168'},
         {'Name': 'Bluetooth Device (Personal Area Network)', 'Speed': 3000000, 'Enabled': False, 'Ids': ''}],
 'usb': [{'Name': 'USB Composite Device', 'Ids': '30FA:1140'},
         {'Name': 'USB Input Device', 'Ids': '1C4F:0002'},
         {'Name': 'USB Input Device', 'Ids': '1C4F:0002'},
         {'Name': 'USB Input Device', 'Ids': '30FA:1140'},
         {'Name': 'USB Input Device', 'Ids': '30FA:1140'},
         {'Name': 'USB Composite Device', 'Ids': '1C4F:0002'},
         {'Name': 'BARROT Bluetooth 6.0 Adapter', 'Ids': '33FA:0012'}],
 'keyboards': [{'Description': 'USB Input Device'}, {'Description': 'HID Keyboard Device'}],
 'pointers': {'Name': 'USB Input Device'}}


def rows(sections, title):
    return dict(next(found for name, found in sections if name == title))


def test_the_owners_board(tmp_path):
    sections = sysinfo.collect(BOARD, home=tmp_path, in_use={"\\\\.\\DISPLAY1": (3840, 2160, 119.88, 1.75)})
    assert [title for title, _ in sections] == ["Board", "BIOS", "CPU", "GPU", "Memory", "Drives", "Display", "Audio",
                                                "Network", "USB", "Input", "OS"]
    assert rows(sections, "Board") == {"Board": "ASRock AMD BC-250", "Product": "AMD BC-250"}  # no "Default string"
    assert rows(sections, "BIOS") == {"Version": "P5.00", "Vendor": "American Megatrends Inc.", "Date": "05/03/2022",
                                      "Boot": "UEFI"}                # Secure Boot was not reported: left out
    assert rows(sections, "CPU") == {"Model": "AMD BC-250", "Online": "8 cores, 16 threads", "Max clock": "3.20 GHz",
                                     "Clock now": "3.20 GHz"}
    # AdapterRAM at its 32-bit limit says nothing: no VRAM row
    assert rows(sections, "GPU") == {"Model": "BC-250 GPU (amdgpu-wddm)", "Chip": "Cyan Skillfish",
                                     "PCI ID": "1002:13fe", "Driver": "40.7.216.112"}
    assert rows(sections, "Memory") == {"RAM": "7.7 GiB", "Installed": "16 GiB", "Page file": "1.9 GiB"}
    drives = rows(sections, "Drives")
    assert drives["Disk"] == "SAMSUNG MZVL21T0HCLR-00BH1, 1 TB NVMe" and " of " in drives["Home free"]
    assert rows(sections, "Display") == {"Monitor": "Mi TV", "DISPLAY1 now": "3840 × 2160, 120 Hz, scale 175%"}
    assert rows(sections, "Audio") == {"Card": "AMD High Definition Audio Device"}
    assert rows(sections, "Network") == {"Adapter 1": "Realtek PCIe GbE Family Controller, 10ec:8168, 1 Gbit/s",
                                         "Adapter 2": "Bluetooth Device (Personal Area Network)"}   # not in use
    # a device with several functions once, with the name that says most
    assert rows(sections, "USB") == {"30fa:1140": "USB Composite Device", "1c4f:0002": "USB Input Device",
                                     "33fa:0012": "BARROT Bluetooth 6.0 Adapter"}
    assert rows(sections, "Input") == {"Keyboard 1": "USB Input Device", "Keyboard 2": "HID Keyboard Device",
                                       "Pointer": "USB Input Device"}
    assert rows(sections, "OS") == {"System": "Microsoft Windows 11 Pro Insider Preview", "Version": "10.0.26320",
                                    "Architecture": "64-bit"}
    text = sysinfo.as_text(sections)
    assert text.startswith("Board\n  Board: ASRock AMD BC-250\n") and "Default string" not in text


def test_two_gpus_a_sata_drive_and_a_usb_stick(tmp_path):
    data = {"gpu": [{"Name": "AMD Radeon RX 6800 XT", "Processor": "AMD Radeon Graphics Processor (0x73BF)",
                     "Driver": "32.0.1", "Memory": 4294967295, "Ids": "1002:73BF"},
                    {"Name": "Intel(R) UHD Graphics 770", "Processor": "Intel(R) UHD Graphics Family",
                     "Driver": "31.0.2", "Memory": 1073741824, "Ids": "8086:4680"}],
            "system": {"Manufacturer": "System manufacturer", "Model": "System Product Name",
                       "TotalPhysicalMemory": 34359738368},
            "dimms": [{"Capacity": 17179869184}, {"Capacity": 17179869184}],
            "disks": [{"FriendlyName": "WDC WD40EZAZ", "MediaType": "HDD", "BusType": "SATA", "Size": 4000787030016},
                      {"FriendlyName": "CT500MX500SSD1", "MediaType": "SSD", "BusType": "SATA", "Size": 500107862016},
                      {"FriendlyName": "SanDisk Ultra", "MediaType": "Unspecified", "BusType": "USB",
                       "Size": 32000000000}],
            "firmware": "Legacy", "secure_boot": "off",
            "usb": [{"Name": "USB Composite Device", "Ids": "046D:C52B"},
                    {"Name": "Logitech Unifying Receiver", "Ids": "046D:C52B"}],
            "net": {"Name": "Intel(R) Wi-Fi 6 AX200 160MHz", "Speed": 866700000, "Enabled": True, "Ids": "8086:2723"}}
    sections = sysinfo.collect(data, home=tmp_path)
    assert [title for title, _ in sections] == ["BIOS", "GPU 1", "GPU 2", "Memory", "Drives", "Network", "USB", "OS"]
    assert rows(sections, "BIOS") == {"Boot": "Legacy BIOS", "Secure Boot": "off"}
    assert rows(sections, "GPU 1")["PCI ID"] == "1002:73bf" and "VRAM" not in rows(sections, "GPU 1")
    assert rows(sections, "GPU 2")["VRAM"] == "1 GiB"
    assert rows(sections, "Memory") == {"RAM": "32 GiB"}             # installed is no more than usable: one row
    drives = rows(sections, "Drives")
    assert (drives["Disk 1"], drives["Disk 2"], drives["Disk 3"]) == (
        "WDC WD40EZAZ, 4 TB HDD", "CT500MX500SSD1, 500.1 GB SSD", "SanDisk Ultra, 32 GB USB")
    assert rows(sections, "Network") == {"Adapter": "Intel(R) Wi-Fi 6 AX200 160MHz, 8086:2723, 866.7 Mbit/s"}
    assert rows(sections, "USB") == {"046d:c52b": "Logitech Unifying Receiver"}
    assert rows(sections, "OS")["System"]                           # Windows said nothing: what Python knows


def test_the_screens_in_use():
    """The screens the desktop shows now get a row each, with the mode in use. A refresh rate Qt does not know is
    left out."""
    in_use = {"\\\\.\\DISPLAY1": (3840, 2160, 59.94, 1.5), "\\\\.\\DISPLAY2": (1280, 720, 0.0, 1.0)}
    assert sysinfo.displays({}, in_use)[1] == [
        ("DISPLAY1 now", "3840 × 2160, 60 Hz, scale 150%"), ("DISPLAY2 now", "1280 × 720, scale 100%")]
    assert sysinfo.mode_text((1280, 720, 0.0, 1.0)) == "1280 × 720, scale 100%"


def test_nothing_reported_leaves_the_sections_out(tmp_path):
    assert [title for title, _ in sysinfo.collect({}, home=tmp_path / "gone")] == ["OS"]
    odd = {"board": "text", "cpu": [None, 3], "gpu": {"Name": None, "Memory": True}, "usb": [{"Name": "x"}]}
    assert [title for title, _ in sysinfo.collect(odd, home=tmp_path / "gone")] == ["OS"]


def test_as_text():
    assert sysinfo.as_text([("BIOS", [("Version", "P5.00"), ("Date", "05/03/2022")]), ("OS", [("Kernel", "7")])]) \
        == "BIOS\n  Version: P5.00\n  Date: 05/03/2022\nOS\n  Kernel: 7"


def test_the_question_goes_to_powershell_and_a_failure_is_an_empty_answer():
    asked = []

    def run(argv, **kwargs):
        asked.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0, json.dumps({"firmware": "UEFI"}), "")
    assert sysinfo.query(run) == {"firmware": "UEFI"}
    argv, kwargs = asked[0]
    assert argv[0] == "powershell.exe" and "-EncodedCommand" in argv and kwargs["timeout"] == sysinfo.QUERY_TIMEOUT
    assert sysinfo.query(lambda argv, **kw: subprocess.CompletedProcess(argv, 1, "not JSON", "")) == {}
    assert sysinfo.query(lambda argv, **kw: subprocess.CompletedProcess(argv, 0, "[1, 2]", "")) == {}

    def gone(argv, **kwargs):
        raise FileNotFoundError("powershell.exe")
    assert sysinfo.query(gone) == {}

    def slow(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, 1)
    assert sysinfo.query(slow) == {}


def test_nothing_of_one_device_or_one_user_is_asked():
    """No serial number, no MAC or IP address, no host or user name in the question; a device's ID is cut down to
    its vendor and product numbers inside PowerShell."""
    lowered = sysinfo.QUERY.lower()
    for word in ("serial", "macaddress", "ipaddress", "username", "dnshostname", "csname", "uuid"):
        assert word not in lowered
    assert "pnpdeviceid = " not in lowered and "Select-Object -Property $props" in sysinfo.QUERY


def test_this_machine_answers():
    """On Windows the machine itself is asked once; elsewhere nothing is started and the answer is empty."""
    data = sysinfo.query()
    if not WINDOWS:
        assert data == {}
        return
    assert {"cpu", "os", "disks"} <= set(data)
    assert any(title == "CPU" for title, _ in sysinfo.collect(data))
