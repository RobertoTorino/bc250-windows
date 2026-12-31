# SPDX-License-Identifier: GPL-3.0-or-later
"""Far Cry 6 from Ubisoft Connect: its settings file, its report, the frames PresentMon records beside it, and a series with nobody at
the keys."""

from __future__ import annotations

import pytest
from fake_game import FC6_FILE, FakeFarCry6, farcry6_report

from game_benchmark import frames, games, logs, recorder, runner
from game_benchmark.profiles import CYBERPUNK, FARCRY6


@pytest.fixture
def machine(tmp_path):
    return FakeFarCry6(tmp_path / "board")


def series(machine, tmp_path):
    found = runner.Series(FARCRY6, machine, tmp_path / "runs")
    seen = {"done": [], "ran": []}
    found.done.connect(lambda *args: seen["done"].append(args))
    found.ran.connect(lambda *args: seen["ran"].append(args))
    found.start(threaded=False)
    return found, seen


def test_a_series_runs_five_times_and_four_count(machine, tmp_path, qapp):
    found, seen = series(machine, tmp_path)
    assert seen["done"] == [(True, "5 runs count. Compare shows them.")]
    assert machine.runs == runner.RUNS and not machine.on and not machine.popup
    assert machine.recordings == ["start", "stop"] * runner.RUNS
    assert machine.pointer_in_run == runner.RUNS                                  # it is away while a run is on screen
    log = frames.read(found.copied[0], frames.WINDOWS)
    assert log.game == "FarCry6Trial" and abs(len(log.times) - 1350) <= 3    # the cut is on a tick of 0.1 s
    assert found.copied[0].name.endswith("_frametimes_2026-12-23_01-12-00.csv")
    averages = [float(args[2]) for args in seen["ran"] if args[1] == "Done"]
    assert len(averages) == runner.RUNS and all(abs(average - 45) <= 0.2 for average in averages)
    entry = logs.read(logs.files(tmp_path / "none", tmp_path / "runs"))[0]
    assert entry.game == "Far Cry 6" and entry.values["GPU load"] == "97 %"


def test_a_start_that_ubisoft_connect_loses_is_done_once_more(machine, tmp_path, qapp):
    machine.refused = 1
    _found, seen = series(machine, tmp_path)
    assert seen["done"][0][0] is True and len(machine.launched) == 2
    assert machine.launched[1] - machine.launched[0] >= runner.START_AGAIN


def test_a_game_that_never_comes_is_asked_for_twice_only(machine, tmp_path, qapp):
    machine.refused = 9
    _found, seen = series(machine, tmp_path)
    assert seen["done"] == [(False, "The game's launcher did not open.")] and len(machine.launched) == 2


def test_the_message_of_ubisoft_connect_does_not_always_come(machine, tmp_path, qapp):
    machine.popup = False
    _found, seen = series(machine, tmp_path)
    assert seen["done"][0][0] is True and "shift+f2" not in machine.pressed


def test_a_run_with_another_scale_stops_the_series(machine, tmp_path, qapp):
    machine.wrong = {"Resolution_Scale": "1.00"}
    _found, seen = series(machine, tmp_path)
    assert seen["done"] == [(False, "The run had other settings: Resolution Scale. The game was ended.")]


def test_a_warm_up_without_frames_stops_the_series(machine, tmp_path, qapp):
    machine.frames_missing = {1}
    _found, seen = series(machine, tmp_path)
    assert seen["done"] == [(False, f"{recorder.NOTHING} The game was ended.")] and machine.runs == 1


def test_a_later_run_without_frames_does_not_count(machine, tmp_path, qapp):
    machine.frames_missing = {3}
    found, seen = series(machine, tmp_path)
    assert seen["done"] == [(True, "4 runs count. Compare shows them.")] and len(found.copied) == 4
    assert runner.left(runner.load(tmp_path / "runs")) == 1             # Resume does the one that is left


def test_without_presentmon_nothing_starts(machine, tmp_path, qapp):
    machine.no_recorder = recorder.MISSING
    _found, seen = series(machine, tmp_path)
    assert seen["done"] == [(False, recorder.MISSING)] and machine.shown == "off"


def test_the_agreed_settings_are_written_and_the_rest_stays(tmp_path):
    path = tmp_path / FARCRY6.settings
    path.write_bytes(FC6_FILE.replace("\n", "\r\n").encode())
    assert games.write_attributes(path, FARCRY6) == 1                    # only the scale differs from the game's own
    assert path.read_bytes().decode() == FC6_FILE.replace("\n", "\r\n").replace('ResolutionScale="1"', 'ResolutionScale="2"')
    assert games.write_attributes(path, FARCRY6) == 0
    path.write_text(FC6_FILE.replace(' Quality="high"', ""), encoding="utf-8")
    with pytest.raises(games.GameError, match="lack RenderProfile/Quality"):
        games.write_attributes(path, FARCRY6)
    with pytest.raises(games.GameError, match="Start the game once"):
        games.write_attributes(tmp_path / "missing.xml", FARCRY6)


def test_the_report_is_read(tmp_path):
    path = tmp_path / FARCRY6.report
    path.write_text(farcry6_report(49, 2910, [48, 50]), encoding="utf-8")
    found = games.read_result(path)
    assert (found.average, found.frames, found.seconds) == (49.0, 2910, [48.0, 50.0])
    assert games.differences(found, FARCRY6) == []
    path.write_text("<html></html>", encoding="utf-8")                  # still being written
    with pytest.raises(games.GameError):
        games.read_result(path)


def test_the_run_is_cut_out_of_the_recording():
    run = [1000 / rate for rate in range(40, 70) for _ in range(rate)]
    around = [16.0] * 300
    found = recorder.cut(around + run + around, [float(rate) for rate in range(40, 70)])
    assert abs(len(found) - len(run)) <= 8 and abs(sum(found) - 30_000) < 200
    with pytest.raises(recorder.RecordError, match="do not fit"):
        recorder.cut(around + run[::2] + around * 5, [float(rate) for rate in range(40, 70)])
    with pytest.raises(recorder.RecordError, match="not the whole benchmark"):
        recorder.cut(run, [50.0] * 5)
    with pytest.raises(recorder.RecordError, match="do not fit"):
        recorder.cut([16.0] * 50, [50.0] * 30)


class Process:
    def __init__(self) -> None:
        self.ended = False

    def poll(self):
        return 0 if self.ended else None

    def wait(self, timeout=None):
        return 0


def test_a_recording_starts_and_stops_by_its_name(tmp_path):
    started, ran = [], []
    found = recorder.Recorder(tmp_path / "data", lambda: tmp_path / "PresentMon.exe",
                              lambda argv, **_: started.append(argv) or Process(), lambda argv, **_: ran.append(argv))
    assert found.stop() is None and not ran
    found.start("FarCry6Trial.exe")
    assert started[0][1:3] == ["--process_name", "FarCry6Trial.exe"] and recorder.SESSION in started[0]
    assert found.stop() == tmp_path / "data" / "recording.csv"
    assert ran == [[str(tmp_path / "PresentMon.exe"), "--terminate_existing_session", "--session_name", recorder.SESSION]]
    missing = recorder.Recorder(tmp_path, lambda: None)
    assert missing.problem() == recorder.MISSING
    with pytest.raises(recorder.RecordError):
        missing.start("FarCry6Trial.exe")


def test_ubisoft_connect_installs_and_starts_it(tmp_path, monkeypatch):
    assert games.source(tmp_path, FARCRY6) == "Not installed" and games.place(tmp_path, FARCRY6) is None
    program = tmp_path / "Far Cry 6 Trial/bin/FarCry6Trial.exe"
    program.parent.mkdir(parents=True)
    program.write_bytes(b"MZ")
    monkeypatch.setattr(games, "_ubisoft_folder", lambda number: str(program.parents[1]) if number == "61402" else "")
    assert games.source(tmp_path, FARCRY6) == "Ubisoft" and games.place(tmp_path, FARCRY6) == program.parents[1]
    assert games.picture(FARCRY6) == program and games.launch_address(FARCRY6) == "uplay://launch/61402/0"
    assert games.store(FARCRY6) == "Ubisoft Connect" and games.store(CYBERPUNK) == "GOG"
