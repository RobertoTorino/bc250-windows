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
])
def test_private_things_get_a_word(line, masked):
    assert sharing.mask(line, KNOWN) == masked


@pytest.mark.parametrize("line", [
    "driver version 40.7.216.120", "driver 0.7.216.120-bc250.1", "Driver: 40.7.216.120", "listens on 127.0.0.1",
    "04:15:14.191 dpm 1800 MHz 824 mV 46.4 C", "id 5f3a:00:1c 0x000700D8", r"C:\Users\Public\a", "Janet and JANES-PC2",
    "04:15:14:191", "gpu 1002:13fe"])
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
