# SPDX-License-Identifier: GPL-3.0-or-later
"""The game monitor: the launch line, the driver tool's lines, the samples, the game's processes, PresentMon and a
whole session with fake readers. No sensor, driver tool, PresentMon or event log of the machine is used."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from board_test import gamecfg, gamemon, steamlines

# bc250kmd_cli.exe on the owner's board (09-12-2026), as a user without an administrator
TELEMETRY = """\
dpm version=0x000700D8 flags=0x278B temperature_c=60.8 gfx_mhz=500 busy_pct=10.0 avg_pct=2.9 src=grbm submit_pct=9.9 power_w=38.3 power_avg_w=35.2
fan fan=2 rpm=2112 turning=1/5 answered=5/5 duty_pct=100 duty_proven=0 mode=0xE0 engine=0x60 tsi_c=60.0 board_c=41.5 age_ms=124 fresh=1 valid=1 stopped=0 reason=ok samples=17785 errors=0 retries=0 refusals=0
vram segments=4 local_resident_mb=1005 local_limit_mb=7904 dedicated_mb=7904 aperture_resident_mb=285 aperture_limit_mb=17592186044415
"""
DPM = """\
driver 0x000700D8, requested dpm, reason none, generation 27568082, ticks 584681, uptime 18205748 ms
smu metrics: ok, 17795 tables, 1 failures, last 70 ms ago: gfx 824 mV 500 MHz 45.00 C, soc 1206 mV 45.75 C, throttler 0x0000
17:29:51.027 dpm  500 MHz  820 mV (SMU  500 MHz VID 116)  60.8 C busy   0.0% avg   2.2% want 1000 cap 2000 max 2000
"""
VRAM = """\
memory   resident 1044439040 committed 998060032 limit 8287944704
sizes dedicated video 8287944704 dedicated system 0 shared system 4148342784 (KMTQAITYPE_GETSEGMENTSIZE)
"""
ENGINES = {"pid_1008_luid_0x00000000_0x00008428_phys_0_eng_0_engtype_3d": 40.0,
           "pid_1008_luid_0x00000000_0x00008428_phys_0_eng_1_engtype_copy": 5.0,
           "pid_2000_luid_0x00000000_0x00008428_phys_0_eng_0_engtype_3d": 30.0}


@pytest.fixture(autouse=True)
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(gamecfg, "CONFIG_PATH", tmp_path / "data" / "games.ini")
    monkeypatch.setattr(gamecfg, "LOG_DIR", tmp_path / "data" / "game-logs")
    monkeypatch.setattr(gamemon, "setup_log", lambda: None)
    return tmp_path / "data"


def tool(tmp_path: Path, outputs: dict[str, str] | None = None, code: int = 0) -> gamemon.DriverTool:
    cli = tmp_path / "bc250kmd_cli.exe"
    cli.write_text("", encoding="utf-8")
    outputs = outputs if outputs is not None else {"telemetry": TELEMETRY, "dpm": DPM, "vram": VRAM}

    def run(argv, **_kw):
        return subprocess.CompletedProcess(argv, code, outputs.get(argv[1], ""), "")
    return gamemon.DriverTool(cli, run)


class FakeCounters:
    def __init__(self, values):
        self._values = values

    def values(self):
        return self._values

    def close(self):
        pass


class FakeCpu:
    def read(self):
        return 25


def sampler(tmp_path, times=None, clock=None) -> gamemon.Sampler:
    values = {"cpu_base": {"_Total": 3200.0}, "cpu_performance": {"_Total": 50.0}, "gpu_engine": ENGINES}
    return gamemon.Sampler(FakeCounters(values), FakeCpu(), lambda: (12 * 1048576 * 1024, 16 * 1048576 * 1024),
                           tool(tmp_path), times or (lambda pid: None), 12, clock or (lambda: 0.0))


def test_driver_tool_reads_as_test_41(tmp_path):
    assert tool(tmp_path).read() == {
        "sclk_mhz": 500.0, "gpu_temp_c": 60.8, "gpu_power_w": 38.3, "gpu_busy_pct": 10.0, "vddgfx_mv": 824.0,
        "vram_used_mib": 1005.0, "shared_used_mib": 285.0, "fan_rpm": 2112.0, "tsi_c": 60.0, "board_c": 41.5}
    assert tool(tmp_path).budget() == {"vram_total_mib": 7904.0, "shared_total_mib": pytest.approx(3956.13, 0.01)}


def test_driver_tool_reads_the_voltage_at_idle(tmp_path):
    """At idle the SMU gives no clock: "gfx 824 mV no clock" (the owner's board, 15-12-2026)."""
    idle = DPM.replace("gfx 824 mV 500 MHz", "gfx 824 mV no clock")
    assert tool(tmp_path, {"telemetry": TELEMETRY, "dpm": idle}).read()["vddgfx_mv"] == 824.0


def test_driver_tool_missing_or_failing(tmp_path):
    for driver in (gamemon.DriverTool(tmp_path / "none.exe"), tool(tmp_path, code=1), tool(tmp_path, {})):
        assert set(driver.read().values()) == {None}
        assert driver.budget() == {}


def test_gpu_share_per_process():
    assert gamemon.engine_pid("pid_1008_luid_0x0_phys_0_eng_0_engtype_3d") == 1008
    assert gamemon.engine_pid("luid_0x0_phys_0") is None
    assert gamemon.gpu_by_process(ENGINES) == {1008: 40.0, 2000: 30.0}


def test_sample(tmp_path):
    times = {4242: iter([0, 6 * 10**7]), 4243: iter([10**7])}
    clock = iter([0.0, 10.0])
    s = sampler(tmp_path, lambda pid: next(times.get(pid, iter([])), None), lambda: next(clock))
    first = s.sample([4242, 1008])
    # Task Manager's GPU adds each engine up over the processes: 3D is 40 + 30
    assert (first["game_cpu_pct"], first["game_gpu_pct"], first["cpu_pct"], first["gpu_pct"]) == (None, 40.0, 25, 70)
    assert (first["cpu_mhz_avg"], first["mem_avail_mib"], first["sclk_mhz"]) == (1600, 4096.0, 500.0)
    assert "gpu_busy_pct" not in first
    second = s.sample([4242, 4243])     # 6 s of CPU in 10 s over 12 threads; 4243 is new and counts next time
    assert second["game_cpu_pct"] == pytest.approx(5.0)
    assert second["game_gpu_pct"] is None


def test_gpu_load_falls_back_to_the_driver(tmp_path):
    s = gamemon.Sampler(FakeCounters({}), FakeCpu(), lambda: None, tool(tmp_path), lambda pid: None, 12)
    row = s.sample([])
    assert (row["gpu_pct"], row["cpu_mhz_avg"], row["mem_avail_mib"]) == (10.0, None, None)


def test_game_tree_follows_a_launcher_that_ended():
    listed = [[(100, 1, "launcher.exe"), (200, 100, "game.exe"), (300, 1, "other.exe")],
              [(200, 100, "game.exe"), (210, 200, "crash.exe"), (300, 1, "other.exe")],
              [(100, 1, "notepad.exe"), (110, 100, "child.exe")]]
    snap = iter(listed)
    tree = gamemon.GameTree(100, lambda: next(snap))
    assert tree.update() == {100: "launcher.exe", 200: "game.exe"}
    assert tree.update() == {200: "game.exe", 210: "crash.exe"}
    assert tree.update() == {}          # 100 is another program now, and its child is not the game's


def test_game_tree_keeps_the_last_list_when_windows_gives_none():
    def broken():
        raise OSError
    tree = gamemon.GameTree(1, broken)
    assert tree.update() == {}


def test_find_presentmon(tmp_path):
    assert gamemon.find_presentmon(tmp_path, lambda _name: r"C:\Tools\PresentMon.exe") == Path(r"C:\Tools\PresentMon.exe")
    assert gamemon.find_presentmon(tmp_path, lambda _name: None) is None
    (tmp_path / "presentmon").mkdir()
    (tmp_path / "presentmon" / "PresentMon.exe").write_text("", encoding="utf-8")
    assert gamemon.find_presentmon(tmp_path, lambda _name: None) == tmp_path / "presentmon" / "PresentMon.exe"


def test_presentmon_argv_uses_the_documented_options():
    argv = gamemon.presentmon_argv(Path("pm.exe"), 4242, Path("out.csv"))
    assert argv == ["pm.exe", "--process_id", "4242", "--output_file", "out.csv", "--no_console_stats",
                    "--session_name", "bc250-gamemon", "--stop_existing_session"]
    assert gamemon.stop_argv(Path("pm.exe")) == ["pm.exe", "--terminate_existing_session", "--session_name",
                                                 "bc250-gamemon"]


class FakePresentMon:
    """A PresentMon that writes the given lines when it starts, and ends with *code* when told to stop."""

    started: list[list[str]] = []

    def __init__(self, lines: list[str], code: int | None = None, said: str = ""):
        self.lines, self.code, self.said = lines, code, said

    def popen(self, argv, stdout=None, **_kw):
        FakePresentMon.started.append(argv)
        Path(argv[argv.index("--output_file") + 1]).write_text("\n".join(self.lines), encoding="utf-8")
        if stdout is not None and self.said:
            stdout.write(self.said + "\n")
        fake = self

        class Process:
            returncode = self.code

            def poll(self):
                return self.returncode

            def wait(self, timeout=None):
                self.returncode = 0 if self.returncode is None else self.returncode
                return self.returncode

            def kill(self):
                self.returncode = 1
        fake.process = Process()
        return fake.process


HEADER = "Application,ProcessID,CPUStartTime,MsBetweenPresents"


def test_frame_log_fps_and_frame_times(tmp_path):
    pm = FakePresentMon([HEADER] + ["game.exe,4242,0.0,20.0"] * 150 + ["game.exe,4242,0.0,10"])
    ran = []
    frames = gamemon.FrameLog(Path("pm.exe"), tmp_path / "frames", "s", pm.popen, lambda argv, **kw: ran.append(argv))
    assert frames.fps() is None
    frames.follow(None)
    frames.follow(4242)
    assert frames.parts == [tmp_path / "frames" / "s-1.csv"]
    assert frames.fps() == pytest.approx(50.0)       # the last line may still be written: left for the next read
    with frames.parts[0].open("a", encoding="utf-8") as fh:
        fh.write("\ngame.exe,4242,0.0,10.0\n")
    assert frames.fps() == pytest.approx(100.0)
    assert frames.fps() is None
    frames.stop()
    assert ran == [gamemon.stop_argv(Path("pm.exe"))]
    assert frames.frametime().frames == 152 and frames.note is None


def test_frame_log_without_presentmon(tmp_path):
    frames = gamemon.FrameLog(None, tmp_path, "s")
    frames.follow(4242)
    assert frames.parts == [] and frames.frametime() is None
    assert frames.note == "PresentMon is not installed. Win Quickfix installs it."


def test_frame_log_says_why_presentmon_recorded_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(gamemon, "private", lambda text: str(text).replace(str(tmp_path), "%TEMP%"))
    pm = FakePresentMon([], code=5, said=f"Access denied in {tmp_path}")
    frames = gamemon.FrameLog(Path("pm.exe"), tmp_path, "s", pm.popen)
    frames.follow(4242)
    frames.follow(4242)                 # ended on this process: not started again for it
    assert len(frames.parts) == 1
    assert frames.note == ("PresentMon ended with code 5 and recorded no frames. It needs an administrator or the "
                           "Performance Log Users group. Win Quickfix's Performance Log Users adds you to it. "
                           "It said: Access denied in %TEMP%")
    frames.follow(5000)                 # another process presents now
    assert [p.name for p in frames.parts] == ["s-1.csv", "s-2.csv"]


def test_frame_log_note_for_few_frames(tmp_path):
    pm = FakePresentMon([HEADER, "game.exe,1,0,16.7"])
    frames = gamemon.FrameLog(Path("pm.exe"), tmp_path, "s", pm.popen, lambda argv, **kw: None)
    frames.follow(1)
    frames.stop()
    assert frames.frametime() is None
    assert frames.note == "PresentMon recorded fewer than 100 frames."


def test_identify(tmp_path):
    games = [steamlines.SteamGame("1091500", "Cyberpunk 2077", tmp_path / "steamapps" / "common" / "Cyberpunk 2077")]
    exe = str(tmp_path / "steamapps" / "common" / "CYBERPUNK 2077" / "bin" / "x64" / "Cyberpunk2077.exe")
    assert gamemon.identify([exe, "-skipStartScreen"], {}, games) == ("1091500", "Cyberpunk 2077")
    assert gamemon.identify([r"D:\Games\hades.exe"], {"SteamAppId": "1091500"}, games) == ("1091500",
                                                                                            "Cyberpunk 2077")
    assert gamemon.identify([r"D:\Games\hades.exe"], {"SteamGameId": "0"}, games) == (None, "hades")


def test_parse_args():
    assert gamemon.parse_args(["--gamemon", r"C:\g\game.exe", "-x"]) == (None, [r"C:\g\game.exe", "-x"])
    assert gamemon.parse_args(["--interval=5", "game.exe"]) == (5.0, ["game.exe"])
    assert gamemon.parse_args(["--interval", "3", "game.exe", "--interval=1"]) == (3.0, ["game.exe", "--interval=1"])
    assert gamemon.parse_args(["--interval=fast", "game.exe"]) == (None, None)
    assert gamemon.parse_args(["--other", "game.exe"]) == (None, None)


def test_game_command(tmp_path):
    assert gamemon.game_command([r"C:\g\game.exe", "-x"]) == [r"C:\g\game.exe", "-x"]
    assert gamemon.game_command(['"C:\\g s\\game.exe" -x']) == '"C:\\g s\\game.exe" -x'
    exe = tmp_path / "a b.exe"
    exe.write_text("", encoding="utf-8")
    assert gamemon.game_command([str(exe)]) == [str(exe)]


def test_launch_line_in_a_release(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\Users\x\AppData\Local\bc250-windows-suite\win-check\Win-Board-Test.exe")
    assert gamemon.launch_line() == \
        r'"C:\Users\x\AppData\Local\bc250-windows-suite\win-check\Win-Board-Test.exe" --gamemon %command%'


def test_launch_line_in_a_checkout_runs_the_monitor():
    line = gamemon.launch_line()
    assert line.endswith(" %command%") and "from board_test.gamemon import main" in line
    assert steamlines.gamemon_problem(line) is None
    code = line.split(' -c "', 1)[1].rsplit('" %command%', 1)[0]
    done = subprocess.run([sys.executable, "-c", code.replace("sys.exit(main())", "print(main.__module__)")],
                          capture_output=True, text=True, cwd=Path.home(), timeout=60)
    assert done.stdout.strip() == "board_test.gamemon", done.stderr


class FakeFrames:
    parts: list[Path] = []
    note = "PresentMon is not installed. Win Quickfix installs it."

    def __init__(self):
        self.followed = []

    def follow(self, pid):
        self.followed.append(pid)

    def fps(self):
        return None

    def stop(self):
        pass

    def frametime(self):
        return None


def test_record_a_session(tmp_path, data, monkeypatch):
    monkeypatch.setattr(gamemon.gamelog, "events", lambda since, until, program: [])
    game = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(1.5)"])
    listed = lambda: [(game.pid, 1, "python.exe")] if game.poll() is None else []   # noqa: E731
    s = sampler(tmp_path)
    s.gpu_users = {}
    frames = FakeFrames()
    path = gamemon.record(game, "steam-1", 0.3, 0.0, 1765296000.0, "python.exe", s, frames,
                          gamemon.GameTree(game.pid, listed))
    assert path.parent == data / "game-logs" and path.name.startswith("bc250-game-steam-1-")
    rows = path.read_text(encoding="utf-8").splitlines()
    assert rows[0] == ",".join(gamemon.FIELDS) and len(rows) >= 3
    assert rows[1].split(",")[gamemon.FIELDS.index("sclk_mhz")] == "500.0"
    summary = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    assert summary["budget"] == {"vram_total_mib": 7904.0, "shared_total_mib": pytest.approx(3956.13, 0.01),
                                 "mem_total_mib": 16384.0}
    assert (summary["frametime"], summary["events"]) == (None, [])
    assert summary["fps_note"] == "PresentMon is not installed. Win Quickfix installs it."


def test_main_starts_the_game_and_counts_its_time_with_recording_off(monkeypatch):
    monkeypatch.setattr(gamemon, "find_steam", lambda: None)
    gamecfg.save(gamecfg.GameConfig("python", "python", enabled=False))
    recorded = []
    monkeypatch.setattr(gamemon, "record", lambda *a, **kw: recorded.append(a))
    assert gamemon.main(["--gamemon", sys.executable, "-c", "raise SystemExit(3)"]) == 3
    assert recorded == []
    assert gamecfg.load("python").total_runtime_s >= 0 and gamecfg.load("python").title == "python"


def test_main_without_a_game_or_with_a_missing_one(tmp_path, monkeypatch):
    monkeypatch.setattr(gamemon, "find_steam", lambda: None)
    assert gamemon.main(["--gamemon"]) == 2
    assert gamemon.main([str(tmp_path / "gone.exe")]) == 127


def test_presentmon_said_reads_its_utf16_error_line():
    text = ("warning: PresentMon requires elevated privilege.\r\nerror: failed to start trace session: access denied.\r\n"
            "       View the readme for more details.\r\n")
    assert gamemon.presentmon_said(b"\xff\xfe" + text.encode("utf-16-le")) == \
        "error: failed to start trace session: access denied."
    assert gamemon.presentmon_said(b"all done\n") == "all done"
    assert gamemon.presentmon_said(b"") == ""
