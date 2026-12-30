# SPDX-License-Identifier: GPL-3.0-or-later
"""The window offscreen: core's template with the pages ACPI fix and Start log. The boxes, the buttons and the hint
follow the tables of this start and the status that was read. An action asks first and runs only on a yes. No action
runs for real: the runner is a stand-in."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from bc250_core.full import marks
from bc250_core.full.pages import PagedWindow
from bc250_core.sensors import Reading

from efi_bootloader import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__
from efi_bootloader import main_window as mw
from efi_bootloader.main_window import MainWindow

from test_engine import HUNG, KEPT, PLAIN, TESTED

TABLES = ["SSD1\\BC250_\\BC250PM_", "SSD2\\BC250_\\BC250STB"]


class FakeRunner(QObject):
    finished = pyqtSignal(str, int, str)
    declined = pyqtSignal(str)
    failed = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self.started: list[str] = []
        self.busy = False

    def start(self, action: str) -> None:
        self.started.append(action)
        self.busy = True

    def end(self, code: int, text: str) -> None:
        self.busy = False
        self.finished.emit(self.started[-1], code, text)


class Sensors:
    def read(self):
        return Reading()

    def close(self):
        pass


class Asked:
    """The questions, answered without a window: each gets *reply*."""

    def __init__(self):
        self.reply = True
        self.questions: list[str] = []

    def __call__(self, question: str, facts: str, yes: str) -> bool:
        self.questions.append(question)
        return self.reply


@pytest.fixture
def made(qapp, monkeypatch):
    monkeypatch.setattr(MainWindow, "open_sensors", lambda _self: Sensors())
    windows: list[MainWindow] = []

    def make(tables=(), on_board=True, modded="") -> MainWindow:
        window = MainWindow(FakeRunner(), tables=lambda: list(tables), on_board=lambda: on_board, ask=Asked(),
                            modded=lambda: modded)
        window.resize(1280, 720)
        window.show()
        windows.append(window)
        return window
    yield make
    for window in windows:
        window.close()
    while QApplication.overrideCursor() is not None:
        QApplication.restoreOverrideCursor()


def read(window: MainWindow, text: str) -> None:
    window.status_button.click()
    window.runner.end(0, text)


def values(*boxes) -> list[str]:
    return [box.value for box in boxes]


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_window_is_the_suites_template_and_opening_it_asks_for_no_administrator(made):
    window = made()
    assert isinstance(window, PagedWindow) and window.windowTitle() == APP_NAME == "EFI Bootloader"
    assert [page.name for page in window.pages] == ["ACPI fix", "Start log"]
    assert [(button.text(), button.caption) for button in window.buttons.values()] == [
        ("Test", "Next start only"), ("Keep", "Every start"), ("Remove", "Undo"), ("Status", "Reads the board")]
    assert [button.mark for button in window.buttons.values()] == [marks.BOARD] * 3 + [marks.ADMINISTRATOR]
    window.pages[0].symbols[0].click()
    window.open_page(1)
    window.grab()
    assert window.runner.started == [] and window.ask_user.questions == []


def test_the_first_box_shows_whether_windows_loaded_the_fixs_tables(made):
    assert made().fix_box.value == "Not active"
    box = made(TABLES).fix_box
    assert box.value == "Active" and box.color == mw.OK and "SSD1\\BC250_\\BC250PM_" in box.toolTip()


def test_before_a_status_keep_is_off_and_the_rest_is_on(made):
    window = made()
    assert values(window.entry_box, window.steps_box, window.idle_box) == ["—"] * 3
    assert [button.isEnabled() for button in window.buttons.values()] == [True, False, True, True]
    assert window.keep_button.toolTip() == "Read the status first." and window.message.text() == mw.FIRST
    assert "Status reads the boot entry" in made(TABLES).message.text()


def test_status_runs_without_a_question_and_fills_both_pages(made):
    window = made(TABLES)
    window.status_button.click()
    assert window.runner.started == ["status"] and window.ask_user.questions == []
    assert not any(button.isEnabled() for button in window.buttons.values())        # one action at a time
    window.open_page(1)
    assert window.message.text() == "Reading…"                                      # also from the other page
    window.open_page(0)
    window.runner.end(0, KEPT)
    assert values(window.entry_box, window.steps_box, window.idle_box) == ["Kept", "8", "2"]
    assert "pstates=8" in window.steps_box.toolTip() and "boot order:" in window.output.toPlainText()
    assert [button.isEnabled() for button in window.buttons.values()] == [True, False, True, True]
    assert window.message.text() == "The fix is kept. Every start goes through it."
    assert window.focusWidget() is window.status_button


def test_the_start_log_shows_the_newest_start_first(made):
    window = made(TABLES)
    window.open_page(1)
    assert window.message.text() == mw.LOG_UNREAD and window.starts_box.value == "—"
    window.open_page(0)
    read(window, HUNG)
    window.open_page(1)
    assert window.message.text() == mw.LOG_READ
    assert [[window.table.item(y, x).text() for x in range(4)] for y in range(window.table.rowCount())] == [
        ["4", "2026-12-12 09:10", "Started Windows", "Yes"],
        ["3", "2026-12-12 09:09", "Restarted the board itself (core unlock)", "After a restart"],
        ["2", "2026-12-11 02:00", "Began, went no further", "No"],
        ["1", "2026-12-11 01:20", "Started Windows", "No"]]
    assert values(window.starts_box, window.windows_box, window.hung_box) == ["4", "2", "1"]
    assert window.windows_box.color == window.hung_box.color == mw.WARN
    read(window, KEPT)
    assert values(window.starts_box, window.windows_box, window.hung_box) == ["1", "1", "—"]
    assert window.windows_box.color == mw.OK and window.hung_box.color is None


def test_keep_is_on_after_a_start_through_the_test_entry(made):
    window = made(TABLES)
    read(window, TESTED)
    assert window.entry_box.value == "Test" and window.keep_button.isEnabled()
    assert window.message.text() == "The test start worked. Choose Keep to use the fix at every start."
    window.keep_button.click()
    assert window.ask_user.questions == ["Keep the ACPI fix for every start?"]
    assert window.runner.started == ["status", "persist"] and window.message.text() == "Keeping…"
    window.runner.end(0, "copied to the EFI partition as \\EFI\\bc250\\bc250acpi.efi\n")
    assert window.message.text() == mw.DONE["persist"]
    assert window.status_read is None and not window.keep_button.isEnabled()        # the board changed: read it again
    assert window.focusWidget() is window.status_button


def test_a_test_start_without_the_fixs_tables_is_not_called_good(made):
    window = made()
    read(window, TESTED)
    assert "did not load the fix's tables" in window.message.text()


def test_the_hint_after_a_test_names_the_next_step(made):
    window = made()
    waiting = TESTED.replace("went through: BC-250 ACPI fix (test)", "went through: Windows Boot Manager")
    read(window, waiting)
    assert "Choose Test again" in window.message.text()
    read(window, waiting.replace("next start only: not set", "next start only: {1}"))
    assert window.message.text() == "The test is set. Restart the board, choose Status, then Keep."


def test_remove_is_off_on_a_board_without_the_fix(made):
    window = made()
    read(window, PLAIN)
    assert values(window.entry_box, window.steps_box, window.idle_box) == ["None", "—", "—"]
    assert [button.isEnabled() for button in window.buttons.values()] == [True, False, False, True]
    assert window.remove_button.toolTip() == "The fix is not on the board."


def test_a_no_runs_nothing(made):
    window = made()
    window.ask_user.reply = False
    window.test_button.click()
    assert window.ask_user.questions == ["Use the ACPI fix for the next start?"] and window.runner.started == []
    window.ask_user.reply = True
    window.test_button.click()
    window.runner.end(0, "The next start goes through the test entry, once.\n")
    assert window.runner.started == ["test"] and window.message.text() == mw.DONE["test"]


def test_a_machine_that_is_no_bc250_is_warned_first(made):
    window = made(on_board=False)
    window.ask_user.reply = False
    window.test_button.click()
    assert window.ask_user.questions == ["Continue without a BC-250?"] and window.runner.started == []
    window.ask_user.reply = True
    window.test_button.click()
    assert len(window.ask_user.questions) == 3 and window.runner.started == ["test"]


def test_a_bios_that_looks_modded_is_warned_about_first(made):
    window = made(modded="P3.00 MeiMeiDXE v3")
    window.ask_user.reply = False
    window.test_button.click()
    assert window.ask_user.questions == ["Continue with a modded BIOS?"] and window.runner.started == []
    window.ask_user.reply = True
    window.test_button.click()
    assert len(window.ask_user.questions) == 3 and window.runner.started == ["test"]


def test_a_failed_action_says_so_and_shows_the_output(made):
    window = made()
    window.remove_button.click()
    window.runner.end(1, "Secure Boot is on: the firmware will not start bc250acpi.efi, which is not signed.\n")
    assert "Secure Boot is on" in window.output.toPlainText()
    assert window.message.text() == "Nothing was done, or not all of it (exit code 1). See the output."


def test_a_status_that_could_not_be_read_keeps_the_old_one(made):
    window = made()
    read(window, KEPT)
    window.status_button.click()
    window.runner.end(1, "run this in an administrator PowerShell\n")
    assert window.entry_box.value == "Kept"
    assert window.message.text() == "The status was not read (exit code 1). See the output."


def test_a_declined_prompt_changes_nothing(made):
    window = made()
    window.test_button.click()
    window.runner.busy = False
    window.runner.declined.emit("test")
    assert window.message.text() == "Windows' prompt was declined. Nothing changed."
    assert window.test_button.isEnabled() and window.focusWidget() is window.test_button


def test_every_question_ends_with_the_administrator_line():
    """A dialog asks one question: the question first, one fact per line, the prompt last."""
    assert set(mw.QUESTIONS) == set(mw.DONE) == {"test", "persist", "remove"}
    for question, facts, yes in mw.QUESTIONS.values():
        assert question.endswith("?") and facts.endswith("\n\n" + mw.ADMIN) and yes
