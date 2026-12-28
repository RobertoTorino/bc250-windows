# SPDX-License-Identifier: GPL-3.0-or-later
"""An app's log file (applog.py): where it is, what a line looks like, an uncaught error in it, the tail, and a
folder that cannot be made."""

from __future__ import annotations

import logging
import sys
import threading

import pytest
from PyQt6.QtCore import qInstallMessageHandler, qWarning

from bc250_core import applog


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
    assert lines[0].endswith(" INFO PCSX2 2.8.2 is installed.") and lines[1].split()[2] == "ERROR"
    assert lines[0][2] == "-" and lines[0][10] == " "                           # DD-MM-YYYY HH:MM:SS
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
    assert "ERROR Uncaught error" in text and "ValueError: boom" in text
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
    assert len(lines) == 1 and lines[0].endswith(" INFO after")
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
    assert "ERROR Uncaught error in reader" in text and "TypeError: in a thread" in text and "KeyError: 'in a del'" in text
    assert hooks == ["thread", "unraisable"]
    _close("bc250-test-thread")


def test_the_same_error_is_written_once_with_a_count(tmp_path, hooks):
    path = applog.setup("bc250-test-repeat", tmp_path / "r.log")
    log = applog.logger("bc250-test-repeat")
    for _ in range(500):
        log.warning("No controller")
    log.info("Refresh")
    log.info("Refresh")                                     # what the user does is never counted together
    assert [line.split(" ", 2)[2] for line in path.read_text().splitlines()] == [
        "WARNING No controller", "WARNING The line above came 499 more times.", "INFO Refresh", "INFO Refresh"]
    _close("bc250-test-repeat")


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
    assert f" INFO {info.name} 1.2.3 started. Core " in lines[0] and lines[-1].endswith(" INFO Closed.")
    assert text.count("started.") == text.count("Closed.") == 1
    assert "CRITICAL The app stopped by itself on " in text and "access violation" in text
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
