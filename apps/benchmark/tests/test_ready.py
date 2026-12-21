# SPDX-License-Identifier: GPL-3.0-or-later
"""The steps that make the board ready, on a Windows of the test's own: what is offered, done, kept and put back."""

from __future__ import annotations

from pathlib import Path

import pytest

from bc250_core import pauses
from bc250_core.elevated import Declined
from bc250_core.processes import Detail
from game_benchmark import ready

BALANCED = "381b4222-f694-41f0-9685-ff5bb260df2e"


class Windows:
    def __init__(self, folder: Path) -> None:
        self.plan, self.effects, self.declined = BALANCED, 1, False
        self.running = ["DiagTrack", "RpcSs", "Spooler"]
        self.open = [Detail(5, 1, "vmmemWSL", 5, 0, False), Detail(6, 1, "WidgetBoard.exe", 6, 0, False)]
        self.asked: list[str] = []
        self.portal: str | None = None                      # its answer when it is asked: busy, or None when it is closed
        self.ready = ready.Ready(folder, self.run, lambda: self.effects, lambda value: setattr(self, "effects", value),
                                 self.administrator, lambda: list(self.running), list, lambda: list(self.open), self.end,
                                 self.ask)

    def run(self, *command: str) -> str:
        if command[:2] == ("powercfg", "/setactive"):
            self.plan = command[2]
        if command == ("wsl", "--shutdown"):
            self.end([5])
        return f"Power Scheme GUID: {self.plan}  (A plan)" if command[1] == "/getactivescheme" else ""

    def administrator(self, arguments: str) -> None:
        if self.declined:
            raise Declined()
        self.asked.append(arguments)
        self.running = ["RpcSs"]

    def ask(self, app_id: str, message: str) -> str | None:
        assert app_id == "bc250-windows-suite"
        if message == "quit" and self.portal == "no":
            self.portal = None
            return "yes"
        return "no" if message == "quit" else self.portal

    def end(self, pids: list[int]) -> None:
        self.open = [detail for detail in self.open if detail.pid not in pids]


@pytest.fixture
def windows(tmp_path):
    return Windows(tmp_path / "app")


def test_every_step_is_done_and_put_back(windows, tmp_path):
    rows = windows.ready.rows()
    assert [(row.key, row.closes) for row in rows] == [
        ("wsl", False), ("power-plan", True), ("transparency", True), ("widgets", True), ("DiagTrack", True),
        ("Spooler", True), (pauses.UPDATERS, True)]
    assert windows.ready.prepare({row.key for row in rows}) == [
        "WSL shut down", "Power plan: High performance", "Transparency effects off", "Widgets closed",
        "Services stopped: DiagTrack, Spooler", "Windows Update stopped", "Asked Windows to pause the updaters"]
    assert (windows.plan, windows.effects, windows.open) == (ready.HIGH, 0, [])
    assert [row.key for row in windows.ready.rows()] == [pauses.UPDATERS]
    assert windows.ready.undone({row.key for row in rows}) == []
    flag = tmp_path / "app" / pauses.WAITING
    assert flag.is_file() and str(flag) in windows.asked[0]
    windows.ready.restore()
    assert (windows.plan, windows.effects) == (BALANCED, 1) and not list((tmp_path / "app").iterdir())
    windows.plan = "another"
    windows.ready.restore()                             # a second time changes nothing
    assert windows.plan == "another"


def test_an_app_that_was_cut_off_puts_it_back_at_its_next_start(windows, tmp_path):
    windows.ready.prepare({ready.PLAN, ready.TRANSPARENCY})
    windows.ready.prepare({ready.PLAN, ready.TRANSPARENCY})     # it keeps what was there first
    ready.Ready(tmp_path / "app", windows.run, set_effects=lambda value: setattr(windows, "effects", value)).restore()
    assert (windows.plan, windows.effects) == (BALANCED, 1)


def test_a_declined_prompt_leaves_the_services(windows, tmp_path):
    windows.declined = True
    assert windows.ready.prepare({"Spooler"}) == ["Not stopped, no administrator: Spooler"]
    assert windows.ready.undone({"Spooler"}) == ["Stop the print spooler"]
    assert not (tmp_path / "app" / pauses.WAITING).exists()


def test_the_updaters_count_as_paused_once_windows_let_the_app_ask(windows):
    windows.ready.pauses.updaters = lambda: ["Brave"]
    windows.declined = True
    windows.ready.prepare({pauses.UPDATERS})
    assert windows.ready.undone({pauses.UPDATERS}) == ["Pause the updaters of Brave, Windows Update"]
    windows.declined = False
    windows.ready.prepare({pauses.UPDATERS})
    assert windows.ready.undone({pauses.UPDATERS}) == []
    windows.running.append("UsoSvc")                    # Windows started it again
    assert windows.ready.undone({pauses.UPDATERS}) == ["Pause the updaters of Brave, Windows Update"]


def test_defender_is_read_with_the_same_question(windows, tmp_path):
    assert windows.ready.exclusions(0) is None          # nobody asked
    windows.ready.prepare({"Spooler"})
    path, command = tmp_path / "app" / ready.EXCLUSIONS, windows.asked[0]
    assert len(windows.asked) == 1 and str(path) in command and command.index("Get-MpPreference") < command.index("net stop")
    assert windows.ready.exclusions(0) is None          # Windows still writes it
    path.write_text("C:\\Games\n\nend\n", encoding="utf-8")
    assert windows.ready.exclusions(0) == ["C:\\Games"] and not path.exists()
    script = ready._EXCLUSIONS
    assert '"' not in script and "%" not in script      # both mean something to cmd.exe


def test_the_open_portal_is_asked_to_close(windows):
    windows.portal = "no"                               # not busy
    row = windows.ready.rows()[0]
    assert (row.key, row.name, row.closes) == (ready.PORTAL, "Close BC250 Windows Suite", True)
    assert windows.ready.prepare({ready.PORTAL}) == ["BC250 Windows Suite closed"]
    assert ready.PORTAL not in [row.key for row in windows.ready.rows()]


def test_a_busy_portal_stays_open(windows):
    windows.portal = "yes"
    row = windows.ready.rows()[0]
    assert (row.key, row.closes, row.note) == (ready.PORTAL, False, "Busy with an install or a download")
    assert windows.ready.prepare({ready.PORTAL}) == ["BC250 Windows Suite is busy, so it stays open"]
    assert windows.ready.undone({ready.PORTAL}) == []
