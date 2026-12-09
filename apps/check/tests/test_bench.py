# SPDX-License-Identifier: GPL-3.0-or-later
"""Test 42's results: the BENCH line, the baseline, the scores and the history, in the engine's own formats."""

from __future__ import annotations

import json

import pytest

from board_test import bench, graph

# A run on the board (09-12-2026), as board-test.ps1 writes it: the report's line and the history
BENCH_LINE = ("2026-12-09 17:29:35 - BENCH: cpu_single=3738.1 cpu_multi=23202.2 gpu_fp32=6137.7 gpu_copy=189 "
              "cpu_score= cpu1_score= gpu_score= cores=6 threads=12 cus=24 gpu_mhz=1967")
HISTORY = (
    "date,cores,threads,cus,gpu_max_mhz,gpu_mhz,mitigations,cpu_single,cpu_multi,gpu_fp32,gpu_copy_gbps,cpu_score,"
    "gpu_score,windows_build\n"
    "2026-12-09 17:29:35,6,12,24,2000,1967,on,3738.1,23202.2,6137.7,189,,,26300\n"
    "2026-12-10 09:12:00,6,12,,2000,1950,off,3800,24000.5,7000,190,103,114,26300\n"
)
BASELINE = {"date": "2026-12-01 10:00:00", "cpu_model": "AMD BC-250", "cores": 6, "threads": 12, "cus": 24,
            "gpu_max_mhz": 2000, "gpu_mhz": 1967, "mitigations": "on", "windows_build": 26300, "bench_seconds": 20,
            "cpu_single": 3700, "cpu_multi": 23000, "gpu_fp32": 6000, "gpu_copy_gbps": 189}


@pytest.fixture(autouse=True)
def folders(tmp_path, monkeypatch):
    """The report folder under a temporary %LOCALAPPDATA%, and a temporary Desktop copy."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setattr(graph, "desktop_dir", lambda: tmp_path / "desktop" / "bc250-board-test")
    reports = tmp_path / "local" / "bc250-windows-suite" / "win-check" / "reports"
    desktop = tmp_path / "desktop" / "bc250-board-test"
    reports.mkdir(parents=True)
    desktop.mkdir(parents=True)
    return reports, desktop


def test_the_baseline_has_its_fixed_place(folders):
    assert bench.baseline_path() == folders[0] / "bench-baseline.json"


def test_bench_line_with_and_without_the_time():
    found = bench.parse_bench_line(BENCH_LINE)
    assert found == {"cpu_single": "3738.1", "cpu_multi": "23202.2", "gpu_fp32": "6137.7", "gpu_copy": "189",
                     "cores": "6", "threads": "12", "cus": "24", "gpu_mhz": "1967"}
    assert bench.parse_bench_line(BENCH_LINE.split(" - ", 1)[1]) == found
    assert bench.parse_bench_line("2026-12-09 17:29:35 - INFO: Result saved") is None


def test_the_last_bench_line_of_a_report(tmp_path):
    report = tmp_path / "20261209-172910_test-42.log"
    later = BENCH_LINE.replace("cpu_score= cpu1_score= gpu_score=", "cpu_score=101 cpu1_score=101 gpu_score=102")
    report.write_text("\n".join(["2026-12-09 17:29:10 - [TEST 42] Performance Benchmark (CPU and GPU score)",
                                 BENCH_LINE, later, "2026-12-09 17:29:36 - All tests completed."]),
                      encoding="utf-8-sig")
    assert bench.bench_from_report(report)["cpu_score"] == "101"
    assert bench.bench_from_report(tmp_path / "missing.log") is None


def test_scores_against_the_baseline():
    result = bench.parse_bench_line(BENCH_LINE)
    assert bench.scores_for(result, BASELINE) == (101, 101, 102)
    assert bench.score("0", "100") is None and bench.score("50", "") is None


def test_without_a_baseline_the_stored_scores_count():
    assert bench.scores_for(bench.parse_bench_line(BENCH_LINE), None) == (None, None, None)
    stored = {"cpu_score": "103", "gpu_score": "114"}           # the history has no single-thread score
    assert bench.scores_for(stored, None) == (103, None, 114)


def test_baseline_files(folders):
    path = bench.baseline_path()
    assert bench.current_baseline() is None
    path.write_text(json.dumps(BASELINE), encoding="utf-8-sig")
    assert bench.current_baseline()["cpu_multi"] == 23000
    path.write_text("[1, 2]", encoding="utf-8")
    assert bench.load_baseline(path) is None
    path.write_text("{not json", encoding="utf-8")
    assert bench.load_baseline(path) is None


def test_describe_baseline():
    assert bench.describe_baseline(None).startswith("No baseline yet.")
    assert bench.describe_baseline(BASELINE).startswith("Baseline (= 100): 6C/12T, 24 CUs, ~1967 MHz")


def test_history_from_the_report_folder_first(folders):
    reports, desktop = folders
    assert bench.load_history() == [] and bench.last_result() is None
    (desktop / bench.HISTORY_NAME).write_text(HISTORY.splitlines()[0] + "\n", encoding="ascii")
    (reports / bench.HISTORY_NAME).write_text(HISTORY, encoding="ascii")
    rows = bench.load_history()
    assert [r["date"] for r in rows] == ["2026-12-09 17:29:35", "2026-12-10 09:12:00"]
    assert bench.last_result()["gpu_score"] == "114"


def test_history_dialog(qapp, folders):
    reports, _desktop = folders
    (reports / bench.HISTORY_NAME).write_text(HISTORY, encoding="ascii")
    dialog = bench.BenchHistoryDialog(BASELINE)
    titles = [t for t, _k in bench.BenchHistoryDialog.COLUMNS]
    newest = {t: dialog.table.item(0, c).text() for c, t in enumerate(titles)}
    assert newest["Date"] == "2026-12-10 09:12:00" and newest["Cores/threads"] == "6C/12T"
    assert newest["CPU score"] == "104" and newest["CPU 1T score"] == "103" and newest["GPU score"] == "117"
    assert newest["Windows build"] == "26300" and newest["CUs"] == ""
    dialog.close()
