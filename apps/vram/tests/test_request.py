# SPDX-License-Identifier: GPL-3.0-or-later
"""The copy of the app that Windows starts as administrator. The EFI partition is a temp folder here."""

from __future__ import annotations

import sys
from contextlib import contextmanager

import pytest

from bc250_core import applog
from memory_manager import APP_ID, request
from memory_manager.__main__ import main

LINE = "version=0.3.0 bc250=1 already=0 err=0x0 cores=already vram=off uma=8192"


@pytest.fixture
def efi(tmp_path):
    folder = tmp_path / "EFI" / "bc250"
    folder.mkdir(parents=True)
    (folder / "bc250-sbl.efi").write_bytes(b"MZ" + "\\EFI\\bc250\\vram.mb".encode("utf-16-le"))

    @contextmanager
    def partition():
        yield tmp_path
    return folder, partition


@pytest.mark.parametrize("name", request.PROGRAMS)
def test_the_request_is_one_file_with_the_split(efi, name):
    folder, partition = efi
    (folder / "bc250-sbl.efi").rename(folder / name)
    assert request.apply("6144", lambda: LINE, partition) == request.DONE
    assert (folder / request.FILE).read_bytes() == b"6144"
    assert request.apply(request.CANCEL, lambda: LINE, partition) == request.DONE
    assert [one.name for one in folder.iterdir()] == [name]
    assert request.apply(request.CANCEL, lambda: LINE, partition) == request.DONE      # nothing there is fine too


@pytest.mark.parametrize("value", ["", "abc", "256", "6145", "10256", "-512", "6144 ", "99999"])
def test_a_split_the_board_does_not_have_is_refused(efi, value):
    folder, partition = efi
    assert request.apply(value, lambda: LINE, partition) == request.BAD_REQUEST and not (folder / request.FILE).exists()


@pytest.mark.parametrize("line", ["", LINE.replace("bc250=1", "bc250=0"), LINE.replace("uma=8192", "uma=0"),
                                  LINE.replace(" uma=8192", "")])
def test_nothing_is_asked_when_the_program_did_not_run(efi, line):
    folder, partition = efi
    assert request.apply("6144", lambda: line, partition) == request.NO_PROGRAM and not (folder / request.FILE).exists()


def test_nothing_is_asked_of_a_program_that_does_not_know_the_file(efi):
    folder, partition = efi
    (folder / "bc250-sbl.efi").write_bytes(b"MZ")
    assert request.apply("6144", lambda: LINE, partition) == request.NO_PROGRAM and not (folder / request.FILE).exists()


def test_a_partition_that_does_not_open_is_said(caplog):
    def partition():
        raise OSError("Windows did not open the EFI partition")
    assert request.apply("6144", lambda: LINE, partition) == request.NOT_WRITTEN


def test_the_elevated_copy_opens_no_window(monkeypatch):
    asked, logs = [], []
    monkeypatch.setattr(applog, "setup", lambda app, private: logs.append((app, private)))
    monkeypatch.setattr(request, "apply", lambda value: asked.append(value) or 4)
    monkeypatch.setattr(sys, "argv", ["memory_manager", "--split", "6144"])
    assert main() == 4 and asked == ["6144"] and logs == [(APP_ID, True)]
