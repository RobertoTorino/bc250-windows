# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template (full/pages.py) with three pages.

Driver: what this board's GPU runs (driver.py), and the switch for the driver's logs (core's driver_logs.py). Both are real.
Settings: the GPU clock, the CUs and the fan (driver_settings.py), real too. A change counts after the next restart.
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

from . import INFO, ROOT, __version__, driver, driver_settings, mock, recovery

WIKI_URL = f"{SUITE_MANUAL_URL}apps/driver/"
FOOTER, NAGI = "Powered by", ROOT / "images" / "nagi-lockup-dark.svg"    # in the header; the logo says the name
MORE = (f'<br><br><a href="{WIKI_URL}">More in the wiki</a>.<br><br>Version {__version__}. License: GPL-3.0-or-later.')
ABOUT_DRIVER = ("Shows whether the GPU runs the suite's driver. You can also turn the driver's logs on and off here. A "
                "log tells the driver's developer what the driver did in a game." + MORE)
ABOUT_SETTINGS = ("Changes the driver's GPU clock speed, Compute Units and fan speed. The boxes show what runs "
                  "now. A change counts after the next restart of Windows. It stays until you change it again. Undo puts "
                  "back what you had before your last change. The lowest row is only to read." + MORE)
ABOUT_PRACTICE = ("Here you practice a driver install, restore points, backups and restarts. Nothing on the board "
                  "changes. A line that starts with <b>later</b> shows the command that the real step will run." + MORE)
MOCK = "This is practice. Nothing on the board changes."
LOGS_OFF = "Record the driver's logs for a benchmark or a game with a problem."
SETTINGS_HINT = "A change counts after the next restart of Windows."
ADMIN = "Windows will ask for an administrator's approval."
SHOWN_TIPS = {
    driver_settings.IDLE: "The GPU's clock when it has nothing to do. The app only shows it.",
    driver_settings.POWER: "Above this power of the whole chip the GPU's clock goes down. The app only shows it.",
    driver_settings.OVERCLOCK: "Whether the driver allows higher clocks than normal. The app only shows it.",
    driver_settings.CPU_HEAT: "Above this temperature the CPU slows down. The app only shows it.",
}
DRIVER_PAGE, SETTINGS_PAGE, PRACTICE_PAGE = 0, 1, 2
LOGS_ON = "The games you start now write a log. The logs go off by themselves."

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
    (mock.FINISH, "Finish", "Driver", "Practice the last step. It comes after the restart.", "Practice the finish?"),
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
    (recovery.REBOOT, "Restart", "Board", "Practice a restart of the board.", "Practice the restart of the board?"),
    (recovery.BIOS, "BIOS", "Restart", "Practice a restart into the BIOS.", "Practice the restart into the BIOS?"),
    (recovery.SAFE_MODE, "Safe Mode", "Restart", "Practice a restart into Safe Mode, for one start.",
     "Practice the restart into Safe Mode?"),
    (recovery.LIMIT, "On", "24 h limit", "Windows makes one restore point in 24 hours at most. Practice turning that "
     "limit off or on.", "Practice turning the limit {}?"),
)
QUESTIONS = {row[0]: row[4] for row in (*INSTALL, *RECOVERY, *RESTARTS)}


class MainWindow(PagedWindow):
    def __init__(self, read=driver.read, minutes_left=driver_logs.minutes_left, count=driver_logs.count,
                 launch=elevated.ElevatedProcess, read_settings=driver_settings.read, records=None) -> None:
        super().__init__(INFO, WIKI_URL, FOOTER, logo=NAGI)
        self.read, self.minutes_left, self.count = read, minutes_left, count
        self.board, self.way_back = mock.MockBoard(), recovery.MockRecovery()
        self.found, self.asked_minutes = driver.NONE, 0
        self.logs_on = False                    # at the last look, for the app's log
        self.admin = elevated.Runner(self, launch)
        self.admin.ended.connect(self.logs_set)
        self.admin.declined.connect(lambda: self.logs_not_set("You did not give Windows permission.", logging.WARNING))
        self.admin.failed.connect(self.logs_not_set)
        self.read_settings, self.records = read_settings, records or driver_settings.Records()
        self.set_now, self.asked_setting = driver_settings.Settings(), ("", "")
        self.setter = elevated.Runner(self, launch)
        self.setter.ended.connect(self.setting_done)
        self.setter.declined.connect(lambda: self.setting_not_done("You did not give Windows permission.", logging.WARNING))
        self.setter.failed.connect(self.setting_not_done)
        self.set_pages(self._driver_page(), self._settings_page(), self._practice_page())
        self.refresh()
        self._show_practice()

    # --- The driver and its logs -------------------------------------------------------------------------------

    def _driver_page(self) -> Page:
        self.driver_box, self.version_box = ValueBox("GPU driver"), ValueBox("Version")
        self.logs_box, self.files_box = ValueBox("Driver logs"), ValueBox("Log files")
        self.record_button = SymbolButton(glyphs.record, "Record: the driver writes a log of each game you start")
        self.stop_button = SymbolButton(glyphs.stop, "Stop: turn the logs off. The logs you have stay")
        self.record_button.set_lit(True)                # Windows asks for an administrator, as for Stop
        self.stop_button.set_lit(True)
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
        self.files_box.set_value(str(files), "How many logs are in the folder. The app deletes none.")
        ours = self.found in (driver.RIGHT, driver.OTHER) and not self.admin.busy
        self.record_button.setEnabled(ours)
        self.stop_button.setEnabled(bool(left) and not self.admin.busy)
        self.folder_button.setEnabled(driver_logs.folder().is_dir())
        self.driver_hint = LOGS_ON if left else LOGS_OFF
        if self.page == DRIVER_PAGE and self.hint != self.driver_hint:
            self.hint = self.driver_hint
            self.show_message()

    def open_page(self, number: int) -> None:
        super().open_page(number)
        if number == SETTINGS_PAGE:
            self.show_settings()                # read only when someone looks at it
        if number == DRIVER_PAGE and hasattr(self, "driver_hint"):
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

    # --- The driver's settings ---------------------------------------------------------------------------------

    def _settings_page(self) -> Page:
        self.setting_boxes = {driver_settings.CLOCK: ValueBox("GPU clock speed"),
                              driver_settings.CUS: ValueBox("Compute Units"),
                              driver_settings.FAN: ValueBox("Fan speed")}
        self.after_box = ValueBox("Driver settings")
        self.shown_boxes = {driver_settings.IDLE: ValueBox("GPU clock at rest"),
                            driver_settings.POWER: ValueBox("GPU power limit"),
                            driver_settings.OVERCLOCK: ValueBox("GPU overclocking"),
                            driver_settings.CPU_HEAT: ValueBox("Highest CPU temperature")}
        self.change_buttons = {
            driver_settings.CLOCK: ActionButton("Change", "GPU clock speed", "Choose the highest clock of the GPU.", True),
            driver_settings.CUS: ActionButton("Change", "Compute Units", "Choose how many Compute Units the GPU uses.", True),
            driver_settings.FAN: ActionButton("Change", "Fan speed", "Choose what sets the fan's speed.", True)}
        self.undo_button = ActionButton("Undo", "Last change", "Nothing to put back.", True)
        for what, button in self.change_buttons.items():
            button.clicked.connect(lambda _checked=False, what=what: self.choose_setting(what))
        self.undo_button.clicked.connect(lambda _checked=False: self.undo_setting())
        again = SymbolButton(glyphs.refresh, "Read the settings again")
        again.clicked.connect(lambda _checked=False: self.show_settings())
        return Page("Settings", (again, InfoSymbol(ABOUT_SETTINGS)),
                    rows([*self.setting_boxes.values(), self.after_box],
                         [*self.change_buttons.values(), self.undo_button],
                         [*self.shown_boxes.values()]), SETTINGS_HINT)

    def show_settings(self) -> None:
        """Reads the driver's settings: when the page opens, after a change, and on the refresh symbol."""
        ours, why = self.found in (driver.RIGHT, driver.OTHER), "The GPU does not run the BC-250 driver."
        self.set_now = driver_settings.Settings()
        if ours:
            try:
                self.set_now = self.read_settings()
            except OSError as error:
                why = f"The app could not read the driver's settings: {error.strerror or error}."
                self.say(why, logging.WARNING)
        now = self.set_now
        running, self.undo_values = self.records.running(), self.records.undo()
        for what, box in self.setting_boxes.items():
            word = driver_settings.words(what, running or now.values) if now.values else "—"
            box.set_value(word.removesuffix(" Compute Units"), "What the GPU runs with now." if now.values else why)
        for name, box in self.shown_boxes.items():
            box.set_value(driver_settings.shown_words(name, now.shown),
                          SHOWN_TIPS[name] if now.values else why)
        waits = driver_settings.waiting(now, running) if now.values else []
        if waits:
            self.after_box.set_value("Restart needed", f"After the next restart: {', '.join(waits)}.", STATE_COLORS["warn"])
        else:
            self.after_box.set_value("No change" if now.values else "—", "Nothing waits for a restart.")
        self.show_setting_buttons()

    def show_setting_buttons(self) -> None:
        now, free = self.set_now, not self.setter.busy
        for what, button in self.change_buttons.items():
            button.setEnabled(bool(now.values) and free)
        if now.values and len(driver_settings.cu_choices(now)) == 1:
            self.change_buttons[driver_settings.CUS].setEnabled(False)
            self.change_buttons[driver_settings.CUS].setToolTip("The driver has no other number of Compute Units "
                                                                 "on record for this board, only 24.")
        self.undo_button.setEnabled(bool(now.values) and bool(self.undo_values) and free)
        back = self.undone()
        self.undo_button.setToolTip(f"Put back {back}." if back else "Nothing to put back.")

    def undone(self) -> str:
        """What Undo puts back, in words."""
        if not self.undo_values or not self.set_now.values:
            return ""
        factory = {"DpmMaxMHz": 2000, "CuMode": driver_settings.STOCK_CUS, "FanMode": 1, "FanProfile": 1}
        old = {name: factory.get(name) if value is None else value for name, value in self.undo_values.items()}
        what = (driver_settings.CLOCK if "DpmMaxMHz" in old else
                driver_settings.CUS if "CuMode" in old else driver_settings.FAN)
        return driver_settings.words(what, {**self.set_now.values, **old})

    def choose_setting(self, what: str) -> None:
        now, menu = self.set_now, popups.Menu(self, symbols=False)
        if what == driver_settings.CLOCK:
            choices = {str(clock): f"{clock} MHz" for clock in driver_settings.CLOCKS}
        elif what == driver_settings.CUS:
            choices = {str(number): f"{number} Compute Units" for number in driver_settings.cu_choices(now)}
        else:
            choices = driver_settings.FANS
        chosen = driver_settings.words(what, now.values)
        for value, word in choices.items():
            menu.add(None, word, lambda value=value, word=word: self.change_setting(what, value, word), word == chosen)
        menu.open_under(self.change_buttons[what])

    def change_setting(self, what: str, value: str, word: str) -> None:
        old = driver_settings.words(what, self.set_now.values)
        if word == old or self.setter.busy:
            return
        names = {driver_settings.CLOCK: "the GPU clock speed", driver_settings.CUS: "the Compute Units",
                 driver_settings.FAN: "the fan speed"}
        if popups.confirm(self, f"Change {names[what]} to {word}?",
                          f"It is {old} now.\nThe change counts after the next restart of Windows. It stays until you "
                          f"change it again.\nUndo puts {old} back.\n{ADMIN}", "Change"):
            self.start_setting(what, value)

    def undo_setting(self) -> None:
        if popups.confirm(self, f"Put back {self.undone()}?", f"{SETTINGS_HINT}\n{ADMIN}", "Undo"):
            self.start_setting(driver_settings.UNDO, "last")

    def start_setting(self, what: str, value: str) -> None:
        """Windows asks for an administrator, and a second copy of the app changes the one setting."""
        self.asked_setting = (what, value)
        self.say("Windows asks for your permission.")
        self.setter.start(elevated.command("gpu_driver", ROOT, "--driver-setting", what, value))
        self.show_setting_buttons()

    def setting_done(self, code: int) -> None:
        if code != driver_settings.DONE:
            self.setting_not_done(driver_settings.WORDS.get(code, f"The app's helper ended with code {code}."))
            return
        self.say("")
        self.show_settings()
        now = ", ".join(driver_settings.words(what, self.set_now.values) for what in self.setting_boxes)
        applog.change(f"The driver's settings{' (Undo)' if self.asked_setting[0] == driver_settings.UNDO else ''}: {now}. "
                      "They count after the next restart")

    def setting_not_done(self, why: str, level: int = logging.ERROR) -> None:
        self.show_settings()
        self.say(f"The setting was not changed. {why}", level)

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
