# SPDX-License-Identifier: GPL-3.0-or-later
"""The one window of Win Core Unlock, in core's full-screen template. It runs the test (bisect.py, session.py) itself
and leads through five steps:

  1. Scan: reads the presence mask from bc250acpi.efi's status, the cores and what a test needs. Writes nothing.
  2. Stock cores: the control's rounds on the 6 stock cores. When it fails, the window stops here.
  3. Unlock: turns on the switch cores.on, then a warm restart, at which bc250acpi.efi turns on the new cores. After
     that start the window removes the switch again, so a full power off brings back the stock cores.
  4. New cores: post-control, each new core alone and both together. It offers the unlock again when a power off
     turned the new cores off.
  5. Install: turns on cores.on for good, so bc250acpi.efi turns all 8 cores on at every start. The cores are on
     already, so nothing waits for a restart. Or stay at 6 cores, which a full power off brings back.

Where the test stands is read from the test's own files every time (progress.py), and the cores online from Windows,
so the window picks up where it was after a restart. While a test restarts the board, and after the unlock's restart,
the window opens again after each sign-in (resume.py).

The switch is on the EFI partition, which only an administrator reaches: the scan, the unlock, Install, Uninstall
and Status run install.ps1 through Windows' administrator prompt (engine.py). The test itself needs none.

The pages (owner, 22-12-2026): Steps with the 8 cores and the five steps as buttons, of which only the one to do now
can be chosen, Results with every test's rounds, Output with what the test prints, and Settings. The line at the
bottom says what to do or what runs."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NamedTuple

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QFileDialog, QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget,
)

from bc250_core import applog
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, Output, Page, PagedWindow, StateButton, Table, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import private
from bc250_core.theme import STATE_COLORS, muted, outline
from bc250_core.widgets import about, accent

from . import APP_NAME, INFO, __version__, bisect, engine, notify, progress, resume, results, share
from .gate import check as gate_check
from .help_page import WINDOW, help_html, page_style
from .options import (
    DEFAULT_LOAD_TOOL, DEFAULT_ROUNDS, DEFAULT_TIME_SECS, LOAD_TOOLS, MAX_ROUNDS, MIN_ROUNDS, MIN_TIME_SECS,
    BisectOptions,
)
from .session import ScriptSession

OK, WARN = STATE_COLORS["ok"], STATE_COLORS["warn"]
STEPS, RESULTS, OUTPUT, SETTINGS = range(4)             # the pages
SCAN, STOCK, UNLOCK, NEW, INSTALL = range(5)            # the steps
WORDS = ("Scan", "Stock cores", "Unlock", "New cores", "Install")
WHAT = ("Reads which cores are on now. It changes nothing.",
        "Runs a load on the 6 stock cores, as a check of the board itself.",
        "Turns on all 8 cores. Then the board restarts.",
        "Runs the load on each new core, then on both together.",
        "Keeps all 8 cores on at every start.")
NOW = "Do this now"
RESTART_SECS = 15                       # the countdown before the window restarts the board
GO_ON_SECS = 20                         # the countdown after a sign-in before the next attempt
ALL_CORES = len(progress.CORES)
MINUTES = (1, 2, 5, 10, 20, 30, 60)     # the load per attempt to choose from
WIKI_URL = f"{SUITE_MANUAL_URL}apps/cores/"
ADMIN = "Windows will ask for an administrator's approval."
SAVE = "Save your work in other apps first."

ABOUT = ("Win Core Unlock finds out whether the 2 switched-off CPU cores of your board are healthy. Then it keeps them "
         "on.<br><br>The steps:<br>1. The scan reads which cores are on now.<br>2. The 6 stock cores run a load, as "
         "a check of the board itself.<br>3. The core unlock turns on all 8 cores, and the board restarts.<br>4. Each "
         "new core runs the load on its own, then both together.<br>5. Install keeps all 8 cores on at every start.<br>"
         f"<br><a href='{WIKI_URL}'>Win Core Unlock in the wiki</a><br><br>License: GPL-3.0-or-later.")

OUTCOMES = {
    "PASS": "passed",
    "CRASH-LOAD": "the system went down under load",
    "WHEA": "Windows logged hardware error events",
    "VERIFY-FAIL": "stress-ng found wrong results",
    "LOAD-FAIL": "the load tool stopped early",
    "OFFLINE": "the cores' threads were not found",
    "PRIME95-FAIL": "Prime95 found wrong results",
}
# A core's state from _map() as its box shows it
CORE_LOOK = {"on": ("On", OK), "ok": ("Healthy", OK), "now": ("Testing", None), "bad": ("Fails", WARN),
             "random": ("Random", WARN), "unknown": ("—", None)}
CORE_TIPS = {"on": "This core is on.", "ok": "It passed every round so far. It is not kept on at every start yet.",
             "now": "This core is under test now.", "bad": "It failed every round so far.",
             "random": "It failed in some rounds only.", "wait": "It has no result yet.",
             "unknown": "The window could not read the cores."}
JOBS = {"scan": "Reading the cores", "reset": "Deleting the results", "report": "Writing the report"}
PAGE_HINTS = {RESULTS: "All rounds of all tests must pass before Install.",
              OUTPUT: "What the test and the core unlock printed.",
              SETTINGS: "Choose these before the test starts, and keep them. Same boot off restarts the board before "
                        "each attempt."}


class Do(NamedTuple):
    """What the current step's button does."""

    name: str
    slot: Callable[[], None]
    colored: bool = False               # it changes the board or asks for an administrator
    caption: str = NOW


def _minutes(attempts: int, secs: int, same_boot: bool, load_tool: str = DEFAULT_LOAD_TOOL) -> str:
    load = secs * (2 if load_tool == "both" else 1)
    total = attempts * (load + 20 + (30 if same_boot else 90)) // 60       # 30 s cool-down or a restart
    total = max(5, round(total / 5) * 5)
    if total < 60:
        return f"about {total} minutes"
    hours, minutes = divmod(total, 60)
    return f"about {hours} h {minutes} min" if minutes else f"about {hours} h"


def _cores(ids: list[int]) -> str:
    """"core 3", "cores 3 and 7", "cores 1, 3 and 7"; "the new cores" while they are not known."""
    if not ids:
        return "the new cores"
    if len(ids) == 1:
        return f"core {ids[0]}"
    return "cores " + ", ".join(map(str, ids[:-1])) + f" and {ids[-1]}"


def _first_up(text: str) -> str:
    return text[:1].upper() + text[1:]


def _load_time(secs: int) -> str:
    return f"{secs // 60} min" if secs % 60 == 0 else f"{secs} s"


def _clock(secs: str) -> str:
    return f"{int(secs) // 60}:{int(secs) % 60:02d}" if secs.isdigit() else secs


def _page(*lines: QWidget, rest: QWidget | None = None) -> QWidget:
    """Lines under each other, each with places of its own width (rows() gives all lines the same places)."""
    page = QWidget()
    layout = QVBoxLayout(page)
    for line in lines:
        line.layout().setContentsMargins(0, 0, 0, 0)
        layout.addWidget(line)
    if rest is not None:
        layout.addWidget(rest, 1)
    else:
        layout.addStretch(1)
    return page


class HelpDialog(QDialog):
    """The test's own --help as a page."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Help")
        layout = QVBoxLayout(self)
        page = QTextBrowser()
        page.setOpenExternalLinks(True)
        page.document().setDefaultStyleSheet(page_style(accent(), muted(), outline()))
        page.setHtml(help_html(bisect.help_text(), WINDOW))
        page.setMinimumSize(popups.px(1300), popups.px(620))
        page.zoomIn(max(1, popups.px(9)))
        layout.addWidget(page, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class MainWindow(PagedWindow):
    def __init__(self, resume_run: bool = False, runner: engine.EngineRunner | None = None,
                 ask: Callable[..., bool] | None = None) -> None:
        super().__init__(INFO, WIKI_URL)
        self.ask_user = ask if ask is not None else (
            lambda question, facts, yes, no="Cancel": popups.confirm(self, question, facts, yes, no))
        self.session = ScriptSession(self)
        self.session.line.connect(self._on_line)
        self.session.notice.connect(self._on_notice)
        self.session.finished.connect(self._on_finished)
        self.unlock = runner or engine.EngineRunner(self)
        self.unlock.finished.connect(self._on_unlock_finished)
        self.unlock.declined.connect(self._on_unlock_declined)
        self.unlock.failed.connect(self._on_unlock_failed)

        self.scan: dict[str, str] | None = None     # the last scan's results in this window
        self.board_status: engine.Status | None = None      # the last status of install.ps1
        self.job = ""                                # what the session runs: scan, test, mark, reset, report
        self.live: dict[str, str] = {}               # the attempt that runs now: round, item, phase, load
        self.errors: list[str] = []                  # the test's ERROR lines of the last job
        self.warnings: list[str] = []                # the lines under "Before you start"
        self._in_warnings = False
        self._unlock_action = ""                     # what the elevated action is for: scan, unlock, again, ...
        self.restart_first = False                   # the test said an attempt ran in this start already
        self.paused = False
        self.note = ""                               # what just happened, in place of the hint
        self.trouble = ""                            # the note when something failed: an ERROR in the app's log
        self.countdown = 0
        self.countdown_action = ""                   # restart or go
        self._tick = QTimer(self)
        self._tick.setInterval(1000)
        self._tick.timeout.connect(self._on_tick)
        self._clock = QTimer(self)                   # while a job runs: its seconds in the line at the bottom
        self._clock.setInterval(1000)
        self._clock.timeout.connect(self._show_line)
        self._busy_since = 0.0
        self.do: Do | None = None                    # what the current step's button does now
        self._read_settings()
        self._build()
        self.refresh()
        QTimer.singleShot(0, self._resume if resume_run else self._keep_volatile)

    # ------------------------------------------------------------------ UI
    def _build(self) -> None:
        self.core_boxes = [ValueBox(f"Core {core}") for core in progress.CORES]
        self.step_buttons = [StateButton(f"{number + 1}  {word}", "", WHAT[number]) for number, word in enumerate(WORDS)]
        for number, button in enumerate(self.step_buttons):
            button.clicked.connect(lambda _checked=False, number=number: self._press(number))
        self.stay_button = ActionButton("Stay at 6", "Ends the test", "Keep the stock cores. Nothing is installed.")
        self.status_button = ActionButton("Status", "Reads the board", "Reads what bc250acpi.efi did at this start. It "
                                          "changes nothing.", colored=True)
        self.uninstall_button = ActionButton("Uninstall", "Back to 6 cores", "Deletes cores.on. The stock cores come "
                                             "back after the next full power off.", colored=True)
        self.over_button = ActionButton("Start over", "Deletes the results", "Asks first. Then deletes the test's results "
                                        "and logs.")
        self.share_button = ActionButton("Share", "One file", "Shares the results as one file.")
        self.load_button = ActionButton("Load", "A saved file", "Loads a results file shared from this board before.")
        self.report_button = ActionButton("Report", "On the Desktop", "Copies the report and the results so far to a "
                                          "folder on your Desktop.")
        self.table = Table(("Test", "Cores", "What it tells", "Rounds", "Result"), wide=2)
        self.output = Output("What the test and the core unlock print appears here.")
        self.time_button = ActionButton("", "Load per attempt", "How long the load runs in each attempt.")
        self.rounds_button = ActionButton("", "Rounds", "How often each test runs. The rounds take turns, so heat favors "
                                          "none.")
        self.tool_button = ActionButton("", "Load tool", "stress-ng checks its own results. Prime95 is much heavier. With "
                                        "both, an attempt takes twice the time.")
        self.boot_button = ActionButton("", "Same boot", "On: no restart between attempts. Off: each attempt gets a start "
                                        "of its own.")
        for button, slot in ((self.stay_button, self._stay_stock), (self.status_button, self._root_status),
                             (self.uninstall_button, self._uninstall), (self.over_button, self._start_over),
                             (self.share_button, self._share), (self.load_button, self._load),
                             (self.report_button, self._report), (self.time_button, self._choose_time),
                             (self.rounds_button, self._choose_rounds), (self.tool_button, self._choose_tool),
                             (self.boot_button, self._turn_boot)):
            button.clicked.connect(lambda _checked=False, slot=slot: slot())
        self.stop_symbols: list[SymbolButton] = []
        self.set_pages(
            Page("Steps", self._symbols(), _page(
                rows(self.core_boxes), rows(self.step_buttons),
                rows([self.stay_button, self.status_button, self.uninstall_button, self.over_button]))),
            Page("Results", self._symbols(), _page(
                rows([self.share_button, self.load_button, self.report_button]), rest=self.table)),
            Page("Output", self._symbols(), _page(rest=self.output)),
            Page("Settings", self._symbols(), _page(
                rows([self.time_button, self.rounds_button, self.tool_button, self.boot_button]))))

    def _symbols(self) -> tuple[SymbolButton, SymbolButton, InfoSymbol]:
        stop = SymbolButton(glyphs.stop, "Stop")
        stop.clicked.connect(lambda _checked=False: self._stop())
        self.stop_symbols.append(stop)
        again = SymbolButton(glyphs.refresh, "Refresh: read the results, the cores and the core unlock again")
        again.clicked.connect(lambda _checked=False: self.refresh())
        return stop, again, InfoSymbol(about(APP_NAME, __version__, ABOUT))

    def fill_menu(self, menu: popups.Menu) -> None:
        menu.add(glyphs.ask, "Help", lambda: popups.ask(HelpDialog(self)))

    def first(self) -> QWidget:
        """The step to do now has the focus when the window opens."""
        if self.page == STEPS and self.step_buttons[self.at].isEnabled():
            return self.step_buttons[self.at]
        return super().first()

    def open_page(self, number: int) -> None:
        super().open_page(number)
        if self.do is not None or hasattr(self, "p"):       # not while the pages are being made
            self._show_line()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.session.busy and self.job == "test" and not self.ask_user(
                "Close while a test runs?", "The attempt stops and runs again later.", "Close"):
            event.ignore()
            return
        self.session.close()
        self._tick.stop()
        self._clock.stop()
        super().closeEvent(event)

    # ------------------------------------------------------------- settings
    def _read_settings(self) -> None:
        def number(key: str, default: int, least: int, most: int) -> int:
            try:
                return min(most, max(least, int(self.settings.value(key, default))))
            except (TypeError, ValueError):
                return default
        self.time_secs = number("advanced/time", DEFAULT_TIME_SECS, MIN_TIME_SECS, 36000)
        self.rounds = number("advanced/rounds", DEFAULT_ROUNDS, MIN_ROUNDS, MAX_ROUNDS)
        saved = str(self.settings.value("advanced/load_tool", DEFAULT_LOAD_TOOL))
        self.load_tool = saved if saved in LOAD_TOOLS else DEFAULT_LOAD_TOOL
        # On by default: no restarts, and you can leave it running.
        self.same_boot = str(self.settings.value("advanced/same_boot", "true")) == "true"

    def _set(self, name: str, key: str, value: int | str | bool) -> None:
        setattr(self, name, value)
        applog.change({"time_secs": f"Load per attempt: {_load_time(self.time_secs)}", "rounds": f"Rounds: {self.rounds}",
                       "load_tool": f"Load tool: {self.load_tool}",
                       "same_boot": f"Same boot: {'on' if self.same_boot else 'off'}"}[name])
        self.settings.setValue(f"advanced/{key}", str(value).lower() if isinstance(value, bool) else value)
        self._render()

    def _menu(self, button: ActionButton, values: Sequence, now, text: Callable[..., str], name: str, key: str) -> None:
        menu = popups.Menu(self)
        for value in values:
            menu.add(glyphs.edit, text(value), lambda value=value: self._set(name, key, value), on=value == now)
        menu.open_under(button)

    def _choose_time(self) -> None:
        self._menu(self.time_button, sorted({*(minutes * 60 for minutes in MINUTES), self.time_secs}), self.time_secs,
                   _load_time, "time_secs", "time")

    def _choose_rounds(self) -> None:
        self._menu(self.rounds_button, range(MIN_ROUNDS, MAX_ROUNDS + 1), self.rounds, str, "rounds", "rounds")

    def _choose_tool(self) -> None:
        self._menu(self.tool_button, LOAD_TOOLS, self.load_tool, str, "load_tool", "load_tool")

    def _turn_boot(self) -> None:
        self._set("same_boot", "same_boot", not self.same_boot)

    def _take_run_settings(self) -> None:
        """A test that has started keeps its own load, rounds and load tool, so going on doesn't change them. The test
        asks first when you change them during a run."""
        p = self.p
        if p.started and not self.session.busy:
            self.time_secs, self.rounds = p.time_secs, p.rounds
            self.load_tool = p.load_tool if p.load_tool in LOAD_TOOLS else DEFAULT_LOAD_TOOL

    def options(self) -> BisectOptions:
        return BisectOptions(time_secs=self.time_secs, rounds=self.rounds, same_boot=self.same_boot,
                             load_tool=self.load_tool)

    # ---------------------------------------------------------------- state
    @property
    def busy(self) -> bool:
        return self.session.busy or self.unlock.busy

    @property
    def testing(self) -> bool:
        return self.session.busy and self.job == "test"

    def refresh(self) -> None:
        """Reads the test's files, the cores online and the start unlock again, and shows the step."""
        self.p = progress.load()
        self.wizard = progress.read_wizard()
        self.installed = progress.unlock_installed()
        self.online = progress.online_cores()
        self._take_run_settings()
        self.step = self._current_step()
        self._render()

    def _base(self) -> list[int]:
        """The stock cores: the run's, or the cores online now while fewer than all are."""
        if self.p.base_cores:
            return self.p.base_cores
        return self.online if 0 < len(self.online) < ALL_CORES else []

    def _new(self) -> list[int]:
        """The cores the unlock adds: the run's, or the ones missing from the stock cores."""
        if self.p.new_cores:
            return self.p.new_cores
        base = self._base()
        return [c for c in progress.CORES if c not in base] if base else []

    @property
    def unlocked(self) -> bool:
        """More cores are online now than the stock ones: the unlock is on at this start."""
        base = self._base()
        return bool(base) and len(self.online) > len(base)

    def _stock(self) -> bool:
        return self.wizard.get("phase", "") == "stock"

    def _current_step(self) -> int:
        p = self.p
        if self._stock() or self.installed:
            return 4
        if not p.started:
            return 0
        if p.phase == "control":
            return 1 if p.control != "passed" else 2
        if p.phase == "unlock-pending":
            return 3 if self.unlocked else 2
        return 3 if p.next_attempt() else 4

    def _map(self) -> list[str]:
        """The state of each of the 8 cores: on, not tested, testing, healthy, fails or random. A healthy core is on
        once the start unlock is installed and the core is online."""
        base, new = self._base(), self._new()
        if not base:
            return ["on" if c in self.online else "unknown" for c in progress.CORES]
        current = self.live.get("item", "") if self.job == "test" else ""
        states = []
        for core in progress.CORES:
            if core in new:
                if current in (f"core{core}", "combined"):
                    states.append("now")
                else:
                    state = {"good": "ok", "bad": "bad", "random": "random"}.get(
                        self.p.verdict(f"core{core}"), "wait")
                    # A healthy core the installed unlock has turned on is on, as the stock cores are.
                    states.append("on" if state == "ok" and self.installed and core in self.online else state)
            elif current == "post-control" and core == base[0]:
                states.append("now")
            elif current == "control" and core in base:
                states.append("now")
            else:
                states.append("on" if core in base else "unknown")
        return states

    def _cores_total(self) -> int:
        """The attempts of the new cores' test: a stock core, each new core alone and both together."""
        new = self._new()
        return self.options().rounds * (1 + len(new) + (1 if len(new) > 1 else 0))

    def _estimate(self, attempts: int) -> str:
        opts = self.options()
        return _minutes(attempts, opts.time_secs, opts.same_boot, opts.load_tool)

    def _unlock_boot(self) -> bool:
        """The unlock was turned on at this start, so a warm restart brings the new cores up."""
        return self.wizard.get("unlock_boot", "") == progress.boot_id()

    def _mask_missing(self) -> str:
        """Why the scan has no mask: no status, a start that didn't go through bc250acpi.efi, or a program that
        doesn't read the mask while cores.on is off."""
        status = self.board_status
        if status is None:
            return "bc250acpi.efi's status was not read. Scan again and approve Windows' administrator prompt."
        if not status.line:
            return ("This start did not go through bc250acpi.efi, so nothing read the mask. EFI Bootloader "
                    "installs it.")
        return ("This bc250acpi.efi doesn't read the mask while cores.on is off. EFI Bootloader installs a "
                "newer one.")

    @property
    def at(self) -> int:
        """The step that shows as the current one. A scan without a blocker leads on to the stock cores."""
        return STOCK if self.step == SCAN and self.scan and not self._blockers() else self.step

    def _finished(self) -> bool:
        """Nothing is left to do: all 8 cores are installed and on, or you stay at the stock cores and they are."""
        if self.step != INSTALL:
            return False
        if self._stock():
            return not self.unlocked
        return self.installed and len(self.online) == ALL_CORES

    def _blockers(self) -> list[str]:
        """What the last scan found that keeps the test from starting."""
        scan = self.scan or {}
        mask, cores, found = scan.get("mask", "-"), progress.ids(scan.get("cores", "")), []
        if mask == bisect.UNLOCKED_MASK or len(cores) == ALL_CORES:
            found.append("All 8 cores are on already, so a core unlock is active. Switch the board fully off once.")
        elif mask == "-":
            found.append(self._mask_missing())
        elif mask != bisect.STOCK_MASK:
            found.append(f"The core mask is {mask}, not 0x77. The switched-off cores are very likely defective.")
        for tool, name in (("stress-ng", "stress-ng"), ("prime95", "Prime95")):
            if self.load_tool in (tool, "both") and scan.get(tool, "-") == "-":
                found.append(f"{name} was not found. Win Quickfix installs it.")
        return found

    def _restart_needed(self) -> bool:
        return self.restart_first or (self.p.this_boot_used and not self.same_boot)

    def _switch_left(self) -> bool:
        """cores.on is still on after the unlock's start, and Install has not kept it."""
        return self.wizard.get("switch") == "on" and not self.installed and not self._unlock_boot()

    def _next(self) -> Do | None:
        """What the current step's button does now; None when there is nothing to choose there."""
        p = self.p
        if self.countdown:
            name = "Restart now" if self.countdown_action == "restart" else "Go on now"
            return Do(name, self._countdown_now, "", name)
        if self.busy:
            return None
        go_on = (Do("Restart", self._restart_and_go_on, False, "Restart, then go on") if self._restart_needed() else
                 Do("Go on", self._go_on, False, "Go on"))
        if self.step == SCAN:
            if self.at == STOCK:
                return Do("Start test", self._start_test)
            return Do("Scan again" if self.scan else "Scan", self._scan, True,
                      "Scan again" if self.scan else NOW)
        if self.step == STOCK:
            return None if p.control == "failed" else go_on
        if self.step == UNLOCK:
            if p.phase == "unlock-pending" and self._unlock_boot():
                return Do("Restart", self._restart_after_unlock, False, "Restart")
            return Do("Unlock", self._unlock, True)
        if self.step == NEW:
            if not self.unlocked:                   # a full power off undid the unlock in the middle of the test
                return Do("Unlock", self._unlock_again, True, "Unlock again")
            if self._switch_left():
                return Do("Switch off", self._switch_off, True, "Switch cores.on off")
            return Do("Start", self._start_cores) if p.phase == "unlock-pending" else go_on
        if self._stock():
            return None
        if self.installed:
            if len(self.online) < ALL_CORES and self.wizard.get("install_boot", "") == progress.boot_id():
                return Do("Restart", self._restart_only, False, "Restart")
            return None
        return Do("Install", self._install, True) if gate_check(progress.state_dir()).accepted else None

    # --------------------------------------------------------------- render
    def _render(self) -> None:
        held = self.focusWidget()
        self.do = self._next()
        for core, state, box in zip(progress.CORES, self._map(), self.core_boxes):
            word, color = CORE_LOOK.get(state, ("Wait" if core in self.online else "Off", None))
            box.set_value(word, CORE_TIPS[state], accent() if state == "now" else color)
        for number, button in enumerate(self.step_buttons):
            current = number == self.at and not self._finished()
            chosen = self.do if current else None
            button.set_colored(chosen is not None and chosen.colored)
            button.setEnabled(chosen is not None)
            button.show_state(*(self._now(number) if current else self._summary(number)))
            button.setToolTip(WHAT[number])
        p, busy = self.p, self.busy or bool(self.countdown)
        failed = p.control == "failed"
        self.stay_button.setEnabled(not busy and not self._stock() and not self.installed
                                    and (failed or self.step in (UNLOCK, INSTALL) and p.started))
        self.status_button.setEnabled(not busy)
        self.uninstall_button.setEnabled(not busy and self.installed)
        self.over_button.setEnabled(not busy and (p.started or self._stock()))
        has_results = results.has_results()
        self.share_button.setEnabled(has_results)
        self.load_button.setEnabled(not busy and not has_results)
        self.report_button.setEnabled(not busy and p.started)
        self._show_table()
        for button, text in ((self.time_button, _load_time(self.time_secs)), (self.rounds_button, str(self.rounds)),
                             (self.tool_button, self.load_tool), (self.boot_button, "On" if self.same_boot else "Off")):
            button.setText(text)
            button.setAccessibleName(f"{button.caption}, {text}")
            button.setEnabled(not busy)
        can_stop, tip = self._stoppable()
        for symbol in self.stop_symbols:
            symbol.setEnabled(can_stop)
            symbol.setToolTip(tip)
        self._show_line()
        self._keep_focus(held)

    def _keep_focus(self, held: QWidget | None) -> None:
        """What had the focus can do nothing now: the focus goes to the step, else to Stop, never to a neighbor by
        chance."""
        if not self.isVisible() or held is None or held.isEnabled():
            return
        stop = self.stop_symbols[self.page]
        step = self.step_buttons[self.at]
        if self.page == STEPS and step.isEnabled():
            step.setFocus()
        elif stop.isEnabled():
            stop.setFocus()
        else:
            self.first().setFocus()

    def _now(self, number: int) -> tuple[str, str]:
        """The caption and the frame of the current step."""
        if self.do is not None:
            return self.do.caption, accent()
        if self.testing:
            return "Testing", accent()
        if self.busy:
            return "Reading" if self._unlock_action == "scan" or self.job == "scan" else "Working", accent()
        if number == STOCK:
            return "Stopped", WARN
        if self._stock():
            return "Switch the board off", accent()
        return ("See Status" if self.installed else "Not advised"), WARN

    def _summary(self, number: int) -> tuple[str, str | None]:
        """The caption and the frame of a step that is not the current one: what came out of it."""
        if number > self.at:
            return "Later", None
        p, stock = self.p, self._stock()
        if number == STOCK and p.started:
            if p.control == "failed":
                return "Failed", WARN
            return f"{p.rounds} of {p.rounds} passed", OK
        if number == UNLOCK and stock and p.phase == "control":
            return "Not done", None
        if number == NEW and p.started:
            if p.bad() or p.random() or p.post_control == "failed":
                return "Failed", WARN
            if not p.finished:
                return "Not done", None
            return f"{p.done()} of {p.total()} passed", OK
        if number == INSTALL:
            return ("Stays at 6" if stock else "Installed"), OK
        return "Done", OK

    def _show_table(self) -> None:
        p, new = self.p, self._new()
        lines = [("control", "Stock cores", f"{len(self._base()) or 6} together", "The board, its power and its heat"),
                 ("post-control", "After the unlock", "One stock core", "Whether the core unlock itself is stable"),
                 *((f"core{core}", f"Core {core}", "Alone", "Whether this core is healthy") for core in new)]
        if len(new) > 1:
            lines.append(("combined", _first_up(_cores(new)), "Together", "Whether they are stable together"))
        running = self.live.get("item", "") if self.testing else ""
        rounds = p.rounds if p.started else self.rounds
        self.table.setRowCount(len(lines))
        for y, (item, name, cores, tells) in enumerate(lines):
            passed = len({a.round for a in p.attempts if a.item == item and a.outcome == "PASS"})
            verdict = p.verdict(item)
            result = {"good": "Passed", "bad": "Fails every time", "random": "Fails at random"}.get(verdict, "Not run")
            outcomes = sorted({a.outcome for a in p.attempts if a.item == item and a.outcome in OUTCOMES} - {"PASS"})
            tip = "\n".join(f"{outcome}: {OUTCOMES[outcome]}" for outcome in outcomes)
            for x, text in enumerate((name, cores, tells, f"{passed} of {rounds}",
                                      "Running" if item == running else result)):
                cell = self.table.item(y, x)
                if cell is None:
                    cell = QTableWidgetItem()
                    self.table.setItem(y, x, cell)
                cell.setText(text)
                cell.setToolTip(tip)
        if self.table.currentRow() < 0:
            self.table.selectRow(0)

    def _show_line(self) -> None:
        """The line at the bottom: what runs or what to do on the page Steps, and what just happened."""
        if not self.busy:
            self._clock.stop()
        running = self.busy or bool(self.countdown)
        self.hint = self._line() if self.page == STEPS or running else PAGE_HINTS[self.page]
        text = "" if running else self.note
        if text != self.said:                   # drawn at every step: the log has a note once
            self.say(text, logging.ERROR if text == self.trouble else logging.INFO)
        else:
            self.show_message()

    def _line(self) -> str:
        p = self.p
        if self.countdown:
            what = "The board restarts" if self.countdown_action == "restart" else "The next attempt starts"
            return f"{what} by itself in {self.countdown} s. Stop, the first symbol, pauses it."
        if self.testing:
            return self._live_line()
        if self.busy:
            secs = int(time.monotonic() - self._busy_since)
            if self.unlock.busy:
                return f"Approve Windows' administrator prompt when it appears. {secs} s"
            return f"{JOBS.get(self.job, 'Working')}… {secs} s"
        name = self.do.name if self.do else ""
        if self.step == SCAN:
            if self.at == STOCK:
                return f"The board is ready for the test. The stock cores take {self._estimate(self.rounds)}."
            blockers = self._blockers() if self.scan else []
            return f"{blockers[0]} Then scan again." if blockers else "Choose Scan. It reads the board and changes nothing."
        if self.step == STOCK:
            if p.control == "failed":
                bad = next(a for a in p.attempts if a.item == "control" and progress.FAIL_RE.match(a.outcome))
                return (f"Round {bad.round} of the stock cores failed: {OUTCOMES.get(bad.outcome, bad.outcome)}. Choose Stay "
                        "at 6, and check power and cooling.")
            following = p.next_attempt("control")
            return f"{name}: round {following[0] if following else p.rounds} of {p.rounds} of the stock cores is next."
        if self.step == UNLOCK:
            if name == "Restart":
                return ("The core unlock is on. Restart the board, but don't switch it off. A power off undoes the core "
                        "unlock.")
            if p.phase == "unlock-pending":
                return "The new cores did not come up. A power off undoes the core unlock. Choose Unlock again."
            return (f"The {len(self._base())} stock cores passed. Choose Unlock. The board then restarts by itself "
                    f"after {RESTART_SECS} seconds.")
        if self.step == NEW:
            if name == "Unlock":
                return "A full power off turned the new cores off. Choose Unlock again, and the test goes on after the restart."
            if name == "Switch off":
                return "Switch cores.on off first, so a full power off brings back the stock cores."
            if name == "Start":
                return (f"The test of {_cores(self._new())} takes {self._estimate(self._cores_total())}. A bad core can "
                        "freeze the board.")
            left, following = p.total() - p.done(), p.next_attempt()
            return (f"Next: round {following[0]}, {self._item(following[1])}. {left} attempts left, "
                    f"{self._estimate(left)}." if following else "")
        if self._stock():
            return ("Switch the board fully off once, then on. That puts back the stock cores." if self.unlocked else
                    "Finished. The board stays at the stock cores.")
        if self.installed:
            if len(self.online) == ALL_CORES:
                return f"Finished. The board runs all {ALL_CORES} cores at every start."
            return ("The core unlock is installed. A restart brings up the new cores." if name == "Restart" else
                    "The core unlock is installed, but not all 8 cores are on. Status says what happened at this "
                    "start.")
        if name == "Install":
            return "Every new core passed, alone and together. Install keeps all 8 cores on at every start."
        failed = [self._item(item) for item in p.items if p.verdict(item) in ("bad", "random")]
        if failed:
            return f"Failed: {', '.join(failed)}. The core unlock turns on all cores or none, so choose Stay at 6."
        reasons = gate_check(progress.state_dir()).reasons
        return f"{reasons[0]} Choose Stay at 6, or Start over." if reasons else "Choose Stay at 6, or Start over."

    def _item(self, item: str) -> str:
        """An item of the test in words."""
        if item.startswith("core"):
            return f"core {item[4:]}"
        return {"control": "the stock cores", "post-control": "one stock core",
                "combined": f"{_cores(self._new())} together"}.get(item, item)

    def _live_line(self) -> str:
        if not self.live:
            return "The test starts."
        parts = [f"Running: round {self.live.get('round', '?')} of {self.p.rounds}", self._item(self.live.get("item", "?"))]
        if "load" in self.live:
            secs, total, temp, clock = (self.live["load"].split() + ["?"] * 4)[:4]
            parts += [f"{_clock(secs)} of {_clock(total)}"]
            if temp not in ("0", "?"):          # 0: the driver's tool gave no reading
                parts.append(f"{temp} °C")
            parts.append(f"{clock} MHz")
        return ", ".join(parts) + ". You can leave it alone. A notification says when it ends."

    # -------------------------------------------------------------- actions
    def _press(self, number: int) -> None:
        if number == self.at and self.do is not None:
            applog.action(f"Step {number + 1}, {WORDS[number]}: {self.do.name}")
            self.do.slot()

    def _stoppable(self) -> tuple[bool, str]:
        if self.countdown:
            return True, "Pause the countdown"
        if self.testing:
            return True, "Stop this attempt. It runs again later."
        if not self.busy and resume.armed():
            return True, "Pause the test. The window then no longer opens after a sign-in."
        return False, "Stop"

    def _stop(self) -> None:
        if self.testing and not self.countdown:
            applog.action("Stop this attempt")
            self.session.stop()
        elif self._stoppable()[0]:
            self._pause()

    def _scan(self) -> None:
        """bc250acpi.efi's status first, for the mask, then the test's own scan."""
        self.scan = None
        self.board_status = None
        self.note = ""
        self._run_unlock("status", "scan")

    def _start_test(self) -> None:
        opts = self.options()
        how = (f"All {opts.rounds} rounds run at this start, without a restart. That takes {self._estimate(opts.rounds)}."
               if opts.same_boot else f"After each round, the board restarts by itself. That is {opts.rounds} restarts. This "
               "window opens again after each sign-in and goes on.")
        if not self.ask_user("Test the stock cores?", f"The stock cores run a CPU load. Nothing is unlocked yet. {SAVE}\n\n"
                             f"{how}\n\nAfter a freeze, turn the board off and on, and open the window. It asks what "
                             "happened.", "Start"):
            return
        progress.forget()
        self.paused = False
        if not opts.same_boot and not self._arm():
            return
        self._run_test()

    def _start_cores(self) -> None:
        if self.ask_user(f"Test {_cores(self._new())}?", "Each new core runs the load on its own, then both together.\n\nA "
                         f"bad core can freeze the board. {SAVE}\n\nAfter a freeze, switch the board off and on, and open "
                         "the window. Choose Unlock there to turn the cores on again.", "Start"):
            self._go_on()

    def _run_test(self) -> None:
        self.restart_first = False
        self.live = {}
        self._run("test", self.options().to_args())

    def _go_on(self) -> None:
        if not self.same_boot and not self._arm():
            return
        self.paused = False
        self._run_test()

    def _unlock(self) -> None:
        if not self.ask_user(f"Turn on all {ALL_CORES} cores?", "This creates the file cores.on in \\EFI\\bc250 on the EFI "
                             f"partition.\n\nThen the board restarts by itself after {RESTART_SECS} seconds. {SAVE}"
                             "\n\nThis window opens again after the sign-in and deletes cores.on. A full power off turns the "
                             f"new cores off again.\n\n{ADMIN}", "Unlock"):
            return
        self.paused = False
        self._run_unlock("cores-on", "unlock")

    def _unlock_again(self) -> None:
        """The cores went off in the middle of the test: cores.on again, then the restart."""
        if self.ask_user(f"Turn on all {ALL_CORES} cores again?", "This creates the file cores.on on the EFI partition again."
                         f"\n\nThen the board restarts by itself after {RESTART_SECS} seconds. {SAVE}\n\nThis window "
                         f"opens again after the sign-in, and the test goes on.\n\n{ADMIN}", "Unlock"):
            self._run_unlock("cores-on", "again")

    def _switch_off(self) -> None:
        self._run_unlock("cores-off", "volatile")

    def _keep_volatile(self) -> None:
        """After the unlock's start: cores.on goes again, so a full power off brings back the stock cores. Once per
        start; Switch off does it when the prompt was declined."""
        self.refresh()
        if (self._switch_left() and self.unlocked and not self.unlock.busy
                and self.wizard.get("volatile_boot", "") != progress.boot_id()):
            progress.write_wizard({"volatile_boot": progress.boot_id()})
            self.wizard = progress.read_wizard()
            self._run_unlock("cores-off", "volatile")

    def _restart_only(self) -> None:
        applog.result("The app restarts the board now.")
        if not resume.restart():
            self.note = self.trouble = "The window could not restart the board. Restart it by hand."
            self._render()

    def _arm(self) -> bool:
        """The Startup shortcut that opens the window after a sign-in; False, with a note, when Windows refused."""
        try:
            resume.arm()
        except (RuntimeError, OSError) as error:
            self.note = self.trouble = f"The window could not add its Startup shortcut: {error}"
            self._render()
            return False
        return True

    def _restart_and_go_on(self) -> None:
        if self._arm():
            self._restart_only()

    def _restart_after_unlock(self) -> None:
        if self._arm():
            self._restart_only()

    def _resume(self) -> None:
        """Opened after a sign-in by the Startup shortcut: a countdown and the next attempt, or the next step."""
        self._keep_volatile()
        if not resume.armed():
            return
        p = self.p
        work = (p.started and p.control != "failed" and p.phase in ("control", "bisect") and self.step in (1, 3)
                and (p.phase == "control" or self.unlocked) and (p.next_attempt() is not None or p.crashed))
        if not work:
            resume.disarm()
            self._render()
            self._notify_end()                      # after the restart that ended a test
            return
        self._start_countdown("go", GO_ON_SECS)

    def _pause(self) -> None:
        applog.action("Pause")
        self._tick.stop()
        self.countdown = 0
        self.paused = True
        resume.disarm()
        self.note = "Paused. Go on whenever you like."
        self._render()

    def _start_countdown(self, action: str, secs: int) -> None:
        self.countdown_action = action
        self.countdown = secs
        applog.result(f"{'The board restarts' if action == 'restart' else 'The next attempt starts'} by itself in {secs} s.")
        self._tick.start()
        self._render()

    def _on_tick(self) -> None:
        self.countdown -= 1
        if self.countdown <= 0:
            self._countdown_now()
        else:
            self._show_line()

    def _countdown_now(self) -> None:
        self._tick.stop()
        self.countdown = 0
        action, self.countdown_action = self.countdown_action, ""
        self.note = ""
        if action == "restart":
            self._restart_only()
        else:
            self._run_test()
        self._render()

    def _stay_stock(self) -> None:
        applog.action("Stay at 6 cores")
        progress.write_wizard({"phase": "stock"})
        resume.disarm()
        self.note = ""
        self.refresh()

    def _start_over(self) -> None:
        if not self.ask_user("Delete the results and start over?", "This deletes every result and log in "
                             f"{private(progress.state_dir())}.\n\nAn installed core unlock stays as it is.", "Delete"):
            return
        resume.disarm()
        progress.forget()
        self._run("reset", ["--reset"])

    def _share(self) -> None:
        """One menu with the three ways, under the button."""
        path, menu = results.pack(), popups.Menu(self)

        def way(send: Callable[[Path], str]) -> None:
            applog.action("Share the results")
            self.note = send(path)
            if self.note == share.NO_BLUETOOTH:
                self.trouble = self.note
            self._show_line()
        menu.add(glyphs.wiki, "Google Drive, in the browser", lambda: way(share.drive))
        menu.add(glyphs.save, "Copy the file", lambda: way(share.copy))
        if share.fsquirt().is_file():
            menu.add(glyphs.log, "Bluetooth, to a paired device", lambda: way(share.bluetooth))
        menu.open_under(self.share_button)

    def _load(self) -> None:
        name, _ = QFileDialog.getOpenFileName(self, "Load saved results", str(Path.home()),
                                              f"Results files ({results.FILE_PREFIX}-*{results.SUFFIX})")
        if not name or not self.ask_user("Load these results?", f"{Path(name).name}\n\nThis board's name is "
                                         f"{results.board_name()}. Results are only valid on the board that ran the test.",
                                         "Load"):
            return
        try:
            results.unpack(Path(name))
        except ValueError as exc:
            self.note = self.trouble = str(exc)
            self._render()
            return
        self.note = "The results are loaded."
        self.refresh()

    def _report(self) -> None:
        applog.action("Write the report to the Desktop")
        self._run("report", ["--status"])

    # --------------------------------------------------------------- unlock
    def _install(self) -> None:
        if not gate_check(progress.state_dir()).accepted or self.installed:
            return
        if self.ask_user(f"Keep all {ALL_CORES} cores on at every start?", "This creates the file cores.on in \\EFI\\bc250 on "
                         "the EFI partition, for good.\n\nAfter a full power off, bc250acpi.efi turns the cores on "
                         "again and restarts the board once.\n\nUninstall undoes it. The stock cores then come back after the "
                         f"next full power off.\n\n{ADMIN}", "Install"):
            self._run_unlock("cores-on", "install")

    def _uninstall(self) -> None:
        if self.ask_user("Go back to 6 cores?", "This deletes the file cores.on on the EFI partition.\n\nThe cores "
                         "stay on until the next full power off. Then the board is back at the stock cores."
                         f"\n\n{ADMIN}", "Uninstall"):
            self._run_unlock("cores-off", "uninstall")

    def _root_status(self) -> None:
        applog.action("Status")
        self._run_unlock("status", "status")

    def _run_unlock(self, action: str, purpose: str) -> None:
        """One action of install.ps1 through Windows' administrator prompt: status, cores-on or cores-off."""
        if self.unlock.busy:
            return
        self._unlock_action = purpose
        if purpose == "scan":
            self.job = "scan"
        self._log(f"> install.ps1 {action}")
        self._busy_since = time.monotonic()
        self.unlock.start(action)
        self._clock.start()
        self._render()

    def _on_unlock_declined(self, _action: str) -> None:
        self._unlock_ended("Windows' administrator prompt was declined. Nothing changed.")
    def _on_unlock_failed(self, _action: str, error: str) -> None:
        self.trouble = error
        self._unlock_ended(error)

    def _unlock_ended(self, note: str) -> None:
        purpose, self._unlock_action = self._unlock_action, ""
        if purpose == "scan":
            self.job = ""
        self.note = note
        self.refresh()

    def _on_unlock_finished(self, action: str, code: int, text: str) -> None:
        purpose, self._unlock_action = self._unlock_action, ""
        for line in text.splitlines():
            self._log(private(line))
        self._log(f"({action} finished, exit code {code})")
        if action == "status":
            self.board_status = engine.parse_status(text)
            if self.board_status is not None:
                progress.write_wizard({"switch": "on" if self.board_status.switch else "off"})
        if code:
            self.note = self.trouble = f"install.ps1 {action} failed. The page Output says why."
            if purpose == "scan":
                self.job = ""
            self.refresh()
            return
        boot = progress.boot_id()
        if action == "cores-on":
            values = {"switch": "on"}
            if purpose == "install":
                values.update(installed="1", install_boot=boot)
            else:
                values.update(unlock_boot=boot)
            progress.write_wizard(values)
            applog.change("The switch cores.on: on, " + ("for every start" if purpose == "install" else "for the test"))
        elif action == "cores-off":
            applog.change("The switch cores.on: off")
            progress.write_wizard({"switch": "off", "installed": "", "volatile_boot": boot})
        self.note = {"install": "The core unlock is installed. bc250acpi.efi turns all 8 cores on at every start.",
                     "uninstall": "The core unlock is no longer installed. A full power off puts back the stock cores.",
                     "volatile": "The app deleted cores.on. A full power off puts back the stock cores.",
                     "status": engine.explain(self.board_status),
                     }.get(purpose, "")
        if purpose == "scan":
            mask = self.board_status.mask if self.board_status is not None else ""
            self.job = ""
            self.refresh()
            self._run("scan", ["--scan", *(["--mask", mask] if mask else [])])
            return
        if purpose == "unlock":
            self.refresh()
            self._run("mark", ["--unlocked"])
            return
        self.refresh()
        if purpose == "again":
            if self._arm():
                self._start_countdown("restart", RESTART_SECS)

    # -------------------------------------------------------------- session
    def _run(self, job: str, args: list[str]) -> None:
        if self.session.busy:
            return
        self.job = job
        self.errors = []
        if job != "scan":
            self.note = ""
        self._log(f"> test {' '.join(args)}")
        applog.result(f"The core test runs: {' '.join(args)}")
        self._busy_since = time.monotonic()
        try:
            self.session.start(args)
            self._clock.start()
        except OSError as exc:
            self.job = ""
            self.note = self.trouble = f"Could not start the test: {exc}"
        self._render()

    def _log(self, text: str) -> None:
        self.output.appendPlainText(text)

    def _follow(self) -> None:
        """Reads the test's files again during a run, so the window shows the step that runs now."""
        self.p = progress.load()
        self.online = progress.online_cores()
        self.step = self._current_step()

    def _on_line(self, text: str) -> None:
        self._log(private(text))
        if text.startswith("ERROR:"):
            self.errors.append(text[6:].strip())
        if text.startswith("=== Before you start"):
            self._in_warnings, self.warnings = True, []
        elif self._in_warnings and text.startswith("- "):
            self.warnings.append(text[2:])

    def _on_notice(self, words: list[str]) -> None:
        if not words:
            return
        name, args = words[0], words[1:]
        if name == "scan" and args:
            if self.scan is None:
                self.scan = {}
            self.scan[args[0]] = " ".join(args[1:])
        elif name == "attempt":
            self.live = {"round": args[0], "item": args[1]}
            applog.result(f"Round {args[0]}, {self._item(args[1])}: the load starts.")   # the last line after a freeze
            self._follow()
        elif name == "phase":
            self.live["phase"] = args[0]
            self.live.pop("load", None)
        elif name == "load":
            self.live["load"] = " ".join(args)
        elif name == "result":
            if len(args) >= 3:
                applog.result(f"Round {args[0]}, {self._item(args[1])}: {args[2]}",
                              logging.INFO if args[2] == "PASS" else logging.WARNING)
            self._follow()
        elif name == "restart-first":
            self.restart_first = True
        elif name == "unlocked":
            self.wizard = progress.read_wizard()
        elif name == "ask":
            self._answer(args[0] if args else "question")
            return
        self._render()

    def _answer(self, question: str) -> None:
        """The test's own questions. The answer goes to its input."""
        yes = False
        if question == "restart":
            pass                                    # no: the window restarts the board itself
        elif question == "reset":
            yes = True                              # the window asked already
        elif question == "crash":
            pending = self.p.pending
            what = f"round {pending[0]}, {self._item(pending[1])}," if len(pending) >= 2 else "the last attempt"
            # The focus is on the answer that counts it as a crash: a missed crash would pass a bad core.
            yes = not self.ask_user("Did the board freeze or restart by itself?", f"{_first_up(what)} did not finish.\n\nA "
                                    "freeze, a crash or a restart by itself counts as a failure of that attempt.\n\nWhen you "
                                    "restarted the board by hand, the attempt runs again.", "I restarted it", "Yes, by itself")
        elif question == "warnings":
            self._in_warnings = False
            text = " | ".join(self.warnings)
            yes = self.wizard.get("warnings") == text
            if not yes:
                yes = self.ask_user("Go on despite these warnings?", "\n".join(self.warnings)
                                    + "\n\nYou are asked once for this test.", "Go on")
                if yes:
                    progress.write_wizard({"warnings": text})
                    self.wizard = progress.read_wizard()
        elif question == "settings":
            yes = self.ask_user("Go on with the new settings?", "You changed the load, the rounds or the load tool during the "
                                "test.\n\nThe earlier attempts still count with their old settings.", "Go on")
        else:
            self.session.send("")
            return
        self.session.send("y" if yes else "n")

    def _on_finished(self, code: int) -> None:
        job, self.job = self.job, ""
        self._log(f"(exit code {code})")
        self.refresh()
        if code != 0 and job != "report":
            self.note = ("The test stopped: " + self.errors[-1]) if self.errors else (
                f"The test stopped with exit code {code}. The page Output says why.")
            if code != 130:
                self.trouble = self.note
            if job == "scan":
                self.scan = None
            self._render()
            if job == "test" and code != 130:       # 130 is Stop, which you pressed yourself
                notify.notify("Core test stopped", self.note, self)
            return
        if job == "scan" and self.scan:
            applog.result("Scan: " + ", ".join(f"{name} {value}" for name, value in self.scan.items()) + ".")
        if job == "reset":
            applog.change("The core test's results are deleted.")
            self.scan = None
            self._render()
            return
        if job == "report":
            report = next((line for line in reversed(self.output.toPlainText().splitlines())
                           if line.startswith("Report written to")), "")
            self.note = report.replace("Report written to", "The report is in", 1) if report else ""
            self._render()
            return
        if job == "mark":
            if self.p.phase == "unlock-pending" and self._unlock_boot() and self._arm():
                self._start_countdown("restart", RESTART_SECS)
            else:
                self._render()
            return
        if job == "test":
            self.live = {}
            if self._restart_needed() and resume.armed() and not self.paused and self.p.next_attempt():
                self._start_countdown("restart", RESTART_SECS)
                return
            self._render()
            self._notify_end()
            return
        self._render()

    def _notify_end(self) -> None:
        """The notification when a test has ended: the stock cores passed or failed, or the new cores' test is
        done. Nothing while attempts are left, so a pause or an attempt in between stays quiet."""
        p = self.p
        if not p.started:
            return
        if p.control == "failed":
            bad = next(a for a in p.attempts if a.item == "control" and progress.FAIL_RE.match(a.outcome))
            self._notice("Core test stopped", f"The stock cores failed with {bad.outcome}: "
                         f"{OUTCOMES.get(bad.outcome, 'it failed')}. The window does not offer the core "
                         "unlock.")
        elif p.phase == "control" and p.control == "passed":
            self._notice("Stock cores passed", f"All {p.rounds} rounds passed. Next: Unlock, in step 3 of Win Core "
                         "Unlock.")
        elif p.finished and p.healthy:
            self._notice("Core test passed", f"{_cores(self._new()).capitalize()} passed, alone and together. "
                         "Next: Install, in step 5 of Win Core Unlock.")
        elif p.finished:
            bad = ", ".join(p.bad()) or "none"
            random = ", ".join(p.random()) or "none"
            self._notice("Core test done", f"Fails every time: {bad}. Fails at random: {random}. Advice: stay at 6 "
                         "cores, in step 5 of Win Core Unlock.")

    def _notice(self, summary: str, body: str) -> None:
        applog.result(f"{summary}. {body}")
        notify.notify(summary, body, self)
