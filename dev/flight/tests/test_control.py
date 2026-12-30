# SPDX-License-Identifier: GPL-3.0-or-later
"""Start, Stop, since when and At sign-in, with a fake process and a Startup folder in a temp folder: no test starts
a recorder here or writes to the real Startup folder."""

from __future__ import annotations

import datetime
import json
import os
import subprocess
from pathlib import Path

from nexus_flight_recorder import control, recorder


def test_start_runs_the_script_without_a_window():
    started = []
    control.start("-x", popen=lambda argv, **options: started.append((argv, options)))
    argv, options = started[0]
    assert Path(argv[0]).name.lower() in ("pythonw.exe", "python.exe", "python") and argv[1:3] == ["-E", "-s"]
    assert argv[3] == str(recorder.SCRIPT) and argv[4] == "--names=-x"
    assert options["creationflags"] & control.DETACHED_PROCESS and options["stdout"] is subprocess.DEVNULL


def test_since_comes_from_the_recorder_s_file(tmp_path):
    assert control.since(tmp_path) == ""
    (tmp_path / recorder.STATE).write_text(json.dumps({"since": "2026-12-07T08:05:00"}), encoding="utf-8")
    assert control.since(tmp_path, datetime.date(2026, 12, 7)) == "08:05"
    assert control.since(tmp_path, datetime.date(2026, 12, 8)) == "07-12 08:05"
    (tmp_path / recorder.STATE).write_text("{", encoding="utf-8")
    assert control.since(tmp_path) == ""


def test_a_recorder_with_older_code_is_not_the_checkouts(tmp_path):
    assert control.current(tmp_path)                        # no file: nothing is known
    state = tmp_path / recorder.STATE
    state.write_text(json.dumps({"pid": 1, "code": recorder.code()}), encoding="utf-8")
    assert control.current(tmp_path)
    state.write_text(json.dumps({"pid": 1, "code": "other"}), encoding="utf-8")
    assert not control.current(tmp_path)
    state.write_text(json.dumps({"pid": 1}), encoding="utf-8")          # a recorder from before it wrote its code
    assert not control.current(tmp_path)
    state.write_text("[]", encoding="utf-8")
    assert control.current(tmp_path)


def test_no_recorder_under_names_nobody_uses():
    assert not control.running("-nobody-uses-this") and not control.stop("-nobody-uses-this")


def test_at_sign_in_is_a_shortcut_in_the_startup_folder(tmp_path):
    made = []

    def make(link, target, arguments, **options):
        made.append((link, target, arguments, options))
        link.parent.mkdir(parents=True, exist_ok=True)
        link.write_bytes(b"lnk")
    assert not control.at_sign_in(tmp_path)
    control.set_at_sign_in(True, tmp_path, make)
    link, target, arguments, options = made[0]
    assert link == tmp_path / "Nexus Flight Recorder.lnk" and control.at_sign_in(tmp_path)
    assert target == Path(control.argv()[0]) and arguments.startswith("-E -s ") and str(recorder.SCRIPT) in arguments
    assert options["workdir"] == recorder.SCRIPT.parent
    control.set_at_sign_in(False, tmp_path, make)
    assert not control.at_sign_in(tmp_path)


def test_the_startup_folder_is_the_user_s_own(tmp_path):
    """Under %APPDATA%, which the conftest moved into a temp folder."""
    assert control.startup_folder().parts[-5:] == ("Microsoft", "Windows", "Start Menu", "Programs", "Startup")
    assert str(control.startup_folder()).startswith(str(tmp_path))


def test_the_task_before_sign_in_runs_the_recorder_at_windows_start_with_the_user_s_own_rights():
    import xml.etree.ElementTree as ElementTree
    command = [r"C:\x\pythonw.exe", "-E", "-s", r"C:\a b\recorder.py"]
    task = ElementTree.fromstring(control.task_xml(command, Path(r"C:\a b"), "S-1-5-21-1-2-3-1001")
                                  .split("\n", 1)[1])
    ns = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
    assert task.find("t:Triggers/t:BootTrigger/t:Enabled", ns).text == "true"
    principal = task.find("t:Principals/t:Principal", ns)
    assert [principal.find(f"t:{key}", ns).text for key in ("UserId", "LogonType", "RunLevel")] == [
        "S-1-5-21-1-2-3-1001", "S4U", "LeastPrivilege"]                 # no password, no administrator's rights
    settings = {child.tag.split("}")[1]: child.text for child in task.find("t:Settings", ns)}
    assert settings["MultipleInstancesPolicy"] == "IgnoreNew" and settings["ExecutionTimeLimit"] == "PT0S"
    assert settings["DisallowStartIfOnBatteries"] == settings["StopIfGoingOnBatteries"] == "false"
    run = task.find("t:Actions/t:Exec", ns)
    assert run.find("t:Command", ns).text == command[0]
    assert run.find("t:Arguments", ns).text == '-E -s "C:\\a b\\recorder.py"'
    assert run.find("t:WorkingDirectory", ns).text == r"C:\a b"


def test_before_sign_in_asks_windows_once_for_schtasks(tmp_path):
    asked = []

    def elevate(program, parameters):
        asked.append((program, parameters, sorted(p.name for p in tmp_path.iterdir())))
        return 0
    control.set_before_sign_in(True, tmp_path, elevate, sid=lambda: "S-1-5-21-9")
    program, parameters, files = asked[0]
    assert program == "schtasks.exe" and files == [control.TASK_FILE]
    assert parameters.startswith('/Create /TN "\\bc250-windows-suite\\Nexus Flight Recorder" /XML ')
    assert parameters.endswith(" /F") and not (tmp_path / control.TASK_FILE).exists()      # the file is gone after
    control.set_before_sign_in(False, tmp_path, elevate)
    assert asked[1][1] == '/Delete /TN "\\bc250-windows-suite\\Nexus Flight Recorder" /F' and len(asked) == 2


def test_a_no_to_windows_question_or_a_failure_says_so(tmp_path):
    import pytest
    with pytest.raises(RuntimeError, match="answered with No"):
        control.set_before_sign_in(True, tmp_path, lambda *a: control.ERROR_CANCELLED, sid=lambda: "S-1-5-21-9")
    with pytest.raises(RuntimeError, match="exit code 1"):
        control.set_before_sign_in(False, tmp_path, lambda *a: 1)


def test_whether_the_task_is_there_needs_no_administrator():
    asked = []

    def run(argv, **options):
        asked.append(argv)
        return subprocess.CompletedProcess(argv, 0 if len(asked) == 1 else 1)
    assert control.before_sign_in(run) and not control.before_sign_in(run)
    assert asked[0] == ["schtasks.exe", "/Query", "/TN", control.TASK]


def test_the_user_s_sid_is_read_without_the_user_s_name():
    sid = control.user_sid()
    assert sid.startswith("S-1-5-") and os.environ.get("USERNAME", "?") not in sid


def test_a_recorder_in_another_session_is_seen_and_stopped_with_a_file(tmp_path):
    (tmp_path / recorder.STATE).write_text(json.dumps({"since": "2026-12-07T08:05:00", "pid": os.getpid()}),
                                           encoding="utf-8")
    assert recorder.running_elsewhere(tmp_path) and not recorder.running_elsewhere(tmp_path, own=os.getpid())
    assert control.running(out=tmp_path)                    # this test's python stands in for it
    assert control.stop(out=tmp_path) and (tmp_path / recorder.STOP_FILE).is_file()
    (tmp_path / recorder.STATE).write_text(json.dumps({"pid": 4_000_000_001}), encoding="utf-8")      # long gone
    (tmp_path / recorder.STOP_FILE).unlink()
    assert not control.running(out=tmp_path) and not control.stop(out=tmp_path)
    assert not (tmp_path / recorder.STOP_FILE).exists()


def test_a_recorder_whose_process_this_session_cannot_open_is_seen_by_its_day_file(tmp_path):
    """The task's recorder runs in session 0: its process cannot be opened from here, its file can be read."""
    (tmp_path / recorder.STATE).write_text(json.dumps({"pid": 4321}), encoding="utf-8")
    day = tmp_path / "2026-12-07.csv"
    day.write_text("time\n", encoding="utf-8")
    written = day.stat().st_mtime
    hidden = lambda pid: False                                          # noqa: E731
    assert recorder.running_elsewhere(tmp_path, is_alive=hidden, clock=lambda: written + recorder.FRESH_S)
    assert not recorder.running_elsewhere(tmp_path, is_alive=hidden, clock=lambda: written + recorder.FRESH_S + 1)
    assert not recorder.running_elsewhere(tmp_path, own=4321, is_alive=hidden, clock=lambda: written)
