# SPDX-License-Identifier: GPL-3.0-or-later
"""The Files page: the folder of this PC and the server's side by side, with the buttons that connect, copy and
delete."""

from __future__ import annotations

import os
import posixpath
import stat
from collections.abc import Callable
from html import escape
from typing import Any

import paramiko
from PyQt6.QtCore import QPoint, pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from bc250_core import applog
from bc250_core.full import design, popups
from bc250_core.platform import private
from bc250_core.theme import muted
from bc250_core.widgets import accent, current_theme

from .app_logging import get_logger
from .common import (PlainMessageBox, TaskRunner, allow, lay_out, make_button, plain_label, show_button,
                     trust_unknown_host)
from .connection import UnknownHostKeyError, connect_ssh, transport_alive, validate_password_requirements
from .connection_page import ConnectionPage
from .file_table import UP, Entry, FileTable, LocalFileTable, RemoteFileTable
from .settings import current_settings
from .sound import play_beep
from .transfer_queue import FAILED, QUEUED, TransferJob, TransferQueue
from .transfers import delete_local, delete_remote, remote_exists

PASSWORD_ADVICE = ("This password is not a safe one. A better one has at least 8 characters, with 1 special "
                   "character, 1 number and 1 capital letter. The app connects all the same.")
NAMES_SHOWN = 8                                 # of what a question is about; a longer list would leave the screen
HEADING_FONT = 26                               # px at full size
NOT_CONNECTED = "Connect to a server first."


def local_folder(shown: str) -> str:
    """The folder the local path field names: %USERPROFILE% and the like, and ~, written out."""
    return os.path.abspath(os.path.expandvars(os.path.expanduser(shown)))


class PathLine(QLineEdit):
    """The open folder, as a heading that can be typed in. Enter opens what is typed."""

    typed = pyqtSignal()

    def __init__(self, text: str = "") -> None:
        super().__init__(text)
        self.setToolTip("Type another folder here, then press Enter.")
        self.editingFinished.connect(self._finished)

    def _finished(self) -> None:
        if self.isModified():                   # not when the focus only passed
            self.setModified(False)
            self.typed.emit()

    def set_scale(self, scale: float) -> None:
        self.setStyleSheet(f"QLineEdit {{ font-size:{round(HEADING_FONT * scale)}px; font-weight:700; padding:0; "
                           f"border:none; border-bottom:2px solid transparent; background:transparent; "
                           f"color:{muted(current_theme())}; }}"
                           f"QLineEdit:focus {{ color:{current_theme().text}; border-bottom-color:{accent()}; }}")


class SftpClientTab(QWidget):
    said = pyqtSignal(str)
    details_wanted = pyqtSignal()               # Connect without a host: the Connection page has to open

    def __init__(self, connection: ConnectionPage) -> None:
        super().__init__()
        self.connection = connection
        self.queue = TransferQueue(self)
        self._take_settings()
        self.queue.job_finished.connect(self._transfer_finished)
        self.queue.beep_requested.connect(self._play_completion_beep)
        self._connection_values: tuple[str, int, str, str, str] | None = None
        self._pending_connection_error: Exception | None = None
        self._ssh: paramiko.SSHClient | None = None
        self._sftp: paramiko.SFTPClient | None = None
        self._worker: TaskRunner | None = None
        self._workers: set[TaskRunner] = set()
        self._shown_local: str | None = None        # the local folder the list shows
        self._reconnect_to: str | None = None       # after a lost connection: the remote folder to open again
        self._label = ""                            # what it is connected to
        self.connecting = False

        self.connect_button = make_button("Connect", "", self.toggle_connection)
        self.upload_button = make_button("Upload", "To the server", self.upload_selected)
        self.download_button = make_button("Download", "To this PC", self.download_selected)
        self.delete_button = make_button("Delete", "Asks first", self.delete_selected)
        # The field shows the user's folders as %USERPROFILE% and the like, never the user's name (rule 52)
        self.local_path = PathLine(private(os.path.expanduser(current_settings().default_local_folder or "~")))
        self.remote_path = PathLine("/")
        self.local_table, self.remote_table = LocalFileTable(), RemoteFileTable()
        self.side: FileTable = self.local_table     # the list that was used last: what Delete works on
        self.headings = [QLabel("This PC"), QLabel("Server")]
        self.not_connected = QLabel("Not connected")
        self.lists, both = QHBoxLayout(), QWidget()
        both.setLayout(self.lists)
        both.setMinimumHeight(1)
        self.lists.setContentsMargins(0, 0, 0, 0)
        self.columns: list[QVBoxLayout] = []
        self.heads: list[QHBoxLayout] = []
        for heading, path, table in zip(self.headings, (self.local_path, self.remote_path),
                                        (self.local_table, self.remote_table)):
            column, head = QVBoxLayout(), QHBoxLayout()
            head.addWidget(heading)
            if table is self.remote_table:
                head.addWidget(self.not_connected, 1)
            head.addWidget(path, 1)
            column.addLayout(head)
            column.addWidget(table, 1)
            self.lists.addLayout(column, 1)
            self.columns.append(column)
            self.heads.append(head)
            table.used.connect(lambda table=table: self._use(table))
            table.itemSelectionChanged.connect(self.show_buttons)
        lay_out(self, [self.connect_button, self.upload_button, self.download_button, self.delete_button], rest=both)

        self.connection.changed.connect(self.show_buttons)
        self.local_path.typed.connect(self.refresh_local)
        self.remote_path.typed.connect(self.refresh_remote)
        self.local_table.activated.connect(lambda index: self.open_local_directory(index.row()))
        self.remote_table.activated.connect(lambda index: self.open_remote_directory(index.row()))
        self.local_table.customContextMenuRequested.connect(lambda pos: self.open_row_menu(self.local_table, pos))
        self.remote_table.customContextMenuRequested.connect(lambda pos: self.open_row_menu(self.remote_table, pos))
        self.remote_table.files_dropped.connect(self.upload_paths)
        self.refresh_local()
        self.show_buttons()

    def set_scale(self, scale: float) -> None:
        def px(size: int) -> int:
            return round(size * scale)

        style = f"font-size:{px(HEADING_FONT)}px; font-weight:700; color:"
        for heading in self.headings:
            heading.setStyleSheet(f"{style}{current_theme().text};")
        self.not_connected.setStyleSheet(f"{style}{muted(current_theme())};")
        self.local_path.set_scale(scale)
        self.remote_path.set_scale(scale)
        for line in (*self.headings, self.not_connected, self.local_path, self.remote_path):
            line.setFixedHeight(px(40))             # both lists start at the same height
        self.lists.setSpacing(px(design.GAP))
        for column in self.columns:
            column.setSpacing(px(10))
        for head in self.heads:
            head.setSpacing(px(16))

    # ------------------------------------------------------------------ the buttons
    def _use(self, table: FileTable) -> None:
        self.side = table
        self.show_buttons()

    def show_buttons(self) -> None:
        connected = self._sftp is not None
        self.not_connected.setVisible(not connected)
        self.remote_path.setVisible(connected)
        if self.connecting:
            show_button(self.connect_button, "Connecting…", self._label)
        elif connected:
            show_button(self.connect_button, "Disconnect", self._label, accent())
        else:
            show_button(self.connect_button, "Connect", self.connection.label or "Choose a connection first")
        self.connect_button.setEnabled(not self.connecting)
        allow(self.upload_button, NOT_CONNECTED if not connected else
              "" if self.local_table.selected() else "Choose files or folders in the list of this PC.",
              "Copies what you chose to the server's folder")
        allow(self.download_button, NOT_CONNECTED if not connected else
              "" if self.remote_table.selected() else "Choose files or folders in the server's list.",
              "Copies what you chose to the folder of this PC")
        remote = self.side is self.remote_table
        show_button(self.delete_button, "Delete", f"On {'the server' if remote else 'this PC'}, asks first")
        allow(self.delete_button, "" if self.side.selected() else "Choose files or folders in a list.",
              "Asks first, then deletes what you chose for good")

    def refresh(self) -> None:
        self.refresh_local()
        self.refresh_remote()

    def _take_settings(self) -> None:
        settings = current_settings()
        self.queue.filter_invalid_chars = settings.filter_invalid_chars
        self.queue.char_replacement = settings.invalid_char_replacement
        self.queue.queue_autoclear = settings.queue_autoclear
        self.queue.preserve_timestamps = settings.preserve_timestamps

    def settings_changed(self) -> None:
        """The settings dialog saved: the queue takes the new transfer settings, the lists the way they are shown."""
        self._take_settings()
        self.refresh()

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

    def _release_worker(self, worker: TaskRunner) -> None:
        self._workers.discard(worker)

    @property
    def has_running_tasks(self) -> bool:
        return self.queue.is_busy or any(w.isRunning() for w in self._workers)

    def _finish_task(self, done: Callable[[Any], None], result: Any) -> None:
        self._worker = None
        done(result)
        self._restore_connection()

    def _show_task_error(self, message: str) -> None:
        self._worker = None
        if self._ssh is not None and (self.queue.paused or not transport_alive(self._ssh)):
            self._connection_lost()
            return
        if self._reconnect_to is not None:
            # Reconnecting after a lost connection failed: say so plainly, once.
            self._reconnect_to = None
            self.queue.abort_all("Connection lost")
            message = f"The connection to the server was lost and could not be restored.\n\n{message}"
        self.connecting = False
        self.said.emit("")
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
        PlainMessageBox.critical(self, "SFTP operation failed", message)

    def toggle_connection(self) -> None:
        if self._worker is not None:
            return
        if self._ssh is not None:
            applog.action("Disconnect the Files page")
            self._close_connection()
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

        applog.action("Connect the Files page")         # never to which host, or as whom
        self._label = self.connection.label
        self._start_connection(self._connection_values)

    def _start_connection(
        self, values: tuple[str, int, str, str, str]
    ) -> None:

        def open_sftp() -> tuple[paramiko.SSHClient, paramiko.SFTPClient]:
            try:
                client = connect_ssh(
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
            try:
                return client, client.open_sftp()
            except Exception:
                client.close()
                raise

        self.connecting = True
        self.show_buttons()
        self._pending_connection_error = None
        self._run(open_sftp, self._connected)

    def _connected(
        self, result: tuple[paramiko.SSHClient, paramiko.SFTPClient]
    ) -> None:
        self._ssh, self._sftp = result
        self.queue.set_sftp(self._sftp)
        self.connecting = False
        self.said.emit("")
        get_logger().info("SFTP connected")
        self.remote_table.accept_files = True
        self.show_buttons()
        if self._reconnect_to is not None:
            get_logger().info("SFTP reconnected")
            self.remote_path.setText(self._reconnect_to)
            self._reconnect_to = None
        else:
            self.remote_path.setText(self._remote_home())
        self.refresh_remote()

    def _remote_home(self) -> str:
        # Start in the login home: /home/<user> on a Linux host, /C:/Users/<user> on a Windows one.
        assert self._sftp is not None
        try:
            home = self._sftp.normalize(".")
        except OSError:
            return "/"
        if home.startswith("/home/"):
            home = "/var" + home
        return home

    def _restore_connection(self) -> None:
        """Connects again after a transfer that lost the connection. While the page reads something, that ends first."""
        if self.queue.paused and self._ssh is not None and self._worker is None:
            self._connection_lost()

    def _connection_lost(self) -> None:
        """The server dropped the session (it slept, restarted, or the network went away): close what is left and
        connect again with the same details, back in the same remote folder."""
        get_logger().warning("The SFTP connection was lost. The app connects again.")
        folder = self.remote_path.text().strip() or "/"
        if self._connection_values is None:
            self._close_connection()
            return
        # Queued transfers wait for the new connection; the one that was cut off is in Failed ("Connection lost"),
        # not restarted, as a partly written file must not be taken for a whole one.
        self.queue.pause()
        for closable in (self._sftp, self._ssh):
            try:
                if closable is not None:
                    closable.close()
            except Exception:                   # silent: the connection is gone already
                pass
        self._sftp = None
        self._ssh = None
        self.remote_table.accept_files = False
        self._reconnect_to = folder
        self.said.emit("The connection was lost. The app connects again.")
        self._start_connection(self._connection_values)

    def _close_connection(self) -> None:
        self.queue.abort_all()
        if self._sftp is not None:
            self._sftp.close()
        if self._ssh is not None:
            self._ssh.close()
        self._sftp = None
        self._ssh = None
        self.remote_table.accept_files = False
        self.remote_table.clear_entries()
        self.show_buttons()

    def refresh_local(self, folder: str = "") -> None:
        """Reads the folder of the line above the list, or *folder*."""
        path = folder or local_folder(self.local_path.text())
        try:
            found = list(os.scandir(path))
        except OSError as error:
            # A folder that is gone (an unplugged drive, a typo) is the user's to fix, not an app error.
            get_logger().warning("Cannot read local folder %s: %s", path, error)
            fallback = self._shown_local or os.path.expanduser("~")
            self.local_path.setText(private(fallback))
            if self._shown_local is None:
                # At start-up (the default folder is gone): show the home folder instead.
                if not folder and os.path.isdir(fallback) and fallback != path:
                    self.refresh_local(fallback)
                return
            PlainMessageBox.critical(self, "Cannot read local folder", private(str(error)))
            return

        self._shown_local = path
        self.local_path.setText(private(path))
        parent = os.path.dirname(path)
        entries = [Entry(UP, parent, True)] if parent != path else []
        hidden = current_settings().view_hidden_files
        for item in found:
            if not hidden and item.name.startswith("."):
                continue
            try:
                info, is_dir = item.stat(follow_symlinks=True), item.is_dir(follow_symlinks=True)
                entries.append(Entry(item.name, item.path, is_dir, None if is_dir else info.st_size, info.st_mtime))
            except OSError:
                entries.append(Entry(item.name, item.path, False))
        self.local_table.show_entries(path, entries)

    def refresh_remote(self) -> None:
        if self._sftp is None:
            return
        if self._worker is None and self._ssh is not None and not transport_alive(self._ssh):
            self._connection_lost()
            return
        path = self.remote_path.text().strip() or "/"

        def list_remote() -> tuple[str, list[paramiko.SFTPAttributes]]:
            assert self._sftp is not None
            return path, self._sftp.listdir_attr(path)

        self._run(list_remote, self._show_remote_entries)

    def _show_remote_entries(
        self, result: tuple[str, list[paramiko.SFTPAttributes]]
    ) -> None:
        path, found = result
        path = posixpath.normpath(path)
        self.remote_path.setText(path)
        parent = posixpath.dirname(path)
        entries = [Entry(UP, parent, True)] if parent != path else []
        hidden = current_settings().view_hidden_files
        for item in found:
            if hidden or not item.filename.startswith("."):
                is_dir = stat.S_ISDIR(item.st_mode or 0)
                entries.append(Entry(item.filename, posixpath.join(path, item.filename), is_dir,
                                     None if is_dir else item.st_size, item.st_mtime))
        self.said.emit("")
        self.remote_table.show_entries(path, entries)

    def open_local_directory(self, row: int) -> None:
        """Enter, A or a double click on a row: a folder opens, a file goes on to its button."""
        entry = self.local_table.entry(row)
        if entry is None:
            return
        if entry.is_dir:
            self.local_path.setText(private(entry.path))
            self.refresh_local()
        elif self.upload_button.isEnabled():
            self.upload_button.setFocus()

    def open_remote_directory(self, row: int) -> None:
        entry = self.remote_table.entry(row)
        if entry is None or self._sftp is None:
            return
        if entry.is_dir:
            self.remote_path.setText(entry.path)
            self.refresh_remote()
        elif self.download_button.isEnabled():
            self.download_button.setFocus()

    def upload_selected(self) -> None:
        self.upload_paths([entry.path for entry in self.local_table.selected()])

    def upload_paths(self, paths: list[str]) -> None:
        """Queue local files and folders for the remote folder that is open (the Upload button, or a drop)."""
        if self._sftp is None:
            return
        sftp = self._sftp
        batch = []
        for source in paths:
            destination = posixpath.join(self.remote_path.text(), os.path.basename(source))
            job = TransferJob("upload", source, destination, os.path.isdir(source))
            if not job.is_dir and os.path.exists(source):
                job.size = os.path.getsize(source)
            batch.append((job, lambda destination=destination: remote_exists(sftp, destination)))
        self._submit_all(batch)

    def download_selected(self) -> None:
        if self._sftp is None:
            return
        local = local_folder(self.local_path.text())
        batch = []
        for entry in self.remote_table.selected():
            destination = os.path.join(local, posixpath.basename(entry.path))
            job = TransferJob("download", entry.path, destination, entry.is_dir, size=entry.size or 0)
            batch.append((job, lambda destination=destination: os.path.exists(destination)))
        self._submit_all(batch)

    def open_row_menu(self, table: FileTable, pos: QPoint) -> popups.Menu | None:
        """The right-click menu of a row."""
        entry = table.entry(table.rowAt(pos.y()))
        if entry is None or entry.name == UP:
            return None
        if entry not in table.selected():
            table.selectRow(table.rowAt(pos.y()))
        self._use(table)
        remote = table is self.remote_table
        menu = popups.Menu(self, symbols=False)
        copy = menu.add(None, "Download", self.download_selected) if remote else menu.add(None, "Upload",
                                                                                          self.upload_selected)
        copy.setEnabled(self._sftp is not None)
        menu.add(None, "Delete…", self.delete_selected)
        menu.popup(table.viewport().mapToGlobal(pos))
        return menu

    def _confirm_delete(self, selected: list[Entry], where: str) -> bool:
        what = "this" if len(selected) == 1 else f"{len(selected)} files and folders"
        names = [private(entry.path) for entry in selected[:NAMES_SHOWN]]
        if len(selected) > NAMES_SHOWN:
            names.append(f"and {len(selected) - NAMES_SHOWN} more")
        inside = " A folder goes with everything in it." if any(entry.is_dir for entry in selected) else ""
        return popups.confirm(self, f"Delete {what} from {where}?",
                              escape("\n".join(names)).replace("\n", "<br>")
                              + f"<br><br>It is gone for good.{inside}", "Delete")

    def delete_selected(self) -> None:
        if self.side is self.remote_table:
            self.delete_remote_selected()
        else:
            self.delete_local_selected()

    def delete_local_selected(self) -> None:
        selected = self.local_table.selected()
        if not selected or not self._confirm_delete(selected, "this PC"):
            return
        applog.action(f"Delete on this PC: {len(selected)}")
        for entry in selected:
            try:
                delete_local(entry.path)
            except OSError as error:
                get_logger().error("Could not delete %s: %s", entry.path, error)
                PlainMessageBox.critical(self, "Could not delete", private(str(error)))
        self.refresh_local()

    def delete_remote_selected(self) -> None:
        selected = self.remote_table.selected()
        if not selected or self._sftp is None or not self._confirm_delete(selected, "the server"):
            return
        sftp = self._sftp
        paths = [entry.path for entry in selected]
        applog.action(f"Delete on the server: {len(selected)}")
        self.said.emit(f"Deleting {selected[0].name}…" if len(selected) == 1 else f"Deleting {len(selected)} items…")

        def delete_all() -> None:
            for path in paths:
                delete_remote(sftp, path)

        def deleted(_result: None) -> None:
            applog.result(f"Deleted on the server: {len(paths)}")
            self.refresh_remote()

        self._run(delete_all, deleted)

    def _submit_all(self, batch: list[tuple[TransferJob, Callable[[], bool]]]) -> None:
        """Queue the jobs; when the question about an existing target is answered for the rest, it is asked once."""
        settings = current_settings()
        for_the_rest: str | None = None
        queued = 0
        for index, (job, exists) in enumerate(batch):
            job.limit_kbps = settings.speed_limit_kbps
            if exists():
                mode = for_the_rest or settings.overwrite_mode
                if mode == "ask":
                    answer = self._ask_existing(job, more=index + 1 < len(batch))
                    if answer is None:
                        return
                    mode, same_for_rest = answer
                    if same_for_rest:
                        for_the_rest = mode
                if mode == "skip":
                    if not job.is_dir:
                        continue
                    job.skip_existing = True
            queued += 1
            self.queue.enqueue(job)
        if batch:
            applog.action(f"{'Upload' if batch[0][0].direction == 'upload' else 'Download'}: {queued} of {len(batch)} queued")

    def _ask_existing(self, job: TransferJob, more: bool) -> tuple[str, bool] | None:
        """Overwrite or skip an existing target: the choice and whether it holds for the rest, or None to cancel."""
        dialog = QDialog(self)
        dialog.setWindowTitle("It is there already")
        layout = QVBoxLayout(dialog)
        layout.addWidget(plain_label(f"{private(job.destination)}\n\n" + (
            "Overwrite puts the files into that folder. They replace files with the same name." if job.is_dir else
            "Overwrite puts the new file in its place.")))
        same = QCheckBox("Do the same for the others that are there already")
        if more:
            layout.addWidget(same)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        answer: list[str] = []
        for word, mode in (("Overwrite", "overwrite"), ("Skip", "skip")):
            button = buttons.addButton(word, QDialogButtonBox.ButtonRole.ActionRole)
            button.setAutoDefault(False)
            button.clicked.connect(lambda _checked=False, mode=mode: (answer.append(mode), dialog.accept()))
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setFocus()
        popups.ask(dialog)
        return (answer[0], same.isChecked()) if answer else None

    def _transfer_finished(self, job: TransferJob) -> None:
        if job.direction == "download":
            self.refresh_local()
        elif not self.queue.paused:
            self.refresh_remote()
        self._restore_connection()

    def _play_completion_beep(self) -> None:
        if not self.queue.jobs_in(QUEUED):              # it comes after each transfer
            failed = len(self.queue.jobs_in(FAILED))
            applog.result("The transfers are done." + (f" Failed: {failed}" if failed else ""))
        if current_settings().sound_on_transfer_complete:
            play_beep()
