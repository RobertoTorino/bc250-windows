# SPDX-License-Identifier: GPL-3.0-or-later
"""An app's log file (applog.py): where it is, what a line looks like, an uncaught error in it, the tail, and a
folder that cannot be made."""

from __future__ import annotations

import logging
import re
import sys
import threading

import pytest
from PyQt6.QtCore import qInstallMessageHandler, qWarning

from bc250_core import AppInfo, appinfo, applog


def test_the_file_is_in_the_suites_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    assert applog.log_file("bc250-x") == tmp_path / "Local" / "bc250-windows-suite" / "bc250-x" / "bc250-x.log"


def test_the_file_and_its_lines(tmp_path, monkeypatch):
    path = applog.setup("bc250-test-app", tmp_path / "logs" / "app.log")
    assert path == tmp_path / "logs" / "app.log"
    assert applog.setup("bc250-test-app", tmp_path / "other.log") == tmp_path / "other.log"     # second: no change
    log = applog.logger("bc250-test-app")
    log.info("PCSX2 2.8.2 is installed.")
    log.error("Steam was not changed: no Steam")
    lines = path.read_text().splitlines()
    assert len(lines) == 2 and len(log.handlers) == 1
    assert re.fullmatch(r"\d\d-\d\d-\d{4} \d\d:\d\d:\d\d\.\d{3} Logwatch \| INFO \| Bc250 Test App \| RESULT \| "
                        r"PCSX2 2\.8\.2 is installed\.", lines[0])
    assert " | ERROR | Bc250 Test App | RESULT | Steam was not changed: no Steam" in lines[1]
    assert applog.tail(path) == "\n".join(lines) and applog.tail(path, 1) == lines[1]
    assert applog.tail(tmp_path / "none.log") == ""
    for handler in list(log.handlers):
        handler.close()
        log.removeHandler(handler)


def test_an_uncaught_error_is_logged(tmp_path, monkeypatch):
    reported = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: reported.append(args[1]))
    path = applog.setup("bc250-test-crash", tmp_path / "crash.log")
    try:
        raise ValueError("boom")
    except ValueError as error:
        sys.excepthook(type(error), error, error.__traceback__)
    text = path.read_text()
    assert "| ERROR | Bc250 Test Crash | RESULT | Uncaught error\n" in text and "ValueError: boom" in text
    assert [str(e) for e in reported] == ["boom"]                                 # Python's own report still comes
    log = applog.logger("bc250-test-crash")
    for handler in list(log.handlers):
        handler.close()
        log.removeHandler(handler)


def test_without_a_folder_the_log_goes_to_stderr(tmp_path, capsys):
    blocker = tmp_path / "file"
    blocker.write_text("")
    path = applog.setup("bc250-test-noroom", blocker / "app.log")              # a file where the folder would be
    log = applog.logger("bc250-test-noroom")
    assert isinstance(log.handlers[0], logging.StreamHandler) and not isinstance(log.handlers[0],
                                                                                 logging.FileHandler)
    log.info("still said")
    assert "still said" in capsys.readouterr().err and path == blocker / "app.log"
    log.handlers.clear()


def test_a_private_log_masks_the_users_folders(tmp_path, monkeypatch):
    """private=True (owner, 29-10-2026): no user name in a line."""
    from pathlib import Path
    home = Path("/home/someone")
    monkeypatch.setattr(Path, "home", lambda: home)
    path = applog.setup("bc250-private-app", tmp_path / "app.log", private=True)
    log = applog.logger("bc250-private-app")
    log.info(f"Game folder added: {home / 'Games'} (2 game(s)).")
    line = path.read_text(encoding="utf-8").splitlines()[0]
    assert str(home) not in line and ("%USERPROFILE%" if sys.platform == "win32" else "~") in line
    for handler in list(log.handlers):
        handler.close()
        log.removeHandler(handler)


def test_clear_empties_the_log_and_the_older_ones(tmp_path):
    """Clear logs (owner, 18-11-2026): the file emptied while it stays the app's log, the older ones removed."""
    path = applog.setup("bc250-test-clear", tmp_path / "app.log")
    log = applog.logger("bc250-test-clear")
    log.info("before")
    older = [tmp_path / f"app.log.{number}" for number in range(1, applog.KEPT + 1)]
    for file in older:
        file.write_text("older\n")
    assert applog.clear("bc250-test-clear", path)
    assert path.read_text() == "" and not any(file.exists() for file in older)
    log.info("after")                                   # still the app's log: its first line now
    lines = path.read_text().splitlines()
    assert len(lines) == 1 and lines[0].endswith(" | RESULT | after")
    assert applog.clear("bc250-test-none", tmp_path / "none.log") and not (tmp_path / "none.log").exists()
    for handler in list(log.handlers):
        handler.close()
        log.removeHandler(handler)


def _close(name: str) -> None:
    for handler in list(logging.getLogger(name).handlers):
        handler.close()
        logging.getLogger(name).removeHandler(handler)


@pytest.fixture
def hooks(monkeypatch):
    """The three error hooks, silent and put back after the test."""
    told = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: told.append("main"))
    monkeypatch.setattr(threading, "excepthook", lambda args: told.append("thread"))
    monkeypatch.setattr(sys, "unraisablehook", lambda args: told.append("unraisable"))
    monkeypatch.setattr(applog, "_running", "")
    return told


def test_a_threads_error_and_one_in_a_del_are_logged(tmp_path, hooks):
    path = applog.setup("bc250-test-thread", tmp_path / "t.log")

    def broken():
        raise TypeError("in a thread")

    class Broken:
        def __del__(self):
            raise KeyError("in a del")
    thread = threading.Thread(target=broken, name="reader")
    thread.start()
    thread.join()
    Broken()
    text = path.read_text()
    assert "| RESULT | Uncaught error in reader" in text and "TypeError: in a thread" in text and "KeyError: 'in a del'" in text
    assert hooks == ["thread", "unraisable"]
    _close("bc250-test-thread")


def test_the_same_error_is_written_once_with_a_count(tmp_path, hooks):
    path = applog.setup("bc250-test-repeat", tmp_path / "r.log")
    log = applog.logger("bc250-test-repeat")
    for _ in range(500):
        log.warning("No controller")
    log.info("Refresh")
    log.info("Refresh")                                     # what the user does is never counted together
    assert [line.split(" | ")[1::3] for line in path.read_text().splitlines()] == [
        ["WARNING", "No controller"], ["WARNING", "The line above came 499 more times."], ["INFO", "Refresh"],
        ["INFO", "Refresh"]]
    _close("bc250-test-repeat")


def test_a_full_file_that_another_program_has_open_keeps_its_lines(tmp_path):
    """A game's own process and the window write one log. Windows does not move a file that is open elsewhere."""
    path = tmp_path / "r.log"
    log = logging.getLogger("bc250-test-full")
    log.setLevel(logging.INFO)
    log.addHandler(applog.LogFile(path, max_bytes=60))
    path.with_name("r.log.1").write_text("older\n")
    with open(path, "a", encoding="utf-8"):
        for number in range(6):
            log.info("a line that is long, number %s", number)
        if sys.platform == "win32":
            assert path.with_name("r.log.1").read_text() == "older\n"
            assert [line[-1] for line in path.read_text().splitlines()] == list("012345")
    log.info("the last line, after the other program closed")
    assert path.read_text().splitlines() == ["the last line, after the other program closed"]
    assert path.with_name("r.log.1").read_text().endswith("number 5\n") and not list(tmp_path.glob("*.full"))
    _close("bc250-test-full")


def test_the_log_begins_and_ends_with_the_app(tmp_path, monkeypatch, hooks, info):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    folder = applog.log_file(info.app_id).parent
    folder.mkdir(parents=True)
    (folder / "crash-1.log").write_text("Windows fatal exception: access violation\n")
    (folder / "crash-2.log").write_text("")                 # killed, without a crash of its own
    shown = []
    path = applog.begin(info)
    assert applog.begin(info) == path                       # once
    applog.on_error(lambda *args: shown.append(str(args[1])))
    sys.excepthook(ValueError, ValueError("boom"), None)
    qWarning("a Qt warning")
    applog.end()
    applog.end()
    qInstallMessageHandler(None)
    text = path.read_text()
    lines = text.splitlines()
    assert f"| INFO | {info.name} | START | {info.name} 1.2.3 started. Core " in lines[0]
    assert lines[-1].endswith(f"| INFO | {info.name} | END | Closed.")
    assert text.count("started.") == text.count("Closed.") == 1
    assert f"| CRITICAL | {info.name} | RESULT | The app stopped by itself on " in text and "access violation" in text
    assert not list(folder.glob("crash-[12].log"))
    assert shown == ["boom"] and hooks == ["main"] and "ValueError: boom" in text
    _close(info.app_id)


def test_a_closed_log_leaves_no_open_file(tmp_path, monkeypatch, hooks, info):
    """A tool opens the portal in a temp folder: Windows does not delete that folder while a file in it is open."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(applog.faulthandler, "is_enabled", lambda: False)
    monkeypatch.setattr(applog.faulthandler, "enable", lambda _file: None)
    monkeypatch.setattr(applog.faulthandler, "disable", lambda: None)
    path = applog.begin(info)
    crash = list(path.parent.glob("crash-*.log"))
    applog.close(info.app_id)
    qInstallMessageHandler(None)
    assert len(crash) == 1 and not crash[0].exists() and not applog.logger(info.app_id).handlers
    path.unlink()                                           # refused while it is open


@pytest.fixture
def lines(tmp_path, monkeypatch, hooks):
    """What the running app logged: [level, kind, text] of each line."""
    monkeypatch.setattr(applog, "_app", "")
    monkeypatch.setattr(applog, "_shown", ("", 0.0))
    monkeypatch.setattr(applog, "_told", set())
    monkeypatch.setattr(appinfo, "_current", None)
    path = applog.setup("win-test-lines", tmp_path / "lines.log", private=True)
    yield lambda: [[part[1], part[3], part[4]] for line in path.read_text(encoding="utf-8").splitlines()
                   if (part := line.split(" | ", 4))]
    _close("win-test-lines")


def test_the_kinds(lines):
    applog.action("Play: Far Cry 6")
    applog.result("Far Cry 6 did not start.", logging.ERROR)
    applog.change("Start at login: on")
    assert lines() == [["INFO", "ACTION", "Play: Far Cry 6"], ["ERROR", "RESULT", "Far Cry 6 did not start."],
                       ["INFO", "CHANGE", "Start at login: on"]]


def test_a_line_for_a_window_is_the_line_in_the_file(tmp_path, hooks):
    path = applog.setup("win-test-line", tmp_path / "line.log", private=True)
    applog.logger("win-test-line").log(logging.ERROR, "%s", "100% failed.", extra={"kind": applog.CHANGE})
    shown = applog.line("win-test-line", "100% failed.", logging.ERROR, applog.CHANGE)
    assert path.read_text(encoding="utf-8").splitlines()[-1].split(" | ")[1:] == shown.split(" | ")[1:]
    _close("win-test-line")


def test_without_an_app_nothing_is_written(monkeypatch, capsys):
    monkeypatch.setattr(applog, "_app", "")
    applog.action("Play")
    applog.shown("A message", logging.ERROR)
    applog.once("A sensor")
    monkeypatch.setattr(applog, "_app", "win-closed-app")       # its log is closed
    applog.result("Late", logging.ERROR)
    assert capsys.readouterr().err == ""


def test_a_message_that_counts_or_comes_at_every_look_is_written_once(lines, monkeypatch):
    now = [100.0]
    monkeypatch.setattr(applog.time, "monotonic", lambda: now[0])
    for left in (3, 2, 1):
        applog.shown(f"The app closes in {left} seconds.")
        now[0] += 1
    applog.shown("")
    applog.shown("Saved.")
    now[0] += applog.AGAIN_S + 1
    applog.shown("Saved.\nTwice")
    applog.shown("Saved.")
    assert [text for _level, _kind, text in lines()] == ["The app closes in 3 seconds.", "Saved.", "Saved. Twice", "Saved."]


def test_what_fails_at_every_look_is_written_once(lines, tmp_path):
    for _ in range(3):
        applog.once("The sensor gave no values.")
        applog.unreadable(tmp_path / "gone", FileNotFoundError(2, "not there"))
        applog.unreadable("D:\\Games", PermissionError(13, "Access is denied"))
    assert lines() == [["WARNING", "RESULT", "The sensor gave no values."],
                       ["WARNING", "RESULT", "D:\\Games could not be read: Access is denied."]]


def test_an_app_with_private_messages_keeps_them_out(lines, monkeypatch):
    monkeypatch.setattr(appinfo, "_current", AppInfo("win-test-lines", "Win Test", "1.0.0", private_messages=True))
    applog.shown("Signed in as someone@example.com")
    applog.answered("Delete the profile home-server?", "Delete")
    applog.action("Connect")                                    # what the app writes itself stays
    assert lines() == [["INFO", "ACTION", "Connect"]]


def test_a_window_and_its_questions_are_in_the_log(lines, qapp, monkeypatch):
    from PyQt6.QtWidgets import QDialog, QMessageBox
    from bc250_core.full import popups
    monkeypatch.setattr(popups, "ask", lambda _dialog: QDialog.DialogCode.Accepted)
    assert popups.confirm(None, "Stop the game?", "What was not saved is lost: C:\\secret", "Stop")
    monkeypatch.setattr(popups, "ask", lambda _dialog: QDialog.DialogCode.Rejected)
    assert not popups.confirm(None, "Stop the game?", "", "Stop")
    popups.MessageBox.critical(None, "Not saved", "The disk is full.")
    popups.MessageBox.warning(None, "Not saved", "<b>x</b>", rich=True)
    assert popups.MessageBox.question(None, "Remove?", "facts") == QMessageBox.StandardButton.Cancel
    assert lines() == [["INFO", "ACTION", "Stop the game? Stop"], ["INFO", "ACTION", "Stop the game? Cancel"],
                       ["ERROR", "RESULT", "Not saved: The disk is full."], ["WARNING", "RESULT", "Not saved"],
                       ["INFO", "ACTION", "Remove? Cancel"]]


def test_a_run_as_administrator_is_in_the_log(lines, qapp):
    from bc250_core import elevated
    argv = ["python.exe", "-c", "import sys", "--apply", "S-1-5-21-1", "C:\\Users\\someone", "on"]
    assert elevated.words(argv) == "--apply on"

    class Ended:
        code = 3

        def poll(self):
            return self.code
    runner = elevated.Runner(None, lambda _argv: Ended())
    applog.action("before")
    runner._starting = True
    runner._on_launched(Ended(), "")
    runner._poll()
    runner._on_launched(None, "")
    runner._on_launched(None, "no such file")
    assert [line[0] for line in lines()] == ["INFO", "WARNING", "WARNING", "ERROR"]
    assert lines()[1][2].endswith("exit code 3.")


def test_a_name_comes_from_the_apps_info():
    AppInfo("win-pcsx2-test", "Win PCSX2 Manager", "1.0.0")
    assert appinfo.name_of("win-pcsx2-test") == "Win PCSX2 Manager"
    assert appinfo.name_of("win-no-info") == "Win No Info"
