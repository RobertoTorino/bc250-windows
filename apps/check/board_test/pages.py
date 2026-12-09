# SPDX-License-Identifier: GPL-3.0-or-later
"""The pages beside the navigation: Overview runs every test, a category page runs its own tests one by one or
together. Each page shows what its runs printed and their hints. Tests 41 to 44 load the board, write a file or use
the network, so they have options and run only on their own: test 41 also with Run all when that is checked."""

from __future__ import annotations

from PyQt6.QtCore import QObject, QSettings, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox, QGridLayout, QHBoxLayout, QLabel, QSpinBox, QSplitter, QVBoxLayout, QWidget,
)

from bc250_core.widgets import ActionPill, hint_label

from . import APP_ID, SUITE
from .catalog import Category
from .graph import graph_pill
from .widgets import HintsPanel, Terminal, TestButton

STRESS_TEST_ID, BENCH_TEST_ID, DISK_TEST_ID, SPEEDTEST_TEST_ID = "41", "42", "43", "44"
OPT_IN = (STRESS_TEST_ID, BENCH_TEST_ID, DISK_TEST_ID, SPEEDTEST_TEST_ID)


class Options(QObject):
    """The options of tests 41 to 43, kept in the app's .ini (%APPDATA%\\bc250-windows-suite\\win-check.ini)."""

    changed = pyqtSignal()
    DEFAULTS = {"stress_in_run_all": False, "stress_seconds": 120, "stress_interval": 2, "bench_seconds": 20, "save_baseline": False,
                "disk_write": False, "disk_write_gib": 8}

    def __init__(self) -> None:
        super().__init__()
        self._store = QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, SUITE, APP_ID)
        for key, default in self.DEFAULTS.items():
            setattr(self, key, self._store.value(f"run/{key}", default, type=type(default)))
        self.save_baseline = False              # never kept: a baseline is saved on purpose, once

    def set(self, **values) -> None:
        for key, value in values.items():
            setattr(self, key, value)
            if key != "save_baseline":
                self._store.setValue(f"run/{key}", value)
        self.changed.emit()


def _spin(low: int, high: int, step: int, value: int, on_change) -> QSpinBox:
    spin = QSpinBox()
    spin.setRange(low, high)
    spin.setSingleStep(step)
    spin.setValue(value)
    spin.valueChanged.connect(on_change)
    return spin


class OptionsRow(QWidget):
    """The options of one opt-in test, on one row, with the test's number in front."""

    def __init__(self, options: Options, test_id: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.options = options
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel(f"<b>{test_id}</b>"))
        self.widgets: list[QWidget] = []
        o = options
        if test_id == STRESS_TEST_ID:
            self.include = QCheckBox("Also with Run all")
            self.include.setChecked(o.stress_in_run_all)
            self.include.toggled.connect(lambda on: o.set(stress_in_run_all=on))
            self.seconds = _spin(10, 3600, 30, o.stress_seconds, lambda v: o.set(stress_seconds=v))
            self.interval = _spin(1, 60, 1, o.stress_interval, lambda v: o.set(stress_interval=v))
            self._add(row, self.include, QLabel("Load time (s)"), self.seconds, QLabel("Sample interval (s)"),
                      self.interval)
        elif test_id == BENCH_TEST_ID:
            self.seconds = _spin(5, 300, 5, o.bench_seconds, lambda v: o.set(bench_seconds=v))
            self.baseline = QCheckBox("Save as baseline (stock board only)")
            self.baseline.toggled.connect(lambda on: o.set(save_baseline=on))
            o.changed.connect(lambda: self._sync(self.baseline, o.save_baseline))
            self._add(row, QLabel("CPU time per phase (s)"), self.seconds, self.baseline)
        elif test_id == DISK_TEST_ID:
            self.write = QCheckBox("Also test writes")
            self.write.setChecked(o.disk_write)
            self.write.toggled.connect(lambda on: o.set(disk_write=on))
            self.gib = _spin(1, 256, 1, o.disk_write_gib, lambda v: o.set(disk_write_gib=v))
            self._add(row, self.write, QLabel("Write size (GiB)"), self.gib)
        else:
            self._add(row, QLabel("Uses about 1 GB of data, with Ookla's speedtest"))
        row.addStretch(1)

    def _add(self, row: QHBoxLayout, *widgets: QWidget) -> None:
        for widget in widgets:
            row.addWidget(widget)
            self.widgets.append(widget)

    @staticmethod
    def _sync(box: QCheckBox, on: bool) -> None:
        box.blockSignals(True)
        box.setChecked(on)
        box.blockSignals(False)

    def set_running(self, running: bool) -> None:
        for widget in self.widgets:
            widget.setEnabled(not running)


class OutputPage(QWidget):
    """What every page has: its title with its run pill, the page's own part, then the output and the hints."""

    def __init__(self, title: str, scope: str, run_text: str, run_caption: str, run_tip: str,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.scope = scope
        self.log_scopes: list[str] | None = [scope]     # the reports that belong on this page
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        head = QHBoxLayout()
        label = QLabel(title)
        label.setStyleSheet("font-size:20px; font-weight:700;")
        head.addWidget(label)
        head.addStretch(1)
        self.run_text, self.run_caption = run_text, run_caption
        self.run = ActionPill(run_text, run_caption, run_tip)
        head.addWidget(self.run)
        layout.addLayout(head)
        self.body = QVBoxLayout()
        layout.addLayout(self.body)
        self.split = QSplitter(Qt.Orientation.Horizontal)
        self.terminal = Terminal()
        self.hints = HintsPanel()
        hints_box = QWidget()
        column = QVBoxLayout(hints_box)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(QLabel("Hints"))
        column.addWidget(self.hints)
        self.split.addWidget(self.terminal)
        self.split.addWidget(hints_box)
        self.split.setSizes([640, 300])
        layout.addWidget(self.split, 1)

    def set_running(self, running: bool) -> None:
        self.run.setEnabled(not running)
        if not running:
            self.run.set_value(self.run_text, self.run.toolTip())
            self.run.caption.setText(self.run_caption)

    def set_progress(self, text: str) -> None:
        """How far a run started from this page is, on its run pill."""
        self.run.caption.setText(text)


class OverviewPage(OutputPage):
    def __init__(self, options: Options, total: int, parent: QWidget | None = None) -> None:
        super().__init__("Overview", "all", "Run all", f"{total} tests",
                         "Run every test that only reads. Tests 42, 43 and 44 run on their own pages.", parent)
        self.body.addWidget(hint_label("Run every test here, or pick a category on the left."))
        self.stress = OptionsRow(options, STRESS_TEST_ID)
        self.body.addWidget(self.stress)

    def set_running(self, running: bool) -> None:
        super().set_running(running)
        self.stress.set_running(running)


class CategoryPage(OutputPage):
    run_tests_requested = pyqtSignal(list, str)     # test ids, scope

    def __init__(self, category: Category, options: Options, parent: QWidget | None = None) -> None:
        plain = [t for t in category.test_ids if t not in OPT_IN]
        super().__init__(category.title, category.key, "Run", f"{len(plain)} tests" if len(plain) != 1 else "1 test",
                         f"Run the {category.title.lower()} tests that only read.", parent)
        self.category = category
        self.log_scopes = [category.key, *(f"test-{t.id}" for t in category.tests), "all"]
        self.run.clicked.connect(lambda: self.run_tests_requested.emit(category.test_ids, category.key))
        self.run.setVisible(bool(plain))
        grid = QGridLayout()
        self.buttons: dict[str, TestButton] = {}
        for i, test in enumerate(category.tests):
            button = TestButton(test)
            button.run_requested.connect(lambda tid: self.run_tests_requested.emit([tid], f"test-{tid}"))
            grid.addWidget(button, i // 2, i % 2)
            self.buttons[test.id] = button
        self.body.addLayout(grid)
        self.option_rows = [OptionsRow(options, tid) for tid in OPT_IN if tid in self.buttons]
        for row in self.option_rows:
            self.body.addWidget(row)
        # The graphs of what tests 41 to 44 wrote (graph.py)
        self.graph_pills = {tid: graph_pill(tid) for tid in OPT_IN if tid in self.buttons}
        if self.graph_pills:
            pills = QHBoxLayout()
            for pill in self.graph_pills.values():
                pills.addWidget(pill)
            pills.addStretch(1)
            self.body.addLayout(pills)

    def set_running(self, running: bool) -> None:
        super().set_running(running)
        for button in self.buttons.values():
            button.setEnabled(not running)
        for row in self.option_rows:
            row.set_running(running)
