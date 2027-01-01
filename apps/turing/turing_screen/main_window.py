# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, in core's full-screen template (owner, 22-12-2026). What the small screen shows is always at the left.
Beside it are the settings, on four pages:

  Screen   the screen found, its port and size, how much the last update sent, the brightness, how the screen stands,
           its backlight, and starting and quitting.
  Values   a button per tile, and the network adapter of the Network tile.
  Look     the theme, the colors, the text at the top, a picture behind the tiles, and the clock.
  Weather  the weather now and its place.

Every second it reads the sensors, draws the picture and hands it to the link, which sends what changed to the screen.
It rests while there is no screen and nobody looks at the window. A theme, a color or a text being tried shows in the
window's picture only, until it is chosen. The weather is fetched off the GUI thread, only while its tile is shown and
a place is chosen."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

from PyQt6.QtCore import QEvent, QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QColorDialog, QDialog, QFileDialog, QGridLayout, QPlainTextEdit, QSizePolicy, QWidget

from bc250_core import applog, presses, window_title
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import design, glyphs, popups
from bc250_core.full.pages import ActionButton, Output, Page, PagedWindow, StateButton, ValueBox
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.platform import private
from bc250_core.sensors import Reading, Sensors
from bc250_core.settings import SettingsStore
from bc250_core.theme import ACCENT, STATE_COLORS, ring
from bc250_core.updates import UpdateChecker, failure_text
from bc250_core.widgets import about, accent, current_theme

from . import APP_NAME, INFO, __version__, autostart, render, screen, weather
from .dialogs import PlaceDialog, TextDialog
from .link import Link, State

INTERVAL_MS = 1000
SCREEN, VALUES, LOOK_PAGE, WEATHER = range(4)   # the pages
NONE = "—"
WARN = STATE_COLORS["warn"]
WIKI_URL = f"{SUITE_MANUAL_URL}apps/turing/"
ALL_INTERFACES = "All adapters"
PICTURES = "Pictures (*.png *.jpg *.jpeg *.webp *.bmp)"
# The look's settings a trial may override in the window's picture; the colors are "" for the theme's own or #rrggbb.
LOOK = ("theme", "title", *(f"colour_{key}" for key in render.COLOURS))
COLOUR_NAMES = {"text": "Text", "tiles": "Tiles", "accent": "Accent", "background": "Background"}
HOURS = {24: "24-hour", 12: "12-hour"}
ZONES = {"": "Not shown", "name": "Its name", "offset": "From UTC"}
DATES = ("", "weekday", "dmy", "mdy", "ymd")
HINTS = ("The picture at the left is what the screen shows.", "Choose the values to show on the screen.",
         "The picture shows what you try. The screen changes when you choose it.",
         "Without a place the app sends nothing.")
STATES = {"searching": "No screen found.\n\nPlug a Turzx USB screen in. The app finds it by itself.\n"
                       "The picture at the left shows what the screen would show.",
          "resetting": "Starting the screen.\n\nThe screen restarts once when the app connects, so it starts from a "
                       "clean state.",
          "connected": "The screen is connected. The app sends only what changes."}
OPEN_METEO = ("The weather comes from Open-Meteo, free and without an account. It gets the name you search for and the "
              "place's coordinates, and nothing else about you.")
ABOUT = ("Shows the values of this PC on a small Turzx USB screen.<br><br>"
         "The app updates the screen as long as it runs, also with its window minimized.<br><br>"
         "<b>The camera</b> saves what the screen shows as a picture. <b>The arrow</b> saves every value as a text "
         "file. It includes the values that are not on the screen.<br><br>"
         "The weather comes from <a href='https://open-meteo.com/'>Open-Meteo</a>.<br><br>"
         f"<a href='{WIKI_URL}'>Win Screen Manager in the wiki</a><br><br>License: GPL-3.0-or-later.")


class ScreenSettings(SettingsStore):
    DEFAULTS = {"brightness": 50, "orientation": "Portrait", "tiles": ",".join(render.DEFAULT_TILES),
                "off_on_quit": True, "theme": render.DEFAULT_THEME, "title": render.TITLE, "picture": "",
                "interface": "", "weather_place": "",       # interface "": all; weather_place: weather.Place as JSON
                "hours": 24, "zone": "", "date": "",
                **{f"colour_{key}": "" for key in render.COLOURS}}


def _job(function: Callable, *args) -> Callable[[], object]:
    """A job for UpdateChecker: its result, or the WeatherError it raised (a thread must not raise)."""
    def run():
        try:
            return function(*args)
        except weather.WeatherError as exc:
            return exc
    return run


def _show(button: StateButton, word: str, caption: str, color: str | None = None) -> None:
    """Only what changed is painted again."""
    if button.text() != word:
        button.setText(word)
        button.setAccessibleName(f"{word}, {caption}")
        button.update()
    button.show_state(caption, color)


def _write(output: Output, text: str) -> None:
    if output.toPlainText() != text:
        output.setPlainText(text)


class Preview(QWidget):
    """The small screen's picture, as large as its place allows."""

    def __init__(self) -> None:
        super().__init__()
        self.image: QImage | None = None
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setAccessibleName("What the screen shows")

    def show_image(self, image: QImage) -> None:
        if image != self.image:
            self.image = image
            self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        if self.image is None:
            return
        size = self.image.size().scaled(self.width() - 6, self.height() - 6, Qt.AspectRatioMode.KeepAspectRatio)
        place, corner = QRectF((self.width() - size.width()) / 2, 3, size.width(), size.height()), 14
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        shape = QPainterPath()
        shape.addRoundedRect(place, corner, corner)
        painter.setClipPath(shape)
        painter.drawImage(place, self.image)
        painter.setClipping(False)
        painter.setPen(QPen(QColor(ring(current_theme())), 2))
        painter.drawRoundedRect(place, corner, corner)


class SkyBox(ValueBox):
    """The sky in words, smaller when the words are long: "Thunderstorm, hail" fits too."""

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        words, self.value = self.value, ""
        super().paintEvent(event)               # the box and its caption
        self.value = words
        painter, font, small = QPainter(self), QFont(self.font()), QFont(self.font())
        small.setPixelSize(round(design.CAPTION_FONT * self.scale))
        font.setPixelSize(round(design.VALUE_FONT * self.scale))
        font.setBold(True)
        high, low = QFontMetrics(font).height(), QFontMetrics(small).height()
        edge = round(16 * self.scale)
        place = QRect(edge, (self.height() - high - round(6 * self.scale) - low) // 2, self.width() - 2 * edge, high)
        wide = QFontMetrics(font).horizontalAdvance(words)
        if wide > place.width():
            font.setPixelSize(max(1, int(font.pixelSize() * place.width() / wide)))
        painter.setFont(font)
        painter.setPen(QColor(current_theme().text))
        painter.drawText(place, Qt.AlignmentFlag.AlignCenter, words)


class _LastReading:
    """The line under the title reads what the picture read, so the sensors are read once."""

    def __init__(self, window: MainWindow) -> None:
        self.window = window

    def read(self) -> Reading:
        return self.window.reading

    def close(self) -> None:
        """The sensors stay open: the small screen needs them while the window is not looked at."""


class MainWindow(PagedWindow):
    FULL_WIDTH = 1880                   # the picture, and four boxes beside it

    def __init__(self, sensors: Sensors | None = None, link: Link | None = None, startup: Path | None = None,
                 fetch: weather.Fetch | None = None, ask: Callable[[QDialog], int] = popups.ask):
        super().__init__(INFO, WIKI_URL)
        self.source = sensors or Sensors()
        self.choices = ScreenSettings(INFO, self)
        self.source.interface = self.choices.get("interface") or None
        self.startup = startup                  # the Startup folder; None: the user's own
        self.fetch = fetch or partial(weather.fetch_json, user_agent=INFO.user_agent)
        self.ask = ask                          # shows a dialog; tests set it
        self.model = screen.TURING_35           # until the screen says what it is
        self.state = State("searching")
        self.logged = ()                        # the state the app's log has: the search comes again and again
        self.reading: Reading | None = None
        self.picture: QImage | None = None
        self.place = weather.Place.from_json(self.choices.get("weather_place"))
        self.weather: weather.Weather | None = None
        self.weather_unavailable = False        # the last ask for the weather failed
        self.weather_said = ""                  # how the last ask ended
        self.place_dialog: PlaceDialog | None = None
        self.trial: dict[str, str] = {}         # LOOK settings being tried: in the window only, not on the screen
        self.image: QImage | None = None        # the screen's picture as last drawn, upright
        self.screen_off = False
        self.unopened = False                   # started minimized and not looked at yet

        self.previews: list[Preview] = []
        self.set_pages(Page("Screen", self._symbols(), self._screen_page(), HINTS[SCREEN]),
                       Page("Values", self._symbols(), self._values_page(), HINTS[VALUES]),
                       Page("Look", self._symbols(), self._look_page(), HINTS[LOOK_PAGE]),
                       Page("Weather", self._symbols(), self._weather_page(), HINTS[WEATHER]))
        self._load_picture()

        self.weather_job = UpdateChecker(self)
        self.weather_job.finished.connect(self._weather_done)
        self.weather_job.failed.connect(self._weather_job_failed)
        self.search_job = UpdateChecker(self)
        self.search_job.finished.connect(self._search_done)
        self.search_job.failed.connect(self._search_job_failed)
        self.weather_timer = QTimer(self, interval=weather.INTERVAL_S * 1000)
        self.weather_timer.timeout.connect(self.update_weather)
        self.weather_timer.start()

        self.link = link or Link()
        self.link.state_changed.connect(self.show_state)
        self.link.sent.connect(self.show_sent)
        self.link.set_brightness(self.choices.get("brightness"))
        self.refresh()
        self.show_state(self.state)
        self._show_screen_choices()
        self._show_tiles()
        self._show_look()
        self._show_weather()
        self.link.start()
        self.every_second = QTimer(self, interval=INTERVAL_MS)
        self.every_second.timeout.connect(self.second)
        self.every_second.start()
        self.update_weather()

    # ------------------------------------------------------------------ the pages
    def _symbols(self) -> list[QWidget]:
        camera = SymbolButton(glyphs.camera, "Save what the screen shows as a picture, at the screen's own size")
        camera.clicked.connect(lambda: self.save_picture())
        report = SymbolButton(glyphs.save, "Save every value at this moment as a text file, with the date and time")
        report.clicked.connect(lambda: self.save_report())
        return [camera, report, InfoSymbol(about(APP_NAME, __version__, ABOUT))]

    @staticmethod
    def _button(action: Callable[[], object], tooltip: str) -> StateButton:
        button = StateButton("", "", tooltip)
        button.clicked.connect(lambda: action())
        return button

    def _page(self, columns: int, lines: Sequence[Sequence[QWidget]], text: Output | None = None) -> QWidget:
        """The screen's picture at the left, and beside it *lines* in *columns*, with *text* in the height left."""
        page, preview = QWidget(), Preview()
        self.previews.append(preview)
        whole, grid = QGridLayout(page), QGridLayout()
        for y, line in enumerate(lines):
            for x, widget in enumerate(line):
                grid.addWidget(widget, y, x)
        for x in range(columns):
            grid.setColumnStretch(x, 1)
        grid.setRowStretch(len(lines), 1)
        if text is not None:
            grid.addWidget(text, len(lines), 0, 1, columns)
        whole.addWidget(preview, 0, 0)
        whole.addLayout(grid, 0, 1)
        whole.setColumnStretch(0, 30)
        whole.setColumnStretch(1, 82)
        return page

    @staticmethod
    def _text() -> Output:
        text = Output()
        text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        text.setMinimumHeight(1)                # it gives way first in a low window
        return text

    def _screen_page(self) -> QWidget:
        self.model_box, self.port_box = ValueBox("Screen"), ValueBox("Port")
        self.size_box, self.sent_box = ValueBox("Resolution"), ValueBox("Last update")
        self.brightness_button = self._button(self.open_brightness, "How bright the screen is")
        self.stand_button = self._button(self.open_orientations, "How the screen stands. Turn it upside down when the "
                                         "USB cable is at the bottom or on the other side.")
        self.power_button = self._button(lambda: self.set_power(not self.screen_off),
                                         "Switches the screen's backlight off and on. The app keeps running.")
        self.start_button = self._button(self.switch_autostart, "Starts the app minimized when you sign in, with a "
                                         "shortcut in your Startup folder. Off removes the shortcut.")
        self.quit_button = self._button(self.switch_off_on_quit, "Switches the screen off when the app quits. "
                                        "Without it, the screen keeps the last picture.")
        self.state_text = self._text()
        return self._page(4, ((self.model_box, self.port_box, self.size_box, self.sent_box),
                              (self.brightness_button, self.stand_button, self.power_button),
                              (self.start_button, self.quit_button)), self.state_text)

    def _values_page(self) -> QWidget:
        self.tile_buttons = {key: self._button(partial(self.switch_tile, key), render.TILE_HINTS[key])
                             for key, _caption in render.TILES}
        self.interface_button = self._button(self.open_interfaces, "")
        buttons = [*self.tile_buttons.values(), self.interface_button]
        return self._page(3, [buttons[at:at + 3] for at in range(0, len(buttons), 3)])

    def _look_page(self) -> QWidget:
        self.theme_button = self._button(self.open_themes, "Dark takes the suite's accent color. The others have "
                                         "their own.")
        self.title_button = self._button(self.edit_title, "Your own text at the top of the screen, for example the "
                                         "board's name or its CPU")
        self.picture_button = self._button(self.open_picture, "")
        self.colours_clear = self._button(self.clear_colours, "Back to the theme's own colors")
        self.colour_buttons = {key: self._button(partial(self.choose_colour, key), f"Your own color for the "
                                                 f"{name.lower()}, instead of the theme's")
                               for key, name in COLOUR_NAMES.items()}
        self.hours_button = self._button(self.open_hours, "How the screen writes the time")
        self.zone_button = self._button(self.open_zones, "")
        self.date_button = self._button(self.open_dates, "The date under the time")
        return self._page(4, ((self.theme_button, self.title_button, self.picture_button, self.colours_clear),
                              tuple(self.colour_buttons.values()),
                              (self.hours_button, self.zone_button, self.date_button)))

    def _weather_page(self) -> QWidget:
        self.now_box, self.sky_box = ValueBox("Now"), SkyBox("Sky")
        self.wind_box, self.humidity_box = ValueBox("Wind"), ValueBox("Humidity")
        self.place_button = self._button(self.search_place, "Search for a city or town")
        presses.named(self.place_button, "Place")       # the log never has the place itself
        self.forget_button = self._button(lambda: self.set_place(None), "Forgets the place. Then the app sends "
                                          "nothing.")
        self.weather_text = self._text()
        return self._page(4, ((self.now_box, self.sky_box, self.wind_box, self.humidity_box),
                              (self.place_button, self.forget_button)), self.weather_text)

    def _pick(self, button: QWidget, entries: Sequence[tuple[str, object]], now: object,
              chosen: Callable[[object], None], tried: Callable[[object], None] | None = None) -> popups.Menu:
        """The choices under *button*, (text, value) each, with a check at *now* and the focus on it. *tried* gets the
        value of the entry the focus or the mouse is on; the trial ends when the menu closes."""
        menu, active = popups.Menu(self, symbols=False), None
        values = {}
        for text, value in entries:
            action = menu.add(None, text, partial(chosen, value), on=value == now)
            values[action] = value
            active = action if value == now else active
        if tried is not None:
            menu.hovered.connect(lambda action: tried(values[action]))
            menu.aboutToHide.connect(self.end_trial)
        menu.open_under(button)
        if active is not None:
            menu.setActiveAction(active)
        return menu

    # ------------------------------------------------------------------ the window
    def start_minimized(self) -> None:
        """At sign-in: only on the taskbar. The first time it is opened it takes the size it was left at."""
        self.unopened = True
        self.showMinimized()

    def open(self) -> None:
        self.unopened = False
        super().open()

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and self.unopened and not self.isMinimized():
            self.unopened = False
            QTimer.singleShot(0, self.open)

    def open_sensors(self) -> _LastReading:
        return _LastReading(self)

    def open_page(self, number: int) -> None:
        super().open_page(number)
        self._show_hint()

    def _show_hint(self) -> None:
        if self.page == SCREEN:
            self.hint = HINTS[SCREEN] if self.state.kind == "connected" else ""
            self.show_message()

    def looked_at(self) -> bool:
        return self.active and self.isVisible() and not self.isMinimized()

    def second(self) -> None:
        """Without a screen, and while nobody looks at the window, there is nothing to draw for."""
        if self.state.kind == "connected" or self.looked_at():
            self.refresh()

    # ----------------------------------------------------------------- the picture
    def shown_tiles(self) -> list[str]:
        return [k for k in self.choices.get("tiles").split(",") if k]

    def picture_size(self) -> tuple[int, int]:
        """The upright picture: the screen's own size, turned for a landscape orientation."""
        w, h = self.model.width, self.model.height
        return (h, w) if render.ORIENTATIONS[self.choices.get("orientation")] % 180 else (w, h)

    def look_of(self, trial: dict[str, str] | None = None) -> dict[str, str]:
        """What is chosen, or what *trial* tries instead."""
        return {key: self.choices.get(key) for key in LOOK} | (trial or {})

    def theme_of(self, trial: dict[str, str] | None = None) -> render.Theme:
        look = self.look_of(trial)
        theme = render.THEMES.get(look["theme"], render.THEMES[render.DEFAULT_THEME])
        return render.with_colours(theme, {key: look[f"colour_{key}"] for key in render.COLOURS})

    def clock_style(self) -> render.Clock:
        return render.Clock(self.choices.get("hours"), self.choices.get("zone"), self.choices.get("date"))

    def draw(self, trial: dict[str, str] | None = None, when: float | None = None) -> QImage:
        width, height = self.picture_size()
        return render.draw(self.reading, self.shown_tiles(), width, height, QColor(ACCENT),
                           title=self.look_of(trial)["title"], clock=when, theme=self.theme_of(trial),
                           picture=self.picture, weather=self.weather, place=self.place.name if self.place else "",
                           style=self.clock_style(), unavailable=self.weather_unavailable)

    def refresh(self, read: bool = True) -> None:
        if read or self.reading is None:
            self.reading = self.source.read()
        self.image = image = self.draw()
        shown = self.draw(self.trial) if self.trial else image
        for preview in self.previews:
            preview.show_image(shown)
        if self.page == LOOK_PAGE and self.looked_at():
            self._show_clock()                  # the day or summer time may just have changed
        upright = render.for_screen(image, render.ORIENTATIONS[self.choices.get("orientation")])
        self.link.show(render.rgb565(upright), self.model.width, self.model.height)

    # ------------------------------------------------------------------ the Screen page
    def open_brightness(self) -> popups.Menu:
        now = self.choices.get("brightness")
        return self._pick(self.brightness_button, [(f"{value} %", value) for value in
                                                   sorted({now, *range(0, 101, 10)}, reverse=True)],
                          now, self.set_brightness)

    def set_brightness(self, value: int) -> None:
        self.choices.set("brightness", value)
        applog.change(f"Brightness: {value} %")
        self.link.set_brightness(value)
        self._show_screen_choices()

    def open_orientations(self) -> popups.Menu:
        return self._pick(self.stand_button, [(name, name) for name in render.ORIENTATIONS],
                          self.choices.get("orientation"), self.set_orientation)

    def set_orientation(self, name: str) -> None:
        self.choices.set("orientation", name)
        applog.change(f"How the screen stands: {name}")
        self._show_screen_choices()
        self._show_size()
        self.refresh(read=False)

    def set_power(self, off: bool) -> None:
        self.screen_off = off
        applog.action(f"Turn the screen {'off' if off else 'on'}")
        self.link.set_power(not off)
        self._show_screen_choices()

    def switch_autostart(self) -> None:
        try:
            autostart.set_enabled(not autostart.enabled(self.startup), self.startup)
            applog.change(f"Start with Windows: {'on' if autostart.enabled(self.startup) else 'off'}")
        except (OSError, RuntimeError) as exc:
            self.say(f"The app could not change the shortcut: {exc}", logging.ERROR)
        self._show_screen_choices()

    def switch_off_on_quit(self) -> None:
        self.choices.set("off_on_quit", not self.choices.get("off_on_quit"))
        applog.change(f"Off when the app quits: {'on' if self.choices.get('off_on_quit') else 'off'}")
        self._show_screen_choices()

    def _show_screen_choices(self) -> None:
        _show(self.brightness_button, f"{self.choices.get('brightness')} %", "Brightness")
        name, _comma, turned = self.choices.get("orientation").partition(", ")
        _show(self.stand_button, name, turned.capitalize() or "How the screen stands")
        _show(self.power_button, "Turn on" if self.screen_off else "Turn off", "The backlight")
        for button, on, caption in ((self.start_button, autostart.enabled(self.startup), "Start with Windows"),
                                    (self.quit_button, self.choices.get("off_on_quit"), "Off when the app quits")):
            _show(button, "On" if on else "Off", caption, accent() if on else None)

    def _show_size(self) -> None:
        """As the screen is seen: 480×320 lying down."""
        width, height = self.picture_size()
        self.size_box.set_value(f"{width}×{height}" if self.state.kind == "connected" else NONE)

    def show_state(self, state: State) -> None:
        came = state.kind == "connected" and self.state.kind != "connected"
        self.state = state
        if state.model is not None and state.model != self.model:
            self.model, came = state.model, True
        connected = state.kind == "connected"
        self._log_state(state)
        self.model_box.set_value(self.model.short if connected else NONE, self.model.name if connected else "",
                                 WARN if state.kind == "error" else None)
        self.port_box.set_value(state.found.port if state.found else NONE)
        self._show_size()
        if came or not connected:
            self.sent_box.set_value(NONE)
        self.power_button.setEnabled(connected)
        _write(self.state_text, STATES.get(state.kind) or
               f"{state.message}\n\nThe app tries again by itself. Close any other program that uses the screen.")
        self._show_hint()
        if came:
            self.refresh(read=not self.looked_at())

    def _log_state(self, state: State) -> None:
        now = state.kind, state.message
        if now == self.logged:
            return
        self.logged = now
        port = f" on {state.found.port}" if state.found else ""
        applog.result({"connected": f"The screen is connected{port}: {self.model.name}",
                       "searching": "No screen found.",
                       "resetting": f"The screen{port} starts again."}.get(state.kind, f"The screen{port}: {state.message}"),
                      logging.ERROR if state.kind == "error" else logging.INFO)

    def show_sent(self, size: int) -> None:
        """A few KB a second, a whole picture at the start."""
        if self.state.kind == "connected":
            self.sent_box.set_value(f"{size / 1000:.1f} KB", "How much the last update sent to the screen")

    # ------------------------------------------------------------------ the Values page
    def switch_tile(self, key: str) -> None:
        shown = set(self.shown_tiles()) ^ {key}
        self.choices.set("tiles", ",".join(k for k, _ in render.TILES if k in shown))
        applog.change(f"Tile {dict(render.TILES)[key]}: {'shown' if key in shown else 'hidden'}")
        self._show_tiles()
        self.refresh(read=False)
        if key == "weather":
            self.say("The weather needs a place. Choose one on the Weather page." if key in shown and self.place is None
                     else "")
            self.update_weather()
            self._show_weather()

    def open_interfaces(self) -> popups.Menu:
        now, names = self.choices.get("interface"), self.source.interfaces()
        if now and now not in names:
            names.append(now)                   # not there now (unplugged, renamed): keep the choice
        return self._pick(self.interface_button, [(ALL_INTERFACES, ""), *((name, name) for name in names)], now,
                          self.set_interface)

    def set_interface(self, name: str) -> None:
        self.choices.set("interface", name)
        applog.change(f"Network adapter: {name or ALL_INTERFACES}")
        self.source.interface = name or None
        self._show_tiles()

    def _show_tiles(self) -> None:
        shown = self.shown_tiles()
        for key, caption in render.TILES:
            on = key in shown
            _show(self.tile_buttons[key], caption, "Shown" if on else "Hidden", accent() if on else None)
        name = self.choices.get("interface") or ALL_INTERFACES
        _show(self.interface_button, name, "For the Network tile")
        self.interface_button.setToolTip(f"The network adapter the Network tile measures: {name}. {ALL_INTERFACES} "
                                         "adds them up.")

    # ------------------------------------------------------------------ the Look page
    def try_look(self, key: str, value: str) -> None:
        """Shows *value* for the LOOK setting *key* in the window; the screen keeps what is chosen."""
        self.trial = {key: value}
        self.refresh(read=False)

    def end_trial(self) -> None:
        self.trial = {}
        self.refresh(read=False)

    def set_look(self, key: str, value: str) -> None:
        self.choices.set(key, value)
        if key == "title":                      # your own words: not in the log
            applog.change(f"Text at the top: {'changed' if value else 'none'}")
        else:
            applog.change(f"Theme: {value}" if key == "theme" else
                          f"{COLOUR_NAMES[key.removeprefix('colour_')]} color: {value}")
        self._show_look()
        self.end_trial()

    def open_themes(self) -> popups.Menu:
        return self._pick(self.theme_button, [(name, name) for name in render.THEMES], self.choices.get("theme"),
                          partial(self.set_look, "theme"), partial(self.try_look, "theme"))

    def edit_title(self) -> None:
        dialog = TextDialog(self.choices.get("title"), partial(self.try_look, "title"), self)
        if self.ask(dialog) == QDialog.DialogCode.Accepted:
            self.set_look("title", dialog.line.text())
        else:
            self.end_trial()

    def choose_colour(self, key: str) -> None:
        setting = f"colour_{key}"
        dialog = QColorDialog(getattr(self.theme_of(), render.COLOURS[key]) or QColor(ACCENT), self)
        dialog.setWindowTitle(window_title(f"{COLOUR_NAMES[key]} color"))
        dialog.currentColorChanged.connect(lambda colour: self.try_look(setting, colour.name()))
        if dialog.exec():
            self.set_look(setting, dialog.selectedColor().name())
        else:
            self.end_trial()

    def clear_colours(self) -> None:
        applog.change("Colors: the theme's")
        for key in render.COLOURS:
            self.choices.set(f"colour_{key}", "")
        self._show_look()
        self.end_trial()

    def open_picture(self) -> popups.Menu:
        path = self.choices.get("picture")
        return self._pick(self.picture_button, [("Choose a picture…", None), ("None", "")], path or "",
                          lambda value: self.choose_picture() if value is None else self.set_picture(value))

    def choose_picture(self) -> None:
        start = self.choices.get("picture") or str(Path.home() / "Pictures")
        path, _ = QFileDialog.getOpenFileName(self, window_title("Picture behind"), start, PICTURES)
        if path:
            self.set_picture(path)

    def set_picture(self, path: str) -> None:
        if path and QImage(path).isNull():
            self.say(f"{private(path)} is not a picture the app can read.", logging.ERROR)
            return
        self.say("")
        self.choices.set("picture", path)
        applog.change(f"Picture behind: {'your own' if path else 'none'}")
        self._load_picture()
        self._show_look()
        self.refresh(read=False)

    def _load_picture(self) -> None:
        path = self.choices.get("picture")
        image = QImage(path) if path else None
        self.picture = image if image is not None and not image.isNull() else None

    def _show_look(self) -> None:
        _show(self.theme_button, self.choices.get("theme"), "Theme")
        _show(self.title_button, self.choices.get("title") or "None", "Text at the top")
        path = self.choices.get("picture")
        lost = bool(path) and self.picture is None
        _show(self.picture_button, Path(path).name if path else "None", "Cannot be read" if lost else "Picture behind",
              WARN if lost else None)
        self.picture_button.setToolTip(
            f"{private(path)} cannot be read. It may have moved or been removed. The theme's color shows for now."
            if lost else f"{private(path)}. The app keeps no copy, so leave the picture where it is." if path else
            "A picture of your own behind the tiles, cut to the screen's shape")
        own = False
        for key, button in self.colour_buttons.items():
            colour = self.choices.get(f"colour_{key}")
            mine = bool(colour) and QColor(colour).isValid()
            own = own or mine
            _show(button, COLOUR_NAMES[key], f"Your own, {colour}" if mine else "The theme's color",
                  colour if mine else None)
        _show(self.colours_clear, "Theme's colors", "Puts all four back")
        self.colours_clear.setEnabled(own)
        self._show_clock()

    def set_clock(self, key: str, value) -> None:
        self.choices.set(key, value)
        applog.change({"hours": f"Clock: {HOURS.get(value)}", "zone": f"Time zone: {ZONES.get(value)}",
                       "date": f"Date: {value or 'not shown'}"}[key])
        self._show_clock()
        self.refresh(read=False)

    def open_hours(self) -> popups.Menu:
        return self._pick(self.hours_button, [(text, value) for value, text in HOURS.items()],
                          self.choices.get("hours"), partial(self.set_clock, "hours"))

    def open_zones(self) -> popups.Menu:
        local = time.localtime()
        return self._pick(self.zone_button, [(render.zone_text(local, value) if value else text, value)
                                             for value, text in ZONES.items()],
                          self.choices.get("zone"), partial(self.set_clock, "zone"))

    def open_dates(self) -> popups.Menu:
        return self._pick(self.date_button, [(self._date(value), value) for value in DATES], self.choices.get("date"),
                          partial(self.set_clock, "date"))

    @staticmethod
    def _date(form: str) -> str:
        return render.date_text(None, render.Clock(date=form)) if form else "Not shown"

    def _show_clock(self) -> None:
        local, zone = time.localtime(), self.choices.get("zone")
        _show(self.hours_button, HOURS.get(self.choices.get("hours"), HOURS[24]), "Clock")
        _show(self.zone_button, render.offset(local) if zone == "offset" else ZONES.get(zone, ZONES[""]), "Time zone")
        self.zone_button.setToolTip(f"The time is Windows', in its time zone. Now that is {local.tm_zone}, "
                                    f"{render.offset(local)}. Summer and winter time follow by themselves.")
        _show(self.date_button, self._date(self.choices.get("date")), "Date")

    # ------------------------------------------------------------------ the Weather page
    def search_place(self) -> None:
        self.place_dialog = dialog = PlaceDialog(self._search, self)
        chosen = self.ask(dialog) == QDialog.DialogCode.Accepted
        self.place_dialog = None
        if chosen and dialog.place is not None:
            self.set_place(dialog.place)

    def _search(self, name: str) -> bool:
        return self.search_job.start(_job(weather.search, name, self.fetch))

    def _search_job_failed(self, error: BaseException) -> None:
        """search_job's job raised (in the app's log): said through _search_done's failure path."""
        self._search_done(weather.WeatherError(failure_text(error)))

    def _search_done(self, result) -> None:
        if self.place_dialog is None:
            return                              # closed before the answer came
        if isinstance(result, weather.WeatherError):
            self.place_dialog.failed(str(result))
        else:
            self.place_dialog.found(result)

    def set_place(self, place: weather.Place | None) -> None:
        self.place, self.weather, self.weather_unavailable, self.weather_said = place, None, False, ""
        self.choices.set("weather_place", place.to_json() if place else "")
        applog.change(f"Weather: {'a place is chosen' if place else 'no place'}")      # not which: it is where you live
        if place is not None and "weather" not in self.shown_tiles():
            self.switch_tile("weather")         # chose a place: show it
        else:
            self.refresh(read=False)
            self.update_weather()
        self._show_weather()

    def update_weather(self) -> None:
        """Only with a place and the weather tile on the screen: otherwise nothing goes over the network."""
        if self.place is None or "weather" not in self.shown_tiles():
            return
        self.weather_job.start(_job(weather.current, self.place, self.fetch))

    def _weather_job_failed(self, error: BaseException) -> None:
        """weather_job's job raised (in the app's log): said through _weather_done's failure path."""
        self._weather_done(weather.WeatherError(failure_text(error)))

    def _weather_done(self, result) -> None:
        minutes, now = weather.INTERVAL_S // 60, time.strftime("%H:%M")
        if isinstance(result, weather.WeatherError):
            # Open-Meteo busy or down (02-11-2026, the Windows Portable Suite's Smart Screen: 503, "The service is
            # overloaded"): the page says so and when it asks again; the screen keeps the last weather, or says so
            if not self.weather_unavailable:    # once, not at every try
                applog.result(f"The weather: {result}", logging.WARNING)
            self.weather_unavailable = True
            kept = ("the screen keeps the last weather it had" if self.weather is not None else
                    "the screen says unavailable")
            self.weather_said = (f"Asked at {now}. {result} The app asks again in {minutes} minutes. Until then, "
                                 f"{kept}.")
        else:
            if self.weather is None or self.weather_unavailable:
                applog.result("The app has the weather now.")
            self.weather, self.weather_unavailable = result, False
            self.weather_said = (f"Asked at {now}. The app asks again every {minutes} minutes, only while the Weather "
                                 "tile is shown.")
        self._show_weather()
        self.refresh(read=False)

    def _show_weather(self) -> None:
        now, place = self.weather, self.place
        self.now_box.set_value(f"{now.temperature:.0f} °C" if now else NONE)
        self.sky_box.set_value((now.description if now else "") or NONE)
        self.wind_box.set_value(f"{now.wind_kmh:.0f} km/h" if now and now.wind_kmh is not None else NONE)
        self.humidity_box.set_value(f"{now.humidity} %" if now and now.humidity is not None else NONE)
        _show(self.place_button, place.name if place else "No place",
              "Choose another place" if place else "Choose a place")
        _show(self.forget_button, "No weather", "Forgets the place")
        self.forget_button.setEnabled(place is not None)
        if place is None:
            said = "No place chosen."
        elif "weather" not in self.shown_tiles():
            said = f"{place.label}\nThe Weather tile is hidden, so the app does not ask. The Values page shows it."
        else:
            said = f"{place.label}\n{self.weather_said or 'Asking for the weather…'}"
        _write(self.weather_text, f"{said}\n\n{OPEN_METEO}")

    # ------------------------------------------------------------------ save
    def save_picture(self) -> None:
        start = Path.home() / "Pictures" / time.strftime("win-turing-screen-%Y%m%d-%H%M%S.png")
        path, _ = QFileDialog.getSaveFileName(self, window_title("Save picture"), str(start), "PNG image (*.png)")
        if path and self.image is not None:
            saved = self.image.save(path, "PNG")
            self.say(f"Saved as {private(path)}." if saved else f"{private(path)} could not be written.",
                     logging.INFO if saved else logging.ERROR)

    def report_text(self, when: float | None = None) -> str:
        return render.report(self.reading, when, self.weather, self.place.name if self.place else "",
                             self.choices.get("interface") or ALL_INTERFACES.lower(),
                             self.choices.get("title"), self.weather_unavailable)

    def save_report(self) -> None:
        text = self.report_text()
        start = Path.home() / time.strftime("win-turing-screen-%Y%m%d-%H%M%S.txt")
        path, _ = QFileDialog.getSaveFileName(self, window_title("Save report"), str(start), "Text files (*.txt)")
        if not path:
            return
        try:
            Path(path).write_text(text, encoding="utf-8")
        except OSError as exc:
            self.say(f"{private(path)} could not be written: {exc.strerror}.", logging.ERROR)
            return
        self.say(f"Saved as {private(path)}.")

    # ------------------------------------------------------------------ quit
    def shut_down(self) -> None:
        self.every_second.stop()
        self.weather_timer.stop()
        self.weather_job.stop(1000)
        self.search_job.stop(1000)
        self.link.stop(screen_off=self.choices.get("off_on_quit"))
        self.source.close()
