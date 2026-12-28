# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): the settings you change. Not the values it shows."""

from __future__ import annotations

import pytest

from bc250_core import applog
from system_overlay import APP_ID, INFO, overlay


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


def test_the_settings_and_not_the_values(log, qapp, machine):
    window = overlay.OverlayWindow(machine)
    window.set_row_visible("gpu", False)
    window.set_row_visible("gpu", True)
    window.set_background(55)
    window.set_on_top(False)
    for _ in range(3):
        window.refresh()
    window.timer.stop()
    window.deleteLater()
    assert log() == [line("CHANGE", "Row GPU: hidden"), line("CHANGE", "Row GPU: shown"),
                     line("CHANGE", "Background: 55 %"), line("CHANGE", "Always on top: off")]
