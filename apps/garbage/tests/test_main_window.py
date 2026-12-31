# SPDX-License-Identifier: GPL-3.0-or-later
"""The window lists what was found, each place checked, and deletes only what stays checked after a question. The version
and the icons are where the checks expect them."""

from __future__ import annotations

import os
from pathlib import Path

from bc250_core.full import popups
from bc250_core.theme import GREEN, ORANGE
from garbage_remover import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__
from garbage_remover.garbage import NOTIFY_FROM, Garbage
from garbage_remover.main_window import EVERY_DRIVE, MainWindow, where_text


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def wait(qapp, window):
    while window.worker.running:
        qapp.processEvents()


def places():
    dumps = Path(os.environ["LOCALAPPDATA"]) / "CrashDumps"
    return [Garbage("dumps", "Crash dumps", dumps, "why", (dumps / "a.dmp",), size=NOTIFY_FROM, files=3),
            Garbage("recycle", "Recycle Bin", None, "why", size=3 << 20, files=1)]


def opened(qapp, found, remover=lambda chosen: []):
    window = MainWindow(finder=lambda: found, remover=remover)
    wait(qapp, window)
    return window


def test_a_clean_machine(qapp):
    window = opened(qapp, [])
    assert window.windowTitle() == APP_NAME and (window.total_box.value, window.total_box.color) == ("Nothing", GREEN)
    assert "No place" in window.message.text()
    assert not window.delete_button.isEnabled() and window.refresh_button.isEnabled()
    window.close()


def test_every_row_is_checked_and_unchecking_keeps_a_place(qapp):
    window = opened(qapp, places())
    assert [row.isChecked() for row in window.rows] == [True, True]
    assert window.rows[1].texts == ("Recycle Bin", EVERY_DRIVE, "1 file", "3.0 MB")
    assert window.total_box.color == ORANGE and window.places_box.value == "2 of 2"
    window.rows[0].pressed_by_key()                         # a controller's A
    assert window.checked_box.value == "3.0 MB" and window.places_box.value == "1 of 2"
    window.rows[1].click()
    assert window.checked_box.value == "None" and not window.delete_button.isEnabled()
    window.grab()
    window.close()


def test_the_first_row_has_the_focus_once_the_places_are_found(qapp):
    window = MainWindow(finder=places, remover=lambda chosen: [])
    window.show()
    window.activateWindow()
    wait(qapp, window)
    assert window.focusWidget() is window.rows[0]
    window.close()


def test_delete_asks_first_and_takes_only_what_is_checked(qapp, monkeypatch):
    removed, asked = [], []
    window = opened(qapp, places(), lambda chosen: removed.append([place.key for place in chosen]) or [])
    window.rows[0].click()
    monkeypatch.setattr(popups, "confirm", lambda *question: asked.append(question[1:]) and False)
    window.delete_button.click()
    assert removed == [] and asked[0][0] == "Delete the checked garbage?" and asked[0][2] == "Delete"
    assert "Recycle Bin: 3.0 MB" in asked[0][1] and "Crash dumps" not in asked[0][1]
    monkeypatch.setattr(popups, "confirm", lambda *question: True)
    window.delete_button.click()
    assert not window.refresh_button.isEnabled() and not window.rows[1].isEnabled()
    wait(qapp, window)
    assert removed == [["recycle"]] and window.said == "Deleted."
    wait(qapp, window)
    assert all(row.isEnabled() for row in window.rows)      # looked for anew
    window.close()


def test_what_stayed_is_said(qapp, monkeypatch):
    window = opened(qapp, places(), lambda chosen: ["Crash dumps: a.dmp (in use) not deleted."])
    monkeypatch.setattr(popups, "confirm", lambda *question: True)
    window.delete_button.click()
    wait(qapp, window)
    assert window.said == "Not everything was deleted. Crash dumps: a.dmp (in use) not deleted."
    window.close()


def test_a_job_that_fails_leaves_the_window_usable(qapp, monkeypatch):
    def broken(_chosen):
        raise OSError("the disk is gone")
    monkeypatch.setattr("sys.excepthook", lambda *_error: None)
    window = opened(qapp, places(), broken)
    monkeypatch.setattr(popups, "confirm", lambda *question: True)
    window.delete_button.click()
    wait(qapp, window)
    assert "the disk is gone" in window.said and window.refresh_button.isEnabled() and window.delete_button.isEnabled()
    window.close()


def test_where_hides_the_user_folder():
    place = Garbage("temp", "Temporary files", Path(os.environ["LOCALAPPDATA"]) / "Temp", "why")
    assert where_text(place) == str(Path("%LOCALAPPDATA%") / "Temp")
