# SPDX-License-Identifier: GPL-3.0-or-later
"""gamelog: the emulator log of a game in the play mode, with what Windows reports given by the test (never this
machine's): the lines before and after, the emulator's own log copied in with the time and a level, the user's
folders hidden, the turn-over at 1 MB, a start that has no end line, and the event logs asked and read. The processes
that run are the test's too."""

from __future__ import annotations

import os
import subprocess
from dataclasses import replace

from bc250_core import gamelog
from bc250_core.platform import Screen

FACTS = [("INFO", "Board: PC-2, Maker Board 2, BIOS 1.0 of 01/01/2026."), ("INFO", "Display \\\\.\\DISPLAY2 (Card): "
                                                                                     "2560x1440 at 144 Hz.")]


def _log(tmp_path, own=None, events=None, memory=(1000, 16000, 100, 2000), running=()):
    clock = iter(range(1_000_000, 1_000_100, 10))
    asked = []

    def read_events(since, until, program):
        asked.append((since, until, program))
        return events
    return gamelog.GameLog(tmp_path / "emulator.log", "Xenia", own, "xenia_canary.exe", "60622f4", "Halo 3",
                           clock=lambda: next(clock), facts=lambda: FACTS, read_events=read_events,
                           read_memory=lambda: memory, sleep=lambda s: None, environ={},
                           take=lambda: list(running)), asked


def _lines(tmp_path):
    return [line.split(" ", 2)[2] for line in (tmp_path / "emulator.log").read_text(encoding="utf-8").splitlines()]


def test_the_levels_of_what_the_emulator_wrote():
    assert gamelog.level("Error: no disc") == ("ERROR", "no disc")
    assert gamelog.level("warning: slow") == ("WARNING", "slow")
    assert gamelog.level("!> 00001234 Failed to load")[0] == "ERROR"                 # Xenia's own mark
    assert gamelog.level("w> 00001234 Something")[0] == "WARNING"
    assert gamelog.level("[Core] <Critical> crash")[0] == "ERROR"                     # shadPS4's
    assert gamelog.level("[Core] <Warning> slow")[0] == "WARNING"
    assert gamelog.level("could not open the file")[0] == "WARNING"
    assert gamelog.level("i> 00001234 Loaded")[0] == "INFO"


def test_how_a_game_ended():
    assert gamelog.exit_text(0) == ("INFO", "exit code 0")
    assert gamelog.exit_text(1, stopped=True) == ("INFO", "exit code 1")          # closed by the play mode
    assert gamelog.exit_text(3) == ("WARNING", "exit code 3")
    assert gamelog.exit_text(-1073741819) == ("ERROR", "exit code 0xC0000005")     # an access violation
    assert gamelog.exit_text(0xC0000409) == ("ERROR", "exit code 0xC0000409")


def test_a_game_from_start_to_end(tmp_path, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    game = tmp_path / "Games" / "Halo 3.iso"
    game.parent.mkdir()
    game.write_bytes(b"")
    own = tmp_path / "xenia.log"
    log, asked = _log(tmp_path, own, events=["01-12-2026 10:00:00 Display event 4101: amdkmdag"])
    log.begin(["xenia_canary.exe", "--fullscreen=true", str(game)], ["Xbox Wireless Controller"], str(game))
    assert (tmp_path / gamelog.RUNNING).exists()
    os.utime(own.parent, None)
    own.write_text(f"i> 00000001 Loading {game}\r\n!> 00000002 Failed to", encoding="utf-8")
    log.feed()
    with own.open("a", encoding="utf-8") as file:
        file.write(" map memory\nw> 00000003 slow\n")
    log.feed()
    log.end(0)
    lines = _lines(tmp_path)
    assert lines[0] == 'INFO Xenia started: xenia_canary.exe --fullscreen=true "%USERPROFILE%\\Games\\Halo 3.iso"'
    assert lines[1:6] == ["INFO Build: 60622f4.", FACTS[0][0] + " " + FACTS[0][1], "INFO " + FACTS[1][1],
                          "INFO Game: Halo 3, from %USERPROFILE%\\Games\\Halo 3.iso.",
                          "INFO Controller: Xbox Wireless Controller."]
    assert lines[6] == "INFO Steam: not started from Steam."
    assert lines[7] == "INFO Memory at the start: 1000 MiB of 16000 MiB available, page file 100 MiB of 2000 MiB free."
    assert lines[8:11] == ["INFO i> 00000001 Loading %USERPROFILE%\\Games\\Halo 3.iso",
                           "ERROR !> 00000002 Failed to map memory", "WARNING w> 00000003 slow"]
    assert lines[11] == "INFO Xenia ended (exit code 0) after 10 s."
    assert lines[-1] == "WARNING Event log: 01-12-2026 10:00:00 Display event 4101: amdkmdag"
    assert asked == [(1_000_000, 1_000_020, "xenia_canary.exe")]
    assert not (tmp_path / gamelog.RUNNING).exists() and str(tmp_path) not in (tmp_path / "emulator.log").read_text()


def test_the_last_games_own_log_is_left_out(tmp_path):
    own = tmp_path / "xenia.log"
    own.write_text("the last game's line\n")
    os.utime(own, (100, 100))                               # written long before this start
    log, _asked = _log(tmp_path, own, events=[])
    log.begin(["x"], [])
    log.feed()
    log.end(0)
    text = (tmp_path / "emulator.log").read_text()
    assert "the last game's line" not in text and "WARNING Controller: none connected." in text
    assert "INFO Event logs: no display driver reset, low memory or crash of the emulator." in text



def test_of_the_files_it_may_write_the_one_of_this_run_is_copied(tmp_path):
    """shadPS4 with a log per game: <the game's ID>.log, not the last game's shad_log.txt."""
    logs = tmp_path / "log"
    logs.mkdir()
    (logs / "shad_log.txt").write_text("the last game's line\n")
    os.utime(logs / "shad_log.txt", (100, 100))
    log = gamelog.GameLog(tmp_path / "emulator.log", "shadPS4", None, clock=lambda: 1_000_000, facts=lambda: FACTS,
                          read_events=lambda *a: [], read_memory=lambda: None, sleep=lambda s: None,
                          own_logs=lambda: sorted(logs.iterdir()))
    log.begin(["x"], [])
    log.feed()                                               # nothing of this run yet
    (logs / "CUSA00001.log").write_text("this game's line\n")
    os.utime(logs / "CUSA00001.log", (1_000_005, 1_000_005))
    log.feed()
    log.end(0)
    text = (tmp_path / "emulator.log").read_text()
    assert "this game's line" in text and "the last game's line" not in text
    assert log.own_log == logs / "CUSA00001.log"

def test_a_start_without_an_end_line_is_said_first(tmp_path):
    (tmp_path / gamelog.RUNNING).write_text("999000\n")
    log, asked = _log(tmp_path, events=None)
    log.begin(["x"], None)
    lines = _lines(tmp_path)
    assert lines[0].startswith("WARNING The start at ") and lines[0].endswith("has no end line. The emulator was "
                                                                              "ended from outside.")
    assert lines[1] == ("INFO Event logs: not read. It is not known whether the display driver reset or "
                        "the emulator crashed.")
    assert asked == [(999000.0, 1_000_000, "xenia_canary.exe")] and "WARNING Controller: not read." in lines


def test_a_start_without_an_end_line_is_not_said_while_that_game_still_runs(tmp_path):
    """The emulator of this start, and what it started, are not the game before."""
    (tmp_path / gamelog.RUNNING).write_text("999000\n")
    log, asked = _log(tmp_path, events=None, running=[(10, 1, "Xenia_Canary.exe"), (20, 1, "explorer.exe")])
    log.begin(["x"], None)
    assert not any("has no end line" in line for line in _lines(tmp_path)) and asked == []
    assert (tmp_path / gamelog.RUNNING).read_text() == "1000000\n"
    (tmp_path / "emulator.log").unlink()
    (tmp_path / gamelog.RUNNING).write_text("999000\n")
    log, asked = _log(tmp_path, events=None, running=[(10, 1, "xenia_canary.exe"), (11, 10, "xenia_canary.exe")])
    log.begin(["x"], None, started=10)
    assert _lines(tmp_path)[0].startswith("WARNING The start at ") and len(asked) == 1


def test_an_error_report_is_an_error_as_a_whole(tmp_path):
    """KytyPS5-Native's error report: its "--- Error ---" line, the error and the source line that ends it are
    ERROR; the build before it and the lines after it keep their own level. The emulator wrote it in two parts."""
    report = ("--- Build ---", "Fork build superkeka/KytyPS5-Native b4520f4", "--- Error ---",
              "Unhandled host exception: type=1 code=11 pc=0x0000000910003a6e access=1 address=0x0000000000000000",
              " in /home/runner/work/KytyPS5-Native/KytyPS5-Native/src/loader/runtimeLinker.cpp:815",
              "native shadow: stop (exit): 17 KFD queues destroyed in 20 ms", "--- Error ---",
              "vkAcquireNextImageKHR failed: ErrorOutOfDeviceMemory", "--- Guest fault context ---", "thread: Loader")
    own = tmp_path / "kyty.log"
    log, _asked = _log(tmp_path, own, events=[])
    log.begin(["x"], [])
    own.write_text("".join(f"{line}\n" for line in report[:4]), encoding="utf-8")
    log.feed()
    with own.open("a", encoding="utf-8") as file:
        file.write("".join(f"{line}\n" for line in report[4:]))
    log.feed()
    log.end(65)
    lines = _lines(tmp_path)
    start = lines.index("INFO --- Build ---")
    assert lines[start:start + len(report)] == [
        "INFO --- Build ---", "INFO Fork build superkeka/KytyPS5-Native b4520f4", "ERROR --- Error ---",
        "ERROR Unhandled host exception: type=1 code=11 pc=0x0000000910003a6e access=1 address=0x0000000000000000",
        "ERROR  in /home/runner/work/KytyPS5-Native/KytyPS5-Native/src/loader/runtimeLinker.cpp:815",
        "INFO native shadow: stop (exit): 17 KFD queues destroyed in 20 ms", "ERROR --- Error ---",
        "ERROR vkAcquireNextImageKHR failed: ErrorOutOfDeviceMemory", "INFO --- Guest fault context ---",
        "INFO thread: Loader"]


def test_the_log_turns_over_at_1_mb(tmp_path):
    big = tmp_path / "emulator.log"
    big.write_text("x" * gamelog.MAX_BYTES)
    (tmp_path / "emulator.log.1").write_text("older")
    log, _asked = _log(tmp_path, events=[])
    log.begin(["x"], [])
    assert (tmp_path / "emulator.log.1").read_text() == "x" * gamelog.MAX_BYTES
    assert (tmp_path / "emulator.log.2").read_text() == "older"
    assert big.stat().st_size < 10_000


def test_the_event_logs_query_and_their_lines():
    query = gamelog.event_query(gamelog.CRASH_EVENTS, 0, 60, "shadPS4.exe")
    assert "Provider[@Name='Application Error'] and (EventID=1000)" in query
    assert "@SystemTime>='1970-01-01T00:00:00.000Z'" in query and "@SystemTime<='1970-01-01T00:01:00.000Z'" in query
    assert query.endswith("and EventData[Data='shadPS4.exe']]")
    xml = ("<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System>"
           "<Provider Name='Application Error'/><EventID>1000</EventID>"
           "<TimeCreated SystemTime='2026-12-01T10:00:00.1234567Z'/></System>"
           "<EventData><Data>shadPS4.exe</Data><Data>0.1</Data><Data>c0000005</Data></EventData></Event>")
    [line] = gamelog.parse_events(xml)
    assert line.endswith("Application Error event 1000: shadPS4.exe, 0.1, c0000005")
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout=xml, stderr="")
    assert len(gamelog.events(0, 60, "shadPS4.exe", run)) == 2
    assert [c[:3] for c in calls] == [["wevtutil", "qe", "System"], ["wevtutil", "qe", "Application"]]
    refused = lambda command, **kwargs: subprocess.CompletedProcess(command, 5, "", "Access is denied.")  # noqa: E731
    assert gamelog.events(0, 60, "", refused) is None


def test_memory_left_without_an_answer():
    assert gamelog.memory_line("at the end", lambda: None) == ""


def test_what_steam_passes_on_about_controllers_is_named():
    assert gamelog.steam_line({}) == "Steam: not started from Steam."
    assert gamelog.steam_line({"SteamGameId": "123"}) == "Steam: started from Steam. It set no controller variables."
    env = {"SteamGameId": "123", "SDL_GAMECONTROLLER_IGNORE_DEVICES": "0x054c/0x09cc",
           "SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD": "1", "PATH": "x"}
    assert gamelog.steam_line(env) == ("Steam: started from Steam. Controllers: SDL_GAMECONTROLLER_IGNORE_DEVICES="
                                       "0x054c/0x09cc, SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD=1.")


def test_what_a_monitor_says_of_itself():
    screen = Screen("\\\\.\\DISPLAY1", "BRAVIA", "SNY", 3840, 2160, 59.94)
    assert gamelog.own_mode(screen) == ", BRAVIA (SNY), preferred mode 3840x2160 at 59.94 Hz"
    assert gamelog.own_mode(replace(screen, maker="", hz=60.0)) == ", BRAVIA, preferred mode 3840x2160 at 60 Hz"
    assert gamelog.own_mode(replace(screen, name="", hz=0.0)) == ", SNY, preferred mode 3840x2160"
    assert gamelog.own_mode(Screen("x", "", "", 0, 0, 0.0)) == gamelog.own_mode(None) == ""


def test_the_monitors_without_windows_own_names(monkeypatch):
    """The line stays as it was when Windows gives no names, as in a session without a desktop."""
    def none():
        raise OSError("Windows did not give its screens.")
    monkeypatch.setattr(gamelog, "screens", none)
    assert all("preferred mode" not in line for line in gamelog.monitors())


def test_who_asked_for_a_restart_without_the_user_and_the_pc():
    event = ("<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System><Provider Name='User32'/>"
             "<EventID>1074</EventID><TimeCreated SystemTime='2026-12-18T08:00:00.1234567Z'/></System><EventData>"
             "<Data Name='param1'>C:\\Windows\\TrustedInstaller.exe (MY-PC)</Data><Data Name='param2'>MY-PC</Data>"
             "<Data Name='param7'>MY-PC\\me</Data></EventData></Event>")
    [line] = gamelog.parse_events(event)
    assert line.endswith("User32 event 1074: TrustedInstaller.exe asked for it") and "MY-PC" not in line
