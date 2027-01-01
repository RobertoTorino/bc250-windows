# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template (full/pages.py) with two pages. ACPI fix has the boxes (the fix at this start,
the boot entry, the frequency steps, the idle states), the actions (Test, Keep, Remove, Status) and what the script
printed. Start log has the last 16 starts.

The actions are install.ps1's (engine.py): test uses the fix for the next start only, persist keeps it for every
start, remove undoes both. Each asks first and runs through Windows' administrator prompt. Without a prompt the
window shows one thing: whether Windows loaded the fix's tables at this start."""

from __future__ import annotations

import logging
from collections.abc import Callable

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCursor
from PyQt6.QtWidgets import QApplication, QTableWidgetItem

from bc250_core import applog
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, Output, Page, PagedWindow, Table, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.theme import STATE_COLORS
from bc250_core.widgets import about

from . import APP_NAME, INFO, __version__
from . import engine

WIKI_URL = f"{SUITE_MANUAL_URL}apps/bootloader/"
ABOUT = ("Gives the BC-250's CPU its frequency steps and idle states on Windows. A small program, bc250acpi.efi, "
         "runs before Windows starts. It builds the CPU's ACPI tables in memory. Nothing is written to the BIOS.<br><br>"
         f'<a href="{WIKI_URL}">More in the wiki</a>.<br><br>License: GPL-3.0-or-later.')
OK, WARN = STATE_COLORS["ok"], STATE_COLORS["warn"]
ADMIN = "Windows will ask for an administrator's approval."
NO_BOARD = "Windows lists no BC-250 GPU (PCI 1002:13FE).\nThis fix is only meant for the AMD BC-250."
MODDED = ("The BIOS version '{}' looks modded.\nDo not use this fix with a BIOS that brings its own ACPI fixes.\n"
          "Tables that are there twice fail to load.")
FIX, LOG = 0, 1                                 # the pages

# action: the question, what will happen, the button's word
QUESTIONS = {
    "test": ("Use the ACPI fix for the next start?",
             "It copies bc250acpi.efi to the EFI partition as a test file.\n"
             "It adds a boot entry that is used for the next start only.\n"
             "The boot order stays as it is.\n"
             "If the board hangs, switch it off and on.\n"
             "Windows should then start the normal way.\n"
             "If it doesn't, choose Windows Boot Manager in the BIOS boot menu.\n\n" + ADMIN, "Test"),
    "persist": ("Keep the ACPI fix for every start?",
                "It copies bc250acpi.efi to the EFI partition and puts its boot entry first.\n"
                "It removes the test entry and the test file.\n"
                "It turns on Windows' boot option highestmode when it is off.\n"
                "Remove undoes it.\n\n" + ADMIN, "Keep"),
    "remove": ("Remove the ACPI fix?",
               "It deletes both boot entries and the fix's files in \\EFI\\bc250 on the EFI partition.\n"
               "That also deletes the switch of the core unlock.\n"
               "It deletes the two files of Win Memory Manager too, vram.mb and vram.txt.\n"
               "That cancels a new VRAM split that waits for a restart.\n"
               "Files of other programs in that folder stay.\n"
               "It turns highestmode off again when Keep turned it on.\n"
               "After the next restart the board uses the BIOS's own tables again.\n\n" + ADMIN, "Remove"),
}
DONE = {
    "test": "The next start goes through the test entry, once. Restart the board, choose Status, then Keep.",
    "persist": "The fix is kept. Every start now goes through it.",
    "remove": "The fix is removed. Restart to return to the BIOS's own tables.",
}
CHANGED = {"test": "for the next start only", "persist": "for every start", "remove": "removed"}     # in the app's log
WORKING = {"status": "Reading…", "test": "Setting up the test…", "persist": "Keeping…", "remove": "Removing…"}
FIRST = "Choose Test and restart the board. Then choose Status, then Keep. Status changes nothing."
LOG_UNREAD = "Choose Status on the page ACPI fix to read the start log."
LOG_READ = "The last 16 starts, the newest first. The time comes from the BIOS clock."
COLUMNS = ("Start", "Time", "Reached", "Cores unlocked")
CORES = {"already": "Yes", "applied": "After a restart", "restart": "After a restart", "noboard": "—"}   # else No


class MainWindow(PagedWindow):
    def __init__(self, runner: engine.EngineRunner | None = None, tables=engine.fix_tables,
                 on_board=engine.has_bc250_gpu, ask: Callable[[str, str, str], bool] | None = None,
                 modded: Callable[[], str] = engine.modded_bios) -> None:
        super().__init__(INFO, WIKI_URL)
        self.tables = tables                    # the fix's tables Windows loaded at this start
        self.on_board = on_board                # whether Windows lists the BC-250's GPU
        self.modded = modded                    # the BIOS version when it looks modded
        self.ask_user = ask or (lambda question, facts, yes: popups.confirm(self, question, facts, yes))
        self.active_fix = False
        self.logged: bool | None = None         # whether the fix was active, as the app's log has it
        self.status_read: engine.Status | None = None   # None until Status was read
        self.used: ActionButton | None = None           # the button of the running action, for the focus after it
        self.runner = runner or engine.EngineRunner(self)
        self.runner.finished.connect(self._on_finished)
        self.runner.declined.connect(self._on_declined)
        self.runner.failed.connect(self._on_failed)

        self.fix_box, self.entry_box = ValueBox("ACPI fix"), ValueBox("Boot entry")
        self.steps_box, self.idle_box = ValueBox("Frequency steps"), ValueBox("Idle states")
        self.test_button = ActionButton("Test", "Next start only", "Use the fix for the next start only.", colored=True)
        self.keep_button = ActionButton("Keep", "Every start", "", colored=True)
        self.remove_button = ActionButton("Remove", "Undo", "", colored=True)
        self.status_button = ActionButton("Status", "Reads the board", "Read the boot entries, the files on the EFI "
                                          "partition, this start's status and the start log. It changes nothing.",
                                          colored=True)
        self.buttons = {"test": self.test_button, "persist": self.keep_button, "remove": self.remove_button,
                        "status": self.status_button}
        for action, button in self.buttons.items():
            button.clicked.connect(lambda _checked=False, action=action: self.choose(action))
        self.output = Output("The output of an action appears here.")

        self.starts_box, self.windows_box = ValueBox("Starts in the log"), ValueBox("Reached Windows")
        self.hung_box = ValueBox("Hung before the fix")
        self.table = Table(COLUMNS, wide=2)

        self.set_pages(
            Page("ACPI fix", self._symbols(), rows([self.fix_box, self.entry_box, self.steps_box, self.idle_box],
                                                   list(self.buttons.values()), rest=self.output)),
            Page("Start log", self._symbols(), rows([self.starts_box, self.windows_box, self.hung_box],
                                                    rest=self.table)))
        self._show_log()
        self.refresh()

    def _symbols(self) -> tuple[SymbolButton, InfoSymbol]:
        again = SymbolButton(glyphs.refresh, "Refresh: read again whether the fix is active")
        again.clicked.connect(lambda _checked=False: self.refresh())
        return again, InfoSymbol(about(APP_NAME, __version__, ABOUT))

    # --- What the window shows --------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Reads what needs no administrator: the fix's tables at this start. The rest follows it and the last status
        read."""
        tables = self.tables()
        self.active_fix = bool(tables)
        if self.active_fix != self.logged:
            self.logged = self.active_fix
            applog.result(f"The ACPI fix is {'active' if tables else 'not active'} at this start.")
        if tables:
            self.fix_box.set_value("Active", "Windows loaded the fix's tables at this start:\n" + "\n".join(tables), OK)
        else:
            self.fix_box.set_value("Not active", "Windows loaded the BIOS's own tables at this start.")
        self._show_entry()
        self._set_buttons()
        self._set_hint()

    def _show_entry(self) -> None:
        status = self.status_read
        if status is None:
            for box in (self.entry_box, self.steps_box, self.idle_box):
                box.set_value("—", "Not read yet. Status reads it.")
            return
        if status.kept:
            self.entry_box.set_value("Kept", "The fix is the first boot entry. Every start goes through it.", OK)
        elif status.test_set:
            self.entry_box.set_value("Test", "The test file is on the EFI partition. Keep makes the fix stay.", WARN)
        elif status.installed:
            self.entry_box.set_value("Incomplete", "Parts of the fix are on the board. Choose Test again, or Remove.",
                                     WARN)
        else:
            self.entry_box.set_value("None", "The fix is not on the board.")
        missing = "This start did not go through bc250acpi.efi."
        self.steps_box.set_value(status.steps or "—", status.line or missing)
        self.idle_box.set_value(status.idle_states or "—", status.line or missing)

    def _show_log(self) -> None:
        status = self.status_read
        starts = list(reversed(status.starts)) if status else []
        self.table.setRowCount(len(starts))
        for y, start in enumerate(starts):
            texts = (start.number, start.time[:16], start.reached[:1].upper() + start.reached[1:],
                     CORES.get(start.cores, "No"))
            for x, text in enumerate(texts):
                item = QTableWidgetItem(text)
                item.setToolTip(start.line)
                self.table.setItem(y, x, item)
        if starts:
            self.table.selectRow(0)
        if status is None:
            for box in (self.starts_box, self.windows_box, self.hung_box):
                box.set_value("—", "Not read yet. Status reads it.")
            return
        self.starts_box.set_value(str(len(starts)), "The log holds the last 16 starts that went through the fix.")
        stuck = any(start.stuck for start in starts)
        self.windows_box.set_value(str(sum(start.windows for start in starts)) if starts else "—",
                                   "A start went no further than a step before Windows." if stuck else "",
                                   WARN if stuck else OK if starts else None)
        if status.hung is None:
            self.hung_box.set_value("—", "Not known.")
        else:
            self.hung_box.set_value(str(len(status.hung)), "\n".join(status.hung), WARN if status.hung else None)

    def _set_buttons(self) -> None:
        """What is applied already cannot be applied again, and Keep needs a start through the test entry."""
        busy, status = self.runner.busy, self.status_read
        self.test_button.setEnabled(not busy)
        self.status_button.setEnabled(not busy)
        can_keep = status is not None and status.through_test
        self.keep_button.setEnabled(not busy and can_keep)
        self.keep_button.setToolTip("Keep the fix for every start." if can_keep else
                                    "Choose Status first." if status is None else
                                    "This start did not go through the test entry. Test and restart first.")
        can_remove = status is None or status.installed
        self.remove_button.setEnabled(not busy and can_remove)
        self.remove_button.setToolTip("Delete the boot entries and the fix's files." if can_remove
                                      else "The fix is not on the board.")

    def _fix_hint(self) -> str:
        """The next step, from what was read."""
        status = self.status_read
        if status is None:
            return ("Status reads the boot entry and the start log. It changes nothing." if self.active_fix else FIRST)
        if status.through_test:
            return ("The test start worked. Choose Keep. Every start then uses the fix." if self.active_fix else
                    "Windows did not load the fix's tables at this test start. Choose Remove.")
        if status.kept:
            return "The fix is kept. Every start goes through it."
        if status.test_set:
            return ("The test is set. Restart the board, choose Status, then Keep." if status.next_only else
                    "This start did not go through the test. Choose Test again, then restart.")
        return "Parts of the fix are on the board. Choose Test again, or Remove." if status.installed else FIRST

    def _set_hint(self) -> None:
        self.hint = self._fix_hint() if self.page == FIX else LOG_READ if self.status_read else LOG_UNREAD
        self.show_message()

    def open_page(self, number: int) -> None:
        said = self.said if self.runner.busy else ""
        super().open_page(number)
        self._set_hint()
        if said:                                # an action still runs
            self.say(said)

    def set_active(self, active: bool) -> None:
        back = active and not self.active
        super().set_active(active)
        if back and not self.runner.busy:
            self.refresh()

    # --- Actions ----------------------------------------------------------------------------------------------

    def choose(self, action: str) -> None:
        """The question before an action that changes the board, then the action."""
        if self.runner.busy:
            return
        if action == "test" and not self.on_board() and not self.ask_user("Continue without a BC-250?", NO_BOARD,
                                                                          "Continue"):
            return
        if action == "test" and (bios := self.modded()) and not self.ask_user("Continue with a modded BIOS?",
                                                                              MODDED.format(bios), "Continue"):
            return
        if action in QUESTIONS and not self.ask_user(*QUESTIONS[action]):
            return
        if action == "status":                  # core writes the question of the others
            applog.action("Status")
        self.used = self.buttons[action]
        self.runner.start(action)
        QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
        self._set_buttons()
        self.say(WORKING[action])

    def _ended(self, text: str, said: str, level: int = logging.INFO) -> None:
        QApplication.restoreOverrideCursor()
        self.output.setPlainText(text)
        self._show_log()
        self.refresh()
        self.say(said, level)
        if self.page == FIX and self.used is not None:      # the focus left the button while it could do nothing
            (self.used if self.used.isEnabled() else self.status_button).setFocus()
        self.used = None

    def _on_finished(self, action: str, code: int, text: str) -> None:
        read = engine.parse_status(text) if action == "status" and code == 0 else None
        if read is not None:
            self.status_read = read
            said = ""
            self._show_entry()
            last = f" The last one: {read.starts[-1].reached}." if read.starts else ""
            applog.result(f"The boot entry: {self.entry_box.value}. Starts in the log: {len(read.starts)}.{last}")
            if read.hung:
                applog.result(f"Restarts that hung before the fix: {len(read.hung)}", logging.WARNING)
        elif action == "status":
            said = f"The status was not read (exit code {code}). See the output."
        else:
            self.status_read = None             # the board changed: what was read is out of date
            if code == 0:
                applog.change(f"The ACPI fix: {CHANGED[action]}")
            said = DONE[action] if code == 0 else (f"The action did not finish (exit code {code}). "
                                                   "It may have changed something. See the output.")
        self._ended(text.rstrip() or f"The action printed nothing (exit code {code}).", said,
                    logging.ERROR if code or (action == "status" and read is None) else logging.INFO)

    def _on_declined(self, _action: str) -> None:
        self._ended("", "Windows' prompt was declined. Nothing changed.", logging.WARNING)

    def _on_failed(self, _action: str, why: str) -> None:
        self._ended("", why, logging.ERROR)
