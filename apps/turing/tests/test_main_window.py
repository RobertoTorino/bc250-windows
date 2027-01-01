# SPDX-License-Identifier: GPL-3.0-or-later
"""The window with a fake link and fixed readings: the states, the settings it hands the link, the frame it sends
(size, orientation and position), a look tried in the window's picture only, the clock, the weather's place, saving,
the Startup shortcut, and that it rests when there is nothing to draw for."""

from __future__ import annotations

import sys

import pytest
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QAbstractButton, QDialog, QFileDialog

from bc250_core import presses
from bc250_core.sensors import Reading
from turing_screen import autostart, main_window, render, screen, weather
from turing_screen.link import State
from conftest import wait_until

FOUND = screen.Found("COM3", "UsbMonitor", "USB35INCHIPSV2")
# Network adapters as Windows' counter Network Interface names them (a PC, 07-12-2026)
WIRED, WIFI = "Realtek PCIe GbE Family Controller", "Intel[R] Wi-Fi 6E AX210 160MHz"
FIVE_INCH = screen.MODELS[bytes([2] * 6)]


class FakeLink(QObject):
    state_changed = pyqtSignal(object)
    sent = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.frames: list[tuple[bytes, int, int]] = []
        self.brightness: list[int] = []
        self.power: list[bool] = []
        self.started = False
        self.stopped: bool | None = None

    def start(self):
        self.started = True

    def show(self, frame, width, height):
        self.frames.append((frame, width, height))

    def set_brightness(self, percent):
        self.brightness.append(percent)

    def set_power(self, on):
        self.power.append(on)

    def stop(self, screen_off=True):
        self.stopped = screen_off


class FakeSensors:
    interface: str | None = None
    closed = False
    reads = 0

    def read(self) -> Reading:
        self.reads += 1
        return Reading(cpu_load=10, gpu_load=30, cpu_temp=55, gpu_temp=60)

    def interfaces(self) -> list[str]:
        return [WIFI, WIRED]

    def close(self) -> None:
        self.closed = True


BERLIN = weather.Place("Berlin", "State of Berlin", "Germany", 52.52, 13.41)


class FakeOpenMeteo:
    """Open-Meteo's answers, as recorded 22-10-2026 (trimmed), and the requests it got."""

    def __init__(self, fail: bool = False):
        self.requests: list[tuple[str, dict]] = []
        self.fail = fail

    def __call__(self, url: str, params: dict) -> dict:
        self.requests.append((url, params))
        if self.fail:
            raise weather.WeatherError("The app cannot reach Open-Meteo. Check the network.")
        if url == weather.GEOCODE_URL:
            return {"results": [{"name": "Berlin", "admin1": "State of Berlin", "country": "Germany",
                                 "latitude": 52.52, "longitude": 13.41}]}
        return {"current": {"temperature_2m": 11.8, "weather_code": 2, "wind_speed_10m": 10.7,
                            "relative_humidity_2m": 64}}


class Shortcuts:
    """platform.make_shortcut: writes an empty file where Windows would write the shortcut."""

    def __init__(self):
        self.made: list[tuple] = []

    def __call__(self, link, target, arguments="", **_options):
        self.made.append((link, target, arguments))
        link.parent.mkdir(parents=True, exist_ok=True)
        link.write_bytes(b"")


@pytest.fixture
def shortcuts(monkeypatch):
    made = Shortcuts()
    monkeypatch.setattr(autostart.platform, "make_shortcut", made)
    monkeypatch.setattr(autostart.set_enabled, "__defaults__", (None, made))
    return made


@pytest.fixture
def make(qapp, tmp_path, shortcuts):
    made = []

    def make(fetch=None, ask=None):
        link = FakeLink()
        window = main_window.MainWindow(sensors=FakeSensors(), link=link, startup=tmp_path / "Startup",
                                        fetch=fetch or FakeOpenMeteo(),
                                        ask=ask or (lambda dialog: QDialog.DialogCode.Rejected))
        window.every_second.stop()
        made.append(window)
        return window, link

    yield make
    for window in made:
        window.close()


def entry(menu, text):
    """The entry of *menu* with *text*."""
    return next(action for action in menu.actions() if action.text() == text)


def checked(menu) -> list[str]:
    return [action.text() for action in menu.actions() if action.isChecked()]


def framed(button) -> bool:
    return button.color is not None


def test_starts_the_link_and_sends_a_frame(make):
    window, link = make()
    assert link.started and link.brightness == [50]
    frame, width, height = link.frames[-1]
    assert (width, height) == (320, 480) and len(frame) == 320 * 480 * 2
    assert window.state_text.toPlainText().startswith("No screen found.")


def test_states(make):
    window, link = make()
    link.state_changed.emit(State("resetting", FOUND))
    assert window.state_text.toPlainText().startswith("Starting the screen.") and not window.power_button.isEnabled()
    assert window.hint == ""
    link.state_changed.emit(State("connected", FOUND, screen.TURING_35))
    assert window.state_text.toPlainText().startswith("The screen is connected.") and window.power_button.isEnabled()
    assert window.hint == main_window.HINTS[main_window.SCREEN]
    assert window.model_box.value == 'Turing 3.5"' and window.model_box.toolTip() == screen.TURING_35.name
    assert window.port_box.value == "COM3" and window.size_box.value == "320×480"
    link.state_changed.emit(State("error", message="The screen stopped answering"))
    assert "The screen stopped answering" in window.state_text.toPlainText() and window.model_box.value == "—"
    assert window.model_box.color == main_window.WARN and not window.power_button.isEnabled()


def test_the_frame_is_the_picture_as_drawn(make):
    window, link = make()
    upright = render.rgb565(render.for_screen(
        render.draw(window.reading, window.shown_tiles(), 320, 480, render.QColor(main_window.ACCENT)), 0))
    assert window.choices.get("title") == render.TITLE and window.choices.get("theme") == render.DEFAULT_THEME
    assert link.frames[-1][0] == upright


def test_a_larger_screen_gets_frames_of_its_size(make):
    window, link = make()
    link.state_changed.emit(State("connected", FOUND, FIVE_INCH))
    frame, width, height = link.frames[-1]
    assert (width, height) == (480, 800) and len(frame) == 480 * 800 * 2


def test_landscape_is_turned_for_the_screen(make):
    window, link = make()
    link.state_changed.emit(State("connected", FOUND, screen.TURING_35))
    menu = window.open_orientations()
    assert checked(menu) == ["Portrait"]
    entry(menu, "Landscape, upside down").trigger()
    assert window.picture_size() == (480, 320) and window.size_box.value == "480×320"
    assert (window.stand_button.text(), window.stand_button.caption) == ("Landscape", "Upside down")
    frame, width, height = link.frames[-1]
    assert (width, height) == (320, 480) and len(frame) == 320 * 480 * 2
    assert all((each.image.width(), each.image.height()) == (480, 320) for each in window.previews)


def test_everything_fits_in_a_low_window(make, qapp):
    window, _ = make()
    window.resize(1280, 720)
    window.show()
    for number in range(4):
        window.open_page(number)
        for _ in range(3):
            qapp.processEvents()
        page = window.pages[number].contents
        for button in page.findChildren(QAbstractButton):
            corner = button.mapTo(page, button.rect().bottomRight())
            assert corner.y() <= page.height() and corner.x() <= page.width(), button.text()


def test_the_last_update_has_a_box(make):
    window, link = make()
    link.sent.emit(3200)
    assert window.sent_box.value == "—"                                  # nothing connected
    link.state_changed.emit(State("connected", FOUND, screen.TURING_35))
    link.sent.emit(3200)
    assert window.sent_box.value == "3.2 KB"
    link.state_changed.emit(State("searching"))
    assert window.sent_box.value == "—"


def test_settings_go_to_the_link_and_are_kept(make):
    window, link = make()
    link.state_changed.emit(State("connected", FOUND, screen.TURING_35))
    entry(window.open_brightness(), "80 %").trigger()
    window.power_button.click()
    window.tile_buttons["disk"].click()
    window.tile_buttons["cpu"].click()
    assert link.brightness[-1] == 80 and link.power == [False] and window.power_button.text() == "Turn on"
    window.power_button.click()
    assert link.power == [False, True] and window.power_button.text() == "Turn off"
    window2, link2 = make()
    assert window2.brightness_button.text() == "80 %" and link2.brightness == [80]
    assert window2.shown_tiles() == ["gpu", "vram", "ram", "net"]
    assert window2.tile_buttons["cpu"].caption == "Hidden" and not framed(window2.tile_buttons["cpu"])
    assert window2.tile_buttons["gpu"].caption == "Shown" and framed(window2.tile_buttons["gpu"])


def test_a_brightness_between_the_steps_is_kept(make):
    window, _ = make()
    window.set_brightness(37)
    menu = window.open_brightness()
    assert checked(menu) == ["37 %"] and len(menu.actions()) == 12


def test_autostart_and_quit(make, tmp_path, shortcuts):
    window, link = make()
    assert window.start_button.text() == "Off"
    window.start_button.click()
    link_path, target, arguments = shortcuts.made[0]
    assert link_path == tmp_path / "Startup" / "Win Screen Manager.lnk" and link_path.is_file()
    assert target.name.lower() == "pythonw.exe" and arguments.endswith(f" {autostart.MINIMIZED_FLAG}")
    window2, _ = make()
    assert window2.start_button.text() == "On" and framed(window2.start_button)
    window2.start_button.click()
    assert not link_path.exists() and window2.start_button.text() == "Off"
    window.quit_button.click()
    window.shut_down()
    assert link.stopped is False and window.source.closed


def test_a_shortcut_windows_did_not_write(make, monkeypatch, shortcuts):
    def refuse(*_args, **_options):
        raise RuntimeError("Could not write the shortcut")
    monkeypatch.setattr(autostart.set_enabled, "__defaults__", (None, refuse))
    window, _ = make()
    window.start_button.click()
    assert "Could not write the shortcut" in window.said and window.start_button.text() == "Off"


def test_it_rests_without_a_screen_while_nobody_looks(make):
    window, link = make()
    reads, frames = window.source.reads, len(link.frames)
    window.second()                                                      # not shown: nothing to draw for
    assert (window.source.reads, len(link.frames)) == (reads, frames)
    window.show()
    window.second()
    assert window.source.reads == reads + 1
    window.set_active(False)
    window.second()
    assert window.source.reads == reads + 1
    link.state_changed.emit(State("connected", FOUND, screen.TURING_35))    # the screen came: a new picture at once
    assert window.source.reads == reads + 2 and len(link.frames) > frames + 1
    window.second()
    assert window.source.reads == reads + 3


def test_the_line_under_the_title_reads_no_sensor_itself(make):
    window, _ = make()
    reads = window.source.reads
    window.tick()
    assert "CPU 10% 55°C" in window.status.text() and window.source.reads == reads
    window.set_active(False)
    assert not window.source.closed                                      # the small screen still needs them


def test_started_minimized_it_opens_as_it_was_left(make, qapp):
    window, _ = make()
    window.start_minimized()
    assert window.isMinimized() and not window.looking
    window.setWindowState(main_window.Qt.WindowState.WindowNoState)      # from the taskbar
    assert wait_until(qapp, lambda: window.isFullScreen()) and window.looking and not window.unopened


def test_look(make, tmp_path):
    window, link = make()
    before = link.frames[-1][0]
    entry(window.open_themes(), "Light").trigger()
    assert link.frames[-1][0] != before and window.theme_button.text() == "Light"
    window.set_look("title", "My board")
    picture = tmp_path / "back.png"
    image = render.QImage(64, 64, render.QImage.Format.Format_RGB32)
    image.fill(render.QColor("darkgreen"))
    image.save(str(picture))
    window.set_picture(str(picture))
    assert window.picture is not None and window.picture_button.text() == "back.png"
    window2, _ = make()
    assert window2.theme_button.text() == "Light" and window2.title_button.text() == "My board"
    assert window2.picture is not None
    picture.unlink()                                                  # moved away: the theme's color, said so
    window3, _ = make()
    assert window3.picture is None and window3.picture_button.caption == "Cannot be read"
    assert "cannot be read" in window3.picture_button.toolTip()
    entry(window3.open_picture(), "None").trigger()
    assert window3.choices.get("picture") == "" and window3.picture_button.text() == "None"


def test_a_picture_is_chosen_from_a_file(make, tmp_path, monkeypatch):
    picture = tmp_path / "back.png"
    render.QImage(8, 8, render.QImage.Format.Format_RGB32).save(str(picture))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(picture), ""))
    window, _ = make()
    entry(window.open_picture(), "Choose a picture…").trigger()
    assert window.choices.get("picture") == str(picture)


def test_a_file_that_is_no_picture_is_refused(make, tmp_path):
    window, _ = make()
    (tmp_path / "notes.png").write_text("not a picture")
    window.set_picture(str(tmp_path / "notes.png"))
    assert "is not a picture the app can read" in window.said and window.choices.get("picture") == ""


def test_the_text_at_the_top_is_tried_while_typed(make):
    seen = []

    def ask(dialog):
        dialog.line.setText("Living room")
        seen.append((window.trial, len(link.frames), link.frames[-1][0]))
        return answers.pop(0)
    answers = [QDialog.DialogCode.Rejected, QDialog.DialogCode.Accepted]
    window, link = make(ask=ask)
    before, shown = link.frames[-1][0], window.previews[0].image
    window.title_button.click()
    assert seen[0][0] == {"title": "Living room"} and seen[0][2] == before      # not on the screen yet
    assert window.choices.get("title") == render.TITLE and window.previews[0].image == shown
    window.title_button.click()
    assert window.choices.get("title") == "Living room" and link.frames[-1][0] != before
    assert window.title_button.text() == "Living room"
    window.set_look("title", "")
    assert window.title_button.text() == "None"


def test_network_interface(make):
    window, _ = make()
    assert window.interface_button.text() == main_window.ALL_INTERFACES and window.source.interface is None
    menu = window.open_interfaces()
    assert [action.text() for action in menu.actions()] == [main_window.ALL_INTERFACES, WIFI, WIRED]
    entry(menu, WIRED).trigger()
    assert window.source.interface == WIRED and WIRED in window.interface_button.toolTip()
    window2, _ = make()
    assert window2.source.interface == WIRED and window2.interface_button.text() == WIRED
    entry(window2.open_interfaces(), main_window.ALL_INTERFACES).trigger()
    assert window2.source.interface is None and window2.choices.get("interface") == ""


def test_a_chosen_interface_that_is_gone_is_kept(make):
    window, _ = make()
    window.set_interface("usb0")
    window2, _ = make()
    assert window2.interface_button.text() == "usb0" and window2.source.interface == "usb0"
    assert checked(window2.open_interfaces()) == ["usb0"]


def test_a_place_is_searched_and_its_weather_shown(make, qapp):
    fetch = FakeOpenMeteo()

    def ask(dialog):
        dialog.line.setText("Berlin")
        dialog.start()
        assert not dialog.search_button.isEnabled()
        found = []
        dialog.found = lambda places: found.extend(places)
        assert wait_until(qapp, lambda: found)
        del dialog.found
        entry(dialog.found(found), BERLIN.label).trigger()
        return dialog.result()
    window, _ = make(fetch=fetch, ask=ask)
    assert window.place_button.text() == "No place" and not window.forget_button.isEnabled() and fetch.requests == []
    window.place_button.click()
    assert window.place == BERLIN and "weather" in window.shown_tiles()          # chose a place: its tile shows
    assert wait_until(qapp, lambda: window.weather is not None)
    assert window.place_button.text() == "Berlin" and window.tile_buttons["weather"].caption == "Shown"
    assert [box.value for box in (window.now_box, window.sky_box, window.wind_box, window.humidity_box)] == \
        ["12 °C", "Partly cloudy", "11 km/h", "64 %"]
    assert window.weather_text.toPlainText().startswith(BERLIN.label + "\nAsked at ")
    window2, _ = make(fetch=fetch)
    assert window2.place == BERLIN
    window2.forget_button.click()
    requests = len(fetch.requests)
    window2.update_weather()
    assert len(fetch.requests) == requests and window2.choices.get("weather_place") == ""
    assert window2.now_box.value == "—" and window2.weather_text.toPlainText().startswith("No place chosen.")


def test_a_name_nobody_knows(make):
    window, _ = make()
    dialog = main_window.PlaceDialog(lambda name: True, window)
    dialog.start()                                                       # nothing typed: nothing asked
    assert dialog.search_button.isEnabled()
    assert dialog.found([]) is None and dialog.status.text() == "Nothing found by that name."


def test_an_unexpected_error_in_the_search_is_shown(make, qapp, monkeypatch):
    def broken(url, params):
        raise RuntimeError("no answer")
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the app's log takes it: not in a test
    said = []

    def ask(dialog):
        dialog.line.setText("Berlin")
        dialog.start()
        assert wait_until(qapp, lambda: dialog.search_button.isEnabled())
        said.append(dialog.status.text())
        return QDialog.DialogCode.Rejected
    window, _ = make(fetch=broken, ask=ask)
    window.place_button.click()
    assert said == ["It stopped on an error: no answer. The app's log has the details."] and window.place is None


def test_a_search_that_ends_after_its_dialog_closed(make):
    window, _ = make()
    window._search_done([BERLIN])
    assert window.place is None


def test_weather_tile_off_sends_nothing(make, qapp):
    fetch = FakeOpenMeteo()
    window, _ = make(fetch=fetch)
    window.choices.set("weather_place", BERLIN.to_json())
    window2, _ = make(fetch=fetch)                                    # a place, but the tile is not on the screen
    qapp.processEvents()
    assert window2.place == BERLIN and fetch.requests == []
    assert "does not ask" in window2.weather_text.toPlainText()


def test_the_weather_tile_without_a_place_says_so(make):
    fetch = FakeOpenMeteo()
    window, _ = make(fetch=fetch)
    window.tile_buttons["weather"].click()
    assert "needs a place" in window.said and fetch.requests == []


def test_weather_failure_keeps_the_last(make, qapp):
    fetch = FakeOpenMeteo(fail=True)
    window, _ = make(fetch=fetch)
    window.set_place(BERLIN)
    assert wait_until(qapp, lambda: "cannot reach Open-Meteo" in window.weather_text.toPlainText())
    assert window.weather is None and window.weather_unavailable


def test_an_unexpected_error_in_the_weather_is_shown(make, qapp, monkeypatch):
    """The weather job raised what it does not catch: the page says so and when it asks again, as with Open-Meteo
    down."""
    def broken(url, params):
        raise RuntimeError("no answer")
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the app's log takes it: not in a test
    window, _ = make(fetch=broken)
    window.set_place(BERLIN)
    assert wait_until(qapp, lambda: "stopped on an error" in window.weather_text.toPlainText())
    assert "It stopped on an error: no answer. The app's log has the details. The app asks again in " \
        in window.weather_text.toPlainText()
    assert window.weather is None and window.weather_unavailable and not window.weather_job.running


def test_a_theme_is_tried_in_the_window_only(make):
    window, link = make()
    frames, screen_frame, chosen = len(link.frames), link.frames[-1][0], window.previews[0].image
    menu = window.open_themes()
    menu.setActiveAction(entry(menu, "Ember"))
    assert window.trial == {"theme": "Ember"} and window.previews[0].image != chosen
    assert all(frame == screen_frame for frame, _, _ in link.frames[frames:])        # the screen keeps Dark
    menu.close()                                                         # closed without choosing
    assert window.previews[0].image == chosen and window.trial == {}
    assert window.choices.get("theme") == render.DEFAULT_THEME
    entry(window.open_themes(), "Ember").trigger()
    assert window.choices.get("theme") == "Ember" and link.frames[-1][0] != screen_frame


def test_own_colours(make):
    window, link = make()
    before = link.frames[-1][0]
    assert not window.colours_clear.isEnabled() and not framed(window.colour_buttons["text"])
    window.try_look("colour_tiles", "#00ff00")
    assert link.frames[-1][0] == before and window.choices.get("colour_tiles") == ""
    window.set_look("colour_tiles", "#00ff00")
    assert window.choices.get("colour_tiles") == "#00ff00" and link.frames[-1][0] != before
    assert window.theme_of().surface == QColor("#00ff00") and window.trial == {}
    assert window.colours_clear.isEnabled() and window.colour_buttons["tiles"].color == "#00ff00"
    window2, _ = make()
    assert window2.theme_of().surface == QColor("#00ff00")
    window2.colours_clear.click()
    assert window2.choices.get("colour_tiles") == "" and not window2.colours_clear.isEnabled()


def test_clock(make):
    window, link = make()
    assert window.clock_style() == render.Clock()
    entry(window.open_hours(), "12-hour").trigger()
    window.open_zones().actions()[1].trigger()
    window.open_dates().actions()[2].trigger()
    assert window.clock_style() == render.Clock(12, "name", "dmy")
    assert window.zone_button.text() == "Its name" and "time zone" in window.zone_button.toolTip()
    window2, _ = make()
    assert window2.clock_style() == render.Clock(12, "name", "dmy") and window2.hours_button.text() == "12-hour"
    assert window2.date_button.text() == render.date_text(None, render.Clock(date="dmy"))


def test_save_picture_and_report(make, tmp_path, monkeypatch):
    window, _ = make()
    window.set_interface(WIRED)
    picture, report = tmp_path / "screen.png", tmp_path / "values.txt"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(picture), ""))
    window.save_picture()
    saved = render.QImage(str(picture))
    assert (saved.width(), saved.height()) == (320, 480) and window.said.startswith("Saved as ")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(report), ""))
    window.save_report()
    text = report.read_text(encoding="utf-8")
    assert text.startswith(render.TITLE + "\n") and "CPU                    10 %" in text
    assert f"Network ({WIRED})" in text
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(tmp_path / "none" / "values.txt"), ""))
    window.save_report()
    assert "could not be written" in window.said
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: ("", ""))       # canceled
    window.save_report()


def test_the_log_never_has_the_place(make):
    window, *_ = make()
    window.place_button.setText("Amsterdam")
    assert presses.name_of(window.place_button) == "Place"
