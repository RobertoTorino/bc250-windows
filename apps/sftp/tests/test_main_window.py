# SPDX-License-Identifier: GPL-3.0-or-later

import logging
import time
from pathlib import Path
from unittest.mock import Mock, call, patch

import paramiko
import pytest
from PyQt6 import sip
from PyQt6.QtCore import QItemSelectionModel, QPoint, Qt
from PyQt6.QtWidgets import QDialog, QMessageBox, QWidget

from bc250_core import presses
from bc250_core.full import popups
from bc250_core.platform import private

from sftp_tools import client_tab, common, connection_page, file_table, main_window, server_tab, settings, transfer_page
from sftp_tools.connection import UnknownHostKeyError, server_status_after_action
from sftp_tools.connection_page import ConnectionPage
from sftp_tools.file_table import Entry
from sftp_tools.main_window import CONNECTION, FILES, SERVER, TRANSFERS, MainWindow
from sftp_tools.profiles import ConnectionProfile
from sftp_tools.server_tab import ServerManagerTab
from sftp_tools.transfer_queue import DONE, FAILED, RUNNING, TransferJob, TransferQueue

LIVING_ROOM = ConnectionProfile("Living room PC", "192.168.1.20", 22, "user", "~/.ssh/id_ed25519")


@pytest.fixture(autouse=True)
def no_dialog_waits(monkeypatch):
    """A question nobody answers would stop the tests: it fails them instead."""
    def ask(dialog):
        raise AssertionError(f"a dialog opened: {dialog.windowTitle()}")
    monkeypatch.setattr(popups, "ask", ask)


def details(**values) -> ConnectionPage:
    page = ConnectionPage(common.default_profile_store())
    page.set_details(**values)
    return page


def files_page(**values) -> client_tab.SftpClientTab:
    return client_tab.SftpClientTab(details(**values))


def server_page(**values) -> ServerManagerTab:
    return ServerManagerTab(details(**values))


def local_page(folder, names=("a.txt", "b.txt", "c.txt")) -> client_tab.SftpClientTab:
    for name in names:
        (folder / name).write_text(name)
    tab = files_page()
    tab.local_path.setText(str(folder))
    tab.refresh_local()
    return tab


def choose(table, *names) -> None:
    flags = QItemSelectionModel.SelectionFlag
    table.clearSelection()
    for row, entry in enumerate(table.entries):
        if entry.name in names:
            table.selectionModel().select(table.model().index(row, 0), flags.Select | flags.Rows)


# ---------------------------------------------------------------------------------------------------- the window
def test_the_window_has_four_pages_in_the_suites_template(qapp) -> None:
    window = MainWindow()
    assert window.windowTitle() == "Win SFTP Manager"
    assert [page.name for page in window.pages] == ["Files", "Transfers", "Connection", "Server"]
    assert all(page.hint and len(page.hint) < 100 for page in window.pages)
    for size in ((1920, 1080), (1280, 720), (1280, 800)):
        window.resize(*size)
        window.show()
        for number in range(4):
            window.open_page(number)
            qapp.processEvents()
            assert window.stack.currentWidget().minimumSizeHint().width() <= window.stack.width(), (size, number)
    assert window.sftp_tab.local_table.geometry().top() == window.sftp_tab.remote_table.geometry().top()
    window.close()


def test_connect_without_a_host_opens_the_connection_page(qapp) -> None:
    common.default_profile_store().save(LIVING_ROOM)
    window = MainWindow()
    window.show()
    for page, number in ((window.sftp_tab, FILES), (window.server_tab, SERVER)):
        window.open_page(number)
        assert page.connect_button.caption == "Choose a connection first"
        page.connect_button.click()
        assert window.page == CONNECTION and "choose a profile" in window.said
    window.connection_page.use(0)
    assert window.sftp_tab.connect_button.caption == window.server_tab.connect_button.caption == "Living room PC"
    window.close()


def test_the_settings_are_in_the_menu_and_reach_the_queue_and_the_lists(qapp, tmp_path, monkeypatch) -> None:
    window = MainWindow()
    tab = window.sftp_tab
    refreshed: list[str] = []
    monkeypatch.setattr(tab, "refresh_local", lambda: refreshed.append("local"))
    monkeypatch.setattr(tab, "refresh_remote", lambda: refreshed.append("remote"))
    settings.load_settings(tmp_path / "config")

    def save(dialog) -> int:
        settings.apply_settings(settings.AppSettings(preserve_timestamps=False, queue_autoclear=False,
                                                     invalid_char_replacement="-"))
        return 1
    monkeypatch.setattr(popups, "ask", save)
    menu = popups.Menu(window)
    window.fill_menu(menu)
    menu.actions()[0].trigger()
    assert (tab.queue.preserve_timestamps, tab.queue.queue_autoclear, tab.queue.char_replacement) == (False, False, "-")
    assert refreshed == ["local", "remote"]
    window.close()


def test_the_settings_fit_on_the_smallest_screen_of_the_suite(qapp) -> None:
    from sftp_tools.settings_dialog import SettingsDialog
    window = MainWindow()
    for size in ((1920, 1080), (1280, 720)):
        window.resize(*size)
        window.show()
        qapp.processEvents()
        dialog = SettingsDialog(window)
        popups.dress(dialog)
        assert dialog.width() <= size[0] and dialog.height() <= size[1], (size, dialog.size())
        dialog.close()
    window.close()


def test_closing_asks_while_a_transfer_waits(qapp) -> None:
    asked = []
    window = MainWindow(confirm=lambda *words: asked.append(words) or len(asked) > 1)
    window.show()
    window.close()
    assert asked == [] and not window.isVisible()
    window = MainWindow(confirm=lambda *words: asked.append(words) or len(asked) > 1)
    window.show()
    window.sftp_tab.queue.jobs.append(TransferJob("upload", "a", "/a", False))
    window.close()
    assert len(asked) == 1 and window.isVisible()
    window.close()
    assert len(asked) == 2 and not window.isVisible()


def test_the_log_symbol_lights_after_an_error_and_goes_with_its_window(qapp, tmp_path, monkeypatch) -> None:
    from sftp_tools.app_logging import get_logger

    opened = []
    monkeypatch.setattr(main_window, "open_path", lambda path: opened.append(path) or True)
    handlers = len(get_logger().handlers)
    window = MainWindow(tmp_path / "app.log")
    assert len(get_logger().handlers) == handlers + 1
    assert not any(symbol.lit for symbol in window.log_symbols)
    get_logger().error("boom")
    assert all(symbol.lit for symbol in window.log_symbols) and len(window.log_symbols) == 4
    window.log_symbols[0].click()
    assert opened == [] and window.said == "The log is still empty."
    (tmp_path / "app.log").write_text("boom")
    window.log_symbols[0].click()
    assert opened == [tmp_path / "app.log"] and not any(symbol.lit for symbol in window.log_symbols)
    window.close()
    sip.delete(window)
    assert len(get_logger().handlers) == handlers
    get_logger().error("after the window is gone")


def test_a_window_deleted_without_its_destroyed_signal_leaves_no_handler_behind(qapp) -> None:
    """Python's garbage collector can delete a window before its destroyed signal reaches the logger: the next error
    then neither signals the deleted watch nor keeps the other handlers from the line."""
    from sftp_tools.app_logging import get_logger

    lines: list[str] = []

    class Kept(logging.Handler):
        def emit(self, record) -> None:
            lines.append(record.getMessage())
    handlers = len(get_logger().handlers)
    window = MainWindow()
    window.errors.destroyed.disconnect()            # as when the collector deleted it first
    kept = Kept()
    get_logger().addHandler(kept)
    sip.delete(window)
    get_logger().error("after the window is gone")
    assert lines == ["after the window is gone"]
    assert len(get_logger().handlers) == handlers + 1
    get_logger().removeHandler(kept)


# ------------------------------------------------------------------------------------------------ the Connection page
def test_a_profile_fills_in_the_details_and_another_detail_leaves_it(qapp) -> None:
    common.default_profile_store().save(LIVING_ROOM)
    page = details(password="secret")
    page.table.activated.emit(page.table.model().index(0, 0))
    assert page.values() == ("192.168.1.20", 22, "user", "", "~/.ssh/id_ed25519") and page.label == "Living room PC"
    assert (page.host_button.text(), page.password_button.text(), page.key_button.text()) == (
        "192.168.1.20", "Not set", "id_ed25519")
    page.set_details(password="secret")
    assert page.label == "Living room PC" and page.password_button.text() == "Set"
    page.set_details(host="192.168.1.21")
    assert page.label == "192.168.1.21"


def test_each_detail_is_typed_in_a_dialog_of_its_own(qapp, monkeypatch) -> None:
    typed = iter((" host ", "2222", "user", "Abcdef1!", "~/.ssh/key"))
    titles = []

    def answer(dialog) -> int:
        titles.append(dialog.windowTitle())
        dialog.line.setText(next(typed))
        return QDialog.DialogCode.Accepted
    page = ConnectionPage(common.default_profile_store(), ask=answer)
    assert not page.save_button.isEnabled()
    for button in (page.host_button, page.port_button, page.user_button, page.password_button):
        button.click()
    page.type_key()
    assert titles == ["Host", "Port", "User", "Password", "Private key"]
    assert page.values() == ("host", 2222, "user", "Abcdef1!", "~/.ssh/key") and page.save_button.isEnabled()
    page.ask = lambda _dialog: QDialog.DialogCode.Rejected
    page.host_button.click()
    assert page.host == "host"


def test_a_profile_is_saved_without_the_password_and_deleted_after_a_question(qapp, monkeypatch) -> None:
    store = common.default_profile_store()
    page = ConnectionPage(store, ask=lambda _dialog: QDialog.DialogCode.Accepted)
    page.set_details(host="host", username="user", password="secret-one")
    page.save_button.click()                                # the dialog's own proposal: the host
    assert store.list_profiles() == [ConnectionProfile("host", "host", 22, "user", "")]
    assert "secret-one" not in store.path.read_text() and page.table.item(0, 0).text() == "host"
    answers = iter((False, True))
    monkeypatch.setattr(popups, "confirm", lambda *_words: next(answers))
    page.delete_button.click()
    assert len(store.list_profiles()) == 1
    page.delete_button.click()
    assert store.list_profiles() == [] and not page.delete_button.isEnabled()


def test_the_server_managers_old_profiles_join_the_list_once(qapp) -> None:
    store, old = common.default_profile_store(), common.default_profile_store(common.SERVER_PROFILES_FILE)
    other = ConnectionProfile("Living room PC", "192.168.1.99", 22, "root", "")
    store.save(LIVING_ROOM)
    old.save(other)
    old.save(ConnectionProfile("Media server", "192.168.1.31", 22, "media", ""))
    page = ConnectionPage(store, old)
    assert [(profile.name, profile.host) for profile in page.profiles] == [
        ("Living room PC", "192.168.1.20"), ("Living room PC (server)", "192.168.1.99"),
        ("Media server", "192.168.1.31")]
    assert not old.path.exists() and old.path.with_name("server-profiles.json.bak").exists()
    assert len(ConnectionPage(store, old).profiles) == 3


def test_an_unreadable_list_of_profiles_is_an_empty_list_and_a_line_in_the_log(qapp, monkeypatch) -> None:
    store = common.default_profile_store()
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text("{")
    logged = Mock()
    monkeypatch.setattr(connection_page, "get_logger", lambda: logged)
    assert ConnectionPage(store).profiles == [] and logged.error.called


def test_the_window_says_that_the_profiles_could_not_be_read(qapp) -> None:
    store = common.default_profile_store()
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text("{")
    window = MainWindow()
    window.open_page(CONNECTION)
    assert window.said == connection_page.UNREADABLE
    window.open_page(SERVER)
    assert window.said == ""
    window.ask_details()
    assert window.page == CONNECTION and window.said == connection_page.UNREADABLE
    store.path.unlink()
    window.connection_page.read_profiles()
    window.open_page(CONNECTION)
    assert window.said == ""
    window.close()


def test_the_password_dialog_says_what_is_missing(qapp) -> None:
    page = details()
    dialog = connection_page.LineDialog("Password", "", page.password_note, page, secret=True)
    assert dialog.note.text().startswith("A good password has 8 characters")
    dialog.line.setText("abc")
    assert dialog.note.text().startswith("Missing: 8 characters, 1 uppercase letter, 1 number, 1 special character.")
    dialog.line.setText("Abcdefg1!")
    assert dialog.note.text().startswith("The password meets the rules.")
    page.set_details(key_filename="~/.ssh/id_ed25519")
    assert page.password_note("abc").startswith("The passphrase of the private key.")
    assert page.password_button.caption == "Password of the key"


@pytest.mark.parametrize("make_page", [files_page, server_page])
def test_unsafe_password_is_advice_and_does_not_block_connection(qapp, monkeypatch, make_page) -> None:
    tab = make_page(host="host", password="weak")
    shown = []
    started = []
    monkeypatch.setattr(common.PlainMessageBox, "information", lambda parent, title, text: shown.append((title, text)))
    monkeypatch.setattr(tab, "_start_connection", started.append)

    tab.toggle_connection()

    assert shown == [("Password advice", client_tab.PASSWORD_ADVICE)]
    assert started == [("host", 22, "", "weak", "")]


@pytest.mark.parametrize(
    ("answer", "trusted"),
    [
        (QMessageBox.StandardButton.Yes, True),
        (QMessageBox.StandardButton.No, False),
    ],
)
def test_unknown_host_prompt_only_saves_after_yes(
    answer: QMessageBox.StandardButton,
    trusted: bool,
    monkeypatch,
    tmp_path,
) -> None:
    error = UnknownHostKeyError(
        "server.example",
        22,
        paramiko.RSAKey.generate(1024),
    )
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(common.PlainMessageBox, "question", lambda *args: answer)
    saved: list[UnknownHostKeyError] = []
    monkeypatch.setattr(
        common,
        "save_trusted_host_key",
        lambda host: saved.append(host) or tmp_path / ".ssh" / "known_hosts",
    )
    said: list[str] = []
    monkeypatch.setattr(common.PlainMessageBox, "information", lambda parent, title, text, *rest: said.append(text))
    monkeypatch.setattr(common.PlainMessageBox, "critical", lambda *args: None)

    assert common.trust_unknown_host(QWidget(), error) is trusted
    assert saved == ([error] if trusted else [])
    if trusted:                                     # the user's folder as Windows writes it for anyone (rule 52)
        assert said == ["The host key is now in %USERPROFILE%\\.ssh\\known_hosts. The app connects again."]


def test_a_message_shows_a_servers_text_as_it_is(qapp, monkeypatch) -> None:
    from PyQt6.QtWidgets import QDialogButtonBox, QLabel
    seen = []

    def ask(dialog) -> int:
        label = dialog.findChild(QLabel)
        seen.append((dialog.windowTitle(), label.text(), label.textFormat()))
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Yes).click()
        return 1
    monkeypatch.setattr(popups, "ask", ask)
    assert common.PlainMessageBox.question(None, "Trust?", "<b>host</b>") == QMessageBox.StandardButton.Yes
    assert seen == [("Trust?", "<b>host</b>", Qt.TextFormat.PlainText)]
    monkeypatch.setattr(popups, "ask", lambda _dialog: 0)       # Escape
    assert common.PlainMessageBox.question(None, "Trust?", "host") != QMessageBox.StandardButton.Yes


# ------------------------------------------------------------------------------------------------ the Server page
@pytest.mark.parametrize(("state", "active", "word", "shown"), [
    ("active", True, "Stop", "Runs"), ("inactive", False, "Start", "Stopped"), ("failed", False, "Start", "Stopped")])
def test_server_status_updates_its_box_and_button(qapp, state, active, word, shown) -> None:
    tab = server_page()
    tab._ssh = Mock()
    tab._show_status(state)
    assert tab._sshd_active is active and tab.host_box.value == shown
    assert tab.toggle_service_button.text() == word and tab.toggle_service_button.isEnabled()
    actions: list[str] = []
    tab.perform_action = actions.append
    tab.toggle_service()
    assert actions == ["stop" if active else "start"]


@pytest.mark.parametrize(("state", "action"), [("active", "stop"), ("inactive", "start"), ("failed", "start")])
def test_the_service_button_does_what_the_state_asks_for(qapp, monkeypatch, state, action) -> None:
    tab = server_page()
    tab._ssh = Mock()
    actions: list[str] = []
    monkeypatch.setattr(tab, "perform_action", actions.append)
    tab._show_status(state)
    tab.toggle_service()
    assert actions == [action]


def test_unknown_server_status_disables_start_stop_button(qapp) -> None:
    tab = server_page()
    tab._ssh = Mock()
    tab._show_status("activating")
    assert tab._sshd_active is None and not tab.toggle_service_button.isEnabled()
    assert tab.host_box.value == "Unknown" and "activating" in tab.host_box.toolTip()


def test_save_waits_until_the_hosts_settings_are_loaded(qapp, monkeypatch) -> None:
    """An empty editor never goes over the host's settings."""
    tab = server_page()
    tab._ssh = Mock()
    tab.show_buttons()
    assert tab.load_config_button.isEnabled() and not tab.save_config_button.isEnabled()
    monkeypatch.setattr(tab, "_run", lambda operation, done: done(operation()))
    monkeypatch.setattr(server_tab, "read_sshd_config", lambda _client: "Port 22\n")
    tab.load_config()
    tab.show_buttons()
    assert tab.save_config_button.isEnabled() and not tab.config_editor.isReadOnly()
    saved = []
    monkeypatch.setattr(server_tab, "write_sshd_config", lambda _client, text: saved.append(text))
    monkeypatch.setattr(server_tab.PlainMessageBox, "question", lambda *_words: QMessageBox.StandardButton.No)
    tab.config_editor.setPlainText("Port 2222\n")
    tab.save_config()
    assert saved == []
    monkeypatch.setattr(server_tab.PlainMessageBox, "question", lambda *_words: QMessageBox.StandardButton.Yes)
    actions = []
    monkeypatch.setattr(tab, "perform_action", actions.append)
    tab.save_config()
    assert saved == ["Port 2222\n"] and actions == ["restart"]
    tab.toggle_connection()
    assert tab.config_editor.toPlainText() == "" and not tab.save_config_button.isEnabled()
    assert tab.host_box.value == server_tab.NONE


@pytest.mark.parametrize("action", ["status", "start", "stop"])
def test_server_status_after_action_runs_action_then_checks_state(action: str) -> None:
    client = Mock()
    responses = ["active"] if action == "status" else [None, "active"]
    with patch("sftp_tools.connection.run_server_action", side_effect=responses) as command:
        assert server_status_after_action(client, action) == "active"

    expected = [call(client, "status")]
    if action != "status":
        expected.insert(0, call(client, action))
    assert command.call_args_list == expected


def test_worker_is_kept_alive_until_its_thread_finishes(qapp, monkeypatch) -> None:
    results: list[str] = []

    class DelayedFinishTask(client_tab.TaskRunner):
        def run(self) -> None:
            try:
                self.succeeded.emit(self.operation())
                time.sleep(0.1)
            except Exception as error:
                self.failed.emit(str(error))

    monkeypatch.setattr(client_tab, "TaskRunner", DelayedFinishTask)
    tab = files_page()

    def launch_follow_up(result: str) -> None:
        results.append(result)
        if result == "connected":
            tab._run(lambda: "listed", results.append)

    tab._run(lambda: "connected", launch_follow_up)
    deadline = time.monotonic() + 3
    while (tab._workers or results != ["connected", "listed"]) and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.005)

    assert results == ["connected", "listed"]
    assert not tab._workers
    assert not tab.has_running_tasks


# ------------------------------------------------------------------------------------------------ the Files page
def test_the_local_list_has_folders_first_and_sorts_by_a_column(qapp, tmp_path) -> None:
    (tmp_path / "B.txt").write_text("12345")
    (tmp_path / "z-folder").mkdir()
    (tmp_path / "a.txt").write_text("1234567")
    (tmp_path / ".hidden").write_text("")
    tab = local_page(tmp_path, names=())
    table = tab.local_table

    def names() -> list[str]:
        return [table.item(row, 0).text() for row in range(table.rowCount())]
    assert names() == ["..", "z-folder", "a.txt", "B.txt"]
    assert [table.item(row, 1).text() for row in range(4)] == ["Folder", "Folder", "File", "File"]
    table.sort_by(2)
    assert names() == ["..", "z-folder", "B.txt", "a.txt"]
    table.sort_by(2)
    assert names() == ["..", "z-folder", "a.txt", "B.txt"]


def test_what_was_chosen_stays_chosen_when_the_same_folder_is_read_again(qapp, tmp_path) -> None:
    tab = local_page(tmp_path)
    choose(tab.local_table, "b.txt")
    (tmp_path / "0.txt").write_text("")
    tab.refresh_local()
    assert [entry.name for entry in tab.local_table.selected()] == ["b.txt"]
    (tmp_path / "sub").mkdir()
    tab.refresh_local()
    tab.open_local_directory(next(row for row, entry in enumerate(tab.local_table.entries) if entry.name == "sub"))
    assert tab._shown_local == str(tmp_path / "sub") and tab.local_table.selected() == []


def test_the_buttons_follow_the_connection_and_what_is_chosen(qapp, tmp_path) -> None:
    tab = local_page(tmp_path)
    buttons = tab.upload_button, tab.download_button, tab.delete_button
    assert [button.isEnabled() for button in buttons] == [False, False, False]
    choose(tab.local_table, "a.txt")
    assert [button.isEnabled() for button in buttons] == [False, False, True]
    assert tab.upload_button.toolTip() == client_tab.NOT_CONNECTED
    tab._ssh, tab._sftp, tab._label = Mock(), Mock(), "Living room PC"
    tab.remote_table.show_entries("/r", [Entry("x", "/r/x", False, 1, 0)])
    assert [button.isEnabled() for button in buttons] == [True, False, True]
    assert (tab.connect_button.text(), tab.connect_button.caption) == ("Disconnect", "Living room PC")
    tab.remote_table.used.emit()
    assert tab.delete_button.caption == "On the server, asks first" and not tab.delete_button.isEnabled()
    choose(tab.remote_table, "x")
    assert [button.isEnabled() for button in buttons] == [True, True, True]
    tab.connect_button.click()
    assert tab.connect_button.text() == "Connect" and tab.remote_table.entries == []
    assert not tab.upload_button.isEnabled()


def test_a_right_click_has_the_large_menu_of_the_new_design(qapp, tmp_path) -> None:
    tab = local_page(tmp_path)
    tab.resize(1600, 700)
    tab.show()
    table = tab.local_table
    menu = tab.open_row_menu(table, QPoint(20, table.rowViewportPosition(1) + 5))
    assert isinstance(menu, popups.Menu) and [action.text() for action in menu.actions()] == ["Upload", "Delete…"]
    assert not menu.actions()[0].isEnabled() and [entry.name for entry in table.selected()] == ["a.txt"]
    menu.close()
    assert tab.open_row_menu(table, QPoint(20, table.rowViewportPosition(0) + 5)) is None       # the parent folder


def test_delete_asks_first_and_names_what_goes(qapp, tmp_path, monkeypatch) -> None:
    tab = local_page(tmp_path)
    choose(tab.local_table, "..", "a.txt", "c.txt")
    asked = []
    answers = iter((False, True))
    monkeypatch.setattr(popups, "confirm", lambda _window, *words: asked.append(words) or next(answers))
    tab.delete_button.click()
    assert (tmp_path / "a.txt").exists()
    tab.delete_button.click()
    assert sorted(path.name for path in tmp_path.glob("*.txt")) == ["b.txt"]
    assert asked[0][0] == "Delete 2 files and folders from this PC?" and "a.txt" in asked[0][1]
    assert "gone for good" in asked[0][1]


def test_upload_queues_every_selected_row_but_the_parent(qapp, tmp_path, monkeypatch) -> None:
    tab = local_page(tmp_path)
    tab._sftp = Mock()
    tab.remote_path.setText("/var/home/user")
    monkeypatch.setattr(client_tab, "remote_exists", lambda _sftp, _path: False)
    enqueued = []
    monkeypatch.setattr(tab.queue, "enqueue", enqueued.append)
    choose(tab.local_table, "..", "a.txt", "c.txt")

    tab.upload_selected()

    assert [(job.source, job.destination, job.size) for job in enqueued] == [
        (str(tmp_path / "a.txt"), "/var/home/user/a.txt", 5),
        (str(tmp_path / "c.txt"), "/var/home/user/c.txt", 5),
    ]


def test_download_goes_to_the_folder_of_this_pc(qapp, tmp_path, monkeypatch) -> None:
    tab = local_page(tmp_path)
    tab._sftp = Mock()
    enqueued = []
    monkeypatch.setattr(tab.queue, "enqueue", enqueued.append)
    tab.remote_table.show_entries("/r", [Entry("..", "/", True), Entry("x.zip", "/r/x.zip", False, 70, 0),
                                         Entry("dir", "/r/dir", True)])
    tab.remote_table.selectAll()
    tab.download_selected()
    assert [(job.source, job.destination, job.is_dir, job.size) for job in enqueued] == [
        ("/r/dir", str(tmp_path / "dir"), True, 0), ("/r/x.zip", str(tmp_path / "x.zip"), False, 70)]


def test_local_rows_drag_as_file_urls(qapp, tmp_path) -> None:
    table = local_page(tmp_path).local_table
    items = [table.item(row, column) for row in (0, 2) for column in range(4)]
    assert [Path(url.toLocalFile()) for url in table.mimeData(items).urls()] == [tmp_path / "b.txt"]


def test_files_dropped_on_the_remote_list_are_copied_while_connected(qapp, tmp_path) -> None:
    from PyQt6.QtCore import QMimeData, QPointF, QUrl, Qt
    from PyQt6.QtGui import QDropEvent
    table = file_table.RemoteFileTable()
    dropped = []
    table.files_dropped.connect(dropped.append)
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(tmp_path / "a.txt")), QUrl("https://example.org/b.txt")])

    def drop() -> QDropEvent:
        event = QDropEvent(QPointF(5, 5), Qt.DropAction.CopyAction | Qt.DropAction.MoveAction, data,
                           Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        table.dropEvent(event)
        return event

    assert not drop().isAccepted()
    table.accept_files = True
    event = drop()
    assert event.isAccepted() and event.dropAction() == Qt.DropAction.CopyAction
    assert dropped == [[str(tmp_path / "a.txt")]]


def test_existing_targets_ask_once_when_the_answer_holds_for_the_rest(qapp, monkeypatch) -> None:
    tab = files_page()
    enqueued = []
    monkeypatch.setattr(tab.queue, "enqueue", enqueued.append)
    asked = []

    def ask(job, more):
        asked.append((job.source, more))
        return "skip", True

    monkeypatch.setattr(tab, "_ask_existing", ask)
    batch = [(client_tab.TransferJob("upload", name, "/r/" + name, is_dir), lambda: True)
             for name, is_dir in (("a", False), ("b", True), ("c", False))]

    tab._submit_all(batch)

    assert asked == [("a", True)]
    assert [(job.source, job.skip_existing) for job in enqueued] == [("b", True)]


@pytest.mark.parametrize(("word", "answer"), [("Overwrite", "overwrite"), ("Skip", "skip"), ("Cancel", None)])
def test_an_existing_target_is_overwritten_or_skipped_as_the_dialog_says(qapp, monkeypatch, word, answer) -> None:
    from PyQt6.QtWidgets import QCheckBox, QPushButton
    tab = files_page()

    def ask(dialog) -> int:
        for box in dialog.findChildren(QCheckBox):
            box.setChecked(True)
        next(button for button in dialog.findChildren(QPushButton) if button.text().replace("&", "") == word).click()
        return 1
    monkeypatch.setattr(popups, "ask", ask)
    job = TransferJob("upload", "a", "/r/a", False)
    assert tab._ask_existing(job, more=True) == ((answer, True) if answer else None)
    assert tab._ask_existing(job, more=False) == ((answer, False) if answer else None)


def test_a_lost_connection_reconnects_to_the_same_folder_and_keeps_the_queue(qapp, monkeypatch) -> None:
    from sftp_tools.transfer_queue import TransferJob
    tab = files_page()
    dead_ssh = Mock()
    dead_ssh.get_transport.return_value.is_active.return_value = False
    tab._ssh, tab._sftp = dead_ssh, Mock()
    tab.queue.set_sftp(tab._sftp)
    tab._connection_values = ("host", 22, "user", "", "")
    tab.remote_path.setText("/var/home/user/Games")
    started = []
    monkeypatch.setattr(tab, "_start_connection", lambda values: started.append(values))
    errors = []
    monkeypatch.setattr(client_tab.PlainMessageBox, "critical", lambda *a: errors.append(a))

    tab.queue._thread = Mock()              # a transfer is running: the next job waits its turn
    job = TransferJob("upload", "a.pkg", "/var/home/user/Games/a.pkg", False)
    tab.queue.jobs.append(job)
    tab.refresh_remote()
    tab.queue._thread = None
    tab.queue._start_next()                 # the running transfer ended: the queue waits for the new connection

    assert started == [("host", 22, "user", "", "")]
    assert tab._ssh is None and tab._sftp is None
    assert tab._reconnect_to == "/var/home/user/Games"
    assert job.state == "queued" and errors == []

    new_sftp = Mock()
    monkeypatch.setattr(tab, "refresh_remote", lambda: None)
    started_jobs = []
    monkeypatch.setattr(tab.queue, "_start_next", lambda: started_jobs.append(True))
    tab._connected((Mock(), new_sftp))
    assert tab.remote_path.text() == "/var/home/user/Games"
    assert tab.queue._sftp is new_sftp and started_jobs


def test_a_failed_reconnect_fails_the_queue_and_says_so(qapp, monkeypatch) -> None:
    from sftp_tools.transfer_queue import TransferJob
    tab = files_page()
    tab._reconnect_to = "/srv"
    tab.queue.pause()
    job = TransferJob("upload", "a", "/srv/a", False)
    tab.queue.jobs.append(job)
    shown = []
    monkeypatch.setattr(client_tab.PlainMessageBox, "critical", lambda _p, _t, message: shown.append(message))

    tab._show_task_error("timed out")

    assert job.state == "failed" and job.error == "Connection lost"
    assert shown and "could not be restored" in shown[0]


def test_a_missing_local_folder_keeps_the_folder_that_was_shown(qapp, tmp_path, monkeypatch) -> None:
    tab = local_page(tmp_path)
    shown = []
    monkeypatch.setattr(client_tab.PlainMessageBox, "critical", lambda *a: shown.append(a))
    tab.local_path.setText(str(tmp_path / "gone"))
    tab.refresh_local()
    assert tab.local_path.text() == private(str(tmp_path))
    assert len(shown) == 1


def test_the_local_folder_shows_no_user_name_and_reads_back(qapp, tmp_path, monkeypatch) -> None:
    """Rule 52: the field shows the user's folders as %USERPROFILE% and the like, and the list still reads them."""
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    (tmp_path / "Music").mkdir()
    (tmp_path / "Music" / "song.mp3").write_bytes(b"x")
    tab = local_page(tmp_path)
    tab.local_path.setText(str(tmp_path / "Music"))
    tab.refresh_local()
    assert tab.local_path.text() == "%USERPROFILE%\\Music"
    assert tab._shown_local == str(tmp_path / "Music")
    assert client_tab.local_folder(tab.local_path.text()) == str(tmp_path / "Music")



def test_the_focus_passing_the_folder_line_reads_nothing(qapp, tmp_path) -> None:
    line = client_tab.PathLine("/home")
    typed = []
    line.typed.connect(lambda: typed.append(line.text()))
    line.editingFinished.emit()
    assert typed == []
    line.setModified(True)
    line.editingFinished.emit()
    line.editingFinished.emit()
    assert typed == ["/home"]


# ------------------------------------------------------------------------------------------------ the Transfers page
def test_the_transfers_page_shows_one_list_at_a_time(qapp, tmp_path) -> None:
    queue = TransferQueue()
    page = transfer_page.TransferPage(queue)
    running = TransferJob("download", "/r/backup.zip", "backup.zip", False, state=RUNNING, size=10240, sent=6400)
    failed = TransferJob("upload", str(tmp_path / "a.txt"), "/r/a.txt", False, state=FAILED, error="Connection lost")
    queue.jobs = [TransferJob("upload", str(tmp_path / "folder"), "/r/folder", True), failed, running]
    page.show()
    queue.speed_changed.emit("↓ 71.0 MB/s")

    def lines() -> list[list[str]]:
        return [[page.table.item(y, x).text() for x in range(4)] for y in range(page.table.rowCount())]
    assert lines() == [["backup.zip", "Download", "10.0 KB", "62 %, 71.0 MB/s"],
                       ["folder", "Upload", "Folder", "Waits"]]
    assert page.buttons[FAILED].caption == "1 file or folder" and page.buttons[FAILED].color is not None
    assert page.buttons[DONE].caption == "Taken off the list"
    page.buttons[FAILED].click()
    assert lines() == [["a.txt", "Upload", "", "Connection lost"]]


def test_nothing_is_drawn_each_second_while_the_transfers_page_is_not_looked_at(qapp, monkeypatch) -> None:
    queue = TransferQueue()
    page = transfer_page.TransferPage(queue)
    drawn = []
    monkeypatch.setattr(page, "refresh", lambda: drawn.append(True))
    queue.speed_changed.emit("↓ 1.0 MB/s")
    assert drawn == []
    window = MainWindow()
    window.open_page(TRANSFERS)
    assert window.stack.currentWidget() is window.transfer_page
    window.close()


def test_the_log_names_a_detail_and_never_what_it_is(qapp) -> None:
    page = ConnectionPage(common.default_profile_store())
    page.set_details(host="home-server", username="someone", key_filename="C:/keys/mine")
    buttons = (page.host_button, page.port_button, page.user_button, page.password_button, page.key_button)
    assert [presses.name_of(button) for button in buttons] == ["Host", "Port", "User", "Password", "Private key"]


@pytest.mark.parametrize("direction", ["download", "upload"])
@pytest.mark.parametrize("reading", [False, True])
def test_a_cut_off_transfer_reconnects_and_the_next_one_waits(qapp, monkeypatch, direction, reading) -> None:
    """Also when the page reads something at that moment: then it connects again once that ends."""
    from sftp_tools.transfer_queue import LOST, TransferJob
    tab = files_page()
    old = Mock()
    tab._ssh, tab._sftp = Mock(), old
    tab.queue.set_sftp(old)
    tab._connection_values = ("host", 22, "user", "", "")
    tab.remote_path.setText("/srv/files")
    started, errors = [], []
    monkeypatch.setattr(tab, "_start_connection", started.append)
    monkeypatch.setattr(client_tab.PlainMessageBox, "critical", lambda *a: errors.append(a))
    cut, waits = (TransferJob(direction, name, f"/r/{name}", False, state=state)
                  for name, state in (("a", "running"), ("b", "queued")))
    tab.queue.jobs = [cut, waits]
    tab.queue._thread = Mock(error=LOST, job=cut, sftp=old)
    tab._worker = Mock() if reading else None

    tab.queue._finished(tab.queue._thread)
    assert (cut.state, cut.error, waits.state) == ("failed", LOST, "queued")
    if reading:
        assert started == []
        tab._finish_task(lambda _result: None, None)
    assert started == [("host", 22, "user", "", "")] and tab._reconnect_to == "/srv/files" and errors == []

    new = Mock()
    monkeypatch.setattr(tab, "refresh_remote", lambda: None)
    begun = []
    monkeypatch.setattr(tab.queue, "_start_next", lambda: begun.append(True))
    tab._connected((Mock(), new))
    assert begun and not tab.queue.paused
    tab.queue._thread = Mock(error=LOST, job=cut, sftp=old)     # one of the old connection that ends late
    tab.queue._finished(tab.queue._thread)
    assert not tab.queue.paused and tab.queue._sftp is new
