# SPDX-License-Identifier: GPL-3.0-or-later
"""The one window opens offscreen with the suite's header and leads through the five steps: the scan, the stock cores,
the unlock and its restart, the new cores, and Install. The test runs in a fake session here: the tests see the
arguments it would get and play its events back. install.ps1's actions go to a fake runner, the cores online come
from a fake reading, and the Startup shortcut is a file in a temp folder."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QLabel, QMessageBox

from conftest import BOOT
from core_unlock import APP_NAME, main_window, progress, resume
from core_unlock.session import ScriptSession
from bc250_core.widgets import ActionPill, ShareButton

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
    from PyQt6.QtCore import QSettings
    QSettings().setValue("advanced/same_boot", "false")


@pytest.fixture
def yes(monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)


def control(outcome="PASS", rounds=3):
    return [(r, "control", outcome) for r in range(1, rounds + 1)]


def new_cores(bad=(), rounds=3, upto=None):
    attempts = [(r, item, "WHEA" if item in bad else "PASS") for r in range(1, rounds + 1) for item in NEW_ITEMS]
    return attempts[:upto] if upto is not None else attempts


def window(**kwargs):
    kwargs.setdefault("runner", Runner())
    return main_window.MainWindow(**kwargs)


def pills(w):
    return [p.text() for p in w.actions]


def primary(w):
    return [p.text() for p in w.actions if getattr(p, "primary", False)]


def test_the_suite_header(qapp, results):
    w = window()
    assert w.windowTitle().startswith(APP_NAME)
    assert [b.caption.text() for b in w.boxes] == ["Cores on now", "Boot unlock", "Attempts done", "Test"]
    assert [r.title.text() for r in w.step_boxes] == [
        "Step 1 · Scan", "Step 2 · Test the stock cores", "Step 3 · Unlock and restart",
        "Step 4 · Test the new cores", "Step 5 · Install"]


def test_a_new_window_starts_at_the_scan(qapp, online, runs):
    """The scan asks install.ps1 for bc250acpi.efi's status first, for the mask, then runs the test's scan."""
    w = window()
    assert w.step == 0 and primary(w) == ["Scan"] and w.cores_box.value.text() == "6 of 8"
    w.pill("Scan").click()
    assert w.unlock.actions == ["status"] and runs == []
    w._on_unlock_finished("status", 0, STATUS)
    assert runs == [["--scan", "--mask", "0x77"]]
    assert progress.read_wizard() == {"switch": "off"}


def test_a_scan_shows_the_board_and_offers_the_test(qapp, online):
    w = window()
    w.scan = dict(SCAN)
    w._render()
    assert "6 of 8 cores are on. Cores 3 and 7 are switched off." in w.text.text()
    assert "<b>0x77</b>" in w.text.text() and primary(w) == ["Start test"]
    assert w.core_map.states == ["on", "on", "on", "wait", "on", "on", "on", "wait"]


@pytest.mark.parametrize("key, value, says", [
    ("mask", "0xff", "an unlock is active"),
    ("mask", "0x33", "very likely defective"),
    ("stress-ng", "-", "stress-ng was not found. Win Quickfix installs it."),
])
def test_what_blocks_the_test(qapp, online, key, value, says):
    w = window()
    w.scan = dict(SCAN, **{key: value})
    w._render()
    assert says in w.text.text() and not w.pill("Start test").isEnabled()


@pytest.mark.parametrize("line, says", [
    (None, "status was not read"),
    ("", "did not go through bc250acpi.efi"),
    ("version=0.2.1 cores=off mask=0x100>0x100", "doesn't read the mask while cores.on is off"),
])
def test_without_a_mask_the_window_says_why(qapp, online, line, says):
    from core_unlock import engine
    w = window()
    w.scan = dict(SCAN, mask="-")
    if line is not None:
        w.status = engine.Status(line=line)
    w._render()
    assert says in w.text.text() and not w.pill("Start test").isEnabled()


def test_start_asks_once_then_tests_the_stock_cores(qapp, online, runs, yes, startup):
    w = window()
    w.scan = dict(SCAN)
    w._render()
    w.pill("Start test").click()
    assert runs == [["-t", "600", "-r", "3", "--same-boot"]]
    assert not resume.armed(startup)                    # one start: nothing to come back for


def test_with_restarts_the_window_comes_back(qapp, online, runs, yes, restarts, startup):
    w = window()
    w.scan = dict(SCAN)
    w._render()
    w.pill("Start test").click()
    assert runs == [["-t", "600", "-r", "3"]] and resume.armed(startup)
    assert "--resume" in resume.entry_path(startup).read_text()


def test_a_started_test_keeps_its_own_settings(qapp, results, runs):
    results(runs=control()[:1])                        # the run started with 60 s per attempt
    w = window()
    assert w.step == 1 and w.time_spin.value() == 60
    w.pill("Go on").click()
    assert runs == [["-t", "60", "-r", "3", "--same-boot"]]


def test_failed_stock_cores_stop_at_step_2(qapp, results, notes):
    results(runs=[(1, "control", "WHEA")])
    w = window()
    assert w.step == 1 and w.step_boxes[1].caption.text() == "Stopped"
    assert "hardware error events" in w.text.text() and primary(w) == ["Stay at 6"]
    w.job = "test"
    w._on_finished(0)
    assert notes and notes[-1][0] == "Core test stopped"


def test_passed_stock_cores_offer_the_unlock(qapp, results, runs, yes, notes):
    results(runs=control())
    w = window()
    assert w.step == 2 and primary(w) == ["Unlock"] and w.state_box.value.text() == "Ready"
    w.job = "test"
    w._on_finished(0)
    assert notes[-1] == ("Stock cores passed", "All 3 rounds passed. Next: Unlock, in step 3 of Win Core Unlock.")
    w.pill("Unlock").click()
    assert w.unlock.actions == ["cores-on"]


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
    assert "restarts by itself" in w.todo.text() and primary(w) == ["Restart now"]
    w.pill("Restart now").click()
    assert board == [1]


def test_the_scripts_restart_question_is_answered_no(qapp, results, monkeypatch):
    """The window restarts the board itself, after its countdown."""
    results(runs=control())
    w = window()
    sent = []
    monkeypatch.setattr(w.session, "send", sent.append)
    w._on_notice(["ask", "restart"])
    w._on_notice(["ask", "reset"])
    assert sent == ["n", "y"]


def test_a_paused_unlock_restart_offers_restart(qapp, results):
    results(phase="unlock-pending", runs=control(), wizard=f"switch=on\nunlock_boot={BOOT}\n")
    w = window()
    assert w.step == 2 and primary(w) == ["Restart"]
    assert "Restart, don't switch off." in w.text.text()


def test_cores_gone_after_a_power_off_offer_the_unlock_again(qapp, results):
    results(phase="unlock-pending", runs=control(), wizard="unlock_boot=39\n")
    w = window()
    assert w.step == 2 and primary(w) == ["Unlock"]
    assert "did not come up" in w.text.text()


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
    assert progress.read_wizard()["switch"] == "off" and w.pill("Switch off") is None


def test_a_declined_removal_leaves_switch_off_as_the_thing_to_do(qapp, results, online):
    online[:] = ALL
    results(phase="unlock-pending", runs=control(), wizard="switch=on\nunlock_boot=39\n")
    w = window()
    w._keep_volatile()
    w._on_unlock_declined("cores-off")
    assert "declined" in w.hint.text() and primary(w) == ["Switch off"]


def test_after_the_restart_the_new_cores_are_next(qapp, results, online, runs, yes, startup):
    online[:] = ALL
    results(phase="unlock-pending", runs=control(), wizard="switch=off\n")
    resume.arm()
    w = window()
    w._resume()
    assert not resume.armed(startup) and w.countdown == 0   # the window shows the next step and waits for you
    assert w.step == 3 and primary(w) == ["Start"]
    assert "The test of cores 3 and 7 takes about 20 minutes." in w.todo.text()
    assert w.count_box.value.text() == "0 of 12" and w.state_box.value.text() == "Ready"
    assert w.cores_box.value.text() == "8 of 8"
    assert w.core_map.states == ["on", "on", "on", "wait", "on", "on", "on", "wait"]
    w.pill("Start").click()
    assert runs == [["-t", "60", "-r", "3", "--same-boot"]]


def test_the_new_cores_go_on_or_restart_first(qapp, results, online, runs, restarts):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(upto=4))
    w = window()
    assert w.step == 3 and primary(w) == ["Go on"] and w.next_label.text() == "Next: round 2, post-control."
    results(phase="bisect", runs=control() + new_cores(upto=4), this_boot=True)
    assert window().pill("Restart") is not None


def test_after_a_sign_in_the_test_goes_on(qapp, results, online, runs, restarts):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(upto=4))
    resume.arm()
    w = window()
    w._resume()
    assert w.countdown == main_window.GO_ON_SECS
    w.pill("Go on now").click()
    assert runs == [["-t", "60", "-r", "3"]]


def test_a_power_off_during_the_test_turns_the_cores_on_again(qapp, results, yes, online, startup):
    results(phase="bisect", runs=control() + new_cores(upto=4))
    resume.arm()
    w = window()
    w._resume()
    assert w.countdown == 0 and primary(w) == ["Unlock"] and "full power off" in w.text.text()
    w.pill("Unlock").click()
    assert w.unlock.actions == ["cores-on"]
    w._on_unlock_finished("cores-on", 0, "")
    assert w.countdown == main_window.RESTART_SECS and resume.armed(startup)


def test_healthy_cores_can_be_installed(qapp, results, online, yes, notes):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores())
    w = window()
    assert w.step == 4 and primary(w) == ["Install"]
    w.job = "test"
    w._on_finished(0)
    assert notes[-1][0] == "Core test passed" and "Install, in step 5" in notes[-1][1]
    w.pill("Install").click()
    assert w.unlock.actions == ["cores-on"]
    w._on_unlock_finished("cores-on", 0, "")
    assert progress.unlock_installed() and w.boot_box.value.text() == "Installed"


def test_installed_with_all_cores_on_is_finished(qapp, results, online, installed):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores())
    w = window()
    assert w.finished_bar.isVisibleTo(w) and "runs all 8 cores at every start" in w.finished_bar.text()
    assert all(r.caption.text() == "Done" for r in w.step_boxes)
    assert w.boot_box.value.text() == "Installed" and pills(w) == ["Uninstall", "Status", "Start over"]
    assert w.core_map.states == ["on"] * 8                  # the two unlocked cores are on now, not only healthy
    w._unlock_action = "status"
    w.status = None
    w._on_unlock_finished("status", 0, STATUS.replace("cores=off", "cores=already"))
    assert w.hint.text().startswith("bc250acpi.efi: Unlocked.")


def test_uninstall_removes_the_switch(qapp, results, online, installed, yes):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores())
    w = window()
    w.pill("Uninstall").click()
    assert w.unlock.actions == ["cores-off"]
    w._on_unlock_finished("cores-off", 0, "")
    assert not progress.unlock_installed()


def test_a_failing_core_advises_the_stock_cores(qapp, results, online, notes):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(bad=("core7",)))
    w = window()
    assert w.step == 4 and primary(w) == ["Stay at 6"] and "Failed every time: core7" in w.text.text()
    assert w.core_map.states[3] == "ok" and w.core_map.states[7] == "bad"
    w.job = "test"
    w._on_finished(0)
    assert notes[-1][0] == "Core test done" and "core7" in notes[-1][1]


def test_staying_stock_needs_a_power_off_then_is_finished(qapp, results, online, yes):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(bad=("core7",)))
    w = window()
    w.pill("Stay at 6").click()
    assert not w.finished_bar.isVisibleTo(w) and "Switch the board fully off once" in w.todo.text()
    online[:] = STOCK
    w.refresh()
    assert w.finished_bar.isVisibleTo(w) and "stays at the stock cores" in w.finished_bar.text()


def test_the_rows_say_what_came_out(qapp, results, online):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores())
    w = window()
    lines = [r.line.text() for r in w.step_boxes[:4]]
    assert lines == ["6 of 8 cores were on. Cores 3 and 7 were switched off.",
                     "Passed 3 of 3 rounds on the 6 stock cores.", "Cores 3 and 7 came on with the unlock.",
                     "Cores 3 and 7 passed, alone and together."]


def test_the_tests_questions(qapp, results, monkeypatch):
    results(phase="bisect", runs=control())
    w = window()
    sent = []
    monkeypatch.setattr(w.session, "send", sent.append)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    for question in ("reset", "crash", "settings", "something"):
        w._on_notice(["ask", question])
    assert sent == ["y", "n", "n", ""]


def test_accepted_warnings_are_asked_once(qapp, results, monkeypatch):
    results(runs=control()[:1])
    w = window()
    sent, asked = [], []
    monkeypatch.setattr(w.session, "send", sent.append)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: asked.append(1) or QMessageBox.StandardButton.Yes)
    for _ in range(2):
        w._on_line("=== Before you start ===")
        w._on_line("- The system is busy (4 threads at full load).")
        w._on_notice(["ask", "warnings"])
    assert sent == ["y", "y"] and asked == [1]


def test_the_live_attempt(qapp, results, online):
    online[:] = ALL
    results(phase="bisect", runs=control())
    w = window()
    w.job = "test"
    busy = type(w.session).busy
    try:
        type(w.session).busy = property(lambda self: True)
        w._on_notice(["attempt", "1", "core3", "6,7"])
        w._on_notice(["phase", "stress-ng"])
        w._on_notice(["load", "40", "60", "63", "3200"])
        assert w.hint.text() == "Now: round 1, core3 · stress-ng 40 of 60 s · 63 °C · 3200 MHz"
        assert w.core_map.states[3] == "now" and w.core_map.states[7] == "wait"
        assert "Nothing to do. The test runs by itself" in w.todo.text() and pills(w) == ["Stop"]
        assert w.step_boxes[3].caption.text() == "Running"
    finally:
        type(w.session).busy = busy


def test_quiet_between_attempts(qapp, results, online, runs, notes):
    online[:] = ALL
    results(phase="bisect", runs=control() + new_cores(upto=4))
    w = window()
    w.job = "test"
    w._on_finished(0)
    w.job = "test"
    w._on_finished(130)                                 # Stop, pressed yourself
    assert notes == []


def test_the_window_never_opens_higher_than_the_screen(qapp, results, monkeypatch):
    monkeypatch.setattr(main_window.MainWindow, "_room", lambda self: 500)
    w = window()
    assert w.height() <= 500
    w.show_details(True)
    w.show_advanced(True)
    assert w.height() <= 500 and w.body.sizeHint().height() > 500  # the page scrolls instead


def test_details_and_advanced_are_pills_on_the_actions_row(qapp, results):
    """Under the name they say Show or Hide."""
    w = window()
    assert not [label for label in w.findChildren(QLabel) if label.text() == "Other actions"]
    assert isinstance(w.details_button, ActionPill) and isinstance(w.advanced_button, ActionPill)
    assert w.details_button.caption.text() == w.advanced_button.caption.text() == "Show"
    w.details_button.click()
    assert w.output.isVisibleTo(w) and w.details_button.caption.text() == "Hide"
    w.advanced_button.click()
    assert w.advanced.isVisibleTo(w) and w.advanced_button.caption.text() == "Hide"


def test_the_window_opens_at_its_width_and_fits_its_page_once_shown(qapp, results, monkeypatch):
    monkeypatch.setattr(main_window.MainWindow, "_room", lambda self: 5000)
    w = window()
    w.resize(1200, 300)
    w.close()                                                   # saves the wider geometry
    w = window()
    w.show()
    qapp.processEvents()
    assert w.width() == main_window.WIDTH
    assert w.height() == w.body.sizeHint().height() + 2
    w.close()


def test_all_cores_on_without_results_opens(qapp, online):
    """All 8 cores on and no results, as after Start over with the unlock installed: the window opens."""
    online[:] = ALL
    w = window()
    assert w.cores_box.value.text() == "8 of 8"


def test_every_step_has_one_thing_to_do(qapp, results, online):
    """The current step's row names one thing to do, and its pill sits on that row."""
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
        assert len(primary(w)) == 1 and w.step_boxes[w.step].slot.count() == 1, setup


def test_share_and_load(qapp, online, runs, yes, monkeypatch, tmp_path):
    """No results: the share symbol is off and step 1 offers Load. Load puts a shared file back, and the window goes
    on where the test stood. Share writes the file and opens the share window."""
    from core_unlock import results as results_file
    w = window()
    assert isinstance(w.share_button, ShareButton) and not w.share_button.isEnabled()
    assert w.pill("Load") is not None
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
    w.pill("Load").click()
    folder = progress.state_dir()
    assert w.step == 4 and primary(w) == ["Install"] and w.share_button.isEnabled()
    assert w.pill("Load") is None
    assert not (folder / "lastboot").exists()                        # tied to the start it ran in

    shown = []
    monkeypatch.setattr(main_window.ShareDialog, "show", lambda self: shown.append(self.path))
    w.share_button.click()
    assert shown == [results_file.share_dir() / results_file.file_name()] and shown[0].is_file()
