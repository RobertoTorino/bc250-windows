# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, in core's full-screen template, with two pages (owner, 22-12-2026):

  Drive  the chosen drive's health, free space, size, hours, days, power cycles, data read and written, firmware and
         number in Windows. Under them a button per drive, the serial (hidden until asked for) and the maker's
         firmware page, a click away. The text below says what the drive reports.
  Speed  the interface, the link now and the most the board's port carries, then the maker's rated speeds (rated.py)
         beside the speeds measured in this board (speedtest.py), so it shows whether the board holds the drive back.

The reading and the measuring run off the GUI thread: Windows may wake a sleeping drive first. The window reads the
drives when it opens and when Refresh is chosen, never by itself.
The camera saves the window with the values it shows as a PNG in the Pictures folder; the serial is never in it."""

from __future__ import annotations

import datetime
import logging
import shutil
import threading
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QObject, QStandardPaths, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QGridLayout, QLabel, QPlainTextEdit, QVBoxLayout, QWidget,
)

from bc250_core import applog
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, Output, Page, PagedWindow, StateButton, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import open_path, show_in_folder
from bc250_core.theme import STATE_COLORS
from bc250_core.widgets import about, accent

from . import APP_NAME, INFO, __version__, smart, speedtest

WARN = STATE_COLORS["warn"]
WIKI_URL = f"{SUITE_MANUAL_URL}apps/ssd/"
SLOTS = 3                               # drives with a button of their own; with more, one button steps through them
ABOUT = ("SSD Check reads NVMe drives only. Windows gives a SATA drive's values to an administrator only.<br><br>"
         "<b>Health</b> shows how much of its rated life the drive has left, by the drive's own count.<br><b>Power "
         "cycles</b> shows how often the drive was turned on. <b>Power-on hours</b> shows how long it has run in all."
         "<br><b>Board link</b> is the fastest link the board's port offers. Its frame is orange when that is less "
         "than the drive can do.<br><b>Rated</b> is the maker's speed. <b>Measured</b> is the speed the drive reaches "
         "in this board.<br><br>"
         f"<a href='{WIKI_URL}'>Win SSD Check in the wiki</a><br><br>License: GPL-3.0-or-later.")
WARNINGS = {"spare": "little spare space left", "temperature": "too hot or too cold", "degraded": "less reliable",
            "readonly": "read-only", "volatile_mem": "its backup power failed", "pmr_readonly": "read-only",
            "failing": "SMART says the drive is failing"}
NONE = "—"


class _Speed(QObject):
    """speedtest.measure() in a thread of its own; done carries the drive's path and (read, write) or the error's
    text."""

    done = pyqtSignal(str, object)

    def __init__(self, path: str, folder: Path):
        super().__init__()
        self.path, self.folder = path, folder

    def start(self) -> None:
        threading.Thread(target=self._measure, daemon=True).start()

    def _measure(self) -> None:
        try:
            self.done.emit(self.path, speedtest.measure(self.folder))
        except speedtest.SpeedError as exc:
            self.done.emit(self.path, str(exc))


class _Reader(QObject):
    """smart.read_drives() in a thread of its own; done carries the drives or the error's text."""

    done = pyqtSignal(object)

    def __init__(self, source: smart.Source | None):
        super().__init__()
        self.source = source

    def start(self) -> None:
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        try:
            self.done.emit(smart.read_drives(self.source))
        except smart.SmartError as exc:
            self.done.emit(str(exc))


def thousands(number: int) -> str:
    return f"{number:,}"


def pictures() -> Path:
    """The user's Pictures folder (Windows' known folder), the app's folder in it."""
    return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)) / APP_NAME


def screenshot_path(folder: Path, now: datetime.datetime | None = None) -> Path:
    """A PNG in *folder* named after the app and the time ("BC-250 SSD Check 2026-11-05 18-04-09.png"), not one there
    already: two in one second get (2), (3) and so on."""
    stem = f"{APP_NAME} {(now or datetime.datetime.now()):%Y-%m-%d %H-%M-%S}"
    path, n = folder / f"{stem}.png", 1
    while path.exists():
        n += 1
        path = folder / f"{stem} ({n}).png"
    return path


class SerialDialog(QDialog):
    """The serial number, selectable to copy. It is personal data: shown only when asked for, and never logged."""

    def __init__(self, number: int, serial: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Serial number of drive {number}")
        self.serial = QLabel(serial)
        self.serial.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        copy = buttons.addButton("Copy", QDialogButtonBox.ButtonRole.ActionRole)
        copy.setAutoDefault(False)
        copy.clicked.connect(lambda: QApplication.clipboard().setText(serial))
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.serial)
        layout.addWidget(buttons)
        buttons.button(QDialogButtonBox.StandardButton.Close).setFocus()


class MainWindow(PagedWindow):
    FULL_WIDTH = 1880                   # five boxes beside each other

    def __init__(self, source: smart.Source | None = None, threaded: bool = True, data: Path | None = None,
                 pictures_: Path | None = None, usage=shutil.disk_usage,
                 ask: Callable[[QDialog], int] = popups.ask) -> None:
        super().__init__(INFO, WIKI_URL)
        self.source, self.threaded = source, threaded         # where the answers come from: Windows, or tests'
        self.usage = usage                                      # reads a volume's free space; tests set it
        self.data = data                                        # where the speed test prefers to write; tests set it
        self.pictures = pictures_                               # where the camera saves (default pictures()); tests set it
        self.ask = ask                                          # shows a dialog; tests set it
        self.measured: dict[str, tuple[float, float]] = {}     # drive path: its measured (read, write)
        self.failed: dict[str, str] = {}                        # drive path: why its last measurement failed
        self.speed_test: _Speed | None = None                   # kept alive until its thread reports
        self.drives: list[smart.Drive] = []
        self.chosen = 0                                         # the drive shown, by its place in drives
        self.problem = ""                                       # why there is no drive to show
        self.readers: list[_Reader] = []        # kept alive until their thread reports
        self._build()
        self.refresh()

    def _build(self) -> None:
        self.health_box, self.free_box, self.size_box = ValueBox("Health"), ValueBox("Free space"), ValueBox("Size")
        self.hours_box, self.days_box = ValueBox("Power-on hours"), ValueBox("Power-on days")
        self.cycles_box, self.read_box = ValueBox("Power cycles"), ValueBox("Host reads")
        self.written_box, self.firmware_box = ValueBox("Host writes"), ValueBox("Firmware")
        self.device_box = ValueBox("In Windows")
        self.drive_buttons = [StateButton(f"Drive {number + 1}", "") for number in range(SLOTS)]
        for number, button in enumerate(self.drive_buttons):
            button.clicked.connect(lambda _checked=False, number=number: self.press_drive(number))
        self.serial_button = ActionButton("Show serial", "Hidden until you choose it", "The drive's serial number")
        self.serial_button.clicked.connect(lambda: self.show_serial())
        # Windows has no firmware catalog: the maker's firmware page, a click away (owner, 07-12-2026)
        self.firmware_button = ActionButton("Firmware page", NONE)
        self.firmware_button.clicked.connect(lambda: self.open_firmware_page())
        self.state = self._text()
        drive = rows([self.health_box, self.free_box, self.size_box, self.hours_box, self.days_box],
                     [self.cycles_box, self.read_box, self.written_box, self.firmware_box, self.device_box],
                     [*self.drive_buttons, self.serial_button, self.firmware_button], rest=self.state)
        self.grid = drive.findChild(QGridLayout) or drive.layout().itemAt(0).layout()

        self.interface_box, self.speed_box = ValueBox("Interface"), ValueBox("Link now")
        self.board_box, self.most_box = ValueBox("Board link"), ValueBox("Board at most, MB/s")
        self.rated_read_box, self.rated_write_box = ValueBox("Rated read, MB/s"), ValueBox("Rated write, MB/s")
        self.measured_read_box = ValueBox("Measured read, MB/s")
        self.measured_write_box = ValueBox("Measured write, MB/s")
        self.measure_button = ActionButton("Measure speed", "With a 1 GB test file")
        self.measure_button.clicked.connect(lambda: self.measure())
        self.verdict = self._text()
        speed = rows([self.interface_box, self.speed_box, self.board_box, self.most_box],
                     [self.rated_read_box, self.measured_read_box, self.rated_write_box, self.measured_write_box],
                     [self.measure_button], rest=self.verdict)
        self.boxes = [*drive.findChildren(ValueBox), *speed.findChildren(ValueBox)]
        self.refresh_buttons: list[SymbolButton] = []
        self.shot_buttons: list[SymbolButton] = []
        self.set_pages(Page("Drive", self._symbols(), drive, "The app only reads the drive's own values."),
                       Page("Speed", self._symbols(), speed, "Measure with no game running."))

    @staticmethod
    def _text() -> Output:
        text = Output()
        text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        text.setMinimumHeight(1)                # it gives way first in a low window
        return text

    def _symbols(self) -> list[QWidget]:
        """Refresh, the camera and the i: both pages have them."""
        refresh, shot = SymbolButton(glyphs.refresh, "Read the drives again"), SymbolButton(
            glyphs.camera, "Save the window as a PNG in your Pictures folder, without the serial")
        refresh.clicked.connect(lambda: self.refresh())
        shot.clicked.connect(lambda: self.screenshot())
        self.refresh_buttons.append(refresh)
        self.shot_buttons.append(shot)
        return [refresh, shot, InfoSymbol(about(APP_NAME, __version__, ABOUT))]

    # --- Reading ----------------------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Reads the drives again; the window follows when Windows has answered."""
        if self.readers:
            return
        self.say("Reading the drives…")
        reader = _Reader(self.source)
        reader.done.connect(self._read)
        self.readers.append(reader)
        if self.threaded:
            reader.start()
        else:
            reader._read()

    def _read(self, result) -> None:
        self.readers = []
        self.say("")
        before = self.current()
        self.drives = result if isinstance(result, list) else []
        self.chosen = next((i for i, d in enumerate(self.drives) if before and d.path == before.path), 0)
        if isinstance(result, str):
            self.problem = f"The drives could not be read. {result}"
        else:
            self.problem = "" if self.drives else "No NVMe drive found. SSD Check reads NVMe drives only."
        for drive in self.drives:                       # never the serial
            health = "no health value" if drive.health is None else f"health {drive.health} %"
            applog.result(f"Drive read: {drive.model or 'Unknown drive'}, {health}",
                          logging.WARNING if drive.warnings or drive.health == 0 else logging.INFO)
        if self.problem:
            applog.result(self.problem, logging.ERROR if isinstance(result, str) else logging.INFO)
        self.show_drive()

    def current(self) -> smart.Drive | None:
        return self.drives[self.chosen] if self.chosen < len(self.drives) else None

    # --- The drive --------------------------------------------------------------------------------------------

    def press_drive(self, number: int) -> None:
        """A drive's button shows that drive. With more drives than buttons the one button goes to the next."""
        self.chosen = number if len(self.drives) <= SLOTS else (self.chosen + 1) % len(self.drives)
        self.show_drive()

    def show_buttons(self) -> None:
        """A button per drive, and the drive's actions right behind the last one."""
        one = len(self.drives) > SLOTS
        used = 1 if one else len(self.drives)
        for number, button in enumerate(self.drive_buttons):
            button.setVisible(number < used)
            if number >= used:
                continue
            drive = self.drives[self.chosen if one else number]
            button.setText(f"Drive {self.chosen + 1} of {len(self.drives)}" if one else f"Drive {number + 1}")
            button.setToolTip("Show the next drive" if one else drive.model)
            shown = one or number == self.chosen
            button.show_state(drive.model or "Unknown drive", accent() if shown and len(self.drives) > 1 else None)
        for place, button in enumerate((self.serial_button, self.firmware_button)):
            self.grid.removeWidget(button)
            self.grid.addWidget(button, 2, used + place)

    def show_drive(self) -> None:
        self.show_buttons()
        drive = self.current()
        self.serial_button.setEnabled(drive is not None and bool(drive.serial))
        self.firmware_button.setEnabled(drive is not None and bool(drive.firmware_url))
        if drive is None:
            for box in self.boxes:
                box.set_value(NONE)
            self.measure_button.setEnabled(False)
            self.state.set_text(self.problem)
            self.verdict.set_text(self.problem)
            return
        if drive.health is None:
            self.health_box.set_value(NONE, "Windows did not give the drive's health log")
        else:
            # 0: the rated endurance is used up; the drive may still work, but keep a backup
            self.health_box.set_value(f"{drive.health} %", f"From {drive.health_source}",
                                      WARN if drive.warnings or drive.health == 0 else None)
        self.show_free_space(drive)
        self.size_box.set_value(smart.size_text(drive.size) if drive.size else NONE)
        years = "" if drive.hours is None else f"About {drive.hours / 8766:.1f} years"
        self.hours_box.set_value(self._number(drive.hours), years)
        # full days only (owner, 05-11-2026): a day the drive has not finished yet does not count
        self.days_box.set_value(self._number(None if drive.hours is None else drive.hours // 24), years)
        self.cycles_box.set_value(self._number(drive.power_cycles))
        for box, amount in ((self.read_box, drive.data_read), (self.written_box, drive.data_written)):
            box.set_value(NONE if amount is None else smart.size_text(amount))
        self.firmware_box.set_value(drive.firmware or NONE)
        self.device_box.set_value(drive.device or NONE, drive.path)
        self.show_firmware_page(drive)
        self.state.set_text(self.state_text(drive))
        self.show_speeds(drive)

    @staticmethod
    def _number(number: int | None) -> str:
        return NONE if number is None else thousands(number)

    @staticmethod
    def state_text(drive: smart.Drive) -> str:
        """What the drive reports, in words."""
        if drive.warnings:
            said = ", ".join(WARNINGS.get(w, w) for w in drive.warnings)
            text = f"The drive reports a problem: {said}. Back up what you want to keep."
        elif drive.error:
            text = f"Partly read. {drive.error}"
        elif drive.health is None:
            text = "The drive reports no health."
        elif drive.health == 0:
            text = "The drive's rated life is used up. The drive may still work, but keep a backup."
        else:
            text = "No problems reported by the drive."
        read = f"\nRead at {datetime.datetime.fromtimestamp(drive.updated):%d-%m-%Y %H:%M}." if drive.updated else ""
        return text + read

    def show_free_space(self, drive: smart.Drive) -> None:
        """The free space of the drive's mounted volumes, each counted once; the tooltip names no mount path (a
        folder's holds the user name)."""
        space = smart.free_space(drive.file_systems, self.usage)
        if space is None:
            self.free_box.set_value(NONE, "The drive has no drive letter or folder that Windows can read")
            return
        free, total = space
        count = len(drive.file_systems)
        self.free_box.set_value(smart.size_text(free), f"{smart.size_text(free)} free of {smart.size_text(total)}, on "
                                f"{count} mounted volume{'s' if count != 1 else ''}")

    def show_firmware_page(self, drive: smart.Drive) -> None:
        if drive.maker:
            caption = drive.maker
            tip = f"Opens {drive.maker}'s firmware page. Compare its newest firmware with the Firmware box"
        else:
            caption = "Search the web"
            tip = "SSD Check knows no firmware page of this maker. Opens a web search for the drive's firmware instead"
        self.firmware_button.caption = caption
        self.firmware_button.setAccessibleName(f"{self.firmware_button.text()}, {caption}")
        self.firmware_button.setToolTip(tip)
        self.firmware_button.update()

    def open_firmware_page(self) -> None:
        """The maker's firmware page, or a web search for the drive's firmware, in the browser."""
        drive = self.current()
        if drive is not None and drive.firmware_url:
            applog.action("Firmware page")
            open_path(drive.firmware_url)

    def show_serial(self) -> None:
        drive = self.current()
        if drive is not None and drive.serial:
            applog.action("Show serial")                # that it was shown, never the number
            dialog = SerialDialog(self.chosen + 1, drive.serial, self)
            self.ask(dialog)
            dialog.deleteLater()                # the serial does not stay in the window

    # --- The speed --------------------------------------------------------------------------------------------

    def show_speeds(self, drive: smart.Drive) -> None:
        self.interface_box.set_value(drive.interface or NONE)
        self.speed_box.set_value(drive.speed or NONE, f"{drive.speed_tip}." if drive.speed_tip else "")
        held = smart.held_back(drive)
        unknown = "" if drive.board_link else "Windows does not report the link of the port the drive sits in"
        self.board_box.set_value(drive.board_link or NONE, unknown, WARN if held else None)
        self.most_box.set_value(self._number(drive.board_mbps or None), unknown)
        for box, rated in ((self.rated_read_box, drive.rated_read), (self.rated_write_box, drive.rated_write)):
            box.set_value("Unknown" if rated is None else thousands(rated))
        self.show_measured(drive)

    def test_folder(self, drive: smart.Drive) -> Path | None:
        return speedtest.folder_for(drive.mounts, self.data)

    def show_measured(self, drive: smart.Drive) -> None:
        folder, busy = self.test_folder(drive), self.speed_test is not None
        self.measure_button.setEnabled(folder is not None and not busy)
        speeds = self.measured.get(drive.path, (None, None))
        for box, speed in zip((self.measured_read_box, self.measured_write_box), speeds, strict=True):
            box.set_value(NONE if speed is None else f"{speed:,.0f}")
        self.verdict.set_text("\n".join(self.speed_lines(drive, folder, busy)))

    def speed_lines(self, drive: smart.Drive, folder: Path | None, busy: bool) -> list[str]:
        """What the values above come down to, then what the measurement does or needs."""
        held, lines = smart.held_back(drive), []
        if held is not None:
            lines.append("The board's port holds this drive back." if held else
                         "The board's port is fast enough for this drive.")
        elif not drive.board_link:
            lines.append("Windows does not report the link of the port this drive sits in.")
        if drive.rated_read is None:
            most = f" Its fastest link carries about {drive.drive_mbps:,} MB/s." if drive.drive_mbps else ""
            lines.append(f"This drive is not in the list of rated speeds.{most}")
        if busy:
            lines.append("Measuring: writing a test file and reading it back…")
        elif drive.path in self.failed:
            lines.append(f"The measurement failed. {self.failed[drive.path]}")
        elif folder is None:
            lines.append("To measure, the drive needs " + ("a folder you can write to." if drive.mounts else
                                                           "a drive letter or a folder."))
        elif drive.path not in self.measured:
            lines.append("Measure speed writes a test file of about 1 GB to the drive, reads it back and deletes it.")
        return lines

    def measure(self) -> None:
        """The chosen drive's read and write speed in this board, off the GUI thread."""
        drive = self.current()
        folder = self.test_folder(drive) if drive else None
        if drive is None or folder is None or self.speed_test is not None:
            return
        applog.action(f"Measure speed: {drive.model or 'Unknown drive'}")
        self.failed.pop(drive.path, None)
        self.speed_test = _Speed(drive.path, folder)
        self.speed_test.done.connect(self._measured)        # a bound method: queued to the GUI thread
        self.show_measured(drive)
        if self.threaded:
            self.speed_test.start()
        else:
            self.speed_test._measure()

    def _measured(self, path: str, result) -> None:
        self.speed_test = None
        if isinstance(result, tuple):
            self.measured[path] = result
            applog.result(f"Measured: read {result[0]:,.0f} MB/s, write {result[1]:,.0f} MB/s")
        else:
            self.measured.pop(path, None)
            self.failed[path] = result
            applog.result(f"The measurement failed. {result}", logging.ERROR)
        drive = self.current()
        if drive is not None:
            self.show_measured(drive)

    # --- The camera -------------------------------------------------------------------------------------------

    def screenshot(self) -> None:
        """The window as it shows now, saved as a PNG in the Pictures folder. The serial has a dialog of its own, so
        it is never in the picture. The line at the bottom says where the file went, and the Explorer shows it
        (owner, 06-11-2026)."""
        self.say("")                                    # the last one's line stays out of the picture
        path = screenshot_path(self.pictures or pictures())
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            saved = self.grab().save(str(path), "PNG")
        except OSError as error:
            applog.result(f"The app could not use the Pictures folder. {error}", logging.ERROR)
            saved = False
        if saved:
            self.say(f"Saved: {path.name}")
            show_in_folder(path)
        else:
            self.say("The screenshot could not be saved", logging.ERROR)
