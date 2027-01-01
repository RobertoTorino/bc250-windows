# SPDX-License-Identifier: GPL-3.0-or-later
"""The Driver page and its runs, with a bc250bench of the test's own."""

from __future__ import annotations

import json
import re
import sys

import pytest

from bc250_core import kmd
from bc250_core.elevated import Declined
from bc250_core.theme import ORANGE
from fake_game import BOARD
from game_benchmark import driver_bench as bench
from game_benchmark import driver_page, history, main_window, painted, warm_up_logs, well_known
from test_main_window import window  # noqa: F401 (a fixture)

PROBE = "PROBE: adapter=AMD_BC-250 vendor=1002 device=13FE feature_level=12_1 shader_model=6.6 budget_mb=11000"
FPS = {"fill": 43.2, "draws": 188.5, "shapes": 88.0, "textures": 61.7, "smoke": 64.7, "effects": 52.6}
CPU = {"fill": 0.05, "draws": 4.48, "shapes": 0.25, "textures": 0.22, "smoke": 0.54, "effects": 13.6}


SCORES = {"steelnomad": [1773, 1766, 1773, 1773, 1777, 1777], "geekbench": [84682, 89891, 88986, 89944, 87646, 90984]}


class FakeKnown:
    """A well-known test that gives SCORES in turn."""

    def __init__(self, tool: FakeTool, key: str) -> None:
        self.tool, self.key, self.left = tool, key, list(SCORES[key])

    def run(self) -> tuple[dict[str, int], str]:
        self.tool.ran.append(self.key)
        self.tool.after()
        if self.tool.known_wrong == self.key:
            raise well_known.KnownError("It gave no result.")
        points = round(self.left.pop(0) * self.tool.faster)
        parts = {name: points for name in well_known.test(self.key).names}
        return {well_known.TOTAL: points, **parts}, "https://browser.geekbench.com/v7/gpu/1" if parts else ""

    def close(self) -> None:
        self.tool.ran.append("close")


class FakeLogs:
    """The driver's logs: what was turned on and off, among the runs."""

    def __init__(self, tool: FakeTool) -> None:
        self.tool = tool

    def begin(self) -> None:
        self.tool.ran.append("begin")

    def turn(self, on: bool) -> None:
        self.tool.ran.append("on" if on else "off")

    def end(self) -> None:
        self.tool.ran.append("end")


class FakeTool:
    """Every scene on a driver of the test's own; *slower* makes the processor's part of a scene longer."""

    def __init__(self) -> None:
        self.probe, self.values = PROBE, {**BOARD, "GPU driver": "40.7.216.122", "Driver file": "aaaaaaaaaaaa"}
        self.slower: dict[str, float] = {}
        self.asked: list[tuple[str, ...]] = []
        self.wrong = ""
        self.others = ""
        self.version = 1
        self.ran: list[str] = []                        # the well-known tests' runs, and the logs
        self.faster, self.known_wrong, self.there = 1.0, "", set(bench.ALL)
        self.after = lambda: None                       # what happens during a run
        self.versions = {"steelnomad": ["2.32"], "geekbench": ["7.1.2"]}         # one a look; the last stays

    def new_driver(self, version: str, file: str, **slower: float) -> None:
        self.values = {**self.values, "GPU driver": version, "Driver file": file}
        self.slower = slower

    def ask(self, *arguments: str, seconds: float) -> str:
        self.asked.append(arguments)
        self.ran += [bench.OURS] * (arguments[0] == "--scene" and arguments[1] == bench.SCENES[0].key)
        if arguments == ("--probe",):
            return self.probe + "\n"
        if self.wrong:
            raise bench.BenchError(self.wrong)
        self.after()
        given = dict(zip(arguments[::2], arguments[1::2]))
        scene = given["--scene"]
        cpu = CPU[scene] + self.slower.get(scene, 0.0)
        frame = 1000 / FPS[scene] + self.slower.get(scene, 0.0)
        with open(given["--frames"], "w", encoding="utf-8") as file:
            file.write("\n".join([f"{frame:.3f}"] * 500 + ["60.0"]))
        size = next(one.size[0] for one in bench.SCENES if one.key == scene)
        return (f"BENCH: scene={scene} version={self.version} api=d3d12 {size}={given['--' + size]} avg_fps={1000 / frame:.2f} "
                f"frame_ms={frame:.3f} gpu_ms={1000 / FPS[scene] - CPU[scene]:.3f} cpu_ms={cpu:.3f}\n")

    def trace(self, _seconds: int):
        found = kmd.Governor(0x000700D8, 1800, 67.0, 98.0, chip_watts=120.0, busy_avg=98.0)
        return lambda: [(at, found) for at in (500, 5000, 9000, 40000)]

    def in_the_way(self, _chosen) -> str:
        return self.others

    def installed(self, key: str) -> bool:
        return key in self.there

    def version_of(self, key: str) -> str:
        found = self.versions[key]
        return found.pop(0) if len(found) > 1 else found[0]

    def known(self, key: str) -> FakeKnown:
        return FakeKnown(self, key)

    def logs(self, _folder) -> FakeLogs:
        return FakeLogs(self)

    def board(self) -> dict[str, str]:
        return dict(self.values)


@pytest.fixture
def tool():
    return FakeTool()


def run(folder, tool, minute: int = 0, chosen=bench.ALL) -> bench.Result:
    """A whole test, as if it was made at *minute*: two tests in one second would share a file."""
    ended = []
    worker = bench.Bench(folder, tool, chosen)
    worker.done.connect(lambda result, text: ended.append((result, text)))
    worker.start(threaded=False)
    result, text = ended[0]
    assert result is not None, text
    return later(folder, result, 60 * minute - 3600)


def later(folder, result: bench.Result, seconds: int) -> bench.Result:
    (folder / result.name).unlink()
    result.started += seconds
    result.times = [[since + seconds, until + seconds] for since, until in result.times]
    bench.keep(folder, result)
    return result


def test_the_scenes_take_turns_and_the_warm_up_does_not_count(qapp, tmp_path, tool):
    result = run(tmp_path, tool)
    scenes = [asked[1] for asked in tool.asked if asked[0] == "--scene"]
    assert scenes == [scene.key for scene in bench.SCENES] * bench.RUNS
    assert result.value("fill", "avg_fps") == pytest.approx(43.2, abs=0.01)
    assert result.value("fill", "clock") == 1800 and result.value("fill", "load") == 98 and result.value("fill", "temp") == 67
    assert max(ms for _second, ms in result.lines["draws"]) == 60           # the stutter is in the line
    assert not (tmp_path / bench.FRAMES).exists()
    assert bench.load(tmp_path) == [result]
    assert all(len(runs) == bench.RUNS - bench.FIRST == 5 for runs in result.scenes.values()) and len(result.warm_up) == len(bench.SCENES)


def test_a_part_is_the_average_of_the_runs_that_count(qapp, tmp_path, tool):
    """No single run is the truth, not the middle one either (owner, 29-12-2026)."""
    result = run(tmp_path, tool)
    for one, rate in zip(result.scenes["fill"], (40.0, 40.0, 40.0, 45.0, 50.0)):
        one["avg_fps"] = rate
    result.warm_up["fill"]["avg_fps"] = 10.0
    assert result.value("fill", "avg_fps") == 43.0


def test_an_older_result_has_no_warm_up(qapp, tmp_path, tool):
    """The baseline of 29-12-2026 was made before it."""
    result = run(tmp_path, tool)
    path = tmp_path / result.name
    record = json.loads(path.read_text(encoding="utf-8"))
    del record["warm_up"]
    path.write_text(json.dumps(record), encoding="utf-8")
    assert bench.load(tmp_path)[0].warm_up == {} and bench.load(tmp_path)[0].value("fill", "avg_fps") == result.value("fill", "avg_fps")


@pytest.mark.parametrize("change, said", [
    ({"probe": PROBE.replace("13FE", "73BF")}, "not the BC-250's"), ({"probe": "nothing"}, "said nothing"),
    ({"wrong": "The driver test failed: the device was removed."}, "the device was removed")])
def test_no_result_is_kept_of_a_test_that_failed(qapp, tmp_path, tool, change, said):
    for name, value in change.items():
        setattr(tool, name, value)
    ended = []
    worker = bench.Bench(tmp_path, tool)
    worker.done.connect(lambda result, text: ended.append((result, text)))
    worker.start(threaded=False)
    assert ended[0][0] is None and said in ended[0][1] and bench.load(tmp_path) == []


def test_no_test_while_the_driver_logs_every_draw(monkeypatch):
    assert bench.traced({}) == ""
    assert "BC250_DRAW_STATS is set" in bench.traced({"BC250_DRAW_STATS": "1"})


def test_the_program_that_fails_says_why(tmp_path, monkeypatch):
    """A real process, so its exit code and its words are read as those of bc250bench.exe."""
    monkeypatch.setattr(bench, "program", lambda: sys.executable)
    with pytest.raises(bench.BenchError, match="failed: the GPU did not answer in 30 seconds"):
        bench.Tool().ask("-c", "print('ERROR: the GPU did not answer in 30 seconds'); raise SystemExit(3)", seconds=30)
    with pytest.raises(bench.BenchError, match="did not end in 1 seconds"):
        bench.Tool().ask("-c", "import time; time.sleep(30)", seconds=1)
    monkeypatch.setattr(bench, "program", lambda: tmp_path / bench.PROGRAM)
    with pytest.raises(bench.BenchError, match="did not start"):
        bench.Tool().ask("--probe", seconds=5)


def test_the_scene_the_board_went_down_in_is_said_once(tmp_path):
    (tmp_path / bench.MARKER).write_text("scene=draws api=d3d12\r\n", encoding="utf-8")
    assert bench.left_over(tmp_path) == "Small draws" and bench.left_over(tmp_path) == ""


def test_a_result_that_cannot_be_read_is_left_out(tmp_path):
    (tmp_path / "2026-12-28_10.00.00.json").write_text("{", encoding="utf-8")
    (tmp_path / "2026-12-28_11.00.00.json").write_text(json.dumps({"other": 1}), encoding="utf-8")
    assert bench.load(tmp_path) == []


def test_a_new_driver_is_compared_with_the_one_before(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    assert bench.other(bench.load(tmp_path), "") is None
    again = run(tmp_path, tool, 1)
    assert bench.other(bench.load(tmp_path), "") is None                    # the same driver build
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb", draws=0.9)
    new = run(tmp_path, tool, 2)
    assert bench.other(bench.load(tmp_path), "").name == again.name
    assert bench.other(bench.load(tmp_path), old.name).name == old.name     # the baseline comes first
    assert [round(bench.change(new, old, scene), 1) for scene in bench.SCENES] == [0.0, -14.5, 0.0, 0.0, 0.0, 0.0]
    said = " ".join(bench.look(new, old, {"Far Cry 6": (-2.6, True), "Cyberpunk 2077": (0.2, False)}))
    assert "Direct3D 12 part" in said and "Far Cry 6 is slower too." in said


def test_a_scene_that_changed_is_not_compared(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    tool.version = 2
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb")
    new = run(tmp_path, tool, 1)
    assert bench.change(new, old, bench.SCENES[0]) is None


def test_a_scene_the_older_result_lacks_is_not_compared(qapp, tmp_path, tool):
    """A result from before the scene was there: the others are compared, and the page says only what it knows."""
    old = run(tmp_path, tool)
    del old.scenes["shapes"], old.lines["shapes"]
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb")
    new = run(tmp_path, tool, 1)
    assert bench.change(new, old, bench.SCENES[2]) is None and bench.change(new, old, bench.SCENES[0]) == 0
    page = driver_page.DriverPage()
    page.show_results([old, new], "", [])
    assert [row.words() for row in page.rows] == ["the same", "the same", "88.0 FPS", "the same", "the same", "the same"]


def test_another_board_is_named(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb")
    tool.values["Windows"] = "another one"
    tool.probe = PROBE.replace("6.6", "6.7")
    said = " ".join(bench.look(run(tmp_path, tool, 1), old, {}))
    assert "The board was not the same" in said and "shader model 6.6, now 6.7" in said


@pytest.mark.parametrize("changes, said", [
    ([None, None], "The first result"), ([0.2, -0.4], "as fast as"),
    ([0.2, -13.3], "Of 2 parts, the new driver is slower in 1 and the same in 1"),
    ([2.0, -13.3, 0.0], "slower in 1, faster in 1 and the same in 1")])
def test_the_verdict(changes, said):
    assert said in bench.verdict(dict(zip(bench.SCENES, changes)))


def test_a_scene_whose_runs_differ_more_needs_a_larger_change():
    draws, textures = bench.SCENES[1], bench.SCENES[3]
    assert "as fast as" in bench.verdict({draws: -9.5}) and "slower in 1" in bench.verdict({draws: -10.5})
    assert textures.clear == 2 and "as fast as" in bench.verdict({textures: -1.5}) and "slower in 1" in bench.verdict({textures: -2.5})


def test_the_warm_up_begins_after_the_scene_has_loaded():
    trace = [(at, kmd.Governor(0x000700D8, clock, None, 0.0)) for at, clock in ((3000, 500), (6500, 500), (8000, 1800))]
    assert bench.measured(trace, 5)["clock"] == 1800 and bench.measured(trace)["clock"] < 1800
    assert "temp" not in bench.measured(trace) and bench.measured([]) == {}         # no reading is no value


def test_textures_name_the_video_memory(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb")
    new = run(tmp_path, tool, 1)
    for one in new.scenes["textures"]:
        one["move_ms"], one["frame_ms"] = 3.0, one["frame_ms"] + 3
    assert "manages the video memory" in bench.cause(new, old, bench.SCENES[3])


def test_new_effects_name_the_translation(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb", effects=2.0)
    assert "15.6 ms to translate a new effect, and it needed 13.6 ms" in bench.cause(run(tmp_path, tool, 1), old, bench.SCENES[5])


def series(title: str, driver: str, averages: list[float], started: float) -> history.Series:
    runs = [{"average": f"{value}", "counts": True} for value in averages]
    return history.Series(id=f"{started}", started=started, game=title, system="Windows", board={"GPU driver": driver}, runs=runs)


def test_the_games_come_from_their_own_series(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb")
    new = run(tmp_path, tool, 1)
    found = bench.games(new, old, [series("Far Cry 6", "40.7.216.122", [50.0, 50.1, 49.9], 1),
                                   series("Far Cry 6", "40.8.0.0", [48.0, 48.1, 47.9], 2),
                                   series("Cyberpunk 2077", "40.7.216.122", [68.0], 1)])
    assert found["Far Cry 6"][0] == pytest.approx(-4.0) and found["Far Cry 6"][1] and found["Cyberpunk 2077"] is None


# --- The page -------------------------------------------------------------------------------------------------------

def test_the_page_from_no_result_to_a_comparison(window, tool):  # noqa: F811
    window.tool, page, seen = tool, window.driver_page, []
    tool.after = lambda: seen.append((page.head.text(), page.progress.done, page.progress.isHidden() or not page.baseline.isHidden()))
    window.show_page(main_window.DRIVER)
    window.show()
    window.grab()
    assert page.head.text().startswith("No result yet") and page.baseline.isHidden()
    assert window.box_area.isHidden() and window.add_button.isHidden() and window.refresh_button.isHidden()
    window.start_driver()
    assert page.head.text().startswith("✓ Test done. The first result") and page.progress.isHidden() and window.said == ""
    assert driver_page.accent() in page.head.styleSheet() and page.rows[0].words() == "43.2 FPS"
    assert seen[13] == ("Testing the driver: Small draws, run 2 of 5", 13, False)
    assert not page.baseline.isHidden() and page.baseline.lit and page.baseline.text() == "Baseline"
    page.baseline.click()
    assert not page.baseline.isEnabled() and page.baseline.text() == "✓ Baseline" and window.said.startswith("Kept.")
    assert window.settings.value(main_window.BASELINE_KEY) == page.new.name
    window.show_driver()
    assert page.baseline.text() == "✓ Baseline"                     # and at the next start
    folder = window.runs_folder / bench.FOLDER
    first = later(folder, bench.load(folder)[0], -60)
    window.settings.setValue(main_window.BASELINE_KEY, first.name)
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb", draws=0.9)
    window.start_driver()
    assert page.baseline.isEnabled() and page.baseline.text() == "Baseline"
    assert page.rows[1].words() == "14.5% slower" and page.rows[1].lit and page.rows[0].words() == "the same"
    assert page.scene_title.text().startswith("Small draws")
    window.grab()
    page.rows[0].click()
    assert page.scene_title.text().startswith("Heavy pixels")
    window.show_page(main_window.BENCHMARK)
    assert not window.box_area.isHidden() and not window.add_button.isHidden()


def test_the_page_says_to_close_steam_and_never_scrolls(window, tool, qapp):  # noqa: F811
    """The scene Textures needs almost all of the memory (owner, 28-12-2026). The line is there before every test."""
    window.tool, page, seen = tool, window.driver_page, []

    def look() -> None:
        qapp.processEvents()
        high = page.minimumSizeHint().height() <= round(737 * page.line.scale)      # the room at 1920 x 1080
        seen.append((page.before.isHidden(), high))
    tool.after = look
    window.show_page(main_window.DRIVER)
    window.show()
    look()
    assert "Close Steam" in page.before.text()
    window.start_driver()
    look()
    assert seen[0] == seen[-1] == (False, True) and set(seen[1:-1]) == {(True, True)}


def test_stop_keeps_no_half_result(window, tool):  # noqa: F811
    window.tool = tool
    window.show_page(main_window.DRIVER)
    tool.after = window.stop
    window.start_driver()
    assert len([asked for asked in tool.asked if asked[0] == "--scene"]) == 1
    assert bench.load(window.runs_folder / bench.FOLDER) == [] and window.said.startswith("Stopped")
    assert window.bench is None and window.exit_keys


def test_one_at_a_time(window, tool, monkeypatch):  # noqa: F811
    """No series during a driver test, and no driver test beside a game."""
    window.tool = tool
    window.show_page(main_window.DRIVER)
    tool.after = window.start_series
    window.start_driver()
    assert window.series is None and not window.preparing
    monkeypatch.setattr(window.machine, "running", lambda _program: True)
    tool.asked.clear()
    window.start_driver()
    assert tool.asked == [] and window.said.startswith("Close ")


def test_no_test_while_steam_or_3dmark_runs(window, tool):  # noqa: F811
    """Their services too, and one that an update let Windows start by itself (owner, 29-12-2026)."""
    def said(*names: str, automatic: str = "") -> str:
        return bench.in_the_way(["explorer.exe", *names], lambda service: service == automatic)
    assert said() == "" and said("Steam.exe", "steamwebhelper.exe") == "Close Steam first."
    assert said("3DMarkSteelNomad.exe").startswith("Close 3DMark first.")
    assert said("FMSISvc.exe") == "The service of 3DMark still runs. Restart Windows and leave 3DMark closed."
    assert "The service of Steam still runs." in said("SteamService.exe")
    assert "starts the service of 3DMark by itself" in said("FMSISvc.exe", automatic="Futuremark SystemInfo Service")
    assert said(automatic="Futuremark SystemInfo Service") == ""
    assert bench.in_the_way(["FMSISvc.exe"], lambda _service: False, [well_known.STEEL]) == ""      # it needs its own service
    assert bench.in_the_way(["3DMark.exe"], lambda _service: False, [well_known.STEEL]) == "Close 3DMark first."
    window.tool, tool.others = tool, "Close Steam first."
    window.show_page(main_window.DRIVER)
    window.start_driver()
    assert tool.asked == [] and window.bench is None and window.said == "Close Steam first."


def test_slower_is_our_orange():
    assert painted.SLOWER == ORANGE and driver_page.word(-3.3, True) == "3.3% slower"


# --- The well-known tests -------------------------------------------------------------------------------------------

def test_the_drivers_logs_are_on_in_the_warm_up_only(qapp, tmp_path, tool):
    """Writing them takes time (owner, 29-12-2026). A program that started with them on closes before the runs that count."""
    result = run(tmp_path, tool)
    one = ["on", "geekbench", "close", "off"] + ["geekbench"] * 5 + ["close"]
    assert tool.ran == ["begin", "on", bench.OURS, "off"] + [bench.OURS] * 5 + one + [
        name.replace("geekbench", "steelnomad") for name in one] + ["end"]
    assert result.score("steelnomad") == pytest.approx(1773.2) and result.score("geekbench") == pytest.approx(89490.2)
    assert result.known_warm_up["geekbench"][well_known.TOTAL] == 84682 and len(result.pages["geekbench"]) == 6
    assert bench.load(tmp_path) == [result]


def test_a_test_that_fails_leaves_the_whole_ones(qapp, tmp_path, tool):
    tool.known_wrong, ended = "steelnomad", []
    worker = bench.Bench(tmp_path, tool)
    worker.done.connect(lambda result, text: ended.append((result, text)))
    worker.start(threaded=False)
    assert ended == [(None, "It gave no result.")] and tool.ran[-2:] == ["close", "end"]
    kept, = bench.load(tmp_path)
    assert kept.scenes and set(kept.known) == {"geekbench"}


def test_one_test_alone_keeps_the_others_of_that_driver(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb")
    tool.faster = 1.1
    run(tmp_path, tool, 30, [well_known.STEEL])
    new, before = bench.pair(bench.load(tmp_path), old.name)
    assert not new.scenes and bench.score_change(new, before, "steelnomad") == pytest.approx(10, abs=0.1)
    assert bench.score_change(new, before, "geekbench") is None
    assert bench.verdict({}, {well_known.TESTS[0]: 10.0}) == "The new driver is 10.0% faster in 3DMark Steel Nomad"
    run(tmp_path, tool, 45, [bench.OURS])
    new, before = bench.pair(bench.load(tmp_path), old.name)
    assert new.scenes and new.score("steelnomad") and len(new.times) == 2 and before.score("geekbench")


def test_a_test_is_not_compared_with_itself(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    run(tmp_path, tool, 30, [well_known.STEEL])
    new, before = bench.pair(bench.load(tmp_path), old.name)
    assert not new.scenes and before.scenes and set(new.known) == {"steelnomad"}


def test_play_asks_which_tests(window, tool, monkeypatch):  # noqa: F811
    opened = []
    monkeypatch.setattr(main_window.popups.Menu, "open_under", lambda menu, _button: opened.append(menu))
    window.tool, tool.there = tool, {bench.OURS, well_known.GEEKBENCH}
    window.show_page(main_window.DRIVER)
    window.play_button.click()
    assert [(action.text(), action.isEnabled()) for action in opened[0].actions()] == [
        ("All that are installed, about 36 minutes", True), ("Parts of the driver, about 16 minutes", True),
        ("3DMark Steel Nomad, not installed", False), ("Geekbench 7, about 20 minutes", True)]
    opened[0].actions()[3].trigger()
    assert set(tool.ran) == {"begin", "on", "off", "end", "geekbench", "close"}


def test_the_tiles_and_the_peaks(window, tool):  # noqa: F811
    window.tool, page = tool, window.driver_page
    window.show_page(main_window.DRIVER)
    window.show()
    assert page.tiles[0].points is None
    window.start_driver()
    steel, geekbench = page.tiles
    assert steel.words() == "" and round(steel.points) == 1773 and steel.before == "Average of 5 runs"
    folder = window.runs_folder / bench.FOLDER
    first = later(folder, bench.load(folder)[0], -60)
    window.settings.setValue(main_window.BASELINE_KEY, first.name)
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb")
    tool.faster = 1.05
    window.start_driver()
    assert steel.words() == "5.0% faster" and geekbench.words() == "5.0% faster" and steel.before.startswith("was 1,773. ")
    assert page.chosen is geekbench and not page.peaks.isHidden() and page.line.isHidden()      # our own parts are the same
    assert [peak.clear for peak in page.peaks.found].count(False) == 4          # those with a limit of 5% and more
    window.grab()
    steel.click()
    assert [peak.name for peak in page.peaks.found] == [f"Run {number}" for number in range(1, 6)]
    window.grab()
    page.rows[0].click()
    assert page.peaks.isHidden() and not page.line.isHidden()
    assert "3DMark Steel Nomad is 5.0% faster." in page.look.text() and "In Geekbench, " in page.look.text()


class FakeDesk(well_known.Desk):
    """A board with 3DMark and Geekbench on it. *screens* are what it shows, one after the other."""

    def __init__(self) -> None:
        super().__init__()
        self.now, self.screens, self.clicked, self.files = 0.0, [], [], {"3DMark-SteelNomad-1700-1.3dmark-result"}
        self.windows, self.said, self.tabs, self.gives, self.deaf = set(), "", 0, "3DMark-SteelNomad-1773-2.3dmark-result", 0

    def sleep(self, seconds):  # type: ignore[override]
        self.now += seconds

    def clock(self):  # type: ignore[override]
        return self.now

    def saved(self):
        return set(self.files)

    def start(self, _key):
        self.windows.add("3DMark")

    def ask(self, _key, *_arguments, seconds):
        return self.said

    def open(self, _address):
        self.windows.add("AMD BC-250 - Geekbench - Google Chrome")
        return True

    def words(self):
        return self.screens.pop(0) if len(self.screens) > 1 else self.screens[0]

    def click(self, x, y):
        self.clicked.append((x, y))
        if self.deaf:
            self.deaf -= 1
            return
        self.files |= {self.gives} if self.gives else set()

    def there(self, title):
        return any(re.search(title, name) for name in self.windows)

    front = there

    def wheel(self, _title, _notches):
        pass

    def close(self, title):
        self.windows = {name for name in self.windows if not re.search(title, name)}

    def close_tab(self):
        self.tabs += 1
        self.windows.clear()


HOME = "439|409|62|14|Nomad\n516|535|26|10|RUN\n1167|535|26|10|RUN"            # as Windows read it on the board, 29-12-2026


def test_steel_nomad_is_started_with_its_button():
    desk = FakeDesk()
    moving = well_known.words(HOME.replace("516|535", "471|503"))
    desk.screens = [[], moving, *[well_known.words(HOME)] * 2, well_known.words("150|733|30|10|RUN\n191|733|40|10|AGAIN")]
    steel = well_known.SteelNomad(desk)
    assert steel.run() == ({well_known.TOTAL: 1773}, "") and desk.clicked == [(529, 540)]
    desk.gives = "3DMark-SteelNomad-1777-3.3dmark-result"
    assert steel.run()[0] == {well_known.TOTAL: 1777} and desk.clicked[1] == (211, 738)
    steel.close()
    assert not desk.there("3DMark")
    desk.gives, desk.deaf = "3DMark-SteelNomad-1774-4.3dmark-result", 2
    assert steel.run()[0] == {well_known.TOTAL: 1774} and len(desk.clicked) == 5       # two presses did nothing
    desk.gives = ""
    with pytest.raises(well_known.KnownError, match="did not start"):
        steel.run()
    desk.screens = [[]]
    with pytest.raises(well_known.KnownError, match="did not show the button"):
        steel.run()


def test_the_button_of_steel_nomad_and_not_of_light():
    """Made-up screens: Steel Nomad Light was not seen in 3DMark on the board."""
    light = "439|409|62|14|Nomad\n510|409|40|14|Light\n516|535|26|10|RUN"
    under = "439|409|62|14|Nomad\n400|428|40|14|Light\n516|535|26|10|RUN"
    both = light + "\n1090|409|62|14|Nomad\n1167|535|26|10|RUN"
    assert well_known.button(well_known.words(light)) is None and well_known.button(well_known.words(under)) is None
    assert well_known.button(well_known.words(both)) == (1180, 540)
    assert well_known.button(well_known.words(light + "\n191|733|40|10|AGAIN")) is None
    assert well_known.button(well_known.words(HOME)) == (529, 540)


def test_a_test_that_was_updated_is_not_compared(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    assert old.versions == {"steelnomad": "2.32", "geekbench": "7.1.2"} and bench.load(tmp_path)[0].versions == old.versions
    tool.versions["steelnomad"], tool.faster = ["2.33"], 1.05
    new = run(tmp_path, tool, 1)
    assert bench.score_change(new, old, "steelnomad") is None and bench.score_change(new, old, "geekbench") is not None
    assert "3DMark Steel Nomad was updated from 2.32 to 2.33, so its scores are not compared." in bench.look(new, old, {})
    old.versions = {}                                   # an older result does not say it
    assert bench.score_change(new, old, "steelnomad") is not None
    tool.versions["geekbench"], ended = ["7.1.2", "7.1.2", "7.2.0"], []
    worker = bench.Bench(tmp_path, tool, ["geekbench"])
    worker.done.connect(lambda result, text: ended.append((result, text)))
    worker.start(threaded=False)
    assert ended[0][0] is None and "was updated during the test, from 7.1.2 to 7.2.0" in ended[0][1]


def test_a_failed_steel_nomad_says_why():
    desk = FakeDesk()
    desk.screens, desk.gives = [well_known.words(HOME)], "3DMark-SteelNomad-FAILED-5.3dmark-result"
    desk.reason = lambda: well_known.why("workload: x\nMessage: Exclusive full screen mode is not available. Possible reason\n")
    with pytest.raises(well_known.KnownError, match="could not switch to full screen"):
        well_known.SteelNomad(desk).run()
    assert well_known.why("Message: one\nMessage: The GPU was lost\r\n") == "3DMark says: The GPU was lost"
    assert well_known.why("") == "3DMark gave no reason."


def test_a_running_test_is_marked_for_logwatch(tmp_path):
    seen, tool = [], FakeTool()
    tool.after = lambda: seen.append((tmp_path / bench.TESTING).is_file())
    bench.Bench(tmp_path, tool, [bench.OURS]).work()
    assert seen and all(seen) and not (tmp_path / bench.TESTING).exists()
    tool.wrong = "It broke."
    bench.Bench(tmp_path, tool, [bench.OURS]).work()
    assert not (tmp_path / bench.TESTING).exists()


# The numbers of a real run. The words Score and Blur were misread, so a row is known by its first word
PARTS = dict(zip(well_known.test("geekbench").names, (88445, 104546, 184149, 115961, 106307, 55477, 116810, 97651, 54908, 67621, 61562)))
PRINTED = """Upload succeeded.
  https://browser.geekbench.com/v7/gpu/557240
  https://browser.geekbench.com/v7/gpu/557240/claim?key=123456
  GPU Score                    89730"""


def page_with(scores: dict[str, int]) -> list[well_known.Word]:
    lines = ["398|300|45|15|GPU", "448|300|90|15|Performance"]
    for number, (name, points) in enumerate(scores.items()):
        first, _, rest = name.partition(" ")
        lines += [f"415|{400 + 52 * number}|70|12|{first}", f"494|{400 + 52 * number}|30|12|{rest.replace('Blur', 'Slur')}",
                  f"660|{401 + 52 * number}|40|10|{points}", f"600|{417 + 52 * number}|90|10|129.7"]
    return well_known.words("\n".join(lines))


def test_geekbench_is_read_from_its_page():
    desk = FakeDesk()
    desk.said, desk.screens = PRINTED, [[], page_with(PARTS)]
    scores, page = well_known.Geekbench(desk).run()
    assert scores == {well_known.TOTAL: 89730, **PARTS} and page == "https://browser.geekbench.com/v7/gpu/557240" and desk.tabs == 1


def test_a_number_that_is_misread_never_counts():
    desk = FakeDesk()
    desk.said, desk.screens = PRINTED, [page_with({**PARTS, "RAW": 110810})]
    assert well_known.Geekbench(desk).run()[0] == {well_known.TOTAL: 89730} and desk.tabs == 2
    desk.said = "No internet"
    with pytest.raises(well_known.KnownError, match="internet"):
        well_known.Geekbench(desk).run()


# --- The logs of the warm-up ---------------------------------------------------------------------------------------

def test_the_copy_as_administrator_only_knows_on_and_off(tmp_path):
    flag, done, words = tmp_path / "flag", [], iter(["off", "on", "on", "format c:", "off", "on"])

    def alive() -> bool:
        if (word := next(words, None)) is None:
            return False
        flag.write_text(word)
        return True
    assert warm_up_logs.hold(1, flag, lambda minutes: done.append(minutes) or 0, alive) == 0
    assert done == ["10", "0", "10", "0"]                       # and off when the app is gone
    flag.unlink()
    assert warm_up_logs.hold(1, flag, done.append, lambda: True) == 0 and len(done) == 4


def test_without_an_administrator_the_test_goes_on(tmp_path):
    def declined(_argv):
        raise Declined
    logs = warm_up_logs.WarmUpLogs(tmp_path, declined)
    assert not logs.begin() and not logs.turn(True) and not (tmp_path / warm_up_logs.FLAG).exists()
    left = [0]
    logs = warm_up_logs.WarmUpLogs(tmp_path, lambda _argv: None, lambda: left[0], lambda _seconds: left.__setitem__(0, 10))
    assert logs.begin() and logs.turn(True) and (tmp_path / warm_up_logs.FLAG).read_text() == "on"
    assert not logs.turn(False) and not logs.ready              # it stayed on: the other copy ends, and turns it off
