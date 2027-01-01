# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the suite's installer tests (the .ps1 scripts in tools/installer-tests) on the left, each with a tick box and its result, the live output on the right."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent, QTextCursor
from PyQt6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from bc250_core.platform import private
from bc250_core.theme import GREEN
from bc250_core.nexus import RED, header as nexus_header
from bc250_core.widgets import InfoButton, hint_label

from . import APP_NAME, CHECKOUT
from .runner import SUFFIX, InstallerTestRunner, discover_tests, tests_dir

ABOUT = ("This app runs the suite's installer tests one at a time and shows their output. "
         "Most tests install an app the way its installer does on a computer. Then they remove the app again. "
         "An app with releases is installed from a release folder. A development app is installed from the checkout. "
         "Each test works in its own folder in %TEMP%, so it touches nothing of yours. "
         "A test uses the same folder every time, so do not run the same test twice at once. "
         "The tests run in Windows PowerShell, as CI's installers job runs them. "
         "On a push, CI runs the tests of what changed. Every Monday it runs them all.")


class MainWindow(QMainWindow):
    def __init__(self, root: Path = CHECKOUT):
        """*root*: the suite whose installer tests are listed (the checkout the app lives in)."""
        super().__init__()
        self.root = root
        self.setWindowTitle(APP_NAME)
        self.resize(1050, 700)
        self.runner: InstallerTestRunner | None = None
        self._items: dict[str, tuple[QListWidgetItem, str, QCheckBox, QLabel]] = {}

        central = QWidget()
        layout = QVBoxLayout(central)
        header = nexus_header(APP_NAME, CHECKOUT)  # the checkout's commit, never a version
        header.add_action(InfoButton(ABOUT, "What this app does"))
        header.add_second(hint_label("Check the tests to run, or choose Run all. "
                                     "You see the output and each result here."), 1)
        layout.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        self.test_list = QListWidget()
        left_layout.addWidget(self.test_list, 1)

        selection_buttons = QHBoxLayout()
        select_all = QPushButton("Select all")
        select_all.clicked.connect(self._select_all)
        clear = QPushButton("Clear")
        clear.clicked.connect(self._clear_selection)
        selection_buttons.addWidget(select_all)
        selection_buttons.addWidget(clear)
        left_layout.addLayout(selection_buttons)

        run_buttons = QHBoxLayout()
        self.run_selected_button = QPushButton("Run selected")
        self.run_selected_button.clicked.connect(self._run_selected)
        self.run_all_button = QPushButton("Run all")
        self.run_all_button.clicked.connect(self._run_all)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop)
        run_buttons.addWidget(self.run_selected_button)
        run_buttons.addWidget(self.run_all_button)
        run_buttons.addWidget(self.stop_button)
        left_layout.addLayout(run_buttons)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(QLabel("Live output"))
        self.output_view = QPlainTextEdit()
        self.output_view.setReadOnly(True)
        self.output_view.document().setMaximumBlockCount(20000)
        right_layout.addWidget(self.output_view, 1)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, 1)
        self.setCentralWidget(central)
        self.load()

    # --- the tests -------------------------------------------------------------------------------------------
    @property
    def tests_dir(self) -> Path:
        return tests_dir(self.root)

    def load(self) -> None:
        """The suite's tests listed, with a runner for its folder."""
        if not discover_tests(self.tests_dir):
            self.statusBar().showMessage(f"No installer tests in {private(self.tests_dir)} ({SUFFIX} scripts).")
            for button in (self.run_selected_button, self.run_all_button):
                button.setEnabled(False)
            return
        self.runner = InstallerTestRunner(self.tests_dir, self.root, self)
        self.runner.output.connect(self._append_output)
        self.runner.test_started.connect(self._test_started)
        self.runner.test_finished.connect(self._test_finished)
        self.runner.run_finished.connect(self._run_finished)
        self._populate_tests()
        self.statusBar().showMessage("Check the tests to run, or choose Run all.")

    def _populate_tests(self) -> None:
        for script in discover_tests(self.tests_dir):
            title = script.stem.replace("-", " ").title()
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, script)
            item.setToolTip(script.name)
            self.test_list.addItem(item)
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(4, 0, 8, 0)
            checkbox = QCheckBox(title)
            checkbox.setToolTip(script.name)
            status = QLabel()
            status.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            status.setFixedWidth(28)
            status.setAccessibleName(f"{title} result")
            row_layout.addWidget(checkbox, 1)
            row_layout.addWidget(status)
            item.setSizeHint(row.sizeHint())
            self.test_list.setItemWidget(item, row)
            self._items[script.name] = item, title, checkbox, status

    # --- the runs --------------------------------------------------------------------------------------------
    def _select_all(self) -> None:
        for _item, _title, checkbox, _status in self._items.values():
            checkbox.setChecked(True)

    def _clear_selection(self) -> None:
        for _item, _title, checkbox, _status in self._items.values():
            checkbox.setChecked(False)

    def _run_selected(self) -> None:
        scripts = [
            item.data(Qt.ItemDataRole.UserRole)
            for item, _title, checkbox, _status in self._items.values()
            if checkbox.isChecked()
        ]
        if not scripts:
            QMessageBox.information(self, APP_NAME, "Check one or more installer tests first.")
            return
        self._run(scripts)

    def _run_all(self) -> None:
        self._run(discover_tests(self.tests_dir))

    def _run(self, scripts: list[Path]) -> None:
        if self.runner is None:
            return
        self.output_view.clear()
        try:
            self.runner.start(scripts)
        except (OSError, RuntimeError, ValueError) as error:
            QMessageBox.critical(self, APP_NAME, str(error))
            return
        self.run_selected_button.setEnabled(False)
        self.run_all_button.setEnabled(False)
        self.statusBar().showMessage(f"Running {len(scripts)} installer test(s)…")

    def _stop(self) -> None:
        if self.runner is not None:
            self.runner.cancel()

    def _append_output(self, text: str) -> None:
        self.output_view.moveCursor(QTextCursor.MoveOperation.End)
        self.output_view.insertPlainText(text)
        self.output_view.ensureCursorVisible()

    def _test_started(self, name: str) -> None:
        _item, title, _checkbox, _status = self._items[name]
        self.stop_button.setEnabled(True)
        self.statusBar().showMessage(f"Running {title}…")

    def _test_finished(self, name: str, exit_code: int, cancelled: bool) -> None:
        _item, title, _checkbox, status = self._items[name]
        result = "CANCELED" if cancelled else "PASS" if exit_code == 0 else f"FAIL ({exit_code})"
        if not cancelled:
            if exit_code == 0:
                status.setText("✓")
                status.setStyleSheet(f"color: {GREEN}; font-weight: bold;")
                status.setToolTip(f"{title}: passed")
            else:
                status.setText("✗")
                status.setStyleSheet(f"color: {RED}; font-weight: bold;")
                status.setToolTip(f"{title}: failed (exit code {exit_code})")
        self._append_output(f"\n== {title}: {result} ==\n")

    def _run_finished(self, cancelled: bool) -> None:
        self.run_selected_button.setEnabled(True)
        self.run_all_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.statusBar().showMessage("Run canceled." if cancelled else "Run complete.")

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        if self.runner is not None and self.runner.busy:
            answer = QMessageBox.question(
                self,
                APP_NAME,
                "An installer test is running. Stop it and close?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.runner.shutdown()
        event.accept()
