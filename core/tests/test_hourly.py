# SPDX-License-Identifier: GPL-3.0-or-later
"""The hourly background check: where its shortcut goes, and that it says only what needs the user."""

from __future__ import annotations

import time

from PyQt6.QtWidgets import QApplication

from bc250_core import hourly
from bc250_core.hourly import Hourly, Note


def _wait(condition, seconds: float = 5.0) -> bool:
    end = time.monotonic() + seconds
    while not condition() and time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.01)
    return condition()


def test_the_startup_folder_is_the_one_windows_names(monkeypatch, tmp_path):
    """Windows' known folder first, wherever a user or a policy put it; its standard place when Windows says none."""
    monkeypatch.setattr(hourly.platform, "WINDOWS", True)
    monkeypatch.setattr(hourly, "_known_folder", lambda guid: tmp_path / "Moved Startup")
    assert hourly.startup_folder() == tmp_path / "Moved Startup"
    monkeypatch.setattr(hourly, "_known_folder", lambda guid: None)
    monkeypatch.setattr(hourly.platform, "start_menu", lambda: tmp_path / "Programs")
    assert hourly.startup_folder() == tmp_path / "Programs" / "Startup"
    assert hourly.shortcut("Nexus Dependencies for Windows", tmp_path) == \
        tmp_path / "Nexus Dependencies for Windows hourly check.lnk"


def test_windows_answers_for_the_startup_folder():
    """On the machine the tests run on, Windows names a Startup folder; nothing is written there."""
    folder = hourly.startup_folder()
    assert folder.name and folder.is_absolute()


def test_it_says_what_needs_the_user_and_opens_the_app_on_a_click(qapp):
    said, opened = [], []
    notes = iter([Note("Updates: winget (3).", fix=True), Note()])
    checker = Hourly("Nexus Dependencies", lambda: next(notes), opened.append,
                     notify=lambda title, text: said.append((title, text)) or True, first_ms=0, interval_ms=60_000)
    assert _wait(lambda: said == [("Nexus Dependencies", "Updates: winget (3).")])
    checker.clicked()
    assert opened == [True]                                 # the note offers a fix: the app opens to offer it
    checker.check()                                         # the next hour: all is well
    assert _wait(lambda: checker.note == Note() and not checker.worker.running)
    assert said == [("Nexus Dependencies", "Updates: winget (3).")]
    checker.clicked()
    assert opened == [True, False]
    checker.timer.stop()


def test_a_check_that_fails_says_nothing(qapp):
    said = []

    def broken():
        raise OSError("offline")
    checker = Hourly("Nexus Garbage Remover", broken, lambda fix: None,
                     notify=lambda title, text: said.append(text) or True, first_ms=0, interval_ms=60_000)
    assert _wait(lambda: not checker.worker.running) and _wait(lambda: True, 0.3)
    assert said == [] and checker.note == Note()
    checker.timer.stop()


def test_what_it_starts_has_no_console_and_a_group_of_its_own():
    assert hourly.detached() == 0x08000000 | 0x00000200


def test_one_check_per_app_and_user(qapp):
    first = hourly.hold("nexus-test-hourly")
    try:
        assert first is not None
        assert hourly.hold("nexus-test-hourly") is None             # a second start ends at once
        assert hourly.hold("nexus-other-hourly") is not None        # another app has its own
    finally:
        first.unlock()
