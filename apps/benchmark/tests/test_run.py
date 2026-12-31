# SPDX-License-Identifier: GPL-3.0-or-later
"""A series on Windows with nobody at the keys: the agreed settings written, the board checked before every run, the warm-up left
out, a run with other settings refused, and a run started by hand when the keys do not start it."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fake_game import BOARD, FakeMachine

from bc250_core.platform import NO_WINDOW
from game_benchmark import frames, games, hand, measures, runner
from game_benchmark.profiles import CYBERPUNK, SOTTR

# Two values of Kernel-Power 41, in the form wevtutil gives an event
RESTART = ("<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System><Provider "
           "Name='Microsoft-Windows-Kernel-Power'/><EventID>41</EventID><TimeCreated "
           "SystemTime='2026-12-18T08:00:00.1234567Z'/></System><EventData><Data Name='BugcheckCode'>278</Data>"
           "<Data Name='BugcheckParameter1'>0x0</Data></EventData></Event>")


def test_the_games_processes_are_looked_up_only_when_one_is_gone(tmp_path, monkeypatch):
    """The list of every process is the dear part of a look at the game, and there is one every second."""
    machine, lists = runner.Machine(tmp_path), []
    running = {7: 100, 8: 50}
    monkeypatch.setattr(runner.processes, "find", lambda _match: lists.append(1) or list(running))
    monkeypatch.setattr(runner, "_cpu_time", running.get)
    assert machine.cpu_time("Game.exe") == machine.cpu_time("Game.exe") == 150 and len(lists) == 1
    del running[7]
    assert machine.cpu_time("Game.exe") == 50 and len(lists) == 2
    running.clear()
    assert machine.cpu_time("Game.exe") is None and len(lists) == 3


@pytest.fixture
def machine(tmp_path):
    return FakeMachine(tmp_path / "board")


def series(machine, tmp_path, qapp, saved=None):
    found = runner.Series(SOTTR, machine, tmp_path / "runs", saved)
    seen = {"ran": [], "done": [], "checked": []}
    found.ran.connect(lambda *args: seen["ran"].append(args))
    found.done.connect(lambda *args: seen["done"].append(args))
    found.checked.connect(lambda *args: seen["checked"].append(args))
    return found, seen


def test_a_series_runs_five_times_and_four_count(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(True, "5 runs count. Compare shows them.")]
    done = [args for args in seen["ran"] if args[1] == "Done"]
    assert [args[0] for args in done] == list(range(runner.RUNS)) and done[0][3] == "Warm-up, does not count"
    assert [args[2] for args in done] == ["71.5", "72.5", "73.5", "74.5", "75.5", "76.5"]
    assert sorted(path.name for path in (tmp_path / "runs").glob("*.txt")) == [path.name for path in found.copied]
    assert len(found.copied) == runner.COUNTED and frames.read(found.copied[0]).game == "SOTTR"
    # The launcher, up until Options is the chosen row, and three down in its list to Display and Graphics
    assert machine.pressed[:10] == ["enter", "up", "up", "up", "enter", "down", "down", "down", "enter", "r"]
    assert machine.pressed.count("r") == runner.RUNS and not machine.on          # and the game quit
    assert len(seen["checked"]) == runner.RUNS


def test_the_agreed_settings_are_written_first(machine, tmp_path, qapp):
    found, _seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    written = machine.registry.keys[SOTTR.registry]
    assert written["VSync"] == (0, 4) and written["FullscreenWidth"] == (1920, 4)
    assert len(written) == len(SOTTR.values)                            # the ones it lacked are added
    assert machine.registry.keys[r"Software\Other"] == {"X": (1, 4)}       # another key stays as it was


def test_a_run_with_other_settings_stops_the_series(machine, tmp_path, qapp):
    machine.wrong = {"VSync": "true"}
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The run had other settings: VSync. The game was ended.")] and not machine.on
    assert seen["ran"][-1][1:] == ("Refused", "71.5", "Other settings") and not found.copied


def test_a_board_that_changes_stops_the_series(machine, tmp_path, qapp):
    machine.boards = [dict(BOARD), dict(BOARD), {**BOARD, "Memory split": "4096 MB"}]
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The board changed: Memory split. The game was ended.")] and machine.killed == 1
    assert len(found.copied) == 1 and seen["checked"][-1][1]["Memory split"] == "4096 MB"


def test_a_run_the_keys_do_not_start_is_started_by_hand(machine, tmp_path, qapp):
    machine.by_hand_after = 160                 # the menu's wait, both rounds of keys, and then a while
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert ("Waiting", "—", "Warm-up. Start the benchmark by hand") in [args[1:] for args in seen["ran"]]
    assert seen["done"][0][0] is True


def test_stop_ends_the_series_after_the_run(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.ran.connect(lambda run, state, *_: found.stop_after_this_run() if state == "Running" and run == 1 else None)
    found.start(threaded=False)
    assert seen["done"] == [(True, "1 run counts. Compare shows them.")] and not machine.on


def test_the_desktop_must_be_the_agreed_one(machine, tmp_path, qapp):
    machine.desktop = "Resolution: 3840 x 2160, Refresh rate: 120hz"
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The game did not see a desktop of 1920 x 1080, Refresh rate: 60hz. The game was ended.")]


def test_a_running_game_or_one_never_started_is_refused(machine, tmp_path, qapp):
    machine.on = True
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "Shadow of the Tomb Raider is running. Quit it first.")]
    assert machine.on and not machine.killed                            # the user's own game stays open
    machine.on = False
    machine.has_game = False
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "Shadow of the Tomb Raider is not installed. Install it from GOG first.")]


def test_a_game_that_closes_stops_the_series(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.said.connect(lambda text: setattr(machine, "on", False) if text == "Waiting for the main menu" else None)
    found.start(threaded=False)
    assert seen["done"] == [(False, "Shadow of the Tomb Raider closed.")]


def test_a_settings_key_the_game_has_not_written_yet():
    from fake_game import FakeRegistry
    with pytest.raises(games.GameError, match="Start the game once"):
        games.write_values(SOTTR, FakeRegistry({}))


def test_a_run_that_hangs_ends_the_game_and_resume_goes_on(machine, tmp_path, qapp):
    machine.frozen_run = 3                      # the third run stands still
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "Run 2 hung: the game stood still for 60 s. The game was ended. "
                                    "Resume goes on from here.")]
    assert machine.killed == 1 and not machine.on
    saved = runner.load(tmp_path / "runs")
    assert [run["state"] for run in saved["runs"]] == ["Done", "Done", "Hung"] and runner.left(saved) == 4
    machine.frozen_run = None
    again, seen = series(machine, tmp_path, qapp, saved)
    again.start(threaded=False)
    assert seen["done"] == [(True, "4 runs count. Compare shows them.")]
    assert [args[0] for args in seen["ran"] if args[1] == "Done"] == [3, 4, 5, 6, 7]   # a warm-up, then four
    assert runner.load(tmp_path / "runs") is None and len(list((tmp_path / "runs").glob("*.txt"))) == runner.COUNTED


def test_a_stopped_series_goes_on_with_the_runs_that_are_left(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.ran.connect(lambda run, state, *_: found.stop_after_this_run() if state == "Running" and run == 1 else None)
    found.start(threaded=False)
    saved = runner.load(tmp_path / "runs")
    assert runner.left(saved) == 4 and not saved["busy"]


def test_resume_needs_the_board_of_the_start(machine, tmp_path, qapp):
    saved = {"game": SOTTR.title, "board": {**BOARD, "Memory split": "4096 MB"}, "runs": [], "busy": False}
    found, seen = series(machine, tmp_path, qapp, saved)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The board differs from the start of the series: Memory split. "
                                    "Discard it and start a new one.")]
    assert not machine.on and seen["checked"][-1][0]["Memory split"] == "4096 MB"


def test_a_restart_of_the_board_during_a_series(machine, tmp_path):
    runs = tmp_path / "runs"
    runner.save(runs, {"game": SOTTR.title, "board": BOARD, "boot": "boot-0", "busy": True,
                       "runs": [{"state": "Done", "average": "71.5", "note": "", "counts": False, "file": ""},
                                {"state": "Running", "average": "—", "note": "", "counts": False, "file": ""}]})
    state = runner.after_restart(runs, machine)
    assert [run["state"] for run in state["runs"]] == ["Done", "Hung"] and not state["busy"]
    assert (runs / state["restarted"]).read_text(encoding="utf-8").endswith("Kernel-Power event 41: 0\n")
    assert runner.after_restart(runs, machine) is None             # told once


def test_what_windows_logged_about_a_restart(tmp_path, monkeypatch):
    asked, answers = [], [SimpleNamespace(returncode=0, stdout=RESTART), SimpleNamespace(returncode=0, stdout=""),
                          SimpleNamespace(returncode=5, stdout="")]
    monkeypatch.setattr(runner.subprocess, "run", lambda argv, **options: asked.append((argv, options)) or answers.pop(0))
    machine = runner.Machine(tmp_path)
    assert machine.restart_events(1.0).endswith("Microsoft-Windows-Kernel-Power event 41: 278, 0x0")
    argv, options = asked[0]
    assert argv[:3] == ["wevtutil", "qe", "System"] and options["creationflags"] == NO_WINDOW
    assert "Microsoft-Windows-WHEA-Logger" in argv[3] and "1970-01-01T00:00:01" in argv[3]
    assert "EventID=1074" in argv[3]
    assert machine.restart_events(1.0) == "Windows logged no crash, driver reset or hardware error."
    assert machine.restart_events(1.0) == "Windows' System log could not be read."



def test_a_waiting_system_update_stops_the_series_before_it_starts(machine, tmp_path, qapp):
    machine.boards = [{**BOARD, "Update waiting": "Yes"}]
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "A system update waits for a restart (Yes). Restart the board first, so "
                                    "the series runs on the system it keeps.")]
    assert not machine.on


def test_keys_lost_while_the_game_stands_still_do_no_harm(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.starting.connect(lambda: setattr(machine, "lost_until", machine.clock + 45))
    launch = machine.launch
    machine.launch = lambda profile: (launch(profile), setattr(machine, "page", "menu"))[0]     # the launcher's key came in
    found.start(threaded=False)
    assert seen["done"][0][0] is True and "Waiting" not in [args[1] for args in seen["ran"]]
    assert machine.pressed.count("up") > 3 and machine.runs == runner.RUNS


def test_the_thanks_of_a_first_start_are_closed(machine, tmp_path, qapp):
    machine.thanks = True
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"][0][0] is True and machine.pressed[:3] == ["enter", "enter", "up"]


@pytest.mark.parametrize("row", range(5))
def test_the_menu_is_seen_whichever_row_is_chosen(machine, tmp_path, qapp, row):
    machine.first_row = row                     # 21-12-2026: Quit Game was, and the app waited for a menu that was there
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"][0][0] is True and machine.runs == runner.RUNS


def test_the_steps_for_a_hand_fit_the_screen_the_game_shows(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    asked = []
    found.hand.connect(lambda text: (asked.append(text), setattr(machine, "by_hand_after", machine.waits + 5)))
    found.ran.connect(lambda run, state, average, _note: setattr(machine, "by_hand_after", 10**9)
                      if run == 3 and state == "Done" else None)
    machine.by_hand_after = 10**9
    found.start(threaded=False)                 # 21-12-2026: round 5 stood on its results, the text began at the menu
    assert asked == [hand.todo("The warm-up", SOTTR.by_hand), hand.todo("Run 4 of 5", SOTTR.by_hand_again)]
    assert "Results" not in asked[0] and "Results" in asked[1] and seen["done"][0][0] is True


def test_the_next_run_starts_as_soon_as_the_results_show(machine, tmp_path, qapp):
    found, _seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    times = [at for key, at in machine.keys_at if key == "r"]       # the fake game logs its results before the wait for them
    assert len(times) == runner.RUNS and all(later - at < runner.SHOWN_WAIT + 10 for at, later in zip(times, times[1:]))


def test_the_log_says_which_screens_came(machine, tmp_path, qapp):
    found, _seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    steps = (tmp_path / "runs" / runner.STEPS).read_text(encoding="utf-8")
    assert "Screen sottr-credits: seen after" in steps and "Key up: sent, until sottr-options" in steps


def test_a_series_waits_for_a_hand_as_long_as_it_takes(machine, tmp_path, qapp):
    machine.by_hand_after = 3000                # some 50 minutes: it gave up after 10 before (owner, 18-12-2026)
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(True, "5 runs count. Compare shows them.")]


def test_stop_while_it_waits_for_a_hand_ends_the_game(machine, tmp_path, qapp):
    machine.by_hand_after = 10_000
    found, seen = series(machine, tmp_path, qapp)
    asked = []
    found.hand.connect(lambda text: (asked.append(text), found.abandon()))
    found.start(threaded=False)
    assert asked == [hand.todo("The warm-up", SOTTR.by_hand)]
    assert seen["done"] == [(False, "Stopped by hand. The game was ended.")] and machine.killed == 1


def test_the_pointer_goes_away(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    measured = []
    found.measured.connect(lambda *args: measured.append(args))
    found.start(threaded=False)
    assert machine.pointer == runner.RUNS + 1                 # after the launcher and before each run
    assert [row for row, _values in measured] == list(range(runner.RUNS)) and measured[1][1]["GPU clock"] == "1800 MHz"


def test_each_run_has_its_readings_and_its_slowest_frames(machine, tmp_path, qapp):
    found, _seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    values = found.state["runs"][1]["gpu"]
    assert (values["GPU load"], values["Chip power"], values["Swap"], values["SSD write"]) == ("97 %", "95 W", "—", "0.4 MB/s")
    assert float(values[runner.LOW]) > 0 and not machine.reading_now
    written = sorted((tmp_path / "runs").glob("*.csv"))
    assert len(written) == runner.COUNTED and all(measures.READINGS in path.name for path in written)      # the warm-up has none
    assert written[0].read_text(encoding="utf-8").startswith("Time (s),GPU load (%),GPU clock (MHz)")


def test_a_warm_up_without_gpu_values_stops_the_series(machine, tmp_path, qapp):
    machine.gpu = False
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The board gave no GPU power, GPU clock, GPU temp in the warm-up. "
                                    "No run counts without them. The game was ended.")]
    assert machine.runs == 1 and not found.copied


def test_a_game_that_cannot_start_says_why(machine, tmp_path, qapp):
    machine.problem = "Shadow of the Tomb Raider cannot start. Its program is not there."
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, machine.problem)]


def test_a_gog_game_starts_by_itself(tmp_path, gog, monkeypatch):
    """No Steam, GOG Galaxy or launcher of its own beside it (owner, 19-12-2026)."""
    from test_games import gog_cyberpunk
    program = gog_cyberpunk(tmp_path, gog)
    started, opened = [], []
    monkeypatch.setattr(runner.subprocess, "Popen", lambda command, **options: started.append((command, options)))
    monkeypatch.setattr(runner, "open_path", lambda address: opened.append(address) or True)
    monkeypatch.setattr(runner, "allow_foreground", lambda: True)
    machine = runner.Machine(tmp_path)
    assert machine.launch(CYBERPUNK) == "" and not opened
    assert started[0][0] == [str(program), "--launcher-skip"] and started[0][1]["creationflags"] == runner.NO_WINDOW
    assert machine.launch(SOTTR) == "" and opened == ["steam://rungameid/750920"]       # GOG has not installed it


def test_the_board_is_made_ready_first_and_put_back_after(machine, tmp_path, qapp):
    found = runner.Series(SOTTR, machine, tmp_path / "runs", keys={"power-plan"})
    found.start(threaded=False)
    lines = (tmp_path / "runs" / runner.STEPS).read_text(encoding="utf-8").splitlines()
    assert [line.partition("  ")[2] for line in lines[1:7]] == [
        "Making the board ready", "Power plan: High performance", "Windows Defender's exclusions: read", "Settings: Screen 1920x1080 at 60 Hz",
        "Programs open: explorer.exe 194 MB", "Services running: 1. RpcSs"]
    assert machine.ready == [["power-plan"], "restored"]


def test_a_series_that_stops_puts_the_board_back_too(machine, tmp_path, qapp):
    machine.problem = "The game cannot start."
    runner.Series(SOTTR, machine, tmp_path / "runs", keys={"transparency"}).start(threaded=False)
    assert machine.ready == [["transparency"], "restored"]
