# SPDX-License-Identifier: GPL-3.0-or-later
"""The Driver page and its runs, with a bc250bench of the test's own."""

from __future__ import annotations

import json
import sys

import pytest

from bc250_core.theme import ORANGE
from fake_game import BOARD
from game_benchmark import driver_bench as bench
from game_benchmark import driver_page, history, main_window
from test_main_window import window  # noqa: F401 (a fixture)

PROBE = "PROBE: adapter=AMD_BC-250 vendor=1002 device=13FE feature_level=12_1 shader_model=6.6 budget_mb=11000"
FPS = {"fill": 43.2, "draws": 188.5}
CPU = {"fill": 0.05, "draws": 4.48}


class FakeTool:
    """Every scene on a driver of the test's own; *slower* makes the processor's part of a scene longer."""

    def __init__(self) -> None:
        self.probe, self.values = PROBE, {**BOARD, "GPU driver": "40.7.216.122", "Driver file": "aaaaaaaaaaaa"}
        self.slower: dict[str, float] = {}
        self.asked: list[tuple[str, ...]] = []
        self.wrong = ""
        self.version = 1
        self.after = lambda: None                       # what happens during a run

    def new_driver(self, version: str, file: str, **slower: float) -> None:
        self.values = {**self.values, "GPU driver": version, "Driver file": file}
        self.slower = slower

    def ask(self, *arguments: str, seconds: float) -> str:
        self.asked.append(arguments)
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
        size = "iterations" if scene == "fill" else "draws"
        return (f"BENCH: scene={scene} version={self.version} api=d3d12 {size}={given['--' + size]} avg_fps={1000 / frame:.2f} "
                f"frame_ms={frame:.3f} gpu_ms={1000 / FPS[scene] - CPU[scene]:.3f} cpu_ms={cpu:.3f}\n")

    def trace(self, _seconds: int):
        row = ["0"] * 28
        row[4], row[12], row[16], row[27] = "1800", "980", "67000", "120000"
        return lambda: "\n".join(["ms,clock", *(",".join([str(at), *row[1:]]) for at in (500, 5000, 9000, 40000))])

    def board(self) -> dict[str, str]:
        return dict(self.values)


@pytest.fixture
def tool():
    return FakeTool()


def run(folder, tool, minute: int = 0) -> bench.Result:
    """A whole test, as if it was made at *minute*: two tests in one second would share a file."""
    ended = []
    worker = bench.Bench(folder, tool)
    worker.done.connect(lambda result, text: ended.append((result, text)))
    worker.start(threaded=False)
    result, text = ended[0]
    assert result is not None, text
    return later(folder, result, 60 * minute - 3600)


def later(folder, result: bench.Result, seconds: int) -> bench.Result:
    (folder / result.name).unlink()
    result.started += seconds
    bench.keep(folder, result)
    return result


def test_the_scenes_take_turns_and_the_middle_run_counts(qapp, tmp_path, tool):
    result = run(tmp_path, tool)
    scenes = [asked[1] for asked in tool.asked if asked[0] == "--scene"]
    assert scenes == [scene.key for scene in bench.SCENES] * bench.RUNS
    assert result.value("fill", "avg_fps") == pytest.approx(43.2, abs=0.01)
    assert result.value("fill", "clock") == 1800 and result.value("fill", "load") == 98 and result.value("fill", "temp") == 67
    assert max(ms for _second, ms in result.lines["draws"]) == 60           # the stutter is in the line
    assert not (tmp_path / bench.FRAMES).exists()
    assert bench.load(tmp_path) == [result]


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
    with pytest.raises(bench.BenchError, match="failed: the GPU did not answer in 30 s"):
        bench.Tool().ask("-c", "print('ERROR: the GPU did not answer in 30 s'); raise SystemExit(3)", seconds=30)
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
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb", draws=0.18)
    new = run(tmp_path, tool, 2)
    assert bench.other(bench.load(tmp_path), "").name == again.name
    assert bench.other(bench.load(tmp_path), old.name).name == old.name     # the baseline comes first
    assert [round(bench.change(new, old, scene), 1) for scene in bench.SCENES] == [0.0, -3.3]
    said = " ".join(bench.look(new, old, {"Far Cry 6": (-2.6, True), "Cyberpunk 2077": (0.2, False)}))
    assert "Direct3D 12 part" in said and "Far Cry 6 is slower too." in said


def test_a_scene_that_changed_is_not_compared(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    tool.version = 2
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb")
    new = run(tmp_path, tool, 1)
    assert bench.change(new, old, bench.SCENES[0]) is None


def test_another_board_is_named(qapp, tmp_path, tool):
    old = run(tmp_path, tool)
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb")
    tool.values["Windows"] = "another one"
    tool.probe = PROBE.replace("6.6", "6.7")
    said = " ".join(bench.look(run(tmp_path, tool, 1), old, {}))
    assert "The board was not the same" in said and "shader model 6.6, now 6.7" in said


@pytest.mark.parametrize("changes, said", [
    ([None, None], "The first result"), ([0.2, -0.4], "as fast as"),
    ([0.2, -3.3], "Of 2 parts, the new driver is slower in 1 and the same in 1"),
    ([2.0, -3.3, 0.0], "slower in 1, faster in 1 and the same in 1")])
def test_the_verdict(changes, said):
    assert said in bench.verdict(changes)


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
    tool.after = lambda: seen.append((page.head.text(), page.progress.done, page.progress.isHidden()))
    window.show_page(main_window.DRIVER)
    window.show()
    window.grab()
    assert page.head.text().startswith("No result yet") and not window.baseline_button.isEnabled()
    assert window.box_area.isHidden() and window.add_button.isHidden() and window.refresh_button.isHidden()
    window.play_button.click()
    assert page.head.text().startswith("✓ Test done. The first result") and page.progress.isHidden() and window.said == ""
    assert driver_page.accent() in page.head.styleSheet() and page.rows[0].words() == "43.2 FPS"
    assert seen[5] == ("Testing the driver: Small draws, run 3 of 5", 5, False)
    window.baseline_button.click()
    assert not window.baseline_button.isEnabled()
    folder = window.runs_folder / bench.FOLDER
    first = later(folder, bench.load(folder)[0], -60)
    window.settings.setValue(main_window.BASELINE_KEY, first.name)
    tool.new_driver("40.8.0.0", "bbbbbbbbbbbb", draws=0.18)
    window.play_button.click()
    assert page.rows[1].words() == "3.3% slower" and page.rows[1].lit and page.rows[0].words() == "the same"
    assert page.scene_title.text().startswith("Small draws")
    window.grab()
    page.rows[0].click()
    assert page.scene_title.text().startswith("Heavy pixels")
    window.show_page(main_window.BENCHMARK)
    assert not window.box_area.isHidden() and not window.add_button.isHidden()


def test_stop_keeps_no_half_result(window, tool):  # noqa: F811
    window.tool = tool
    window.show_page(main_window.DRIVER)
    tool.after = window.stop
    window.play_button.click()
    assert len([asked for asked in tool.asked if asked[0] == "--scene"]) == 1
    assert bench.load(window.runs_folder / bench.FOLDER) == [] and window.said.startswith("Stopped")
    assert window.bench is None and window.exit_keys


def test_one_at_a_time(window, tool, monkeypatch):  # noqa: F811
    """No series during a driver test, and no driver test beside a game."""
    window.tool = tool
    window.show_page(main_window.DRIVER)
    tool.after = window.start_series
    window.play_button.click()
    assert window.series is None and not window.preparing
    monkeypatch.setattr(window.machine, "running", lambda _program: True)
    tool.asked.clear()
    window.play_button.click()
    assert tool.asked == [] and window.said.startswith("Close ")


def test_slower_is_our_orange():
    assert driver_page.ORANGE == ORANGE and driver_page.word(-3.3, True) == "3.3% slower"
