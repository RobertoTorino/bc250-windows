# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): what was pressed, changed settings, and what came of it. The window's
messages can hold a host, a user or a file, so core writes none of them: these lines are the app's own, without a name."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from bc250_core import applog
from sftp_tools import APP_ID, INFO, client_tab, settings
from sftp_tools.main_window import MainWindow


@pytest.fixture
def log(tmp_path, monkeypatch):
    """The lines of the app's log, without the time and the tag."""
    path = tmp_path / "app.log"
    monkeypatch.setattr(applog, "_app", "")
    monkeypatch.setattr(applog, "_told", set())
    monkeypatch.setattr(applog, "_shown", ("", 0.0))
    monkeypatch.setattr(applog, "_hook", lambda _log: None)
    applog.setup(APP_ID, path, private=True)
    yield lambda: [line.split(" | ", 1)[1] for line in path.read_text(encoding="utf-8").splitlines()]
    logger = applog.logger(APP_ID)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()


def line(kind: str, text: str, level: str = "INFO") -> str:
    return f"{level} | {INFO.name} | {kind} | {text}"


@pytest.fixture
def window(log, qapp, monkeypatch, tmp_path):
    settings.load_settings(tmp_path / "config")
    window = MainWindow(tmp_path / "app.log", confirm=lambda *_: True)
    yield window
    window.sftp_tab._sftp = window.sftp_tab._ssh = window.server_tab._ssh = None
    window.close()


def test_connecting_without_the_host(log, window, monkeypatch):
    page = window.connection_page
    page.host, page.username = "secret-host.example", "robin"
    tab, server = window.sftp_tab, window.server_tab
    monkeypatch.setattr(tab, "_start_connection", lambda _values: None)
    monkeypatch.setattr(server, "_start_connection", lambda _values: None)
    tab.toggle_connection()
    server.toggle_connection()
    monkeypatch.setattr(server, "perform_action", lambda _action: None)
    server._connected(SimpleNamespace(close=lambda: None))
    server._show_status("active")
    server._show_status("active")
    server.toggle_connection()
    lines = log()
    assert lines == [
        line("ACTION", "Connect the Files page"), line("ACTION", "Connect the Server page"),
        line("RESULT", "The Server page is connected."), line("RESULT", "The host's SSH server: active"),
        line("ACTION", "Disconnect the Server page")]


def test_transfers_are_counted_not_named(log, window, monkeypatch, tmp_path):
    tab = window.sftp_tab
    files = [tmp_path / name for name in ("diary.txt", "letter.txt")]
    for path in files:
        path.write_text("x", encoding="utf-8")
    monkeypatch.setattr(tab, "_sftp", SimpleNamespace(close=lambda: None))
    monkeypatch.setattr(client_tab, "remote_exists", lambda _sftp, _path: False)
    monkeypatch.setattr(tab.queue, "enqueue", lambda _job: None)
    monkeypatch.setattr(client_tab, "play_beep", lambda: None)
    tab.upload_paths([str(path) for path in files])
    tab._play_completion_beep()
    assert log() == [line("ACTION", "Upload: 2 of 2 queued"), line("RESULT", "The transfers are done.")]


def test_the_settings(log, window, tmp_path):
    from sftp_tools.settings_dialog import SettingsDialog
    dialog = SettingsDialog(window)
    dialog.timeout.setValue(25)
    next(getattr(dialog, name) for name in ("_save", "save", "accept_settings", "apply") if hasattr(dialog, name))()
    dialog.close()
    assert log() == [line("CHANGE", "Connection timeout: 25")]
