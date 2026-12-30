# SPDX-License-Identifier: GPL-3.0-or-later
"""The Sys info window's reader: Windows' answer recorded from the owner's board (02-12-2026, with what 30-12-2026
added), and other setups (two GPUs, a SATA drive and a USB stick, a legacy BIOS, Secure Boot, controllers, nothing
reported at all). PowerShell is never started here but in the two tests that ask the machine itself, on Windows."""

from __future__ import annotations

import json
import struct
import subprocess

import pytest

from bc250_core.platform import NO_WINDOW, WINDOWS, powershell_argv, powershell_env
from bc250_core.sensors import Fan, Reading
from bc250_portal import hardware, sysinfo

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
 'microcode': [7, 112, 64, 8],
 'clock': 3349,
 'gpu': [{'Name': 'BC-250 GPU (amdgpu-wddm)',
          'Processor': 'Cyan Skillfish',
          'Driver': '40.7.216.112',
          'Memory': 4294967295,
          'Ids': '1002:13FE',
          'LinkSpeed': 4,
          'LinkWidth': 16}],
 'adapters': [{'Ids': '1002:13FE', 'Memory': 8355053568, 'Shared': 4148332544, 'VBIOS': '113-AMDRBN-003'}],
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
 'monitors': [{'Name': 'Mi TV', 'Preferred': '3840x2160'}],
 'modes': ['3840x2160'],
 'sound': {'Name': 'AMD High Definition Audio Device', 'Codec': '1002:AA01'},
 'net': [{'Name': 'Realtek PCIe GbE Family Controller', 'Speed': 1000000000, 'Enabled': True, 'Ids': '10EC:8168',
          'Driver': 'rtcx21', 'Status': 2, 'Medium': 14},
         {'Name': 'Bluetooth Device (Personal Area Network)', 'Speed': 3000000, 'Enabled': False, 'Ids': '',
          'Driver': 'BthPan', 'Status': 7, 'Medium': 10}],
 'bluetooth': {'Name': 'BARROT Bluetooth 6.0 Adapter', 'Driver': 'BTHUSB'},
 'usb': [{'Name': 'USB Composite Device', 'Ids': '30FA:1140'},
         {'Name': 'USB Input Device', 'Ids': '1C4F:0002'},
         {'Name': 'USB Input Device', 'Ids': '1C4F:0002'},
         {'Name': 'USB Input Device', 'Ids': '30FA:1140'},
         {'Name': 'USB Input Device', 'Ids': '30FA:1140'},
         {'Name': 'USB Composite Device', 'Ids': '1C4F:0002'},
         {'Name': 'BARROT Bluetooth 6.0 Adapter', 'Ids': '33FA:0012'}],
 'usb_speeds': {'33fa:0012': 1},
 'inputs': [{'Name': 'HID-compliant mouse', 'Bus': 'Bluetooth', 'Ids': '093A:2801'},
            {'Name': 'HID Keyboard Device', 'Bus': 'Bluetooth', 'Ids': '093A:2801'},
            {'Name': 'Standard PS/2 Keyboard', 'Bus': 'PS/2', 'Ids': ''}],
 'sensors': Reading(cpu_temp=49.0, gpu_temp=49.2, nvme_temp=47, chip_watts=39.4, gpu_mhz=500, gpu_mv=824,
                    fans=(Fan('Fan 2', 1152),))}


def rows(sections, title):
    return dict(next(found for name, found in sections if name == title))


def test_the_owners_board(tmp_path):
    sections = sysinfo.collect(BOARD, home=tmp_path, in_use={"\\\\.\\DISPLAY1": (3839, 2160, 119.88, 1.75)})
    assert [title for title, _ in sections] == ["Board", "BIOS", "CPU", "GPU", "Memory", "Drives", "Display", "Audio",
                                                "Network", "USB", "Input", "Sensors", "OS"]
    assert rows(sections, "Board") == {"Board": "ASRock AMD BC-250", "Product": "AMD BC-250"}  # no "Default string"
    assert rows(sections, "BIOS") == {"Version": "P5.00", "Vendor": "American Megatrends Inc.", "Date": "05/03/2022",
                                      "Boot": "UEFI"}                # Secure Boot was not reported: left out
    assert rows(sections, "CPU") == {"Model": "AMD BC-250", "Online": "8 cores, 16 threads", "Max clock": "3.20 GHz",
                                     "Clock now": "up to 3.35 GHz", "Microcode": "0x8407007"}
    # AdapterRAM at its 32-bit limit says nothing: the VRAM is the adapter's own
    assert rows(sections, "GPU") == {"Model": "BC-250 GPU (amdgpu-wddm)", "Chip": "Cyan Skillfish",
                                     "PCI ID": "1002:13fe", "Driver": "40.7.216.112", "VRAM": "7.8 GiB",
                                     "Shared memory": "3.9 GiB", "VBIOS": "113-AMDRBN-003",
                                     "PCIe link": "16.0 GT/s PCIe x16"}
    assert rows(sections, "Memory") == {"RAM": "7.7 GiB", "Installed": "16 GiB", "Page file": "1.9 GiB"}
    drives = rows(sections, "Drives")
    assert drives["Disk"] == "SAMSUNG MZVL21T0HCLR-00BH1, 1 TB NVMe" and " of " in drives["Home free"]
    assert rows(sections, "Display") == {"Monitor": "Mi TV, 3840x2160 preferred",
                                         "DISPLAY1 now": "3840 × 2160, 120 Hz, scale 175%"}
    assert rows(sections, "Audio") == {"Card": "AMD High Definition Audio Device, codec 1002:aa01"}
    assert rows(sections, "Network") == {
        "Adapter 1": "Realtek PCIe GbE Family Controller, 10ec:8168, wired, rtcx21, 1 Gbit/s",
        "Adapter 2": "Bluetooth Device (Personal Area Network), Bluetooth, BthPan, not connected",
        "Bluetooth": "BARROT Bluetooth 6.0 Adapter, BTHUSB"}
    # a device with several functions once, with the name that says most
    assert rows(sections, "USB") == {"30fa:1140": "USB Composite Device", "1c4f:0002": "USB Input Device",
                                     "33fa:0012": "BARROT Bluetooth 6.0 Adapter, USB 1.1"}
    assert rows(sections, "Input") == {"HID-compliant mouse": "Bluetooth, 093a:2801",
                                       "HID Keyboard Device": "Bluetooth, 093a:2801", "Standard PS/2 Keyboard": "PS/2"}
    assert rows(sections, "Sensors") == {"CPU": "49.0 °C", "GPU": "49.2 °C", "NVMe drive": "47.0 °C",
                                         "Chip power": "39.4 W", "GPU clock": "500 MHz", "GPU voltage": "0.82 V",
                                         "Fan 2": "1152 RPM"}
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


def test_a_fractional_scale_shows_the_screens_own_resolution():
    """Qt's size times 175 % is a pixel off: the size the screen runs at shows. A size of another screen does not
    count."""
    in_use = {"\\\\.\\DISPLAY1": (3839, 2161, 59.94, 1.75)}
    assert sysinfo.displays({"modes": ["1920x1080", "3840x2160"]}, in_use)[1] == [
        ("DISPLAY1 now", "3840 × 2160, 60 Hz, scale 175%")]
    assert sysinfo.listed_mode((2560, 1440, 60.0, 1.0), ["3840x2160", "odd"]) == (2560, 1440, 60.0, 1.0)
    assert sysinfo.displays({"modes": None}, in_use)[1] == [("DISPLAY1 now", "3839 × 2161, 60 Hz, scale 175%")]


def test_only_the_sensors_that_read_show():
    assert sysinfo.sensors({"sensors": Reading(gpu_temp=61)}) == ("Sensors", [("GPU", "61.0 °C")])
    assert sysinfo.sensors({"sensors": Reading()}) == ("Sensors", []) == sysinfo.sensors({})


def test_the_microcode_in_four_bytes_or_eight():
    assert sysinfo.microcode({"microcode": [7, 112, 64, 8]}) == "0x8407007"
    assert sysinfo.microcode({"microcode": [0, 0, 0, 0, 0x2B, 1, 0, 0]}) == "0x12b"
    for odd in (None, [], [0, 0, 0, 0], [1, 2], ["7", 1, 1, 1], [300, 0, 0, 0], 7):
        assert sysinfo.microcode({"microcode": odd}) == ""


def test_the_clock_without_the_counters():
    assert ("Clock now", "3.20 GHz") in sysinfo.cpu({"cpu": {"CurrentClockSpeed": 3200}, "clock": 0})[1]


def test_two_cards_of_one_kind_each_take_their_own_adapter():
    card = {"Name": "Card", "Ids": "1002:73BF"}
    sections = sysinfo.gpus({"gpu": [card, card, {"Name": "Basic", "Ids": ""}], "adapters": [
        {"Ids": "1002:73BF", "Memory": 2**34}, {"Ids": "1002:73BF", "Memory": 2**33}]})
    assert [dict(rows)["VRAM"] for _, rows in sections] == ["16 GiB", "8 GiB", ""]


def test_wifi_and_an_adapter_without_a_link():
    net = [{"Name": "Wi-Fi card", "Speed": 866700000, "Enabled": True, "Driver": "Netwtw10", "Medium": 9, "Status": 2},
           {"Name": "LAN card", "Speed": None, "Enabled": False, "Medium": 14, "Status": 7},
           {"Name": "Odd card", "Medium": 0, "Status": 2}]
    assert sysinfo.network({"net": net})[1] == [
        ("Adapter 1", "Wi-Fi card, Wi-Fi, Netwtw10, 866.7 Mbit/s"), ("Adapter 2", "LAN card, wired, not connected"),
        ("Adapter 3", "Odd card, connected")]


def test_two_controllers_of_one_name_are_told_apart():
    pad = {"Name": "HID-compliant game controller", "Bus": "USB", "Ids": "054C:0DF2"}
    assert sysinfo.inputs({"inputs": [pad, pad, {**pad, "Bus": "Bluetooth", "Ids": "054C:09CC"}]})[1] == [
        ("HID-compliant game controller", "USB, 054c:0df2"), ("HID-compliant game controller", "Bluetooth, 054c:09cc")]


def test_a_hubs_answer_about_a_port():
    """USB_NODE_CONNECTION_INFORMATION_EX: the port, the device's descriptor, its speed and whether one is there."""
    descriptor = struct.pack("<BBHBBBBHHHBBBB", 18, 1, 0x200, 0, 0, 0, 64, 0x33FA, 0x12, 0x100, 1, 2, 0, 1)
    answer = struct.pack("<I", 3) + descriptor + bytes([1, 2, 0]) + struct.pack("<HII", 5, 2, 1)
    assert hardware.connection(answer) == ("33fa:0012", 2)
    assert hardware.connection(answer[:31] + bytes(4)) is None          # nothing on the port
    assert hardware.connection(b"") is None


def test_the_fastest_core_counts_and_the_total_does_not():
    values = {"base": {"0,0": 3200.0, "0,1": 3200.0, "0,_Total": 3200.0},
              "performance": {"0,0": 50.0, "0,1": 105.0, "0,_Total": 200.0, "0,7": 300.0}}
    assert hardware.fastest(values) == 3360
    assert hardware.fastest({}) == 0


def test_a_reader_that_fails_is_left_out():
    def broken():
        raise OSError("no")
    assert hardware.read({"modes": lambda: ["3840x2160"], "adapters": broken}) == {"modes": ["3840x2160"]}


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


@pytest.mark.skipif(not WINDOWS, reason="the question is PowerShell's")
def test_a_devices_bus_and_numbers_leave_its_address_behind():
    """The IDs of a DualShock 4 on Bluetooth, a mouse on Bluetooth LE and others, with a made-up address."""
    parts = {r"HID\{00001124-0000-1000-8000-00805F9B34FB}_VID&0002054C_PID&09CC&COL01\9&1": "Bluetooth 054C:09CC",
             r"HID\{00001812-0000-1000-8000-00805F9B34FB}_DEV_VID&02093A_PID&2801_REV&0001_AABBCCDDEEFF&COL01\9&1":
             "Bluetooth 093A:2801",
             r"HID\VID_045E&PID_028E&IG_00\7&1": "USB 045E:028E", r"ROOT\RDP_KBD\0000": "virtual ",
             r"ACPI\PNP0303\0": "PS/2 ", r"HID\MSFT0001&COL01\5&1": "other bus "}
    functions = [line for line in sysinfo.QUERY.split("$bios = ")[0].splitlines()[3:]]
    ask = [f"\"$(Bus ([pscustomobject]@{{ PNPDeviceID = '{key}'; Service = '{'i8042prt' if 'PNP0303' in key else ''}' }})) "
           f"$(HidIds '{key}')\"" for key in parts]
    done = subprocess.run(powershell_argv("\n".join([*functions, *ask])), capture_output=True, text=True, timeout=60,
                          check=False, creationflags=NO_WINDOW, env=powershell_env())
    assert done.stdout.splitlines() == list(parts.values())


def test_this_machine_answers():
    """On Windows the machine itself is asked once; elsewhere nothing is started and the answer is empty."""
    data = sysinfo.query()
    if not WINDOWS:
        assert data == {}
        return
    assert {"cpu", "os", "disks", "inputs", "bluetooth", "microcode"} <= set(data)
    assert set(hardware.read()) == set(hardware.READERS)            # none of them failed
    assert any(title == "CPU" for title, _ in sysinfo.collect(data))
