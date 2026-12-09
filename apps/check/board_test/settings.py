# SPDX-License-Identifier: GPL-3.0-or-later
"""Settings: stored preferences and the Settings panel that opens over the main window, as Bazzite's.

Bazzite's sudo setting is Windows' administrator's rights here: the engine runs elevated, with one Windows prompt
per run, or with the window's own rights. Its "Forget sudo authentication" has no Windows counterpart: Windows asks
again at every run. Its About section is the info symbol at the right end of the window's title row."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QEvent, QObject, QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QKeyEvent, QMouseEvent, QPainter, QPaintEvent
from PyQt6.QtWidgets import (
    QCheckBox, QFrame, QHBoxLayout, QLabel, QListWidget, QScrollArea, QStackedWidget, QVBoxLayout, QWidget,
)

from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.platform import private
from bc250_core.settings import SettingsStore
from bc250_core.symbols import RoundSymbol
from bc250_core.theme import OUTLINE, header_font, ring
from bc250_core.widgets import ActionPill, InfoButton, hint_label

from . import INFO
from .cleanup import DESKTOP_NAME
from .runner import reports_dir
from .sysoverview import SystemOverviewPage

WIKI_URL = f"{SUITE_MANUAL_URL}apps/check/"


class AppSettings(SettingsStore):
    """Preferences in %APPDATA%\\bc250-windows-suite\\win-check.ini, the file pages.Options keeps the test options
    in. Defaults keep as little as possible. get()/set()/changed and the window state come from core's
    SettingsStore."""

    DEFAULTS = {
        "privacy/keep_history": True,
        "privacy/store_system_details": False,
        "privacy/mask_logs": True,
        "privacy/run_as_admin": True,
        "general/notify": True,
        "run/copy_to_desktop": False,       # the window passed -NoDesktop before this setting
    }

    def __init__(self, parent: QObject | None = None):
        super().__init__(INFO, parent)

    @property
    def keep_history(self) -> bool:
        return self.get("privacy/keep_history")

    @property
    def store_system_details(self) -> bool:
        return self.get("privacy/store_system_details")

    @property
    def mask_logs(self) -> bool:
        return self.get("privacy/mask_logs")

    @property
    def run_as_admin(self) -> bool:
        return self.get("privacy/run_as_admin")

    @property
    def notify(self) -> bool:
        return self.get("general/notify")

    @property
    def copy_to_desktop(self) -> bool:
        return self.get("run/copy_to_desktop")


def privacy_text() -> str:
    """The Privacy page's longer text, behind its info symbol."""
    return ("<b>Nothing is sent anywhere by this app.</b> It has no telemetry, no account and no update check. "
            "What it keeps stays on this computer.<br><br>"
            "These tests use the internet, only when you run them:<ul>"
            "<li>Tests 04 to 06 ping and resolve google.com and open https://www.example.com.</li>"
            "<li>Test 08 asks the time server Windows uses.</li>"
            "<li>Test 33 asks Windows Update for updates.</li>"
            "<li>Test 44 uses Ookla's servers, which see your public IP address.</li></ul>"
            f"The reports are kept in {private(reports_dir())}.<br><br>"
            "Masked reports show &lt;name&gt;, &lt;serial&gt;, &lt;mac&gt; and &lt;ip&gt; in place of personal data. "
            "That covers the computer and user names, your folders and the serial numbers. "
            "It also covers MAC and IP addresses, the firmware's system ID and the speed test's ISP and result "
            "URL. Check a report before you post it anywhere."
            f'<br><br><a href="{WIKI_URL}">More in the wiki</a>.')


LOGS_TEXT = ("Every run leaves a report. The stress, disk, benchmark and speed tests also write CSV and JSON "
             "files.<ul>"
             "<li><b>Older than N days</b> removes old reports. Their results stay in the history. The default "
             "is 30.</li>"
             "<li><b>All</b> removes every report and the whole test history, to start fresh.</li></ul>"
             "A list shows what goes before anything is removed. "
             "bench-baseline.json and the benchmark and speed test history CSVs always stay."
             f'<br><br><a href="{WIKI_URL}">More in the wiki</a>.')


def _heading(text: str, info: str = "", top: int = 0) -> QHBoxLayout:
    """A section's title, with an info symbol after it for a longer text."""
    row = QHBoxLayout()
    label = QLabel(text)
    label.setStyleSheet(f"font-size:16px; font-weight:700; margin-top:{top}px;")
    row.addWidget(label)
    if info:
        row.addWidget(InfoButton(info))
    row.addStretch(1)
    return row


def _check(settings: AppSettings, key: str, text: str) -> QCheckBox:
    box = QCheckBox(text)
    box.setChecked(settings.get(key))
    box.toggled.connect(lambda on: settings.set(key, on))
    return box


def _scroll(inner: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setWidget(inner)
    return area


class PrivacyPage(QWidget):
    """What the app keeps and how the tests run. *admin_locked*: the app started with --no-admin, so the tests run
    without an administrator's rights this session."""

    def __init__(self, settings: AppSettings, admin_locked: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.addLayout(_heading("Privacy", privacy_text()))
        layout.addWidget(hint_label("Nothing is sent anywhere by this app."))

        self.keep_history = _check(settings, "privacy/keep_history", "Keep a test history")
        layout.addWidget(self.keep_history)
        layout.addWidget(hint_label("The counts and the buttons' colors then show again after a restart. Off: "
                                    "results are kept for this session only."))
        self.system_details = _check(settings, "privacy/store_system_details",
                                     "Store the Windows build, driver, BIOS and CPU mitigation state in the "
                                     "history")
        layout.addWidget(self.system_details)
        layout.addWidget(hint_label("Together they show which known weaknesses a system may be open to. Turning "
                                    "this off also removes them from earlier runs."))
        self.mask_logs = _check(settings, "privacy/mask_logs", "Mask personal data in the saved reports")
        layout.addWidget(self.mask_logs)
        layout.addWidget(hint_label("Names, serial numbers and addresses are then replaced. The window and the "
                                    "copies on the Desktop still show everything."))

        layout.addLayout(_heading("Administrator's rights", top=12))
        self.run_as_admin = _check(settings, "privacy/run_as_admin", "Run the tests as administrator")
        layout.addWidget(self.run_as_admin)
        self.admin_hint = hint_label("Windows asks for approval once per run. Off: it asks nothing, and some "
                                     "tests read less.")
        layout.addWidget(self.admin_hint)
        if admin_locked:
            self.run_as_admin.blockSignals(True)       # shows the session's state, the stored setting stays
            self.run_as_admin.setChecked(False)
            self.run_as_admin.blockSignals(False)
            self.run_as_admin.setEnabled(False)
            self.admin_hint.setText("Off for this session. The app was started with --no-admin.")
        layout.addStretch(1)


class GeneralPage(QWidget):
    def __init__(self, settings: AppSettings, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addLayout(_heading("General"))
        self.notify = _check(settings, "general/notify", "Notify me when a long run finishes (1 minute or more) "
                             "while I'm in another window")
        layout.addWidget(self.notify)
        self.copy_desktop = _check(settings, "run/copy_to_desktop",
                                   f"Copy the reports to {DESKTOP_NAME} on the Desktop after each run")
        layout.addWidget(self.copy_desktop)
        layout.addWidget(hint_label("The copy has the report and the CSV and JSON files of its tests. Off: they "
                                    "stay in the app's folder only."))
        layout.addStretch(1)


class LogsPage(QWidget):
    """Clean up logs: the main window runs the cleanup (cleanup.clean_up)."""

    cleanup_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addLayout(_heading("Logs & history", LOGS_TEXT))
        layout.addWidget(hint_label("Remove old reports, or all of them and the history to start fresh."))
        row = QHBoxLayout()
        self.button = ActionPill("Clean up", "Old or all logs", "Remove reports older than a month, or all of them "
                                 "and the test history.")
        self.button.clicked.connect(self.cleanup_requested)
        row.addWidget(self.button)
        row.addStretch(1)
        layout.addLayout(row)
        self.busy = hint_label("Not available while tests are running.")
        self.busy.hide()
        layout.addWidget(self.busy)
        layout.addStretch(1)

    def set_running(self, running: bool) -> None:
        self.button.setEnabled(not running)
        self.busy.setVisible(running)


class PrintResultsPage(QWidget):
    print_results_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addLayout(_heading("Print results"))
        layout.addWidget(hint_label("A card with the results, to save as a PNG, copy or show in Explorer."))
        row = QHBoxLayout()
        self.button = ActionPill("Print results", "As a card", "Show the results card, to save, copy or share it.")
        self.button.clicked.connect(self.print_results_requested)
        row.addWidget(self.button)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(1)


def _cross(painter: QPainter, _colour: QColor) -> None:
    """A cross: close."""
    painter.drawLine(QPointF(18, 18), QPointF(46, 46))
    painter.drawLine(QPointF(18, 46), QPointF(46, 18))


class SettingsOverlay(QWidget):
    """Dims the main window and shows the settings in a panel on top; the close symbol, Esc or a click outside
    closes it."""

    cleanup_requested = pyqtSignal()
    print_results_requested = pyqtSignal()
    SECTIONS = ("Privacy", "General", "System overview", "Logs & history", "Print results")

    def __init__(self, settings: AppSettings, parent: QWidget, admin_locked: bool = False,
                 history_provider=lambda: None, reports: Path | None = None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.panel = QFrame(self)
        self.panel.setObjectName("settingsPanel")
        self.panel.setStyleSheet(
            f"#settingsPanel {{ background:palette(window); border:1px solid {ring()}; border-radius:10px; }}")
        outer = QVBoxLayout(self.panel)
        outer.setContentsMargins(16, 10, 10, 16)

        head = QHBoxLayout()
        title = QLabel("Settings")
        title.setStyleSheet(header_font() + "font-size:20px; font-weight:800;")
        head.addWidget(title)
        head.addStretch(1)
        self.close_button = RoundSymbol("Close (Esc)", _cross)
        self.close_button.clicked.connect(self.close_overlay)
        head.addWidget(self.close_button)
        outer.addLayout(head)

        body = QHBoxLayout()
        self.sections = QListWidget()
        self.sections.setFixedWidth(150)
        self.sections.setStyleSheet(
            "QListWidget { outline:0; border:none; background:transparent; }"
            "QListWidget::item { padding:6px; margin:2px 0; border:2px solid transparent; border-radius:6px; }"
            f"QListWidget::item:hover {{ border-color:{OUTLINE}; }}"
            "QListWidget::item:selected { background:transparent; color:palette(text);"
            f" border-color:{OUTLINE}; }}")
        self.sections.addItems(self.SECTIONS)
        self.pages = QStackedWidget()
        self.privacy = PrivacyPage(settings, admin_locked)
        self.pages.addWidget(_scroll(self.privacy))
        self.general = GeneralPage(settings)
        self.pages.addWidget(self.general)
        self.overview = SystemOverviewPage(history_provider, reports)
        self.pages.addWidget(_scroll(self.overview))
        self.logs = LogsPage()
        self.logs.cleanup_requested.connect(self.cleanup_requested)
        self.pages.addWidget(_scroll(self.logs))
        self.print_page = PrintResultsPage()
        self.print_page.print_results_requested.connect(self.print_results_requested)
        self.pages.addWidget(self.print_page)
        self.sections.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.sections.currentRowChanged.connect(self._bold)
        self.sections.currentRowChanged.connect(self._refresh_overview)
        self.sections.setCurrentRow(0)
        body.addWidget(self.sections)
        body.addWidget(self.pages, 1)
        outer.addLayout(body, 1)

        parent.installEventFilter(self)
        self.hide()

    def open(self, section: str | None = None) -> None:
        if section in self.SECTIONS:
            self.sections.setCurrentRow(self.SECTIONS.index(section))
        self._fit()
        self._refresh_overview(self.sections.currentRow())
        self.show()
        self.raise_()
        self.setFocus()

    def close_overlay(self) -> None:
        self.hide()

    def _refresh_overview(self, row: int) -> None:
        # Read only when the page is shown, so it costs nothing the rest of the time.
        if 0 <= row < len(self.SECTIONS) and self.SECTIONS[row] == "System overview":
            self.overview.refresh()

    def set_running(self, running: bool) -> None:
        self.logs.set_running(running)

    def _bold(self, row: int) -> None:
        for i in range(self.sections.count()):
            font = self.sections.item(i).font()
            font.setBold(i == row)
            self.sections.item(i).setFont(font)

    def _fit(self) -> None:
        parent = self.parentWidget()
        self.setGeometry(parent.rect())
        w = min(980, int(parent.width() * 0.8))
        h = min(760, int(parent.height() * 0.88))
        self.panel.setGeometry((parent.width() - w) // 2, (parent.height() - h) // 2, w, h)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt override)
        if obj is self.parentWidget() and event.type() == QEvent.Type.Resize and self.isVisible():
            self._fit()
        return super().eventFilter(obj, event)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        QPainter(self).fillRect(self.rect(), QColor(0, 0, 0, 120))

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt override)
        if not self.panel.geometry().contains(event.position().toPoint()):
            self.close_overlay()
        event.accept()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 (Qt override)
        if event.key() == Qt.Key.Key_Escape:
            self.close_overlay()
        else:
            super().keyPressEvent(event)
