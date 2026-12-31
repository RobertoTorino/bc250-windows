# SPDX-License-Identifier: GPL-3.0-or-later
"""Cyberpunk 2077 from GOG: its settings file, its folder per run and its frames.csv, and a
series with nobody at the keys."""

from __future__ import annotations

import json

import pytest
from fake_game import FakeCyberpunk, FakeMachine, cyberpunk_settings

from game_benchmark import frames, games, hand, runner
from game_benchmark.profiles import CYBERPUNK, SOTTR


def test_the_agreed_settings_are_written_with_their_place_in_a_list(tmp_path):
    path = tmp_path / "UserSettings.json"
    path.write_text(json.dumps(cyberpunk_settings(**{"/graphics/presets/ResolutionScaling": "FSR2",
                                                    "/graphics/advanced/LODPreset": "Low"})), encoding="utf-8")
    assert games.write_settings(path, CYBERPUNK) == 2
    options = {f"{g['group_name']}/{o['name']}": o for g in json.loads(path.read_text())["data"] for o in g["options"]}
    assert options["/graphics/presets/ResolutionScaling"]["value"] == "Off"
    assert options["/graphics/advanced/LODPreset"] == {"name": "LODPreset", "type": "string_list", "value": "High",
                                                        "index": 2, "values": ["Low", "Medium", "High"]}
    assert games.write_settings(path, CYBERPUNK) == 0


def test_settings_without_an_agreed_value_are_refused(tmp_path):
    path = tmp_path / "UserSettings.json"
    data = cyberpunk_settings()
    data["data"][0]["options"].pop(0)
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(games.GameError, match="lack /graphics/presets/QuickPresets"):
        games.write_settings(path, CYBERPUNK)
    with pytest.raises(games.GameError, match="Start the game once"):
        games.write_settings(tmp_path / "missing.json", CYBERPUNK)


def test_a_run_folder_is_counted_when_it_comes_and_when_it_ends(tmp_path):
    assert games.run_folders(tmp_path / "none") == (0, 0)
    (tmp_path / "benchmark_1").mkdir()
    assert games.run_folders(tmp_path) == (1, 0)
    (tmp_path / "benchmark_1" / games.SUMMARY).write_text("{}", encoding="utf-8")
    assert games.run_folders(tmp_path) == (1, 1)


def test_a_series_runs_five_times_and_four_count(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    done = []
    found.done.connect(lambda *args: done.append(args))
    found.start(threaded=False)
    assert done == [(True, "5 runs count. Compare shows them.")]
    assert len(found.copied) == runner.COUNTED and all(games.FRAMETIMES in path.name for path in found.copied)
    log = frames.read(found.copied[0])
    assert log.game == "Cyberpunk2077" and len(log.times) == 400
    first = ["space", "space", "down", "up", "enter", "3", "3", "3", "b", "enter"]
    assert machine.pressed[:len(first)] == first and machine.pressed.count("b") == runner.RUNS and not machine.on
    options = {f"{g['group_name']}/{o['name']}": o["value"]
               for g in json.loads(machine.settings_file.read_text())["data"] for o in g["options"]}
    assert options["/graphics/presets/ResolutionScaling"] == "Off"


def test_a_run_with_upscaling_stops_the_series(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    machine.wrong = {"FSR2Enabled": True}
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    done = []
    found.done.connect(lambda *args: done.append(args))
    found.start(threaded=False)
    assert done == [(False, "The run had other settings: FSR2Enabled. The game was ended.")] and not found.copied


def test_a_series_writes_its_steps(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    found.start(threaded=False)
    steps = (tmp_path / "runs" / runner.STEPS).read_text(encoding="utf-8")
    assert "Start: Cyberpunk 2077" in steps and "Key space: sent, on cyberpunk-intro, 1.00" in steps
    assert "Runs begun 1, ended" in steps and "Done: 5 counted" in steps
    assert "Game window: minimized, restored to 790x444" in steps     # before the keys (owner, 18-12-2026)
    assert "Game window: 790x444, brought to the front" in steps


@pytest.mark.parametrize("intro, late", [(40.0, 0.0), (0.0, 12.0), (90.0, 3.0)])
def test_each_key_waits_for_its_screen_and_none_is_lost(tmp_path, qapp, intro, late):
    """21-12-2026: on timers the first Space came 40 s after the title screen could take it, and the keys for Settings
    came while the main menu was still building. The video skipped, a video that is over with a slow title screen, a
    long video skipped."""
    machine = FakeCyberpunk(tmp_path / "board")
    machine.intro, machine.late = intro, late
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    machine.launch(CYBERPUNK)
    started = machine.clock
    assert found._keys(CYBERPUNK.to_benchmark) and machine.runs == 1
    first = ["space", "space", "down", "up", "enter", "3", "3", "3", "b", "enter"]
    skipped = intro > 0                                 # Space skips the video; without one there is nothing to skip
    assert machine.pressed == (first if skipped else first[1:])
    title_key = machine.keys_at[1 if skipped else 0][1]
    assert 0 <= title_key - (started + late) <= 2.5     # Space as soon as the title screen takes it
    assert machine.first_key_at("down") - title_key >= 5.0      # the menu's keys only once it is built


def test_the_keys_stop_where_a_screen_does_not_come(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    machine.hidden = True
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    machine.launch(CYBERPUNK)
    started = machine.clock
    assert not found._keys(CYBERPUNK.to_benchmark)
    assert machine.pressed == [] and machine.clock - started >= 180
    assert "Screen cyberpunk-title: NOT seen in 180 s, 0.30 at most" in (tmp_path / "runs" / runner.STEPS).read_text(encoding="utf-8")


def test_a_run_that_starts_by_the_last_of_the_keys_pressed_again_counts(tmp_path, qapp):
    """21-12-2026: the keys pressed once more took 39 s, and the 30 s for the start ended while they were pressed."""
    machine = FakeMachine(tmp_path / "board")
    machine.on, machine.page = True, "display"
    found = runner.Series(SOTTR, machine, tmp_path / "runs")
    keys = (("enter", 20.0), ("r", 3.0))                # enter starts nothing in the fake game, R starts a run
    assert found._started(machine.folder, machine.log, 0, keys)
    assert machine.pressed == ["enter", "r"]


def test_a_screen_that_does_not_come_asks_for_a_hand(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    machine.hidden, machine.by_hand_after = True, 400
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    asked = []
    found.hand.connect(lambda text: (asked.append(text), setattr(machine, "hidden", False)))
    found.start(threaded=False)
    assert asked == [hand.todo("The warm-up", CYBERPUNK.by_hand)] and machine.runs == runner.RUNS
