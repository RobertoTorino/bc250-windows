# SPDX-License-Identifier: GPL-3.0-or-later
"""The window (main_window.py): it opens with the suite's header, shows what it found of the camera, offers Allow
access only while the bootloader has no driver, loads the firmware by hand and by itself once per plug-in, keeps the
exposure on automatic while a webcam is there, downloads or takes a firmware file, and shows the picture in the
window and full screen. Fakes stand in for the camera, Windows' prompt, the download and the camera's frames."""

from __future__ import annotations

import time

import pytest
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QMessageBox

from webcam import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, camera, firmware, loader, main_window
from webcam.camera import Camera
from webcam.devices import Device, Speed
from webcam.main_window import MainWindow
from webcam.modes import Mode

HUB = "USB\\VID_0BDA&PID_0411\\6&1&0&2"
BOOT_ID = "USB\\VID_05A9&PID_0580\\7&1&0&1"
VIDEO_ID = "USB\\VID_05A9&PID_058C&MI_00\\8&1&0&0000"
FAST = Speed(True, True)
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


@pytest.fixture
def make(qapp, tmp_path, monkeypatch):
    windows = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda _p, _t, text, *a, **k: warnings.append(text))

    def _make(*cameras: Camera, have_firmware: bool = False, **fakes):
        world = World()
        world.cameras = list(cameras)
        world.warnings = warnings
        home = tmp_path / "firmware"
        if have_firmware:
            firmware.store(b"\x02" * 600, home)
        window = MainWindow(find=lambda: list(world.cameras), allow=world.allow, load=world.load,
                            open_device=lambda instance: None, keep=world.keep, firmware_home=home,
                            preview=fakes.pop("preview", None) or FakePreview(), camera_modes=lambda: world.modes,
                            clock=lambda: world.now, recording=fakes.pop("recording", None) or FakeRecording(),
                            pictures=lambda: tmp_path / "Pictures", videos=lambda: tmp_path / "Videos", **fakes)
        window.timer.stop()                 # the tests look when they mean to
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
                                           window.download_job)):
            qapp.processEvents()
            return
        time.sleep(0.01)
    raise AssertionError("a job did not finish")


def look(qapp, window, seconds: float = 0.0) -> None:
    window.world.now += seconds
    window._look()
    settle(qapp, window)


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_window_opens_with_the_suites_header(make):
    window = make()
    assert window.windowTitle() == APP_NAME
    # No words beside the name: the state is a symbol at the right end, None the stretch.
    row = [window.header.title_row.itemAt(i).widget() for i in range(window.header.title_row.count())]
    assert row == [window.header.title, None, window.state, window.refresh_button, window.info]
    assert [box.caption.text() for box in (window.camera_box, window.usb_box, window.driver_box,
                                           window.firmware_box, window.exposure_box)] == [
        "Camera", "USB", "Driver", "Firmware", "Exposure"]
    assert window.width() == window.card_width(window.camera_box.minimumWidth())
    assert "apps/webcam/" in main_window.ABOUT and "#usb-bandwidth" in main_window.BANDWIDTH_INFO


def test_no_camera(make):
    window = make()
    assert window.state.text() == "No camera" and window.camera_box.value.text() == "—"
    assert "No camera found" in window.picture.text()
    for pill in (window.allow_pill, window.load_pill, window.preview_pill, window.save_pill, window.full_pill):
        assert not pill.isEnabled()
    assert window.download_pill.isEnabled() and window.file_pill.isEnabled()
    assert window.world.loads == [] and window.world.kept == []


def test_allow_access_is_offered_only_while_the_boot_loader_has_no_driver(make, qapp):
    window = make(NO_DRIVER)
    assert window.state.text() == "No access" and window.driver_box.value.text() == "None"
    assert window.allow_pill.isEnabled() and not window.load_pill.isEnabled()
    window.allow_pill.click()
    settle(qapp, window)
    assert window.world.allowed == [BOOT_ID] and window.world.warnings == []
    assert window.driver_box.value.text() == "WinUSB"
    assert not window.allow_pill.isEnabled()            # applied already: not again
    assert window.state.text() == "Needs its firmware"


def test_allow_access_declined(make, qapp, monkeypatch):
    window = make(NO_DRIVER)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    window.allow_pill.click()
    settle(qapp, window)
    assert window.world.allowed == []                   # the app's own question: nothing asked of Windows
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    window.world.allow_answer = "Windows' prompt was declined: the camera still has no driver."
    window.allow_pill.click()
    settle(qapp, window)
    assert window.world.warnings == [window.world.allow_answer] and window.allow_pill.isEnabled()


def test_a_slow_port_is_flagged(make):
    window = make(cam(camera.BOOT_LOADER, "WinUSB", speed=Speed(False, True)))
    assert window.usb_box.value.text() == "USB 2" and "USB 3 port" in window.usb_box.toolTip()
    assert make(cam(camera.BOOT_LOADER, "WinUSB", speed=None)).usb_box.value.text() == "—"


def test_a_ps4_camera_is_found_but_not_loaded(make, qapp):
    window = make(cam(camera.PS4), have_firmware=True)
    look(qapp, window, 10)
    assert window.state.text() == "PS4 Camera" and window.camera_box.value.text() == "PS4 Camera"
    assert not window.load_pill.isEnabled() and not window.allow_pill.isEnabled() and window.world.loads == []


def test_load_firmware_by_hand(make, qapp):
    window = make(BOOT, have_firmware=True)
    window.autoload.setChecked(False)
    assert window.state.text() == "Waiting for its firmware" and window.load_pill.isEnabled()
    window.load_pill.click()
    assert window.state.text() == "Loading the firmware" and not window.load_pill.isEnabled()
    settle(qapp, window)
    assert window.world.loads == [(BOOT_ID, b"\x02" * 600, "reduced")]
    assert window.state.text() == "Ready" and window.driver_box.value.text() == "Webcam"
    assert not window.load_pill.isEnabled()


def test_the_bandwidth_setting_goes_with_the_load(make, qapp):
    window = make(BOOT, have_firmware=True)
    window.autoload.setChecked(False)
    assert window.bandwidth_combo.currentData() == "reduced"
    window.bandwidth_combo.setCurrentIndex(window.bandwidth_combo.findData("full"))
    window.bandwidth_combo.activated.emit(window.bandwidth_combo.currentIndex())
    window.load_pill.click()
    settle(qapp, window)
    assert window.world.loads[0][2] == "full" and window.settings.get("bandwidth") == "full"


def test_a_failed_load_by_hand_is_shown(make, qapp):
    window = make(BOOT, have_firmware=True)
    window.autoload.setChecked(False)
    window.world.outcome = loader.Outcome(False, "The upload failed: no answer.")
    window.load_pill.click()
    settle(qapp, window)
    assert window.world.warnings == ["The upload failed: no answer."]
    assert window.state.text() == "Firmware not loaded" and window.load_pill.isEnabled()


def test_loads_by_itself_once_per_plug_in(make, qapp):
    window = make(BOOT, have_firmware=True)
    window.world.outcome = loader.Outcome(False, "The upload failed: no answer.")
    assert window.world.loads == []                     # just plugged in: Windows sets it up first
    look(qapp, window, main_window.AUTO_GRACE_S)
    assert len(window.world.loads) == 1 and window.world.warnings == []     # by itself: no dialog
    assert window.state.text() == "Firmware not loaded"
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
    window.autoload.setChecked(False)
    look(qapp, window, 10)
    assert window.world.loads == [] and window.settings.get("autoload") is False


def test_not_by_itself_without_firmware(make, qapp):
    window = make(BOOT)
    look(qapp, window, 10)
    assert window.world.loads == [] and window.state.text() == "Needs its firmware"
    assert not window.load_pill.isEnabled()


def test_the_exposure_is_kept_while_a_webcam_is_there(make, qapp):
    window = make(READY)
    assert window.world.kept == [VIDEO_ID] and window.exposure_box.value.text() == "Auto"
    look(qapp, window, 5)
    assert window.world.kept == [VIDEO_ID]              # once, not at every look
    window.world.cameras = []
    look(qapp, window)
    assert window.world.kept == [VIDEO_ID, "closed"] and window.exposure_box.value.text() == "—"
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
    assert window.exposure_box.value.text() == "Own" and "kept its own exposure" in window.exposure_box.toolTip()
    look(qapp, window, 5)
    assert window.world.kept == []                      # not at every look
    window.world.keep_error = None
    window.refresh_button.click()
    settle(qapp, window)
    assert window.world.kept == [VIDEO_ID] and window.exposure_box.value.text() == "Auto"


def test_download(make, qapp):
    window = make(get=lambda url: PINNED if url == firmware.PINNED.url else b"")
    assert window.firmware_box.value.text() == "None"
    firmware_sha = firmware.PINNED.sha256
    try:
        object.__setattr__(firmware.PINNED, "sha256", firmware.sha256(PINNED))
        window.download_pill.click()
        settle(qapp, window)
        assert firmware.read(window.firmware_home) == PINNED and window.world.warnings == []
        assert not window.download_pill.isEnabled()     # the app has this file already
        assert window.download_pill.toolTip() == "The app has this file already."
    finally:
        object.__setattr__(firmware.PINNED, "sha256", firmware_sha)


def test_download_failure_is_shown(make, qapp):
    window = make(get=lambda url: b"not the file")
    window.download_pill.click()
    settle(qapp, window)
    assert len(window.world.warnings) == 1 and "not the expected one" in window.world.warnings[0]
    assert firmware.read(window.firmware_home) is None and window.download_pill.isEnabled()


def test_use_a_file(make, tmp_path, qapp):
    window = make(BOOT)
    own = tmp_path / "own.bin"
    own.write_bytes(b"\x03" * 700)
    window.use_path(own)
    assert firmware.read(window.firmware_home) == b"\x03" * 700
    assert window.firmware_box.value.text() == "Own file" and "not a file the app knows" in window.firmware_box.toolTip()
    assert str(tmp_path) not in window.firmware_box.toolTip() or "%" in window.firmware_box.toolTip()
    large = tmp_path / "large.bin"
    large.write_bytes(b"\0" * (firmware.MAX_SIZE + 1))
    window.use_path(large)
    assert "large.bin was not used" in window.world.warnings[0]


def test_ready_camera_and_its_preview(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    assert window.state.text() == "Ready" and window.camera_box.value.text() == "PS5 HD Camera"
    assert [window.mode_combo.itemData(i) for i in range(window.mode_combo.count())] == [
        "1920x1080@30", "1280x800@60", "2560x800@60"]   # one camera first, no duplicates
    assert window.preview_pill.isEnabled() and window.full_pill.isEnabled() and not window.save_pill.isEnabled()
    window.preview_pill.click()
    assert preview.started == [Mode(1920, 1080, 30)] and window.preview_pill.text() == "Stop preview"
    preview.send()
    assert window.save_pill.isEnabled() and not window.picture.pixmap().isNull()
    window.mode_combo.setCurrentIndex(1)
    window.mode_combo.activated.emit(1)
    assert preview.started[-1] == Mode(1280, 800, 60) and window.settings.get("mode") == "1280x800@60"
    window.preview_pill.click()
    assert not preview.running and window.preview_pill.text() == "Start preview"


def test_views_of_a_stereo_frame(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    assert not window.view_combo.isEnabled()
    window.mode_combo.setCurrentIndex(2)
    window.mode_combo.activated.emit(2)
    assert window.view_combo.isEnabled()
    window.preview_pill.click()
    preview.send(2560, 800)
    assert window.shown_image().width() == 2560
    window.view_combo.setCurrentIndex(window.view_combo.findData("left"))
    window.view_combo.activated.emit(window.view_combo.currentIndex())
    assert window.shown_image().width() == 1280 and window.settings.get("view") == "left"


def test_unplugging_stops_the_preview(make, qapp):
    preview = FakePreview()
    window = make(READY, preview=preview)
    window.preview_pill.click()
    preview.send()
    window.world.cameras = []
    look(qapp, window)
    assert not preview.running and window.mode_combo.count() == 0 and not window.preview_pill.isEnabled()
    assert not window.save_pill.isEnabled() and "No camera found" in window.picture.text()


def test_a_preview_that_does_not_start_or_fails_is_shown(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    preview.problem = "The camera does not offer this mode."
    window.preview_pill.click()
    assert window.picture.text() == preview.problem and window.preview_pill.text() == "Start preview"
    preview.problem = ""
    window.preview_pill.click()
    preview.running = False
    preview.failed.emit("The camera stopped: it is gone.")
    assert window.picture.text() == "The camera stopped: it is gone."
    assert window.preview_pill.text() == "Start preview"


def test_full_screen_shows_the_picture_and_starts_the_preview(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    window.full_pill.click()
    assert window.full is not None and preview.running
    preview.send()
    assert window.full.view.image is not None and "1920 × 1080" in window.full.summary.text()
    window.full.close()
    assert window.full is None and preview.running      # the preview runs on in the window


def test_full_screen_zoom_pan_and_gray(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    window.full_pill.click()
    preview.send()
    window.pan(0.1, 0)
    assert "Zoom in first" in window.full.status.text()
    window.zoom(1)
    window.zoom(1)
    assert window.look.zoom == 2.0 and window.last.width() == 960
    window.pan(0.1, 0)
    assert window.look.x == 0.55
    for _ in range(6):
        window.zoom(1)
    assert "largest" in window.full.status.text()
    window.toggle_gray()
    assert window.last.format() == QImage.Format.Format_Grayscale8 and window.settings.get("gray") is True
    assert window.full.gray_button.text() == "Color"


def test_full_screen_screenshot_and_recording(make, tmp_path, shown):
    preview, recording = FakePreview(), FakeRecording()
    window = make(READY, preview=preview, recording=recording)
    window.full_pill.click()
    window.screenshot()
    assert "No picture to save yet" in window.full.status.text()
    preview.send()
    window.screenshot()
    saved = list((tmp_path / "Pictures").glob("*.png"))
    assert len(saved) == 1 and shown == saved and saved[0].name.startswith(APP_NAME)
    window.toggle_recording()
    path, width, height = recording.started[0]
    assert (width, height) == (1920, 1080) and path.parent == tmp_path / "Videos" and path.suffix == ".mp4"
    preview.send()
    assert recording.added == 1 and window.full.record_button.text() == "Stop"
    window.step_mode(1)
    assert "Stop the recording first" in window.full.status.text()
    window.toggle_recording()
    assert recording.stopped == 1
    recording.finished.emit(str(path))
    assert "Video saved" in window.full.status.text()


def test_full_screen_mode_steps(make):
    preview = FakePreview()
    window = make(READY, preview=preview)
    window.full_pill.click()
    window.step_mode(-1)
    assert "first mode" in window.full.status.text()
    window.step_mode(1)
    assert preview.started[-1] == Mode(1280, 800, 60) and window.look.zoom == 1.0
    preview.running = False
    preview.failed.emit("The camera sends no picture in this mode.")
    assert window.full is not None and window.full.view.text == "The camera sends no picture in this mode."
    window.step_mode(1)                                 # another mode can be tried: the preview starts again
    assert preview.running and preview.started[-1] == Mode(2560, 800, 60)


def test_closing_the_window_ends_a_recording(make):
    preview, recording = FakePreview(), FakeRecording()
    window = make(READY, preview=preview, recording=recording)
    window.full_pill.click()
    preview.send()
    window.toggle_recording()
    window.close()
    assert recording.stopped == 1 and window.full is None
