# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): the camera's state when it changes, what was pressed, changed settings, and
why something failed. Not every look at the ports, nor a frame."""

from __future__ import annotations

import pytest

from bc250_core import applog
from test_main_window import BOOT, NO_DRIVER, FakePreview, look, make, settle  # noqa: F401 (make is a fixture)
from webcam import APP_ID, INFO, loader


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


def test_from_the_plug_to_the_picture(log, make, qapp):  # noqa: F811
    window = make(NO_DRIVER, have_firmware=True)
    for _ in range(3):
        look(qapp, window, 1)
    window.allow_access()
    settle(qapp, window)
    look(qapp, window, 30)
    look(qapp, window)
    window.toggle_preview()
    window.toggle_preview()
    window.set_view("left")
    lines = log()
    assert lines[:3] == [
        line("RESULT", "The camera: No access", "WARNING"),
        line("ACTION", "Allow access: asking Windows for an administrator."),
        line("RESULT", "Allow access: WinUSB is the bootloader's driver.")]
    assert line("RESULT", "The PS5 HD Camera is ready.") in lines and line("RESULT", "The camera: Ready") in lines
    assert sum("Load firmware by itself: " in one for one in lines) == 1
    assert lines[-3].startswith(line("ACTION", "Start the picture: "))
    assert lines[-2:] == [line("ACTION", "Stop the picture"), line("CHANGE", "View: Left half")]
    assert len([one for one in lines if "No access" in one]) == 1


def test_what_fails(log, make, qapp):  # noqa: F811
    preview = FakePreview()
    window = make(BOOT, have_firmware=True, preview=preview)
    window.world.outcome = loader.Outcome(False, "The camera took 3 of 512 bytes at offset 0.")
    window.start_load()
    settle(qapp, window)
    window.world.outcome = loader.Outcome(True, "The PS5 HD Camera is ready.")
    window.start_load()
    settle(qapp, window)
    look(qapp, window)
    preview.problem = "Another app has the camera."
    window.toggle_preview()
    errors = [one for one in log() if one.startswith("ERROR")]
    assert errors == [line("RESULT", "Load firmware: The camera took 3 of 512 bytes at offset 0.", "ERROR"),
                      line("RESULT", "The picture did not start: Another app has the camera.", "ERROR")]
