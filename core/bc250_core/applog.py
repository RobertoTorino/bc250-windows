# SPDX-License-Identifier: GPL-3.0-or-later
"""A log file per app (owner, 24-10-2026): <app id>.log in the app's folder (platform.app_data()), one line per
thing the app says or does, with the time, and every uncaught error with its traceback. The file turns over at 1 MB,
with three older ones kept, so it never grows past a few MB; clear() empties it. An app calls setup() once at start
and action(), result() or change() wherever it logs. The log is what happened in words, not a debug trace. core's create_app() switches it on for every app with a window (begin()); a program without one
calls setup() itself.

A line (owner, 27-12-2026): 27-12-2026 20:47:12.345 Logwatch | INFO | Win Game Loader | ACTION | Play: Far Cry 6
Logwatch Manager finds it by those tags. The kinds: START and END of the app, ACTION what the user did, RESULT what came
of it, CHANGE a setting that is different now. A line logged without a kind is a RESULT. core writes the messages of a
window (shown()) and the runs as administrator by itself.

The levels (owner, 27-12-2026): CRITICAL the app stopped by itself; ERROR an error no code caught, or an action that
failed; WARNING something the app went around; INFO what it did.

Personal data stays out of it as it stays out of everything else the suite writes: an app logs what it did, not
passwords, keys, account details or what the user typed in a search. An app whose messages can hold such a thing says
so with AppInfo's private_messages: they are then not written by themselves. What the user presses is in the log by
itself too (presses.py).

An except for every Exception writes what it caught, or says why not with "silent:" in its comment
(tools/tests/test_app_logs.py)."""

from __future__ import annotations

import atexit
import faulthandler
import logging
import os
import re
import sys
import threading
import time
from collections.abc import Callable
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import TYPE_CHECKING

from . import appinfo
from .platform import app_data, private as private_text

if TYPE_CHECKING:
    from .appinfo import AppInfo

MAX_BYTES = 1_000_000
KEPT = 3
REPEAT_S = 60                           # the same warning or error within this time is counted, not written
DATE = "%d-%m-%Y %H:%M:%S"
TAG = "Logwatch"
START, ACTION, RESULT, CHANGE, END = KINDS = ("START", "ACTION", "RESULT", "CHANGE", "END")
AGAIN_S = 15                            # a message that is shown again within this time is not written again
# What the emulator printed, beside the app's log (owner, 26-11-2026): a game manager's run wrapper writes it
# and its View logs tab shows it (log_page)
EMULATOR_LOG = "emulator.log"
_running = ""                           # the app whose log begin() switched on
_app = ""                               # the app core's own lines go to: the running one, else the last setup()
_shown = ("", 0.0)                      # the last message of a window, without its numbers, and when it was there
_told: set[str] = set()                 # what once() wrote
_crash_file: Callable | None = None     # what closes and removes its file for a crash


def log_file(app_id: str) -> Path:
    """The app's log: %LOCALAPPDATA%\\bc250-windows-suite\\<app id>\\<app id>.log (platform.app_data())."""
    return app_data(app_id) / f"{app_id}.log"


def logger(app_id: str) -> logging.Logger:
    return logging.getLogger(app_id)


class _Line(logging.Formatter):
    """A line with its tags. *private*: the user's home folder written as ~, so no user name is in a log
    (platform.private)."""

    def __init__(self, private: bool) -> None:
        super().__init__()
        self.private = private

    def format(self, record: logging.LogRecord) -> str:
        time_of = f"{time.strftime(DATE, time.localtime(record.created))}.{int(record.msecs):03d}"
        kind, name = getattr(record, "kind", RESULT), appinfo.name_of(record.name)
        line = f"{time_of} {TAG} | {record.levelname} | {name} | {kind} | {super().format(record)}"
        return private_text(line) if self.private else line


class LogFile(RotatingFileHandler):
    """The log's file. A warning or an error that comes again and again is written once a minute, with a count, so one
    that repeats sixty times a second does not push everything else out of the file."""

    def __init__(self, path: Path, max_bytes: int = MAX_BYTES) -> None:
        self._last: tuple | None = None
        self._since = 0.0
        self._times = 0
        super().__init__(path, maxBytes=max_bytes, backupCount=KEPT, encoding="utf-8")

    def emit(self, record: logging.LogRecord) -> None:
        error = record.exc_info[1] if record.exc_info else None
        key = (record.levelno, record.getMessage(), type(error), str(error), record.name, getattr(record, "kind", RESULT))
        if record.levelno >= logging.WARNING and key == self._last and record.created - self._since < REPEAT_S:
            self._times += 1
            return
        self._count()
        self._last, self._since = key, record.created
        super().emit(record)

    def doRollover(self) -> None:  # noqa: N802 (logging's name)
        """A full file moves aside only when no other program of the app has it open: Windows refuses that. It then
        grows on until the next line that can. Without this look first, logging would push the older files out one by
        one and lose the line."""
        if self.stream is not None:
            self.stream.close()
            self.stream = None  # type: ignore[assignment]
        aside = f"{self.baseFilename}.full"
        try:
            os.replace(self.baseFilename, aside)
        except OSError:
            self.stream = self._open()
            return
        super().doRollover()
        try:
            os.replace(aside, f"{self.baseFilename}.1")
        except OSError:
            pass                            # it is written over at the next full file

    def _count(self) -> None:
        times, self._times = self._times, 0
        if times and self._last is not None:
            level, *_, name, kind = self._last
            again = logging.LogRecord(name, level, "", 0, f"The line above came {times} more times.", (), None)
            again.kind = kind
            super().emit(again)

    def close(self) -> None:
        with self.lock:
            self._count()
        super().close()


def setup(app_id: str, path: Path | None = None, private: bool = False) -> Path:
    """The app's log, in *path* (its own file, log_file(app_id), when not given): every record of
    logger(app_id) goes there, and every error no code caught, in the main thread, in another thread or in a __del__,
    before Python reports it. A second call changes nothing. Returns the file; when it cannot be made, the log goes to
    stderr and the file is still what is returned. *private*: the user's folders masked in every line (owner,
    29-10-2026: no user name in a log)."""
    global _app
    path = path or log_file(app_id)
    log = logger(app_id)
    if not _running:
        _app = app_id
    if log.handlers:
        return path
    log.setLevel(logging.INFO)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handler: logging.Handler = LogFile(path)
    except OSError:
        handler = logging.StreamHandler()
    handler.setFormatter(_Line(private))
    log.addHandler(handler)
    _hook(log)
    return path


def _hook(log: logging.Logger) -> None:
    previous, in_thread, dropped = sys.excepthook, threading.excepthook, sys.unraisablehook

    def excepthook(kind, error, trace) -> None:
        if not issubclass(kind, KeyboardInterrupt):
            log.error("Uncaught error", exc_info=(kind, error, trace))
        previous(kind, error, trace)

    def thread_hook(args) -> None:
        if args.exc_type is not SystemExit:
            name = args.thread.name if args.thread is not None else "a thread"
            log.error("Uncaught error in %s", name, exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
        in_thread(args)

    def unraisable(args) -> None:
        log.error("Uncaught error while Python cleaned up", exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
        dropped(args)
    sys.excepthook, threading.excepthook, sys.unraisablehook = excepthook, thread_hook, unraisable


def on_error(show: Callable) -> None:
    """*show*(kind, error, trace) after the log has an uncaught error, for an app that tells the user (the portal). An app
    never sets sys.excepthook itself: the log would miss the error (tools/tests/test_app_logs.py)."""
    logged = sys.excepthook

    def excepthook(kind, error, trace) -> None:
        logged(kind, error, trace)
        show(kind, error, trace)
    sys.excepthook = excepthook


def begin(info: AppInfo) -> Path:
    """The log of the app *info* names, switched on by core's create_app(), so no app can forget it (owner,
    27-12-2026): a first line with the versions, Qt's own warnings, and a crash of Python, Qt or another DLL. Such a
    crash leaves no time to log: its place goes to a file of its own, which the next start puts in the log."""
    from PyQt6.QtCore import PYQT_VERSION_STR
    from . import __version__ as core_version
    global _running, _app
    path = setup(info.app_id, private=True)
    if _running == info.app_id:
        return path
    _running = _app = info.app_id
    log = logger(info.app_id)
    system = f"Windows {sys.getwindowsversion().build}" if sys.platform == "win32" else sys.platform
    log.info("%s %s started. Core %s, Python %s, PyQt %s, %s.", info.name, info.version, core_version,
             sys.version.split()[0], PYQT_VERSION_STR, system, extra={"kind": START})
    _crashes(path.parent, log)
    _qt(log)
    return path


def end() -> None:
    """The last line, from core's exec_app(): a log without it ended by itself."""
    global _running, _app
    if _running:
        logger(_running).info("Closed.", extra={"kind": END})
        _running = _app = ""


def _write(level: int, kind: str, text: str) -> None:
    """Into the log of the app that runs. Without one, in a test or a tool, nothing is written."""
    log = logger(_app) if _app else None
    if log is not None and log.handlers:
        log.log(level, "%s", text, extra={"kind": kind})


def action(text: str) -> None:
    """What the user did: Play: Far Cry 6."""
    _write(logging.INFO, ACTION, text)


def result(text: str, level: int = logging.INFO) -> None:
    """What came of it. *level* ERROR when it failed, WARNING when the app went around something."""
    _write(level, RESULT, text)


def change(text: str) -> None:
    """A setting that is different now: Start at login: on."""
    _write(logging.INFO, CHANGE, text)


def line(app_id: str, text: str, level: int = logging.INFO, kind: str = RESULT) -> str:
    """The line as the file has it, for a window that shows its own log (log_page)."""
    record = logging.LogRecord(app_id, level, "", 0, "%s", (text,), None)
    record.kind = kind
    return _Line(True).format(record)


def once(text: str) -> None:
    """A WARNING that is written one time while the app runs, for what fails at every look: a sensor, a folder."""
    if _app and text not in _told:
        _told.add(text)
        _write(logging.WARNING, RESULT, text)


def unreadable(path: object, error: Exception) -> None:
    """A file or a folder that is there and cannot be read, or whose contents are damaged, once. One that is not there is
    no news."""
    if not isinstance(error, (FileNotFoundError, NotADirectoryError)):
        once(f"{path} could not be read: {getattr(error, 'strerror', None) or error}.")


def keeps_messages_out() -> bool:
    """Whether the app that runs has private_messages."""
    info = appinfo.current()
    return info is not None and info.app_id == _app and info.private_messages


def shown(text: str, level: int = logging.INFO) -> None:
    """A message a window shows. One that counts, or that is set at every look, is written the first time only."""
    global _shown
    text = " ".join(text.split())
    if not text or not _app or keeps_messages_out():
        return
    same, now = re.sub(r"\d+", "", text), time.monotonic()
    again = same == _shown[0] and now - _shown[1] < AGAIN_S
    _shown = (same, now)
    if not again:
        _write(level, RESULT, text)


def answered(question: str, answer: str) -> None:
    """A question and the button that was chosen. The facts under the question are not written: they can hold names."""
    if not keeps_messages_out():
        action(f"{' '.join(question.split())} {answer}")


def close(app_id: str) -> None:
    """The log's files closed, for a tool that opens an app in a temp folder and deletes that folder afterward: Windows
    does not delete a file that is open."""
    end()
    for handler in list(logger(app_id).handlers):
        logger(app_id).removeHandler(handler)
        handler.close()
    if _crash_file is not None:
        _crash_file()


def _crashes(folder: Path, log: logging.Logger) -> None:
    global _crash_file
    for old in sorted(folder.glob("crash-*.log")):
        try:
            text = old.read_text(encoding="utf-8", errors="replace").strip()
            when = time.strftime(DATE, time.localtime(old.stat().st_mtime))
            old.unlink()                    # Windows refuses it while the app that made it still runs
        except OSError:
            continue
        if text:
            log.critical("The app stopped by itself on %s:\n%s", when, text)
    if faulthandler.is_enabled():           # a test run has its own
        return
    mine = folder / f"crash-{os.getpid()}.log"
    try:
        stream = open(mine, "w", encoding="utf-8")  # noqa: SIM115 (open while the app runs)
    except OSError:
        return
    faulthandler.enable(stream)

    def gone() -> None:
        global _crash_file
        atexit.unregister(gone)
        _crash_file = None
        faulthandler.disable()
        stream.close()
        mine.unlink(missing_ok=True)
    atexit.register(gone)
    _crash_file = gone


def _qt(log: logging.Logger) -> None:
    from PyQt6.QtCore import QtMsgType, qInstallMessageHandler
    levels = {QtMsgType.QtWarningMsg: logging.WARNING, QtMsgType.QtCriticalMsg: logging.ERROR,
              QtMsgType.QtFatalMsg: logging.CRITICAL}

    def message(kind, _context, text: str) -> None:
        if kind in levels:
            log.log(levels[kind], "Qt: %s", text)
        if sys.stderr is not None:          # none in an app without a terminal
            print(text, file=sys.stderr)
    previous = qInstallMessageHandler(message)
    if previous is not None:                # a test run's own
        qInstallMessageHandler(previous)


def clear(app_id: str, path: Path | None = None) -> bool:
    """The app's log emptied (owner, 18-11-2026: Clear Logs): the file itself, *path* (log_file(app_id) when not
    given), and the older ones kept beside it. The file stays open and in use: the next line the app logs is its
    first. False when a file could not be emptied or removed."""
    path = path or log_file(app_id)
    done = True
    for handler in logger(app_id).handlers:
        if isinstance(handler, logging.FileHandler) and Path(handler.baseFilename) == path.absolute():
            handler.acquire()
            try:
                if handler.stream is not None:      # opened to append: after this the next line is the first
                    handler.stream.truncate(0)
            except OSError:
                done = False
            finally:
                handler.release()
    try:
        if path.exists():
            path.write_text("", encoding="utf-8")
        for number in range(1, KEPT + 1):
            path.with_name(f"{path.name}.{number}").unlink(missing_ok=True)
    except OSError:
        done = False
    return done


def tail(path: Path, lines: int = 200) -> str:
    """The last *lines* of the log, "" when there is none yet."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return "\n".join(text.rstrip("\n").split("\n")[-lines:]) if text.strip() else ""
