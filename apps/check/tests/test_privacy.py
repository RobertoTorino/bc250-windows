# SPDX-License-Identifier: GPL-3.0-or-later
"""Masked reports, as Bazzite's: this machine's values replaced literally, patterns for the rest, the board's own
name kept. The Windows readers parse what Windows answers, here as recorded bytes."""

from __future__ import annotations

import struct

from board_test import hardware, privacy
from board_test.privacy import Redactor, mask_file

SECRETS = {"0025_38BC_21B4_42FC.": "<serial>", "72A5-4075": "<serial>", "A8-A1-59-B2-84-3D": "<mac>",
           "03000200-0400-0500-0006-000700080009": "<machine-id>"}


def redactor() -> Redactor:
    return Redactor(SECRETS, {"Robin", "ROBIN-PC"}, folders=lambda line: line.replace(r"C:\Users\Robin",
                                                                                      "%USERPROFILE%"))


def test_names_are_masked_as_whole_words():
    r = redactor()
    assert r("Signed in as Robin on ROBIN-PC.") == "Signed in as <name> on <name>."
    assert r(r"ROBIN-PC\Robin") == r"<name>\<name>"
    assert r("robin@Robin") == "robin@<name>"
    assert r("win-check bc250-board-test Robinson") == "win-check bc250-board-test Robinson"


def test_folders_are_written_for_anyone():
    r = redactor()
    assert r(r"Report: C:\Users\Robin\AppData\Local\x.log") == r"Report: %USERPROFILE%\AppData\Local\x.log"
    assert r(r"Owner: C:\Users\alex\Documents") == r"Owner: C:\Users\<name>\Documents"
    assert r(r"C:\Users\Public\Desktop") == r"C:\Users\Public\Desktop"
    assert r("USERNAME=Kim COMPUTERNAME=KIM-PC") == "USERNAME=<name> COMPUTERNAME=<name>"


def test_machine_values_and_patterns():
    r = redactor()
    assert r("Serial 0025_38BC_21B4_42FC. on C: 72A5-4075") == "Serial <serial> on C: <serial>"
    assert r("UUID 03000200-0400-0500-0006-000700080009") == "UUID <machine-id>"
    assert r("Ethernet A8-A1-59-B2-84-3D, other 04:7f:0e:03:8c:3a") == "Ethernet <mac>, other <mac>"
    assert r("SerialNumber : S4EWNX0R123456") == "SerialNumber : <serial>"
    assert r('"serial_number": "ABCD1234"') == '"serial_number": "<serial>"'


def test_addresses_but_not_times_or_versions():
    r = redactor()
    assert r("Gateway 192.168.1.1, loopback 127.0.0.1") == "Gateway <ip>, loopback 127.0.0.1"
    assert r("IPv6 fe80::1c2d:3e4f:5a6b:7c8d%12") == "IPv6 <ip>%12"
    assert r("2026-12-09 16:18:00 - INFO: version 10.0.26100.1") == "2026-12-09 16:18:00 - INFO: version 10.0.26100.1"


def test_the_speed_test_is_masked():
    r = redactor()
    assert r("INFO: Server: Example Net; ISP: Example Cable") == "INFO: Server: Example Net; ISP: <isp>"
    assert r("INFO: Result URL: https://www.speedtest.net/result/c/0123-abcd") == "INFO: Result URL: <result-url>"


def test_the_boards_name_is_no_computer_name_to_mask(monkeypatch):
    """This board is called BC-250, and every report says BC-250 board detected."""
    monkeypatch.setattr(privacy.socket, "gethostname", lambda: "BC-250")
    monkeypatch.setattr(privacy.getpass, "getuser", lambda: "Robin")
    monkeypatch.setenv("COMPUTERNAME", "BC-250")
    monkeypatch.setenv("USERNAME", "Robin")
    monkeypatch.setenv("USERDOMAIN", "BC-250")
    assert privacy._names() == {"Robin"}
    r = Redactor({}, folders=lambda line: line)
    assert r("SUCCESS: BC-250 board detected for Robin.") == "SUCCESS: BC-250 board detected for <name>."


def test_machine_secrets_read_every_source(monkeypatch):
    monkeypatch.setattr(hardware, "smbios", lambda: hardware.Smbios("AMI", "P5.00", "05/03/2022", ["SN12345"],
                                                                    "4C4C4544-0001"))
    monkeypatch.setattr(hardware, "drives", lambda: [hardware.Drive(0, "SAMSUNG", "0025_38BC.", 17, 10)])
    monkeypatch.setattr(hardware, "volume_serials", lambda: ["72A5-4075"])
    monkeypatch.setattr(hardware, "mac_addresses", lambda: ["A8-A1-59-B2-84-3D"])
    found = privacy.machine_secrets()
    assert found["SN12345"] == found["0025_38BC."] == found["0025_38BC"] == found["72A5-4075"] == "<serial>"
    assert found["4C4C4544-0001"] == found["4c4c4544-0001"] == "<machine-id>"
    assert found["a8:a1:59:b2:84:3d"] == found["A8A159B2843D"] == "<mac>"


def test_a_report_is_masked_in_place(tmp_path):
    report = tmp_path / "20261209-161800_all.log"
    report.write_bytes("\ufeff2026-12-09 16:18:00 - INFO: Gateway 10.0.0.1\r\n"
                       "2026-12-09 16:18:00 - [TEST 00] Platform\r\n".encode("utf-8"))
    assert mask_file(report, redactor())
    text = report.read_text(encoding="utf-8")
    assert "<ip>" in text and "[TEST 00] Platform" in text
    assert list(tmp_path.iterdir()) == [report]
    assert not mask_file(tmp_path / "gone.log", redactor())


def test_this_machines_redactor_builds():
    """The readers answer on any Windows, under a user's rights."""
    r = Redactor()
    assert r("SUCCESS: BC-250 board detected.") == "SUCCESS: BC-250 board detected."


def _structure(kind: int, formatted: bytes, *strings: bytes) -> bytes:
    body = bytes([kind, 4 + len(formatted)]) + b"\0\0" + formatted
    return body + (b"\0".join(strings) + b"\0\0" if strings else b"\0\0")


def test_smbios_is_parsed():
    bios = _structure(0, bytes([1, 2, 0, 0, 3]), b"American Megatrends Inc.", b"P5.00", b"05/03/2022")
    raw_id = bytes(range(16))
    system = _structure(1, bytes([0, 0, 0, 1]) + raw_id, b"Default string")
    board = _structure(2, bytes([0, 0, 0, 1]), b"BOARD123")
    data = bios + system + board + _structure(127, b"")
    found = hardware.parse_smbios(struct.pack("<BBBBI", 0, 3, 3, 0, len(data)) + data)
    assert (found.bios_vendor, found.bios_version, found.bios_date) == ("American Megatrends Inc.", "P5.00",
                                                                        "05/03/2022")
    assert found.serials == ["BOARD123"]                          # Default string is no serial
    assert found.uuid == "03020100-0504-0706-0809-0A0B0C0D0E0F"   # as Windows writes it
    assert hardware.parse_smbios(b"") == hardware.Smbios()


def test_a_drive_descriptor_and_the_cores_are_parsed():
    head = struct.pack("<IIBBBBIIIII", 1, 64, 0, 0, 0, 0, 0, 40, 0, 52, hardware.BUS_NVME)
    raw = head.ljust(40, b"\0") + b"SAMSUNG\0\0\0\0\0" + b"0025_38BC.\0"
    assert hardware.parse_descriptor(raw) == ("SAMSUNG", "0025_38BC.", hardware.BUS_NVME)
    core = struct.pack("<IIBBxxxxxxxxxxxxxxxxxxxxH", 0, 48, 1, 0, 1) + struct.pack("<QH6x", 0b11, 0)
    assert hardware.parse_processors(core * 6) == (6, 12)
