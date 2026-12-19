# SPDX-License-Identifier: GPL-3.0-or-later
"""A series on Windows with nobody at the keys: the agreed settings written, the board checked before every run, the warm-up left
out, a run with other settings refused, and a run started by hand when the keys do not start it."""

from __future__ import annotations

import pytest
from fake_game import BOARD, FakeMachine

from game_benchmark import frames, games, runner
from game_benchmark.profiles import SOTTR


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
    assert seen["done"] == [(True, "4 runs count. Compare shows them.")]
    done = [args for args in seen["ran"] if args[1] == "Done"]
    assert [args[0] for args in done] == [0, 1, 2, 3, 4] and done[0][3] == "Warm-up, does not count"
    assert [args[2] for args in done] == ["71.5", "72.5", "73.5", "74.5", "75.5"]
    assert sorted(path.name for path in (tmp_path / "runs").glob("*.txt")) == [path.name for path in found.copied]
    assert len(found.copied) == 4 and frames.read(found.copied[0]).game == "SOTTR"
    # From the bottom of the wrapping main menu: with or without a save, three times up is Options (17-12-2026)
    assert machine.pressed[:10] == ["enter", "up", "up", "up", "enter", "down", "down", "down", "enter", "r"]
    assert machine.pressed.count("r") == 5 and not machine.on          # and the game quit
    assert len(seen["checked"]) == 5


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
    assert seen["done"] == [(False, "The run had other settings: VSync.")]
    assert seen["ran"][-1][1:] == ("Refused", "71.5", "Other settings") and not found.copied


def test_a_board_that_changes_stops_the_series(machine, tmp_path, qapp):
    machine.boards = [dict(BOARD), dict(BOARD), {**BOARD, "Memory split": "4096 MB"}]
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The board changed: Memory split.")]
    assert len(found.copied) == 1 and seen["checked"][-1][1]["Memory split"] == "4096 MB"


def test_a_run_the_keys_do_not_start_is_started_by_hand(machine, tmp_path, qapp):
    machine.by_hand_after = 160                 # the menu's wait, both rounds of keys, and then a while
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert ("Waiting", "—", "Start the benchmark by hand") in [args[1:] for args in seen["ran"]]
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
    assert seen["done"] == [(False, "The game did not see a desktop of 1920 x 1080, Refresh rate: 60hz.")]


def test_a_running_game_or_one_never_started_is_refused(machine, tmp_path, qapp):
    machine.on = True
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "Shadow of the Tomb Raider is running. Quit it first.")]
    machine.on = False
    machine.has_game = False
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "Install Shadow of the Tomb Raider in Steam first.")]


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
    assert seen["done"] == [(False, "Run 3 hung: the game stood still for 60 s. The game was ended. "
                                    "Resume goes on from here.")]
    assert machine.killed == 1 and not machine.on
    saved = runner.load(tmp_path / "runs")
    assert [run["state"] for run in saved["runs"]] == ["Done", "Done", "Hung"] and runner.left(saved) == 3
    machine.frozen_run = None
    again, seen = series(machine, tmp_path, qapp, saved)
    again.start(threaded=False)
    assert seen["done"] == [(True, "3 runs count. Compare shows them.")]
    assert [args[0] for args in seen["ran"] if args[1] == "Done"] == [3, 4, 5, 6]      # a warm-up, then three
    assert runner.load(tmp_path / "runs") is None and len(list((tmp_path / "runs").glob("*.txt"))) == 4


def test_a_stopped_series_goes_on_with_the_runs_that_are_left(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.ran.connect(lambda run, state, *_: found.stop_after_this_run() if state == "Running" and run == 1 else None)
    found.start(threaded=False)
    saved = runner.load(tmp_path / "runs")
    assert runner.left(saved) == 3 and not saved["busy"]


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
    assert (runs / state["restarted"]).read_text() == "Windows keeps no lines of the boot before for this.\n"
    assert runner.after_restart(runs, machine) is None             # told once



def test_a_waiting_system_update_stops_the_series_before_it_starts(machine, tmp_path, qapp):
    machine.boards = [{**BOARD, "Update waiting": "Yes"}]
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "A system update waits for a restart (Yes). Restart the board first, so "
                                    "the series runs on the system it keeps.")]
    assert not machine.on


def test_keys_wait_until_the_game_stops_freezing(machine, tmp_path, qapp):
    machine.freezes = [50, 58]                  # clock times the game logs a freeze, during the menu's wait and after
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"][0][0] is True
    assert machine.first_key_at("down") >= 58 + runner.QUIET


def test_a_series_waits_for_a_hand_as_long_as_it_takes(machine, tmp_path, qapp):
    machine.by_hand_after = 3000                # some 50 minutes: it gave up after 10 before (owner, 18-12-2026)
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(True, "4 runs count. Compare shows them.")]


def test_stop_while_it_waits_for_a_hand_ends_the_game(machine, tmp_path, qapp):
    machine.by_hand_after = 10_000
    found, seen = series(machine, tmp_path, qapp)
    asked = []
    found.hand.connect(lambda text: (asked.append(text), found.abandon()))
    found.start(threaded=False)
    assert asked == [f"The keys did not start the benchmark. {SOTTR.by_hand}"]
    assert seen["done"] == [(False, "Stopped by hand. The game was ended.")] and machine.killed == 1


def test_the_pointer_goes_away(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    measured = []
    found.measured.connect(lambda *args: measured.append(args))
    found.start(threaded=False)
    assert machine.pointer == 6                 # after the launcher and before each run
    assert [row for row, _values in measured] == [0, 1, 2, 3, 4] and measured[1][1]["GPU clock"] == "1500 MHz"


def test_presentmon_records_the_menu_and_every_run(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(True, "4 runs count. Compare shows them.")]
    assert [seconds for _log, seconds, _runs in machine.recordings] == [3, 0, 0, 0, 0, 0]
    runs = runner.load(tmp_path / "runs") or found.state
    assert [run["frames"] for run in runs["runs"]] == [3800] * 5
    assert [run["presentmon"] for run in runs["runs"]] == ["1.csv", "2.csv", "3.csv", "4.csv", "5.csv"]


def test_without_presentmon_no_series(machine, tmp_path, qapp):
    machine.presentmon = False
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "PresentMon is missing. Install it with Win Quickfix's tools.")]
    assert machine.runs == 0


def test_presentmon_without_the_rights_stops_before_the_first_run(machine, tmp_path, qapp):
    machine.rights = False
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "PresentMon may not record. Turn on Performance Log Users in Win Quickfix, then "
                                    "sign out and in again.")]
    assert machine.runs == 0


def test_a_warm_up_presentmon_did_not_record_stops_the_series(machine, tmp_path, qapp):
    machine.recorded = 0
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "PresentMon recorded 0 frames of the warm-up. No run counts without its log.")]
    assert machine.runs == 1 and not found.copied and machine.ended >= 3


def test_a_warm_up_without_gpu_values_stops_the_series(machine, tmp_path, qapp):
    machine.gpu = False
    found, seen = series(machine, tmp_path, qapp)
    found.start(threaded=False)
    assert seen["done"] == [(False, "The GPU driver's tool measured no GPU power, GPU clock, GPU temp in the warm-up. "
                                    "No run counts without them.")]
    assert machine.runs == 1 and not found.copied
