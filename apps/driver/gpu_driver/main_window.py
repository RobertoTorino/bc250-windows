# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template (full/pages.py) with two pages.

Driver: what this board's GPU runs (driver.py), and the switch for the driver's logs (core's driver_logs.py). Both are real.
Practice: the install (mock.py) and the way back (recovery.py), which have made-up values of their own. No button of
that page can change Windows."""

from __future__ import annotations

import logging

from bc250_core import applog, driver_logs, elevated
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, Output, Page, PagedWindow, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import open_path
from bc250_core.theme import STATE_COLORS

from . import INFO, ROOT, __version__, driver, mock, recovery

WIKI_URL = f"{SUITE_MANUAL_URL}apps/driver/"
FOOTER, NAGI = "Powered by", ROOT / "images" / "nagi-lockup-dark.svg"    # the logo says the name
MORE = (f'<br><br><a href="{WIKI_URL}">More in the wiki</a>.<br><br>Version {__version__}. License: GPL-3.0-or-later.')
ABOUT_DRIVER = ("Shows whether the GPU runs the suite's driver, and turns the driver's logs on and off. A log says "
                "what the driver did in a game, for the driver's developer." + MORE)
ABOUT_PRACTICE = ("Practices the driver's install, restore points, backups and restarts. Under a step stands the "
                  "command the real one will run." + MORE)
MOCK = "This is practice. Nothing on the board changes."
LOGS_OFF = "Record the driver's logs for a benchmark or a game with a problem."
LOGS_ON = "The games you start now write a log. It stops by itself."

# What the GPU runs: the box's word, the state's kind and the hover text.
DRIVERS = {
    driver.RIGHT: ("Installed", "ok", "The GPU runs the suite's driver."),
    driver.OTHER: ("Other", "warn", "The GPU runs another build of the BC-250 driver."),
    driver.NONE: ("None", "warn", "The GPU does not run the BC-250 driver."),
    driver.NO_BOARD: ("No BC-250", "neutral", "This PC has no BC-250 GPU."),
}
# The buttons of the practice: the action, the word, what it works on, its hover text and the question before it.
INSTALL = (
    (mock.INSTALL, "Install", "Driver", "Practice putting the driver on the board.", "Practice the install?"),
    (mock.RESTART, "Restart", "Driver", "Practice the restart. The board does not restart.", "Practice the restart?"),
    (mock.FINISH, "Finish", "Driver", "Practice the last step, after the restart.", "Practice the finish?"),
    (mock.REPAIR, "Repair", "Driver", "Practice installing again, in three parts.", "Practice the repair?"),
    (mock.REMOVE, "Remove", "Driver", "Practice taking the driver off the board.", "Practice the removal?"),
)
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
QUESTIONS = {row[0]: row[4] for row in (*INSTALL, *RECOVERY, *RESTARTS)}


class MainWindow(PagedWindow):
    def __init__(self, read=driver.read, minutes_left=driver_logs.minutes_left, count=driver_logs.count,
                 launch=elevated.ElevatedProcess) -> None:
        super().__init__(INFO, WIKI_URL, FOOTER, logo=NAGI)
        self.read, self.minutes_left, self.count = read, minutes_left, count
        self.board, self.way_back = mock.MockBoard(), recovery.MockRecovery()
        self.found, self.asked_minutes = driver.NONE, 0
        self.logs_on = False                    # at the last look, for the app's log
        self.admin = elevated.Runner(self, launch)
        self.admin.ended.connect(self.logs_set)
        self.admin.declined.connect(lambda: self.logs_not_set("Windows asked for permission and got a no.",
                                                              logging.WARNING))
        self.admin.failed.connect(self.logs_not_set)
        self.set_pages(self._driver_page(), self._practice_page())
        self.refresh()
        self._show_practice()

    # --- The driver and its logs -------------------------------------------------------------------------------

    def _driver_page(self) -> Page:
        self.driver_box, self.version_box = ValueBox("GPU driver"), ValueBox("Version")
        self.logs_box, self.files_box = ValueBox("Driver logs"), ValueBox("Log files")
        self.record_button = SymbolButton(glyphs.record, "Record: the driver writes a log of each game you start")
        self.stop_button = SymbolButton(glyphs.stop, "Stop: no more logs. The ones there are stay")
        self.folder_button = SymbolButton(glyphs.folder, "Open the folder with the logs")
        refresh = SymbolButton(glyphs.refresh, "Read the driver again")
        for button, action in ((self.record_button, self.choose_minutes), (self.stop_button, lambda: self.set_logs(0)),
                               (self.folder_button, self.open_folder), (refresh, self.refresh)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        return Page("Driver", (self.record_button, self.stop_button, self.folder_button, refresh,
                               InfoSymbol(ABOUT_DRIVER)),
                    rows([self.driver_box, self.version_box, self.logs_box, self.files_box]), LOGS_OFF)

    def refresh(self) -> None:
        """Reads the GPU's driver. The refresh symbol calls it."""
        try:
            self.found, version = self.read()
            word, kind, tip = DRIVERS[self.found]
            applog.result(f"{tip}{f' Version {version}.' if version else ''}")
        except OSError as error:
            applog.result(f"Windows did not say which driver the GPU runs: {error.strerror or error}.", logging.WARNING)
            self.found, version = driver.NONE, ""
            word, kind, tip = "Unknown", "warn", "Windows did not say which driver the GPU runs."
        self.driver_box.set_value(word, tip, None if kind == "neutral" else STATE_COLORS[kind])
        self.version_box.set_value(version.split("-")[0] or "—", version or tip)      # the whole name on hover
        self.look()

    def look(self) -> None:
        """The logs, at every look at the board: one value of the registry and the number of files."""
        left, files = self.minutes_left(), self.count()
        if bool(left) != self.logs_on and not self.admin.busy:      # not by this window: that has its own line
            self.logs_on = bool(left)
            applog.result(f"The driver's logs are on, {left} minutes left." if left else "The driver's logs are off now.")
        if left:
            self.logs_box.set_value(f"On, {left} min", "After these minutes the driver stops writing.", STATE_COLORS["ok"])
        else:
            self.logs_box.set_value("Off", "The driver writes no logs.")
        self.files_box.set_value(str(files), "The logs in the folder. The app deletes none.")
        ours = self.found in (driver.RIGHT, driver.OTHER) and not self.admin.busy
        self.record_button.setEnabled(ours)
        self.record_button.set_lit(bool(left))
        self.stop_button.setEnabled(bool(left) and not self.admin.busy)
        self.folder_button.setEnabled(driver_logs.folder().is_dir())
        self.driver_hint = LOGS_ON if left else LOGS_OFF
        if self.page == 0 and self.hint != self.driver_hint:
            self.hint = self.driver_hint
            self.show_message()

    def open_page(self, number: int) -> None:
        super().open_page(number)
        if number == 0 and hasattr(self, "driver_hint"):
            self.hint = self.driver_hint
            self.show_message()

    def choose_minutes(self) -> None:
        menu = popups.Menu(self)
        for minutes in driver_logs.CHOICES:
            menu.add(glyphs.record, f"{minutes} minutes", lambda minutes=minutes: self.set_logs(minutes))
        menu.open_under(self.record_button)

    def set_logs(self, minutes: int) -> None:
        """Windows asks for an administrator, and a second copy of the app sets the one value."""
        if self.admin.busy:
            return
        self.asked_minutes = minutes
        applog.action(f"Record the driver's logs for {minutes} minutes" if minutes else "Stop the driver's logs")
        self.say("Windows asks for your permission.")
        self.admin.start(elevated.command("gpu_driver", ROOT, "--game-logs", str(minutes)))
        self.look()

    def logs_set(self, code: int) -> None:
        if code == driver_logs.DONE:
            self.logs_on = bool(self.asked_minutes)
            applog.change("The driver's logs: " + (f"on for {self.asked_minutes} minutes" if self.logs_on else "off"))
            self.say("")
            self.look()
        else:
            self.logs_not_set(driver_logs.WORDS.get(code, f"The app's helper ended with code {code}."))

    def logs_not_set(self, why: str, level: int = logging.ERROR) -> None:
        self.look()
        self.say(f"The logs were not turned {'on' if self.asked_minutes else 'off'}. {why}", level)

    def open_folder(self) -> None:
        applog.action("Open the folder with the driver's logs")
        if not open_path(driver_logs.folder()):
            self.say("Windows could not open the folder.", logging.ERROR)

    # --- The practice ------------------------------------------------------------------------------------------

    def _practice_page(self) -> Page:
        self.buttons: dict[str, ActionButton] = {}
        lines = []
        for line, ask in ((INSTALL, self.ask), (RECOVERY, self.ask_recovery), (RESTARTS, self.ask_recovery)):
            for action, word, caption, tip, _question in line:
                button = ActionButton(word, caption, tip)
                button.clicked.connect(lambda _checked=False, ask=ask, action=action: ask(action))
                self.buttons[action] = button
            lines.append([self.buttons[row[0]] for row in line])
        self.output = Output("What a step prints appears here.")
        again = SymbolButton(glyphs.refresh, "Start the practice again")
        again.clicked.connect(lambda _checked=False: self.start_again())
        return Page("Practice", (again, InfoSymbol(ABOUT_PRACTICE)), rows(*lines, rest=self.output),
                    "Practice only. Nothing here changes the board.")

    def start_again(self) -> None:
        applog.action("Start the practice again")
        self.board, self.way_back = mock.MockBoard(), recovery.MockRecovery()
        self.output.clear()
        self._show_practice()

    def _show_practice(self) -> None:
        possible = self.board.possible() | self.way_back.possible()
        for action, button in self.buttons.items():
            button.setEnabled(action in possible)
        self.buttons[recovery.LIMIT].setText("On" if self.way_back.limit else "Off")

    def ask(self, action: str) -> None:
        """The question before a step of the install, then the mock's step."""
        if action in self.board.possible() and popups.confirm(self, QUESTIONS[action], MOCK, "Practice"):
            self.output.setPlainText(self.board.do(action))
            self._show_practice()

    def ask_recovery(self, action: str) -> None:
        """The question before a step of the way back, or which restore point, then the mock's step."""
        if action not in self.way_back.possible():
            return
        if action == recovery.GO_BACK:
            menu = popups.Menu(self)
            for point in self.way_back.points[::-1]:
                menu.add(glyphs.refresh, point, lambda point=point: self._do_recovery(action, point))
            menu.open_under(self.buttons[action])
        else:
            self._do_recovery(action)

    def _do_recovery(self, action: str, choice: str = "") -> None:
        question = QUESTIONS[action].format("off" if self.way_back.limit else "on")
        if question and not popups.confirm(self, question, MOCK, "Practice"):
            return
        if not question:                        # core writes a question, and each says that it is practice
            applog.action("Practice the checks before a driver install")
        self.output.setPlainText(self.way_back.do(action, choice))
        self._show_practice()
