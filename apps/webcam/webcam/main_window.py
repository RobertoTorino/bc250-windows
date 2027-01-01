# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, in core's full-screen template (owner, 22-12-2026), on two pages:

  Picture  what the camera shows, large, with Start and Stop, the full screen, the mode, which half to show, and the
           picture settings (settings_side.py), which take the buttons' place beside the picture.
  Camera   the camera's state, its USB speed, driver, firmware and exposure, what to do next, and the buttons for it.

Every second it looks for the camera among Windows' USB devices (camera.py), and every three seconds while another
window has the focus. Without firmware the camera is a boot loader. Allow access gives the bootloader Microsoft's
WinUSB driver, once for each USB port, through Windows' administrator prompt (driver.py). Then the window sends the
firmware (loader.py through winusb.py): by itself once per plug-in while Load by itself is on, and on Load firmware.
Once the camera is a webcam, the app sets its exposure to automatic and keeps its driver open while the app runs
(picture.py): Windows powers an unused camera down, and it wakes with its own dark exposure again.

The preview shows the camera's picture in every mode it reports (preview.py), also full screen (full_picture.py),
with screenshots, recordings, zoom and black and white; the window owns the look (preview.Look) and the recording
(record.Recording). The picture settings go through the driver that is kept open (controls.py). Slow steps run off the window's thread."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from pathlib import Path

from PyQt6.QtCore import QRect, QStandardPaths, Qt, QTimer
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QDialog, QDialogButtonBox, QFileDialog, QGridLayout, QLabel, QPlainTextEdit, QStackedWidget, QVBoxLayout, QWidget,
)

from bc250_core import applog, window_title
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import Output, Page, PagedWindow, StateButton, ValueBox
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import private, show_in_folder
from bc250_core.theme import STATE_COLORS
from bc250_core.updates import UpdateChecker, failure_text
from bc250_core.widgets import about, accent

from . import (
    APP_ID, APP_NAME, INFO, __version__, camera, controls, driver, firmware, loader, modes, picture, record, winusb,
)
from . import preview as picture_look
from .camera import Camera
from .full_picture import FullPicture
from .settings import BANDWIDTH_NAMES, VIEWS, CameraSettings
from .settings_side import SettingsSide, SideButton

PICTURE, CAMERA = range(2)          # the pages
NONE = "—"
WARN = STATE_COLORS["warn"]
INTERVAL_MS, AWAY_MS = 1000, 3000   # between two looks for the camera; the second while another window has the focus
AUTO_GRACE_S = 2.0                  # a bootloader just plugged in: Windows finishes setting it up first
WIKI_URL = f"{SUITE_MANUAL_URL}apps/webcam/"
ABOUT = ("Makes the PS5 HD Camera (CFI-ZEY1) a webcam on Windows. The camera has no memory of its own. It needs its "
         "firmware each time you plug it in, as on a PlayStation. Then every app lists it as a webcam.<br><br>"
         "The app keeps the camera's exposure on automatic while it is open. Leave it open while you use the "
         "camera in another app.<br><br>"
         "<b>USB bandwidth</b>: the firmware asks for the most video bandwidth USB 3 has. Some USB controllers refuse "
         "that. Then the largest modes give no picture. <b>Reduced</b> asks for two thirds of it. Every one-camera "
         f"mode still runs at its full rate. <a href='{WIKI_URL}#usb-bandwidth'>More about it</a>.<br><br>"
         f"<a href='{WIKI_URL}'>{APP_NAME} in the wiki</a><br><br>License: GPL-3.0-or-later.")
DRIVERS = {"winusb": "WinUSB", "usbccgp": "Webcam"}
DRIVER_TIPS = {"winusb": "Microsoft's WinUSB driver has the bootloader. The app can send the firmware.",
               "usbccgp": "Windows' own webcam driver has the camera."}
PLUG_IN = "Plug the PS5 HD Camera into a USB 3 port. The app finds it by itself."
HALVES = {"both": "Both, or one half", "left": "The lens on your left", "right": "The lens on your right"}
CAMERA_HINT = "The camera needs its firmware each time you plug it in."


def _job(function: Callable, *args, **kwargs) -> Callable[[], object]:
    """A job for UpdateChecker: its result, or the error it raised (a thread must not raise)."""
    def run():
        try:
            return function(*args, **kwargs)
        except (firmware.FirmwareError, OSError) as exc:
            return exc
    return run


def speed_text(found: Camera | None) -> str:
    """The camera's USB speed, short enough for a box."""
    if found is None or found.speed is None:
        return NONE
    if found.speed.super_speed_plus:
        return "10 Gbit/s"
    return "5 Gbit/s" if found.speed.super_speed else "USB 2"


def message(title: str, text: str, parent: QWidget) -> QDialog:
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dialog.accept)
    layout = QVBoxLayout(dialog)
    layout.addWidget(label)
    layout.addWidget(buttons)
    return dialog


def _show(button: StateButton, word: str, caption: str, color: str | None = None) -> None:
    """Only what changed is painted again."""
    if button.text() != word:
        button.setText(word)
        button.setAccessibleName(f"{word}, {caption}")
        button.update()
    button.show_state(caption, color)


def _row(widgets: list[QWidget]) -> QGridLayout:
    """*widgets* in equal places over the whole width."""
    row = QGridLayout()
    for x, widget in enumerate(widgets):
        row.addWidget(widget, 0, x)
        row.setColumnStretch(x, 1)
    return row


class MainWindow(PagedWindow):
    FULL_WIDTH = 1880

    def __init__(self, find: Callable[[], list[Camera]] = camera.find, allow: Callable[[str], str] = driver.ask,
                 load: Callable[..., loader.Outcome] = loader.load,
                 open_device: Callable[[str], object] = winusb.Device, keep: Callable[[str], object] = picture.keep,
                 firmware_home: Path | None = None, get: firmware.Get | None = None, preview=None,
                 camera_modes: Callable[[], list[modes.Mode]] = picture_look.camera_modes,
                 clock: Callable[[], float] = time.monotonic, recording: record.Recording | None = None,
                 pictures: Callable[[], Path] = record.pictures, videos: Callable[[], Path] = record.videos,
                 ask: Callable[[QDialog], int] = popups.ask, confirm: Callable[..., bool] = popups.confirm,
                 adjust: Callable[..., controls.Answer] = controls.apply) -> None:
        """*find*, *allow*, *load*, *open_device* and *keep*: the camera's steps (tests pass fakes); *preview*: the
        camera's frames; *recording*, *pictures* and *videos*: the full screen's recording and where its screenshots
        and videos go; *ask* and *confirm* show a dialog; *adjust* sets and reads the picture settings."""
        super().__init__(INFO, WIKI_URL)
        self.choices = CameraSettings(INFO, self)
        self.find, self.allow, self.load, self.open_device, self.keep = find, allow, load, open_device, keep
        self.ask, self.confirm, self.adjust = ask, confirm, adjust
        self.firmware_home = firmware_home
        self.get = get or firmware._get
        self.camera_modes = camera_modes
        self.clock = clock
        self.cameras: list[Camera] = []
        self.logged = ""                    # the camera's state the app's log has
        self.loading = False
        self.quiet = False                  # the running load was the window's own: a failure goes in the state
        self.loading_port = ""
        self.problem: dict[str, str] = {}   # bootloader -> why its firmware was not loaded, until it is unplugged
        self.tried: set[str] = set()        # bootloaders the window loaded by itself; again only after a replug
        self.seen: dict[str, float] = {}    # bootloader -> when it was first seen
        self.kept = None                    # the webcam's driver, kept open with Auto Exposure
        self.kept_for = ""                  # the video interface the app set, or tried to set, the exposure of
        self.kept_problem = ""              # why the exposure was not set
        self.controls: dict[str, controls.Control] = {}     # the picture settings the camera has, as they show
        self.wanted: dict[str, int | str] = {}              # those still to be set
        self.ready = ""                     # the webcam the preview is for: its video interface
        self.modes: list[modes.Mode] = []
        self.image: QImage | None = None    # the last frame, whole
        self.shows = picture_look.Look(gray=bool(self.choices.get("gray")))   # how the full screen shows it
        self.last: QImage | None = None     # what the full screen shows now (the view, the look): recorded so
        self.full_picture: FullPicture | None = None
        self.recording = recording or record.Recording(parent=self)
        self.recording.finished.connect(self._recorded)
        self.recording.failed.connect(self._record_failed)
        self.recording_timer = QTimer(self, interval=500)   # the recording's time on the full screen
        self.recording_timer.timeout.connect(self._show_look)
        self.pictures = pictures
        self.videos = videos

        self.save_symbols: list[SymbolButton] = []
        self.set_pages(Page("Picture", self._symbols(), self._picture_page()),
                       Page("Camera", self._symbols(), self._camera_page(), CAMERA_HINT))

        self.allow_job = UpdateChecker(self)
        self.allow_job.finished.connect(self._allow_done)
        self.allow_job.failed.connect(lambda error: self._allow_done(failure_text(error)))
        self.load_job = UpdateChecker(self)
        self.load_job.finished.connect(self._load_done)
        self.load_job.failed.connect(lambda error: self._load_done(loader.Outcome(False, failure_text(error))))
        self.keep_job = UpdateChecker(self)
        self.keep_job.finished.connect(self._keep_done)
        self.keep_job.failed.connect(lambda error: self._keep_done(OSError(failure_text(error))))
        self.controls_job = UpdateChecker(self)
        self.controls_job.finished.connect(self._controls_done)
        self.controls_job.failed.connect(lambda error: self._controls_done(OSError(failure_text(error))))
        self.download_job = UpdateChecker(self)
        self.download_job.finished.connect(self._download_done)
        self.download_job.failed.connect(
            lambda error: self._download_done(firmware.FirmwareError(failure_text(error))))
        self.preview = preview or picture_look.Preview(parent=self)
        self.preview.picture.connect(self._frame)
        self.preview.failed.connect(self._preview_failed)

        self.watch = QTimer(self, interval=INTERVAL_MS)
        self.watch.timeout.connect(self.look_for_camera)
        self.watch.start()
        self.look_for_camera()

    # ------------------------------------------------------------------ the pages
    def _symbols(self) -> list[QWidget]:
        again = SymbolButton(glyphs.refresh, "Look for the camera again, and retry what failed")
        again.clicked.connect(lambda: self.refresh())
        save = SymbolButton(glyphs.camera, "Save the picture as a PNG, at the camera's own size")
        save.clicked.connect(lambda: self.save_picture())
        self.save_symbols.append(save)
        return [again, save, InfoSymbol(about(APP_NAME, __version__, ABOUT))]

    @staticmethod
    def _button(word: str, caption: str, action: Callable[[], object], tooltip: str = "",
                kind: type[StateButton] = StateButton, colored: bool = False) -> StateButton:
        button = kind(word, caption, tooltip)
        button.set_colored(colored)
        button.clicked.connect(lambda: action())
        return button

    def _picture_page(self) -> QWidget:
        self.picture = picture_look.FramedPicture()
        side = partial(self._button, kind=SideButton)
        self.start_button = side("Start", "The picture", self.toggle_preview)
        self.full_button = side("Full screen", "Zoom, record, screenshot", self.enter_full,
                                "Esc brings you back.")
        self.mode_button = side("No mode", "", self.open_modes, "Every mode the camera reports. A mode gives "
                                "one camera's picture, or both side by side.")
        self.view_button = side("Whole frame", "", self.open_views, "A mode with both cameras sends their "
                                "pictures side by side in one frame. Each half is the lens on that side as "
                                "you face the camera.")
        self.settings_button = side("Picture settings", "Brightness, contrast and more", self.open_controls)
        self.settings_side = SettingsSide()
        self.settings_side.stepped.connect(self.step_control)
        self.settings_side.put_back.connect(self.reset_control)
        self.settings_side.defaults.connect(self.reset_controls)
        self.settings_side.back.connect(self.close_controls)
        page, buttons, self.beside = QWidget(), QWidget(), QStackedWidget()
        whole, column = QGridLayout(page), QGridLayout(buttons)
        column.setContentsMargins(0, 0, 0, 0)
        for y, button in enumerate((self.start_button, self.full_button, self.mode_button, self.view_button,
                                    self.settings_button)):
            column.addWidget(button, y, 0)
        column.setRowStretch(5, 1)
        self.beside.addWidget(buttons)
        self.beside.addWidget(self.settings_side)
        whole.addWidget(self.picture, 0, 0)
        whole.addWidget(self.beside, 0, 1)
        whole.setColumnStretch(0, 3)
        whole.setColumnStretch(1, 1)
        return page

    def _camera_page(self) -> QWidget:
        self.camera_box, self.usb_box = ValueBox(camera.NAME), ValueBox("USB speed")
        self.driver_box, self.firmware_box, self.exposure_box = (ValueBox(caption) for caption in
                                                                 ("Driver", "Firmware", "Exposure"))
        self.allow_button = self._button("Allow access", "Once per USB port", self.allow_access,
                                         colored=True)
        self.load_button = self._button("Load firmware", "Sends it now", partial(self.start_load, quiet=False))
        self.download_button = self._button("Download", "The firmware", self.download)
        self.file_button = self._button("Use a file", "Firmware you have", self.use_file, "For example one with a fix "
                                        "for a dark picture")
        self.bandwidth_button = self._button("", "USB bandwidth", self.open_bandwidths, "How much of USB 3 the camera "
                                             "asks for. A change takes effect the next time the app sends the "
                                             "firmware. So unplug the camera and plug it in again.")
        self.auto_button = self._button("Load by itself", "", self.toggle_autoload, "While this app is open, it sends "
                                        "the firmware as soon as the camera has its driver.")
        self.text = Output()
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.text.setMinimumHeight(1)
        page = QWidget()
        whole = QVBoxLayout(page)
        whole.addLayout(_row([self.camera_box, self.usb_box, self.driver_box, self.firmware_box, self.exposure_box]))
        whole.addLayout(_row([self.allow_button, self.load_button, self.download_button, self.file_button,
                              self.bandwidth_button, self.auto_button]))
        whole.addWidget(self.text, 1)
        return page

    def open_page(self, number: int) -> None:
        super().open_page(number)
        self._show_hint()

    def _show_hint(self) -> None:
        found, hint = self.current(), CAMERA_HINT
        if self.page == PICTURE:
            hint = ("" if found is None else "Other apps can show the camera at the same time."
                    if found.state == camera.READY_STATE else "The Camera page says what the camera needs.")
        if hint != self.hint:
            self.hint = hint
            self.show_message()

    def tell(self, title: str, text: str) -> None:
        applog.shown(f"{title}: {text}", logging.ERROR)
        self.ask(message(title, private(text), self))

    def set_active(self, active: bool) -> None:
        """Another window has the focus: a camera plugged in then still gets its firmware, a little later."""
        if active != self.active:
            self.watch.setInterval(INTERVAL_MS if active else AWAY_MS)
        super().set_active(active)

    # ------------------------------------------------------------------ state
    def current(self) -> Camera | None:
        """The camera the window shows: a ready one first (camera.find sorts them so)."""
        return self.cameras[0] if self.cameras else None

    def refresh(self) -> None:
        """The refresh symbol: looks again, and tries what failed once more (the exposure, a load by itself)."""
        self.kept_for, self.kept_problem = "", ""
        self.tried.clear()
        self.problem.clear()
        self.look_for_camera()

    def look_for_camera(self) -> None:
        self.cameras = self.find()
        now = self.clock()
        boots = [found for found in self.cameras if found.state == camera.BOOT_LOADER]
        ports = {found.instance for found in boots}
        self.seen = {port: self.seen.get(port, now) for port in ports}
        self.tried &= ports
        self.problem = {port: text for port, text in self.problem.items() if port in ports}
        self._auto_load(boots, now)
        self._sync_exposure()
        self.show_state()
        self._sync_preview()

    def _auto_load(self, boots: list[Camera], now: float) -> None:
        if self.loading or not self.choices.get("autoload") or firmware.read(self.firmware_home) is None:
            return
        for boot in boots:
            if boot.instance not in self.tried and now - self.seen[boot.instance] >= AUTO_GRACE_S:
                self.tried.add(boot.instance)
                self.start_load(boot, quiet=True)
                return

    def _state(self, found: Camera | None, data: bytes | None) -> tuple[str, str | None, str]:
        """The camera's state in a word, the color of its frame, and what it means."""
        state = found.state if found else ""
        if self.loading:
            return "Loading", None, "The app sends the firmware. The camera comes back as a webcam in a few seconds."
        if found is None:
            return "Not found", None, f"No camera found.\n\n{PLUG_IN}"
        if state == camera.PS4:
            return "Not usable", WARN, "This is a PS4 Camera on Sony's adapter. The app has no firmware for it."
        if state == camera.READY_STATE and not found.webcam:
            return "Starting", None, "The camera is back. Windows sets up the webcam."
        if state == camera.READY_STATE:
            return "Ready", None, (
                f"The camera is a webcam now. Other apps list it as \"{found.webcam}\".\n\nLeave this app open while "
                "you use the camera in another app. It keeps the exposure on automatic. Without that, the picture is "
                "almost black.")
        sends = "The app sends the firmware by itself" if self.choices.get("autoload") else "Load firmware sends it"
        by_itself = f"{sends}, and the camera becomes a webcam."
        get = f"Download gets the firmware, {firmware.PINNED.size // 1024} KB from GitHub."
        if state == camera.NO_DRIVER:
            steps = ["Allow access gives it Microsoft's driver. Windows asks for an administrator.",
                     *([get] if data is None else []), by_itself]
            return "No access", WARN, "The camera has no driver on this USB port yet.\n\n" + "\n".join(
                f"{number}. {step}" for number, step in enumerate(steps, 1))
        if data is None:
            return "No firmware", WARN, f"The camera waits for its firmware.\n\n1. {get}\n2. {by_itself}"
        if found.instance in self.problem:
            return "Not loaded", WARN, (f"{self.problem[found.instance]}\n\nChoose Load firmware to try again. Or "
                                        "unplug the camera and plug it in again.")
        return "Waiting", None, f"The camera waits for its firmware.\n\n{by_itself}"

    def show_state(self) -> None:
        found = self.current()
        data = firmware.read(self.firmware_home)
        state = found.state if found else ""
        word, color, text = self._state(found, data)
        if word != self.logged:             # once: the app looks again and again
            self.logged = word
            applog.result(f"The camera: {word}", logging.WARNING if color else logging.INFO)
        name = found.name if found else camera.NAME
        if name != self.camera_box.caption:
            self.camera_box.caption = name
            self.camera_box.update()
        self.camera_box.set_value(word, "", color)
        if private(text) != self.text.toPlainText():
            self.text.setPlainText(private(text))
        slow = found is not None and found.slow
        self.usb_box.set_value(speed_text(found), "The camera's video needs a USB 3 port (5 Gbit/s). This one is "
                               "slower. Use a blue port." if slow else "", WARN if slow else None)
        service = found.device.service.lower() if found else ""
        missing = state == camera.NO_DRIVER
        self.driver_box.set_value(DRIVERS.get(service, found.device.service or "None") if found else NONE,
                                  DRIVER_TIPS.get(service, ""), WARN if missing else None)
        self._show_firmware(data, needed=state in (camera.NO_DRIVER, camera.BOOT_LOADER))
        self._show_exposure(found)

        self.allow_button.setEnabled(missing and not self.allow_job.running)
        self.allow_button.setToolTip(
            "Gives the camera's bootloader Microsoft's WinUSB driver. Windows asks for an administrator." if missing
            else "The bootloader has its driver on this USB port." if state == camera.BOOT_LOADER
            else "Each USB port needs this once, before the camera has its firmware.")
        self.load_button.setEnabled(state == camera.BOOT_LOADER and data is not None and not self.loading)
        pinned = data is not None and firmware.sha256(data) == firmware.PINNED.sha256
        self.download_button.setEnabled(not self.download_job.running and not pinned)
        self.download_button.setToolTip(
            "The app has this file already." if pinned else
            f"Downloads the camera's firmware ({firmware.PINNED.size // 1024} KB) from {firmware.PINNED.source} "
            "and checks it.")
        _show(self.bandwidth_button, BANDWIDTH_NAMES[self.bandwidth()].partition(":")[0], "USB bandwidth")
        auto = bool(self.choices.get("autoload"))
        self.auto_button.show_state("On, when plugged in" if auto else "Off", accent() if auto else None)
        self._show_hint()

    def _show_exposure(self, found: Camera | None) -> None:
        if found is None or found.state != camera.READY_STATE:
            self.exposure_box.set_value(NONE, "The app sets the exposure once the camera is a webcam.")
        elif self.kept is not None:
            self.exposure_box.set_value("Auto", "The app keeps the exposure on automatic while it is open.")
        elif self.kept_problem:
            self.exposure_box.set_value("Own", "The camera kept its own exposure, so the picture may be dark. "
                                               f"{self.kept_problem} The refresh symbol tries again.", WARN)
        else:
            self.exposure_box.set_value("Setting", "The app is setting the exposure to automatic.")

    def bandwidth(self) -> str:
        chosen = self.choices.get("bandwidth")
        return chosen if chosen in BANDWIDTH_NAMES else "reduced"

    def open_bandwidths(self) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        for key, text in BANDWIDTH_NAMES.items():
            menu.add(None, text, partial(self.set_bandwidth, key), on=key == self.bandwidth())
        menu.open_under(self.bandwidth_button)
        return menu

    def set_bandwidth(self, key: str) -> None:
        self.choices.set("bandwidth", key)
        applog.change(f"Bandwidth: {BANDWIDTH_NAMES[key]}")
        self.show_state()

    def toggle_autoload(self) -> None:
        self.choices.set("autoload", not self.choices.get("autoload"))
        applog.change(f"Load the firmware by itself: {'on' if self.choices.get('autoload') else 'off'}")
        self.show_state()

    # --------------------------------------------------------------- exposure
    def _sync_exposure(self) -> None:
        """The webcam's driver let go of when the camera is gone, and opened with Auto Exposure when a webcam is
        there (off the window's thread). A camera plugged in again on the same port has the same instance ID, so
        the driver is opened anew each time it comes back."""
        found = self.current()
        video = found.video if found and found.state == camera.READY_STATE else ""
        if not video:
            self._release_exposure()
            self.kept_for, self.kept_problem = "", ""
        elif video != self.kept_for and not self.keep_job.running:
            self._release_exposure()
            self.kept_for, self.kept_problem = video, ""
            self.keep_job.start(_job(self.keep, video))

    def _keep_done(self, result) -> None:
        if isinstance(result, OSError):
            self.kept_problem = f"{result.strerror or result}".rstrip(".") + "."
            applog.result(f"Setting the exposure failed: {self.kept_problem}", logging.ERROR)
        elif not self.kept_for:             # the camera left meanwhile
            self._close(result)
        else:
            self.kept = result
            applog.result("The exposure is on automatic. The app keeps the webcam open.")
            self._set_controls(self.choices.controls())     # the camera forgot them
        self.show_state()

    def _release_exposure(self) -> None:
        kept, self.kept = self.kept, None
        self._close(kept)
        self.wanted.clear()
        self._show_controls({})

    @staticmethod
    def _close(kept) -> None:
        if kept is not None:
            try:
                kept.close()
            except OSError:
                pass

    # ------------------------------------------------------- picture settings
    def _set_controls(self, wanted: dict[str, int | str]) -> None:
        """The *wanted* values to the camera, off the window's thread, one job at a time. It reads all settings back."""
        self.wanted.update(wanted)
        if self.kept is None or self.controls_job.running:
            return                          # _controls_done sends what came meanwhile
        kept, sent = self.kept, dict(self.wanted)
        self.wanted.clear()
        self.controls_job.start(_job(lambda: (kept, self.adjust(kept, sent))))

    def _controls_done(self, result) -> None:
        if isinstance(result, OSError):
            applog.result(f"The picture settings failed: {result.strerror or result}", logging.ERROR)
            return
        kept, answer = result
        if kept is not self.kept:           # the camera left meanwhile, and another may be there now
            if self.kept is not None:
                self._set_controls(self.choices.controls())
            return
        if answer.refused:
            chosen = self.choices.controls()
            self.choices.set_controls({key: value for key, value in chosen.items() if key not in answer.refused})
            names = ", ".join(controls.NAMES[key] for key in answer.refused)
            self.say(f"The camera did not take this setting: {names}.", logging.WARNING)
        if self.wanted:                     # pressed again meanwhile: the window shows that value already
            self._set_controls({})
        else:
            if not answer.controls:
                applog.result("The camera reports no picture settings.", logging.WARNING)
            self._show_controls({control.key: control for control in answer.controls})

    def _show_controls(self, found: dict[str, controls.Control]) -> None:
        self.controls = found
        self.settings_side.show_controls(found.values())
        self.settings_button.setEnabled(bool(found))

    def open_controls(self) -> None:
        self.beside.setCurrentWidget(self.settings_side)
        self.settings_side.first().setFocus()
        self._set_controls({})              # another app may have changed them

    def close_controls(self) -> None:
        self.beside.setCurrentIndex(0)
        (self.settings_button if self.settings_button.isEnabled() else self.first()).setFocus()

    def step_control(self, key: str, direction: int) -> None:
        control = self.controls.get(key)
        if control is None:
            return
        value = control.moved(direction)
        if value == control.value and not control.automatic:
            return                          # at the end of its range
        self.choices.set_controls({**self.choices.controls(), key: value})
        self._change({key: value})

    def reset_control(self, key: str) -> None:
        self._put_back([key])

    def reset_controls(self) -> None:
        self._put_back(list(self.controls))

    def _put_back(self, keys: list[str]) -> None:
        """To the camera's own values. They are not kept: the camera has them itself after a replug."""
        self.choices.set_controls({key: value for key, value in self.choices.controls().items() if key not in keys})
        self._change({key: self.controls[key].original for key in keys
                      if key in self.controls and self.controls[key].original is not None})

    def _change(self, wanted: dict[str, int | str]) -> None:
        """The window shows the *wanted* values at once, and the camera gets them."""
        if not wanted:
            return
        self.say("")
        shown = dict(self.controls)
        for key, value in wanted.items():
            automatic = value == controls.AUTO
            shown[key] = replace(shown[key], automatic=automatic, value=shown[key].value if automatic else int(value))
            applog.change(f"{controls.NAMES[key]}: {shown[key].shown}")
        self._show_controls(shown)
        self._set_controls(wanted)

    # --------------------------------------------------------------- firmware
    def _show_firmware(self, data: bytes | None, needed: bool) -> None:
        """The file and its SHA-256 check: framed for a file of the user's own, and for none while the camera *needed*
        one."""
        if data is None:
            self.firmware_box.set_value("None", "No firmware yet. Download it or use a file of your own.",
                                        WARN if needed else None)
            return
        found, digest = firmware.known(data), firmware.sha256(data)
        check = (f"SHA-256 checked. The app knows this file: {found.name}." if found else
                 "SHA-256 checked. This is not a file the app knows. You can use it, but the camera may not take it.")
        self.firmware_box.set_value(firmware.short(data), f"{check}\nSHA-256 {digest}\n"
                                    f"{private(firmware.path(self.firmware_home))}", None if found else WARN)

    def allow_access(self) -> None:
        found = self.current()
        if found is None or found.state != camera.NO_DRIVER or self.allow_job.running:
            return
        if not self.confirm(
            self, "Give the camera its driver?",
            "The app installs Microsoft's WinUSB driver on the camera's bootloader.\n"
            "The driver ships with Windows.\n"
            "Each USB port needs it once.\n\n"
            "Windows will ask for an administrator's approval.", "Allow access"):
            return
        applog.action("Allow access: asking Windows for an administrator.")
        self.allow_job.start(_job(self.allow, found.instance))
        self.show_state()

    def _allow_done(self, result) -> None:
        problem = str(result) if result else ""
        if problem:
            self.tell("Allow access", problem)
        else:
            applog.result("Allow access: WinUSB is the bootloader's driver.")
        self.look_for_camera()

    def start_load(self, boot: Camera | None = None, quiet: bool = False) -> None:
        boot = boot or self.current()
        data = firmware.read(self.firmware_home) if boot and boot.state == camera.BOOT_LOADER else None
        if data is None or self.loading:
            return
        bandwidth = self.choices.get("bandwidth")
        self.loading, self.quiet, self.loading_port = True, quiet, boot.instance
        applog.action(f"{'Load firmware by itself' if quiet else 'Load firmware'}: {firmware.describe(data)}, "
                      f"{bandwidth} bandwidth")
        self.load_job.start(lambda: self.load(boot, data, bandwidth, open_device=self.open_device, find=self.find))
        self.show_state()

    def _load_done(self, outcome: loader.Outcome) -> None:
        self.loading = False
        if outcome.ok or self.quiet:        # else the message below has the line
            applog.result(outcome.message, logging.INFO if outcome.ok else logging.ERROR)
        if not outcome.ok:
            self.problem[self.loading_port] = outcome.message
            if not self.quiet:
                self.tell("Load firmware", outcome.message)
        self.look_for_camera()

    def download(self) -> None:
        pinned = firmware.PINNED
        if self.confirm(
            self, "Download the camera's firmware?",
            f"The file is {pinned.size // 1024} KB, from {pinned.source}.\n"
            "The app checks that it is the expected file.\n"
            "This is the app's only use of the network.", "Download"):
            self.download_job.start(_job(firmware.download, self.firmware_home, self.get))
            self.show_state()

    def _download_done(self, result) -> None:
        if isinstance(result, (firmware.FirmwareError, OSError)):
            self.tell("Download the firmware", str(result))
        else:
            applog.result("The firmware is downloaded and checked.")
        self.problem.clear()
        self.look_for_camera()

    def use_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, window_title("Use a firmware file"), str(Path.home()),
                                              "Firmware (*.bin);;All files (*)")
        if path:
            self.use_path(Path(path))

    def use_path(self, path: Path) -> None:
        try:
            firmware.take(path, self.firmware_home)
        except firmware.FirmwareError as exc:
            self.tell("Use a firmware file", f"{path.name} was not used. {exc}")
            return
        applog.result(f"Use a firmware file: {path.name}")
        self.problem.clear()
        self.tried.clear()                  # a new file is worth one more try by itself
        self.look_for_camera()

    # ---------------------------------------------------------------- picture
    def _sync_preview(self) -> None:
        found = self.current()
        ready = found.video if found and found.state == camera.READY_STATE and found.webcam else ""
        if ready != self.ready:
            self.preview.stop()
            self.ready, self.modes = ready, []
            self.image = None
            self.picture.clear("Start shows the picture." if ready else "")
        if ready and not self.modes:        # Qt may list a new camera a moment after Windows has it
            self.modes = modes.ordered(self.camera_modes())
        if not ready:
            self.picture.clear("The picture shows here once the camera is ready." if self.cameras else
                               f"No camera found.\n\n{PLUG_IN}")
            if self.full_picture is not None:
                self.full_picture.view.clear("The camera is gone.")
        self._show_picture_buttons()

    def _show_picture_buttons(self) -> None:
        mode, running = self.mode(), self.preview.running
        _show(self.start_button, "Stop" if running else "Start", "The picture", accent() if running else None)
        if mode is None:
            _show(self.mode_button, "No mode", "The camera reports them")
        else:
            _show(self.mode_button, f"{mode.width} × {mode.height}",
                  f"{mode.fps} fps, {'both cameras' if mode.stereo else 'one camera'}")
        stereo = mode is not None and mode.stereo
        _show(self.view_button, VIEWS[self.view()].partition(":")[0], HALVES[self.view()] if stereo else
              "For both cameras only")
        for button in (self.start_button, self.full_button, self.mode_button):
            button.setEnabled(bool(self.modes))
        self.view_button.setEnabled(stereo)
        for symbol in self.save_symbols:
            symbol.setEnabled(self.image is not None)

    def mode(self) -> modes.Mode | None:
        return modes.chosen(self.modes, self.choices.get("mode"))

    def open_modes(self) -> popups.Menu | None:
        """The frame sizes, and behind a size with more than one rate its rates."""
        if not self.modes:
            return None
        chosen, sizes = self.mode(), {}
        for mode in self.modes:
            sizes.setdefault((mode.width, mode.height), []).append(mode)
        menu = popups.Menu(self, symbols=False)
        for (width, height), rates in sizes.items():
            if len(rates) == 1:
                menu.add(None, rates[0].label, partial(self.set_mode, rates[0]), on=rates[0] == chosen)
                continue
            kind = "both cameras" if rates[0].stereo else "one camera"
            under = menu.add_menu(f"{width} × {height} ({kind})")
            for mode in rates:
                under.add(None, f"{mode.fps} fps", partial(self.set_mode, mode), on=mode == chosen)
        menu.open_under(self.mode_button)
        return menu

    def set_mode(self, mode: modes.Mode) -> None:
        self.choices.set("mode", mode.key)
        applog.change(f"Mode: {mode.key}")
        if self.preview.running:
            self.start_preview()
        self._show_picture_buttons()

    def open_views(self) -> popups.Menu:
        menu = popups.Menu(self, symbols=False)
        for key, text in VIEWS.items():
            menu.add(None, text, partial(self.set_view, key), on=key == self.view())
        menu.open_under(self.view_button)
        return menu

    def set_view(self, key: str) -> None:
        self.choices.set("view", key)
        applog.change(f"View: {VIEWS[key].partition(':')[0]}")
        self._show_image()
        self._show_picture_buttons()

    def view(self) -> str:
        mode, chosen = self.mode(), self.choices.get("view")
        return chosen if mode is not None and mode.stereo and chosen in VIEWS else "both"

    def toggle_preview(self) -> None:
        if self.preview.running:
            applog.action("Stop the picture")
            self.preview.stop()
        else:
            self.start_preview()
        self._sync_preview()

    def start_preview(self) -> bool:
        """The camera started in the chosen mode; whether it did (the picture's place says why not)."""
        mode = self.mode()
        if mode is None:
            return False
        problem = self.preview.start(mode)
        if problem:
            applog.result(f"The picture did not start: {problem}", logging.ERROR)
            self.picture.clear(problem)
            if self.full_picture is not None:
                self.full_picture.view.clear(problem)
        else:
            applog.action(f"Start the picture: {mode.key}")
        return not problem

    def shown_image(self) -> QImage | None:
        if self.image is None:
            return None
        if self.view() == "both":
            return self.image
        x, y, width, height = modes.crop(self.image.width(), self.image.height(), self.view())
        return self.image.copy(QRect(x, y, width, height))

    def _frame(self, image: QImage) -> None:
        first, self.image = self.image is None, image
        if first:
            self._show_picture_buttons()
        if self.full_picture is None:
            self._show_image()
        else:                                           # the window is behind it: nothing to draw there
            self._draw_full()
            self.recording.add(self.last)

    def _show_image(self) -> None:
        image = self.shown_image()
        if image is not None:
            self.picture.show_image(image)

    def _preview_failed(self, text: str) -> None:
        applog.shown(f"The picture failed: {text}", logging.ERROR)
        self.picture.clear(text)
        self._sync_preview()
        if self.full_picture is not None:                       # the full screen stays, so another mode can be tried
            self.full_picture.view.clear(text)
            if self.recording.running:
                self.stop_recording()

    def save_picture(self) -> None:
        image = self.shown_image()
        if image is None:
            return
        folder = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation))
        start = folder / time.strftime(f"{APP_ID}-%Y%m%d-%H%M%S.png")
        path, _ = QFileDialog.getSaveFileName(self, window_title("Save picture"), str(start), "PNG image (*.png)")
        if path and not image.save(path, "PNG"):
            self.tell("Save picture", f"The app could not write {private(path)}.")
        elif path:
            applog.result(f"Save picture: saved as {private(path)}")

    # ------------------------------------------------------------ full screen
    def enter_full(self) -> None:
        """The picture over the whole screen (FullPicture), the preview started when it was not running."""
        if self.full_picture is not None:
            self.full_picture.raise_()
            self.full_picture.activateWindow()
            return
        if not self.modes:
            return
        self.full_picture = FullPicture(self)
        self.full_picture.screenshot.connect(self.screenshot)
        self.full_picture.record.connect(self.toggle_recording)
        self.full_picture.gray.connect(self.toggle_gray)
        self.full_picture.zoomed.connect(self.zoom)
        self.full_picture.panned.connect(self.pan)
        self.full_picture.mode_step.connect(self.step_mode)
        self.full_picture.closed.connect(self.leave_full)
        self.full_picture.moved.connect(self.moved)
        self.full_picture.show_gray(self.shows.gray)
        self._show_look()
        if self.last is not None or self.image is not None:
            self._draw_full()
        else:
            self.full_picture.view.clear("The picture shows here as soon as the camera sends it.")
        if not self.preview.running:
            self.start_preview()
            self._sync_preview()
        self.full_picture.showFullScreen()
        self.full_picture.screenshot_button.setFocus()

    def leave_full(self) -> None:
        """The full screen closed (Esc, Close): a recording ends and is kept; the preview runs on in the window."""
        full, self.full_picture = self.full_picture, None
        if full is None:
            return
        if self.recording.running:
            self.stop_recording()
        full.deleteLater()
        self._show_image()

    def _draw_full(self) -> None:
        image = self.shown_image()
        if image is None or self.full_picture is None:
            return
        self.last = picture_look.shown(image, self.shows)
        self.full_picture.view.show_image(self.last)

    def _show_look(self) -> None:
        """The line above the row: the mode and the look, and the recording's time while it records."""
        if self.full_picture is None:
            return
        chosen = self.mode()
        self.full_picture.show_summary("  |  ".join(
            part for part in (chosen.label if chosen else "", f"Zoom {self.shows.label}") if part), self.shows.zoom)
        self.full_picture.show_recording(self.recording.running, self.recording.seconds())

    def pan(self, dx: float, dy: float) -> None:
        if self.full_picture is None:
            return
        if self.shows.pan(dx, dy):
            self._draw_full()
        elif self.shows.zoom == 1.0:
            self.full_picture.say("Zoom in first. At 1x the whole picture shows.")

    def zoom(self, delta: int) -> None:
        """Zoom + in, Zoom − out, the mouse wheel either way: the next zoom, around the middle of what shows."""
        if self.full_picture is None:
            return
        if not self.shows.step_zoom(delta):
            self.full_picture.say(f"The zoom is at its {'largest' if delta > 0 else 'smallest'}, {self.shows.zoom:g}x.")
            return
        self.full_picture.say("")
        self._draw_full()
        self._show_look()

    def toggle_gray(self) -> None:
        """Black and white or color, kept for next time."""
        self.shows.gray = not self.shows.gray
        self.choices.set("gray", self.shows.gray)
        applog.change(f"Black and white: {'on' if self.shows.gray else 'off'}")
        if self.full_picture is not None:
            self.full_picture.show_gray(self.shows.gray)
        self._draw_full()
        self._show_look()

    def step_mode(self, delta: int) -> None:
        """Mode − and Mode + on the full screen: the mode before or the next one, the preview started again in it;
        not while it records."""
        if self.full_picture is None:
            return
        if self.recording.running:
            self.full_picture.say("Stop the recording first. The mode does not change while it records.")
            return
        chosen = self.mode()
        if chosen is None:
            return
        at = self.modes.index(chosen) + delta
        if not 0 <= at < len(self.modes):
            self.full_picture.say("That is the last mode." if delta > 0 else "That is the first mode.")
            return
        self.shows.zoom, self.shows.x, self.shows.y = 1.0, 0.5, 0.5
        self.image = self.last = None
        self.full_picture.view.clear("Starting the camera in this mode …")
        self.full_picture.say("")
        self.set_mode(self.modes[at])
        if not self.preview.running:
            self.start_preview()
        self._sync_preview()
        self._show_look()

    def screenshot(self) -> None:
        """What the full screen shows now, saved as a PNG in the Pictures folder, which Explorer then shows with the
        file selected."""
        if self.full_picture is None:
            return
        if self.last is None:
            self.full_picture.say("No picture to save yet.", ok=False)
            return
        path = record.new_path(self.pictures(), ".png")
        try:
            record.save_picture(self.last, path)
        except OSError as error:
            self.full_picture.say(str(error), ok=False)
            return
        applog.result(f"Screenshot saved: {private(path)}")
        self.full_picture.say(f"Screenshot saved: {private(path)}")
        show_in_folder(path)

    def toggle_recording(self) -> None:
        """A recording of what the full screen shows starts, at the mode's size, or it stops and is written to the
        Videos folder."""
        if self.full_picture is None:
            return
        if self.recording.running:
            self.stop_recording()
            return
        chosen = self.mode()
        if not self.preview.running or chosen is None or self.image is None:
            self.full_picture.say("No picture to record. Choose a mode that gives one.", ok=False)
            return
        _x, _y, width, height = modes.crop(self.image.width(), self.image.height(), self.view())
        problem = self.recording.start(record.new_path(self.videos(), ".mp4"), width, height)
        if problem:
            self.full_picture.say(problem, ok=False)
            return
        self.recording_timer.start()
        applog.action(f"Start a recording: {width} × {height}")
        self.full_picture.say("Recording …")
        self._show_look()

    def stop_recording(self) -> None:
        """The recording ends; _recorded says where once its file is written."""
        self.recording_timer.stop()
        if self.full_picture is not None:
            self.full_picture.say("Writing the video …")
        self.recording.stop()
        self._show_look()

    def _recorded(self, path: str) -> None:
        applog.result(f"Video saved: {private(Path(path))}")
        if self.full_picture is not None:
            self.full_picture.say(f"Video saved: {private(Path(path))}")
        self._show_look()

    def _record_failed(self, text: str) -> None:
        self.recording_timer.stop()
        applog.shown(text, logging.WARNING)
        if self.full_picture is not None:
            self.full_picture.say(text, ok=False)
        self._show_look()

    # ------------------------------------------------------------------- quit
    def shut_down(self) -> None:
        self.watch.stop()
        if self.recording.busy:
            self.recording.stop(wait_s=record.CLOSE_WAIT_S)
        if self.full_picture is not None:
            self.full_picture.close()
        self.preview.stop()
        self.load_job.stop(15000)
        self.keep_job.stop(5000)
        self.controls_job.stop(5000)
        self.download_job.stop(1000)
        self.allow_job.stop(1000)
        self.kept_for = ""
        self._release_exposure()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """A recording is stopped and its file written before the app ends (record.CLOSE_WAIT_S at most)."""
        self.watch.stop()
        if self.recording.busy:
            self.recording.stop(wait_s=record.CLOSE_WAIT_S)
        if self.full_picture is not None:
            self.full_picture.close()
        self.preview.stop()
        super().closeEvent(event)
