# SPDX-License-Identifier: GPL-3.0-or-later
"""The readings of a run: the GPU driver tool's answer, Windows' counters, and which readings belong to the benchmark."""

from __future__ import annotations

from pathlib import PureWindowsPath

from samples import DPM, TELEMETRY

from game_benchmark import measures


class Tool:
    def __init__(self, answers: bool = True) -> None:
        self.answers, self.asked = answers, []

    def lines(self, *args: str) -> list[str]:
        self.asked.append(args[0])
        return ({"dpm": DPM, "telemetry": TELEMETRY}[args[0]]) if self.answers else []


class Counters:
    def __init__(self, values: dict) -> None:
        self.found, self.closed = values, False

    def values(self) -> dict:
        return self.found

    def close(self) -> None:
        self.closed = True


def reader(tool, values: dict) -> measures.Reader:
    return measures.Reader(tool, "C:", lambda _letter: Counters(values), cpu=lambda: 40, ram=lambda: (6 * 2**30, 8 * 2**30),
                           swap=lambda: 2**29, nvme=lambda: [31, 48])


def test_the_gpus_power_is_the_graphics_part_and_its_temperature_the_smus():
    assert measures.gpu(DPM) == (0.2, 500.0, 43.5, 7.2, 34.4)
    assert measures.gpu(["no dpm here"]) == (None,) * 5


def test_a_reading_has_every_column():
    values = {"gpu_memory": {"a": 2**30}, "read": {"C:": 51.2e6}, "write": {"C:": 1e6}, "idle": {"C:": 75.0}}
    found = reader(Tool(), values).read(10.0)
    assert found == (10.0, 0.2, 500.0, 43.5, 1.0, 40, 46.0, 7.2, 34.4, 6.0, 0.5, 51.2, 1.0, 25.0, 48)
    assert len(found) == len(measures.COLUMNS) + 1


def test_the_drivers_tool_is_asked_for_the_gpu_every_5_seconds_and_the_temperatures_every_10():
    tool = Tool()
    run = reader(tool, {})
    found = [run.read(float(second)) for second in range(12)]
    assert tool.asked.count("dpm") == 3 and tool.asked.count("telemetry") == 2
    assert [sample[2] for sample in found] == [500.0, *[None] * 4, 500.0, *[None] * 4, 500.0, None]
    assert measures.means(found)["GPU clock"] == "500 MHz"          # a reading without it does not count
    run.close()
    assert run.counters.closed


def test_a_board_without_the_driver_gives_dashes():
    found = measures.means([reader(Tool(False), {}).read(1.0)])
    assert found["GPU power"] == found["SSD busy"] == found["CPU temp"] == "—" and found["RAM"] == "6.0 GB"


def test_the_drive_of_a_game():
    assert measures.drive(PureWindowsPath(r"D:\Games\One")) == "D:" and measures.drive(PureWindowsPath(r"\\nas\games")) == ""


def test_the_readings_of_the_benchmark_itself():
    samples = [(float(second),) + (None,) * len(measures.COLUMNS) for second in range(100)]
    assert [sample[0] for sample in measures.during(samples, 90.0, 3.0)] == [87.0, 88.0, 89.0, 90.0]
    assert measures.during(samples, 500.0, 3.0) == samples
