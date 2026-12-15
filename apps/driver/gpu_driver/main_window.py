# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, a card (core's card.py): the name with the symbols at the right end, the boxes (the GPU's driver, its
version, and the mock's install, restore points and backups), the steps as pills and what the last step printed.

Two things that never mix. The driver and its version are read from this board (driver.py). Every pill is a mock: the
install (mock.py) and the way back (recovery.py) have made-up values of their own. No pill can change Windows."""

from __future__ import annotations

from PyQt6.QtWidgets import QInputDialog, QMessageBox

from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.card import CardWindow
from bc250_core.symbols import StateInfo, chip
from bc250_core.theme import GREEN, GREY, ORANGE, STATE_COLORS
from bc250_core.widgets import ActionPill, MetricBox, Terminal, hint_label

from . import APP_NAME, __version__, driver, mock, recovery

WIKI_URL = f"{SUITE_MANUAL_URL}apps/driver/"
ABOUT = ("Shows whether the GPU runs the suite's driver, and practices its install, restore points, backups and "
         "restarts. Every step is a mock and changes nothing on the board. Under a step stands the command the real "
         f'one will run.<br><br><a href="{WIKI_URL}">More in the wiki</a>.<br><br>'
         "License: GPL-3.0-or-later.")
MOCK = "This is a mock. Nothing on the board changes."

# What the GPU runs: the box's word, the state's kind and the hover text.
DRIVERS = {
    driver.RIGHT: ("Installed", "ok", "The GPU runs the suite's driver."),
    driver.OTHER: ("Other", "warn", "The GPU runs another build of the BC-250 driver."),
    driver.NONE: ("None", "warn", "The GPU does not run the BC-250 driver."),
    driver.NO_BOARD: ("No BC-250", "neutral", "This PC has no BC-250 GPU."),
}
# The mock's state, in words no longer than the version, so the places keep their width.
STEPS = {
    mock.ABSENT: ("None", GREY),
    mock.STAGED: ("Ready", STATE_COLORS["warn"]),
    mock.STARTED: ("Restarted", STATE_COLORS["warn"]),
    mock.INSTALLED: ("Installed", STATE_COLORS["ok"]),
    mock.REMOVED: ("Removed", STATE_COLORS["warn"]),
}
# The pills: the action, the word, what it works on, its hover text and the question before it.
PILLS = (
    (mock.INSTALL, "Install", "Mock", "Practice putting the driver on the board.", "Practice the install?"),
    (mock.RESTART, "Restart", "Mock", "Practice the restart. The board does not restart.", "Practice the restart?"),
    (mock.FINISH, "Finish", "Mock", "Practice the last step, after the restart.", "Practice the finish?"),
    (mock.REPAIR, "Repair", "Mock", "Practice installing again, in three parts.", "Practice the repair?"),
    (mock.REMOVE, "Remove", "Mock", "Practice taking the driver off the board.", "Practice the removal?"),
)
# The way back: the same, in two rows.
RECOVERY = (
    (recovery.POINT, "Create", "Restore point", "Practice making a restore point.", "Practice making a restore point?"),
    (recovery.GO_BACK, "Go back", "Restore point", "Practice going back to a restore point. Create one first.",
     "Practice going back?"),
    (recovery.BACKUP, "Create", "Backup", "Practice a backup of Windows to another drive.", "Practice the backup?"),
    (recovery.RESTORE, "Restore", "Backup", "Practice putting a backup back. Create one first.",
     "Practice putting the backup back?"),
    (recovery.CHECK, "Check", "Board", "Practice the checks before a driver install.", ""),
)
RESTARTS = (
    (recovery.REBOOT, "Reboot", "Board", "Practice a restart of the board.", "Practice the reboot?"),
    (recovery.BIOS, "BIOS", "Reboot", "Practice a restart into the BIOS.", "Practice the reboot into the BIOS?"),
    (recovery.SAFE_MODE, "Safe Mode", "Reboot", "Practice a restart into Safe Mode, for one start.",
     "Practice the reboot into Safe Mode?"),
    (recovery.LIMIT, "On", "24 h limit", "Windows makes one restore point in 24 hours at most. Practice turning that "
     "limit off or on.", "Practice turning the limit {}?"),
)


class MainWindow(CardWindow):
    def __init__(self, read=driver.read) -> None:
        super().__init__(APP_NAME, __version__, ABOUT, state=StateInfo("GPU driver", chip, GREEN, ORANGE))
        self.read = read
        self.board = mock.MockBoard()
        self.driver_box = MetricBox("GPU driver")
        self.version_box = MetricBox("Version")
        self.mock_box = MetricBox("Mock install")
        self.way_back = recovery.MockRecovery()
        self.point_box = MetricBox("Mock restore point")
        self.backup_box = MetricBox("Mock backup")
        self.pills: dict[str, ActionPill] = {}
        for action, word, caption, tip, _question in PILLS:
            pill = ActionPill(word, caption, tip)
            pill.clicked.connect(lambda action=action: self.ask(action))
            self.pills[action] = pill
        self.recovery_pills: dict[str, ActionPill] = {}
        for action, word, caption, tip, _question in (*RECOVERY, *RESTARTS):
            pill = ActionPill(word, caption, tip)
            pill.clicked.connect(lambda action=action: self.ask_recovery(action))
            self.recovery_pills[action] = pill
        self.set_rows([self.driver_box, self.version_box, self.mock_box, self.point_box, self.backup_box],
                      list(self.pills.values()), [self.recovery_pills[row[0]] for row in RECOVERY],
                      [self.recovery_pills[row[0]] for row in RESTARTS])
        self.page.addWidget(hint_label("Only the driver and its version are real. Every button is a mock and changes "
                                       "nothing."))
        self.output = Terminal()
        self.output.setPlaceholderText("What a step prints appears here.")
        self.page.addWidget(self.output, 1)
        self.resize(self.width(), 540)          # four rows, and room for what the checks print
        self.refresh()

    def refresh(self) -> None:
        """Reads the GPU's driver. The refresh symbol calls it."""
        try:
            found, version = self.read()
            word, kind, tip = DRIVERS[found]
        except OSError:
            version, word, kind, tip = "", "Unknown", "warn", "Windows did not say which driver the GPU runs."
        self.state.set_status(word, kind, tip)
        self.driver_box.set_value(word, tip)
        self.driver_box.set_colour(STATE_COLORS[kind])
        self.version_box.set_value(version.split("-")[0] or "\u2014", version or tip)   # the whole name on hover
        self._show_mock()

    def _show_mock(self) -> None:
        word, colour = STEPS[self.board.phase]
        if self.board.repairing and self.board.phase in (mock.ABSENT, mock.STARTED):
            word, colour = "Repair 2/3" if self.board.phase == mock.ABSENT else "Repair 3/3", STATE_COLORS["warn"]
        self.mock_box.set_value(word, MOCK)
        self.mock_box.set_colour(colour)
        possible = self.board.possible()
        for action, pill in self.pills.items():
            pill.setEnabled(action in possible)
        for box, made in ((self.point_box, self.way_back.points), (self.backup_box, self.way_back.backups)):
            box.set_value(f"{len(made)} made" if made else "None", MOCK)
            box.set_colour(STATE_COLORS["ok"] if made else GREY)
        possible = self.way_back.possible()
        for action, pill in self.recovery_pills.items():
            pill.setEnabled(action in possible)
        limit = next(row for row in RESTARTS if row[0] == recovery.LIMIT)
        self.recovery_pills[recovery.LIMIT].set_value("On" if self.way_back.limit else "Off", limit[3])
        # A longer value widens every place: the card stays as wide as a full row of them.
        self.resize(self.card_width(self.driver_box.minimumWidth()), self.height())

    def ask(self, action: str) -> None:
        """The question before a step, then the mock's step."""
        question = next(row[4] for row in PILLS if row[0] == action)
        if action not in self.board.possible():
            return
        if QMessageBox.question(self, APP_NAME, f"{question}\n\n{MOCK}") == QMessageBox.StandardButton.Yes:
            self.output.setPlainText(self.board.do(action))
            self._show_mock()

    def ask_recovery(self, action: str) -> None:
        """The question before a step of the way back, and which restore point, then the mock's step."""
        if action not in self.way_back.possible():
            return
        question = next(row[4] for row in (*RECOVERY, *RESTARTS) if row[0] == action)
        question = question.format("off" if self.way_back.limit else "on")
        choice = ""
        if action == recovery.GO_BACK:
            choice, chosen = QInputDialog.getItem(self, APP_NAME, "Which restore point?",
                                                  self.way_back.points[::-1], 0, False)
            if not chosen:
                return
        if question and QMessageBox.question(self, APP_NAME, f"{question}\n\n{MOCK}") \
                != QMessageBox.StandardButton.Yes:
            return
        self.output.setPlainText(self.way_back.do(action, choice))
        self._show_mock()
