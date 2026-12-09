# SPDX-License-Identifier: GPL-3.0-or-later
"""The graph window reads the engine's CSV files in their own formats and draws one chart per panel."""

from __future__ import annotations

import json

import pytest
from PyQt6.QtCore import QPoint

from board_test import bench, graph

# Test 41 on the board (09-12-2026): no administrator, so no CPU temperature
STRESS = (
    "elapsed_s,gfx_mhz,gpu_busy_pct,vram_used_mib,shared_used_mib,gpu_temp_c,gpu_power_w,gfx_mv,tsi_c,board_c,fan_rpm,"
    "cpu_load_pct,cpu_mhz_avg,cpu_temp_c,cpu_queue\n"
    "0,2000,90,2289,315,60.5,125.4,981,58,41.5,1920,100,3481,,11\n"
    "4,2000,95,2295,315,62.6,127.6,981,62,41.5,2072,100,3481,,6\n"
    "7,2000,95,2296,315,62.9,121.3,981,62,41.5,2054,100,3481,,7\n"
    "10,2000,100,2293,315,63.8,122.3,981,63,41.5,2086,100,3481,,12\n"
)
HISTORY = (
    "date,cores,threads,cus,gpu_max_mhz,gpu_mhz,mitigations,cpu_single,cpu_multi,gpu_fp32,gpu_copy_gbps,cpu_score,"
    "gpu_score,windows_build\n"
    "2026-12-09 17:29:35,6,12,24,2000,1967,on,3738.1,23202.2,6137.7,189,,,26300\n"
    "2026-12-10 09:12:00,6,12,,2000,1950,off,3800,24000.5,7000,190,103,114,26300\n"
)
# Test 43's write test: 256 MiB per row, with the drive temperature
DISK = "elapsed_s,written_gib,write_mbps,drive_temp_c\n" + "".join(
    f"{i * 0.2:.1f},{(i + 1) / 4:.2f},{3000 if i < 8 else 900},{45 + i}\n" for i in range(16))
# Test 44's history, written by Windows PowerShell with a byte order mark and CRLF
SPEEDTEST = ("﻿date,adapter,link_mbps,server,isp,ping_ms,jitter_ms,down_mbps,up_mbps,down_latency_ms,"
             "up_latency_ms,packet_loss_pct\r\n"
             "2026-12-09 16:11:02,Ethernet,1000,Example - Town,Example ISP,5.12,0.80,940.10,93.44,18.20,40.33,0.00\r\n"
             "2026-12-10 08:01:40,Ethernet,,Example - Town,Example ISP,6.02,1.10,910.00,92.00,22.00,160.10,0.00\r\n")
BASELINE = {"date": "2026-12-01 10:00:00", "cores": 6, "threads": 12, "cus": 24, "gpu_mhz": 1967,
            "cpu_single": 3700, "cpu_multi": 23000, "gpu_fp32": 6000}


@pytest.fixture(autouse=True)
def folders(tmp_path, monkeypatch):
    """The report folder under a temporary %LOCALAPPDATA%, and a temporary Desktop copy."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    desktop = tmp_path / "desktop" / "bc250-board-test"
    desktop.mkdir(parents=True)
    monkeypatch.setattr(graph, "desktop_dir", lambda: desktop)
    reports = tmp_path / "local" / "bc250-windows-suite" / "win-check" / "reports"
    reports.mkdir(parents=True)
    return reports, desktop


@pytest.fixture
def no_dialogs(monkeypatch):
    """What would have opened: the message boxes' texts and the graph windows' files."""
    shown: list[str] = []
    monkeypatch.setattr(graph.QMessageBox, "information", lambda _p, _t, text: shown.append(text))
    monkeypatch.setattr(graph.GraphDialog, "exec", lambda self: shown.append(self.path.name))
    return shown


def _dialog(path):
    dialog = graph.GraphDialog(path)
    dialog.resize(1150, 780)
    dialog.show()
    assert not dialog.grab().isNull()         # every chart paints
    return dialog


def _series(dialog) -> dict[str, list[str]]:
    return {chart.title: [label for label, _color in chart.series] for chart in dialog.charts}


def test_kind_of_each_file():
    assert graph.kind_of(STRESS.split("\n")[0].split(",")) == "stress"
    assert graph.kind_of(DISK.split("\n")[0].split(",")) == "disk"
    assert graph.kind_of(HISTORY.split("\n")[0].split(",")) == "bench"
    assert graph.kind_of(SPEEDTEST[1:].split("\r\n")[0].split(",")) == "speedtest"
    assert graph.kind_of(["a", "b"]) == "any"


def test_newest_first_and_the_report_folders_copy_wins(folders):
    reports, desktop = folders
    for name in ("bc250-stress-20261209-172846.csv", "bc250-stress-20261210-090000.csv"):
        (reports / name).write_text(STRESS, encoding="ascii")
    (desktop / "bc250-stress-20261209-172846.csv").write_text(STRESS, encoding="ascii")
    (desktop / "bc250-stress-20261208-120000.csv").write_text(STRESS, encoding="ascii")
    found = graph.find_csvs(graph.STRESS_GLOB)
    assert [p.name for p in found] == ["bc250-stress-20261210-090000.csv", "bc250-stress-20261209-172846.csv",
                                       "bc250-stress-20261208-120000.csv"]
    assert found[1].parent == reports and found[2].parent == desktop
    assert graph.latest_stress_csv() == found[0] and graph.history_csv() is None


def test_stress_panels(qapp, folders):
    path = folders[0] / "bc250-stress-20261209-172846.csv"
    path.write_text(STRESS, encoding="ascii")
    dialog = _dialog(path)
    series = _series(dialog)
    assert series["Temperatures"] == ["GPU", "TSI", "Board"]         # the empty CPU column is left out
    assert series["Clocks"] == ["GPU core", "CPU effective"]
    assert len(dialog.charts) == len(graph.STRESS_PANELS)
    text = dialog.summary.text()
    assert "4 samples over 10 s" in text and "GPU clock 2000 MHz" in text and "CPU — °C" in text
    assert dialog.hint.text() == graph.ZOOM_HINT
    dialog.close()


def test_benchmark_history_against_the_baseline(qapp, folders):
    reports, _desktop = folders
    path = reports / graph.HISTORY_NAME
    path.write_text(HISTORY, encoding="ascii")
    (reports / bench.BASELINE_NAME).write_text(json.dumps(BASELINE), encoding="ascii")
    dialog = _dialog(path)
    scores = dialog.charts[0]
    assert scores.title == "Score vs. stock baseline" and scores.reference == (100.0, "Baseline = 100")
    assert {label: values for label, _c, values in scores.sets} == {
        "CPU multi": [101.0, 104.0], "CPU single": [101.0, 103.0], "GPU": [102.0, 117.0]}
    assert scores.categories == ["#1 24CU 12T", "#2 ?CU 12T"]
    assert "Windows build 26300" in scores.tips[0]
    assert _series(dialog)["GPU clock"] == ["Under load", "DPM maximum"]
    assert "baseline of 2026-12-01 10:00:00" in dialog.summary.text()
    assert dialog.hint.text() == graph.BAR_HINT
    dialog.close()


def test_benchmark_history_without_a_baseline(qapp, folders):
    path = folders[0] / graph.HISTORY_NAME
    path.write_text(HISTORY, encoding="ascii")
    dialog = _dialog(path)
    scores = dialog.charts[0]
    # The engine's stored scores: the first run had none, and the history keeps no single-thread score
    assert scores.reference is None
    assert {label: values for label, _c, values in scores.sets} == {"CPU multi": [0.0, 103.0], "GPU": [0.0, 114.0]}
    assert "No baseline is saved yet." in dialog.summary.text()
    dialog.close()


def test_disk_write_with_the_cache_running_out(qapp, folders):
    path = folders[0] / "bc250-disk-20261209-180000.csv"
    path.write_text(DISK, encoding="ascii")
    dialog = _dialog(path)
    assert [c.x_label for c in dialog.charts] == ["Written (GiB)", "Written (GiB)"]
    text = dialog.summary.text()
    assert "4 GiB written. Start 3000 MB/s, end 900 MB/s, peak drive temperature 60 °C." in text
    assert "SLC cache ran out" in text
    dialog.close()


def test_speed_test_history_with_its_byte_order_mark(qapp, folders):
    path = folders[0] / graph.SPEEDTEST_HISTORY_NAME
    path.write_bytes(SPEEDTEST.encode("utf-8"))
    dialog = _dialog(path)
    chart = dialog.charts[0]
    assert chart.categories == ["#1 09-12\n16:11", "#2 10-12\n08:01"]
    assert chart.tips[0] == "2026-12-09 16:11:02\nEthernet, link 1000 Mbit/s\nExample - Town (Example ISP)"
    assert chart.tips[1].splitlines()[1] == "Ethernet"
    assert _series(dialog)["Packet loss"] == ["Packet loss"]             # kept at 0: no loss is a result too
    dialog.close()


def test_any_csv_and_an_unreadable_one(qapp, tmp_path):
    path = tmp_path / "other.csv"
    path.write_text("t,a,label\n0,1,x\n1,3,y\n", encoding="utf-8")
    dialog = _dialog(path)
    assert [c.title for c in dialog.charts] == ["a"] and "x-axis: t" in dialog.summary.text()
    dialog.load(tmp_path / "missing.csv")
    assert dialog.summary.text().startswith("Could not read") and dialog.charts == []
    dialog.close()


def test_line_chart_zoom_and_hover(qapp):
    chart = graph.LineChart("Clocks", "MHz", "Time (s)")
    chart.add_line("GPU core", "#ffffff", [(0, 1000), (10, 2000)])
    chart.resize(500, 300)
    full = chart.view()
    assert full[0] == 0 and full[1] == 10 and full[2] <= 1000 and full[3] >= 2000
    chart.zoom_to(5, 2, 1800, 1500)
    assert chart.view() == (2, 5, 1500, 1800)
    chart.zoom_out()
    assert chart.view() == full
    point = chart.to_pixel(10, 2000).toPoint()
    assert chart.point_at(point) == ("GPU core", 10, 2000)
    assert chart.point_at(point + QPoint(40, 40)) is None


def test_bar_chart_hit(qapp):
    chart = graph.BarChart("Jitter", "ms", ["#1", "#2"], ["a", "b"], 1)
    chart.add_set("Jitter", "#ffffff", [1.0, 2.0])
    chart.resize(400, 300)
    assert chart.bar_at(chart.bar_rect(1, 0).center().toPoint()) == (1, 0)
    assert chart.bar_at(QPoint(1, 1)) is None


def test_nice_range():
    assert graph.nice_range(0, 1150) == (0, 1500, 500)
    assert graph.nice_range(87, 103) == (85, 105, 5)
    assert graph.nice_range(5, 5) == pytest.approx((5, 6, 0.2))


def test_graph_pills(qapp, folders, no_dialogs):
    reports, _desktop = folders
    pills = {tid: graph.graph_pill(tid) for tid in ("41", "42", "43", "44")}
    assert {tid: p.caption.text() for tid, p in pills.items()} == {
        "41": "Stress runs", "42": "Benchmark runs", "43": "Disk writes", "44": "Speed tests"}
    assert all(p.text() == "Graphs" for p in pills.values())
    pills["43"].click()
    assert no_dialogs == [graph.GRAPHS["43"][3]]
    for name in ("bc250-disk-20261209-180000.csv", "bc250-disk-20261210-180000.csv"):
        (reports / name).write_text(DISK, encoding="ascii")
    (reports / graph.HISTORY_NAME).write_text(HISTORY, encoding="ascii")
    pills["43"].click()
    pills["42"].click()
    assert no_dialogs[1:] == ["bc250-disk-20261210-180000.csv", graph.HISTORY_NAME]


def test_open_csv_without_a_program(qapp, tmp_path, monkeypatch, no_dialogs):
    monkeypatch.setattr(graph, "open_path", lambda _p: False)
    graph.open_csv(None, None, "None yet.")
    graph.open_csv(None, tmp_path / "x.csv")
    assert no_dialogs[0] == "None yet." and no_dialogs[1].startswith("Windows has no program for CSV files.")
