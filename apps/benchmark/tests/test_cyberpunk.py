# SPDX-License-Identifier: GPL-3.0-or-later
"""Cyberpunk 2077 from Steam: how Steam starts it, its settings file, its folder per run and its frames.csv, and a
series with nobody at the keys."""

from __future__ import annotations

import json

import pytest
from fake_game import FakeCyberpunk, cyberpunk_settings

from game_benchmark import frames, games, runner
from game_benchmark.profiles import CYBERPUNK


def test_steam_starts_it_by_its_number():
    assert games.launch_address(CYBERPUNK) == "steam://rungameid/1091500"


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
    assert done == [(True, "4 runs count. Compare shows them.")]
    assert len(found.copied) == 4 and all(games.FRAMETIMES in path.name for path in found.copied)
    log = frames.read(found.copied[0])
    assert log.game == "Cyberpunk2077" and len(log.times) == 400
    first = ["enter", "space", "down", "up", "enter", "3", "3", "3", "left", "enter", "enter"]
    assert machine.pressed[:len(first)] == first and not machine.on
    assert len(machine.recordings) == 6         # PresentMon: the main menu, then every run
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
    assert done == [(False, "The run had other settings: FSR2Enabled.")] and not found.copied


def test_a_series_writes_its_steps(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    found.start(threaded=False)
    steps = (tmp_path / "runs" / runner.STEPS).read_text(encoding="utf-8")
    assert "Start: Cyberpunk 2077" in steps and "Key enter: sent, then 5 s" in steps
    assert "Runs begun 1, ended" in steps and "Done: 4 counted" in steps
    assert "Game window: minimized, restored to 790x444" in steps     # before the keys (owner, 18-12-2026)
    assert "Game window: 790x444, brought to the front" in steps


def test_after_a_run_the_keys_are_the_owners():
    """Settings opens on the tab of the last time: after a run 3 once and Up twice (owner, 18-12-2026)."""
    assert [name for name, _ in CYBERPUNK.again] == ["esc", "enter", "space", "down", "up", "enter", "3", "up", "up",
                                                     "enter", "enter"]
    # Space only after the loading screen: with 15 s it was lost, and every key after it (19-12-2026)
    for table in (CYBERPUNK.again, CYBERPUNK.later, CYBERPUNK.quit):
        assert table[:3] == (("esc", 5.0), ("enter", 35.0), ("space", 8.0))


def test_from_the_third_run_on_the_keys_press_no_3():
    """Settings opens on the tab of the last time: Video from the third run of a game on (owner, 18-12-2026)."""
    assert [name for name, _ in CYBERPUNK.later] == ["esc", "enter", "space", "down", "up", "enter", "up", "up", "enter",
                                                     "enter"]


def test_a_series_uses_table_1_then_2_then_3(tmp_path, qapp):
    machine = FakeCyberpunk(tmp_path / "board")
    runner.Series(CYBERPUNK, machine, tmp_path / "runs").start(threaded=False)
    tables = []
    for name in machine.pressed:
        if name == "esc" or not tables:
            tables.append([])
        tables[-1].append(name)
    names = [[name for name, _ in table] for table in (CYBERPUNK.to_benchmark, CYBERPUNK.again, CYBERPUNK.later)]
    assert tables[:5] == [names[0], names[1], names[2], names[2], names[2]]


def test_a_run_the_second_round_of_keys_starts_needs_no_hand(tmp_path, qapp):
    """The hand window took the game out of full screen although the second round had started the run (18-12-2026)."""
    machine = FakeCyberpunk(tmp_path / "board")
    started = machine.run
    rounds = []

    def lost_once():
        rounds.append(machine.clock)
        if len(rounds) not in (1, 3):           # the first round of the first two runs starts nothing
            started()

    machine.run = lost_once
    found = runner.Series(CYBERPUNK, machine, tmp_path / "runs")
    asked, done = [], []
    found.hand.connect(asked.append)
    found.done.connect(lambda *args: done.append(args))
    found.start(threaded=False)
    assert not asked and done == [(True, "4 runs count. Compare shows them.")]
    assert len(rounds) == 7                     # five runs, two of them with a second round


def test_the_game_quits_from_the_main_menu():
    """Back to the main menu as after a run, then Mods, Credits and Quit Game, which asks nothing."""
    assert [name for name, _ in CYBERPUNK.quit] == ["esc", "enter", "space", "down", "down", "down", "enter"]


def test_the_first_key_counts_from_the_games_window(tmp_path, qapp):
    """With Steam closed the window came 10 s later, and keys timed from the press on Start were lost (19-12-2026)."""
    machine = FakeCyberpunk(tmp_path / "board")
    launch, window = machine.launch, machine.window
    at = []
    machine.launch = lambda profile: at.append(machine.clock) or launch(profile)
    machine.window = lambda title: window(title) if machine.clock >= at[0] + 20 else None
    runner.Series(CYBERPUNK, machine, tmp_path / "runs").start(threaded=False)
    assert machine.keys_at[0][0] == "enter" and machine.keys_at[0][1] >= at[0] + 20 + CYBERPUNK.first_key
