# SPDX-License-Identifier: GPL-3.0-or-later
"""The window (main_window.py): it opens on its two pages, shows what it found of the camera, offers Allow
access only while the bootloader has no driver, loads the firmware by hand and by itself once per plug-in, keeps the
exposure on automatic while a webcam is there, downloads or takes a firmware file, and shows the picture in the
window and full screen. Fakes stand in for the camera, Windows' prompt, the download and the camera's frames."""

from __future__ import annotations

import time
from dataclasses import replace

import pytest
from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QLabel

from bc250_core.theme import STATE_COLORS

from webcam import (
    APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, camera, controls, firmware, loader, main_window,
)
from webcam.camera import Camera
from webcam.devices import Device, Speed
from webcam.main_window import MainWindow
from webcam.modes import Mode

HUB = "USB\\VID_0BDA&PID_0411\\6&1&0&2"
BOOT_ID = "USB\\VID_05A9&PID_0580\\7&1&0&1"
VIDEO_ID = "USB\\VID_05A9&PID_058C&MI_00\\8&1&0&0000"
FAST = Speed(True, True)
CONTROLS = (controls.Control("brightness", controls.Range(0, 200, 1, 100), 100),
            controls.Control("white_balance", controls.Range(2800, 6500, 10, 4600), 4600, True, True))
PINNED = b"\x01" * firmware.PINNED.size
MODES = [Mode(1920, 1080, 30), Mode(1280, 800, 60), Mode(2560, 800, 60), Mode(1280, 800, 60)]


def cam(state: str, service: str = "", webcam: str = "", speed: Speed | None = FAST, video: str = "") -> Camera:
    instance = BOOT_ID if state != camera.READY_STATE else BOOT_ID.replace("0580", "058C")
    return Camera(state, Device(instance, service, 0, HUB, 1, ""), speed, webcam, video)


NO_DRIVER = cam(camera.NO_DRIVER)
BOOT = cam(camera.BOOT_LOADER, "WinUSB")
READY = cam(camera.READY_STATE, "usbccgp", "USB Camera-OV580", video=VIDEO_ID)


class Kept:
    """The webcam's driver as picture.keep() hands it over: closed when the app lets go."""

    def __init__(self, log: list):
        self.log = log

    def close(self):
        self.log.append("closed")


class FakePreview(QObject):
    picture = pyqtSignal(QImage)
    failed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.started: list[Mode] = []
        self.running = False
        self.problem = ""

    def start(self, mode: Mode) -> str:
        if self.problem:
            return self.problem
        self.started.append(mode)
        self.running = True
        return ""

    def stop(self) -> None:
        self.running = False

    def send(self, width: int = 1920, height: int = 1080) -> QImage:
        image = QImage(width, height, QImage.Format.Format_RGB32)
        image.fill(0xFF336699)
        self.picture.emit(image)
        return image


class FakeRecording(QObject):
    finished = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.running = self.busy = False
        self.started, self.added, self.stopped = [], 0, 0

    def seconds(self) -> int:
        return 7 if self.running else 0

    def start(self, path, width, height) -> str:
        self.started.append((path, width, height))
        self.running = self.busy = True
        return ""

    def add(self, image) -> None:
        self.added += self.running

    def stop(self, wait_s: float = 0.0) -> None:
        self.stopped += 1
        self.running = self.busy = False


class World:
    """What the fakes hold: the cameras Windows has, what was asked of them, and the clock."""

    def __init__(self):
        self.cameras: list[Camera] = []
        self.allowed: list[str] = []
        self.allow_answer = ""
        self.loads: list[tuple[str, bytes, str]] = []
        self.outcome = loader.Outcome(True, "The PS5 HD Camera is ready.", READY)
        self.kept: list[str] = []
        self.keep_error: OSError | None = None
        self.now = 100.0
        self.modes = list(MODES)
        self.asked: list[dict] = []             # what the picture settings were set to
        self.refused: set[str] = set()
        self.has = {control.key: control for control in CONTROLS}

    def allow(self, instance: str) -> str:
        self.allowed.append(instance)
        if not self.allow_answer:
            self.cameras = [BOOT]
        return self.allow_answer

    def load(self, boot, data, bandwidth, *, open_device, find) -> loader.Outcome:
        self.loads.append((boot.instance, data, bandwidth))
        if self.outcome.ok:
            self.cameras = [READY]
        return self.outcome

    def keep(self, video: str):
        if self.keep_error:
            raise self.keep_error
        self.kept.append(video)
        return Kept(self.kept)

    def adjust(self, _driver, wanted) -> controls.Answer:
        """The camera's picture settings, as controls.apply() sets and reads them."""
        self.asked.append(dict(wanted))
        for key, value in wanted.items():
            if key not in self.refused:
                auto = value == controls.AUTO
                self.has[key] = replace(self.has[key], automatic=auto, value=self.has[key].value if auto else value)
        return controls.Answer(tuple(self.has.values()), tuple(key for key in wanted if key in self.refused))


@pytest.fixture
def make(qapp, tmp_path):
    windows = []
    warnings = []

    def ask(dialog) -> int:
        warnings.append(dialog.findChild(QLabel).text())
        return 1

    def _make(*cameras: Camera, have_firmware: bool = False, **fakes):
        world = World()
        world.cameras = list(cameras)
        world.warnings, world.yes = warnings, True
        home = tmp_path / "firmware"
        if have_firmware:
            firmware.store(b"\x02" * 600, home)
        window = MainWindow(find=lambda: list(world.cameras), allow=world.allow, load=world.load,
                            open_device=lambda instance: None, keep=world.keep, firmware_home=home,
                            preview=fakes.pop("preview", None) or FakePreview(), camera_modes=lambda: world.modes,
                            clock=lambda: world.now, recording=fakes.pop("recording", None) or FakeRecording(),
                            pictures=lambda: tmp_path / "Pictures", videos=lambda: tmp_path / "Videos",
                            ask=ask, confirm=lambda *_a, **_k: world.yes, adjust=world.adjust, **fakes)
        window.watch.stop()                 # the tests look when they mean to
        window.world = world
        window.show()
        settle(qapp, window)
        windows.append(window)
        return window
    yield _make
    for window in windows:
        window.shut_down()
        window.close()


def settle(qapp, window) -> None:
    """Until the window's jobs are done and their signals arrived."""
    end = time.monotonic() + 5
    while time.monotonic() < end:
        qapp.processEvents()
        if not any(job.running for job in (window.allow_job, window.load_job, window.keep_job,
                                           window.controls_job, window.download_job)):
            qapp.processEvents()
            return
        time.sleep(0.01)
    raise AssertionError("a job did not finish")


def look(qapp, window, seconds: float = 0.0) -> None:
    window.world.now += seconds
    window.look_for_camera()
    settle(qapp, window)


def can_save(window) -> bool:
    """Whether the camera symbol is on, the same on both pages."""
    states = {symbol.isEnabled() for symbol in window.save_symbols}
    assert len(states) == 1
    return states.pop()


def pick(menu, start: str) -> None:
    next(action for action in menu.actions() if action.text().startswith(start)).trigger()
    menu.close()


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_window_and_its_pages(make):
    window = make()
    assert window.windowTitle() == APP_NAME
    assert [page.name for page in window.pages] == ["Picture", "Camera"]
    boxes = (window.camera_box, window.usb_box, window.driver_box, window.firmware_box, window.exposure_box)
    assert [box.caption for box in boxes] == ["PS5 HD Camera", "USB speed", "Driver", "Firmware", "Exposure"]
    assert "apps/webcam/" in main_window.ABOUT and "#usb-bandwidth" in main_window.ABOUT


def test_the_camera_page_says_what_to_do_next(make, qapp):
    window = make(NO_DRIVER)
    window.open_page(main_window.CAMERA)
    warn = STATE_COLORS["warn"]
    assert [box.color for box in (window.camera_box, window.driver_box, window.firmware_box)] == [warn] * 3
    text = window.text.toPlainText()
    assert "1. Allow access" in text and "2. Download" in text and "3. The app sends" in text
    window.auto_button.click()
    assert "3. Load firmware" in window.text.toPlainText() and window.auto_button.caption == "Off"
    window.world.cameras = [READY]
    look(qapp, window)
    assert "USB Camera-OV580" in window.text.toPlainText() and window.camera_box.color is None


def test_a_size_with_several_rates_has_them_in_a_menu_of_its_own(make, qapp):
    window = make()
    window.world.modes = [Mode(1920, 1080, 30), Mode(1920, 1080, 60), Mode(1280, 800, 60)]
    window.world.cameras = [READY]
    look(qapp, window)
    menu = window.open_modes()
    first, second = menu.actions()
    assert first.menu() is not None and second.menu() is None
    assert [action.text() for action in first.menu().actions()] == ["60 fps", "30 fps"]
    assert first.menu().actions()[0].isChecked()        # the default: the largest at its fastest rate
    first.menu().actions()[1].trigger()
    menu.close()
    assert window.mode() == Mode(1920, 1080, 30) and window.mode_button.caption == "30 fps, one camera"


def test_it_looks_less_often_while_another_window_has_the_focus(make):
    window = make()
    window.set_active(True)
    window.set_active(False)
    assert window.watch.interval() == main_window.AWAY_MS
    window.set_active(True)
    assert window.watch.interval() == main_window.INTERVAL_MS


def test_arrow_keys_on_the_full_screen(make):
    window = make(READY)
    window.full_button.click()
    window.preview.send()
    went = []
    window.moved.connect(went.append)
    QTest.keyClick(window.full_picture.screenshot_button, Qt.Key.Key_Right)
    assert went == ["right"] and window.shows.x == 0.5  # from button to button
    window.zoom(1)
    window.zoom(1)
    QTest.keyClick(window.full_picture.screenshot_button, Qt.Key.Key_Right)
    assert went == ["right"] and window.shows.x == 0.55     # the zoomed picture moves
    QTest.keyClick(window.full_picture.screenshot_button, Qt.Key.Key_G)
    assert window.shows.gray


def test_nothing_is_drawn_behind_the_full_screen(make):
    window = make(READY)
    window.full_button.click()
    window.preview.send()
    assert window.picture.image is None and window.full_picture.view.image is not None
    window.full_picture.close()
    assert window.picture.image is not None


def test_no_camera(make):
    window = make()
    assert window.camera_box.value == "Not found" and window.usb_box.value == "—"
    assert "No camera found" in window.picture.text
    for button in (window.allow_button, window.load_button, window.start_button, window.mode_button, window.full_button,
                   window.view_button):
        assert not button.isEnabled()
    assert not can_save(window)
    assert window.download_button.isEnabled() and window.file_button.isEnabled()
    assert window.world.loads == [] and window.world.kept == []


def test_allow_access_is_offered_only_while_the_boot_loader_has_no_driver(make, qapp):
    window = make(NO_DRIVER)
    assert window.camera_box.value == "No access" and window.driver_box.value == "None"
    assert window.allow_button.isEnabled() and not window.load_button.isEnabled()
    assert window.allow_button.colored                     # a driver, which stays
    window.allow_button.click()
    settle(qapp, window)
    assert window.world.allowed == [BOOT_ID] and window.world.warnings == []
    assert window.driver_box.value == "WinUSB"
    assert not window.allow_button.isEnabled()            # applied already: not again
    assert window.camera_box.value == "No firmware"


def test_allow_access_declined(make, qapp):
    window = make(NO_DRIVER)
    window.world.yes = False
    window.allow_button.click()
    settle(qapp, window)
    assert window.world.allowed == []                   # the app's own question: nothing asked of Windows
    window.world.yes = True
    window.world.allow_answer = "Windows' prompt was declined: the camera still has no driver."
    window.allow_button.click()
    settle(qapp, window)
    assert window.world.warnings == [window.world.allow_answer] and window.allow_button.isEnabled()


def test_a_slow_port_is_flagged(make):
    window = make(cam(camera.BOOT_LOADER, "WinUSB", speed=Speed(False, True)))
    assert window.usb_box.value == "USB 2" and "USB 3 port" in window.usb_box.toolTip()
    assert make(cam(camera.BOOT_LOADER, "WinUSB", speed=None)).usb_box.value == "—"


def test_a_ps4_camera_is_found_but_not_loaded(make, qapp):
    window = make(cam(camera.PS4), have_firmware=True)
    look(qapp, window, 10)
    assert window.camera_box.value == "Not usable" and window.camera_box.caption == "PS4 Camera"
    assert not window.load_button.isEnabled() and not window.allow_button.isEnabled() and window.world.loads == []


def test_load_firmware_by_hand(make, qapp):
    window = make(BOOT, have_firmware=True)
    window.auto_button.click()
    assert window.camera_box.value == "Waiting" and window.load_button.isEnabled()
    window.load_button.click()
    assert window.camera_box.value == "Loading" and not window.load_button.isEnabled()
    settle(qapp, window)
    assert window.world.loads == [(BOOT_ID, b"\x02" * 600, "reduced")]
    assert window.camera_box.value == "Ready" and window.driver_box.value == "Webcam"
    assert not window.load_button.isEnabled()


def test_the_bandwidth_setting_goes_with_the_load(make, qapp):
    window = make(BOOT, have_firmware=True)
    window.auto_button.click()
    assert window.bandwidth_button.text() == "Reduced"
    pick(window.open_bandwidths(), "Full: ")
    assert window.bandwidth_button.text() == "Full"
    window.load_button.click()
    settle(qapp, window)
    assert window.world.loads[0][2] == "full" and window.choices.get("bandwidth") == "full"


def test_a_failed_load_by_hand_is_shown(make, qapp):
    window = make(BOOT, have_firmware=True)
    window.auto_button.click()
    window.world.outcome = loader.Outcome(False, "The upload failed: no answer.")
    window.load_button.click()
    settle(qapp, window)
    assert window.world.warnings == ["The upload failed: no answer."]
    assert window.camera_box.value == "Not loaded" and window.load_button.isEnabled()


def test_loads_by_itself_once_per_plug_in(make, qapp):
    window = make(BOOT, have_firmware=True)
    window.world.outcome = loader.Outcome(False, "The upload failed: no answer.")
    assert window.world.loads == []                     # just plugged in: Windows sets it up first
    look(qapp, window, main_window.AUTO_GRACE_S)
    assert len(window.world.loads) == 1 and window.world.warnings == []     # by itself: no dialog
    assert window.camera_box.value == "Not loaded"
    look(qapp, window, 10)
    assert len(window.world.loads) == 1                 # once per plug-in
    window.world.cameras = []
    look(qapp, window)
    window.world.cameras = [BOOT]
    look(qapp, window)
    look(qapp, window, main_window.AUTO_GRACE_S)
    assert len(window.world.loads) == 2                 # plugged in again


def test_not_by_itself_when_switched_off(make, qapp):
    window = make(BOOT, have_firmware=True)
    window.auto_button.click()
    look(qapp, window, 10)
    assert window.world.loads == [] and window.choices.get("autoload") is False


def test_not_by_itself_without_firmware(make, qapp):
    window = make(BOOT)
    look(qapp, window, 10)
    assert window.world.loads == [] and window.camera_box.value == "No firmware"
    assert not window.load_button.isEnabled()


def test_the_exposure_is_kept_while_a_webcam_is_there(make, qapp):
    window = make(READY)
    assert window.world.kept == [VIDEO_ID] and window.exposure_box.value == "Auto"
    look(qapp, window, 5)
    assert window.world.kept == [VIDEO_ID]              # once, not at every look
    window.world.cameras = []
    look(qapp, window)
    assert window.world.kept == [VIDEO_ID, "closed"] and window.exposure_box.value == "—"
    window.world.cameras = [READY]                      # plugged in and loaded again: opened anew
    look(qapp, window)
    assert window.world.kept == [VIDEO_ID, "closed", VIDEO_ID]
    window.shut_down()
    assert window.world.kept[-1] == "closed"


def test_an_exposure_that_could_not_be_set_is_shown_and_tried_again_on_refresh(make, qapp):
    window = make()
    window.world.keep_error = OSError(None, "The webcam kept its own exposure.", None, 0)
    window.world.cameras = [READY]
    look(qapp, window)
    assert window.exposure_box.value == "Own" and "kept its own exposure" in window.exposure_box.toolTip()
    look(qapp, window, 5)
    assert window.world.kept == []                      # not at every look
    window.world.keep_error = None
    window.pages[main_window.CAMERA].symbols[0].click()
    settle(qapp, window)
    assert window.world.kept == [VIDEO_ID] and window.exposure_box.value == "Auto"


def test_download(make, qapp):
    window = make(get=lambda url: PINNED if url == firmware.PINNED.url else b"")
    assert window.firmware_box.value == "None"
    firmware_sha = firmware.PINNED.sha256
    try:
        object.__setattr__(firmware.PINNED, "sha256", firmware.sha256(PINNED))
        window.download_button.click()
        settle(qapp, window)
        assert firmware.read(window.firmware_home) == PINNED and window.world.warnings == []
        assert not window.download_button.isEnabled()     # the app has this file already
        assert window.download_button.toolTip() == "The app has this file already."
    finally:
        object.__setattr__(firmware.PINNED, "sha256", firmware_sha)


def test_download_failure_is_shown(make, qapp):
    window = make(get=lambda url: b"not the file")
    window.download_button.click()
    settle(qapp, window)
    assert len(window.world.warnings) == 1 and "not the expected one" in window.world.warnings[0]
    assert firmware.read(window.firmware_home) is None and window.download_button.isEnabled()


def test_use_a_file(make, tmp_path, qapp):
    window = make(BOOT)
    own = tmp_path / "own.bin"
    own.write_bytes(b"\x03" * 700)
    window.use_path(own)
    assert firmware.read(window.firmware_home) == b"\x03" * 700
    assert window.firmware_box.value == "Own file" and "not a file the app knows" in window.firmware_box.toolTip()
    assert str(tmp_path) not in window.firmware_box.toolTip() or "%" in window.firmware_box.toolTip()
    large = tmp_path / "large.bin"
    large.write_bytes(b"\0" * (firmware.MAX_SIZE + 1))
    window.use_path(large)
    assert "large.bin was not used" in window.world.warnings[0]


def test_ready_camera_and_its_preview(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    assert window.camera_box.value == "Ready" and window.camera_box.caption == "PS5 HD Camera"
    assert [mode.key for mode in window.modes] == [
        "1920x1080@30", "1280x800@60", "2560x800@60"]   # one camera first, no duplicates
    assert window.start_button.isEnabled() and window.full_button.isEnabled() and not can_save(window)
    window.start_button.click()
    assert preview.started == [Mode(1920, 1080, 30)] and window.start_button.text() == "Stop"
    preview.send()
    assert can_save(window) and window.picture.image is not None
    pick(window.open_modes(), "1280 × 800")
    assert preview.started[-1] == Mode(1280, 800, 60) and window.choices.get("mode") == "1280x800@60"
    window.start_button.click()
    assert not preview.running and window.start_button.text() == "Start"


def test_views_of_a_stereo_frame(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    assert not window.view_button.isEnabled()
    pick(window.open_modes(), "2560 × 800")
    assert window.view_button.isEnabled()
    window.start_button.click()
    preview.send(2560, 800)
    assert window.shown_image().width() == 2560
    pick(window.open_views(), "Left half")
    assert window.view_button.text() == "Left half" and window.picture.image.width() == 1280
    assert window.shown_image().width() == 1280 and window.choices.get("view") == "left"


def test_unplugging_stops_the_preview(make, qapp):
    preview = FakePreview()
    window = make(READY, preview=preview)
    window.start_button.click()
    preview.send()
    window.world.cameras = []
    look(qapp, window)
    assert not preview.running and window.modes == [] and not window.start_button.isEnabled()
    assert not can_save(window) and "No camera found" in window.picture.text


def test_a_preview_that_does_not_start_or_fails_is_shown(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    preview.problem = "The camera does not offer this mode."
    window.start_button.click()
    assert window.picture.text == preview.problem and window.start_button.text() == "Start"
    preview.problem = ""
    window.start_button.click()
    preview.running = False
    preview.failed.emit("The camera stopped: it is gone.")
    assert window.picture.text == "The camera stopped: it is gone."
    assert window.start_button.text() == "Start"


def test_full_screen_shows_the_picture_and_starts_the_preview(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    window.full_button.click()
    assert window.full_picture is not None and preview.running
    preview.send()
    assert window.full_picture.view.image is not None and "1920 × 1080" in window.full_picture.summary
    window.full_picture.close()
    assert window.full_picture is None and preview.running      # the preview runs on in the window


def test_full_screen_zoom_pan_and_gray(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    window.full_button.click()
    preview.send()
    window.pan(0.1, 0)
    assert "Zoom in first" in window.full_picture.status
    window.zoom(1)
    window.zoom(1)
    assert window.shows.zoom == 2.0 and window.last.width() == 960
    window.pan(0.1, 0)
    assert window.shows.x == 0.55
    for _ in range(6):
        window.zoom(1)
    assert "largest" in window.full_picture.status
    window.toggle_gray()
    assert window.last.format() == QImage.Format.Format_Grayscale8 and window.choices.get("gray") is True
    assert window.full_picture.gray_button.text() == "Color"


def test_full_screen_screenshot_and_recording(make, tmp_path, shown):
    preview, recording = FakePreview(), FakeRecording()
    window = make(READY, preview=preview, recording=recording)
    window.full_button.click()
    window.screenshot()
    assert "No picture to save yet" in window.full_picture.status
    preview.send()
    window.screenshot()
    saved = list((tmp_path / "Pictures").glob("*.png"))
    assert len(saved) == 1 and shown == saved and saved[0].name.startswith(APP_NAME)
    window.toggle_recording()
    path, width, height = recording.started[0]
    assert (width, height) == (1920, 1080) and path.parent == tmp_path / "Videos" and path.suffix == ".mp4"
    preview.send()
    assert recording.added == 1 and window.full_picture.record_button.text() == "Stop"
    window.step_mode(1)
    assert "Stop the recording first" in window.full_picture.status
    window.toggle_recording()
    assert recording.stopped == 1
    recording.finished.emit(str(path))
    assert "Video saved" in window.full_picture.status


def test_full_screen_mode_steps(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    window.full_button.click()
    window.step_mode(-1)
    assert "first mode" in window.full_picture.status
    window.step_mode(1)
    assert preview.started[-1] == Mode(1280, 800, 60) and window.shows.zoom == 1.0
    preview.running = False
    preview.failed.emit("The camera sends no picture in this mode.")
    assert window.full_picture is not None
    assert window.full_picture.view.text == "The camera sends no picture in this mode."
    window.step_mode(1)                                 # another mode can be tried: the preview starts again
    assert preview.running and preview.started[-1] == Mode(2560, 800, 60)


def test_closing_the_window_ends_a_recording(make):
    preview, recording = FakePreview(), FakeRecording()
    window = make(READY, preview=preview, recording=recording)
    window.full_button.click()
    preview.send()
    window.toggle_recording()
    window.close()
    assert recording.stopped == 1 and window.full_picture is None


def words(window) -> dict[str, str]:
    return {key: row[1].text() for key, row in window.settings_side.rows.items()}


def test_picture_settings_stand_beside_the_picture(make):
    window = make(READY)
    assert window.settings_button.isEnabled()
    window.settings_button.click()
    assert window.settings_side.isVisible() and window.picture.isVisible() and not window.start_button.isVisible()
    assert words(window) == {"brightness": "100", "contrast": "—", "gain": "—", "white_balance": "Automatic",
                             "flicker": "—"}
    assert not window.settings_side.rows["gain"][2].isEnabled()             # the camera does not have it
    window.settings_side.back_button.click()
    assert window.start_button.isVisible() and not window.settings_side.isVisible()


def test_without_a_ready_camera_there_are_no_picture_settings(make):
    assert not make(BOOT).settings_button.isEnabled()


def test_a_press_sets_the_camera_and_is_kept(qapp, make):
    window = make(READY)
    less, _value, more = window.settings_side.rows["brightness"]
    more.click()
    more.click()                                        # while the first is still on its way
    assert words(window)["brightness"] == "120"
    settle(qapp, window)
    assert window.world.has["brightness"].value == 120 and words(window)["brightness"] == "120"
    less.click()
    settle(qapp, window)
    assert window.choices.controls() == {"brightness": 110}


def test_the_value_and_defaults_go_back_to_the_cameras_own(qapp, make):
    window = make(READY)
    rows = window.settings_side.rows
    rows["brightness"][2].click()
    rows["white_balance"][2].click()
    settle(qapp, window)
    assert words(window)["white_balance"] == "4780 K"
    rows["white_balance"][1].click()
    settle(qapp, window)
    assert words(window)["white_balance"] == "Automatic" and window.choices.controls() == {"brightness": 110}
    window.settings_side.defaults_button.click()
    settle(qapp, window)
    assert words(window)["brightness"] == "100" and window.choices.controls() == {}


def test_a_camera_plugged_in_again_gets_the_users_settings(qapp, make):
    window = make(READY)
    window.settings_side.rows["brightness"][2].click()
    settle(qapp, window)
    window.world.cameras = []
    look(qapp, window)
    assert not window.settings_button.isEnabled() and words(window)["brightness"] == "—"
    window.world.has = {control.key: control for control in CONTROLS}       # the camera forgot them
    window.world.cameras = [READY]
    look(qapp, window)
    settle(qapp, window)
    assert window.world.asked[-1] == {"brightness": 110} and words(window)["brightness"] == "110"


def test_a_setting_the_camera_refuses_is_told_and_not_kept(qapp, make):
    window = make(READY)
    window.world.refused = {"brightness"}
    window.settings_side.rows["brightness"][2].click()
    settle(qapp, window)
    assert "did not take" in window.said and window.choices.controls() == {} and words(window)["brightness"] == "100"


def test_settings_that_are_not_readable_count_as_none(make):
    window = make(READY)
    window.choices.set("controls", "[1]")
    assert window.choices.controls() == {}
    window.choices.set("controls", '{"brightness": true, "gain": 3, "other": 4, "white_balance": "auto"}')
    assert window.choices.controls() == {"gain": 3, "white_balance": "auto"}


@pytest.mark.parametrize("size", [(1920, 1080), (1880, 1000), (1280, 720)])
def test_every_button_beside_the_picture_fits(qapp, make, size):
    window = make(READY)
    window.showNormal = lambda: None
    window.setWindowState(Qt.WindowState.WindowNoState)
    window.resize(*size)
    for buttons in ((window.start_button, window.settings_button),
                    (window.settings_side.rows["brightness"][0], window.settings_side.back_button)):
        qapp.processEvents()
        place = window.beside
        for button in buttons:
            bottom = button.mapTo(place, button.rect().bottomLeft()).y()
            assert button.isVisible() and 0 <= bottom <= place.height(), (size, bottom, place.height())
        window.open_controls()
