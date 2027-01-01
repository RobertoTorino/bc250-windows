# SPDX-License-Identifier: GPL-3.0-or-later
"""The window against a fake machine, a fake controller and a fake update: its three pages, the check for the latest
firmware, the update with its checks and its backup of the profiles, and the profiles."""

from __future__ import annotations

import json
import sys
import time

import pytest
from conftest import FakeDevice, find, machine, plug, unplug
from PyQt6.QtWidgets import QAbstractButton, QDialog, QLabel

from bc250_core.platform import private

from controller import firmware, main_window, updater
from controller.main_window import CONTROLLER, FIRMWARE, NONE, PROFILES, WARN
from test_firmware import image

NOW = 1_800_000_000.0
MONOTONIC = [5000.0]                                    # the report rate's and the idle watch's clock
WATCH = [False]                                         # whether the idle watch runs


class FakeReader:
    """Input reports for the drawing, and the battery the controller's reports give."""

    def __init__(self, info, battery=None):
        self.info = info
        self.battery = battery
        self.queue: list = []
        self.closed = False
        self.failed = False
        self.count = 0                                  # reports read, as the real reader counts them

    def read(self):
        if not self.queue:
            return None
        self.count += 1
        return self.queue.pop(0)

    def close(self):
        self.closed = True


class FakeRumble:
    def __init__(self, info, bus, v2):
        self.info, self.bus, self.v2 = info, bus, v2
        self.played: list[tuple[int, int]] = []
        self.closed = False

    def play(self, strong, weak):
        self.played.append((strong, weak))

    def close(self):
        self.closed = True


ADDRESS = "A0B1C2D3E4F5"
LATEST = json.dumps({"FwUpdate000BLatestVersion": "0x0630", "FwUpdate0044LatestVersion": "0x0217"}).encode()


@pytest.fixture
def make(qapp, tmp_path):
    windows = []
    warnings = []
    questions = []
    dialogs = []

    def ask(dialog):
        dialogs.append(dialog)
        if type(dialog) is QDialog:                     # a message
            warnings.append(dialog.findChild(QLabel).text())
            return 0
        return dialog.exec() if isinstance(dialog, FakeEditor) else 0

    def confirm(_window, question, facts, _yes):
        questions.append(f"{question}\n{facts}")
        return answers.pop(0) if answers else True
    answers: list[bool] = []

    def build(device=None, get=None, update=None, check=True, light_error=None, disconnect=None, in_use=False,
              address=ADDRESS):
        main_window.ControlSettings(main_window.INFO).set("check_at_start", check)
        device = device or FakeDevice()
        updates = []

        def fake_update(dev, data, progress):
            updates.append(data)
            progress.done = progress.total = len(data)
            if update:
                update(dev, data, progress)
        urls = []

        def fake_get(url):
            urls.append(url)
            return (get or (lambda u: LATEST if u == firmware.INFO_URL else image()))(url)
        readers, rumbles, lights = [], [], []

        def open_reader(info):
            readers.append(FakeReader(info, machine(tmp_path / "sys").batteries.get(info.instance)))
            return readers[-1]

        def open_rumble(info, bus, v2):
            rumbles.append(FakeRumble(info, bus, v2))
            return rumbles[-1]

        def set_lightbar(info, bus, rgb, sequence):
            if light_error:
                raise light_error
            lights.append((info.instance, bus, rgb))
        window = main_window.MainWindow(find=find(tmp_path / "sys"), open_device=lambda info: device,
                                        firmware_home=tmp_path / "home", get=fake_get, update=fake_update,
                                        clock=lambda: NOW, open_reader=open_reader, address=lambda node: address,
                                        disconnect=disconnect or (lambda address: ""), open_rumble=open_rumble,
                                        set_lightbar=set_lightbar, in_use=lambda path: in_use,
                                        monotonic=lambda: MONOTONIC[0], idle_state=tmp_path / "idle.json",
                                        idle_running=lambda: WATCH[0], ask=ask, confirm=confirm)
        window.device, window.updates, window.urls = device, updates, urls
        window.opened_readers, window.rumbles, window.lights = readers, rumbles, lights
        window.warnings, window.questions, window.answers, window.dialogs = warnings, questions, answers, dialogs
        windows.append(window)
        wait(qapp, lambda: window.check_job.running)
        return window

    yield build
    for window in windows:
        window.shut_down()
        window.deleteLater()


def wait(qapp, busy) -> None:
    end = time.monotonic() + 5
    while busy() and time.monotonic() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()
    assert not busy()


def values(*boxes) -> list[str]:
    return [box.value for box in boxes]


def said(window) -> str:
    return window.firmware_text.toPlainText()


def slots(window) -> list[tuple[str, str]]:
    return [(button.text(), button.caption) for button in window.slot_buttons.values()]


def test_no_controller(make):
    window = make()
    assert [page.name for page in window.pages] == ["Controller", "Firmware", "Profiles"]
    assert values(window.controller_box, window.connection_box, window.battery_box, window.rate_box, window.off_box,
                  window.installed_box, window.latest_box, window.built_box) == [NONE] * 8
    assert window.side.currentWidget() is window.connect_text and "USB-C cable" in window.connect_text.toPlainText()
    assert window.hint == "No controller is connected."
    assert "No controller found" in said(window) and not window.update_button.isEnabled()
    assert not any(button.isVisibleTo(window) for button in window.slot_buttons.values())
    assert not window.edit_button.isEnabled() and not window.backup_button.isEnabled()


def test_an_edge_with_an_update_waiting(make, tmp_path):
    plug(tmp_path / "sys")
    window = make()
    assert window.urls == [firmware.INFO_URL]                   # asked once at start
    assert values(window.controller_box, window.connection_box, window.battery_box) == ["Edge", "USB", "100 %"]
    assert window.controller_box.toolTip() == "DualSense Edge" and window.battery_box.color is None
    assert values(window.installed_box, window.latest_box, window.built_box, window.checked_box) == [
        "0x0200", "0x0217", "21-06-2024", "Today"]
    assert window.installed_box.color == WARN and window.update_button.isEnabled()
    assert window.update_button.caption == "Sends 0x0217 over USB"
    assert said(window).startswith("Firmware 0x0217 is out. The DualSense Edge runs 0x0200.\nUpdate downloads it")
    assert "saves the profiles first" in said(window) and "checks the firmware's signature" in said(window)
    assert slots(window) == [("Fn + △  Default Profile", "Can't be changed"), ("Fn + □", "Empty"),
                             ("Fn + ✕", "Empty"), ("Fn + ○", "Empty")]
    assert window.profile_text.toPlainText().startswith("Default Profile\n\nLeft stick")   # shown until one is chosen
    assert "Each its own" in window.profile_text.toPlainText()


@pytest.mark.parametrize("capacity, status, caption, orange", [
    (25, "Discharging", "Battery", False), (15, "Discharging", "Battery", True), (5, "Discharging", "Battery", True),
    (15, "Charging", "Battery, charging", False), (100, "Full", "Battery", False)])
def test_the_battery_is_orange_when_low_and_says_when_it_charges(make, tmp_path, capacity, status, caption, orange):
    plug(tmp_path / "sys", battery=(capacity, status))
    box = make().battery_box
    assert (box.value, box.caption, box.color) == (f"{capacity} %", caption, WARN if orange else None)


def test_no_check_at_start_when_switched_off_or_recent(make, tmp_path, qapp):
    plug(tmp_path / "sys")
    window = make(check=False)
    assert window.urls == [] and values(window.latest_box, window.checked_box) == [NONE, "Not yet"]
    assert "not known yet" in said(window) and window.start_button.text() == "Off"
    window.check_button.click()
    wait(qapp, lambda: window.check_job.running)
    assert window.urls == [firmware.INFO_URL] and window.latest_box.value == "0x0217"
    main_window.ControlSettings(main_window.INFO).set_latest({0x44: 0x0217}, time.strftime(
        "%Y-%m-%d %H:%M", time.localtime(NOW - 3600)))
    window = make()
    assert window.urls == [] and window.latest_box.value == "0x0217"


def test_the_check_at_start_is_switched_with_its_button(make):
    window = make()
    assert window.start_button.text() == "On" and window.start_button.color
    window.start_button.click()
    assert window.start_button.text() == "Off" and window.start_button.color is None
    assert main_window.ControlSettings(main_window.INFO).get("check_at_start") is False


def test_the_day_of_the_last_check(make):
    settings = main_window.ControlSettings(main_window.INFO)
    settings.set("checked", time.strftime("%Y-%m-%d 08:05", time.localtime(NOW - 3 * 86400)))
    window = make(get=lambda url: b"", check=False)
    assert window.checked_box.value == time.strftime("%d-%m-%Y", time.localtime(NOW - 3 * 86400))
    assert window.checked_box.toolTip().endswith(" 08:05")


def test_up_to_date(make, tmp_path):
    plug(tmp_path / "sys")
    window = make(get=lambda url: json.dumps({"FwUpdate0044LatestVersion": "0x0200"}).encode())
    assert window.latest_box.value == "0x0200" and window.installed_box.color is None
    assert window.update_button.caption == "Nothing to update" and not window.update_button.isEnabled()
    assert said(window).startswith("The DualSense Edge runs the latest official firmware.") and window.updates == []


def test_a_failed_check_is_shown(make, tmp_path):
    plug(tmp_path / "sys")

    def offline(url):
        raise OSError("Name or service not known")
    window = make(get=offline)
    assert "could not be read" in said(window) and window.latest_box.value == NONE


def test_a_dualsense_over_bluetooth(make, tmp_path):
    plug(tmp_path / "sys", product=0x0CE6, bus="bluetooth", battery=(10, "Discharging"))
    device = FakeDevice({0x20: FakeDevice().reports[0x20][:22] + b"\x0b\x00" + FakeDevice().reports[0x20][24:]})
    window = make(device=device)
    assert values(window.controller_box, window.connection_box, window.battery_box) == [
        "DualSense", "Bluetooth", "10 %"]
    assert "needs the USB cable" in said(window) and window.update_button.caption == "Needs the USB cable"
    assert not window.update_button.isEnabled() and not window.file_button.isEnabled()
    assert "has no profiles" in window.profile_text.toPlainText()
    assert not any(button.isVisibleTo(window) for button in window.slot_buttons.values())


def test_on_bluetooth_and_up_to_date_the_cable_is_not_mentioned(make, tmp_path):
    plug(tmp_path / "sys", bus="bluetooth")
    up_to_date = json.dumps({"FwUpdate0044LatestVersion": "0x0200"}).encode()      # what the fake Edge runs
    window = make(get=lambda url: up_to_date)
    assert "runs the latest official firmware" in said(window) and "USB cable" not in said(window)


def test_a_controller_that_cannot_be_read(make, tmp_path):
    plug(tmp_path / "sys")

    class Broken(FakeDevice):
        def get_feature(self, report_id):
            raise OSError(31, "A device attached to the system is not functioning")
    window = make(device=Broken())
    assert "not functioning" in window.said and "not functioning" in said(window)
    assert not window.update_button.isEnabled() and not window.vibrate_button.isEnabled()


def test_update_downloads_backs_up_and_sends(make, tmp_path, qapp):
    plug(tmp_path / "sys")
    seen = []
    window = make(update=lambda dev, data, progress: seen.append(window.update_button.text()))
    window.update_button.click()
    assert "0x0217" in window.questions[0] and "downloads it from the official update server" in window.questions[0]
    assert window.page == FIRMWARE
    wait(qapp, lambda: window.updating)
    assert window.updates == [image()] and window.warnings == []
    assert window.urls[-1].endswith("/fwupdate0044/0x0217/FWUPDATE0044.bin")
    assert firmware.read(0x44, 0x0217, tmp_path / "home") == image()
    [backup] = (tmp_path / "home" / "profiles").glob("profiles-*.json")
    assert json.loads(backup.read_text())["profiles"][0]["name"] == "Default Profile"
    assert "restarts" in said(window) and "The update ends the Bluetooth pairing" in said(window)
    assert seen == ["Updating"] and private(backup) in said(window)


def test_update_with_the_image_kept_names_its_check(make, tmp_path, qapp):
    plug(tmp_path / "sys")
    firmware.store(image(), tmp_path / "home")
    window = make()
    window.update_button.click()
    assert "not a file the app knows" in window.questions[0]
    wait(qapp, lambda: window.updating)
    assert window.urls == [firmware.INFO_URL] and window.updates == [image()]


def test_a_failed_update_is_shown(make, tmp_path, qapp):
    plug(tmp_path / "sys")

    def fail(dev, data, progress):
        raise updater.UpdateError("The controller could not write the firmware to its flash memory.")
    window = make(update=fail)
    window.update_button.click()
    wait(qapp, lambda: window.updating)
    assert "could not write" in window.warnings[0] and "did not finish" in said(window)


def test_an_unexpected_error_in_a_job_is_shown(make, tmp_path, qapp, monkeypatch):
    plug(tmp_path / "sys")
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the app's log takes it: not in a test

    def lost(url):
        raise RuntimeError("no answer")
    window = make(get=lost, check=False)
    window.check_button.click()
    wait(qapp, lambda: window.check_job.running)
    assert said(window).startswith("It stopped on an error: no answer. The app's log has the details.\n")
    assert window.check_button.isEnabled()

    def broken(dev, data, progress):
        raise RuntimeError("no flash")
    window = make(update=broken)
    window.update_button.click()
    wait(qapp, lambda: window.updating)
    assert said(window).startswith("The update did not finish. It stopped on an error: no flash. "
                                   "The app's log has the details.\n")
    assert window.warnings and not window.update_job.running


def test_update_asks_first_while_another_program_holds_the_controller(make, tmp_path, qapp):
    plug(tmp_path / "sys")
    window = make(in_use=True)
    [reader] = window.opened_readers
    window.answers[:] = [False]
    window.update_button.click()
    assert reader.closed                                # the app's own reader lets go before Windows is asked
    assert window.questions[0].startswith("Another program has the controller open. Update anyway?")
    assert len(window.questions) == 1 and window.updates == []
    window.update_button.click()
    assert "Update the DualSense Edge" in window.questions[-1]
    wait(qapp, lambda: window.updating)
    assert window.updates == [image()]


def test_the_window_stays_open_while_an_update_runs(make, tmp_path, qapp):
    plug(tmp_path / "sys")
    window = make(update=lambda dev, data, progress: time.sleep(0.2))
    window.show()
    window.update_button.click()
    assert not window.close() and "still running" in window.warnings[-1] and not window.closed
    wait(qapp, lambda: window.updating)
    assert window.close()


def test_use_a_file_refuses_one_for_another_controller(make, tmp_path):
    plug(tmp_path / "sys")
    window = make()
    path = tmp_path / "FWUPDATE000B.bin"
    path.write_bytes(image(product=0x0CE6, target=0x000B, update=0x0630))
    window.use_path(path)
    assert "was not sent" in window.warnings[0] and "target 000B" in window.warnings[0]
    assert window.questions == []


def test_use_a_file(make, tmp_path, qapp):
    plug(tmp_path / "sys")
    window = make()
    path = tmp_path / "FWUPDATE0044.bin"
    path.write_bytes(image(update=0x0216))
    window.use_path(path)
    assert "firmware 0x0216" in window.questions[0]
    wait(qapp, lambda: window.updating)
    assert window.updates == [image(update=0x0216)]


def test_reads_again_when_the_controller_comes_back(make, tmp_path):
    plug(tmp_path / "sys")
    window = make()
    assert window.installed_box.value == "0x0200"
    unplug(tmp_path / "sys")
    window.refresh()
    assert window.controller_box.value == NONE
    newer = bytearray(window.device.reports[0x20])
    newer[44:46] = (0x0217).to_bytes(2, "little")
    window.device.reports[0x20] = bytes(newer)
    plug(tmp_path / "sys", instance=5)
    window.refresh()
    assert window.installed_box.value == "0x0217" and window.update_button.caption == "Nothing to update"


def test_two_controllers_have_a_button_each(make, tmp_path):
    plug(tmp_path / "sys")
    second = plug(tmp_path / "sys", product=0x0CE6, bus="bluetooth", instance=6, battery=(40, "Discharging"))
    window = make()

    def shown():
        return [(b.text(), b.caption, bool(b.color)) for b in window.controller_buttons if b.isVisibleTo(window)]
    assert shown() == [("Edge", "USB · 100 %", True), ("DualSense", "Bluetooth · 40 %", False)]
    window.controller_buttons[1].click()
    assert window.controller_box.value == "DualSense" and window.chosen == second
    window.refresh()                                    # the next look keeps the choice
    assert [chosen for _name, _caption, chosen in shown()] == [False, True]
    unplug(tmp_path / "sys", second)
    window.refresh()
    assert shown() == [] and window.controller_box.value == "Edge"


def test_backup_by_hand(make, tmp_path, monkeypatch):
    plug(tmp_path / "sys")
    window = make()
    target = tmp_path / "mine.json"
    monkeypatch.setattr(main_window.QFileDialog, "getSaveFileName", lambda *args: (str(target), ""))
    window.backup_button.click()
    assert json.loads(target.read_text())["firmware"] == "0x0200"


def test_the_introduction_once_after_the_first_controller(make, tmp_path, qapp):
    window = make()
    window.open()
    window.finder.stop()
    qapp.processEvents()
    assert window.dialogs == []
    plug(tmp_path / "sys")
    window.refresh()
    window.refresh()                                    # it is asked for once
    qapp.processEvents()
    [intro] = window.dialogs
    assert (intro.title.text(), intro.counter.text()) == ("Your controller on the PC", "1 of 3")
    assert not intro.back_button.isEnabled()
    intro.next_button.click()
    assert intro.title.text() == "Up-to-date firmware" and intro.view.lit_parts == {"usb"}
    intro.next_button.click()
    assert intro.title.text() == "Four profiles" and intro.next_button.text() == "Start"
    assert {"fn", "back"} <= intro.view.lit_parts and not intro.skip_button.isVisibleTo(intro)
    intro.next_button.click()
    assert intro.result() == QDialog.DialogCode.Accepted
    assert main_window.ControlSettings(main_window.INFO).get("intro_seen")
    window.refresh()
    qapp.processEvents()
    assert len(window.dialogs) == 1                     # seen: not by itself again
    window.intro_button.click()
    assert len(window.dialogs) == 2


def test_the_introduction_of_a_dualsense_ends_with_its_battery(qapp):
    from controller.pages import IntroDialog
    intro = IntroDialog(False)
    intro.go(2)
    assert intro.title.text() == "The battery" and not intro.view.edge


def test_the_cable_moves_only_while_it_is_looked_at(make, tmp_path):
    window = make()
    assert window.view.timer.isActive() and window.view.lit_parts == {"usb"}
    window.open_page(FIRMWARE)
    assert not window.view.timer.isActive()
    window.open_page(CONTROLLER)
    assert window.view.timer.isActive()
    window.set_active(False)                            # another window has the focus
    assert not window.view.timer.isActive()
    window.refresh()
    assert not window.view.timer.isActive()
    window.set_active(True)
    assert window.view.timer.isActive()
    plug(tmp_path / "sys")
    window.refresh()
    assert not window.view.timer.isActive() and window.view.lit_parts == set()
    assert window.side.currentWidget() is window.controls


def test_nothing_is_read_while_another_window_has_the_focus(make, tmp_path):
    node = plug(tmp_path / "sys")
    window = make()
    [reader] = window.opened_readers
    assert window.input_timer.isActive() and window.input_timer.interval() == main_window.INPUT_MS
    window.set_active(False)
    assert reader.closed and window.readers == {} and not window.input_timer.isActive()
    assert window.finder.interval() == main_window.AWAY_MS
    window.refresh()
    assert len(window.opened_readers) == 1 and window.battery_box.value == "100 %"     # the last known
    window.set_active(True)
    assert list(window.readers) == [node] and window.input_timer.isActive()
    assert window.finder.interval() == main_window.INTERVAL_MS


def test_the_input_is_read_only_for_the_pages_that_follow_it(make, tmp_path):
    plug(tmp_path / "sys")
    window = make()
    window.open_page(FIRMWARE)
    assert not window.input_timer.isActive()
    window.open_page(PROFILES)
    assert window.input_timer.isActive() and window.input_timer.interval() == main_window.PROFILE_MS


def test_a_controller_that_leaves_shows_connect_again(make, tmp_path):
    plug(tmp_path / "sys")
    window = make()
    assert window.side.currentWidget() is window.controls
    unplug(tmp_path / "sys")
    window.refresh()
    assert window.side.currentWidget() is window.connect_text


def test_the_page_waits_for_the_controller_after_an_update(make, tmp_path, qapp):
    plug(tmp_path / "sys")
    window = make()
    window.update_button.click()
    wait(qapp, lambda: window.updating)
    unplug(tmp_path / "sys")                            # the controller restarts with its new firmware
    window.refresh()
    assert window.side.currentWidget() is window.controls and window.controller_box.value == NONE


def test_a_chosen_profile_lights_what_it_sets(make, tmp_path):
    from conftest import DEFAULT_PROFILE, profile_reports
    third = bytearray(DEFAULT_PROFILE[2][2:56])
    third[8 + 14] = 0x10                                # the left back button sends Options
    third[28] = 2                                       # left stick Precise
    square = profile_reports(0x73, "Shooter", bytes(third))
    plug(tmp_path / "sys")
    window = make(device=FakeDevice(dict(zip((0x73, 0x74, 0x75), square))))
    window.slot_buttons["Square"].click()
    assert window.profile_view.lit_parts == {"fn", "back", "sticks"} and window.slot_buttons["Square"].color
    assert slots(window)[1] == ("Fn + □  Shooter", "Its own sticks")
    text = window.profile_text.toPlainText()
    assert "Left stick         Precise" in text and "Left back button   sends Options" in text
    window.slot_buttons["Triangle"].click()
    assert window.profile_view.lit_parts == {"fn"} and window.slot_buttons["Triangle"].color
    assert window.slot_buttons["Square"].color is None and "does not change it" in window.profile_text.toPlainText()


@pytest.mark.parametrize("changes, caption", [
    ({}, "As the default"), ({28: 4, 30: 4}, "Digital sticks"), ({28: 4}, "Its own sticks"),
    ({8: 5}, "1 button changed"), ({8: 5, 9: 4}, "2 buttons changed")])
def test_a_profiles_caption_says_what_sets_it_apart(changes, caption):
    from conftest import DEFAULT_PROFILE, profile_reports
    from controller import profiles
    from controller.pages import profile_caption
    third = bytearray(DEFAULT_PROFILE[2][2:56])
    for place, value in changes.items():
        third[place] = value
    profile = profiles.parse("Square", profile_reports(0x73, "Own", bytes(third)))
    assert profile_caption(profile, active=False) == caption and profile_caption(profile, active=True) == "In use now"


def test_the_drawing_follows_the_controller_on_the_main_page(make, tmp_path):
    from controller.inputs import Reading
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    node = plug(tmp_path / "sys")
    window = make()
    [reader] = window.opened_readers
    assert reader.info.instance == node
    reader.queue.append(Reading(frozenset({"l1", "back_left"}), (0.5, 0.0, 0.0, 0.0), (0.3, 0.0)))
    window._input_ready()
    assert window.view.pressed == {"l1", "back_left"} and window.view.triggers == (0.3, 0.0)
    window.open_page(FIRMWARE)                          # off its page the drawing rests
    reader.queue.append(Reading(frozenset({"r1"})))
    window._input_ready()
    assert window.view.pressed == set() and not reader.closed      # still read, for the battery
    window.open_page(CONTROLLER)
    unplug(tmp_path / "sys")
    window.refresh()
    assert reader.closed and window.readers == {}


def test_a_controller_that_leaves_while_read_stops_the_reading(make, tmp_path):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    window = make()
    [reader] = window.opened_readers

    def gone():
        raise OSError(1167, "The device is not connected")
    reader.read, reader.failed = gone, True
    window._input_ready()                               # no reading, no error
    window.refresh()                                    # the next look closes it, and opens the controller again
    assert reader.closed and len(window.opened_readers) == 2


def test_choose_a_light_bar_colour(make, tmp_path):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    node = plug(tmp_path / "sys")
    window = make()
    assert window.lights == [] and window.view.light is None
    assert window.light_button.caption == "As the system sets it"
    window.choose_light("#ff2020")
    assert window.lights == [(node, "usb", (255, 32, 32))]
    assert main_window.ControlSettings(main_window.INFO).get("lightbar") == "#ff2020"
    assert window.view.light.name() == "#ff2020" and "keeps this color" in window.said
    assert window.light_button.caption == "Red"
    unplug(tmp_path / "sys")
    window.refresh()
    again = plug(tmp_path / "sys", instance=7)          # set again when the controller connects
    window.refresh()
    assert window.lights[-1] == (again, "usb", (255, 32, 32)) and len(window.lights) == 2


def test_a_light_bar_that_cannot_be_set_says_so(make, tmp_path):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    window = make(light_error=PermissionError(13, "Permission denied"))
    window.choose_light("#000000")
    assert "could not be set: Permission denied" in window.said


def test_the_vibration_test_runs_each_motor_with_the_drawing_shaking(make, tmp_path, qapp, monkeypatch):
    from controller import feedback
    monkeypatch.setattr(feedback, "VIBRATION_STEPS", ((0, "left", 100, 0), (30, "", 0, 0), (40, "right", 0, 100),
                                                      (70, "", 0, 0)))
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    node = plug(tmp_path / "sys")
    window = make()
    assert window.vibrate_button.isEnabled()
    sides, shake = [], window.view.shake                # every call: a slow machine runs two timers at once
    monkeypatch.setattr(window.view, "shake", lambda side: (sides.append(side), shake(side)))
    window.vibrate_button.click()
    [rumble] = window.rumbles
    assert (rumble.info.instance, rumble.bus, rumble.v2) == (node, "usb", True)     # the Edge: version 2
    assert not window.vibrate_button.isEnabled()
    end = time.monotonic() + 2
    while not rumble.closed and time.monotonic() < end:
        qapp.processEvents()
        time.sleep(0.005)
    assert rumble.closed and rumble.played == [(100, 0), (0, 0), (0, 100), (0, 0)]
    assert sides == ["left", "", "right", "", ""] and window.view.shake_side == ""
    assert window.vibrate_button.isEnabled()


def test_the_update_shows_data_flowing(make, tmp_path, qapp):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    seen_progress = []

    def slow(dev, data, progress):
        progress.total, progress.done = 100, 40
        time.sleep(0.3)
    window = make(update=slow)
    window.update_button.click()
    end = time.monotonic() + 3
    while window.updating and time.monotonic() < end:
        window.show_state()
        seen_progress.append(window.view.data_progress)
        qapp.processEvents()
        time.sleep(0.01)
    assert 0.4 in seen_progress and window.view.data_progress is None


def open_menu(qapp):
    menu = qapp.activePopupWidget()
    entries = {action.text(): action for action in menu.actions()}
    return menu, entries


def test_the_light_bars_menu(make, tmp_path, qapp, monkeypatch):
    from PyQt6.QtGui import QColor
    plug(tmp_path / "sys")
    window = make()
    window.show()
    window.light_button.click()
    menu, entries = open_menu(qapp)
    assert list(entries) == ["Blue", "Red", "Green", "Purple", "White", "Off", "Another color…"]
    entries["Off"].trigger()
    menu.close()
    assert window.lights[-1][2] == (0, 0, 0) and window.light_button.caption == "Off"
    monkeypatch.setattr(main_window.QColorDialog, "getColor", lambda *args: QColor("#123456"))
    window.pick_light()
    window.light_button.click()
    menu, entries = open_menu(qapp)
    assert [name for name, action in entries.items() if action.isChecked()] == ["Another color…"]
    menu.close()


def test_every_button_says_what_it_does(make, tmp_path):
    plug(tmp_path / "sys")
    window = make()
    missing = [button.text() for page in window.pages for button in page.contents.findChildren(QAbstractButton)
               if not button.toolTip()]
    assert [name for name in missing if name] == []


def test_the_firmware_box_shows_the_kept_files_sha256_check(make, tmp_path):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    window = make()
    assert "SHA-256" not in said(window)          # nothing downloaded yet
    firmware.store(image(), tmp_path / "home")
    window.show_state()
    text = said(window)
    assert "FWUPDATE0044-0217.bin" in text and "not a file the app knows" in text
    assert firmware.sha256(image()) in text


def test_a_known_file_is_named_as_such(make, tmp_path, monkeypatch):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    monkeypatch.setitem(firmware.KNOWN, firmware.sha256(image()), firmware.Known(0x44, 0x0217, len(image())))
    firmware.store(image(), tmp_path / "home")
    window = make()
    assert "SHA-256 checked. This is the known file 0x0217" in said(window)


def test_the_info_sheet_shows_what_the_controller_reports(make, tmp_path):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    window = make()
    rows = dict(window.info_rows(window.current()))
    assert rows["Model"] == "DualSense Edge" and rows["Installed firmware"].startswith("0x0200, built Jun 21 2024")
    assert rows["Battery"] == "100 %, full"
    assert not any(ADDRESS in value for value in rows.values())       # never the address
    window.info_button.click()
    assert "CFI-ZCP1" in window.dialogs[-1].text.text()


def test_turn_off_only_over_bluetooth(make, tmp_path):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    window = make()
    assert not window.off_button.isEnabled()                          # on the cable it stays on
    unplug(tmp_path / "sys")
    plug(tmp_path / "sys", bus="bluetooth", instance=6)
    asked = []
    window.disconnect_bluetooth = lambda address: asked.append(address) or ""
    window.refresh()
    assert window.off_button.isEnabled()
    window.off_button.click()
    assert asked == [ADDRESS]


def test_turn_off_that_fails_says_what_to_do(make, tmp_path):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys", bus="bluetooth")
    window = make(disconnect=lambda address: "Bluetooth did not let go of the controller.")
    window.off_button.click()
    assert "Hold the PS button for 10 s" in window.warnings[-1]
    window = make(address="")
    window.off_button.click()
    assert window.warnings[-1].startswith("Windows did not give the controller's Bluetooth address.")


def test_everything_fits_in_a_low_window(make, tmp_path, qapp):
    plug(tmp_path / "sys")
    window = make()
    window.resize(1280, 720)
    window.show()
    for several in (False, True):
        if several:
            plug(tmp_path / "sys", product=0x0CE6, instance=6)
            window.refresh()
        for number in (CONTROLLER, FIRMWARE, PROFILES):
            window.open_page(number)
            for _ in range(3):
                qapp.processEvents()
            page = window.pages[number].contents
            for button in page.findChildren(QAbstractButton):
                if button.isVisible():
                    corner = button.mapTo(page, button.rect().bottomRight())
                    assert corner.y() <= page.height() and corner.x() <= page.width(), button.text()


class FakeEditor:
    """The profile editor, answered: *change* turns the settings it was opened with into those it returns."""
    opened: list = []
    change = staticmethod(lambda settings: settings)
    accept = True

    def __init__(self, slot, settings, creating, parent):
        FakeEditor.opened.append((slot, settings, creating))
        self.given = settings

    def exec(self):
        return main_window.QDialog.DialogCode.Accepted if FakeEditor.accept else main_window.QDialog.DialogCode.Rejected

    def settings(self):
        return FakeEditor.change(self.given)


@pytest.fixture
def editor(monkeypatch):
    FakeEditor.opened, FakeEditor.change, FakeEditor.accept = [], staticmethod(lambda settings: settings), True
    monkeypatch.setattr(main_window, "ProfileEditor", FakeEditor)
    monkeypatch.setattr(main_window.profiles.time, "sleep", lambda seconds: None)
    return FakeEditor


def test_the_actions_follow_the_chosen_profile_but_not_on_the_default(make, tmp_path):
    from conftest import profile_reports
    plug(tmp_path / "sys")
    device = FakeDevice(dict(zip((0x76, 0x77, 0x78), profile_reports(0x76, "Racing"))))
    window = make(device=device)

    def actions():
        return window.edit_button.text(), window.edit_button.isEnabled(), window.clear_button.isEnabled()
    assert actions() == ("Edit", False, False) and "does not change the default" in window.edit_button.toolTip()
    window.slot_buttons["Square"].click()
    assert actions() == ("Create", True, False)
    window.slot_buttons["Cross"].click()
    assert actions() == ("Edit", True, True)


def test_over_bluetooth_the_profiles_cannot_be_changed(make, tmp_path):
    plug(tmp_path / "sys", bus="bluetooth")
    window = make()
    window.slot_buttons["Square"].click()
    assert not window.edit_button.isEnabled() and "USB cable" in window.edit_button.toolTip()


def test_create_starts_from_the_default_backs_up_and_writes(make, tmp_path, editor):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    editor.change = staticmethod(
        lambda s: main_window.dataclasses.replace(s, name="Shooter", triggers=(0, 128, 0, 255)))
    window = make()
    window.slot_buttons["Square"].click()
    window.edit_button.click()
    [(slot, given, creating)] = editor.opened
    assert slot == "Square" and creating and given.name == "New profile" and given.buttons == tuple(range(16))
    assert [r[0] for r in window.device.sent] == [0x60] * 3
    assert window.device.sent[1][28:44] != bytes(16)                    # a new profile gets its own ID
    assert slots(window)[1] == ("Fn + □  Shooter", "Shorter triggers")
    assert "0 to 50 %" in window.profile_text.toPlainText()
    assert window.chosen_slot == "Square" and window.warnings == []
    [backup] = (tmp_path / "home" / "profiles").glob("profiles-*.json")
    assert json.loads(backup.read_text())["profiles"][1]["empty"] is True   # taken before the write


def test_edit_keeps_the_profiles_own_bytes(make, tmp_path, editor):
    from conftest import profile_reports
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    racing = profile_reports(0x76, "Racing")
    racing = (racing[0], racing[1][:28] + bytes(range(1, 17)) + racing[1][44:], racing[2])
    editor.change = staticmethod(lambda s: main_window.dataclasses.replace(s, name="Racing 2"))
    window = make(device=FakeDevice(dict(zip((0x76, 0x77, 0x78), racing))))
    window.slot_buttons["Cross"].click()
    window.edit_button.click()
    assert not editor.opened[0][2] and editor.opened[0][1].name == "Racing"
    sent = window.device.sent
    assert [r[0] for r in sent] == [0x61] * 3 and sent[1][28:44] == bytes(range(1, 17))
    assert slots(window)[2][0] == "Fn + ✕  Racing 2"


def test_a_cancelled_editor_writes_nothing(make, tmp_path, editor):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    editor.accept = False
    window = make()
    window.slot_buttons["Circle"].click()
    window.edit_button.click()
    assert window.device.sent == [] and not (tmp_path / "home" / "profiles").exists()


def test_clear_asks_backs_up_and_empties(make, tmp_path, editor):
    from conftest import profile_reports
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    window = make(device=FakeDevice(dict(zip((0x79, 0x7A, 0x7B), profile_reports(0x79, "Old")))))
    window.slot_buttons["Circle"].click()
    window.clear_button.click()
    assert "Remove Old from Fn + Circle?" in window.questions[-1]
    assert window.device.sent == [bytes([0x68, 4]) + bytes(62)]
    assert slots(window)[3] == ("Fn + ○", "Empty") and window.warnings == []
    assert list((tmp_path / "home" / "profiles").glob("profiles-*.json"))


def test_a_write_the_controller_refuses_says_so_with_the_backup(make, tmp_path, editor, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")

    class Deaf(FakeDevice):
        def set_feature(self, data):
            self.sent.append(bytes(data))
    window = make(device=Deaf())
    window.slot_buttons["Square"].click()
    window.edit_button.click()
    assert "did not keep the profile in Fn + Square" in window.warnings[-1]
    assert "The profiles from before are saved in %USERPROFILE%" in window.warnings[-1]
    assert str(tmp_path) not in window.warnings[-1]                     # no user name on the screen
    assert slots(window)[1] == ("Fn + □", "Empty")


def test_the_active_profile_is_marked_and_follows_fn(make, tmp_path):
    from controller.inputs import Reading
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    window = make()
    [reader] = window.opened_readers

    def in_use():
        return [caption == "In use now" for _word, caption in slots(window)]
    window.open_page(PROFILES)
    assert not any(in_use())
    reader.queue.append(Reading(profile="Triangle"))
    window._input_ready()
    assert in_use() == [True, False, False, False]
    reader.queue.append(Reading(profile="Square"))                     # Fn + Square
    window._input_ready()
    assert in_use() == [False, True, False, False] and window.slot_buttons["Square"].color     # shown with it
    window.slot_buttons["Circle"].click()                               # chosen: Fn no longer changes what shows
    reader.queue.append(Reading(profile="Triangle"))
    window._input_ready()
    assert in_use() == [True, False, False, False] and window.shown_profile().slot == "Circle"


def test_the_report_rate_in_its_box(make, tmp_path):
    from controller.inputs import Reading
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys", bus="bluetooth")
    MONOTONIC[0] = 5000.0
    window = make()
    assert window.rate_box.value == "—"
    [reader] = window.opened_readers
    reader.queue += [Reading(profile="Square")] * 3
    for _ in range(3):
        window._input_ready()
    MONOTONIC[0] += 1.0
    window.show_state()                                 # a second's count starts here
    reader.queue += [Reading(profile="Square")] * 250
    for _ in range(250):
        window._input_ready()
    MONOTONIC[0] += 1.0
    window.show_state()
    assert window.rate_box.value == "250 Hz"


def test_the_idle_choice_is_saved_for_the_watch(make, qapp):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    window = make()
    window.show()
    assert window.idle_button.text() == "10 minutes"                    # the PS5's shortest, by default
    window.idle_button.click()
    menu, entries = open_menu(qapp)
    assert list(entries) == ["Never", "10 minutes", "30 minutes", "60 minutes"] and entries["10 minutes"].isChecked()
    entries["30 minutes"].trigger()
    menu.close()
    assert window.idle_button.text() == "30 minutes"
    assert main_window.ControlSettings(main_window.INFO).get("idle_minutes") == 30
    from controller import idle
    assert idle.minutes_setting()() == 30                               # what the watch reads


def test_the_off_box_counts_down_while_the_watch_runs(make, tmp_path):
    from controller import idle
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    node = plug(tmp_path / "sys", bus="bluetooth")
    MONOTONIC[0] = 5000.0
    WATCH[0] = False
    state = tmp_path / "idle.json"
    state.write_text(json.dumps({"last_used": {idle.key(node): MONOTONIC[0] - 180}}))
    window = make()
    window.show_state()
    assert window.off_box.value == "—" and "not running" in window.off_box.toolTip()   # a file left behind
    WATCH[0] = True
    window.show_state()
    assert window.off_box.value == "7:00"                  # 10 minutes, 3 used up
    state.write_text(json.dumps({"last_used": {idle.key(node): MONOTONIC[0] - 570}}))
    window.show_state()
    assert window.off_box.value == "0:30"
    window.choose_idle(0)
    assert window.off_box.value == "Never"
    WATCH[0] = False


def test_on_the_cable_the_off_box_says_cable(make, tmp_path):
    main_window.ControlSettings(main_window.INFO).set("intro_seen", True)
    plug(tmp_path / "sys")
    window = make()
    assert window.off_box.value == "Cable"
