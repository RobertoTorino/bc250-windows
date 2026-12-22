# SPDX-License-Identifier: GPL-3.0-or-later
"""The two lists of files: this PC's, whose rows can be dragged away, and the server's, on which files can be
dropped."""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from PyQt6.QtCore import QItemSelectionModel, QMimeData, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QDragEnterEvent, QDragMoveEvent, QDropEvent
from PyQt6.QtWidgets import QAbstractItemView, QTableWidgetItem

from bc250_core.full.pages import Table
from bc250_core.theme import muted
from bc250_core.widgets import current_theme

from .formatting import format_datetime, format_size
from .settings import current_settings

UP = ".."


@dataclass(frozen=True)
class Entry:
    name: str
    path: str
    is_dir: bool
    size: int | None = None
    changed: float | None = None


# What a column sorts by; folders stay before files
KEYS = (lambda entry: entry.name.casefold(), lambda entry: os.path.splitext(entry.name)[1].casefold(),
        lambda entry: entry.size or 0, lambda entry: entry.changed or 0)


class FileTable(Table):
    """A click on a column's name sorts by it, a second click the other way round. The parent folder stays on top."""

    used = pyqtSignal()                 # it got the focus

    def __init__(self) -> None:
        super().__init__(("Name", "Type", "Size", "Changed"), wide=0, several=True)
        self.setMinimumHeight(1)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.entries: list[Entry] = []
        self.folder, self.sorted_by, self.down = "", 0, False
        self.horizontalHeader().setSectionsClickable(True)
        self.horizontalHeader().sectionClicked.connect(self.sort_by)

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().focusInEvent(event)
        self.used.emit()

    def sort_by(self, column: int) -> None:
        self.down = not self.down if column == self.sorted_by else False
        self.sorted_by = column
        self.show_entries(self.folder, self.entries)

    def show_entries(self, folder: str, entries: Sequence[Entry]) -> None:
        """The rows of *folder*. What was chosen stays chosen while it is the same folder."""
        same = folder == self.folder
        chosen = {entry.path for entry in self.selected()} if same else set()
        current = self.entry(self.currentRow()) if same else None
        self.folder = folder
        self.entries = sorted(entries, key=KEYS[0])
        if self.sorted_by or self.down:
            self.entries.sort(key=KEYS[self.sorted_by], reverse=self.down)
        self.entries.sort(key=lambda entry: (entry.name != UP, not entry.is_dir))
        settings, dim = current_settings(), QColor(muted(current_theme()))
        self.blockSignals(True)
        self.setRowCount(len(self.entries))
        for y, entry in enumerate(self.entries):
            size = "" if entry.is_dir or entry.size is None else format_size(entry.size, settings)
            changed = "" if entry.changed is None else format_datetime(entry.changed, settings)
            for x, text in enumerate((entry.name, "Folder" if entry.is_dir else "File", size, changed)):
                item = QTableWidgetItem(text)
                if x == 1 and entry.is_dir:
                    item.setForeground(dim)
                self.setItem(y, x, item)
        self.clearSelection()
        flags = QItemSelectionModel.SelectionFlag
        paths = [entry.path for entry in self.entries]
        if self.entries:
            row = paths.index(current.path) if current is not None and current.path in paths else 0
            self.selectionModel().setCurrentIndex(self.model().index(row, 0), flags.NoUpdate)
        for y, path in enumerate(paths):
            if path in chosen:
                self.selectionModel().select(self.model().index(y, 0), flags.Select | flags.Rows)
        self.blockSignals(False)
        self.itemSelectionChanged.emit()

    def clear_entries(self) -> None:
        self.show_entries("", [])

    def entry(self, row: int) -> Entry | None:
        return self.entries[row] if 0 <= row < len(self.entries) else None

    def selected(self) -> list[Entry]:
        """The chosen rows in the list's order, without the parent folder."""
        found = (self.entry(row) for row in sorted(index.row() for index in self.selectionModel().selectedRows()))
        return [entry for entry in found if entry is not None and entry.name != UP]


class LocalFileTable(FileTable):
    """The local list: dragged rows carry their paths as file URLs, for the remote list or a file manager."""

    def __init__(self) -> None:
        super().__init__()
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)

    def mimeData(self, items: Any) -> QMimeData:  # noqa: N802 (Qt override)
        data = QMimeData()
        entries = [self.entry(item.row()) for item in items if item.column() == 0]
        data.setUrls([QUrl.fromLocalFile(entry.path) for entry in entries if entry is not None and entry.name != UP])
        return data

    def startDrag(self, _actions: Any) -> None:  # noqa: N802 (Qt override)
        # Copy only: a move would let a file manager take the files and the view drop their rows.
        super().startDrag(Qt.DropAction.CopyAction)


class RemoteFileTable(FileTable):
    """The remote list: local files and folders dropped on it, from the local list or a file manager, are
    offered to files_dropped while it is connected."""

    files_dropped = pyqtSignal(list)

    def __init__(self) -> None:
        super().__init__()
        self.accept_files = False
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)

    def _local_paths(self, event: QDragEnterEvent | QDragMoveEvent | QDropEvent) -> list[str]:
        if not self.accept_files or not event.mimeData().hasUrls():
            return []
        return [os.path.normpath(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile()]

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802 (Qt override)
        # Always a copy: a file manager that is told "moved" deletes its files.
        if self._local_paths(event):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:  # noqa: N802 (Qt override)
        self.dragEnterEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802 (Qt override)
        paths = self._local_paths(event)
        if not paths:
            event.ignore()
            return
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()
        self.files_dropped.emit(paths)
