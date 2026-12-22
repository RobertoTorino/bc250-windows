# SPDX-License-Identifier: GPL-3.0-or-later
"""The Transfers page: what waits, what failed and what is done, one list at a time."""

from __future__ import annotations

import os
import posixpath

from PyQt6.QtWidgets import QTableWidgetItem, QWidget

from bc250_core.full.pages import Table
from bc250_core.platform import private
from bc250_core.text import plain_tooltip
from bc250_core.theme import STATE_COLORS
from bc250_core.widgets import accent

from .common import lay_out, make_button, show_button
from .formatting import format_size
from .settings import current_settings
from .transfer_queue import DONE, FAILED, QUEUED, RUNNING, TransferJob, TransferQueue

WORDS = {QUEUED: "Waiting", FAILED: "Failed", DONE: "Done"}


class TransferPage(QWidget):
    def __init__(self, queue: TransferQueue) -> None:
        super().__init__()
        self.queue, self.open_list, self.speed = queue, QUEUED, ""
        self.buttons = {state: make_button(word, "", lambda state=state: self.show_list(state))
                        for state, word in WORDS.items()}
        self.table = Table(("File", "Way", "Size", "State"), wide=0)
        self.table.setMinimumHeight(1)
        lay_out(self, list(self.buttons.values()), rest=self.table)
        queue.changed.connect(self.refresh)
        queue.speed_changed.connect(self._speed)
        self.refresh()

    def show_list(self, state: str) -> None:
        self.open_list = state
        self.refresh()

    def showEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().showEvent(event)
        self.refresh()

    def _speed(self, text: str) -> None:
        """Every second while a transfer runs. Nothing is drawn while the page is not looked at."""
        self.speed = text.lstrip("↑↓ ") if text != "Idle" else ""
        if self.isVisible():
            self.refresh()

    def jobs(self, state: str) -> list[TransferJob]:
        return (self.queue.jobs_in(RUNNING) if state == QUEUED else []) + self.queue.jobs_in(state)

    def state_of(self, job: TransferJob) -> str:
        if job.state == RUNNING:
            share = f"{min(100, job.sent * 100 // job.size)} %" if job.size > 0 else ""
            return ", ".join(part for part in (share, self.speed) if part) or "Starts"
        return {QUEUED: "Waits", DONE: "Done"}.get(job.state, private(job.error))

    def refresh(self) -> None:
        for state, button in self.buttons.items():
            count = len(self.jobs(state))
            color = accent() if state == self.open_list else STATE_COLORS["warn"] if state == FAILED and count else None
            caption = "1 file or folder" if count == 1 else f"{count} files and folders"
            if state == DONE and current_settings().queue_autoclear:
                caption = "Taken off the list"
            show_button(button, WORDS[state], caption, color)
        jobs, settings = self.jobs(self.open_list), current_settings()
        self.table.setRowCount(len(jobs))
        for y, job in enumerate(jobs):
            name = (os.path if job.direction == "upload" else posixpath).basename(job.source)
            size = "Folder" if job.is_dir else format_size(job.size, settings) if job.size else ""
            cells = (name, "Upload" if job.direction == "upload" else "Download", size, self.state_of(job))
            for x, text in enumerate(cells):
                item = self.table.item(y, x)
                if item is None:
                    item = QTableWidgetItem()
                    self.table.setItem(y, x, item)
                if item.text() != text:
                    item.setText(text)
                if item.toolTip() != (tip := plain_tooltip(private(job.label))):
                    item.setToolTip(tip)
