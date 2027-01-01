# SPDX-License-Identifier: GPL-3.0-or-later
"""The stored preferences and the dialog that shows them, from the window's menu.

Bazzite's sudo setting is Windows' administrator's rights here: the engine runs elevated, with one Windows prompt per
run, or with the window's own rights. Its "Forget sudo authentication" has no Windows counterpart: Windows asks again
at every run."""

from __future__ import annotations

from PyQt6.QtCore import QObject, Qt
from PyQt6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QGridLayout, QLabel, QVBoxLayout, QWidget

from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import design, popups
from bc250_core.platform import private
from bc250_core.settings import SettingsStore
from bc250_core.theme import muted
from bc250_core.widgets import current_theme

from . import INFO, dialogs
from .cleanup import DESKTOP_NAME
from .runner import reports_dir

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
    """What stays on this computer and what a test sends, behind the dialog's Privacy button."""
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


ROWS = (
    # key, the box, the line under it
    ("privacy/keep_history", "Keep a test history",
     "The counts and the tests' colors then show again after a restart."),
    ("privacy/run_as_admin", "Run the tests as administrator",
     "Windows asks for approval once per run. When off, it asks nothing and some tests read less."),
    ("privacy/store_system_details", "Store system details in the history",
     "The Windows build, driver, BIOS and CPU mitigation state. Off also removes them from earlier runs."),
    ("general/notify", "Notify me after a long run",
     "When a run of 1 minute or more finishes while you are in another window."),
    ("privacy/mask_logs", "Mask personal data in the saved reports",
     "Names, serial numbers and addresses. The window and the Desktop copies still show everything."),
    ("run/copy_to_desktop", "Copy the reports to the Desktop",
     f"To {DESKTOP_NAME}, after each run, with the CSV and JSON files of its tests."),
)
LOCKED = "Off for this session. The app was started with --no-admin."


class SettingsDialog(QDialog):
    """A change is kept at once. *admin_locked*: the app started with --no-admin, so the tests run without an
    administrator's rights this session, and the stored setting stays."""

    def __init__(self, settings: AppSettings, parent: QWidget | None = None, admin_locked: bool = False) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        layout, grid = QVBoxLayout(self), QGridLayout()
        grid.setHorizontalSpacing(popups.px(40))
        grid.setVerticalSpacing(popups.px(design.ROW_GAP))
        self.boxes: dict[str, QCheckBox] = {}
        for number, (key, text, facts) in enumerate(ROWS):
            box, line = QCheckBox(text), QLabel(facts)
            box.setChecked(settings.get(key))
            line.setWordWrap(True)
            line.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            line.setStyleSheet(f"font-size:{popups.px(design.POPUP_CAPTION)}px; color:{muted(current_theme())}; "
                               f"padding-left:{popups.px(76)}px;")
            line.ensurePolished()
            line.setMinimumHeight(2 * line.fontMetrics().lineSpacing() + popups.px(4))      # Qt gives one line too few
            box.setMinimumHeight(popups.px(design.POPUP_ROW))
            if key == "privacy/run_as_admin" and admin_locked:
                box.setChecked(False)
                box.setEnabled(False)
                line.setText(LOCKED)
            else:
                box.toggled.connect(lambda on, key=key: settings.set(key, on))
            place = QVBoxLayout()
            place.setSpacing(0)
            place.addWidget(box)
            place.addWidget(line)
            place.addStretch(1)
            grid.addLayout(place, number // 2, number % 2)
            self.boxes[key] = box
        for column in (0, 1):
            grid.setColumnStretch(column, 1)
        layout.addLayout(grid)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.privacy = buttons.addButton("Privacy", QDialogButtonBox.ButtonRole.ActionRole)
        self.privacy.clicked.connect(lambda: dialogs.show(dialogs.TextDialog("Privacy", privacy_text(), self)))
        buttons.rejected.connect(self.accept)
        layout.addWidget(buttons)
