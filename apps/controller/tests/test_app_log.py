# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): the controllers that come and go, the firmware, each step and why
it failed. Never a controller's address."""

from __future__ import annotations

import pytest

from bc250_core import applog
from conftest import FakeDevice, plug, unplug
from controller import APP_ID, INFO, main_window, updater
from test_main_window import ADDRESS, make, wait  # noqa: F401 (a fixture)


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


@pytest.fixture(autouse=True)
def no_intro():
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)


def test_a_controller_that_comes_and_goes(log, make, tmp_path):  # noqa: F811
    window = make(check=False)
    plug(tmp_path / "sys")
    window.refresh()
    window.refresh()
    unplug(tmp_path / "sys")
    window.refresh()
    assert log() == [
        line("RESULT", "Controllers: none"), line("RESULT", "Controllers: DualSense Edge, USB cable"),
        line("RESULT", "The DualSense Edge runs firmware 0x0200."), line("RESULT", "Controllers: none")]


def test_a_controller_that_cannot_be_read(log, make, tmp_path):  # noqa: F811
    class Broken(FakeDevice):
        def get_feature(self, report_id):
            raise OSError(31, "A device attached to the system is not functioning")
    plug(tmp_path / "sys")
    make(device=Broken(), check=False)
    assert log()[-1] == line("RESULT", "The controller could not be read: A device attached to the system is not "
                             "functioning.", "ERROR")


def test_the_firmware(log, make, tmp_path, qapp):  # noqa: F811
    def fail(dev, data, progress):
        raise updater.UpdateError("The controller could not write the firmware to its flash memory.")
    plug(tmp_path / "sys")
    window = make()
    window.update_button.click()
    wait(qapp, lambda: window.updating)
    assert log()[2:] == [
        line("ACTION", "Ask Sony's server for the latest firmware"),
        line("RESULT", "The latest firmware: 000B 0x0630, 0044 0x0217"),
        line("RESULT", "The firmware update to 0x0217 starts. The DualSense Edge runs 0x0200."),
        line("CHANGE", "Firmware 0x0217 is sent to the controller."),
        line("RESULT", "The DualSense Edge runs firmware 0x0200.")]
    window = make(update=fail)
    window.update_button.click()
    wait(qapp, lambda: window.updating)
    assert line("RESULT", "Update: The update did not finish. The controller could not write the firmware to "
                "its flash memory.", "ERROR") in log()


def test_turn_off_and_the_settings(log, make, tmp_path):  # noqa: F811
    plug(tmp_path / "sys", bus="bluetooth")
    window = make(check=False)
    window.choose_idle(0)
    window.choose_light("#0050ff")
    window.switch_check()
    window.test_vibration()
    window.off_button.click()
    lines = log()[2:]
    for one in (line("CHANGE", "Off when unused: Never"), line("CHANGE", "Light bar: Blue"),
                line("CHANGE", "Check for firmware at start: on"), line("ACTION", "Test the vibration"),
                line("ACTION", "Turn off the controller"), line("RESULT", "The controller is off.")):
        assert one in lines, one
    window.disconnect_bluetooth = lambda _address: "Bluetooth did not let go of the controller."
    window.turn_off()
    assert log()[-1].startswith(line("RESULT", "Turn off: Bluetooth did not let go of the controller.", "ERROR"))
    assert ADDRESS not in "".join(log())
