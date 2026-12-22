# SPDX-License-Identifier: GPL-3.0-or-later
"""Clean up logs, from the window's menu, as Bazzite's: the reports older than N days, whose results stay in the
test history, or every report and the history for a fresh start. The main window empties the history
(History.clear) or marks the runs whose report went (History.mark_logs_removed) with the Outcome.

Only files with a run's time in their name are removed: the window's reports (<YYYYmmdd-HHMMSS>_<scope>.log), the
engine's own (bc250-test-results-<date>-<time>.log) and the files a test writes beside them (bc250-stress-...csv,
bc250-bench-...json, bc250-speedtest-...json). The benchmark's baseline and the benchmark and speed test history
CSVs have no time in their name, so they are never touched. The engine's copies on the Desktop, in bc250-board-test,
are cleaned up with them.

Nothing goes before the user saw it (workspace rule 53): the files are rows on core's keep page, a row for each
day and folder with its size, all marked Delete at first."""

from __future__ import annotations

import ctypes
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from PyQt6.QtWidgets import (
    QButtonGroup, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QRadioButton, QSpinBox, QVBoxLayout, QWidget,
)

from bc250_core import keep
from bc250_core.keep_dialog import KeepDialog
from bc250_core.text import window_title
from bc250_core.widgets import hint_label

from . import dialogs
from .runner import reports_dir

DESKTOP_NAME = "bc250-board-test"           # the engine's copies, in this folder on the Desktop
FOLDERID_DESKTOP = "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}"
KEPT = ("bench-baseline.json", "bc250-bench-history.csv", "bc250-speedtest-history.csv")
_SCRIPT_FILE = re.compile(r"^bc250-[a-z0-9-]+-(\d{8}-\d{6})\.(?:log|csv|json)$")
_GUI_FILE = re.compile(r"^(\d{8}-\d{6})_.+\.log$")
DEFAULT_DAYS = 30
TITLE = "Clean up logs"


def _known_folder(guid: str) -> Path | None:
    """A folder Windows knows by its ID, where the user or a policy may have moved it (OneDrive's Desktop)."""
    class GUID(ctypes.Structure):
        _fields_ = [("data1", ctypes.c_ulong), ("data2", ctypes.c_ushort), ("data3", ctypes.c_ushort),
                    ("data4", ctypes.c_ubyte * 8)]
    folder_id = GUID()
    found = ctypes.c_wchar_p()
    try:
        ole32 = ctypes.windll.ole32  # type: ignore[attr-defined]  # Windows only
        if ole32.CLSIDFromString(guid, ctypes.byref(folder_id)) != 0:
            return None
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(folder_id), 0, None, ctypes.byref(found)) != 0:
            return None
        return Path(found.value) if found.value else None
    except (AttributeError, OSError):
        return None
    finally:
        if found:
            ctypes.windll.ole32.CoTaskMemFree(found)


def desktop_dir() -> Path:
    """bc250-board-test on the Desktop, where the engine copies a run's files: the folder Windows names Desktop, as
    the engine asks for it ([Environment]::GetFolderPath('Desktop'))."""
    return (_known_folder(FOLDERID_DESKTOP) or Path.home() / "Desktop") / DESKTOP_NAME


def stamp(name: str) -> datetime | None:
    """The run's time in a file's name; None for a file that has none (the baseline, the history CSVs)."""
    for pattern in (_GUI_FILE, _SCRIPT_FILE):
        if m := pattern.match(name):
            try:
                return datetime.strptime(m.group(1), "%Y%m%d-%H%M%S")
            except ValueError:
                return None
    return None


def collect(older_than_days: int | None, folders: Sequence[Path], now: datetime | None = None) -> list[Path]:
    """The files to remove from *folders*, oldest first; None = all of them."""
    cutoff = (now or datetime.now()) - timedelta(days=older_than_days) if older_than_days is not None else None
    found: list[tuple[datetime, Path]] = []
    for folder in folders:
        try:
            entries = list(folder.iterdir())
        except OSError:
            continue
        for path in entries:
            when = stamp(path.name)
            if when is None or path.name in KEPT or not path.is_file() or (cutoff and when >= cutoff):
                continue
            found.append((when, path))
    return [path for _when, path in sorted(found)]


def items(paths: Sequence[Path], desktop: Path | None = None) -> list[keep.Item]:
    """The keep page's rows: one for each day and folder, all marked Delete."""
    groups: dict[tuple[str, Path], list[Path]] = {}
    for path in paths:
        when = stamp(path.name)
        day = when.strftime("%Y-%m-%d") if when else ""
        groups.setdefault((day, path.parent), []).append(path)
    rows = []
    for (day, folder), files in groups.items():
        where = "on the Desktop" if desktop is not None and folder == desktop else "in the app's folder"
        count = f"{len(files)} files" if len(files) != 1 else "1 file"
        rows.append(keep.Item(f"{folder}|{day}", f"{day}: {count} {where}", tuple(files)))
    return rows


@dataclass
class Outcome:
    removed: list[Path] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    size: int = 0                                           # bytes freed
    remove_all: bool = False

    def message(self) -> str:
        """A line for the window."""
        text = f"Removed {len(self.removed)} files, {keep.human(self.size)}."
        if self.failed:
            text += f" {len(self.failed)} could not be removed."
        return text


class CleanupDialog(QDialog):
    """Which logs go: those older than N days, or all of them. It says how many files each choice takes before
    anything happens; core's keep page then shows them."""

    def __init__(self, folders: Sequence[Path], parent: QWidget | None = None):
        super().__init__(parent)
        self.folders = list(folders)
        self.setWindowTitle(window_title(TITLE))
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Which logs do you want to remove?"))

        self.old = QRadioButton("Remove logs older than")
        self.days = QSpinBox()
        self.days.setRange(1, 3650)
        self.days.setValue(DEFAULT_DAYS)
        self.days.setSuffix(" days")
        row = QHBoxLayout()
        row.addWidget(self.old)
        row.addWidget(self.days)
        row.addStretch(1)
        layout.addLayout(row)
        self.all = QRadioButton("Remove all logs and the test history (start fresh)")
        layout.addWidget(self.all)
        group = QButtonGroup(self)
        group.addButton(self.old)
        group.addButton(self.all)
        self.old.setChecked(True)

        self.details = QLabel()
        layout.addWidget(self.details)
        layout.addWidget(hint_label("The benchmark's baseline and the history CSVs always stay. Removing old logs "
                                    "keeps their results in the test history."))

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.next = self.buttons.addButton("Next", QDialogButtonBox.ButtonRole.AcceptRole)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        for button in (self.old, self.all):
            button.toggled.connect(self._refresh)
        self.days.valueChanged.connect(self._refresh)
        self.files: list[Path] = []
        self._refresh()

    @property
    def remove_all(self) -> bool:
        return self.all.isChecked()

    def _refresh(self) -> None:
        self.days.setEnabled(self.old.isChecked())
        self.files = collect(None if self.remove_all else self.days.value(), self.folders)
        size = sum(keep.size_of(p) for p in self.files)
        count = f"{len(self.files)} files" if len(self.files) != 1 else "1 file"
        text = f"{count}, {keep.human(size)}." if self.files else "Nothing to remove."
        if self.remove_all:
            text += " The test history is emptied as well."
        self.details.setText(text)
        self.next.setEnabled(bool(self.files) or self.remove_all)


def delete(rows: Sequence[keep.Item], remove_all: bool = False) -> Outcome:
    """The rows still marked Delete removed; a file that is gone already counts as removed."""
    outcome = Outcome(remove_all=remove_all)
    for item in keep.chosen(rows):
        failed = keep.delete(item.paths)
        outcome.failed += failed
        gone = [p for p in item.paths if not p.exists()]
        outcome.removed += gone
        if not failed:
            outcome.size += max(item.size, 0)
    return outcome


def clean_up(parent: QWidget | None = None, reports: Path | None = None, desktop: Path | None = None) -> Outcome | None:
    """The whole cleanup: the choice, the keep page, then the files removed. None when the user canceled either."""
    reports = reports or reports_dir()
    desktop = desktop or desktop_dir()
    choice = CleanupDialog([reports, desktop], parent)
    if dialogs.show(choice, large=False) != QDialog.DialogCode.Accepted:
        return None
    rows = items(choice.files, desktop)
    if rows:
        page = KeepDialog(window_title(TITLE), rows, parent)
        if dialogs.show(page) != QDialog.DialogCode.Accepted:
            return None
    elif not choice.remove_all:
        return None
    return delete(rows, choice.remove_all)

