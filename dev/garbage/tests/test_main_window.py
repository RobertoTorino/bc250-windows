# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the places with their sizes, and Delete through the keep page only."""

from __future__ import annotations

import os
from pathlib import Path

from nexus_garbage_remover import garbage
from nexus_garbage_remover.main_window import EVERY_DRIVE, MainWindow, where_text


def wait(qapp, window: MainWindow) -> None:
    while window.worker.running:
        qapp.processEvents()
    qapp.processEvents()


def found() -> list[garbage.Garbage]:
    local = Path(os.environ["LOCALAPPDATA"])
    return [garbage.Garbage("dumps", "Crash dumps", local / "CrashDumps", "why", (local / "CrashDumps" / "a.dmp",),
                            size=2 << 30, files=3),
            garbage.Garbage("recycle", "Recycle Bin", None, "why", size=5 << 20, files=2)]


def test_the_window_lists_the_places(qapp):
    window = MainWindow(finder=found, remover=lambda chosen: [], asker=lambda *_args: False)
    wait(qapp, window)
    assert window.table.rowCount() == 2
    assert window.table.item(0, 1).text() == r"%LOCALAPPDATA%\CrashDumps"     # no user name on screen
    assert window.table.item(1, 1).text() == EVERY_DRIVE
    assert window.total_box.value.text() == "2.0 GB" and window.state.text() == "2.0 GB found"
    assert window.delete_pill.isEnabled()
    window.close()


def test_nothing_goes_without_the_keep_page(qapp):
    removed = []
    window = MainWindow(finder=found, remover=lambda chosen: removed.append(chosen) or [],
                        asker=lambda *_args: False)
    wait(qapp, window)
    window.delete_pill.click()
    wait(qapp, window)
    assert removed == [] and window.line.text() == "Nothing was deleted."
    window.close()


def test_only_the_rows_left_marked_delete_go(qapp):
    removed = []

    def asker(_title, rows, _parent):
        assert all(row.delete for row in rows)                  # every row marked Delete at first
        rows[1].delete = False                                  # the user keeps the Recycle Bin
        return True
    window = MainWindow(finder=found, remover=lambda chosen: removed.append([p.key for p in chosen]) or [],
                        asker=asker)
    wait(qapp, window)
    window.delete_pill.click()
    wait(qapp, window)
    assert removed == [["dumps"]] and window.line.text() == "Deleted."
    window.close()


def test_a_problem_shows_in_red(qapp):
    window = MainWindow(finder=found, remover=lambda chosen: ["Crash dumps: a.dmp (in use) not deleted."],
                        asker=lambda *_args: True)
    wait(qapp, window)
    window.delete_pill.click()
    wait(qapp, window)
    assert "Some places were not emptied" in window.line.text() and "color:" in window.line.styleSheet()
    window.close()


def test_a_clean_machine(qapp):
    window = MainWindow(finder=lambda: [], asker=lambda *_args: True)
    wait(qapp, window)
    assert window.state.text() == "Clean" and not window.delete_pill.isEnabled()
    window.close()


def test_where_hides_the_user_folder():
    place = garbage.Garbage("temp", "Temporary files", Path(os.environ["LOCALAPPDATA"]) / "Temp", "why")
    assert where_text(place) == r"%LOCALAPPDATA%\Temp"
