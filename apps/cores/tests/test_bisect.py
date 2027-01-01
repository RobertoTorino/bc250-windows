# SPDX-License-Identifier: GPL-3.0-or-later
"""The test itself (bisect.py), run in this process: the scan, the control on the stock cores, the unlock's start, the
new cores one by one, a crash in the start before, Stop, and the report. The load is a fake that ends at once with
the exit code a test gives it, and the cores online come from a fake CPUID reading."""

from __future__ import annotations

import pytest

from conftest import BOOT, thread_cores
from core_unlock import bisect, cpu, progress

STOCK = [0, 1, 2, 4, 5, 6]
ALL = list(range(8))


class FakeLoad:
    """Stands in for cpu.PinnedLoad: it ends at once with the next code of *codes*, and writes *text* to its log."""
    started: list[tuple[list[str], list[int]]] = []
    codes: list[int] = []
    text = ""

    def __init__(self, argv, threads, cwd, log):
        FakeLoad.started.append((list(argv), list(threads)))
        self.code = FakeLoad.codes.pop(0) if FakeLoad.codes else 0
        with log.open("a", encoding="utf-8") as f:
            f.write(FakeLoad.text)

    def poll(self):
        return self.code

    def pid(self):
        return 1

    def stop(self):
        pass

    def close(self):
        return self.code


@pytest.fixture
def board_cores(monkeypatch):
    """The cores online, the stock 6 unless a test says otherwise; a fake load and the load tools found."""
    cores = list(STOCK)
    monkeypatch.setattr(cpu, "thread_cores", lambda read=None: thread_cores(cores))
    monkeypatch.setattr(cpu, "PinnedLoad", FakeLoad)
    monkeypatch.setattr(bisect.Script, "find", lambda self, exe: f"C:/tools/{exe}")
    monkeypatch.setattr(bisect, "COOL_DOWN", 0)
    FakeLoad.started, FakeLoad.codes, FakeLoad.text = [], [], ""
    return cores


def script(tmp_path, *args, answers=None, gui=True):
    run = bisect.parse(list(args))
    run.folder = tmp_path / "test"
    run.folder.mkdir(exist_ok=True)
    run.gui = gui
    out = []
    asked = []

    def answer(name):
        asked.append(name)
        return (answers or {}).get(name, "")
    s = bisect.Script(run, answers=answer, out=out.append)
    return s, out, asked


def go(tmp_path, *args, answers=None):
    s, out, asked = script(tmp_path, *args, answers=answers)
    return s.main(), out, asked, s


def outcomes(s) -> list[tuple[int, str, str]]:
    return [(a.round, a.item, a.outcome) for a in s.attempts()]


def test_the_scan_reads_and_writes_nothing(tmp_path, board_cores):
    code, out, _, s = go(tmp_path, "--scan", "--mask", "0x77")
    assert code == 0
    assert "Presence mask: 0x77   Threads online: 12   Cores online: 0 1 2 4 5 6" in out
    assert "@@ scan mask 0x77" in out and "@@ scan cores 0 1 2 4 5 6" in out and "@@ scan stress-ng 1" in out
    assert not s.config.exists()


def test_the_control_runs_every_round_in_one_start_and_offers_the_unlock(tmp_path, board_cores):
    code, out, _, s = go(tmp_path, "-t", "60", "--same-boot", "--mask", "0x77")
    assert code == 0 and outcomes(s) == [(1, "control", "PASS"), (2, "control", "PASS"), (3, "control", "PASS")]
    assert "@@ offer-unlock" in out
    assert progress.read_config(s.config)["BASE_CORES"] == "0 1 2 4 5 6"
    argv, threads = FakeLoad.started[0]
    assert argv[0] == "C:/tools/stress-ng.exe" and "--verify" in argv and argv[argv.index("--cpu") + 1] == "12"
    assert threads == list(range(12)) and argv[argv.index("--timeout") + 1] == "60s"
    assert not s.pending.exists() and s.lastboot.read_text().strip() == BOOT


def test_without_same_boot_one_attempt_per_start(tmp_path, board_cores):
    code, out, asked, s = go(tmp_path, "-t", "60", answers={"restart": "n"})
    assert code == 0 and outcomes(s) == [(1, "control", "PASS")]
    assert "@@ next 2 control" in out and asked == ["restart"]
    code, out, _, s = go(tmp_path)
    assert code == 0 and "@@ restart-first" in out and len(outcomes(s)) == 1


@pytest.mark.parametrize(("code", "text", "outcome"), [
    (2, "stress-ng: fail: [123] cpu: verify failed\n", "VERIFY-FAIL"),
    (1, "stress-ng: error: something\n", "LOAD-FAIL"),
])
def test_what_the_load_says_becomes_the_outcome(tmp_path, board_cores, code, text, outcome):
    FakeLoad.codes, FakeLoad.text = [code], text
    go(tmp_path, "-t", "60", "-r", "1", "--same-boot")
    s, _, _ = script(tmp_path)
    assert outcomes(s) == [(1, "control", outcome)]


def test_hardware_error_events_fail_the_attempt(tmp_path, board_cores, monkeypatch):
    monkeypatch.setattr(cpu, "whea_events", lambda since, run=None: ["2026-12-10T10:00:01 WHEA event 19 (Warning)"])
    code, out, _, s = go(tmp_path, "-t", "60", "-r", "1", "--same-boot")
    assert outcomes(s) == [(1, "control", "WHEA")] and code == 1
    assert "The control failed. Fix the board, power or heat first. The test doesn't offer the core unlock." in out


@pytest.mark.parametrize(("mask", "online", "says"), [
    ("0xff", STOCK, "all 8 cores are already on"),
    ("", ALL, "all 8 cores are already on"),
    ("0x33", STOCK, "not the usual 0x77"),
])
def test_the_control_refuses_a_board_it_cant_test(tmp_path, board_cores, mask, online, says):
    board_cores[:] = online
    code, out, _, s = go(tmp_path, "--same-boot", *(["--mask", mask] if mask else []))
    assert code == 1 and any(says in line for line in out) and not s.attempts()


def test_the_unlock_then_the_new_cores(tmp_path, board_cores):
    go(tmp_path, "-t", "60", "-r", "1", "--same-boot", "--mask", "0x77")
    code, out, _, s = go(tmp_path, "--unlocked")
    assert code == 0 and "@@ unlocked" in out and progress.read_config(s.config)["PHASE"] == "unlock-pending"
    board_cores[:] = ALL
    FakeLoad.started = []
    code, out, _, s = go(tmp_path, "--same-boot")
    cfg = progress.read_config(s.config)
    assert code == 0 and cfg["PHASE"] == "bisect" and cfg["NEW_CORES"] == "3 7"
    assert outcomes(s)[1:] == [(1, "post-control", "PASS"), (1, "core3", "PASS"), (1, "core7", "PASS"),
                               (1, "combined", "PASS")]
    assert [threads for _, threads in FakeLoad.started] == [[0, 1], [6, 7], [14, 15], [6, 7, 14, 15]]
    assert "@@ finished" in out
    assert any("The core unlock looks safe on this board" in line for line in out)


def test_an_unlock_that_did_not_come_up_goes_back_to_the_control(tmp_path, board_cores):
    go(tmp_path, "-t", "60", "-r", "1", "--same-boot", "--mask", "0x77")
    go(tmp_path, "--unlocked")
    code, out, _, s = go(tmp_path, "--same-boot")
    assert "The core unlock did not come up. A full power off reverts it. The window offers it again." in out
    assert progress.read_config(s.config)["PHASE"] == "control" and "@@ offer-unlock" in out


def test_a_full_power_off_in_the_middle_stops_the_test(tmp_path, board_cores):
    go(tmp_path, "-t", "60", "-r", "2", "--same-boot", "--mask", "0x77")
    go(tmp_path, "--unlocked")
    board_cores[:] = ALL
    code, _, _, s = go(tmp_path, "--only", "post-control", "--same-boot")
    assert code == 0 and progress.read_config(s.config)["PHASE"] == "bisect"
    board_cores[:] = STOCK
    code, out, _, _ = go(tmp_path, "--same-boot")
    assert code == 1 and any("A full power off reverted the core unlock" in line for line in out)


@pytest.mark.parametrize(("answer", "outcome"), [("y", "CRASH-LOAD"), ("n", "ABORTED")])
def test_an_attempt_of_an_earlier_start_asks_what_happened(tmp_path, board_cores, answer, outcome):
    s, _, _ = script(tmp_path)
    s.logs.mkdir(parents=True)
    s.pending.write_text("2 control 39 0,1,2,3 60 stress-ng 1765360800\n")
    code, out, asked, s = go(tmp_path, "-r", "1", "--mask", "0x77", answers={"crash": answer, "restart": "n"})
    assert asked[0] == "crash" and (2, "control", outcome) in outcomes(s)
    assert "@@ ask crash" in out and not s.pending.exists()


def test_a_stop_records_the_attempt_as_stopped(tmp_path, board_cores, monkeypatch):
    s, out, _ = script(tmp_path, "-t", "60", "--same-boot")
    monkeypatch.setattr(bisect.Script, "run_attempt", lambda self, *a: False)
    assert s.main() == 130
    assert outcomes(s) == [(1, "control", "ABORTED")] and "Stopped. This attempt runs again later." in out


def test_changed_settings_ask_first(tmp_path, board_cores):
    go(tmp_path, "-t", "60", "-r", "3", answers={"restart": "n"})
    code, out, asked, s = go(tmp_path, "-t", "120", "--same-boot", answers={"settings": "n"})
    assert asked == ["settings"] and code == 0 and len(outcomes(s)) == 1
    assert "- load 60s -> 120s. Earlier attempts keep their 60s and still count" in out


def test_a_busy_board_warns_first(tmp_path, board_cores, monkeypatch):
    monkeypatch.setattr(cpu, "busy_threads", lambda seconds=1.0: 4)
    code, out, asked, s = go(tmp_path, "-t", "60", "--same-boot", answers={"warnings": "n"})
    assert asked == ["warnings"] and not s.attempts()
    assert any("The system is busy, with 4 threads at full load" in line for line in out)


def test_prime95_runs_in_a_folder_of_its_own(tmp_path, board_cores, monkeypatch):
    """-W comes before -t, or Prime95 keeps its files in its own folder. A closed window ends it, then its
    results.txt says how it went."""
    s, _, _ = script(tmp_path)
    s.run.time_secs = 0
    s.prime95_bin = "C:/tools/prime95.exe"
    s.logs.mkdir(parents=True)
    work = s.prime95_dir("core3", 2)
    running = {"on": True}

    class Prime(FakeLoad):
        def poll(self):
            return None if running["on"] else 0
    monkeypatch.setattr(cpu, "PinnedLoad", Prime)
    monkeypatch.setattr(cpu, "close_windows", lambda pid: running.update(on=False) or True)
    (work / "results.txt").write_text("Self-test 4K (thread 1 of 2) passed!\n")
    monkeypatch.setattr(bisect.Script, "prime95_dir", lambda self, item, n: work)
    log = s.logs / "p.log"
    assert s.run_prime95("core3", [6, 7], log, [0, 0]) == 0
    argv, threads = FakeLoad.started[-1]
    assert argv == ["C:/tools/prime95.exe", f"-W{work}", "-t"] and threads == [6, 7]
    assert "passed!" in log.read_text()
    running["on"] = True
    (work / "results.txt").write_text("FATAL ERROR: Rounding was 0.5, expected less than 0.4\n")
    assert s.run_prime95("core3", [6, 7], log, [0, 0]) == 1


def test_the_report_goes_to_the_desktop(tmp_path, board_cores, home):
    go(tmp_path, "-t", "60", "-r", "1", "--same-boot", "--mask", "0x77")
    code, out, _, _ = go(tmp_path, "--status")
    folder = home / "Desktop" / "win-core-unlock"
    reports = list(folder.glob("win-core-unlock-results-*.txt"))
    assert code == 0 and len(reports) == 1 and (folder / "runs.tsv").is_file()
    assert "Report written to %USERPROFILE%\\Desktop\\win-core-unlock" in out
    report = reports[0].read_text()
    assert "control" in report and "=== Results ===" in report and "=== Core map of the physical cores" in report


def test_reset_deletes_the_results(tmp_path, board_cores):
    go(tmp_path, "-t", "60", "-r", "1", "--same-boot", "--mask", "0x77")
    code, out, asked, s = go(tmp_path, "--reset", answers={"reset": "y"})
    assert code == 0 and asked == ["reset"] and not s.config.exists() and not s.attempts()


@pytest.mark.parametrize("args", [["-t", "30"], ["-r", "0"], ["--load", "y-cruncher"], ["--nonsense"]])
def test_a_wrong_command_line_is_refused(args, capsys):
    assert bisect.main(args) == 1 and "ERROR:" in capsys.readouterr().out
