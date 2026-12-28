# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): the drives read, a measurement and its result, and why something
failed. Never a serial number."""

from __future__ import annotations

import pytest
from fakes import FakeSource

from bc250_core import applog
from ssd_check import APP_ID, INFO, main_window
from test_main_window import window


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


def test_a_drive_and_its_speed(log, qapp, monkeypatch, tmp_path):
    w = window(ask=lambda dialog: 0)
    monkeypatch.setattr(w, "test_folder", lambda drive: tmp_path)
    monkeypatch.setattr(main_window.speedtest, "measure", lambda folder: (3127.4, 2913.6))
    w.measure()
    monkeypatch.setattr(main_window.speedtest, "measure", lambda folder: (_ for _ in ()).throw(
        main_window.speedtest.SpeedError("Not enough free space on the drive")))
    w.measure()
    w.show_serial()
    serial = w.current().serial
    w.close()
    lines = [one for one in log() if "Reading the drives" not in one]
    assert lines == [
        line("RESULT", "Drive read: Samsung SSD 9100 PRO 2TB, health 99 %"),
        line("ACTION", "Measure speed: Samsung SSD 9100 PRO 2TB"),
        line("RESULT", "Measured: read 3,127 MB/s, write 2,914 MB/s"),
        line("ACTION", "Measure speed: Samsung SSD 9100 PRO 2TB"),
        line("RESULT", "The measurement failed. Not enough free space on the drive", "ERROR"),
        line("ACTION", "Show serial")]
    assert serial and serial not in "".join(log())


def test_windows_that_lists_nothing(log, qapp):
    window(FakeSource(down=True)).close()
    assert log()[-1] == line("RESULT", "The drives could not be read. Windows did not list the disks", "ERROR")
