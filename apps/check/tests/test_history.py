# SPDX-License-Identifier: GPL-3.0-or-later
"""The test history: the key numbers read from the engine's report lines, the runs and their results in SQLite, the
import of stored reports, and a damaged database that never stops the app."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime

import pytest

from board_test.history import History, RunInfo, db_path, open_history, scan_report
from board_test.runner import ERROR, INFO, SUCCESS, WARNING

# Lines as board-test.ps1 writes them (tests 00, 17, 21, 24, 25 and 45 on the board, 09-12-2026), with a second
# display adapter before the GPU's own
IDENTITY = """﻿Starting Win Board Test - 2026-12-09 17:29:03
2026-12-09 17:29:03 - NOTE: Not run as administrator. Some tests can read less and say so.
2026-12-09 17:29:03 - [TEST 00] Platform Identification Test
2026-12-09 17:29:03 - Verify this is a BC-250 board running Windows
2026-12-09 17:29:03 - INFO: Board: ASRock AMD BC-250
2026-12-09 17:29:03 - SUCCESS: BC-250 board detected.
2026-12-09 17:29:03 - INFO: BIOS: American Megatrends Inc. version 'P5.00' (date: 2022-05-03, release: 5.13)
2026-12-09 17:29:03 - SUCCESS: Stock BIOS P5.00, the version the tools are tested with.
2026-12-09 17:29:03 - INFO: System: Microsoft Windows 11 Pro, build 26300
2026-12-09 17:29:03 - [TEST 17] GPU Driver Test
2026-12-09 17:29:03 - The graphics driver of the BC-250 (on Bazzite: amdgpu)
2026-12-09 17:29:04 - INFO: GPU device: BC-250 GPU (amdgpu-wddm), service 'bc250kmd', problem code 0
2026-12-09 17:29:04 - SUCCESS: A GPU driver is active (bc250kmd).
2026-12-09 17:29:04 - INFO: Display adapter: Microsoft Remote Display Adapter, driver 10.0.26300.1, status OK
2026-12-09 17:29:04 - INFO: Display adapter: BC-250 GPU (amdgpu-wddm), driver 40.7.216.112, status OK
2026-12-09 17:29:04 - [TEST 21] Compute Unit (CU) Count Test
2026-12-09 17:29:04 - The BC-250 ships with 24 of 40 RDNA2 CUs active. The 40CU unlock re-enables the rest
2026-12-09 17:29:05 - INFO: Active Compute Units: 24 of 40, read from the CU mode the driver applied (CuModeLastApplied).
2026-12-09 17:29:05 - SUCCESS: 24 CUs active. This is the stock BC-250 configuration, not unlocked.
2026-12-09 17:29:05 - [TEST 24] CPU Mitigations Test
2026-12-09 17:29:05 - Mitigations must be OFF on the BC-250 gaming box
2026-12-09 17:29:05 - INFO: FeatureSettingsOverride: not set, FeatureSettingsOverrideMask: not set
2026-12-09 17:29:05 - ERROR: The CPU mitigations are on: the registry values that turn them off are not set.
2026-12-09 17:29:05 - HINT: Microsoft documents FeatureSettingsOverride and FeatureSettingsOverrideMask under \
HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management. Win Board Test only reads them.
2026-12-09 17:29:06 - WARNING: Active mitigations remain for: Branch target injection (CVE-2017-5715).
2026-12-09 17:29:06 - [TEST 25] CPU Core and Thread Count Test
2026-12-09 17:29:06 - Six cores are stock, eight are unlocked
2026-12-09 17:29:07 - INFO: AMD BC-250: 6 cores, 12 threads
2026-12-09 17:29:07 - SUCCESS: 6 cores: the stock state of the board.
2026-12-09 17:29:07 - [TEST 45] Installed Packages Test
2026-12-09 17:29:07 - Count installed software per source. Only names and versions, nothing personal
2026-12-09 17:29:07 - SUCCESS: 71 programs and apps installed, from 4 source(s).
2026-12-09 17:29:07 - All tests completed. Review results in %LOCALAPPDATA%\\bc250-windows-suite\\win-check\\reports\\\
bc250-test-results-20261209-172903.log.
2026-12-09 17:29:07 - [SUMMARY] Test Results
2026-12-09 17:29:07 - FAILURE: Errors were found. Please review the report for more details.
"""

# Tests 41 to 44 (the stress lines as the board wrote them, 09-12-2026)
MEASURED = """\
2026-12-09 17:30:00 - [TEST 41] Combined CPU + GPU Stress and Telemetry Test
2026-12-09 17:30:08 - INFO: gfx clock min 2000 / avg 2000 / max 2000 MHz
2026-12-09 17:30:08 - INFO: GPU busy  avg 95 / max 100 %
2026-12-09 17:30:08 - INFO: GPU temp  max 63.8 C
2026-12-09 17:30:08 - INFO: GPU power avg 124 / max 127.6 W
2026-12-09 17:30:08 - INFO: TSI temp  max 63 C
2026-12-09 17:30:08 - INFO: Fan       max 2086 RPM
2026-12-09 17:30:08 - INFO: GPU voltage max 981 mV
2026-12-09 17:30:08 - INFO: CPU temp  max 71.5 C, read in 3 of 28 samples
2026-12-09 17:30:08 - INFO: CPU clock min 3481 / avg 3481 MHz
2026-12-09 17:30:08 - INFO: VRAM peak 2296 MiB of 7904 MiB (29%)
2026-12-09 17:30:08 - INFO: Shared peak 315 MiB of 3956 MiB (8%)
2026-12-09 17:30:08 - SUCCESS: The GPU was 95% busy and held the DPM maximum (~2000 of 2000 MHz) throughout.
2026-12-09 17:31:00 - [TEST 42] Performance Benchmark (CPU and GPU score)
2026-12-09 17:31:00 - INFO: Configuration: AMD BC-250, 6C/12T, 24 CUs, DPM max 2000 MHz, mitigations off, Windows build 26300
2026-12-09 17:31:50 - INFO: CPU single-thread: 1234.5 ops/s | multi-thread: 9876.5 ops/s (8.0x)
2026-12-09 17:31:59 - BENCH: cpu_single=1234.5 cpu_multi=9876.5 gpu_fp32=8000.12 gpu_copy=300.5 cpu_score= \
cpu1_score= gpu_score= cores=6 threads=12 cus=24 gpu_mhz=2000
2026-12-09 17:32:00 - [TEST 43] Disk Speed Test (read, write, SLC cache)
2026-12-09 17:32:10 - SUCCESS: Sequential read: 3210 MB/s (1024 MiB, 4 MiB blocks, unbuffered).
2026-12-09 17:32:20 - SUCCESS: Random 4K read, queue depth 1: 15000 IOPS (61 MB/s, 66 us average latency).
2026-12-09 17:32:30 - SUCCESS: Random 4K read, queue depth 32: 250000 IOPS (1024 MB/s, 120 us average latency).
2026-12-09 17:33:00 - SUCCESS: Sequential write: 2500 MB/s at the start, 900 MB/s at the end, 1500 MB/s average \
(peak drive temperature 60 C).
2026-12-09 17:34:00 - [TEST 44] Internet Speed Test (download, upload, latency under load)
2026-12-09 17:34:30 - SUCCESS: Download: 512.34 Mbps (600.12 MB used), latency while downloading 20.00 ms
2026-12-09 17:34:30 - SUCCESS: Upload: 50.10 Mbps (60.00 MB used)
2026-12-09 17:34:30 - INFO: Idle latency: 9.50 ms (jitter 1.20 ms)
2026-12-09 17:34:31 - All tests completed.
"""


def report(text: str = IDENTITY) -> list[str]:
    return text.splitlines()


@pytest.fixture
def history(tmp_path):
    h = History(tmp_path / "data" / "history.db")
    yield h
    h.close()


# ------------------------------------------------------------------ RunInfo

def test_the_board_and_windows_from_the_identity_tests():
    info = scan_report(report())
    assert info.meta == {"bios": "P5.00", "windows_build": "26300", "driver": "40.7.216.112", "cus": "24",
                         "mitigations": "on", "cores": "6", "threads": "12"}
    assert info.metrics == {"pkg.total": 71.0, "pkg.sources": 4.0}
    assert info.report_path.endswith(r"\bc250-windows-suite\win-check\reports\bc250-test-results-20261209-172903.log")
    assert "%" not in info.report_path          # expanded again from the report's private form


def test_the_driver_of_the_first_adapter_without_a_bc250_gpu():
    info = scan_report(["2026-12-09 17:29:04 - WARNING: No GPU with the BC-250 identity (PCI 1002:13FE) was found.",
                        "2026-12-09 17:29:04 - INFO: Display adapter: Microsoft Basic Display Adapter, driver "
                        "10.0.26300.1, status OK",
                        "2026-12-09 17:29:04 - INFO: Display adapter: Other, driver 1.2.3, status OK"])
    assert info.meta["driver"] == "10.0.26300.1"


def test_mitigations_off_when_windows_reports_none():
    info = scan_report(["2026-12-09 17:29:05 - SUCCESS: The registry values that turn off the CPU mitigations are set.",
                        "2026-12-09 17:29:06 - SUCCESS: Windows reports no active CPU mitigations."])
    assert info.meta["mitigations"] == "off"


def test_the_measurements_of_tests_41_to_44():
    info = scan_report(report(MEASURED))
    assert info.metrics == {
        "stress.gfx_min": 2000.0, "stress.gfx_avg": 2000.0, "stress.gfx_max": 2000.0, "stress.busy_avg": 95.0,
        "stress.busy_max": 100.0, "stress.gpu_temp_max": 63.8, "stress.gpu_power_avg": 124.0,
        "stress.gpu_power_max": 127.6, "stress.tsi_temp_max": 63.0, "stress.fan_max": 2086.0,
        "stress.gpu_mv_max": 981.0, "stress.cpu_temp_max": 71.5, "stress.cpu_mhz_min": 3481.0,
        "stress.cpu_mhz_avg": 3481.0, "stress.vram_peak": 2296.0, "stress.shared_peak": 315.0,
        "bench.cpu_single": 1234.5, "bench.cpu_multi": 9876.5, "bench.gpu_fp32": 8000.12, "bench.gpu_copy": 300.5,
        "bench.cores": 6.0, "bench.threads": 12.0, "bench.cus": 24.0, "bench.gpu_mhz": 2000.0,
        "disk.read_mbps": 3210.0, "disk.iops_qd1": 15000.0, "disk.iops_qd32": 250000.0,
        "disk.write_start_mbps": 2500.0, "disk.write_end_mbps": 900.0, "disk.write_avg_mbps": 1500.0,
        "net.down_mbps": 512.34, "net.up_mbps": 50.1, "net.ping_ms": 9.5,
    }
    assert info.meta == {"cores": "6", "threads": "12", "cus": "24", "mitigations": "off", "windows_build": "26300"}


def test_the_cus_of_each_shader_array_as_administrator():
    info = RunInfo()
    info.scan("2026-12-09 17:29:05 - INFO: CUs per shader array (WGP masks): 6, 6, 6, 4")
    assert info.metrics == {"cu.sa0": 6.0, "cu.sa1": 6.0, "cu.sa2": 6.0, "cu.sa3": 4.0}


def test_an_unknown_cu_count_in_the_configuration():
    info = RunInfo()
    info.scan("2026-12-09 17:31:00 - INFO: Configuration: AMD BC-250, 6C/12T, unknown CUs, DPM max unknown MHz, "
              "mitigations on, Windows build 26300")
    assert "cus" not in info.meta and info.meta["mitigations"] == "on"


# ------------------------------------------------------------------ the database

def test_the_database_is_in_the_apps_data_folder(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert db_path() == tmp_path / "bc250-windows-suite" / "win-check" / "history.db"


def test_a_window_run_with_its_results_and_numbers(history, tmp_path):
    path = tmp_path / "20261209-172903_all.log"
    run = history.start_run("all", path, datetime(2026, 12, 9, 17, 29, 3))
    history.record_result(run, "00", SUCCESS, 0)
    history.record_result(run, "24", ERROR, 1)
    history.record_result(run, "25", INFO, 0)
    info = scan_report(report())
    history.finish_run(run, info, 0, False)

    [summary] = history.runs()
    assert (summary.scope, summary.source, summary.cancelled, summary.exit_code) == ("all", "gui", False, 0)
    assert (summary.passed, summary.warnings, summary.failures, summary.info, summary.hints) == (1, 0, 1, 1, 1)
    assert summary.tests == 3
    assert (summary.windows_build, summary.driver, summary.bios, summary.mitigations) == ("26300", "40.7.216.112",
                                                                                          "P5.00", "on")
    assert (summary.cus, summary.cores, summary.threads) == (24, 6, 12)
    # The report given at the start stays: the one the report names is the CLI default, not this run's file
    assert summary.report == path
    assert history.run_results(run) == {"00": (SUCCESS, 0), "24": (ERROR, 1), "25": (INFO, 0)}
    assert history.run_metrics(run) == {"pkg.total": 71.0, "pkg.sources": 4.0}
    assert history.latest_config("cus") == (24, "2026-12-09 17:29:03")
    assert history.latest_metric("pkg.total") == (71.0, "2026-12-09 17:29:03")
    assert history.latest_run_metrics("pkg.total") == {"pkg.total": 71.0, "pkg.sources": 4.0}
    assert history.run_dates() == ("2026-12-09", "2026-12-09")
    assert history.run_count() == 1
    with pytest.raises(ValueError):
        history.latest_config("kernel")


def test_paths_are_stored_without_the_user_name(history, monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    path = tmp_path / "bc250-windows-suite" / "win-check" / "reports" / "20261209-172903_all.log"
    run = history.start_run("all", path)
    history.record_result(run, "00", SUCCESS, 0)
    stored = history.db.execute("SELECT report_path FROM runs").fetchone()[0]
    assert stored == r"%LOCALAPPDATA%\bc250-windows-suite\win-check\reports\20261209-172903_all.log"
    assert history.runs()[0].report == path
    assert history.latest_results()["00"].report == path


def test_the_newest_result_of_each_test(history):
    older = history.start_run("all", None, datetime(2026, 12, 8, 10, 0))
    history.record_result(older, "00", WARNING, 2)
    history.record_result(older, "17", SUCCESS, 0)
    newer = history.start_run("test-00", None, datetime(2026, 12, 9, 10, 0))
    history.record_result(newer, "00", SUCCESS, 0)
    latest = history.latest_results()
    assert (latest["00"].status, latest["00"].hints, latest["00"].started) == (SUCCESS, 0, "2026-12-09 10:00:00")
    assert (latest["17"].status, latest["17"].started) == (SUCCESS, "2026-12-08 10:00:00")
    assert [r.id for r in history.runs()] == [newer, older]
    assert [r.id for r in history.runs("2026-12-09", "2026-12-09")] == [newer]
    assert [r.id for r in history.runs(None, "2026-12-08")] == [older]


def test_a_run_without_results_is_not_listed(history):
    history.start_run("all", None)
    assert history.runs() == [] and history.run_dates() is None and history.run_count() == 1


def test_a_deleted_run_takes_its_results_and_numbers(history):
    run = history.start_run("all", None)
    history.record_result(run, "00", SUCCESS, 0)
    history.finish_run(run, scan_report(report(MEASURED)), 0, False)
    history.delete_run(run)
    assert history.run_count() == 0
    assert history.db.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 0
    assert history.db.execute("SELECT COUNT(*) FROM metrics").fetchone()[0] == 0


def test_system_details_are_left_out_and_scrubbed(history):
    run = history.start_run("all", None)
    history.record_result(run, "00", SUCCESS, 0)
    history.finish_run(run, scan_report(report()), 0, False)
    history.scrub_system_details()
    summary = history.runs()[0]
    assert (summary.windows_build, summary.driver, summary.bios, summary.mitigations) == (None, None, None, None)
    assert summary.cus == 24

    history.keep_system_details = False
    run = history.start_run("all", None)
    history.record_result(run, "00", SUCCESS, 0)
    history.finish_run(run, scan_report(report()), 0, True)
    summary = history.runs()[0]
    assert summary.cancelled and summary.windows_build is None and summary.cores == 6


def test_runs_whose_report_was_removed(history, tmp_path):
    kept, gone = tmp_path / "20261209-100000_all.log", tmp_path / "20261209-110000_all.log"
    for path in (kept, gone):
        history.record_result(history.start_run("all", path), "00", SUCCESS, 0)
    history.mark_logs_removed({str(gone)})
    assert {r.report: r.logs_removed for r in history.runs()} == {kept: False, gone: True}


def test_clear_empties_the_history(history):
    run = history.start_run("all", None)
    history.record_result(run, "00", SUCCESS, 0)
    history.finish_run(run, scan_report(report(MEASURED)), 0, False)
    history.clear()
    assert history.run_count() == 0 and history.latest_results() == {}


# ------------------------------------------------------------------ the import of stored reports

def test_stored_reports_are_imported_once(history, tmp_path):
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "bc250-test-results-20261209-172903.log").write_text(IDENTITY, encoding="utf-8")
    (reports / "20261209-173000_performance.log").write_text(MEASURED, encoding="utf-8")
    (reports / "20261209-180000_all.log").write_text("Starting Win Board Test - 2026-12-09 18:00:00\n",
                                                     encoding="utf-8")     # no test: nothing to add
    (reports / "bc250-memtest-20261209-172846.log").write_text("not a report\n", encoding="utf-8")
    assert history.import_reports((reports,)) == 2
    assert history.import_reports((reports,)) == 0

    performance, identity = history.runs()
    assert (identity.started, identity.scope, identity.source, identity.finished) == (
        "2026-12-09 17:29:03", "import", "script", None)
    assert identity.report == reports / "bc250-test-results-20261209-172903.log"
    assert (identity.passed, identity.warnings, identity.failures, identity.hints) == (5, 0, 1, 1)
    assert (identity.windows_build, identity.cus, identity.cores) == ("26300", 24, 6)
    assert (performance.started, performance.scope) == ("2026-12-09 17:30:00", "performance")
    assert history.run_metrics(performance.id)["bench.gpu_fp32"] == 8000.12


def test_the_report_of_a_window_run_is_not_imported_again(history, tmp_path):
    path = tmp_path / "20261209-172903_all.log"
    path.write_text(IDENTITY, encoding="utf-8")
    run = history.start_run("all", path)
    history.record_result(run, "00", SUCCESS, 0)
    assert history.import_reports((tmp_path,)) == 0
    # A window's run without a report path claims a report from within 15 s
    other = tmp_path / "20261209-180010_system.log"
    other.write_text(IDENTITY, encoding="utf-8")
    history.start_run("system", None, datetime(2026, 12, 9, 18, 0, 0))
    assert history.import_reports((tmp_path,)) == 0


def test_a_missing_reports_folder_imports_nothing(history, tmp_path):
    assert history.import_reports((tmp_path / "none",)) == 0


# ------------------------------------------------------------------ a broken database

def test_a_damaged_database_is_moved_aside(tmp_path):
    path = tmp_path / "history.db"
    path.write_bytes(b"this is not a database" * 100)
    h = History(path)
    try:
        assert h.recovered_from is not None and h.recovered_from.name.startswith("history.db.damaged-")
        assert h.recovered_from.read_bytes().startswith(b"this is not")
        assert h.run_count() == 0
    finally:
        h.close()


def test_a_database_with_a_trigger_is_moved_aside(tmp_path):
    path = tmp_path / "history.db"
    db = sqlite3.connect(path)
    db.executescript("CREATE TABLE t (x); CREATE TRIGGER bad AFTER INSERT ON t BEGIN DELETE FROM t; END;")
    db.close()
    h = History(path)
    try:
        assert h.recovered_from is not None
    finally:
        h.close()


def test_a_history_that_cannot_be_opened_is_none(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    assert open_history(blocker / "history.db") is None         # its folder cannot be made
    h = open_history(tmp_path / "ok" / "history.db")
    assert h is not None and os.path.isfile(tmp_path / "ok" / "history.db")
    h.close()
