# SPDX-License-Identifier: GPL-3.0-or-later
"""File logging for the application."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from bc250_core import applog

LOGGER_NAME = "win-sftp"


def get_logger() -> logging.Logger:
    return logging.getLogger(LOGGER_NAME)


def setup_logging(log_file: Path, log_max_mb: int = 10, level: str = "INFO") -> None:
    """core's log of the app (applog.py), which create_app() switched on already, with the size and the level
    the settings give it.

    Args:
        log_file: Path to the log file
        log_max_mb: Maximum log file size in MB before rotation (1-100)
        level: What is logged, one of settings.LOG_LEVELS
    """
    applog.setup(LOGGER_NAME, log_file, private=True)
    for handler in get_logger().handlers:
        if isinstance(handler, RotatingFileHandler):
            handler.maxBytes = max(1_000_000 * log_max_mb, 1024)        # at least 1 KB
    set_log_level(level)


def set_log_level(level: str) -> None:
    get_logger().setLevel(getattr(logging, level, logging.INFO))


class ErrorCallbackHandler(logging.Handler):
    """Calls ``callback`` for every ERROR or higher record (any thread)."""

    def __init__(self, callback) -> None:
        super().__init__(level=logging.ERROR)
        self.callback = callback

    def emit(self, record: logging.LogRecord) -> None:
        self.callback()
