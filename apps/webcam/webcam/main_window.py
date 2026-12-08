# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, a card (core's card.py): the name, the state's symbol with the other symbols at the right end, the
boxes (the camera, its USB speed, its driver, its firmware, its exposure), the actions as pills (Allow access, Load
firmware, Download, Use a file; Start preview, Save picture, Full screen), then the settings and the picture.

Every second it looks for the camera among Windows' USB devices (camera.py). Without firmware the camera is a boot
loader. Allow access gives the bootloader Microsoft's WinUSB driver, once for each USB port, through Windows'
administrator prompt (driver.py). Then the window sends the firmware (loader.py through winusb.py): by itself once
per plug-in while Load by itself is on, and on Load firmware. Once the camera is a webcam, the app sets its exposure
to automatic and keeps its driver open while the app runs (picture.py): Windows powers an unused camera down, and it
wakes with its own dark exposure again.

The preview shows the camera's picture in every mode it reports (preview.py), also full screen (full_picture.py),
with screenshots, recordings, zoom and black and white; the window owns the look (preview.Look) and the recording
(record.Recording). Slow steps run off the window's thread."""

from __future__ import annotations

import html
import time
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QRect, QStandardPaths, Qt, QTimer
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QSizePolicy

from bc250_core import applog, window_title
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.card import CardWindow
from bc250_core.platform import private, show_in_folder
from bc250_core.settings import restore_geometry, save_geometry
from bc250_core.symbols import StateInfo, check
from bc250_core.theme import GREEN, GREY, ORANGE, STATE_COLORS
from bc250_core.updates import UpdateChecker, failure_text
from bc250_core.widgets import ActionPill, InfoButton, MetricBox

from . import APP_ID, APP_NAME, INFO, __version__, camera, driver, firmware, loader, modes, picture, record, winusb
from . import preview as picture_look
from .camera import Camera
from .full_picture import FullPicture
from .settings import BANDWIDTH_NAMES, VIEWS, CameraSettings

INTERVAL_MS = 1000
AUTO_GRACE_S = 2.0                  # a bootloader just plugged in: Windows finishes setting it up first
PICTURE_MIN = (640, 360)
WIKI_URL = f"{SUITE_MANUAL_URL}apps/webcam/"
ABOUT = ("Makes the PS5 HD Camera (CFI-ZEY1) a webcam on Windows. The camera has no memory of its own. It needs its "
         "firmware each time you plug it in, as on a PlayStation. Then every app lists it as a webcam.<br><br>"
         "The app keeps the camera's exposure on automatic while it is open. Leave it open while you use the "
         "camera in another app.<br><br>"
         f'<a href="{WIKI_URL}">More in the wiki</a>.<br><br>License: GPL-3.0-or-later.')
BANDWIDTH_INFO = ("The firmware asks for the most video bandwidth USB 3 has. Some USB controllers refuse that, and "
                  "then the largest modes give no picture. Reduced asks for two thirds of it. Every one-camera mode "
                  "still runs at its full rate.<br><br>A change counts from the next time the app sends the "
                  "firmware. So unplug the camera and plug it in again.<br><br>"
                  f'<a href="{WIKI_URL}#usb-bandwidth">More in the wiki</a>.')
DRIVERS = {"winusb": "WinUSB", "usbccgp": "Webcam"}
DRIVER_TIPS = {"winusb": "Microsoft's WinUSB driver has the bootloader. The app can send the firmware.",
               "usbccgp": "Windows' own webcam driver has the camera."}
NO_CAMERA = "Plug the PS5 HD Camera into a USB 3 port. The app finds it by itself."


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
        return "—"
    if found.speed.super_speed_plus:
        return "10 Gbit/s"
    return "5 Gbit/s" if found.speed.super_speed else "USB 2"


class MainWindow(CardWindow):
    def __init__(self, find: Callable[[], list[Camera]] = camera.find, allow: Callable[[str], str] = driver.ask,
                 load: Callable[..., loader.Outcome] = loader.load,
                 open_device: Callable[[str], object] = winusb.Device, keep: Callable[[str], object] = picture.keep,
                 firmware_home: Path | None = None, get: firmware.Get | None = None, preview=None,
                 camera_modes: Callable[[], list[modes.Mode]] = picture_look.camera_modes,
                 clock: Callable[[], float] = time.monotonic, recording: record.Recording | None = None,
                 pictures: Callable[[], Path] = record.pictures, videos: Callable[[], Path] = record.videos) -> None:
        """*find*, *allow*, *load*, *open_device* and *keep*: the camera's steps (tests pass fakes); *preview*: the
        camera's frames; *recording*, *pictures* and *videos*: the full screen's recording and where its screenshots
        and videos go."""
        super().__init__(APP_NAME, __version__, ABOUT, state=StateInfo("Camera", check, GREEN, ORANGE))
        self.log = applog.logger(APP_ID)
        self.settings = CameraSettings(INFO, self)
        self.find, self.allow, self.load, self.open_device, self.keep = find, allow, load, open_device, keep
        self.firmware_home = firmware_home
        self.get = get or firmware._get
        self.camera_modes = camera_modes
        self.clock = clock
        self.cameras: list[Camera] = []
        self.loading = False
        self.quiet = False                  # the running load was the window's own: a failure goes in the state
        self.loading_port = ""
        self.problem: dict[str, str] = {}   # bootloader -> why its firmware was not loaded, until it is unplugged
        self.tried: set[str] = set()        # bootloaders the window loaded by itself; again only after a replug
        self.seen: dict[str, float] = {}    # bootloader -> when it was first seen
        self.kept = None                    # the webcam's driver, kept open with Auto Exposure
        self.kept_for = ""                  # the video interface the app set, or tried to set, the exposure of
        self.kept_problem = ""              # why the exposure was not set
        self.ready = ""                     # the webcam the preview is for: its video interface
        self.modes: list[modes.Mode] = []
        self.image: QImage | None = None    # the last frame, whole
        self.look = picture_look.Look(gray=bool(self.settings.get("gray")))   # how the full screen shows it
        self.last: QImage | None = None     # what the full screen shows now (the view, the look): recorded so
        self.full: FullPicture | None = None
        self.recording = recording or record.Recording(parent=self)
        self.recording.finished.connect(self._recorded)
        self.recording.failed.connect(self._record_failed)
        self.recording_timer = QTimer(self, interval=500)   # the recording's time on the full screen
        self.recording_timer.timeout.connect(self._show_look)
        self.pictures = pictures
        self.videos = videos

        self.camera_box = MetricBox("Camera")
        self.usb_box = MetricBox("USB")
        self.driver_box = MetricBox("Driver")
        self.firmware_box = MetricBox("Firmware")
        self.exposure_box = MetricBox("Exposure")
        self.allow_pill = ActionPill("Allow access", "Driver, once per port")
        self.allow_pill.clicked.connect(self.allow_access)
        self.load_pill = ActionPill("Load firmware", "Click to send", "Sends the firmware to the camera now.")
        self.load_pill.clicked.connect(lambda: self.start_load(quiet=False))
        self.download_pill = ActionPill("Download", "Firmware")
        self.download_pill.clicked.connect(self.download)
        self.file_pill = ActionPill("Use a file", "Firmware", "Uses a firmware file you have, for example one with "
                                    "a fix for a dark picture.")
        self.file_pill.clicked.connect(self.use_file)
        self.preview_pill = ActionPill("Start preview", "Picture", "Other apps can show the camera while the "
                                       "preview runs.")
        self.preview_pill.clicked.connect(self.toggle_preview)
        self.save_pill = ActionPill("Save picture", "PNG", "Saves what the preview shows, at the camera's own size.")
        self.save_pill.clicked.connect(self.save_picture)
        self.full_pill = ActionPill("Full screen", "Picture", "The picture over the whole screen, with screenshots, "
                                    "recordings, zoom and black and white. Esc brings you back.")
        self.full_pill.clicked.connect(self.enter_full)
        self.set_rows([self.camera_box, self.usb_box, self.driver_box, self.firmware_box, self.exposure_box],
                      [self.allow_pill, self.load_pill, self.download_pill, self.file_pill],
                      [self.preview_pill, self.save_pill, self.full_pill])

        loading = QHBoxLayout()
        self.autoload = QCheckBox("Load it by itself when the camera is plugged in")
        self.autoload.setToolTip("While this app is open, it sends the firmware as soon as the camera has its "
                                 "driver.")
        self.autoload.setChecked(self.settings.get("autoload"))
        self.autoload.toggled.connect(lambda on: self.settings.set("autoload", on))
        self.bandwidth_combo = QComboBox()
        for key, text in BANDWIDTH_NAMES.items():
            self.bandwidth_combo.addItem(text, key)
        self.bandwidth_combo.setCurrentIndex(max(0, self.bandwidth_combo.findData(self.settings.get("bandwidth"))))
        self.bandwidth_combo.activated.connect(lambda _i: self.settings.set("bandwidth",
                                                                            self.bandwidth_combo.currentData()))
        self.bandwidth_info = InfoButton(BANDWIDTH_INFO, "What USB bandwidth does")
        loading.addWidget(self.autoload)
        loading.addSpacing(16)
        loading.addWidget(QLabel("USB bandwidth"))
        loading.addWidget(self.bandwidth_combo)
        loading.addWidget(self.bandwidth_info)
        loading.addStretch(1)
        self.page.addLayout(loading)

        choice = QHBoxLayout()
        self.mode_combo = QComboBox()
        self.mode_combo.setMinimumContentsLength(32)
        self.mode_combo.setToolTip("Every mode the camera reports. A mode gives one camera's picture, or both side by "
                                   "side.")
        self.mode_combo.activated.connect(self.set_mode)
        self.view_combo = QComboBox()
        for key, text in VIEWS.items():
            self.view_combo.addItem(text, key)
        self.view_combo.setCurrentIndex(max(0, self.view_combo.findData(self.settings.get("view"))))
        self.view_combo.setToolTip("A mode with both cameras sends their pictures side by side in one frame. Each half "
                                   "is the lens on that side as you face the camera.")
        self.view_combo.activated.connect(self.set_view)
        choice.addWidget(QLabel("Mode"))
        choice.addWidget(self.mode_combo)
        choice.addSpacing(16)
        choice.addWidget(QLabel("Show"))
        choice.addWidget(self.view_combo)
        choice.addStretch(1)
        self.page.addLayout(choice)

        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setWordWrap(True)                  # its texts: no camera, a preview that failed
        self.picture.setMinimumSize(*PICTURE_MIN)
        self.picture.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.page.addWidget(self.picture, 1)

        self.allow_job = UpdateChecker(self)
        self.allow_job.finished.connect(self._allow_done)
        self.allow_job.failed.connect(lambda error: self._allow_done(failure_text(error)))
        self.load_job = UpdateChecker(self)
        self.load_job.finished.connect(self._load_done)
        self.load_job.failed.connect(lambda error: self._load_done(loader.Outcome(False, failure_text(error))))
        self.keep_job = UpdateChecker(self)
        self.keep_job.finished.connect(self._keep_done)
        self.keep_job.failed.connect(lambda error: self._keep_done(OSError(failure_text(error))))
        self.download_job = UpdateChecker(self)
        self.download_job.finished.connect(self._download_done)
        self.download_job.failed.connect(
            lambda error: self._download_done(firmware.FirmwareError(failure_text(error))))
        self.preview = preview or picture_look.Preview(parent=self)
        self.preview.picture.connect(self._frame)
        self.preview.failed.connect(self._preview_failed)

        self.timer = QTimer(self, interval=INTERVAL_MS)
        self.timer.timeout.connect(self._look)
        self.timer.start()
        if not restore_geometry(self, self.settings.qsettings):
            self.resize(self.width(), 860)
        self._look()

    # ------------------------------------------------------------------ state
    def current(self) -> Camera | None:
        """The camera the window shows: a ready one first (camera.find sorts them so)."""
        return self.cameras[0] if self.cameras else None

    def refresh(self) -> None:
        """The refresh symbol: looks again, and tries what failed once more (the exposure, a load by itself)."""
        self.kept_for, self.kept_problem = "", ""
        self.tried.clear()
        self.problem.clear()
        self._look()

    def _look(self) -> None:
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
        if self.loading or not self.settings.get("autoload") or firmware.read(self.firmware_home) is None:
            return
        for boot in boots:
            if boot.instance not in self.tried and now - self.seen[boot.instance] >= AUTO_GRACE_S:
                self.tried.add(boot.instance)
                self.start_load(boot, quiet=True)
                return

    def show_state(self) -> None:
        found = self.current()
        data = firmware.read(self.firmware_home)
        state = found.state if found else ""
        if self.loading:
            status = ("Loading the firmware", "info", "The camera comes back as a webcam in a few seconds.")
        elif found is None:
            status = ("No camera", "neutral", NO_CAMERA)
        elif state == camera.PS4:
            status = ("PS4 Camera", "warn", "This is a PS4 Camera on Sony's adapter. The app has no firmware for it.")
        elif state == camera.READY_STATE:
            status = (("Ready", "ok", f"The {found.name} is a webcam now. Apps list it as \"{found.webcam}\".")
                      if found.webcam else ("Starting", "info", "The camera is back. Windows sets up the webcam."))
        elif state == camera.NO_DRIVER:
            status = ("No access", "warn", "Allow access gives the camera's bootloader its driver.")
        elif data is None:
            status = ("Needs its firmware", "warn", "Download it or use a file of your own.")
        elif found.instance in self.problem:
            status = ("Firmware not loaded", "bad", self.problem[found.instance])
        else:
            status = ("Waiting for its firmware", "info", "Load firmware sends it now.")
        self.state.set_status(*status)

        self.camera_box.set_value(found.name if found else "—", "" if found else NO_CAMERA)
        slow = found is not None and found.slow
        self.usb_box.set_value(speed_text(found), "The camera's video needs a USB 3 port (5 Gbit/s). This one is "
                                                  "slower. Use a blue port." if slow else "")
        self.usb_box.set_colour(STATE_COLORS["warn"] if slow else GREY)
        service = found.device.service.lower() if found else ""
        missing = state == camera.NO_DRIVER
        self.driver_box.set_value(DRIVERS.get(service, found.device.service or "None") if found else "—",
                                  "The bootloader has no driver yet. Allow access gives it one." if missing else
                                  DRIVER_TIPS.get(service, ""))
        self.driver_box.set_colour(STATE_COLORS["warn"] if missing else GREY)
        self._show_firmware(data)
        self._show_exposure(found)

        self.allow_pill.setEnabled(missing and not self.allow_job.running)
        self.allow_pill.setToolTip(
            "Gives the camera's bootloader Microsoft's WinUSB driver. Windows asks for an administrator." if missing
            else "The bootloader has its driver on this USB port." if state == camera.BOOT_LOADER
            else "Needed once for each USB port, before the camera has its firmware.")
        self.load_pill.setEnabled(state == camera.BOOT_LOADER and data is not None and not self.loading)
        pinned = data is not None and firmware.sha256(data) == firmware.PINNED.sha256
        self.download_pill.setEnabled(not self.download_job.running and not pinned)
        self.download_pill.setToolTip(
            "The app has this file already." if pinned else
            f"Downloads the camera's firmware ({firmware.PINNED.size // 1024} KB) from {firmware.PINNED.source} "
            "and checks it.")
        self.even([self.camera_box])        # a longer value widens every place: the card stays a full row wide

    def _show_exposure(self, found: Camera | None) -> None:
        if found is None or found.state != camera.READY_STATE:
            self.exposure_box.set_value("—", "The app sets the exposure once the camera is a webcam.")
            self.exposure_box.set_colour(GREY)
        elif self.kept is not None:
            self.exposure_box.set_value("Auto", "The app keeps the exposure on automatic while it is open. Leave "
                                                "it open while you use the camera in another app.")
            self.exposure_box.set_colour(STATE_COLORS["ok"])
        elif self.kept_problem:
            self.exposure_box.set_value("Own", "The camera kept its own exposure, so the picture may be dark: "
                                               f"{self.kept_problem} The refresh symbol tries again.")
            self.exposure_box.set_colour(STATE_COLORS["warn"])
        else:
            self.exposure_box.set_value("Setting", "The app is setting the exposure to automatic.")
            self.exposure_box.set_colour(GREY)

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
            self.log.error(f"Setting the exposure failed: {self.kept_problem}")
        elif not self.kept_for:             # the camera left meanwhile
            self._close(result)
        else:
            self.kept = result
            self.log.info("Auto Exposure set, the webcam kept open.")
        self.show_state()

    def _release_exposure(self) -> None:
        kept, self.kept = self.kept, None
        self._close(kept)

    @staticmethod
    def _close(kept) -> None:
        if kept is not None:
            try:
                kept.close()
            except OSError:
                pass

    # --------------------------------------------------------------- firmware
    def _show_firmware(self, data: bytes | None) -> None:
        """The file and its SHA-256 check: green for a file the app knows, orange for one of the user's own."""
        if data is None:
            self.firmware_box.set_value("None", "No firmware yet. Download it or use a file of your own.")
            self.firmware_box.set_colour(GREY)
            return
        found, digest = firmware.known(data), firmware.sha256(data)
        where = html.escape(private(firmware.path(self.firmware_home)))
        check_ = (f"SHA-256 checked: it is the known file {found.name}." if found else
                  "SHA-256 checked: not a file the app knows. Using it is your choice. The camera may not take it.")
        self.firmware_box.set_value(firmware.short(data), f"{check_}\nSHA-256 {digest}\n{where}")
        self.firmware_box.set_colour(STATE_COLORS["ok" if found else "warn"])

    def allow_access(self) -> None:
        found = self.current()
        if found is None or found.state != camera.NO_DRIVER or self.allow_job.running:
            return
        answer = QMessageBox.question(
            self, window_title("Allow access"),
            "Give the camera's bootloader its driver?\n\n"
            "The app installs Microsoft's WinUSB driver on the bootloader.\n"
            "The driver ships with Windows.\n"
            "It is needed once for each USB port.\n\n"
            "Windows will ask for an administrator's approval.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.log.info("Allow access: asking Windows for an administrator.")
        self.allow_job.start(_job(self.allow, found.instance))
        self.show_state()

    def _allow_done(self, result) -> None:
        problem = str(result) if result else ""
        if problem:
            self.log.warning(f"Allow access: {problem}")
            QMessageBox.warning(self, window_title("Allow access"), problem)
        else:
            self.log.info("Allow access: WinUSB is the bootloader's driver.")
        self._look()

    def start_load(self, boot: Camera | None = None, quiet: bool = False) -> None:
        boot = boot or self.current()
        data = firmware.read(self.firmware_home) if boot and boot.state == camera.BOOT_LOADER else None
        if data is None or self.loading:
            return
        bandwidth = self.settings.get("bandwidth")
        self.loading, self.quiet, self.loading_port = True, quiet, boot.instance
        self.log.info(f"Loading the firmware: {firmware.describe(data)}, {bandwidth} bandwidth.")
        self.load_job.start(lambda: self.load(boot, data, bandwidth, open_device=self.open_device, find=self.find))
        self.show_state()

    def _load_done(self, outcome: loader.Outcome) -> None:
        self.loading = False
        (self.log.info if outcome.ok else self.log.error)(outcome.message)
        if not outcome.ok:
            self.problem[self.loading_port] = outcome.message
            if not self.quiet:
                QMessageBox.warning(self, window_title("Load firmware"), outcome.message)
        self._look()

    def download(self) -> None:
        pinned = firmware.PINNED
        answer = QMessageBox.question(
            self, window_title("Download the firmware"),
            "Download the PS5 HD Camera's firmware?\n\n"
            f"The file is {pinned.size // 1024} KB, from {pinned.source}.\n"
            "The app checks that it is the expected file.\n"
            "This is the app's only use of the network.")
        if answer == QMessageBox.StandardButton.Yes:
            self.download_job.start(_job(firmware.download, self.firmware_home, self.get))
            self.show_state()

    def _download_done(self, result) -> None:
        if isinstance(result, (firmware.FirmwareError, OSError)):
            QMessageBox.warning(self, window_title("Download the firmware"), str(result))
        self.problem.clear()
        self._look()

    def use_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, window_title("Use a firmware file"), str(Path.home()),
                                              "Firmware (*.bin);;All files (*)")
        if path:
            self.use_path(Path(path))

    def use_path(self, path: Path) -> None:
        try:
            firmware.take(path, self.firmware_home)
        except firmware.FirmwareError as exc:
            QMessageBox.warning(self, window_title("Use a firmware file"), f"{path.name} was not used: {exc}")
            return
        self.problem.clear()
        self.tried.clear()                  # a new file is worth one more try by itself
        self._look()

    # ---------------------------------------------------------------- picture
    def _sync_preview(self) -> None:
        found = self.current()
        ready = found.video if found and found.state == camera.READY_STATE and found.webcam else ""
        if ready != self.ready:
            self.preview.stop()
            self.ready, self.modes = ready, []
            self.mode_combo.clear()
            self.image = None
            self.picture.clear()
        if ready and not self.modes:        # Qt may list a new camera a moment after Windows has it
            self.modes = modes.ordered(self.camera_modes())
            self.mode_combo.clear()
            for mode in self.modes:
                self.mode_combo.addItem(mode.label, mode.key)
            chosen = modes.chosen(self.modes, self.settings.get("mode"))
            if chosen is not None:
                self.mode_combo.setCurrentIndex(self.mode_combo.findData(chosen.key))
        if not ready:
            self.picture.setText("The picture shows here once the camera is ready." if self.cameras else
                                 f"No camera found.\n\n{NO_CAMERA}")
        self.mode_combo.setEnabled(bool(self.modes))
        self.preview_pill.setText("Stop preview" if self.preview.running else "Start preview")
        self.preview_pill.setEnabled(bool(self.modes))
        self.full_pill.setEnabled(bool(self.modes))
        if self.full is not None and not ready:
            self.full.view.clear("The camera is gone.")
        mode = self.mode()
        self.view_combo.setEnabled(mode is not None and mode.stereo)
        self.save_pill.setEnabled(self.image is not None)

    def mode(self) -> modes.Mode | None:
        return modes.chosen(self.modes, self.mode_combo.currentData() or "")

    def set_mode(self, _index: int) -> None:
        mode = self.mode()
        if mode is None:
            return
        self.settings.set("mode", mode.key)
        self.view_combo.setEnabled(mode.stereo)
        if self.preview.running:
            self.start_preview()

    def set_view(self, _index: int) -> None:
        self.settings.set("view", self.view_combo.currentData())
        self._show_image()

    def view(self) -> str:
        mode = self.mode()
        return self.view_combo.currentData() if mode is not None and mode.stereo else "both"

    def toggle_preview(self) -> None:
        if self.preview.running:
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
            self.picture.setText(problem)
            if self.full is not None:
                self.full.view.clear(problem)
        else:
            self.log.info(f"Preview started: {mode.key}.")
        return not problem

    def shown_image(self) -> QImage | None:
        if self.image is None:
            return None
        x, y, width, height = modes.crop(self.image.width(), self.image.height(), self.view())
        return self.image.copy(QRect(x, y, width, height))

    def _frame(self, image: QImage) -> None:
        self.image = image
        self._show_image()
        self.save_pill.setEnabled(True)
        if self.full is not None:
            self._draw_full()
            self.recording.add(self.last)

    def _show_image(self) -> None:
        image = self.shown_image()
        if image is not None:
            self.picture.setPixmap(QPixmap.fromImage(image).scaled(
                self.picture.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def _preview_failed(self, text: str) -> None:
        self.picture.setText(text)
        self._sync_preview()
        if self.full is not None:                       # the full screen stays, so another mode can be tried
            self.full.view.clear(text)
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
            QMessageBox.warning(self, window_title("Save picture"), f"{private(path)} could not be written.")

    # ------------------------------------------------------------ full screen
    def enter_full(self) -> None:
        """The picture over the whole screen (FullPicture), the preview started when it was not running."""
        if self.full is not None:
            self.full.raise_()
            self.full.activateWindow()
            return
        if not self.modes:
            return
        self.full = FullPicture(self)
        self.full.screenshot.connect(self.screenshot)
        self.full.record.connect(self.toggle_recording)
        self.full.gray.connect(self.toggle_gray)
        self.full.zoomed.connect(self.zoom)
        self.full.panned.connect(self.pan)
        self.full.mode_step.connect(self.step_mode)
        self.full.closed.connect(self.leave_full)
        self.full.show_gray(self.look.gray)
        self._show_look()
        if self.last is not None or self.image is not None:
            self._draw_full()
        else:
            self.full.view.clear("The picture shows here as soon as the camera sends it.")
        if not self.preview.running:
            self.start_preview()
            self._sync_preview()
        self.full.showFullScreen()
        self.full.setFocus()

    def leave_full(self) -> None:
        """The full screen closed (Esc, Close): a recording ends and is kept; the preview runs on in the window."""
        full, self.full = self.full, None
        if full is None:
            return
        if self.recording.running:
            self.stop_recording()
        full.deleteLater()

    def _draw_full(self) -> None:
        image = self.shown_image()
        if image is None or self.full is None:
            return
        self.last = picture_look.shown(image, self.look)
        self.full.view.show_image(self.last)

    def _show_look(self) -> None:
        """The line above the row: the mode and the look, and the recording's time while it records."""
        if self.full is None:
            return
        chosen = self.mode()
        self.full.summary.setText("  |  ".join(part for part in (chosen.label if chosen else "", self.look.label)
                                              if part))
        self.full.show_recording(self.recording.running, self.recording.seconds())

    def pan(self, dx: float, dy: float) -> None:
        if self.full is None:
            return
        if self.look.pan(dx, dy):
            self._draw_full()
        elif self.look.zoom == 1.0:
            self.full.say("Zoom in first: at 1x the whole picture shows.")

    def zoom(self, delta: int) -> None:
        """Zoom + in, Zoom − out, the mouse wheel either way: the next zoom, around the middle of what shows."""
        if self.full is None:
            return
        if not self.look.step_zoom(delta):
            self.full.say(f"The zoom is at its {'largest' if delta > 0 else 'smallest'}, {self.look.zoom:g}x.")
            return
        self.full.say("")
        self._draw_full()
        self._show_look()

    def toggle_gray(self) -> None:
        """Black and white or color, kept for next time."""
        self.look.gray = not self.look.gray
        self.settings.set("gray", self.look.gray)
        if self.full is not None:
            self.full.show_gray(self.look.gray)
        self._draw_full()
        self._show_look()

    def step_mode(self, delta: int) -> None:
        """Mode − and Mode + on the full screen: the mode before or the next one, the preview started again in it;
        not while it records."""
        if self.full is None:
            return
        if self.recording.running:
            self.full.say("Stop the recording first. The mode does not change while it records.")
            return
        at = self.mode_combo.currentIndex() + delta
        if at < 0 or at >= self.mode_combo.count():
            self.full.say("That is the last mode." if delta > 0 else "That is the first mode.")
            return
        self.mode_combo.setCurrentIndex(at)
        self.look.zoom, self.look.x, self.look.y = 1.0, 0.5, 0.5
        self.image = self.last = None
        self.full.view.clear("Starting the camera in this mode …")
        self.full.say("")
        self.set_mode(at)
        if not self.preview.running:
            self.start_preview()
        self._sync_preview()
        self._show_look()

    def screenshot(self) -> None:
        """What the full screen shows now, saved as a PNG in the Pictures folder, which Explorer then shows with the
        file selected."""
        if self.full is None:
            return
        if self.last is None:
            self.full.say("No picture to save yet.", ok=False)
            return
        path = record.new_path(self.pictures(), ".png")
        try:
            record.save_picture(self.last, path)
        except OSError as error:
            self.full.say(str(error), ok=False)
            return
        self.full.say(f"Screenshot saved: {private(path)}")
        show_in_folder(path)

    def toggle_recording(self) -> None:
        """A recording of what the full screen shows starts, at the mode's size, or it stops and is written to the
        Videos folder."""
        if self.full is None:
            return
        if self.recording.running:
            self.stop_recording()
            return
        chosen = self.mode()
        if not self.preview.running or chosen is None or self.image is None:
            self.full.say("No picture to record. Choose a mode that gives one.", ok=False)
            return
        _x, _y, width, height = modes.crop(self.image.width(), self.image.height(), self.view())
        problem = self.recording.start(record.new_path(self.videos(), ".mp4"), width, height)
        if problem:
            self.full.say(problem, ok=False)
            return
        self.recording_timer.start()
        self.full.say("Recording …")
        self._show_look()

    def stop_recording(self) -> None:
        """The recording ends; _recorded says where once its file is written."""
        self.recording_timer.stop()
        if self.full is not None:
            self.full.say("Writing the video …")
        self.recording.stop()
        self._show_look()

    def _recorded(self, path: str) -> None:
        if self.full is not None:
            self.full.say(f"Video saved: {private(Path(path))}")
        self._show_look()

    def _record_failed(self, text: str) -> None:
        self.recording_timer.stop()
        if self.full is not None:
            self.full.say(text, ok=False)
        self._show_look()

    # ------------------------------------------------------------------- quit
    def shut_down(self) -> None:
        self.timer.stop()
        if self.recording.busy:
            self.recording.stop(wait_s=record.CLOSE_WAIT_S)
        if self.full is not None:
            self.full.close()
        self.preview.stop()
        self.load_job.stop(15000)
        self.keep_job.stop(5000)
        self.download_job.stop(1000)
        self.allow_job.stop(1000)
        self.kept_for = ""
        self._release_exposure()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """A recording is stopped and its file written before the app ends (record.CLOSE_WAIT_S at most)."""
        save_geometry(self, self.settings.qsettings)
        if self.recording.busy:
            self.recording.stop(wait_s=record.CLOSE_WAIT_S)
        if self.full is not None:
            self.full.close()
        self.preview.stop()
        super().closeEvent(event)
