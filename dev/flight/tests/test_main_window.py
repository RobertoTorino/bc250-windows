# SPDX-License-Identifier: GPL-3.0-or-later
"""The window says whether the recorder runs, starts and stops it, turns At sign-in on and off, and shows the minutes
around a time or before a fault. The recorder, the Startup folder and the System log are fakes here: the tests see
the actions they would get. The reads run on the test's thread."""

from __future__ import annotations

import datetime

import pytest

from bc250_core.updates import UpdateChecker
from nexus_flight_recorder import control, faults, main_window

CRASH = faults.Fault(datetime.datetime(2026, 11, 27, 0, 52, 59, 0) + datetime.timedelta(hours=2), "Unexpected shutdown",
                     True)
BLUE = faults.Fault(datetime.datetime(2026, 11, 27, 0, 47, 10), "Stop error", False)


@pytest.fixture(autouse=True)
def at_once(monkeypatch):
    """A job runs when it is started and its result arrives at once."""
    def start(self, job):
        self.finished.emit(job())
        return True
    monkeypatch.setattr(UpdateChecker, "start", start)


class Fake:
    def __init__(self, **state):
        self.state, self.actions, self.problem = control.State(**state), [], None

    def read(self):
        return self.state

    def act(self, name):
        def action(*args):
            self.actions.append((name, *args))
            if self.problem:
                raise self.problem
        return action


def window(recordings, fake, found=()):
    names = ("start", "stop", "at_sign_in", "before_sign_in")
    w = main_window.MainWindow(recordings, fake.read, {name: fake.act(name) for name in names}, lambda: list(found))
    w.timer.stop()
    return w


def table(w, row):
    return [w.table.item(row, c).text() for c in range(4)]


def test_a_running_recorder(recordings):
    w = window(recordings, Fake(running=True, at_sign_in=True, since="17:34"))
    assert w.since_box.value.text() == "17:34" and w.days_box.value.text() == "2 of 7"
    assert w.run_pill.text() == "Stop" and w.sign_in_pill.caption.text() == "On"
    assert [w.day_box.itemText(i) for i in range(w.day_box.count())] == ["27-11-2026", "26-11-2026"]
    assert table(w, 1) == ["CPU clock", "4100 MHz", "2400 MHz", "4100 MHz"]
    assert table(w, 2) == ["CPU temperature", "Not reported", "", ""]
    assert "00:43:00 to 00:52:59" in w.busiest.text() and "game (420 s)" in w.busiest.text()
    assert "started again 1 time(s)" in w.busiest.text()


def test_the_minutes_around_a_typed_time(recordings):
    w = window(recordings, Fake(running=True))
    w.time_edit.setText("00:42")
    w.show_window()
    assert table(w, 1) == ["CPU clock", "4100 MHz", "2400 MHz", "4100 MHz"]
    assert w.table.horizontalHeaderItem(1).text() == "Last" and "00:40:00 to 00:47:00" in w.busiest.text()
    w.time_edit.setText("12:00")
    w.show_window()
    assert w.busiest.text() == "No lines were recorded in these minutes." and table(w, 1)[1:] == ["", "", ""]
    w.time_edit.setText("soon")
    w.show_window()
    assert "such as 00:46" in w.line.text()
    w.time_edit.setText("")
    w.show_window()
    assert w.line.text() == ""


def test_start_and_stop(recordings, monkeypatch):
    monkeypatch.setattr(main_window.QTimer, "singleShot", lambda *a: None)
    fake = Fake()
    w = window(recordings, fake)
    assert w.run_pill.text() == "Start" and w.since_box.value.text() == "—" and w.state.text() == "Stopped"
    w.run_pill.click()
    fake.state = control.State(running=True, since="08:00")
    w.refresh()
    assert w.run_pill.text() == "Stop" and w.state.text() == "Recording"
    w.run_pill.click()
    assert fake.actions == [("start",), ("stop",)] and "next second" in w.line.text()


def test_a_recorder_with_older_code_is_named(recordings):
    fake = Fake(running=True, current=False)
    w = window(recordings, fake)
    assert w.line.text() == main_window.OLDER and "color" in w.line.styleSheet()
    w.say("Something else.")
    w.refresh()
    assert w.line.text() == "Something else."               # it takes no other message's place
    w.say(main_window.OLDER)
    fake.state = control.State(running=True)
    w.refresh()
    assert w.line.text() == ""


def test_a_failed_start_says_why(recordings, monkeypatch):
    monkeypatch.setattr(main_window.QTimer, "singleShot", lambda *a: None)
    fake = Fake()
    fake.problem = OSError("no pythonw")
    w = window(recordings, fake)
    w.run_pill.click()
    assert w.line.text() == "The recorder did not start: no pythonw" and "color" in w.line.styleSheet()


def test_at_sign_in(recordings):
    fake = Fake(at_sign_in=False)
    w = window(recordings, fake)
    assert w.sign_in_pill.caption.text() == "Off" and w.sign_in_pill.isEnabled()
    w.sign_in_pill.click()
    fake.state = control.State(at_sign_in=True)
    w.refresh()
    w.sign_in_pill.click()
    assert fake.actions == [("at_sign_in", True), ("at_sign_in", False)]



def test_before_sign_in(recordings):
    fake = Fake()
    w = window(recordings, fake)
    assert w.before_pill.text() == "Log off" and w.sign_in_pill.text() == "Log on"
    assert w.before_pill.caption.text() == "Off" and "administrator" in w.before_pill.toolTip()
    w.before_pill.click()
    fake.state = control.State(before_sign_in=True)
    w.refresh()
    assert w.before_pill.caption.text() == "On"
    w.before_pill.click()
    assert fake.actions == [("before_sign_in", True), ("before_sign_in", False)]


def test_a_no_to_windows_question_says_so(recordings, monkeypatch):
    def start(self, job):
        try:
            self.finished.emit(job())
        except RuntimeError as error:
            self.failed.emit(error)
        return True
    monkeypatch.setattr(UpdateChecker, "start", start)
    fake = Fake()
    fake.problem = RuntimeError("Windows' question was answered with No")
    w = window(recordings, fake)
    w.before_pill.click()
    assert w.line.text() == "The Log off task was not changed: Windows' question was answered with No"

def test_a_failed_shortcut_says_so(recordings, monkeypatch):
    def start(self, job):
        try:
            self.finished.emit(job())
        except RuntimeError as error:
            self.failed.emit(error)
        return True
    monkeypatch.setattr(UpdateChecker, "start", start)
    fake = Fake()
    fake.problem = RuntimeError("Could not write the shortcut")
    w = window(recordings, fake)
    w.sign_in_pill.click()
    assert w.line.text() == "The Startup shortcut was not changed: Could not write the shortcut"


def test_the_minutes_before_a_fault(recordings):
    w = window(recordings, Fake(), [CRASH, BLUE])
    assert w.fault_box.count() == 2 and w.fault_box.currentIndex() == -1
    assert w.fault_box.itemText(1) == "27-11-2026 00:47:10  Stop error"
    w.on_fault(1)
    assert w.time_edit.text() == "00:47" and w.day_box.currentData() == "2026-11-27"
    assert "recorded at 00:47:10 on 27-11-2026" in w.line.text() and "00:42:00 to 00:52:00" in w.busiest.text()
    w.on_fault(0)                               # two hours after the last line: the last line of the day
    assert w.time_edit.text() == "00:52" and "00:52:59" in w.line.text()


def test_a_fault_without_a_recording_before_it(recordings):
    early = faults.Fault(datetime.datetime(2026, 11, 20, 3, 0), "Unexpected shutdown", True)
    w = window(recordings, Fake(), [early])
    w.on_fault(0)
    assert w.line.text() == "Nothing was recorded before the unexpected shutdown of 20-11-2026 03:00."
    assert w.time_edit.text() == ""


def test_no_faults_and_no_recordings(tmp_path):
    w = window(tmp_path / "none", Fake())
    assert w.fault_box.placeholderText() == "None in the last days" and w.day_box.count() == 0
    assert w.today_box.value.text() == "None" and w.days_box.value.text() == "0 of 7"
    assert w.busiest.text() == "No lines were recorded in these minutes."
