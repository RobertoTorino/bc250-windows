# SPDX-License-Identifier: GPL-3.0-or-later
"""The one window opens offscreen in core's full-screen template and leads through the five steps: the scan, the stock
cores, the unlock and its restart, the new cores, and Install. The test runs in a fake session here: the tests see the
arguments it would get and play its events back. install.ps1's actions go to a fake runner, the cores online come
from a fake reading, and the Startup shortcut is a file in a temp folder."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from conftest import BOOT
from core_unlock import APP_NAME, engine, main_window, progress, resume, share
from core_unlock.main_window import OUTPUT, RESULTS, SETTINGS, STEPS
from core_unlock.session import ScriptSession
from bc250_core.full import marks, popups
from bc250_core.sensors import Reading

STOCK = [0, 1, 2, 4, 5, 6]                         # the owner's boards: the unlock adds 3 and 7
ALL = list(range(8))
SCAN = {"mask": "0x77", "threads": "12", "cores": "0 1 2 4 5 6", "stress-ng": "1", "prime95": "-",
        "load": "stress-ng"}
NEW_ITEMS = ["post-control", "core3", "core7", "combined"]
STATUS = """boot order:
  {7db04bcc-f3c1-11f1-a6da-de87615674ab}  \\EFI\\bc250\\bc250acpi.efi  BC-250 ACPI fix
EFI partition, \\EFI\\bc250:
this start went through: BC-250 ACPI fix
status of this start: version=0.3.0 cores=off mask=0x77>0x100 guard=0
core unlock guard: not set
"""


class Runner(QObject):
    """Stands in for engine.EngineRunner: it records each action of install.ps1, and a test answers for it."""
    finished = pyqtSignal(str, int, str)
    declined = pyqtSignal(str)
    failed = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self.actions: list[str] = []
        self.busy = False

    def start(self, action: str) -> None:
        self.actions.append(action)


@pytest.fixture
def online(monkeypatch):
    """The cores Windows runs; the stock 6 unless a test says otherwise."""
    cores = list(STOCK)
    monkeypatch.setattr(progress, "online_cores", lambda read=None: list(cores))
    return cores


@pytest.fixture
def results(online):
    """Writes the test's files where the window and the gate read them."""
    folder = progress.state_dir()
    folder.mkdir(parents=True)

    def write(phase="control", rounds=3, runs=(), this_boot=False, wizard="", new=True):
        (folder / "config").write_text(
            f"BASE_CORES=0 1 2 4 5 6\nCREATED=2026-12-10 04:34:07\nROUNDS={rounds}\nTIME=60\nLOAD_TOOL=stress-ng\n"
            f"BASE_THREADS=12\n" + ("NEW_CORES=3 7\n" if new and phase == "bisect" else "") + f"PHASE={phase}\n")
        (folder / "runs.tsv").write_text("".join(
            f"2026-12-10 04:35:08\t39\t{r}\t{item}\t0-11\t{outcome}\t0\t0\t63\t3200\t-\t60\tstress-ng\t-\n"
            for r, item, outcome in runs))
        (folder / "lastboot").write_text((BOOT if this_boot else "39") + "\n")
        if wizard:
            (folder / "tools-wizard").write_text(wizard)
        return folder
    return write


@pytest.fixture
def installed(results):
    progress.write_wizard({"switch": "on", "installed": "1"})


class Runs(list):
    pass


@pytest.fixture
def runs(monkeypatch):
    """The arguments of every test run, without running it."""
    calls = Runs()
    monkeypatch.setattr(ScriptSession, "start", lambda self, args: calls.append(list(args)))
    return calls


@pytest.fixture(autouse=True)
def startup(tmp_path, monkeypatch):
    """The Startup folder in the temp folder, and a shortcut as a plain file."""
    folder = tmp_path / "Startup"
    monkeypatch.setattr(resume, "startup_folder", lambda: folder)
    arm = resume.arm

    def make(path, program, arguments, description=""):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{program} {arguments}")
    monkeypatch.setattr(resume, "arm", lambda folder=None, make_shortcut=None: arm(folder, make))
    return folder


@pytest.fixture(autouse=True)
def notes(monkeypatch):
    """The notifications the window sends, without sending them."""
    sent = []
    monkeypatch.setattr(main_window.notify, "notify", lambda summary, body, parent=None: sent.append((summary, body)))
    return sent


@pytest.fixture
def restarts(settings_dir):
    """Same boot off: one restart per attempt."""
    from bc250_core.settings import open_settings
    settings = open_settings(main_window.INFO)
    settings.setValue("advanced/same_boot", "false")
    settings.sync()


class NoSensors:
    def read(self):
        return Reading()

    def close(self):
        pass


@pytest.fixture(autouse=True)
def no_sensors(monkeypatch):
    monkeypatch.setattr(main_window.MainWindow, "open_sensors", lambda self: NoSensors())


class Asked(list):
    """The questions the window asked, and the answer they get."""

    answer = True

    def __call__(self, question, facts, yes, no="Cancel"):
        self.append((question, facts, yes, no))
        return self.answer


@pytest.fixture
def asked():
    return Asked()


def control(outcome="PASS", rounds=3):
    return [(r, "control", outcome) for r in range(1, rounds + 1)]


def new_cores(bad=(), rounds=3, upto=None):
    attempts = [(r, item, "WHEA" if item in bad else "PASS") for r in range(1, rounds + 1) for item in NEW_ITEMS]
    return attempts[:upto] if upto is not None else attempts


def window(asked=None, **kwargs):
    kwargs.setdefault("runner", Runner())
    return main_window.MainWindow(ask=asked if asked is not None else Asked(), **kwargs)


def step(w):
    """The current step's button: its number, what it does and whether it can be chosen."""
    button = w.step_buttons[w.at]
    return w.at + 1, w.do.name if w.do else "", button.isEnabled()


def press(w):
    button = w.step_buttons[w.at]
    assert button.isEnabled()
    button.click()


def captions(w):
    return [b.caption for b in w.step_buttons]


def cores(w):
    return [box.value for box in w.core_boxes]


def line(w):
    return w.message.text()


def table(w):
    return [[w.table.item(y, x).text() for x in range(w.table.columnCount())] for y in range(w.table.rowCount())]


@pytest.fixture
def testing(monkeypatch):
    """A test runs, as far as the window can tell."""
    monkeypatch.setattr(ScriptSession, "busy", property(lambda self: True))


# --- The pages ---------------------------------------------------------------------------------------------------

def test_the_window_has_four_pages_and_eight_cores(qapp, online):
    w = window()
    assert w.windowTitle().startswith(APP_NAME)
    assert [page.name for page in w.pages] == ["Steps", "Results", "Output", "Settings"]
    assert [box.caption for box in w.core_boxes] == [f"Core {n}" for n in range(8)]
    assert [b.text() for b in w.step_buttons] == ["1  Scan", "2  Stock cores", "3  Unlock", "4  New cores",
                                                  "5  Install"]


def test_every_page_has_a_line_and_the_steps_page_says_what_to_do(qapp, online):
    w = window()
    lines = set()
    for page in (STEPS, RESULTS, OUTPUT, SETTINGS):
        w.open_page(page)
        lines.add(line(w))
    assert len(lines) == 4 and "" not in lines
    w.open_page(STEPS)
    assert line(w).startswith("Choose Scan.")


def test_the_step_to_do_has_the_focus(qapp, results):
    results(runs=control())
    w = window()
    w.resize(1280, 720)
    w.show()
    QApplication.processEvents()
    assert w.first() is w.step_buttons[2]
    w.close()


def test_the_focus_goes_to_stop_when_a_test_starts_and_back_to_the_step(qapp, results, monkeypatch):
    results(runs=control()[:1])
    w = window()
    w.resize(1280, 720)
    w.show()
    w.step_buttons[1].setFocus()
    busy = ScriptSession.busy
    monkeypatch.setattr(ScriptSession, "busy", property(lambda self: True))
    w.job = "test"
    w._render()
    assert w.focusWidget() is w.stop_symbols[STEPS]
    monkeypatch.setattr(ScriptSession, "busy", busy)
    w.job = ""
    w._render()
    assert w.focusWidget() is w.step_buttons[1]
    w.close()


def test_the_help_shows_the_tests_own_text(qapp, online):
    menu = popups.Menu(w := window())
    w.fill_menu(menu)
    assert [action.text() for action in menu.actions()] == ["Help"]
    assert main_window.HelpDialog(w).windowTitle() == "Help"


# --- Step 1 ------------------------------------------------------------------------------------------------------

def test_a_new_window_starts_at_the_scan(qapp, online, runs):
    """The scan asks install.ps1 for bc250acpi.efi's status first, for the mask, then runs the test's scan."""
    w = window()
    assert step(w) == (1, "Scan", True) and w.step_buttons[0].mark == marks.ADMINISTRATOR
    assert captions(w) == ["Do this now", "Later", "Later", "Later", "Later"]
    press(w)
    assert w.unlock.actions == ["status"] and runs == []
    w._on_unlock_finished("status", 0, STATUS)
    assert runs == [["--scan", "--mask", "0x77"]]
    assert progress.read_wizard() == {"switch": "off"}


def test_a_scan_shows_the_board_and_offers_the_test(qapp, online):
    w = window()
    w.scan = dict(SCAN)
    w._render()
    assert step(w) == (2, "Start test", True) and w.step_buttons[1].mark == marks.RISK
    assert captions(w)[:2] == ["Done", "Do this now"] and "take about 30 minutes" in line(w)
    assert cores(w) == ["On", "On", "On", "Off", "On", "On", "On", "Off"]


@pytest.mark.parametrize("key, value, says", [
    ("mask", "0xff", "an unlock is active"),
    ("mask", "0x33", "very likely defective"),
    ("stress-ng", "-", "stress-ng was not found. Win Quickfix installs it."),
])
def test_what_blocks_the_test(qapp, online, key, value, says):
    w = window()
    w.scan = dict(SCAN, **{key: value})
    w._render()
    assert says in line(w) and step(w) == (1, "Scan again", True) and not w.step_buttons[1].isEnabled()


@pytest.mark.parametrize("text, says", [
    (None, "status was not read"),
    ("", "did not go through bc250acpi.efi"),
    ("version=0.2.1 cores=off mask=0x100>0x100", "doesn't read the mask while cores.on is off"),
])
def test_without_a_mask_the_window_says_why(qapp, online, text, says):
    w = window()
    w.scan = dict(SCAN, mask="-")
    if text is not None:
        w.board_status = engine.Status(line=text)
    w._render()
    assert says in line(w) and not w.step_buttons[1].isEnabled()


def test_cores_that_could_not_be_read_say_so(qapp, online):
    online[:] = []
    assert set(cores(window())) == {"—"}


# --- Step 2 ------------------------------------------------------------------------------------------------------

def test_start_asks_once_then_tests_the_stock_cores(qapp, online, runs, asked, startup):
    w = window(asked)
    w.scan = dict(SCAN)
    w._render()
    press(w)
    assert runs == [["-t", "600", "-r", "3", "--same-boot"]] and len(asked) == 1
    assert not resume.armed(startup)                    # one start: nothing to come back for


def test_cancel_starts_nothing(qapp, online, runs, asked):
    asked.answer = False
    w = window(asked)
    w.scan = dict(SCAN)
    w._render()
    press(w)
    assert len(asked) == 1 and runs == []


def test_with_restarts_the_window_comes_back(qapp, online, runs, asked, restarts, startup):
    w = window(asked)
    w.scan = dict(SCAN)
    w._render()
    press(w)
    assert "3 restarts" in asked[0][1]
    assert runs == [["-t", "600", "-r", "3"]] and resume.armed(startup)
    assert "--resume" in resume.entry_path(startup).read_text()


def test_a_started_test_keeps_its_own_settings(qapp, results, runs):
    results(runs=control()[:1])                        # the run started with 60 s per attempt
    w = window()
    assert step(w) == (2, "Go on", True) and w.time_button.text() == "1 min"
    press(w)
    assert runs == [["-t", "60", "-r", "3", "--same-boot"]]


def test_failed_stock_cores_stop_at_step_2(qapp, results, notes):
    results(runs=[(1, "control", "WHEA")])
    w = window()
    assert step(w) == (2, "", False) and captions(w)[1] == "Stopped"
    assert "hardware error events" in line(w) and w.stay_button.isEnabled()
    w.job = "test"
    w._on_finished(0)
    assert notes and notes[-1][0] == "Core test stopped"


# --- Step 3 ------------------------------------------------------------------------------------------------------

def test_passed_stock_cores_offer_the_unlock(qapp, results, runs, asked, notes):
    results(runs=control())
    w = window(asked)
    assert step(w) == (3, "Unlock", True) and captions(w)[1] == "3 of 3 passed" and w.stay_button.isEnabled()
    w.job = "test"
    w._on_finished(0)
    assert notes[-1] == ("Stock cores passed", "All 3 rounds passed. Next: Unlock, in step 3 of Win Core Unlock.")
    press(w)
    assert w.unlock.actions == ["cores-on"] and "cores.on" in asked[0][1]


def test_after_the_unlock_the_window_records_it_and_restarts(qapp, results, runs, board, startup):
    results(runs=control())
    w = window()
    w._unlock_action = "unlock"
    w._on_unlock_finished("cores-on", 0, "")
    assert runs == [["--unlocked"]] and w.job == "mark"
    assert progress.read_wizard() == {"switch": "on", "unlock_boot": BOOT}
    results(phase="unlock-pending", runs=control())
    w._on_finished(0)
    assert w.countdown == main_window.RESTART_SECS and resume.armed(startup)
    assert line(w).startswith("The board restarts by itself in 15 s.") and step(w) == (3, "Restart now", True)
    press(w)
    assert board == [1]


def test_stop_pauses_a_countdown(qapp, results, board, startup):
    results(phase="unlock-pending", runs=control(), wizard=f"switch=on\nunlock_boot={BOOT}\n")
    resume.arm()
    w = window()
    w._start_countdown("restart", 15)
    w._on_tick()
    assert "in 14 s" in line(w) and w.stop_symbols[RESULTS].isEnabled()
    w.stop_symbols[STEPS].click()
    assert w.countdown == 0 and not w._tick.isActive() and board == [] and not resume.armed(startup)
    assert step(w) == (3, "Restart", True)


def test_the_countdown_ends_in_the_restart(qapp, results, board):
    results(phase="unlock-pending", runs=control(), wizard=f"switch=on\nunlock_boot={BOOT}\n")
    w = window()
    w._start_countdown("restart", 1)
    w._on_tick()
    assert board == [1]


def test_the_scripts_restart_question_is_answered_no(qapp, results, monkeypatch, asked):
    """The window restarts the board itself, after its countdown."""
    results(runs=control())
    w = window(asked)
    sent = []
    monkeypatch.setattr(w.session, "send", sent.append)
    w._on_notice(["ask", "restart"])
    w._on_notice(["ask", "reset"])
    assert sent == ["n", "y"] and asked == []


def test_a_paused_unlock_restart_offers_restart(qapp, results):
    results(phase="unlock-pending", runs=control(), wizard=f"switch=on\nunlock_boot={BOOT}\n")
    w = window()
    assert step(w) == (3, "Restart", True) and "don't switch it off" in line(w)


def test_cores_gone_after_a_power_off_offer_the_unlock_again(qapp, results):
    results(phase="unlock-pending", runs=control(), wizard="unlock_boot=39\n")
    w = window()
    assert step(w) == (3, "Unlock", True) and "did not come up" in line(w)


# --- Step 4 ------------------------------------------------------------------------------------------------------

def test_after_the_restart_the_window_removes_the_switch(qapp, results, online, startup):
    """cores.on goes again at the first sign-in after the unlock, so a full power off brings back the stock cores."""
    online[:] = ALL
    results(phase="unlock-pending", runs=control(), wizard="switch=on\nunlock_boot=39\n")
    w = window()
    w._keep_volatile()
    assert w.unlock.actions == ["cores-off"] and progress.read_wizard()["volatile_boot"] == BOOT
    w._keep_volatile()
    assert w.unlock.actions == ["cores-off"]                 # once per start
    w._unlock_action = "volatile"
    w._on_unlock_finished("cores-off", 0, "")
    assert progress.read_wizard()["switch"] == "off" and step(w) == (4, "Start", True)


def test_a_declined_removal_leaves_switch_off_as_the_thing_to_do(qapp, results, online):
    online[:] = ALL
    results(phase="unlock-pending", runs=control(), wizard="switch=on\nunlock_boot=39\n")
    w = window()
    w._keep_volatile()
    w._on_unlock_declined("cores-off")
    assert "declined" in line(w) and step(w) == (4, "Switch off", True)
    press(w)
    assert w.unlock.actions == ["cores-off", "cores-off"]


def test_after_the_restart_the_new_cores_are_next(qapp, results, online, runs, asked, startup):
    online[:] = ALL
    results(phase="unlock-pending", runs=control(), wizard="switch=off\n")
    resume.arm()
    w = window(asked)
    w._resume()
    assert not resume.armed(startup) and w.countdown == 0   # the window shows the next step and waits for you
    assert step(w) == (4, "Start", True)
    assert "The test of cores 3 and 7 takes about 20 minutes." in line(w)
    assert cores(w) == ["On", "On", "On", "Wait", "On", "On", "On", "Wait"]
    press(w)
    assert runs == [["-t", "60", "-r", "3", "--same-boot"]]


def test_the_new_cores_go_on_or_restart_first(qapp, results, online, runs, restarts):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(upto=4))
    w = window()
    assert step(w) == (4, "Go on", True) and line(w).startswith("Next: round 2, one stock core. 8 attempts left")
    results(phase="bisect", runs=control() + new_cores(upto=4), this_boot=True)
    assert step(window()) == (4, "Restart", True)


def test_after_a_sign_in_the_test_goes_on(qapp, results, online, runs, restarts):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(upto=4))
    resume.arm()
    w = window()
    w._resume()
    assert w.countdown == main_window.GO_ON_SECS and step(w) == (4, "Go on now", True)
    press(w)
    assert runs == [["-t", "60", "-r", "3"]]


def test_a_power_off_during_the_test_turns_the_cores_on_again(qapp, results, asked, online, startup):
    results(phase="bisect", runs=control() + new_cores(upto=4))
    resume.arm()
    w = window(asked)
    w._resume()
    assert w.countdown == 0 and step(w) == (4, "Unlock", True) and "full power off" in line(w)
    press(w)
    assert w.unlock.actions == ["cores-on"]
    w._on_unlock_finished("cores-on", 0, "")
    assert w.countdown == main_window.RESTART_SECS and resume.armed(startup)


# --- Step 5 ------------------------------------------------------------------------------------------------------

def test_healthy_cores_can_be_installed(qapp, results, online, asked, notes):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores())
    w = window(asked)
    assert step(w) == (5, "Install", True) and w.step_buttons[4].mark == marks.BOARD
    assert captions(w)[3] == "12 of 12 passed" and cores(w)[3] == cores(w)[7] == "Healthy"
    w.job = "test"
    w._on_finished(0)
    assert notes[-1][0] == "Core test passed" and "Install, in step 5" in notes[-1][1]
    press(w)
    assert w.unlock.actions == ["cores-on"]
    w._on_unlock_finished("cores-on", 0, "")
    assert progress.unlock_installed() and captions(w)[4] == "Installed"


def test_installed_with_all_cores_on_is_finished(qapp, results, online, installed):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores())
    w = window()
    assert "runs all 8 cores at every start" in line(w)
    assert captions(w) == ["Done", "3 of 3 passed", "Done", "12 of 12 passed", "Installed"]
    assert not any(b.isEnabled() for b in w.step_buttons)
    assert w.uninstall_button.isEnabled() and w.status_button.isEnabled() and w.over_button.isEnabled()
    assert cores(w) == ["On"] * 8                           # the two unlocked cores are on now, not only healthy
    w._unlock_action = "status"
    w._on_unlock_finished("status", 0, STATUS.replace("cores=off", "cores=already"))
    assert line(w).startswith("bc250acpi.efi: Unlocked.")


def test_uninstall_removes_the_switch(qapp, results, online, installed, asked):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores())
    w = window(asked)
    w.uninstall_button.click()
    assert w.unlock.actions == ["cores-off"] and len(asked) == 1
    w._on_unlock_finished("cores-off", 0, "")
    assert not progress.unlock_installed()


def test_a_failing_core_advises_the_stock_cores(qapp, results, online, notes):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(bad=("core7",)))
    w = window()
    assert step(w) == (5, "", False) and captions(w)[3:] == ["Failed", "Not advised"]
    assert line(w).startswith("Failed: core 7.") and w.stay_button.isEnabled()
    assert cores(w)[3] == "Healthy" and cores(w)[7] == "Fails"
    w.job = "test"
    w._on_finished(0)
    assert notes[-1][0] == "Core test done" and "core7" in notes[-1][1]


def test_install_never_runs_with_a_failed_core(qapp, results, online, asked):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(bad=("core7",)))
    w = window(asked)
    w._install()
    assert w.unlock.actions == [] and asked == []


def test_staying_stock_needs_a_power_off_then_is_finished(qapp, results, online):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(bad=("core7",)))
    w = window()
    w.stay_button.click()
    assert not w._finished() and "Switch the board fully off once" in line(w)
    online[:] = STOCK
    w.refresh()
    assert w._finished() and "stays at the stock cores" in line(w) and captions(w)[4] == "Stays at 6"


def test_start_over_asks_then_deletes(qapp, results, runs, asked):
    results(runs=control())
    w = window(asked)
    asked.answer = False
    w.over_button.click()
    assert runs == []
    asked.answer = True
    w.over_button.click()
    assert runs == [["--reset"]]


# --- The results and the test's own events -----------------------------------------------------------------------

def test_the_results_name_every_test(qapp, results, online):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(bad=("core7",)))
    rows = table(window())
    assert [(row[0], row[3], row[4]) for row in rows] == [
        ("Stock cores", "3 of 3", "Passed"), ("After the unlock", "3 of 3", "Passed"), ("Core 3", "3 of 3", "Passed"),
        ("Core 7", "0 of 3", "Fails every time"), ("Cores 3 and 7", "3 of 3", "Passed")]
    assert rows[0][1] == "6 together"


def test_the_tests_questions(qapp, results, monkeypatch, asked):
    results(phase="bisect", runs=control())
    w = window(asked)
    sent = []
    monkeypatch.setattr(w.session, "send", sent.append)
    asked.answer = False
    for question in ("reset", "settings", "something"):
        w._on_notice(["ask", question])
    assert sent == ["y", "n", ""]


def test_a_freeze_counts_unless_you_restarted_the_board(qapp, results, monkeypatch, asked):
    """The button with the focus, and Escape, record the crash: a missed crash would pass a bad core."""
    results(phase="bisect", runs=control())
    w = window(asked)
    sent = []
    monkeypatch.setattr(w.session, "send", sent.append)
    asked.answer = False
    w._on_notice(["ask", "crash"])
    asked.answer = True
    w._on_notice(["ask", "crash"])
    assert sent == ["y", "n"] and asked[0][2:] == ("I restarted it", "Yes, by itself")


def test_accepted_warnings_are_asked_once(qapp, results, monkeypatch, asked):
    results(runs=control()[:1])
    w = window(asked)
    sent = []
    monkeypatch.setattr(w.session, "send", sent.append)
    for _ in range(2):
        w._on_line("=== Before you start ===")
        w._on_line("- The system is busy (4 threads at full load).")
        w._on_notice(["ask", "warnings"])
    assert sent == ["y", "y"] and len(asked) == 1 and "The system is busy" in asked[0][1]


def test_the_live_attempt(qapp, results, online, testing):
    online[:] = ALL
    results(phase="bisect", runs=control())
    w = window()
    w.job = "test"
    w._on_notice(["attempt", "1", "core3", "6,7"])
    w._on_notice(["phase", "stress-ng"])
    w._on_notice(["load", "40", "60", "63", "3200"])
    assert line(w).startswith("Running: round 1 of 3, core 3, 0:40 of 1:00, 63 °C, 3200 MHz.")
    w._on_notice(["load", "45", "60", "0", "3200"])             # no reading: no temperature
    assert line(w).startswith("Running: round 1 of 3, core 3, 0:45 of 1:00, 3200 MHz.")
    assert cores(w)[3] == "Testing" and cores(w)[7] == "Wait" and captions(w)[3] == "Testing"
    assert table(w)[2][4] == "Running"
    assert not any(b.isEnabled() for b in (*w.step_buttons, w.stay_button, w.status_button, w.over_button,
                                           w.time_button, w.load_button))
    assert all(symbol.isEnabled() for symbol in w.stop_symbols)


def test_stop_ends_the_attempt(qapp, results, testing, monkeypatch):
    results(runs=control()[:1])
    w = window()
    w.job = "test"
    w._render()
    stopped = []
    monkeypatch.setattr(w.session, "stop", lambda: stopped.append(1))
    w.stop_symbols[OUTPUT].click()
    assert stopped == [1]


def test_quiet_between_attempts(qapp, results, online, runs, notes):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(upto=4))
    w = window()
    w.job = "test"
    w._on_finished(0)
    w.job = "test"
    w._on_finished(130)                                 # Stop, pressed yourself
    assert notes == []


def test_closing_during_a_test_asks(qapp, results, asked, testing, monkeypatch):
    results(runs=control()[:1])
    w = window(asked)
    w.job = "test"
    ended = []
    monkeypatch.setattr(w.session, "close", lambda: ended.append(1))
    asked.answer = False
    assert not w.close() and ended == []
    asked.answer = True
    assert w.close() and ended == [1]


def test_the_output_page_shows_what_runs(qapp, online):
    w = window()
    w._on_line("a line of the test")
    assert "a line of the test" in w.output.toPlainText()


# --- The settings ------------------------------------------------------------------------------------------------

def test_the_settings_are_kept(qapp, online):
    w = window()
    assert [b.text() for b in (w.time_button, w.rounds_button, w.tool_button, w.boot_button)] == [
        "10 min", "3", "stress-ng", "On"]
    w.boot_button.click()
    w._set("rounds", "rounds", 5)
    w._set("time_secs", "time", 1200)
    w._set("load_tool", "load_tool", "both")
    w.close()
    again = window()
    assert again.options().to_args() == ["-t", "1200", "-r", "5", "--load", "both"]
    assert again.boot_button.text() == "Off"


def test_a_setting_is_chosen_from_a_menu(qapp, online, monkeypatch):
    w = window()
    menus = []
    monkeypatch.setattr(popups.Menu, "open_under", lambda self, button: menus.append(self))
    w.time_button.click()
    entries = {action.text(): action for action in menus[0].actions()}
    assert entries["10 min"].isChecked() and not entries["20 min"].isChecked()
    entries["20 min"].trigger()
    assert w.time_secs == 1200 and w.time_button.text() == "20 min"


def test_a_broken_setting_falls_back(qapp, online):
    w = window()
    w.settings.setValue("advanced/time", "ten")
    w.settings.setValue("advanced/load_tool", "nothing")
    w._read_settings()
    assert w.time_secs == main_window.DEFAULT_TIME_SECS and w.load_tool == main_window.DEFAULT_LOAD_TOOL


# --- The whole way -----------------------------------------------------------------------------------------------

def test_all_cores_on_without_results_opens(qapp, online):
    """All 8 cores on and no results, as after Start over with the unlock installed: the window opens."""
    online[:] = ALL
    assert cores(window()) == ["On"] * 8


def test_every_step_has_one_thing_to_do(qapp, results, online):
    """Only the current step's button can be chosen."""
    for setup in ("stock", "unlock", "cores", "install"):
        online[:] = ALL if setup in ("cores", "install") else STOCK
        if setup == "stock":
            results(runs=control()[:1])
        elif setup == "unlock":
            results(runs=control())
        elif setup == "cores":
            results(phase="unlock-pending", runs=control())
        else:
            results(phase="bisect", runs=control() + new_cores())
        w = window()
        assert [n for n, b in enumerate(w.step_buttons) if b.isEnabled()] == [w.at], setup


def test_share_and_load(qapp, online, runs, asked, monkeypatch, tmp_path):
    """No results: Share is off and Load is on. Load puts a shared file back, and the window goes on where the test
    stood. Share writes the file and offers the ways to send it."""
    from core_unlock import results as results_file
    w = window(asked)
    assert w.load_button.isEnabled() and not w.share_button.isEnabled()
    other = tmp_path / "other"
    other.mkdir()
    (other / "config").write_text("BASE_CORES=0 1 2 4 5 6\nROUNDS=3\nTIME=60\nLOAD_TOOL=stress-ng\n"
                                  "BASE_THREADS=12\nNEW_CORES=3 7\nPHASE=bisect\n")
    (other / "runs.tsv").write_text("".join(
        f"2026-12-10 04:35:08\t39\t{r}\t{item}\t0-11\t{outcome}\t0\t0\t63\t3200\t-\t60\tstress-ng\t-\n"
        for r, item, outcome in control() + new_cores()))
    (other / "lastboot").write_text(BOOT + "\n")
    path = results_file.pack(other, tmp_path / "out")
    monkeypatch.setattr(main_window.QFileDialog, "getOpenFileName", lambda *a, **k: (str(path), ""))
    online[:] = ALL
    w.load_button.click()
    folder = progress.state_dir()
    assert step(w) == (5, "Install", True) and w.share_button.isEnabled() and not w.load_button.isEnabled()
    assert not (folder / "lastboot").exists()                        # tied to the start it ran in

    menus, sent = [], []
    monkeypatch.setattr(popups.Menu, "open_under", lambda self, button: menus.append(self))
    monkeypatch.setattr(share, "copy", lambda file: sent.append(file) or share.COPIED)
    w.share_button.click()
    entry = next(action for action in menus[0].actions() if action.text() == "Copy the file")
    entry.trigger()
    assert sent == [results_file.share_dir() / results_file.file_name()] and sent[0].is_file()
    assert line(w) == share.COPIED


def test_a_damaged_file_loads_nothing(qapp, online, asked, monkeypatch, tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{}")
    monkeypatch.setattr(main_window.QFileDialog, "getOpenFileName", lambda *a, **k: (str(bad), ""))
    w = window(asked)
    w.load_button.click()
    assert not w.p.started and w.note and w.load_button.isEnabled()
