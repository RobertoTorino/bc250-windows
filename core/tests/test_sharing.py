# SPDX-License-Identifier: GPL-3.0-or-later
"""sharing: what is private goes out of a log's copy, and what a developer needs stays."""

from __future__ import annotations

import zipfile

import pytest

from bc250_core import sharing

KNOWN = {"Jane": "<user>", "JANES-PC": "<pc>"}


@pytest.mark.parametrize(("line", "masked"), [
    (r"open C:\Users\Jane\Games\a.exe", r"open C:\Users\<user>\Games\a.exe"),
    (r"open D:\Users\Some One\x", r"open D:\Users\<user>\x"),
    ("host janes-pc, user JANE", "host <pc>, user <user>"),
    ("Task-S-1-5-21-111-222-333-1000 ran", "Task-<account> ran"),
    ("from 192.168.1.20 to 8.8.8.8:53", "from <address> to <address>:53"),
    ("fe80::1c2b:3d4e%12 up", "<address> up"),
    ("mac 00:1A:2b:3C:4d:5E, 00-1A-2B-3C-4D-5E", "mac <network card>, <network card>"),
    ("mail jane.doe@example.org now", "mail <e-mail> now"),
    ("SSD serial=S4EVNX0M", "SSD serial=<serial>"),
    ("password=hunter22 next", "password=<key> next"),
    ('{"api_key": "abcd1234", "a": 1}', '{"api_key": "<key>", "a": 1}'),
    ("Authorization: Bearer abc.def.ghi", "Authorization: Bearer <key>"),
    ("open https://browser.geekbench.com/v7/gpu/1/claim?key=123456", "open https://browser.geekbench.com/v7/gpu/1/claim?key=<key>"),
    ("used ghp_" + "a1B2" * 9, "used <key>"),
    ("Moved license key 3DM-AB12****-****-*Z9 to the store", "Moved license key <key> to the store"),
    ("ABCDE-12345-FGHIJ-67890-KLMNO", "<key>"),
])
def test_private_things_get_a_word(line, masked):
    assert sharing.mask(line, KNOWN) == masked


@pytest.mark.parametrize("line", [
    "driver version 40.7.216.120", "driver 0.7.216.120-bc250.1", "Driver: 40.7.216.120", "listens on 127.0.0.1",
    "04:15:14.191 dpm 1800 MHz 824 mV 46.4 C", "id 5f3a:00:1c 0x000700D8", r"C:\Users\Public\a", "Janet and JANES-PC2",
    "04:15:14:191", "gpu 1002:13fe", "PublicKeyToken=31bf3856ad364e35", "the key W was pressed", "token ring", "Driver Version:  10/22/2026,32.0.21.5", "powershell -ExecutionPolicy Bypass -File a.ps1", "Exit code=0xC0000005",
    "3DMark-SteelNomad-1773", "shader key 0x12345678"])
def test_what_a_developer_needs_stays(line):
    assert sharing.mask(line, KNOWN) == line


def test_a_name_that_tells_nothing_stays(monkeypatch):
    monkeypatch.setenv("USERNAME", "Jane")
    monkeypatch.setenv("COMPUTERNAME", "BC-250")
    assert sharing.names() == {"Jane": "<user>"}


def test_the_zip_has_masked_copies_and_the_logs_stay(tmp_path):
    one, two = tmp_path / "Jane.log", tmp_path / "b" / "Jane.log"
    two.parent.mkdir()
    one.write_bytes(b"user Jane\n")
    two.write_bytes(b"1.2.3.4\n")
    count = sharing.pack([one, two], tmp_path / "share.zip", KNOWN)
    with zipfile.ZipFile(tmp_path / "share.zip") as found:
        assert found.namelist() == ["user.log", "2-user.log"]
        assert found.read("user.log") == b"user <user>\n" and found.read("2-user.log") == b"<address>\n"
    assert count == {"<user>": 1, "<address>": 1} and one.read_text(encoding="utf-8") == "user Jane\n"
