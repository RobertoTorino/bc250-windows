# SPDX-License-Identifier: GPL-3.0-or-later
"""The question before a game, and before a benchmark."""

from __future__ import annotations

import time

from PyQt6.QtCore import QEvent, QEventLoop, QSettings
from PyQt6.QtGui import QFocusEvent
from PyQt6.QtWidgets import QApplication

from bc250_core import programs
from bc250_core.full import before, popups
from bc250_core.processes import Detail
from bc250_core.programs import Program

CHROME = Program("chrome.exe", "Google Chrome", True, 1229, [4210])
PLAN = Program("power-plan", "Set the power plan to High performance", True, note="Back after the series")


def test_before_a_game(qapp, tmp_path):
    dialog = before.CheckDialog("A", [CHROME, PLAN], QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat))
    assert dialog.windowTitle() == "Close these before A?" and dialog.play_button.text() == "Just play"
    assert [box.text() for box in dialog.boxes] == ["Google Chrome", "Set the power plan to High performance"]


def test_the_first_button_is_colored_while_a_checked_row_needs_an_administrator(qapp, tmp_path):
    services = before.Program("services", "Windows Search", True, note="Asks for an administrator. Back after the game")
    dialog = before.CheckDialog("A", [CHROME, services], QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat))
    found = []

    def look(shown):
        for on in (True, False):
            shown.boxes[1].setChecked(on)
            found.append([bool(button.property(popups.COLORED)) for button in shown.buttons.buttons()])
        return before.CANCEL
    dialog.exec = lambda: look(dialog)
    popups.ask(dialog)
    assert found == [[True, False, False], [False, False, False]]


def test_before_a_benchmark_every_row_says_what_happens(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    dialog = before.CheckDialog("A", [CHROME, PLAN], settings, start="Start benchmark")
    assert dialog.windowTitle() == "Before the benchmark" and dialog.play_button is None
    assert [box.text() for box in dialog.boxes] == ["Close Google Chrome", "Set the power plan to High performance"]
    assert [button.text() for button in dialog.buttons.buttons()] == ["Start benchmark", "Cancel"]
    dialog.boxes[1].setChecked(False)
    dialog.close_button.click()
    assert dialog.result() == before.CLOSE and dialog.chosen() == [CHROME]
    assert settings.value("close/power-plan") == "0"


def test_many_rows_scroll_and_the_one_with_the_focus_is_in_sight(qapp, settings_dir):
    rows = [before.Program(f"p{n}", f"Program {n}", True, 300, [n]) for n in range(1, 13)]
    dialog = before.CheckDialog("A game", rows, QSettings("x", "y"))
    dialog.scroll.setFixedHeight(80)                    # popups.ask() makes the rows larger than this test does
    dialog.show()
    qapp.processEvents()
    dialog.scroll.ensureWidgetVisible(dialog.boxes[0])
    event = QFocusEvent(QEvent.Type.FocusIn)
    QApplication.sendEvent(dialog.boxes[-1], event)
    assert dialog.scroll.verticalScrollBar().value() > 0 and len(dialog.chosen()) == 12
    dialog.close()


def test_no_button_is_too_narrow_for_its_words(qapp, settings_dir, monkeypatch):
    dialog = before.CheckDialog("A game", [before.Program("a", "A", True, 300, [1])], QSettings("x", "y"),
                                start="Start the benchmark of this one game")
    widths = []

    def look(shown):
        shown.show()
        qapp.processEvents()
        widths.extend((button.width(), button.sizeHint().width()) for button in shown.buttons.buttons())
        return before.CANCEL
    monkeypatch.setattr(before.CheckDialog, "exec", look)
    popups.ask(dialog)
    dialog.close()
    assert widths and all(width >= wanted for width, wanted in widths)


def test_what_is_closed_and_what_is_still_open(monkeypatch):
    """Steam gets its own command. A row without processes, such as the power plan, is left to its owner."""
    monkeypatch.setattr(programs, "windows", lambda: {})
    steam, ran = Program("steam.exe", "Steam", True, 300, [7]), []
    before.close([CHROME, steam, PLAN], ran.append)
    assert ran == [programs.shutdown_command()]
    assert before.still_open([CHROME, steam], [Detail(4210, 1, "Chrome.exe", 1, 0, False)]) == [CHROME]


def test_what_follows_the_closing_waits_for_it(qapp, monkeypatch):
    """The apps' call with a window goes to close_then()."""
    class Window:
        closed, said = False, ""

        def say(self, text):
            self.said = text
    window, left, done = Window(), [[CHROME], []], []
    monkeypatch.setattr(before, "STEP", 1)
    monkeypatch.setattr(programs, "close", lambda chosen: done.append([program.key for program in chosen]))
    monkeypatch.setattr(programs, "still_open", lambda _chosen: left.pop(0))
    before.close(window, [CHROME], lambda: done.append("then"))
    assert done == [["chrome.exe"]] and window.said == "Closing Google Chrome."
    until = time.monotonic() + 5        # not a number of rounds: Windows can run hundreds in a millisecond
    while "then" not in done and time.monotonic() < until:
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.WaitForMoreEvents, 10)
    assert done[-1] == "then"
