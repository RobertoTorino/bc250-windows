# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): HelixSR into a game and out again, a game that starts, the setup's
steps, and why something failed."""

from __future__ import annotations

import pytest

from bc250_core import applog
from tests.test_main_window import (  # noqa: F401 (fixtures)
    answers, library, make, nothing_outside, release, window,
)
from upscaler import APP_ID, INFO, backend, main_window
from upscaler.acquire import SetupOutcome, UpdateStatus
from upscaler.backend import HelixError
from upscaler.main_window import INSTALLED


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


def test_into_a_game_and_out_again(log, window):  # noqa: F811
    window.run_button.click()
    window.open_page(INSTALLED)
    window.remove_button.click()
    assert [one for one in log() if "looked through" not in one] == [
        line("ACTION", "Run SomeGame with HelixSR"),
        line("CHANGE", "HelixSR 3.4.1 is in SomeGame: amd_fidelityfx_upscaler_dx12.dll"),
        line("RESULT", "Starting SomeGame through Steam."), line("CHANGE", "HelixSR is out of SomeGame"),
        line("RESULT", "SomeGame has its own files back.")]


def test_why_it_did_not_go_in(log, window, monkeypatch):  # noqa: F811
    def fail(*_args):
        raise HelixError("The file is in use.")
    monkeypatch.setattr(backend, "update_deployment", fail)
    window.install_button.click()
    assert log()[-2:] == [line("ACTION", "Install HelixSR in SomeGame"),
                          line("RESULT", "HelixSR did not go in: The file is in use.", "ERROR")]


def test_a_setup_that_fails_leaves_its_last_lines(log, window):  # noqa: F811
    window.set_stage("Building the network")
    for number in range(30):
        window.append(f"step {number}")
    window.setup_finished(SetupOutcome(False, None, "", "The build stopped.", 1.0))
    lines = log()
    assert lines[-1] == line("RESULT", "HelixSR was not set up: The build stopped.", "ERROR")
    assert lines[-2] == line("RESULT", "Setup: step 29", "WARNING")
    assert len([one for one in lines if "Setup: step" in one]) == main_window.LOG_LINES


def test_the_settings_and_the_latest_release(log, window):  # noqa: F811
    window.switch("updates/check_on_start", True)
    window.updates_checked({"helixsr": UpdateStatus("HelixSR", "3.4.1", release("3.5.0"))})
    assert log()[-2:] == [line("CHANGE", "Check when the app opens: off"),
                          line("RESULT", "HelixSR on this PC: 3.4.1. The latest release: 3.5.0")]
