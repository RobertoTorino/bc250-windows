# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings, opened from the window's menu, in two columns so that they fit on one screen."""

from __future__ import annotations

from dataclasses import fields

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from bc250_core import applog, gaming
from bc250_core.full import design, popups
from bc250_core.theme import ring
from bc250_core.widgets import accent, current_theme

from .app_logging import get_logger, set_log_level
from .common import PlainMessageBox
from .settings import LOG_LEVELS, OVERWRITE_MODES, AppSettings, SizeFormat, apply_settings, current_settings


def _style() -> str:
    """The fields in the look of popups.py, a little smaller than its text, so that all of them fit."""
    theme, px = current_theme(), popups.px
    font, high = px(design.POPUP_CAPTION), px(44)
    edge = f"border:2px solid {ring(theme)}; background:{theme.window}; color:{theme.text};"
    return (f"QLabel, QCheckBox, QLineEdit, QComboBox, QSpinBox, QPushButton {{ font-size:{font}px; }}"
            f"QLineEdit, QComboBox, QSpinBox {{ {edge} border-radius:{px(8)}px; min-height:{high}px; "
            f"padding:0 {px(12)}px; }}"
            f"QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color:{accent()}; }}"
            f"QComboBox::drop-down {{ border:none; width:{px(34)}px; }}"
            f"QComboBox::down-arrow {{ image:url({gaming.ARROW}); width:{px(18)}px; }}"
            f"QComboBox QAbstractItemView {{ font-size:{font}px; background:{theme.alt}; color:{theme.text}; "
            f"selection-background-color:{accent()}; selection-color:{theme.accent_text}; }}"
            "QSpinBox::up-button, QSpinBox::down-button { width:0; border:none; }"
            f"QPushButton {{ min-width:{px(110)}px; min-height:{high}px; padding:0 {px(12)}px; }}")


class SettingsDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        settings = current_settings()
        self.local_folder = QLineEdit(settings.default_local_folder)
        self.local_folder.setPlaceholderText("Home folder")
        self.local_folder.setMinimumWidth(popups.px(280))
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse)
        self.timeout = QSpinBox()
        self.timeout.setRange(1, 300)
        self.timeout.setSuffix(" s")
        self.timeout.setValue(settings.connection_timeout)
        self.log_level = QComboBox()
        self.log_level.addItems(LOG_LEVELS)
        self.log_level.setCurrentText(settings.log_level)

        self.logging_max_mb = QSpinBox()
        self.logging_max_mb.setRange(1, 100)
        self.logging_max_mb.setSuffix(" MB")
        self.logging_max_mb.setValue(settings.logging_max_mb)
        self.logging_max_mb.setToolTip(
            "When the log reaches this size, the app starts a new one. It keeps 3 old logs."
        )

        self.overwrite = QComboBox()
        for mode, label in zip(
            OVERWRITE_MODES, ("Ask", "Overwrite", "Skip"), strict=True
        ):
            self.overwrite.addItem(label, mode)
        self.overwrite.setCurrentIndex(OVERWRITE_MODES.index(settings.overwrite_mode))
        self.speed_limit = QSpinBox()
        self.speed_limit.setRange(0, 10_000_000)
        self.speed_limit.setSuffix(" KB/s")
        self.speed_limit.setSpecialValueText("Unlimited")
        self.speed_limit.setValue(settings.speed_limit_kbps)
        self.keepalive = QSpinBox()
        self.keepalive.setRange(1, 300)
        self.keepalive.setSuffix(" s")
        self.keepalive.setValue(settings.keepalive_interval)

        self.reconnect_count = QSpinBox()
        self.reconnect_count.setRange(0, 10)
        self.reconnect_count.setValue(settings.reconnect_count)
        self.reconnect_count.setToolTip("How many times the app tries again after a failed connection. "
                                        "With 0, it does not try again.")

        self.reconnect_delay = QSpinBox()
        self.reconnect_delay.setRange(1, 60)
        self.reconnect_delay.setSuffix(" s")
        self.reconnect_delay.setValue(settings.reconnect_delay)
        self.reconnect_delay.setToolTip("How long the app waits before it tries again")

        self.hidden_files = QCheckBox("Show hidden files")
        self.hidden_files.setChecked(settings.view_hidden_files)

        self.size_format = QComboBox()
        self.size_format.addItems(("Auto (1024-based)", "Binary (1024-based)", "Decimal (1000-based)"))
        size_format_map = {"auto": 0, "binary": 1, "decimal": 2}
        self.size_format.setCurrentIndex(size_format_map.get(settings.size_format.format, 0))

        self.size_decimal = QSpinBox()
        self.size_decimal.setRange(0, 3)
        self.size_decimal.setValue(settings.size_format.decimal_places)

        self.size_separator = QCheckBox("Separator between thousands")
        self.size_separator.setChecked(settings.size_format.thousands_separator)

        self.sound_on_complete = QCheckBox("Beep when a transfer is done")
        self.sound_on_complete.setChecked(settings.sound_on_transfer_complete)

        self.filter_invalid_chars = QCheckBox("Replace characters that Windows refuses")
        self.filter_invalid_chars.setChecked(settings.filter_invalid_chars)
        self.filter_invalid_chars.setToolTip(
            "When you download a folder, this replaces : ? < > | * \" in the names inside it."
        )
        self.char_replacement = QLineEdit(settings.invalid_char_replacement)
        self.char_replacement.setMaxLength(1)
        self.char_replacement.setMaximumWidth(popups.px(70))
        self.char_replacement.setToolTip("The one character that replaces them")

        self.sftp_compression = QCheckBox("Compress what is sent")
        self.sftp_compression.setChecked(settings.sftp_compression)
        self.sftp_compression.setToolTip(
            "Uses zlib compression on the connection. This can make transfers faster, especially on a slow network."
        )

        self.queue_autoclear = QCheckBox("Take done transfers off the list")
        self.queue_autoclear.setChecked(settings.queue_autoclear)
        self.queue_autoclear.setToolTip(
            "Removes each transfer from the list when it is done"
        )

        self.preserve_timestamps = QCheckBox("Keep the time a file was changed")
        self.preserve_timestamps.setChecked(settings.preserve_timestamps)
        self.preserve_timestamps.setToolTip(
            "Gives a downloaded file the modification time it has on the server"
        )

        self.date_format = QComboBox()
        self.date_format.addItems(("YYYY-MM-DD", "MM/DD/YYYY", "DD/MM/YYYY"))
        self.date_format.setCurrentText(settings.date_format)
        self.date_format.setToolTip("How the lists show the date a file was changed")

        self.time_format = QComboBox()
        self.time_format.addItems(("HH:MM:SS", "HH:MM"))
        self.time_format.setCurrentText(settings.time_format)
        self.time_format.setToolTip("How the lists show the time a file was changed")

        folder_row = QHBoxLayout()
        folder_row.addWidget(self.local_folder, 1)
        folder_row.addWidget(browse)
        replacement_row = QHBoxLayout()
        replacement_row.addWidget(self.char_replacement)
        replacement_row.addStretch()
        body = QWidget()                    # its own style: the dialog's belongs to popups.py
        body.setStyleSheet(_style())
        halves = QHBoxLayout(body)
        halves.setContentsMargins(0, 0, 0, 0)
        halves.setSpacing(popups.px(56))
        for lines in ((("Folder at the start", folder_row), ("If a file exists", self.overwrite),
                       ("Speed limit", self.speed_limit), ("Connection timeout", self.timeout),
                       ("Keep-alive", self.keepalive), ("Tries to reconnect", self.reconnect_count),
                       ("Time between tries", self.reconnect_delay), ("File sizes", self.size_format),
                       ("Decimals", self.size_decimal), ("Dates", self.date_format), ("Times", self.time_format)),
                      ((None, self.hidden_files), (None, self.size_separator), (None, self.sound_on_complete),
                       (None, self.sftp_compression), (None, self.queue_autoclear), (None, self.preserve_timestamps),
                       (None, self.filter_invalid_chars), ("In their place", replacement_row),
                       ("Log level", self.log_level), ("Largest log", self.logging_max_mb))):
            form = QFormLayout()
            form.setVerticalSpacing(popups.px(10))
            form.setHorizontalSpacing(popups.px(24))
            form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            for label, field in lines:
                if label is None:
                    form.addRow(field)
                else:
                    form.addRow(label, field)
            halves.addLayout(form, 1)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(body)
        layout.addWidget(buttons)

    def _browse(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "Folder at the start", self.local_folder.text()
        )
        if folder:
            self.local_folder.setText(folder)

    def _save(self) -> None:
        size_format_map = {0: "auto", 1: "binary", 2: "decimal"}

        # Validate replacement character
        replacement = self.char_replacement.text().strip()
        if not replacement:
            replacement = "_"

        new = AppSettings(
            self.local_folder.text().strip(),
            self.timeout.value(),
            self.log_level.currentText(),
            self.overwrite.currentData(),
            self.speed_limit.value(),
            self.keepalive.value(),
            self.reconnect_count.value(),
            self.reconnect_delay.value(),
            self.hidden_files.isChecked(),
            SizeFormat(
                format=size_format_map.get(self.size_format.currentIndex(), "auto"),
                thousands_separator=self.size_separator.isChecked(),
                decimal_places=self.size_decimal.value(),
            ),
            self.sound_on_complete.isChecked(),
            self.filter_invalid_chars.isChecked(),
            replacement,
            self.sftp_compression.isChecked(),
            self.queue_autoclear.isChecked(),
            self.preserve_timestamps.isChecked(),
            self.date_format.currentText(),
            self.time_format.currentText(),
            self.logging_max_mb.value(),
        )
        before = current_settings()
        try:
            apply_settings(new)
        except (OSError, ValueError) as error:
            get_logger().error("Could not save settings: %s", error)
            PlainMessageBox.critical(self, "Could not save settings", str(error))
            return
        set_log_level(new.log_level)
        for item in fields(new):
            value = getattr(new, item.name)
            if value != getattr(before, item.name):     # a folder is the user's own: only that it changed
                shown = "" if item.name == "default_local_folder" else f": {value}"
                applog.change(f"{item.name.replace('_', ' ').capitalize()}{shown}")
        self.accept()
