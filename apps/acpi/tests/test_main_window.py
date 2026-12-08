# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen with the suite's header; the boxes and pills follow the tables of this start and the
status that was read; an action asks first and runs only on a yes. No action runs for real: the runner is a
stand-in."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QLabel, QMessageBox

from bc250_core.symbols import StateInfo
from bc250_core.theme import GREEN

from persistent_acpi import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__
from persistent_acpi import main_window as mw
from persistent_acpi.main_window import MainWindow

from test_engine import KEPT, PLAIN, TESTED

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


@pytest.fixture
def answers(monkeypatch):
    """The dialogs, answered without a window: every question gets *answers.reply*; what was asked is kept."""
    class Answers:
        reply = QMessageBox.StandardButton.Yes
        asked: list[str] = []
        told: list[str] = []
    box = Answers()
    box.asked, box.told = [], []
    monkeypatch.setattr(QMessageBox, "question", lambda parent, title, text, *a: (box.asked.append(text), box.reply)[1])
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, text, *a: (box.asked.append(text), box.reply)[1])
    monkeypatch.setattr(QMessageBox, "information", lambda parent, title, text, *a: box.told.append(text))
    return box


def window(tables=(), on_board=True) -> tuple[MainWindow, FakeRunner]:
    runner = FakeRunner()
    win = MainWindow(runner, tables=lambda: list(tables), on_board=lambda: on_board)
    win.show()
    return win, runner


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_window_opens_with_the_suites_header(qapp):
    win, runner = window()
    assert win.windowTitle() == APP_NAME
    assert win.state.text() == "Not active" and win.state.kind == "neutral"
    assert [box.caption.text() for box in (win.fix_box, win.entry_box, win.steps_box)] == [
        "ACPI fix", "Boot entry", "Frequency steps"]
    assert [(pill.text(), pill.caption.text()) for pill in win.pills] == [
        ("Test", "Next start only"), ("Keep", "Every start"), ("Remove", "Undo"), ("Status", "Boot entries")]
    win.refresh_button.click()                  # the refresh symbol in the title row
    assert win.width() == win.card_width(win.fix_box.minimumWidth())
    assert runner.started == []                 # opening the window asks for no administrator
    win.close()


def test_the_fix_shows_as_active_when_windows_loaded_its_tables(qapp):
    win, _ = window(TABLES)
    assert win.state.text() == "Active" and win.state.kind == "ok"
    assert win.fix_box.value.text() == "Active" and "SSD1\\BC250_\\BC250PM_" in win.fix_box.toolTip()
    win.close()


def test_the_header_holds_no_words_beside_the_name(qapp):
    """The state is a symbol (owner, 08-12-2026): its color shows it, and a click opens the words."""
    win, _ = window(TABLES)
    row = [win.header.title_row.itemAt(i).widget() for i in range(win.header.title_row.count())]
    assert row == [win.header.title, None, win.state, win.refresh_button, win.info]
    assert [label.text() for label in row if isinstance(label, QLabel)] == [APP_NAME]
    assert isinstance(win.state, StateInfo) and win.state.colour() == GREEN
    assert win.state.toolTip() == "ACPI fix: Active"
    win.state.click()
    assert "Windows loaded the fix's tables at this start." in win.state.popup.findChild(QLabel).text()
    win.state.popup.close()
    win.close()


def test_before_a_status_keep_is_off_and_the_rest_is_on(qapp):
    win, _ = window()
    assert win.entry_box.value.text() == "—" and win.steps_box.value.text() == "—"
    assert win.test_pill.isEnabled() and win.remove_pill.isEnabled() and win.status_pill.isEnabled()
    assert not win.keep_pill.isEnabled() and win.keep_pill.toolTip() == "Read the status first."
    win.close()


def test_status_runs_without_a_question_and_fills_the_boxes(qapp, answers):
    win, runner = window(TABLES)
    win.status_pill.click()
    assert runner.started == ["status"] and answers.asked == []
    assert not any(pill.isEnabled() for pill in win.pills)          # one action at a time
    assert win.state.text() == "Reading…"
    runner.end(0, KEPT)
    assert win.entry_box.value.text() == "Kept" and win.steps_box.value.text() == "8"
    assert "pstates=8" in win.steps_box.toolTip()
    assert "boot order:" in win.output.toPlainText()
    assert win.state.text() == "Active"
    assert not win.keep_pill.isEnabled()        # this start did not go through the test entry
    assert win.remove_pill.isEnabled() and win.test_pill.isEnabled()
    assert answers.told == []
    win.close()


def test_keep_is_on_after_a_start_through_the_test_entry(qapp, answers):
    win, runner = window(TABLES)
    win.status_pill.click()
    runner.end(0, TESTED)
    assert win.entry_box.value.text() == "Test"
    assert win.keep_pill.isEnabled()
    win.keep_pill.click()
    assert answers.asked[-1].startswith("Keep the ACPI fix for every start?")
    assert answers.asked[-1].endswith(mw.ADMIN)
    assert runner.started == ["status", "persist"]
    runner.end(0, "copied to the EFI partition as \\EFI\\bc250\\bc250acpi.efi\n")
    assert answers.told == ["The fix is kept. Every start now goes through it."]
    assert win.status is None and not win.keep_pill.isEnabled()     # the board changed: read the status again
    win.close()


def test_remove_is_off_on_a_board_without_the_fix(qapp, answers):
    win, runner = window()
    win.status_pill.click()
    runner.end(0, PLAIN)
    assert win.entry_box.value.text() == "None" and win.steps_box.value.text() == "—"
    assert not win.remove_pill.isEnabled() and win.remove_pill.toolTip() == "The fix is not on the board."
    assert not win.keep_pill.isEnabled() and win.test_pill.isEnabled()
    win.remove_pill.click()
    assert runner.started == ["status"]
    win.close()


def test_test_asks_first_and_a_no_runs_nothing(qapp, answers):
    win, runner = window()
    answers.reply = QMessageBox.StandardButton.No
    win.test_pill.click()
    assert answers.asked[0].startswith("Use the ACPI fix for the next start?") and runner.started == []
    answers.reply = QMessageBox.StandardButton.Yes
    win.test_pill.click()
    assert runner.started == ["test"]
    runner.end(0, "The next start goes through the test entry, once.\n")
    assert answers.told == ["The next start goes through the test entry, once. Restart the board, then choose Keep."]
    win.close()


def test_a_machine_that_is_no_bc250_is_warned_first(qapp, answers):
    win, runner = window(on_board=False)
    answers.reply = QMessageBox.StandardButton.No
    win.test_pill.click()
    assert answers.asked == [mw.NO_BOARD + "\n\nContinue anyway?"] and runner.started == []
    answers.reply = QMessageBox.StandardButton.Yes
    win.test_pill.click()
    assert len(answers.asked) == 3 and runner.started == ["test"]
    win.close()


def test_a_failed_action_says_so_and_shows_the_output(qapp, answers):
    win, runner = window()
    win.remove_pill.click()
    assert answers.asked[0].startswith("Remove the ACPI fix?")
    runner.end(1, "Secure Boot is on: the firmware will not start bc250acpi.efi, which is not signed.\n")
    assert "Secure Boot is on" in win.output.toPlainText()
    assert answers.asked[-1] == "Nothing was done, or not all of it (exit code 1). See the output."
    assert answers.told == []
    win.close()


def test_a_status_that_could_not_be_read_keeps_the_old_one(qapp, answers):
    win, runner = window()
    win.status_pill.click()
    runner.end(0, KEPT)
    win.status_pill.click()
    runner.end(1, "run this in an administrator PowerShell\n")
    assert win.status is not None and win.entry_box.value.text() == "Kept"
    assert answers.asked[-1] == "The status was not read (exit code 1). See the output."
    win.close()


def test_a_declined_prompt_changes_nothing(qapp, answers):
    win, runner = window()
    win.test_pill.click()
    runner.busy = False
    runner.declined.emit("test")
    assert win.output.toPlainText() == "Windows' prompt was declined. Nothing changed."
    assert win.test_pill.isEnabled() and win.state.text() == "Not active"
    assert answers.told == []
    win.close()


def test_every_question_ends_with_the_administrator_line():
    """A dialog asks one question: the question first, one fact per line, the prompt last."""
    for action, text in mw._QUESTIONS.items():
        lines = text.split("\n")
        assert lines[0].endswith("?") and lines[1] == "" and lines[-1] == mw.ADMIN, action
        assert set(mw._QUESTIONS) == set(mw._DONE) == {"test", "persist", "remove"}
