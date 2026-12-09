# SPDX-License-Identifier: GPL-3.0-or-later
"""Clean up logs, as Bazzite's: only files with a run's time in their name go, never the baseline or the history
CSVs. Nothing goes before core's keep page showed it, a row for each day and folder, all marked Delete."""

from __future__ import annotations

from datetime import datetime

import pytest

from board_test import cleanup
from board_test.cleanup import CleanupDialog, clean_up, collect, items, stamp

NOW = datetime(2026, 12, 9, 18, 0, 0)
OLD = ("20261001-120000_all.log", "bc250-test-results-20261001-120000.log", "bc250-stress-20261001-120100.csv",
       "bc250-bench-20261001-120500.json", "bc250-speedtest-20261002-090000.json")
NEW = ("20261209-161800_all.log", "20261209-170000_test-44.log", "bc250-disk-20261209-170100.csv")
KEPT = ("bench-baseline.json", "bc250-bench-history.csv", "bc250-speedtest-history.csv", "notes.txt",
        "20261209-161800_all.log.part")


@pytest.fixture
def folders(tmp_path):
    reports, desktop = tmp_path / "reports", tmp_path / "Desktop" / cleanup.DESKTOP_NAME
    for folder, names in ((reports, OLD + NEW + KEPT), (desktop, ("bc250-test-results-20261001-120000.log",
                                                                  "bc250-bench-history.csv"))):
        folder.mkdir(parents=True)
        for name in names:
            (folder / name).write_text("x" * 10, encoding="utf-8")
    return reports, desktop


def test_only_files_with_a_runs_time_have_a_stamp():
    assert stamp("20261209-161800_all.log") == datetime(2026, 12, 9, 16, 18, 0)
    assert stamp("bc250-test-results-20261001-120000.log") == datetime(2026, 10, 1, 12, 0, 0)
    assert stamp("bc250-gpuload-20261001-120000.log") == datetime(2026, 10, 1, 12, 0, 0)
    for name in KEPT:
        assert stamp(name) is None, name


def test_old_files_or_all_of_them_are_collected(folders):
    reports, desktop = folders
    old = collect(30, [reports, desktop], NOW)
    assert sorted(p.name for p in old) == sorted(OLD + ("bc250-test-results-20261001-120000.log",))
    every = collect(None, [reports, desktop], NOW)
    assert {p.name for p in every} == set(OLD + NEW)
    assert len(every) == len(OLD) + len(NEW) + 1
    assert collect(None, [reports / "missing"], NOW) == []


def test_a_row_for_each_day_and_folder(folders):
    reports, desktop = folders
    rows = items(collect(30, [reports, desktop], NOW), desktop)
    assert sorted(row.label for row in rows) == ["2026-10-01: 1 file on the Desktop",
                                                 "2026-10-01: 4 files in the app's folder",
                                                 "2026-10-02: 1 file in the app's folder"]
    assert all(row.delete for row in rows)


def test_the_choice_counts_what_goes(qapp, folders):
    reports, desktop = folders
    dialog = CleanupDialog([reports, desktop])
    assert dialog.old.isChecked() and dialog.days.value() == cleanup.DEFAULT_DAYS
    dialog.all.setChecked(True)
    assert len(dialog.files) == len(OLD) + len(NEW) + 1 and dialog.next.isEnabled()
    assert not dialog.days.isEnabled()
    empty = CleanupDialog([reports / "missing"])
    assert empty.details.text() == "Nothing to remove." and not empty.next.isEnabled()
    empty.all.setChecked(True)                            # no file, but the history can still be emptied
    assert empty.next.isEnabled() and "history is emptied" in empty.details.text()


def test_what_is_kept_stays(qapp, folders, monkeypatch):
    """All, then one row turned to Keep on the keep page: the rest goes, the baseline and the history stay."""
    reports, desktop = folders

    def choose(self):
        self.all.setChecked(True)
        return CleanupDialog.DialogCode.Accepted

    def keep_one(self):
        self.boxes[-1].setChecked(False)               # the newest day in the app's folder is kept
        return self.DialogCode.Accepted
    monkeypatch.setattr(CleanupDialog, "exec", choose)
    monkeypatch.setattr(cleanup.KeepDialog, "exec", keep_one)
    outcome = clean_up(reports=reports, desktop=desktop)
    assert outcome is not None and outcome.remove_all and not outcome.failed
    left = {p.name for p in reports.iterdir()}
    assert left == set(NEW) | set(KEPT)
    assert {p.name for p in desktop.iterdir()} == {"bc250-bench-history.csv"}
    assert outcome.message() == f"Removed {len(OLD) + 1} files, {(len(OLD) + 1) * 10} B."


def test_canceling_removes_nothing(qapp, folders, monkeypatch):
    reports, desktop = folders
    monkeypatch.setattr(CleanupDialog, "exec", lambda self: CleanupDialog.DialogCode.Rejected)
    assert clean_up(reports=reports, desktop=desktop) is None
    monkeypatch.setattr(CleanupDialog, "exec", lambda self: CleanupDialog.DialogCode.Accepted)
    monkeypatch.setattr(cleanup.KeepDialog, "exec", lambda self: self.DialogCode.Rejected)
    assert clean_up(reports=reports, desktop=desktop) is None
    assert len(list(reports.iterdir())) == len(OLD + NEW + KEPT)


def test_all_without_files_still_empties_the_history(qapp, tmp_path, monkeypatch):
    def choose(self):
        self.all.setChecked(True)
        return CleanupDialog.DialogCode.Accepted
    monkeypatch.setattr(CleanupDialog, "exec", choose)
    monkeypatch.setattr(cleanup.KeepDialog, "exec", lambda self: pytest.fail("no rows to show"))
    outcome = clean_up(reports=tmp_path / "none", desktop=tmp_path / "none")
    assert outcome is not None and outcome.remove_all and outcome.removed == []


def test_the_desktop_folder_is_windows_own():
    assert cleanup.desktop_dir().name == cleanup.DESKTOP_NAME
