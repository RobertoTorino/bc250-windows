# SPDX-License-Identifier: GPL-3.0-or-later
"""The pages a run is started from and shown on: Overview, Tests and Result. Tests 41 to 44 load the board, write a
file or use the network, so they have options and ask before they start: test 41 also with Run all when that is checked."""

from __future__ import annotations

from PyQt6.QtCore import QObject, QSettings, pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QStackedWidget, QVBoxLayout, QWidget

from bc250_core import applog
from bc250_core.full.pages import ActionButton, StateButton, ValueBox, rows
from bc250_core.theme import GREEN, ORANGE, YELLOW

from . import APP_ID, SUITE
from .catalog import CATEGORIES, TESTS, Category
from .dialogs import Choice
from .graph import GRAPHS
from .runner import ERROR, IDLE, INFO, RUNNING, SUCCESS, WARNING
from .widgets import CategoryButton, Hints, RunOutput, TestButton, ValueButton

STRESS_TEST_ID, BENCH_TEST_ID, DISK_TEST_ID, SPEEDTEST_TEST_ID = "41", "42", "43", "44"
OPT_IN = (STRESS_TEST_ID, BENCH_TEST_ID, DISK_TEST_ID, SPEEDTEST_TEST_ID)
OPTION_NAMES = {"stress_in_run_all": "Load the board also when Play runs all tests", "stress_seconds": "Load time, s",
                "stress_interval": "Between two samples, s", "bench_seconds": "CPU time per phase, s",
                "disk_write": "Also test writes", "disk_write_gib": "Write size, GiB"}      # in the app's log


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
                shown = ("on" if value else "off") if isinstance(value, bool) else value
                applog.change(f"{OPTION_NAMES[key]}: {shown}")
        self.changed.emit()


def option_widgets(options: Options, test_id: str) -> tuple[list[QCheckBox], list[Choice]]:
    """The options of one opt-in test, for the question before it starts. A change is kept at once."""
    o = options

    def box(text: str, key: str) -> QCheckBox:
        made = QCheckBox(text)
        made.setChecked(getattr(o, key))
        made.toggled.connect(lambda on: o.set(**{key: on}))
        return made

    def choice(caption: str, unit: str, values: tuple[int, ...], key: str) -> Choice:
        return Choice(caption, unit, values, getattr(o, key), lambda value: o.set(**{key: value}))

    if test_id == STRESS_TEST_ID:
        return ([box("Also when Play runs all tests", "stress_in_run_all")],
                [choice("Load time", "s", (30, 60, 120, 300, 600, 1800, 3600), "stress_seconds"),
                 choice("Between two samples", "s", (1, 2, 5, 10, 30), "stress_interval")])
    if test_id == BENCH_TEST_ID:
        return ([box("Save as baseline (stock board only)", "save_baseline")],
                [choice("CPU time per phase", "s", (5, 10, 20, 30, 60, 120), "bench_seconds")])
    if test_id == DISK_TEST_ID:
        return ([box("Also test writes", "disk_write")],
                [choice("Write size", "GiB", (1, 4, 8, 16, 32, 64, 128, 256), "disk_write_gib")])
    return [], []


class OverviewPage:
    """The counts of the newest results, the scores, and the tests that only run when they are started."""

    def __init__(self) -> None:
        self.passed, self.unrun = ValueBox("Passed"), ValueBox("Not run")
        self.warnings, self.errors, self.hints = (ValueButton(name) for name in ("Warnings", "Errors", "Hints"))
        self.health, self.cpu, self.gpu = (ValueBox(name) for name in ("Health score", "CPU score", "GPU score"))
        self.base = ValueButton("Base System")
        self.extended = ValueButton("Extended System")
        self.starts = {
            STRESS_TEST_ID: ActionButton("Stress", "Loads the CPU and GPU", "Test 41. It asks for its options first."),
            BENCH_TEST_ID: ActionButton("Benchmark", "CPU and GPU score", "Test 42. It asks for its options first."),
            DISK_TEST_ID: ActionButton("Disk speed", "Reads the drive", "Test 43. It asks for its options first."),
            SPEEDTEST_TEST_ID: ActionButton("Internet speed", "Uses about 1 GB", "Test 44. It asks first.")}
        self.reports = ActionButton("Reports", "Earlier runs", "Read the reports of earlier runs.")
        self.contents = rows([self.passed, self.warnings, self.errors, self.hints, self.unrun],
                             [self.health, self.cpu, self.gpu, self.base, self.extended],
                             [*self.starts.values(), self.reports])

    def set_running(self, running: bool) -> None:
        for button in self.starts.values():
            button.setEnabled(not running)


class CategoryPage:
    """A category's tests. After them Back, and the graphs of its opt-in test."""

    COLUMNS = 3

    def __init__(self, category: Category) -> None:
        self.category = category
        self.buttons = {test.id: TestButton(test) for test in category.tests}
        self.back = StateButton("Back", "All categories")
        self.back.HIGH = TestButton.HIGH
        self.back.set_scale(1.0)
        self.graphs: dict[str, StateButton] = {}
        for test_id in OPT_IN:
            if test_id in self.buttons:
                button = StateButton("Graphs", GRAPHS[test_id][1], GRAPHS[test_id][2])
                button.HIGH = TestButton.HIGH
                button.set_scale(1.0)
                self.graphs[test_id] = button
        shown, step = list(self.buttons.values()), self.COLUMNS
        self.contents = rows(*(shown[i:i + step] for i in range(0, len(shown), step)),
                             [self.back, *self.graphs.values()], columns=step)


class TestsPage(QWidget):
    """The categories, and in the same place the tests of the one that is open."""

    run_requested = pyqtSignal(str)             # a test's number
    graph_requested = pyqtSignal(str)
    turned = pyqtSignal()                       # another category, or all of them

    def __init__(self) -> None:
        super().__init__()
        self.opened: str | None = None
        self.tiles: dict[str, CategoryButton] = {}
        self.categories: dict[str, CategoryPage] = {}
        self.stack = QStackedWidget()
        layout = QVBoxLayout(self)
        layout.addWidget(self.stack)
        for category in CATEGORIES:
            tile = CategoryButton(category.title, "")
            tile.clicked.connect(lambda _checked=False, key=category.key: self.open(key))
            page = CategoryPage(category)
            page.back.clicked.connect(lambda _checked=False: self.close_category())
            for button in page.buttons.values():
                button.run_requested.connect(self.run_requested)
            for test_id, button in page.graphs.items():
                button.clicked.connect(lambda _checked=False, test_id=test_id: self.graph_requested.emit(test_id))
            self.tiles[category.key], self.categories[category.key] = tile, page
        tiles = list(self.tiles.values())
        self.stack.addWidget(rows(*(tiles[i:i + 4] for i in range(0, len(tiles), 4)), columns=4))
        for page in self.categories.values():
            self.stack.addWidget(page.contents)
        self.follow()

    def buttons(self) -> list[TestButton]:
        return [button for page in self.categories.values() for button in page.buttons.values()]

    def button(self, test_id: str) -> TestButton:
        return next(page.buttons[test_id] for page in self.categories.values() if test_id in page.buttons)

    def open(self, key: str, test_id: str = "") -> None:
        page = self.categories[key]
        self.opened = key
        self.stack.setCurrentWidget(page.contents)
        target = page.buttons[test_id] if test_id else next(iter(page.buttons.values()))
        (target if target.isEnabled() else page.back).setFocus()
        self.turned.emit()

    def close_category(self) -> None:
        if self.opened is not None:
            tile, self.opened = self.tiles[self.opened], None
            self.stack.setCurrentIndex(0)
            tile.setFocus()
            self.turned.emit()

    def set_running(self, running: bool) -> None:
        for page in self.categories.values():
            for button in page.buttons.values():
                button.setEnabled(not running)

    def follow(self) -> None:
        """Each category's caption and frame, from the states of its tests."""
        for key, page in self.categories.items():
            states = [button.state for button in page.buttons.values()]
            passed, warned, failed = (sum(s in kinds for s in states) for kinds in ((SUCCESS, INFO), (WARNING,), (ERROR,)))
            if all(state == IDLE for state in states):
                caption, color = f"{len(states)} tests", None
            else:
                parts = [f"{passed} of {len(states)} passed"]
                parts += [f"{n} {word}{'s' if n > 1 else ''}" for n, word in ((warned, "warning"), (failed, "error")) if n]
                caption, color = ", ".join(parts), ORANGE if warned or failed else GREEN
            self.tiles[key].show_state(caption, YELLOW if RUNNING in states else color)


class ResultPage:
    """What a run prints, with its hints beside it."""

    def __init__(self) -> None:
        self.test, self.time = ValueBox("Test"), ValueBox("Time")
        self.warnings, self.errors = ValueBox("Warnings"), ValueBox("Errors")
        self.output, self.hints = RunOutput("What a run prints appears here."), Hints()
        both = QWidget()
        line = QHBoxLayout(both)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(20)
        line.addWidget(self.output, 5)
        line.addWidget(self.hints, 3)
        self.contents = rows([self.test, self.time, self.warnings, self.errors], rest=both)

    def clear(self) -> None:
        self.output.clear()
        self.hints.clear()

    def show_run(self, number: int, total: int, seconds: float, warnings: int, errors: int) -> None:
        self.test.set_value(f"{number} of {total}", "The tests of this run.")
        self.time.set_value(f"{int(seconds) // 60}:{int(seconds) % 60:02d}", "How long this run takes so far.")
        for box, count in ((self.warnings, warnings), (self.errors, errors)):
            box.set_value(str(count), "In this run.", ORANGE if count else None)


def plain_tests(test_ids: list[str] | None = None) -> list[str]:
    """The tests that only read, of *test_ids* or of all."""
    return [test_id for test_id in (TESTS if test_ids is None else test_ids) if test_id not in OPT_IN]
