# SPDX-License-Identifier: GPL-3.0-or-later
"""The Server page: the sshd service of a Linux host, and its sshd_config, over SSH, and the sshd of this computer, so
it can be the host."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import paramiko
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QMessageBox, QWidget

from bc250_core import applog
from bc250_core.full.pages import Output, ValueBox
from bc250_core.theme import STATE_COLORS
from bc250_core.widgets import accent

from .common import PlainMessageBox, TaskRunner, allow, lay_out, make_button, show_button, trust_unknown_host
from .connection import (
    UnknownHostKeyError,
    connect_ssh,
    read_sshd_config,
    server_status_after_action,
    validate_password_requirements,
    write_sshd_config,
)
from .connection_page import ConnectionPage
from .client_tab import NOT_CONNECTED, PASSWORD_ADVICE
from .local_host import LocalSshd, describe, local_status, set_local_sshd, supported
from .settings import current_settings

NONE = "—"
WARN = STATE_COLORS["warn"]


class Editor(Output):
    """The host's settings, to read and to change."""

    def __init__(self, placeholder: str) -> None:
        super().__init__(placeholder)
        self.setReadOnly(False)
        self.setTabChangesFocus(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumHeight(1)


class ServerManagerTab(QWidget):
    said = pyqtSignal(str)
    details_wanted = pyqtSignal()               # Connect without a host: the Connection page has to open

    def __init__(self, connection: ConnectionPage) -> None:
        super().__init__()
        self.connection = connection
        self._sshd_active: bool | None = None
        self._ssh: paramiko.SSHClient | None = None
        self._connection_values: tuple[str, int, str, str, str] | None = None
        self._pending_connection_error: Exception | None = None
        self._worker: TaskRunner | None = None
        self._workers: set[TaskRunner] = set()
        self._local_worker: TaskRunner | None = None
        self._local_active: bool | None = None
        self._label = ""                        # what it is connected to
        self.connecting, self.loaded = False, False

        self.host_box, self.local_box = ValueBox("Host"), ValueBox("This PC")
        self.connect_button = make_button("Connect", "", self.toggle_connection)
        self.toggle_service_button = make_button("Start", "The host's SSH server", self.toggle_service)
        self.load_config_button = make_button("Load", "The host's settings", self.load_config)
        self.save_config_button = make_button("Save", "Checks them first", self.save_config)
        self.local_button = make_button("Start here", "Asks Windows first", self.toggle_local_service)
        self.local_button.set_colored(True)                 # sshd starts with Windows, and the firewall opens
        self.config_editor = Editor("Connect, then press Load. The host's /etc/ssh/sshd_config opens here. You can read "
                                    "it and change it.")
        lay_out(self, [self.host_box, self.local_box],
                [self.connect_button, self.toggle_service_button, self.load_config_button, self.save_config_button,
                 self.local_button], rest=self.config_editor)
        self.connection.changed.connect(self.show_buttons)
        self.local_button.setEnabled(False)
        self.show_buttons()
        if supported():
            self._run_local(local_status)

    def show_buttons(self) -> None:
        connected, busy = self._ssh is not None, self._worker is not None
        if self.connecting:
            show_button(self.connect_button, "Connecting…", self._label)
        elif connected:
            show_button(self.connect_button, "Disconnect", self._label, accent())
        else:
            show_button(self.connect_button, "Connect", self.connection.label or "Choose a connection first")
        self.connect_button.setEnabled(not self.connecting)
        why = NOT_CONNECTED if not connected else "The app is busy with the host." if busy else ""
        show_button(self.toggle_service_button, "Stop" if self._sshd_active else "Start", "The host's SSH server")
        allow(self.toggle_service_button, why or ("The host did not say whether its SSH server runs."
                                                  if self._sshd_active is None else ""),
              "Starts or stops sshd on the host. The host has to allow sudo without a password.")
        allow(self.load_config_button, why, "Reads /etc/ssh/sshd_config from the host")
        allow(self.save_config_button, why or ("" if self.loaded else "Load the settings first."),
              "Checks the text and keeps the old file as sshd_config.bak. Then puts the new one in its place.")

    def refresh(self) -> None:
        self.perform_action("status")
        if supported():
            self._run_local(local_status)

    def _run(self, operation: Callable[[], Any], done: Callable[[Any], None]) -> None:
        if self._worker is not None:
            return
        worker = TaskRunner(operation, self)
        self._worker = worker
        self._workers.add(worker)
        worker.succeeded.connect(lambda result: self._finish_task(done, result))
        worker.failed.connect(self._show_task_error)
        worker.finished.connect(lambda worker=worker: self._release_worker(worker))
        worker.finished.connect(worker.deleteLater)
        worker.start()
        self.show_buttons()

    def _release_worker(self, worker: TaskRunner) -> None:
        self._workers.discard(worker)

    @property
    def has_running_tasks(self) -> bool:
        return any(worker.isRunning() for worker in self._workers)

    def _finish_task(self, done: Callable[[Any], None], result: Any) -> None:
        self._worker = None
        done(result)
        self.show_buttons()

    def _show_task_error(self, message: str) -> None:
        self._worker = None
        self.connecting = False
        self.said.emit("")
        if self._ssh is None:
            self.host_box.set_value(NONE)
        self.show_buttons()
        if (
            isinstance(self._pending_connection_error, UnknownHostKeyError)
            and self._connection_values is not None
        ):
            trusted = trust_unknown_host(
                self,
                self._pending_connection_error,
            )
            self._pending_connection_error = None
            if trusted:
                self._start_connection(self._connection_values)
                return
            self._connection_values = None
            return
        PlainMessageBox.critical(self, "The host said no" if self._ssh is not None else "No connection", message)

    def toggle_connection(self) -> None:
        if self._worker is not None:
            return
        if self._ssh is not None:
            applog.action("Disconnect the Server page")
            self._ssh.close()
            self._ssh = None
            self._connection_values = None
            self._pending_connection_error = None
            self._sshd_active = None
            self.loaded = False
            self.config_editor.clear()
            self.host_box.set_value(NONE)
            self.show_buttons()
            return
        if not self.connection.host:
            self.details_wanted.emit()
            return
        self._connection_values = self.connection.values()

        # Advise on password strength without preventing the connection.
        _host, _port, _username, password, key_filename = self._connection_values
        if password and not key_filename.strip():
            is_valid, _error_msg = validate_password_requirements(password)
            if not is_valid:
                PlainMessageBox.information(self, "Password advice", PASSWORD_ADVICE)

        applog.action("Connect the Server page")        # never to which host, or as whom
        self._label = self.connection.label
        self._start_connection(self._connection_values)

    def _start_connection(
        self, values: tuple[str, int, str, str, str]
    ) -> None:
        self.connecting = True
        self.show_buttons()
        self._pending_connection_error = None

        def connect() -> paramiko.SSHClient:
            try:
                return connect_ssh(
                    *values,
                    timeout=current_settings().connection_timeout,
                    compression=current_settings().sftp_compression,
                    keepalive_interval=current_settings().keepalive_interval,
                    reconnect_count=current_settings().reconnect_count,
                    reconnect_delay=current_settings().reconnect_delay,
                )
            except UnknownHostKeyError as error:
                self._pending_connection_error = error
                raise

        self._run(connect, self._connected)

    def _connected(self, client: paramiko.SSHClient) -> None:
        self._ssh = client
        applog.result("The Server page is connected.")
        self.connecting = False
        self.show_buttons()
        self.perform_action("status")

    def perform_action(self, action: str) -> None:
        if self._ssh is None or self._worker is not None:
            return
        if action != "status":
            applog.action(f"The host's SSH server: {action}")
            self.said.emit({"start": "Starting", "stop": "Stopping"}.get(action, "Restarting")
                           + " the host's SSH server…")
        client = self._ssh
        self._run(
            lambda: server_status_after_action(client, action),
            self._show_status,
        )

    def load_config(self) -> None:
        if self._ssh is None or self._worker is not None:
            return
        client = self._ssh
        applog.action("Load the host's settings")
        self.said.emit("Reading the host's settings…")
        self._run(lambda: read_sshd_config(client), self._config_loaded)

    def _config_loaded(self, text: str) -> None:
        self.config_editor.setPlainText(text)
        self.loaded = True
        self.said.emit("")

    def save_config(self) -> None:
        if self._ssh is None or self._worker is not None:
            return
        answer = PlainMessageBox.question(
            self,
            "Save the host's settings?",
            "The host checks the text first. If the text is right, it goes into /etc/ssh/sshd_config. The old file "
            "stays beside it as sshd_config.bak.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        client = self._ssh
        content = self.config_editor.toPlainText()
        applog.action("Save the host's settings")
        self.said.emit("Saving the host's settings…")
        self._run(lambda: write_sshd_config(client, content), self._config_saved)

    def _config_saved(self, _result: Any) -> None:
        self.said.emit("The host's settings are saved.")
        applog.change("The host's settings are saved.")     # never the text
        answer = PlainMessageBox.question(
            self,
            "Restart the host's SSH server?",
            "The settings are saved. They take effect after sshd restarts.",
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.perform_action("restart")

    def toggle_service(self) -> None:
        if self._sshd_active is None:
            return
        self.perform_action("stop" if self._sshd_active else "start")

    def _show_status(self, result: str) -> None:
        state = result.strip().lower()
        before = self._sshd_active
        if state == "active":
            self._sshd_active = True
        elif state in {"inactive", "failed"}:
            self._sshd_active = False
        else:
            self._sshd_active = None
        if self._sshd_active is not before or state == "failed":
            applog.result(f"The host's SSH server: {state or 'no answer'}")
        self.said.emit("")
        if self._sshd_active is None:
            self.host_box.set_value("Unknown", f"sshd says: {result.strip() or 'nothing'}", WARN)
        else:
            self.host_box.set_value("Runs" if self._sshd_active else "Stopped", "The SSH server of the host",
                                    None if self._sshd_active else WARN)
        self.show_buttons()

    def _run_local(self, operation: Callable[[], LocalSshd]) -> None:
        if self._local_worker is not None:
            return
        worker = TaskRunner(operation, self)
        self._local_worker = worker
        self._workers.add(worker)
        self.local_button.setEnabled(False)
        worker.succeeded.connect(self._show_local)
        worker.failed.connect(self._local_failed)
        worker.finished.connect(lambda worker=worker: self._release_local(worker))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _release_local(self, worker: TaskRunner) -> None:
        self._local_worker = None
        self._workers.discard(worker)

    def _show_local(self, state: LocalSshd) -> None:
        before, self._local_active = self._local_active, state.active if state.installed else None
        if self._local_active is not before:
            applog.result(f"The SSH server of this PC {'runs' if state.active else 'is stopped'}.")
        self.said.emit("")
        self.local_box.set_value("Runs" if state.active else "Stopped" if state.installed else "Not installed",
                                 describe(state))
        show_button(self.local_button, "Stop here" if state.active else "Start here", "Asks Windows first")
        allow(self.local_button, "" if state.installed else describe(state), "Stops sshd on this PC. It no longer "
              "starts with Windows. The firewall stays as it is." if state.active else "Starts sshd on this PC, now "
              "and with Windows. Opens the firewall for it, so another computer can connect to this one.")

    def _local_failed(self, message: str) -> None:
        self.said.emit("")
        self.local_button.setEnabled(self._local_active is not None)
        PlainMessageBox.critical(self, "The SSH server of this PC", message)
        self._local_worker = None
        self._run_local(local_status)

    def toggle_local_service(self) -> None:
        if self._local_active is None:
            return
        start = not self._local_active
        applog.action(f"The SSH server of this PC: {'start' if start else 'stop'}")
        self.said.emit(f"{'Starting' if start else 'Stopping'} the SSH server of this PC. "
                       "Windows asks for an administrator.")
        self._run_local(lambda: set_local_sshd(start))
