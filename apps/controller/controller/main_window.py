# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, in core's full-screen template, with three pages (owner, 22-12-2026):

  Controller  the model, the connection, the battery, the input reports a second and when an unused controller goes off.
              Below them the drawing, which follows the controller, and the buttons for the light bar, the vibration
              test, switching off, the specifications and the introduction. Without a controller it says how to connect
              one. With two or more connected each has a button of its own above the boxes.
  Firmware    the installed and the latest firmware, the update, and what the app has to say about it.
  Profiles    the DualSense Edge's four profiles, with a drawing that lights what the chosen one changes.

Every second it asks Windows for the controllers; it reads a controller's firmware report and profiles once each time
one appears. Each controller's input reports are read in a thread, for the drawing and the battery, and not while
another window, such as the game, has the focus. The update runs in its own thread; the window shows how far it is."""

from __future__ import annotations

import dataclasses
import logging
import math
import time
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QColorDialog, QDialog, QFileDialog, QGridLayout, QPlainTextEdit, QStackedWidget,
                             QVBoxLayout, QWidget)

from bc250_core import applog, dualsense as controller, hid, window_title
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.dualsense import Controller, FirmwareInfo
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, Output, Page, PagedWindow, StateButton, ValueBox
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import private
from bc250_core.theme import STATE_COLORS
from bc250_core.updates import UpdateChecker, failure_text
from bc250_core.widgets import about, accent

from . import (APP_NAME, INFO, __version__, bluetooth, feedback, firmware, idle, inputs, profiles, updater)
from .drawing import ControllerView
from .editor import ProfileEditor
from .pages import CONNECT, InfoDialog, IntroDialog, message, profile_caption, profile_text, profile_word
from .settings import ControlSettings

INTERVAL_MS = 1000
AWAY_MS = 10000                     # the same while another window has the focus
CHECK_AGE_S = 24 * 3600             # the window asks Sony's server again after a day
RETURN_S = 15.0                     # after an update the controller restarts: the page waits this long for it
INPUT_MS = 30                       # the drawing asks the reader for the newest input this often
PROFILE_MS = 250                    # and the Profiles page, which only shows the profile in use
CONTROLLER, FIRMWARE, PROFILES = range(3)       # the pages
CHOICES = 8                         # controllers with a button of their own
LOW = 20                            # % from which the battery's box is orange
NONE = "—"
WARN = STATE_COLORS["warn"]
WIKI_URL = f"{SUITE_MANUAL_URL}apps/controller/"
# The light bar's colors to choose from; Off saves the battery.
LIGHT_COLOURS = (("Blue", "#0050ff"), ("Red", "#ff2020"), ("Green", "#10d040"), ("Purple", "#a020f0"),
                 ("White", "#ffffff"), ("Off", "#000000"))
# The boxes' short names; the full ones are in their tooltips.
SHORT_NAMES = {0x0CE6: "DualSense", 0x0DF2: "Edge"}
SHORT_CONNECTIONS = {"usb": "USB", "bluetooth": "Bluetooth"}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HINTS = ("Press a button or move a stick. The drawing follows.", "The update needs the USB cable.",
         "Changing a profile needs the USB cable. The app saves a backup first.")
SIGNATURE = "The controller checks the firmware's signature before it takes it."
ABOUT = ("For the DualSense and the DualSense Edge. The firmware comes from Sony's own update server.<br><br>"
         "<b>Reports</b> is how often a second the controller says what is pressed. Steady and high is a good "
         "connection.<br><b>Switches off in</b> counts down while a controller on Bluetooth is not used. Any button, "
         "stick or trigger starts it over.<br><br>"
         "A controller does nothing in this window, because the window shows and tests it. Use the mouse or the arrow "
         f"keys.<br><br><a href='{WIKI_URL}'>Win Controller Manager in the wiki</a><br><br>License: GPL-3.0-or-later.")


def _job(function: Callable, *args) -> Callable[[], object]:
    """A job for UpdateChecker: its result, or the error it raised (a thread must not raise)."""
    def run():
        try:
            return function(*args)
        except (firmware.FirmwareError, updater.UpdateError, OSError, ValueError) as exc:
            return exc
    return run


def _error(exc: Exception) -> str:
    return (exc.strerror or str(exc)) if isinstance(exc, OSError) else str(exc)


def built_on(date: str) -> str:
    """The controller's "Jun 21 2024" as the window writes a date; a date it does not know stays as it is."""
    parts = date.split()
    if len(parts) != 3 or parts[0] not in MONTHS or not parts[1].isdigit():
        return date
    return f"{int(parts[1]):02d}-{MONTHS.index(parts[0]) + 1:02d}-{parts[2]}"


def _text() -> Output:
    text = Output()
    text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
    text.setMinimumHeight(1)                # it gives way first in a low window
    return text


def _write(output: Output, text: str) -> None:
    """Only a new text: the window looks every second, and a selection or the place scrolled to stays."""
    if output.toPlainText() != text:
        output.setPlainText(text)


def _label(button: ActionButton, word: str, caption: str) -> None:
    if (button.text(), button.caption) != (word, caption):
        button.setText(word)
        button.caption = caption
        button.setAccessibleName(f"{word}, {caption}")
        button.update()


def _row(widgets, columns: int = 0) -> QGridLayout:
    """One row of equal places; the template gives a grid the window's spacing."""
    grid = QGridLayout()
    for place, widget in enumerate(widgets):
        grid.addWidget(widget, 0, place)
    for place in range(columns or len(widgets)):
        grid.setColumnStretch(place, 1)
    return grid


def _halves(left: QWidget, right: QWidget) -> QGridLayout:
    grid = _row((left, right))
    grid.setRowStretch(0, 1)
    return grid


class MainWindow(PagedWindow):
    FULL_WIDTH = 1880                   # five boxes beside each other

    def __init__(self, find: Callable[[], list[Controller]] = controller.find,
                 open_device: Callable[[hid.Info], hid.Device] = hid.Device,
                 firmware_home: Path | None = None, get: firmware.Get | None = None,
                 update: Callable[..., None] = updater.update, clock: Callable[[], float] = time.time,
                 open_reader: Callable[[hid.Info], inputs.Reader] = inputs.Reader,
                 address: Callable[[str], str] = bluetooth.address,
                 disconnect: Callable[[str], str] = bluetooth.disconnect,
                 open_rumble: Callable[..., feedback.Rumble] = feedback.Rumble,
                 set_lightbar: Callable[..., None] = feedback.set_lightbar,
                 in_use: Callable[[str], bool] = hid.in_use,
                 monotonic: Callable[[], float] = time.monotonic, idle_state: Path | None = None,
                 idle_running: Callable[[], bool] = idle.running,
                 ask: Callable[[QDialog], int] = popups.ask,
                 confirm: Callable[..., bool] = popups.confirm):
        super().__init__(INFO, WIKI_URL, legend="Enter  Choose    Arrows  Move    Esc  Close")
        self.monotonic = monotonic          # the report rate's clock, and the idle watch's, for its countdown
        self.idle_state = idle_state or idle.state_path()
        self.idle_running = idle_running
        self.rate_mark: tuple[int, float] | None = None     # the reader's count and when, for the report rate
        self.choices = ControlSettings(INFO, self)
        self.find = find
        self.open_device = open_device
        self.firmware_home = firmware_home
        self.get = get or firmware._get
        self.update_firmware = update
        self.clock = clock
        self.open_reader = open_reader
        self.address = address
        self.disconnect_bluetooth = disconnect
        self.in_use = in_use
        self.ask, self.confirm = ask, confirm               # show a dialog, and a question; tests set them
        self.file_checks: dict[Path, tuple[int, str, bool]] = {}    # kept file -> (mtime, SHA-256, known)
        self.open_rumble = open_rumble
        self.set_lightbar = set_lightbar
        self.readers: dict[str, inputs.Reader] = {}     # each controller's input reports, by its node
        self.drawn = False                  # the drawing shows a controller's input
        self.rumble: feedback.Rumble | None = None
        self.light_sequence = 0             # Bluetooth output reports count up
        self.controllers: list[Controller] = []
        self.chosen = ""                    # the node of the controller the window shows
        self.read_key = ""                  # the controller whose reports were read
        self.logged: set[str] | None = None     # the controllers the app's log has
        self.info: FirmwareInfo | None = None
        self.read_problem = ""
        self.profiles: list[profiles.Profile] = []
        self.progress: updater.Progress | None = None
        self.updating = False
        self.outcome = ""                   # how the last check or update ended, on the Firmware page
        self.update_target = 0              # the version the running or last update sends
        self.returning_until = 0.0          # after an update: until then a missing controller is restarting
        self.intro_open = False
        self.chosen_slot = ""               # the profile the user chose; "": the one in use, else the default
        self.active_slot = ""               # the Edge's profile in use, from its input reports

        self.check_job = UpdateChecker(self)
        self.check_job.finished.connect(self._check_done)
        self.check_job.failed.connect(self._check_job_failed)
        self.update_job = UpdateChecker(self)
        self.update_job.finished.connect(self._update_done)
        self.update_job.failed.connect(self._update_job_failed)
        self.input_timer = QTimer(self, interval=INPUT_MS)
        self.input_timer.timeout.connect(self._input_ready)
        self.finder = QTimer(self, interval=INTERVAL_MS)
        self.finder.timeout.connect(self.refresh)
        self.built = False
        self.set_pages(Page("Controller", self._symbols(), self._controller_page(), HINTS[CONTROLLER]),
                       Page("Firmware", self._symbols(), self._firmware_page(), HINTS[FIRMWARE]),
                       Page("Profiles", self._symbols(), self._profiles_page(), HINTS[PROFILES]))
        self.built = True
        self.finder.start()
        self.refresh()
        if self.choices.get("check_at_start") and self._check_is_old():
            self.check_latest()

    # ------------------------------------------------------------------ the pages
    def _symbols(self) -> list[QWidget]:
        again = SymbolButton(glyphs.refresh, "Read the controller again, for example after you changed its profiles on "
                                             "a PS5")
        again.clicked.connect(lambda: self.read_again())
        return [again, InfoSymbol(about(APP_NAME, __version__, ABOUT))]

    @staticmethod
    def _button(word: str, caption: str, action: Callable[[], None], tooltip: str) -> ActionButton:
        button = ActionButton(word, caption, tooltip)
        button.clicked.connect(lambda: action())
        return button

    def _controller_page(self) -> QWidget:
        self.controller_buttons = [StateButton("", "") for _number in range(CHOICES)]
        for number, button in enumerate(self.controller_buttons):
            button.setToolTip("Show this controller")
            button.setVisible(False)
            button.clicked.connect(lambda _checked=False, number=number: self.choose(number))
        self.controller_box, self.connection_box = ValueBox("Controller"), ValueBox("Connection")
        self.battery_box, self.rate_box = ValueBox("Battery"), ValueBox("Reports")
        self.off_box = ValueBox("Switches off in")
        self.view = ControllerView()
        self.light_button = self._button(
            "Light bar", "", self.open_lights, "The app sets the color at once, and again each time the controller "
            "connects while the app is open. The controller forgets it when it disconnects.")
        self.vibrate_button = self._button(
            "Test vibration", "Left, then right", self.test_vibration, "Runs the left motor, then the right one, "
            "almost a second each. You should feel each on its own side.")
        self.off_button = self._button(
            "Turn off", "Ends Bluetooth", self.turn_off, "Ends the Bluetooth connection, which switches the controller "
            "off. The PS button switches it on again. On the USB cable it stays on, because the cable powers it.")
        self.idle_button = self._button(
            "", "Off when unused", self.open_idle, "Switches off a controller on Bluetooth when you use no button, "
            "stick or trigger for this long, as a PS5 does. While Steam runs a game, it stays on. A small program "
            "that starts at sign-in does this, also while the window is closed.")
        self.info_button = self._button(
            "Specifications", "Of this controller", self.show_info, "What the controller reports now, the model's "
            "facts with their sources, and the parts the drawing leaves out")
        self.intro_button = self._button("Introduction", "What the app does", self.show_intro,
                                         "The three steps shown after the first controller connected")
        self.controls = QWidget()
        self.controls_grid = QGridLayout(self.controls)
        self.controls_grid.setContentsMargins(0, 0, 0, 0)
        self.controls_grid.setRowStretch(3, 1)
        self.columns = 0
        self._arrange(2)
        self.connect_text = _text()
        self.connect_text.setPlainText(CONNECT)
        self.side = QStackedWidget()
        self.side.addWidget(self.controls)
        self.side.addWidget(self.connect_text)
        page = QWidget()
        whole = QVBoxLayout(page)
        self.controller_row = _row(self.controller_buttons)
        whole.addLayout(self.controller_row)
        whole.addLayout(_row((self.controller_box, self.connection_box, self.battery_box, self.rate_box, self.off_box)))
        whole.addLayout(_halves(self.view, self.side), 1)
        return page

    def _arrange(self, columns: int) -> None:
        """The Controller page's six buttons in *columns*: three with a row of controllers above, which takes the room
        of a third row in a low window."""
        if columns == self.columns:
            return
        self.columns = columns
        for place, button in enumerate((self.light_button, self.vibrate_button, self.off_button, self.idle_button,
                                        self.info_button, self.intro_button)):
            self.controls_grid.addWidget(button, place // columns, place % columns)
        for column in range(3):
            self.controls_grid.setColumnStretch(column, int(column < columns))

    def _firmware_page(self) -> QWidget:
        self.installed_box, self.latest_box = ValueBox("Installed"), ValueBox("Latest")
        self.built_box, self.checked_box = ValueBox("Built on"), ValueBox("Checked")
        self.update_button = self._button("Update", "", self.start_update, "")
        self.check_button = self._button("Check now", "Asks the official server", self.check_latest,
                                         f"Asks {firmware.SOURCE} for the latest firmware of each controller")
        self.file_button = self._button(
            "Use a file", "A firmware file you have", self.use_file, "Sends a firmware file you have "
            "(FWUPDATE<target>.bin), for example one saved from the official server before")
        self.start_button = StateButton("", "Check when the app opens", "Asks the official update server for the "
                                        "latest firmware when the window opens, at most once a day")
        self.start_button.clicked.connect(lambda: self.switch_check())
        self.firmware_text = _text()
        page = QWidget()
        whole = QVBoxLayout(page)
        whole.addLayout(_row((self.installed_box, self.latest_box, self.built_box, self.checked_box)))
        whole.addLayout(_row((self.update_button, self.check_button, self.file_button, self.start_button)))
        whole.addWidget(self.firmware_text, 1)
        return page

    def _profiles_page(self) -> QWidget:
        self.slot_buttons = {slot: StateButton("", "") for slot in profiles.SLOTS}
        for slot, button in self.slot_buttons.items():
            button.clicked.connect(lambda _checked=False, slot=slot: self.choose_profile(slot))
        self.profile_view, self.profile_text = ControllerView(), _text()
        self.edit_button = self._button("Edit", "This profile", self.edit_profile, "")
        self.clear_button = self._button("Clear", "Asks first", self.clear_profile, "")
        self.backup_button = self._button("Back up", "All profiles, one file", self.save_backup,
                                          "Saves the profiles as the controller holds them, in a JSON file")
        page = QWidget()
        whole = QVBoxLayout(page)
        whole.addLayout(_row(list(self.slot_buttons.values())))
        whole.addLayout(_halves(self.profile_view, self.profile_text), 1)
        whole.addLayout(_row((self.edit_button, self.clear_button, self.backup_button)))
        return page

    def open_page(self, number: int) -> None:
        super().open_page(number)
        if self.built:
            self.show_state()

    # ------------------------------------------------------------------ state
    def current(self) -> Controller | None:
        for found in self.controllers:
            if found.node == self.chosen:
                return found
        return self.controllers[0] if self.controllers else None

    def latest(self) -> int | None:
        return self.choices.latest().get(self.info.target) if self.info else None

    def refresh(self) -> None:
        known = {each.node: each.battery for each in self.controllers}
        self.controllers = self.find()
        self._sync_readers()
        self.controllers = [dataclasses.replace(each, battery=(self.readers[each.node].battery if each.node in
                                                               self.readers else None) or known.get(each.node))
                            for each in self.controllers]
        self._log_controllers()
        found = self.current()
        self.chosen = found.node if found else ""
        if self.chosen != self.read_key and not self.updating:
            self.read_key = self.chosen
            self.chosen_slot = ""
            self._read(found)
        if self.active:                     # nobody looks while another window has the focus
            self.show_state()
        if found is not None and self.looking and not self.choices.get("intro_seen") and not self.intro_open:
            self.intro_open = True
            QTimer.singleShot(0, self.show_intro)

    def _log_controllers(self) -> None:
        """What came and went, by model and connection: never an address."""
        now = {each.node for each in self.controllers}
        if now == self.logged:
            return
        self.logged = now
        names = ", ".join(f"{each.name}, {each.connection}" for each in self.controllers)
        applog.result(f"Controllers: {names or 'none'}")

    def set_active(self, active: bool) -> None:
        """While another window, such as the game, has the focus, the controllers are not read and nothing moves. The
        window only looks for a controller that comes, to give it its light."""
        changed = active != self.active
        super().set_active(active)
        if not changed:
            return
        self.finder.start(INTERVAL_MS if active else AWAY_MS)
        if active:
            self.refresh()
        else:
            self._close_readers()
            self._pace()
            for view in (self.view, self.profile_view):
                view.timer.stop()

    def show_intro(self) -> None:
        found = self.current()
        self.intro_open = True
        self.ask(IntroDialog(found.edge if found else True, self))
        self.intro_open = False
        self.choices.set("intro_seen", True)

    def tell(self, title: str, text: str, level: int = logging.ERROR) -> None:
        applog.shown(f"{title}: {text}", level)
        self.ask(message(title, text, self))

    def choose(self, number: int) -> None:
        if number < len(self.controllers):
            self.chosen = self.controllers[number].node
            self.refresh()

    def read_again(self) -> None:
        self.read_key = ""
        self.say("")
        self.refresh()

    def _read(self, found: Controller | None) -> None:
        """The firmware report and the profiles, once per controller: they do not change while it is connected."""
        self.info, self.profiles, self.read_problem = None, [], ""
        if found is None:
            return
        try:
            with self.open_device(found.info) as device:
                self.info = controller.read_info(device)
                if found.edge:
                    self.profiles = profiles.read(device)
        except (OSError, ValueError) as exc:
            self.read_problem = f"The controller could not be read: {_error(exc)}."
            self.say(self.read_problem, logging.ERROR)
            return
        applog.result(f"The {found.name} runs firmware {firmware.version_text(self.info.update)}.")
        if feedback.parse_colour(self.choices.get("lightbar")):
            self.apply_light(found, quiet=True)

    def show_state(self) -> None:
        found, latest = self.current(), self.latest()
        self._show_controllers()
        self._show_controller(found)
        self._show_firmware(found, latest)
        self._show_profiles(found)
        self._pace()

    def _show_controllers(self) -> None:
        """A button per controller, with two or more connected (owner, 23-10-2026): model, connection and battery, so
        all of them show at a glance."""
        several = len(self.controllers) > 1
        self._arrange(3 if several else 2)
        for number, button in enumerate(self.controller_buttons):
            shown = several and number < len(self.controllers)
            button.setVisible(shown)
            self.controller_row.setColumnStretch(number, int(shown))
            if not shown:
                continue
            each = self.controllers[number]
            button.setText(SHORT_NAMES[each.product])
            parts = [SHORT_CONNECTIONS.get(each.bus, each.bus)]
            if each.battery is not None and each.battery.capacity is not None:
                parts.append(f"{each.battery.capacity} %")
            button.show_state(" · ".join(parts), accent() if each.node == self.chosen else None)

    # ------------------------------------------------------------------ the Controller page
    def _show_controller(self, found: Controller | None) -> None:
        self.controller_box.set_value(SHORT_NAMES[found.product] if found else NONE, found.name if found else "")
        self.connection_box.set_value(SHORT_CONNECTIONS.get(found.bus, found.bus) if found else NONE,
                                      found.connection if found else "")
        battery = found.battery if found else None
        if battery is None or battery.capacity is None:
            self.battery_box.set_value(NONE)
        else:
            low = battery.capacity <= LOW and battery.status not in ("Charging", "Full")
            self.battery_box.set_value(f"{battery.capacity} %", f"{battery.status}. The controller reports its level "
                                       "in steps of 10 %.", WARN if low else None)
        self._name_battery("Battery, charging" if battery and battery.status == "Charging" else "Battery")
        self._show_live(found)

        waiting = found is None and not self.updating and self.clock() >= self.returning_until
        self.side.setCurrentWidget(self.connect_text if waiting else self.controls)
        moving = waiting and self.page == CONTROLLER
        if moving != (self.view.cable_phase is not None):
            self.view.animate_cable(moving)         # the only thing that moves by itself, and only while it is seen
        elif moving and not self.view.timer.isActive():
            self.view.timer.start()
        self.view.lit({"usb"} if waiting else set())
        self.view.set_edge(found.edge if found else True)
        progress = self.progress
        self.view.show_data(None if not self.updating else
                            progress.done / progress.total if progress and progress.total else 0.0)
        hint = "No controller is connected." if waiting else HINTS[CONTROLLER]
        if self.page == CONTROLLER and self.hint != hint:
            self.hint = hint
            self.show_message()
        if self._live_reader() is None:
            self._clear_input()

        ready = found is not None and not self.updating and not self.read_problem
        colour = feedback.parse_colour(self.choices.get("lightbar"))
        light = QColor(*colour) if colour and found is not None else None
        if light != self.view.light:
            self.view.set_light(light)
        _label(self.light_button, "Light bar", self._light_name())
        self.light_button.setEnabled(ready)
        self.vibrate_button.setEnabled(ready and self.rumble is None)
        self.off_button.setEnabled(found is not None and found.bus == "bluetooth" and not self.updating)
        _label(self.idle_button, self._idle_name(self.choices.get("idle_minutes")), "Off when unused")
        self.info_button.setEnabled(found is not None)

    def _name_battery(self, caption: str) -> None:
        if self.battery_box.caption != caption:
            self.battery_box.caption = caption
            self.battery_box.setAccessibleName(caption)
            self.battery_box.update()

    def _sync_readers(self) -> None:
        """A reader for each controller, none while an update runs or another window has the focus; a reader whose
        controller left is closed."""
        wanted = {} if self.updating or not self.active else {each.node: each for each in self.controllers}
        for node in list(self.readers):
            if node not in wanted or self.readers[node].failed:
                self.readers.pop(node).close()
        for node, found in wanted.items():
            if node not in self.readers:
                try:
                    self.readers[node] = self.open_reader(found.info)
                except OSError:
                    continue

    def _close_readers(self) -> None:
        for reader in self.readers.values():
            reader.close()
        self.readers.clear()

    def _live_reader(self) -> inputs.Reader | None:
        """The shown controller's reader while a page follows its input: the drawing, or the profile in use."""
        found = self.current()
        live = (found is not None and self.active and not self.updating and not self.read_problem
                and self.page in (CONTROLLER, PROFILES))
        return self.readers.get(found.node) if live else None

    def _pace(self) -> None:
        """The input's timer runs only for a page that follows it, and slower for the Profiles page."""
        if self._live_reader() is None:
            self.input_timer.stop()
            return
        every = INPUT_MS if self.page == CONTROLLER else PROFILE_MS
        if not self.input_timer.isActive() or self.input_timer.interval() != every:
            self.input_timer.start(every)

    def _input_ready(self) -> None:
        reader = self._live_reader()
        if reader is None:
            self._clear_input()
            return
        try:
            reading = reader.read()
        except OSError:                     # the controller left; the next refresh notices
            return
        if reading is None:
            return
        if self.page == CONTROLLER:
            self.drawn = True
            self.view.show_input(set(reading.pressed), reading.sticks, reading.triggers)
        if reading.profile != self.active_slot:
            self.active_slot = reading.profile
            self._show_profiles(self.current())

    def _clear_input(self) -> None:
        if self.drawn:
            self.drawn = False
            self.view.clear_input()
        self.active_slot = ""

    def _show_live(self, found: Controller | None) -> None:
        """How many input reports a second come in, and how long until the idle watch switches a controller on
        Bluetooth off."""
        now = self.monotonic()
        reader = self._live_reader() if self.page == CONTROLLER else None
        if reader is not None:
            if self.rate_mark is not None and now - self.rate_mark[1] >= 0.5:
                rate = (reader.count - self.rate_mark[0]) / (now - self.rate_mark[1])
                self.rate_box.set_value(f"{rate:.0f} Hz", "Input reports a second from the controller now. "
                                        "Steady and high is a good connection.")
                self.rate_mark = (reader.count, now)
            elif self.rate_mark is None:
                self.rate_mark = (reader.count, now)
        else:
            self.rate_mark = None
            self.rate_box.set_value(NONE, "Input reports a second, while the drawing reads the controller.")
        self.off_box.set_value(*self._off_in(found, now))

    def _off_in(self, found: Controller | None, now: float) -> tuple[str, str]:
        if found is None:
            return NONE, "How long until an unused controller on Bluetooth switches off."
        if found.bus != "bluetooth":
            return "Cable", "On the USB cable it stays on, because the cable powers it."
        minutes = self.choices.get("idle_minutes")
        if not minutes:
            return "Never", "You set Off when unused to Never."
        last = idle.read_state(self.idle_state).get(idle.key(found.node)) if self.idle_running() else None
        if last is None:
            return NONE, ("The program that switches off unused controllers is not running. It starts at "
                          "sign-in, from a shortcut that install.ps1 adds.")
        left = max(0, math.ceil(last + minutes * 60 - now))
        return (f"{left // 60}:{left % 60:02d}",
                f"The controller switches off after {minutes} minutes unused. Any button, stick or trigger "
                "starts it over.")

    def turn_off(self) -> None:
        """A controller over Bluetooth switches itself off when the connection ends, as Steam's Turn off does."""
        applog.action("Turn off the controller")
        found = self.current()
        address = self.address(found.node) if found is not None and found.bus == "bluetooth" else ""
        problem = (self.disconnect_bluetooth(address) if address else
                   "Windows did not give the controller's Bluetooth address.")
        if problem:
            self.tell("Turn off", f"{problem} Hold the PS button for 10 s to switch the controller off.")
            return
        applog.result("The controller is off.")
        self.refresh()

    @staticmethod
    def _idle_name(minutes: int) -> str:
        return f"{minutes} minutes" if minutes else "Never"

    def open_idle(self) -> None:
        menu = popups.Menu(self, symbols=False)
        for minutes in idle.CHOICES:
            menu.add(None, self._idle_name(minutes), lambda minutes=minutes: self.choose_idle(minutes),
                     on=minutes == self.choices.get("idle_minutes"))
        menu.open_under(self.idle_button)

    def choose_idle(self, minutes: int) -> None:
        self.choices.set("idle_minutes", minutes)
        applog.change(f"Off when unused: {self._idle_name(minutes)}")
        self.show_state()

    def info_rows(self, found: Controller) -> list[tuple[str, str]]:
        """What the controller reports now, for the spec sheet; never its address or serial number."""
        rows = [("Model", found.name), ("Connection", found.connection)]
        if self.info is not None:
            rows += [("Installed firmware", f"{firmware.version_text(self.info.update)}, built "
                                            f"{self.info.build_date} {self.info.build_time}"),
                     ("Firmware target", f"{self.info.target:04X}"),
                     ("Hardware version", f"0x{self.info.hardware:08x}"),
                     ("Firmware build", f"0x{self.info.firmware:08x}")]
        if found.battery is not None and found.battery.capacity is not None:
            rows.append(("Battery", f"{found.battery.capacity} %, {found.battery.status.lower()}"))
        return rows

    def show_info(self) -> None:
        found = self.current()
        if found is not None:
            self.ask(InfoDialog(found.name, self.info_rows(found), found.product, self))

    # ---------------------------------------------------------- light, rumble
    def _light_name(self) -> str:
        chosen = self.choices.get("lightbar")
        names = {value: name for name, value in LIGHT_COLOURS}
        return names.get(chosen, chosen) if feedback.parse_colour(chosen) else "As the system sets it"

    def open_lights(self) -> None:
        menu = popups.Menu(self, symbols=False)
        now = self.choices.get("lightbar")
        for name, colour in LIGHT_COLOURS:
            menu.add(None, name, lambda colour=colour: self.choose_light(colour), on=colour == now)
        other = bool(feedback.parse_colour(now)) and now not in dict((c, n) for n, c in LIGHT_COLOURS)
        menu.add(None, "Another color…", self.pick_light, on=other)
        menu.open_under(self.light_button)

    def choose_light(self, colour: str) -> None:
        self.choices.set("lightbar", colour)
        applog.change(f"Light bar: {self._light_name()}")
        found = self.current()
        if found is not None:
            self.apply_light(found)
        self.show_state()

    def pick_light(self) -> None:
        start = QColor(self.choices.get("lightbar") or "#0050ff")
        colour = QColorDialog.getColor(start, self, window_title("Light bar"))
        if colour.isValid():
            self.choose_light(colour.name())

    def apply_light(self, found: Controller, quiet: bool = False) -> None:
        rgb = feedback.parse_colour(self.choices.get("lightbar"))
        if rgb is None:
            return
        self.light_sequence = (self.light_sequence + 1) % 16
        try:
            self.set_lightbar(found.info, found.bus, rgb, self.light_sequence)
        except OSError as exc:
            if not quiet:
                self.say(f"The light bar could not be set: {_error(exc)}.", logging.ERROR)
            else:
                applog.once(f"The light bar could not be set when the controller connected: {_error(exc)}.")
            return
        if not quiet:
            self.say("The light bar keeps this color until the controller disconnects, or Steam or a game sets "
                     "another.")

    def test_vibration(self) -> None:
        found = self.current()
        if found is None or self.rumble is not None:
            return
        applog.action("Test the vibration")
        try:
            self.rumble = self.open_rumble(found.info, found.bus, controller.vibration_v2(found, self.info))
        except OSError as exc:
            self.say(f"The motors could not be reached: {_error(exc)}.", logging.ERROR)
            return
        self.say("The left motor runs, then the right one. You should feel each on its own side.")
        for when, side, strong, weak in feedback.VIBRATION_STEPS:
            QTimer.singleShot(when, lambda side=side, strong=strong, weak=weak: self._vibrate(side, strong, weak))
        QTimer.singleShot(feedback.VIBRATION_STEPS[-1][0] + 50, self._vibration_done)
        self.show_state()

    def _vibrate(self, side: str, strong: int, weak: int) -> None:
        if self.rumble is None:
            return
        self.view.shake(side)
        try:
            self.rumble.play(strong, weak)      # 0 and 0 stop the motors
        except OSError as exc:
            self._vibration_done()
            self.say(f"The motors could not be started: {_error(exc)}.", logging.ERROR)

    def _vibration_done(self) -> None:
        self.view.shake("")
        if self.rumble is not None:
            self.rumble.close()
            self.rumble = None
        self.show_state()

    # ------------------------------------------------------------------ the Firmware page
    def _show_firmware(self, found: Controller | None, latest: int | None) -> None:
        info = self.info if found is not None else None
        newer = info is not None and latest is not None and latest > info.update
        if info is None:
            self.installed_box.set_value(NONE)
            self.built_box.set_value(NONE)
        else:
            self.installed_box.set_value(firmware.version_text(info.update), found.name, WARN if newer else None)
            self.built_box.set_value(built_on(info.build_date), info.build_time)
        self.latest_box.set_value(NONE if info is None or latest is None else firmware.version_text(latest))
        self.checked_box.set_value(*self._checked())

        word, caption, tip = "Update", "Nothing to update", "The controller runs the latest official firmware."
        if self.updating:
            word, caption, tip = "Updating", self._percent(), "Leave the USB cable in and the PC on."
        elif info is None:
            tip = "No controller."
        elif latest is None:
            tip = "The app does not know the latest version yet. Check now asks the update server."
        elif newer and found.bus != "usb":
            caption, tip = "Needs the USB cable", "Connect the controller with a USB cable."
        elif newer:
            caption = f"Sends {firmware.version_text(latest)} over USB"
            tip = "The app asks first. The update takes about half a minute."
        _label(self.update_button, word, caption)
        self.update_button.setToolTip(tip)
        self.update_button.setEnabled(self._can_update(found, latest))
        self.check_button.setEnabled(not self.check_job.running)
        self.file_button.setEnabled(info is not None and found.bus == "usb" and not self.updating)
        on = self.choices.get("check_at_start")
        _label(self.start_button, "On" if on else "Off", "Check when the app opens")
        self.start_button.show_state("Check when the app opens", accent() if on else None)
        _write(self.firmware_text, self._firmware_said(found, info, latest, newer))

    def _firmware_said(self, found: Controller | None, info: FirmwareInfo | None, latest: int | None,
                       newer: bool) -> str:
        if self.updating:
            return f"{self._progress_said()}\n\nLeave the USB cable in and the PC on until the update is done."
        lines = [self.outcome, ""] if self.outcome else []
        if found is None:
            return "\n".join([*lines, f"No controller found. {controller.NOT_FOUND}"])
        if info is None:
            return "\n".join([*lines, self.read_problem])
        if latest is None:
            lines.append("The latest version is not known yet. Check now asks the official update server.")
        elif newer:
            lines.append(f"Firmware {firmware.version_text(latest)} is out. The {found.name} runs "
                         f"{firmware.version_text(info.update)}.")
            if found.bus == "usb":
                stored = firmware.path(info.target, latest, self.firmware_home).is_file()
                lines += ["The app has downloaded it already." if stored else
                          "Update downloads it (about 1 MB) and sends it.",
                          "Keep the USB cable in, and quit Steam before you start.",
                          ("The app saves the profiles first. " if found.edge else "")
                          + "The update takes about half a minute."]
            else:                           # only then: on the latest firmware it would only confuse (owner)
                lines.append("The update needs the USB cable. Connect the controller with it.")
        else:
            lines.append(f"The {found.name} runs the latest official firmware.")
        lines += [SIGNATURE, *(self._file_check(info.target, latest) if latest is not None else ())]
        return "\n".join(lines)

    def _file_check(self, target: int, version: int) -> list[str]:
        """The kept file of *version* and its SHA-256 check, as Webcam Manager shows its firmware's (owner,
        23-10-2026). Hashed once per file, not every second."""
        where = firmware.path(target, version, self.firmware_home)
        try:
            stamp = where.stat().st_mtime_ns
        except OSError:
            return []
        if self.file_checks.get(where) is None or self.file_checks[where][0] != stamp:
            data = firmware.read(target, version, self.firmware_home) or b""
            self.file_checks[where] = (stamp, firmware.sha256(data), firmware.known(data) is not None)
        _stamp, digest, known = self.file_checks[where]
        return ["", f"{where.name}: "
                + (f"SHA-256 checked. This is the known file {firmware.version_text(version)}." if known else
                   "not a file the app knows. The controller still checks its signature."), f"SHA-256 {digest}"]

    def _checked(self) -> tuple[str, str]:
        """When the app last asked the update server."""
        when = self._checked_at()
        if when is None:
            return "Not yet", "The app has no answer from the update server yet"
        today = time.localtime(self.clock())[:3] == when[:3]
        return "Today" if today else time.strftime("%d-%m-%Y", when), time.strftime("%d-%m-%Y %H:%M", when)

    def _checked_at(self) -> time.struct_time | None:
        try:
            return time.strptime(self.choices.get("checked"), "%Y-%m-%d %H:%M")
        except ValueError:
            return None

    def _check_is_old(self) -> bool:
        when = self._checked_at()
        return when is None or self.clock() - time.mktime(when) > CHECK_AGE_S

    def switch_check(self) -> None:
        self.choices.set("check_at_start", not self.choices.get("check_at_start"))
        applog.change(f"Check for firmware at start: {'on' if self.choices.get('check_at_start') else 'off'}")
        self.show_state()

    def check_latest(self) -> None:
        self.outcome = ""
        applog.action("Ask Sony's server for the latest firmware")
        if self.check_job.start(_job(firmware.latest, self.get)):
            self.check_button.setEnabled(False)

    def _check_job_failed(self, error: BaseException) -> None:
        """check_job's job raised (in the app's log): said through _check_done's failure path."""
        self._check_done(RuntimeError(failure_text(error)))

    def _check_done(self, result) -> None:
        if isinstance(result, Exception):
            self.outcome = _error(result)
            applog.result(self.outcome, logging.ERROR)
        else:
            applog.result("The latest firmware: " + ", ".join(
                f"{target:04X} {firmware.version_text(version)}" for target, version in sorted(result.items())))
            self.choices.set_latest(result, time.strftime("%Y-%m-%d %H:%M", time.localtime(self.clock())))
        self.show_state()

    # ---------------------------------------------------------------- update
    def _can_update(self, found: Controller | None, latest: int | None) -> bool:
        return (found is not None and found.bus == "usb" and self.info is not None and latest is not None
                and latest > self.info.update and not self.updating)

    def start_update(self) -> None:
        found, latest = self.current(), self.latest()
        if not self._can_update(found, latest):
            return
        data = firmware.read(self.info.target, latest, self.firmware_home)
        self._confirm_and_run(found, data, latest)

    def use_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, window_title("Use a firmware file"), str(Path.home()),
                                              "Firmware (*.bin);;All files (*)")
        if path:
            self.use_path(Path(path))

    def use_path(self, path: Path) -> None:
        found = self.current()
        if found is None or self.info is None:
            return
        try:
            data = path.read_bytes()
        except OSError as exc:
            self.tell("Use a file", f"{private(path)} could not be read: {_error(exc)}.")
            return
        problem = firmware.problem(data, found, self.info)
        if problem:
            self.tell("Use a file", f"{path.name} was not sent: {problem}")
            return
        self._confirm_and_run(found, data, firmware.header(data).update)

    def _confirm_and_run(self, found: Controller, data: bytes | None, version: int) -> None:
        # The app's own readers let go first: Windows then says whether another program holds the controller.
        self._close_readers()
        if self.in_use(found.info.path) and not self.confirm(
                self, "Another program has the controller open. Update anyway?",
                "Quit Steam and games first (Steam › Exit).\n"
                "A program that talks to the controller during the update can interrupt it.", "Update anyway"):
            return
        if data is None:
            check = f"The app first downloads it from {firmware.SOURCE} (about 1 MB)."
        else:
            digest = firmware.sha256(data)      # in two halves, so that the question can wrap it
            check = (f"SHA-256 {digest[:32]} {digest[32:]}: "
                     + ("a file the app knows from the official server." if firmware.known(data) else
                        "not a file the app knows. The controller still checks its signature."))
        battery = found.battery
        level = f"\nThe battery is at {battery.capacity} %." if battery and battery.capacity is not None else ""
        backup = "\nThe app saves a backup of the profiles first." if found.edge else ""   # a DualSense has none
        if not self.confirm(
                self, f"Update the {found.name} to firmware {firmware.version_text(version)}?",
                f"The controller runs {firmware.version_text(self.info.update)} now.\n{check}\n\n"
                "The update takes about half a minute.\n"
                "Leave the USB cable in and the PC on until the window says the update is done.\n"
                f"The controller then restarts by itself.{level}{backup}", "Update"):
            return
        if not self.updating:               # the question stood open: nothing else may have started one
            self._run(found, data, version)

    def _run(self, found: Controller, data: bytes | None, version: int) -> None:
        info, home, get, update = self.info, self.firmware_home, self.get, self.update_firmware
        device_info = found.info
        open_device = self.open_device
        edge, model = found.edge, found.name
        progress = updater.Progress()

        def job() -> str:
            """The update; the backup of the profiles it made first, or "" (a DualSense has none)."""
            saved = ""
            image = data
            if image is None:
                progress.note("Downloading the firmware…")
                image = firmware.download(info.target, version, home, get)
            problem = firmware.problem(image, found, info)
            if problem:
                raise firmware.FirmwareError(problem)
            with open_device(device_info) as device:
                if edge:
                    saved = str(profiles.backup(profiles.read(device), profiles.backup_path(home), model,
                                                firmware.version_text(info.update)))
                    progress.note(f"The profiles are saved in {private(saved)}.")
                update(device, image, progress)
            return saved

        applog.result(f"The firmware update to {firmware.version_text(version)} starts. The {model} runs "
                      f"{firmware.version_text(info.update)}.")
        self.progress, self.updating, self.update_target, self.outcome = progress, True, version, ""
        self._close_readers()
        self.update_job.start(_job(job))
        self.open_page(FIRMWARE)

    def _percent(self) -> str:
        progress = self.progress
        return f"{int(progress.done * 100 / progress.total)} %" if progress and progress.total else "0 %"

    def _progress_said(self) -> str:
        progress = self.progress
        if progress is None:
            return ""
        step = updater.STEP_NAMES.get(progress.step, "")
        detail = (f"{progress.done // 1024} of {progress.total // 1024} KB" if progress.step == updater.WRITE and
                  progress.total else "")
        said = " · ".join(part for part in (step, detail) if part)
        return "\n".join(part for part in (said, progress.log[-1] if progress.log else "") if part)

    def _update_job_failed(self, error: BaseException) -> None:
        """update_job's job raised (in the app's log): said through _update_done's failure path."""
        self._update_done(RuntimeError(failure_text(error)))

    def _update_done(self, result) -> None:
        self.updating = False
        self.returning_until = self.clock() + RETURN_S
        failed = isinstance(result, Exception)
        if failed:
            self.outcome = f"The update did not finish. {_error(result)}"
        else:
            saved = f"\nThe profiles from before are saved in {private(result)}." if result else ""
            self.outcome = (f"Firmware {firmware.version_text(self.update_target)} is sent. The controller restarts "
                            "with it and comes back in a few seconds. Installed then shows its new version.\n"
                            "The update ends the Bluetooth pairing. To use Bluetooth again, remove the controller from "
                            f"the Bluetooth settings of Windows and pair it again.{saved}")
            applog.change(f"Firmware {firmware.version_text(self.update_target)} is sent to the controller.")
        self.read_key = ""                  # read the firmware again when the controller is back
        self.refresh()
        if failed:
            self.tell("Update", self.outcome)

    # ------------------------------------------------------------------ the Profiles page
    def shown_profile(self) -> profiles.Profile | None:
        """The profile the user chose, else the one in use, else the default."""
        slot = self.chosen_slot or self.active_slot or profiles.SLOTS[0]
        return next((profile for profile in self.profiles if profile.slot == slot), None)

    def _show_profiles(self, found: Controller | None) -> None:
        edge = found is not None and found.edge
        held = {profile.slot: profile for profile in self.profiles} if edge else {}
        shown = self.shown_profile() if edge else None
        for slot, button in self.slot_buttons.items():
            button.setVisible(slot in held)
            if slot in held:
                profile = held[slot]
                word = profile_word(profile)
                if button.text() != word:
                    button.setText(word)
                button.setToolTip(f"Fn + {slot}: hold Fn and press the button to switch to it")
                button.show_state(profile_caption(profile, slot == self.active_slot),
                                  accent() if profile is shown else None)
        if shown is not None:
            text = profile_text(shown)
        elif edge:
            text = self.read_problem or "The profiles are not read yet."
        else:
            text = (f"The {found.name} has no profiles. Only the DualSense Edge has them." if found else
                    "The DualSense Edge's profiles show here.")
        _write(self.profile_text, text)
        self.profile_view.set_edge(found.edge if found else True)
        self.profile_view.lit({"fn"} | profiles.changed_parts(shown) if shown else set())

        writable = shown is not None and shown.slot in profiles.WRITE_REPORTS
        allowed = writable and found.bus == "usb" and not self.updating
        reason = ("The app does not change the default profile." if shown is not None and not writable else
                  "" if shown is None else "Wait until the firmware update is done." if self.updating else
                  "Plug in the USB cable to change the profiles.")
        create = writable and shown.empty
        _label(self.edit_button, "Create" if create else "Edit", "In this slot" if create else "This profile")
        self.edit_button.setEnabled(allowed)
        self.edit_button.setToolTip(reason if not allowed else "Makes a profile in this slot, starting from the "
                                    "default profile" if create else "Changes its name, sticks, triggers and buttons")
        self.clear_button.setEnabled(allowed and not shown.empty)
        self.clear_button.setToolTip("Removes this profile from the controller" if allowed else reason)
        self.backup_button.setEnabled(bool(held) and not self.updating)

    def choose_profile(self, slot: str) -> None:
        self.chosen_slot = slot
        self._show_profiles(self.current())

    def edit_profile(self) -> None:
        """The editor for the shown profile. A new one starts from the default's bytes, an edited one from its own."""
        profile = self.shown_profile()
        if profile is None or profile.slot not in profiles.WRITE_REPORTS:
            return
        creating = profile.empty
        base = self.profiles[0] if creating else profile
        settings = profiles.settings_of(base)
        if creating:
            settings = dataclasses.replace(settings, name="New profile")
        title = f"{'Create' if creating else 'Edit'} the profile"
        dialog = ProfileEditor(profile.slot, settings, creating, self)
        if self.ask(dialog) != QDialog.DialogCode.Accepted:
            return
        try:
            parts = profiles.build(dialog.settings(), base.reports, profiles.new_id() if creating else None)
        except profiles.ProfileError as exc:
            self.tell(title, f"The profile cannot be saved. {exc}.")
            return
        self.chosen_slot = profile.slot                 # the drawing lights what it sets
        self._change(title, lambda device: profiles.write(device, profile.slot, parts))

    def clear_profile(self) -> None:
        profile = self.shown_profile()
        if profile is None or profile.empty or profile.slot not in profiles.WRITE_REPORTS:
            return
        if not self.confirm(self, f"Remove {profile.name} from Fn + {profile.slot}?",
                            "The app saves a backup of the profiles first.", "Remove"):
            return
        self.chosen_slot = profile.slot
        self._change("Clear the profile", lambda device: profiles.clear(device, profile.slot))

    def _change(self, title: str, action: Callable) -> bool:
        """Backs up the profiles, changes one, and reads them again."""
        found = self.current()
        if found is None or found.bus != "usb" or self.updating:
            return False
        saved = ""
        try:
            with self.open_device(found.info) as device:
                saved = str(profiles.backup(profiles.read(device), profiles.backup_path(self.firmware_home),
                                            found.name, firmware.version_text(self.info.update) if self.info else ""))
                try:
                    action(device)
                finally:
                    self.profiles = profiles.read(device)
        except (OSError, ValueError, profiles.ProfileError) as exc:
            kept = f" The profiles from before are saved in {private(saved)}." if saved else ""
            self._show_profiles(found)
            self.tell(title, f"It did not work. {_error(exc)}.{kept}")
            return False
        applog.change(f"{title}: Fn + {self.chosen_slot}, done")
        self._show_profiles(found)
        return True

    def save_backup(self) -> None:
        found = self.current()
        if found is None or not self.profiles:
            return
        applog.action("Back up the profiles")
        start = profiles.backup_path(self.firmware_home)
        start.parent.mkdir(parents=True, exist_ok=True)
        path, _ = QFileDialog.getSaveFileName(self, window_title("Back up the profiles"), str(start),
                                              "Profiles (*.json)")
        if not path:
            return
        try:
            profiles.backup(self.profiles, Path(path), found.name,
                            firmware.version_text(self.info.update) if self.info else "")
        except OSError as exc:
            self.tell("Back up", f"{private(path)} could not be written: {_error(exc)}.")
            return
        self.say("The profiles are saved.")

    # ------------------------------------------------------------------- quit
    def shut_down(self) -> None:
        self.finder.stop()
        self.input_timer.stop()
        self._close_readers()
        self._vibration_done()
        self.input_timer.stop()
        self.check_job.stop(1000)
        self.update_job.stop(600000)        # an update must not be cut off: wait for it

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.updating:
            event.ignore()
            self.tell("Update", "The update is still running. Close the window when it is done.", logging.INFO)
            return
        super().closeEvent(event)
