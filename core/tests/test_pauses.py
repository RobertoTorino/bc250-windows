# SPDX-License-Identifier: GPL-3.0-or-later
"""pauses: the services and updaters that stop for a game, with a Windows of the test's own."""

from __future__ import annotations

from pathlib import Path

import pytest

from bc250_core import pauses
from bc250_core.elevated import Declined


class Windows:
    def __init__(self, folder: Path) -> None:
        self.running, self.asked, self.declined = ["Everything", "RpcSs", "Spooler"], [], False
        self.pauses = pauses.Pauses(folder, self.administrator, lambda: list(self.running), lambda: ["Brave", "Edge"])

    def administrator(self, arguments: str) -> None:
        if self.declined:
            raise Declined()
        self.asked.append(arguments)
        self.running = ["RpcSs"]


@pytest.fixture
def windows(tmp_path):
    return Windows(tmp_path / "app")


def test_only_what_runs_is_listed_and_nothing_is_checked(windows):
    assert [(row.key, row.name, row.closes) for row in windows.pauses.rows("Back")] == [
        ("Spooler", "Stop the print spooler", False), ("Everything", "Stop Everything (file search)", False),
        (pauses.UPDATERS, "Pause the updaters of Brave, Edge", False)]
    assert [row.key for row in windows.pauses.rows("Back", ("Everything",))] == ["Everything", pauses.UPDATERS]


def test_one_question_stops_both_and_the_file_brings_them_back(windows, tmp_path):
    assert windows.pauses.stop({"Everything", pauses.UPDATERS, "another"}) == [
        "Services stopped: Everything", "Asked Windows to pause the updaters"]
    flag = tmp_path / "app" / pauses.WAITING
    command, = windows.asked
    assert flag.is_file() and str(flag) in command and "another" not in command
    windows.pauses.back()
    windows.pauses.back()                               # a second time is fine
    assert not flag.exists()


def test_nothing_chosen_asks_nothing(windows, tmp_path):
    assert windows.pauses.stop({"another"}) == [] and not windows.asked and not (tmp_path / "app").exists()


def test_a_declined_prompt_changes_nothing(windows, tmp_path):
    windows.declined = True
    assert windows.pauses.stop({"Spooler", pauses.UPDATERS}) == ["Not stopped, no administrator: Spooler, updaters"]
    assert not (tmp_path / "app" / pauses.WAITING).exists()


def test_the_command_puts_everything_back_in_order():
    command = pauses.command(["Spooler"], Path("C:/a b/flag"), True)
    steps = ["net stop Spooler /y", "powershell ", "if exist ", "schtasks /run", "net start Spooler"]
    assert [command.index(step) for step in steps] == sorted(command.index(step) for step in steps)
    assert "ping -n 11" in command and "powershell" not in pauses.command(["Spooler"], Path("C:/flag"))


def test_windows_update_is_stopped_again_at_every_look():
    """Windows turned it on again after three minutes, and an update came in a counted run (23-12-2026)."""
    command = pauses.command([], Path("C:/a b/flag"), True, windows_update=True)
    look = command[command.index("if exist "):command.index("schtasks /run")]
    for name in pauses.UPDATE:
        assert f"sc config {name} start= disabled" in look and f"sc stop {name}" in look
    assert look.index("ping") < look.index("sc config") and "|" not in look
    assert "sc stop" not in pauses.command([], Path("C:/flag"), True)       # a game leaves Windows Update alone


def test_a_script_of_the_app_runs_first_and_asks_nothing_by_itself(windows):
    assert windows.pauses.stop(set(), first="Get-Date") == [] and not windows.asked
    windows.pauses.stop({"Spooler"}, first="Get-Date")
    assert windows.asked[0].index('-Command "Get-Date"') < windows.asked[0].index("net stop")


def test_our_own_task_is_there_before_an_updater_is_turned_off():
    """Without it, a board that stops in a game would never update its browsers again."""
    assert pauses._PAUSE.index("Register-ScheduledTask") < pauses._PAUSE.index("Disable-ScheduledTask")
    assert "-AtStartup" in pauses._PAUSE and "-ErrorAction Stop" in pauses._PAUSE
    for script in (pauses.pause(), pauses.pause(True)):
        assert '"' not in script and "%" not in script and "{update}" not in script     # cmd.exe reads the first two


def test_windows_update_stops_only_for_an_app_that_asks_for_it(windows, tmp_path):
    windows.pauses.stop({pauses.UPDATERS})
    assert "wuauserv" not in windows.asked[0] and not windows.pauses.updating()
    mine = pauses.Pauses(tmp_path / "app", windows.administrator, lambda: list(windows.running), list, windows_update=True)
    windows.running = ["RpcSs", "UsoSvc"]
    assert [row.name for row in mine.rows("Back")] == ["Pause the updaters of Windows Update"] and mine.updating()
    assert mine.stop({pauses.UPDATERS}) == ["Windows Update stopped", "Asked Windows to pause the updaters"]
    assert "UsoSvc|wuauserv" in windows.asked[1] and not mine.updating()
    assert len(windows.asked[1]) < 8191                                                 # the most that cmd.exe takes


def test_windows_update_that_runs_on_is_named(windows, tmp_path):
    mine = pauses.Pauses(tmp_path / "app", lambda _arguments: None, lambda: ["UsoSvc"], list, windows_update=True)
    assert mine.stop({pauses.UPDATERS}, 0) == ["Still running: UsoSvc", "Asked Windows to pause the updaters"]


def test_windows_update_gets_its_start_back_and_the_task_is_there_first():
    script = pauses.pause(True)
    assert script.index("Register-ScheduledTask") < script.index("-StartupType Disabled") < script.index("Stop-Service")
    assert "'config '" in script and "delayed-auto" in script and "-ne 'Disabled'" in script
