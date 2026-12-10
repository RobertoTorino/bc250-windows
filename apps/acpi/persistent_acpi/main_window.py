# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, a card (core's card.py): the name, the state's symbol with the other symbols at the right end, the boxes (the fix at this start, the
boot entry, the frequency steps) and the actions as pills (Test, Keep, Remove, Status), then what the script
printed.

The actions are install.ps1's (engine.py): test uses the fix for the next start only, persist keeps it for every
start, remove undoes both. Each asks first and runs through Windows' administrator prompt. Without a prompt the
window shows one thing: whether Windows loaded the fix's tables at this start."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCursor
from PyQt6.QtWidgets import QApplication, QMessageBox

from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.card import CardWindow
from bc250_core.symbols import StateInfo, chip
from bc250_core.theme import GREEN, GREY, ORANGE, STATE_COLORS
from bc250_core.widgets import ActionPill, MetricBox, Terminal, hint_label

from . import APP_NAME, __version__
from . import engine

WIKI_URL = f"{SUITE_MANUAL_URL}apps/acpi/"
ABOUT = ("Gives the BC-250's CPU its frequency steps and idle states on Windows. A small program, bc250acpi.efi, "
         "runs before Windows starts. It builds the ACPI tables in memory. Nothing is written to the BIOS.<br><br>"
         f'<a href="{WIKI_URL}">More in the wiki</a>.<br><br>License: GPL-3.0-or-later.')
ADMIN = "Windows will ask for an administrator's approval."
NO_BOARD = "No BC-250 GPU (PCI 1002:13FE) was found. This fix is only meant for the AMD BC-250."

_QUESTIONS = {
    "test": ("Use the ACPI fix for the next start?\n\n"
             "This copies bc250acpi.efi to the EFI partition as a test file.\n"
             "It adds a boot entry that is used for the next start only.\n"
             "The boot order stays as it is.\n"
             "If the board hangs, switch it off and on.\n"
             "Windows should then start the normal way.\n"
             "If it doesn't, choose Windows Boot Manager in the BIOS boot menu.\n\n" + ADMIN),
    "persist": ("Keep the ACPI fix for every start?\n\n"
                "This copies bc250acpi.efi to the EFI partition.\n"
                "It puts its boot entry first in the boot order.\n"
                "It removes the test entry and the test file.\n"
                "It turns on Windows' boot option highestmode when it is off.\n"
                "Remove undoes it.\n\n" + ADMIN),
    "remove": ("Remove the ACPI fix?\n\n"
               "This deletes both boot entries and the fix's files in \\EFI\\bc250 on the EFI partition.\n"
               "Those files include the switch of the core unlock.\n"
               "Files of other programs in that folder stay.\n"
               "It turns highestmode off again when Keep turned it on.\n"
               "After the next restart the board uses the BIOS's own tables again.\n\n" + ADMIN),
}
_DONE = {
    "test": "The next start goes through the test entry, once. Restart the board, then choose Keep.",
    "persist": "The fix is kept. Every start now goes through it.",
    "remove": "The fix is removed. Restart to return to the BIOS's own tables.",
}
_WORKING = {"status": "Reading…", "test": "Setting up the test…", "persist": "Keeping…", "remove": "Removing…"}


class MainWindow(CardWindow):
    def __init__(self, runner: engine.EngineRunner | None = None, tables=engine.fix_tables,
                 on_board=engine.has_bc250_gpu) -> None:
        super().__init__(APP_NAME, __version__, ABOUT, state=StateInfo("ACPI fix", chip, GREEN, ORANGE))
        self.tables = tables                    # the fix's tables Windows loaded at this start
        self.on_board = on_board                # whether Windows lists the BC-250's GPU
        self.status: engine.Status | None = None    # None until Status was read
        self.runner = runner or engine.EngineRunner(self)
        self.runner.finished.connect(self._on_finished)
        self.runner.declined.connect(self._on_declined)
        self.runner.failed.connect(self._on_failed)

        self.fix_box = MetricBox("ACPI fix")
        self.entry_box = MetricBox("Boot entry")
        self.steps_box = MetricBox("Frequency steps")
        self.test_pill = ActionPill("Test", "Next start only", "Use the fix for the next start only.")
        self.keep_pill = ActionPill("Keep", "Every start", "")
        self.remove_pill = ActionPill("Remove", "Undo", "")
        self.status_pill = ActionPill("Status", "Boot entries", "Read the boot entries, the files on the EFI "
                                      "partition and this start's status. It changes nothing.")
        self.test_pill.clicked.connect(lambda: self.ask("test"))
        self.keep_pill.clicked.connect(lambda: self.ask("persist"))
        self.remove_pill.clicked.connect(lambda: self.ask("remove"))
        self.status_pill.clicked.connect(lambda: self.run("status"))
        self.pills = (self.test_pill, self.keep_pill, self.remove_pill, self.status_pill)
        self.set_rows([self.fix_box, self.entry_box, self.steps_box], list(self.pills))

        self.page.addWidget(hint_label("Test first, restart, then Keep. Every action asks for an administrator."))
        self.output = Terminal()
        self.output.setPlaceholderText("What an action printed appears here.")
        self.page.addWidget(self.output, 1)

        self.refresh()

    # --- What the window shows --------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Reads what needs no administrator: the fix's tables at this start. The boxes and pills follow it and
        the last status read. The refresh symbol calls it."""
        tables = self.tables()
        if tables:
            self.state.set_status("Active", "ok", "Windows loaded the fix's tables at this start.")
            self.fix_box.set_value("Active", "Windows loaded the fix's tables at this start:\n" + "\n".join(tables))
            self.fix_box.set_colour(STATE_COLORS["ok"])
        else:
            self.state.set_status("Not active", "neutral", "Windows loaded the BIOS's own tables at this start.")
            self.fix_box.set_value("Not active", "Windows loaded the BIOS's own tables at this start.")
            self.fix_box.set_colour(GREY)
        self._show_status()

    def _show_status(self) -> None:
        status = self.status
        if status is None:
            self.entry_box.set_value("—", "Not read yet. Status reads it.")
            self.entry_box.set_colour(GREY)
            self.steps_box.set_value("—", "Not read yet. Status reads it.")
        else:
            if status.kept:
                self.entry_box.set_value("Kept", "The fix is the first boot entry. Every start goes through it.")
                self.entry_box.set_colour(STATE_COLORS["ok"])
            elif status.test_set:
                self.entry_box.set_value("Test", "The test file is on the EFI partition. Keep makes it stay.")
                self.entry_box.set_colour(STATE_COLORS["warn"])
            elif status.installed:
                self.entry_box.set_value("Incomplete", "Parts of the fix are on the board. Test again, or Remove.")
                self.entry_box.set_colour(STATE_COLORS["warn"])
            else:
                self.entry_box.set_value("None", "The fix is not on the board.")
                self.entry_box.set_colour(GREY)
            if status.steps:
                self.steps_box.set_value(status.steps, status.line)
            else:
                self.steps_box.set_value("—", "This start did not go through bc250acpi.efi.")
        self._set_pills()
        # A longer value widens every place: the card stays as wide as a full row of them.
        self.resize(self.card_width(self.fix_box.minimumWidth()), self.height())

    def _set_pills(self) -> None:
        """What is applied already cannot be applied again, and Keep needs a start through the test entry."""
        busy, status = self.runner.busy, self.status
        self.test_pill.setEnabled(not busy)
        self.status_pill.setEnabled(not busy)
        can_keep = status is not None and status.through_test
        self.keep_pill.setEnabled(not busy and can_keep)
        self.keep_pill.set_value("Keep", "Keep the fix for every start." if can_keep else
                                 "Read the status first." if status is None else
                                 "This start did not go through the test entry. Test and restart first.")
        can_remove = status is None or status.installed
        self.remove_pill.setEnabled(not busy and can_remove)
        self.remove_pill.set_value("Remove", "Delete the boot entries and the fix's files."
                                   if can_remove else "The fix is not on the board.")

    def _set_busy(self, action: str) -> None:
        if action:
            QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
            self.state.set_status(_WORKING[action], "info")
        else:
            QApplication.restoreOverrideCursor()
        self._set_pills()

    # --- Actions ----------------------------------------------------------------------------------------------

    def ask(self, action: str) -> None:
        """The question before an action that changes the board, then the action."""
        if self.runner.busy:
            return
        if action == "test" and not self.on_board():
            answer = QMessageBox.warning(self, APP_NAME, NO_BOARD + "\n\nContinue anyway?",
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                         QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        if QMessageBox.question(self, APP_NAME, _QUESTIONS[action]) != QMessageBox.StandardButton.Yes:
            return
        self.run(action)

    def run(self, action: str) -> None:
        if self.runner.busy:
            return
        self.runner.start(action)
        self._set_busy(action)

    def _on_finished(self, action: str, code: int, text: str) -> None:
        self.output.setPlainText(text.rstrip() or f"The action printed nothing (exit code {code}).")
        read = engine.parse_status(text) if action == "status" and code == 0 else None
        if read is not None:
            self.status = read
        elif action != "status":
            self.status = None                  # the board changed: what was read is out of date
        self._set_busy("")
        self.refresh()
        if action == "status":
            if read is None:
                QMessageBox.warning(self, APP_NAME, f"The status was not read (exit code {code}). See the output.")
        elif code == 0:
            QMessageBox.information(self, APP_NAME, _DONE[action])
        else:
            QMessageBox.warning(self, APP_NAME, f"Nothing was done, or not all of it (exit code {code}). "
                                                "See the output.")

    def _on_declined(self, action: str) -> None:
        self.output.setPlainText("Windows' prompt was declined. Nothing changed.")
        self._set_busy("")
        self.refresh()

    def _on_failed(self, action: str, why: str) -> None:
        self.output.setPlainText(why)
        self._set_busy("")
        self.refresh()
