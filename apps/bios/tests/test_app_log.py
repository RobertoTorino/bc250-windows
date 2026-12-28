# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): what is shown, the question and its answer, and why a read or a dump
failed. The messages are Qt's own, so core has no line of them."""

from __future__ import annotations

import json

import pytest
from PyQt6.QtWidgets import QMessageBox

from bc250_core import applog
from bios_reader import APP_ID, INFO, device
from test_main_window import window  # noqa: F401 (a fixture)


@pytest.fixture
def log(tmp_path, monkeypatch):
    """The lines of the app's log, without the time and the tag."""
    path = tmp_path / "app.log"
    monkeypatch.setattr(applog, "_app", "")
    monkeypatch.setattr(applog, "_told", set())
    monkeypatch.setattr(applog, "_shown", ("", 0.0))
    monkeypatch.setattr(applog, "_hook", lambda _log: None)
    applog.setup(APP_ID, path, private=True)
    yield lambda: [line.split(" | ", 1)[1] for line in path.read_text(encoding="utf-8").splitlines()]
    logger = applog.logger(APP_ID)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()


def line(kind: str, text: str, level: str = "INFO") -> str:
    return f"{level} | {INFO.name} | {kind} | {text}"


def test_a_read_of_the_values(log, window, monkeypatch):  # noqa: F811
    answers = [QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.Yes]
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: answers.pop(0))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: None)
    window.read_values()
    window.read_values()

    def declined(keys, folder):
        raise device.DeviceError("Windows' prompt was declined. The values were not read.")
    window.reader = declined
    window.read_values()
    lines = log()[-6:]
    assert lines[0].endswith("Read values? No") or "No" in lines[0]
    assert lines[2:4] == [line("RESULT", "Values read: 0. The BIOS keeps 1 to itself."),
                          line("RESULT", "Shown: this board, Stock BIOS P9.99")]
    assert lines[5] == line("RESULT", "Windows' prompt was declined. The values were not read.", "WARNING")


def test_a_dump_that_cannot_be_read(log, window, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: None)
    bad = tmp_path / "x.bin"
    bad.write_bytes(bytes(100))
    window.load_dump_file(bad)
    assert log()[-1].startswith(line("RESULT", "Could not read x.bin: ", "ERROR"))


def test_the_administrators_copy(log, tmp_path):
    request = tmp_path / device.REQUEST
    request.write_text(json.dumps({"variables": [["GUID", "Setup"]]}), encoding="utf-8")

    def refused():
        raise device.DeviceError("This process has no right to read the firmware's variables.")
    assert device.run_request(request, tmp_path / device.RESULT, refused) == device.NO_PRIVILEGE
    assert log() == [line("RESULT", "As administrator: This process has no right to read the firmware's variables.",
                          "ERROR")]
