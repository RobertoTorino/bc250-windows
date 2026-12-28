# SPDX-License-Identifier: GPL-3.0-or-later
"""A log file per app (owner, 24-10-2026): <app id>.log in the app's folder (platform.app_data()), one line per
thing the app says or does, with the time, and every uncaught error with its traceback. The file turns over at 1 MB,
with three older ones kept, so it never grows past a few MB; clear() empties it. An app calls setup() once at start
and logger() wherever it logs; what the file holds the app also shows in its window, so the log is what happened in
words, not a debug trace. core's create_app() switches it on for every app with a window (begin()); a program without one
calls setup() itself.

The levels (owner, 27-12-2026): CRITICAL the app stopped by itself; ERROR an error no code caught, or an action that
failed; WARNING something the app went around; INFO what it did.

Personal data stays out of it as it stays out of everything else the suite writes: an app logs what it did, not
keys or account details."""

from __future__ import annotations

import atexit
import faulthandler
import logging
import os
import sys
import threading
import time
from collections.abc import Callable
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import TYPE_CHECKING

from .platform import app_data, private as private_text

if TYPE_CHECKING:
    from .appinfo import AppInfo

MAX_BYTES = 1_000_000
KEPT = 3
REPEAT_S = 60                           # the same warning or error within this time is counted, not written
FORMAT = "%(asctime)s %(levelname)s %(message)s"
DATE = "%d-%m-%Y %H:%M:%S"
# What the emulator printed, beside the app's log (owner, 26-11-2026): a game manager's run wrapper writes it
# and its View logs tab shows it (log_page)
EMULATOR_LOG = "emulator.log"
_running = ""                           # the app whose log begin() switched on
_crash_file: Callable | None = None     # what closes and removes its file for a crash


def log_file(app_id: str) -> Path:
    """The app's log: %LOCALAPPDATA%\\bc250-windows-suite\\<app id>\\<app id>.log (platform.app_data())."""
    return app_data(app_id) / f"{app_id}.log"


def logger(app_id: str) -> logging.Logger:
    return logging.getLogger(app_id)


class _Private(logging.Formatter):
    """Every line with the user's home folder written as ~: no user name in a log (platform.private)."""

    def format(self, record: logging.LogRecord) -> str:
        return private_text(super().format(record))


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
        key = (record.levelno, record.getMessage(), type(error), str(error))
        if record.levelno >= logging.WARNING and key == self._last and record.created - self._since < REPEAT_S:
            self._times += 1
            return
        self._count()
        self._last, self._since = key, record.created
        super().emit(record)

    def _count(self) -> None:
        times, self._times = self._times, 0
        if times and self._last is not None:
            super().emit(logging.LogRecord("", self._last[0], "", 0, f"The line above came {times} more times.", (), None))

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
    path = path or log_file(app_id)
    log = logger(app_id)
    if log.handlers:
        return path
    log.setLevel(logging.INFO)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handler: logging.Handler = LogFile(path)
    except OSError:
        handler = logging.StreamHandler()
    handler.setFormatter((_Private if private else logging.Formatter)(FORMAT, DATE))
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
    global _running
    path = setup(info.app_id, private=True)
    if _running == info.app_id:
        return path
    _running = info.app_id
    log = logger(info.app_id)
    system = f"Windows {sys.getwindowsversion().build}" if sys.platform == "win32" else sys.platform
    log.info("%s %s started. Core %s, Python %s, PyQt %s, %s.", info.name, info.version, core_version,
             sys.version.split()[0], PYQT_VERSION_STR, system)
    _crashes(path.parent, log)
    _qt(log)
    return path


def end() -> None:
    """The last line, from core's exec_app(): a log without it ended by itself."""
    global _running
    if _running:
        logger(_running).info("Closed.")
        _running = ""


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
