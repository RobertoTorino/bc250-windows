#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""A video tour of the portal, for the wiki and YouTube: the real portal view from this checkout, driven by a
script and rendered frame by frame into an MP4 (H.264, 1920 x 1080, 30 fps), with the portal's own intro sound and
welcome, then music under it that fades out over the last two seconds (tools/sounds/the_quiet_engine_remix.ogg, made
with generative AI tools).

    python3 tools/portal_tour.py [OUT.mp4] [--music FILE | --no-music] [--no-voice] [--wiki | --wiki-only] [--fps 30]
                                 [--size 1080p|1440p|2160p]
    python3 tools/portal_tour.py --timeline [--pace SECONDS | --no-voice]

The tour opens as the portal does (owner, 24-11-2026): the title card in silence, then the intro with its sound and
the welcome after it. The music starts when the welcome has ended. A voice reads every caption out (Nexus TTS's
engine, dev/text, with its default voice). The music under the voice is quiet (VOICE_MUSIC). A few words are spoken as
tools/tour_frames.py's SPOKEN says, so the voice says them right. --no-voice records the tour without the voice, with
the music at full volume. The voice needs the speech engine: set it up once in Nexus TTS (Set up the speech engine).

The picture, the caption and the voice keep together (owner, 06-12-2026). What run() does after a say() is that
caption's picture, and it shows while the caption is spoken. The next say() waits until the caption is spoken, or read
without the voice. A tip or a menu stays until then too. say("") ends a caption, for a part without one.
--timeline records nothing: it prints what the tour does at which second, and where the three part (exit 1), as
tools/tour_frames.py's out_of_sync() finds it. --pace SECONDS gives it a voice of that many seconds a word in place of
the speech engine, and tools/tests runs it so. A recording names the same faults when its voice brings them out.

--size 2160p renders the same tour at 3840 x 2160 for YouTube, which shows a 4K upload far sharper than a 1080p one
(about four times the time); the wiki's copy is the same whatever the size.

--wiki also writes the copy on the wiki's Portal Tour page: docs/videos/portal-tour.mp4 (1280 x 720, smaller) and its
poster, docs/images/portal/portal-tour-poster.webp (the title card). --wiki-only writes only those, for the release
(owner, 14-12-2026): the full video stays in the temporary folder and goes with it, so a release makes one video.

The portal in the video starts in Gunmetal with the Particles pill on (owner, 15-12-2026). Its header shows sample
values, never those of the computer it is recorded on, and nothing is asked over the network: the weather is a sample
answer of Open-Meteo, and the forecast the weather opens is a picture of yr.no's page (FORECAST).

The website the globe opens is the one this checkout builds (dev/website), so it is up to date in every recording. The
tour takes its picture as it starts, in a browser without a window: Brave, Edge or Chrome, with a profile of its own
that goes with the temporary folder, and without the network.

The wiki's video must keep up with the portal (owner, 14-11-2026). --wiki also writes tools/portal-tour.stamp: a
fingerprint of what the video shows (the portal's code and pictures, core's colors and this script). --check says
whether the portal changed since (exit 1 when it did), and tools/tests runs it, so CI fails until the tour is recorded
again with --wiki. For a change that does not show in the video (a fix behind the window), --stamp writes the stamp
without recording: look at the video first.

It runs offscreen in a temporary home folder: a few apps "installed" (their detect paths and records), one of them
behind its pinned release so the update notice shows, no network, and nothing from the machine it runs on (no user
or host names, no checkout path), no sound from the portal while it records and no controller. The pointer, the
clicks and the captions are drawn into the frames. Needs PyQt6 (the dev venv) and ffmpeg with libx264.
The frames are drawn by tools/tour_frames.py, which tools/app_tour.py uses too."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

SUITE = Path(__file__).resolve().parents[1]         # the repository, which is the suite
ROOT = SUITE
sys.path.insert(0, str(ROOT / "tools"))             # tour_frames.py

import tour_frames  # noqa: E402
from tour_frames import SCALE, Recorder  # noqa: E402

# The apps shown as installed. Core Unlock changes the board, so a tile of the first view has its triangle.
INSTALLED = ("check", "quickfix", "overlay", "cores", "upscaler", "controller", "sftp", "shadps4", "rpcs3", "quiz")
# Installed from an older release: the dot and the notice. A tile of the first view's top row, so the dot is on screen
# while its caption is spoken, and no app that changes the board: its tile has that mark too (owner, 06-12-2026).
BEHIND = "overlay"
BOARD = "cores"                                     # the tile whose mark the tour points at
BOARD_TIP = "quickfix"                              # its quickfix that changes the board has a tip that fits
THEME = "gunmetal"                                  # the theme it starts in: the one with the particles
LOADS, CLOCK = "CPU 12% 54°C | GPU 3% 61°C", "Wednesday 12/16/26 | 07:10 AM CET"    # not this computer's own
WEATHER_AT = "07:10"                                # CLOCK's time, as the weather's tip writes it
BATTERY = ("Controller", "DualSense Wireless Controller", 80, False)
TOWN = "Braila"                                     # the weather's place as typed (owner, 16-12-2026)
PLACES = {"results": [                              # Open-Meteo's sample answers about it, with its own spelling
    {"name": "Brăila", "admin1": "Brăila County", "country": "Romania", "latitude": 45.27152, "longitude": 27.97429},
    {"name": "Brăila", "admin1": "Ialoveni District", "country": "Moldova", "latitude": 46.91233,
     "longitude": 28.84293}]}
NOW = {"current": {"temperature_2m": -3, "weather_code": 2, "wind_speed_10m": 11, "relative_humidity_2m": 97,
                   "is_day": 1}}
FORECAST = SUITE / "tools" / "tour" / "forecast.webp"    # yr.no's page about TOWN on CLOCK's day
WEBSITE_SCREENS = 6                                 # the globe's page is shown this many screens long at most
# The browsers that can take its picture: under Windows' program folders and in the user's own
BROWSERS = (r"BraveSoftware\Brave-Browser\Application\brave.exe", r"Microsoft\Edge\Application\msedge.exe",
            r"Google\Chrome\Application\chrome.exe")
MUSIC = tour_frames.MUSIC_DIR / "the_quiet_engine_remix.ogg"
FADE = 2.0                                          # the music fades out over the video's last seconds
VOICE_MUSIC = 0.12                                  # the music under the voice (owner, 24-11-2026: 35 % too loud)
VOICE_VOLUME = 2.0                                  # the voice twice as loud as the engine makes it (owner)
READ = 0.25                                         # seconds a caption stays per word before the view changes
GAP = 0.4                                           # seconds of quiet after a spoken caption
CLOSING = "Thank you and have fun using the Portal."   # over the end card (owner, 24-11-2026)
# What the voice says as the portal goes to each theme, in the theme switcher's order after THEME
THEME_CAPTIONS = {"gunmetal-waves": "Gunmetal Waves: slow lines that glow and move behind the portal.",
                  "silver": "Silver, the light one.", "warm": "Warm, black with warm grays and bronze.",
                  "portable": "And Portable, black with amber: the theme a new portal starts in."}
TTS = SUITE / "dev" / "text"                        # Nexus TTS: its speech engine reads the captions
WIKI_VIDEO = SUITE / "docs" / "videos" / "portal-tour.mp4"
WIKI_POSTER = SUITE / "docs" / "images" / "portal" / "portal-tour-poster.webp"
STAMP = SUITE / "tools" / "portal-tour.stamp"       # the fingerprint of the portal the wiki's video was recorded from
# What the video shows, with this script: the portal's code and pictures, and core's colors (owner, 06-12-2026), its
# waves and its two kinds of particles
SHOWN = (SUITE / "portal" / "bc250_portal", SUITE / "portal" / "images", SUITE / "core" / "bc250_core" / "theme.py",
         SUITE / "core" / "bc250_core" / "waves.py", SUITE / "core" / "bc250_core" / "particles.py",
         SUITE / "core" / "bc250_core" / "drift.py", FORECAST, SUITE / "tools" / "tour_frames.py")
MANIFEST = SUITE / "portal" / "apps.toml"            # its tiles show in the video (tiles())


def prepare_home(home: Path) -> None:
    tour_frames.prepare_home(home)
    sys.path[:0] = [str(SUITE / "portal")]


def start_theme(name: str) -> None:
    """The theme the portal starts in, chosen in the tour's own home."""
    import importlib

    import bc250_core.theme
    bc250_core.theme.save_theme_name(name)
    importlib.reload(bc250_core.theme)              # the theme is read when the module is imported


def sample_weather(url: str, _params: dict) -> dict:
    """Open-Meteo's sample answer, in place of the network: the places by TOWN's name, or its weather."""
    return PLACES if "geocoding" in url else NOW


def browser() -> Path | None:
    """A browser of this computer that can take the website's picture."""
    roots = [Path(os.environ[name]) for name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
             if os.environ.get(name)]
    return next((root / name for name in BROWSERS for root in roots if (root / name).is_file()), None)


def website_picture(program: Path, folder: Path, size: tuple[int, int]) -> Path:
    """The website's front page as this checkout builds it, as wide as the video (*size*) and WEBSITE_SCREENS high at
    most, as a picture in *folder*. The browser *program* draws it without a window. It is asked over the DevTools
    protocol, because Brave takes no picture from its command line."""
    from PyQt6.QtCore import QCoreApplication, QUrl         # the tour's own application is there already
    from PyQt6.QtWebSockets import QWebSocket
    site, profile, out = folder / "site", folder / "browser", folder / "website.png"
    write = ("import sys; from pathlib import Path; sys.path[:0] = sys.argv[1:3]; from nexus_website import article; "
             "print(article.write(article.build(), Path(sys.argv[3])))")
    subprocess.run([sys.executable, "-B", "-c", write, str(SUITE / "dev" / "website"), str(SUITE / "core"), str(site)],
                   check=True, stdout=subprocess.DEVNULL)
    app = QCoreApplication.instance()
    running = subprocess.Popen(
        [str(program), "--headless=new", "--remote-debugging-port=0", "--remote-allow-origins=*", "--no-first-run",
         "--hide-scrollbars", "--disable-gpu", "--disable-extensions", "--disable-component-update",
         "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND", f"--user-data-dir={profile}",
         "about:blank"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    socket, answers, end = QWebSocket(), {}, time.monotonic() + 60
    socket.textMessageReceived.connect(lambda text: answers.update({json.loads(text).get("id"): json.loads(text)}))

    def until(ready):
        while not (found := ready()):
            if time.monotonic() > end or running.poll() is not None:
                raise RuntimeError(f"{program.name} gave no picture of the website")
            app.processEvents()
            time.sleep(0.01)
        return found

    def ask(method: str, session: str = "", **params) -> dict:
        number = ask.number = getattr(ask, "number", 0) + 1
        socket.sendTextMessage(json.dumps({"id": number, "method": method, "params": params}
                                          | ({"sessionId": session} if session else {})))
        answer = until(lambda: answers.pop(number, None))
        if "error" in answer:
            raise RuntimeError(f"{program.name}: {method}: {answer['error'].get('message')}")
        return answer["result"]

    def address() -> list[str] | None:                  # the browser writes its port and address there
        try:
            lines = (profile / "DevToolsActivePort").read_text(encoding="utf-8").split()
        except OSError:
            return None
        return lines if len(lines) == 2 else None

    try:
        port, path = until(address)
        socket.open(QUrl(f"ws://127.0.0.1:{port}{path}"))
        until(socket.isValid)
        width, height = 1920, 1080                      # the page as on a Full HD screen, in the video's own pixels
        target = ask("Target.createTarget", url="about:blank")["targetId"]
        page = ask("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        ask("Emulation.setDeviceMetricsOverride", page, width=width, height=height, mobile=False,
            deviceScaleFactor=size[0] / width)
        ask("Page.navigate", page, url=(site / "index.html").as_uri())

        def value(script: str):
            return ask("Runtime.evaluate", page, expression=script)["result"].get("value")
        until(lambda: value("document.readyState === 'complete' && location.protocol === 'file:'"))
        value("document.getAnimations().forEach(a => a.finish()); document.images.length && "
              "[...document.images].forEach(i => i.loading = 'eager')")
        until(lambda: value("document.fonts.status === 'loaded' && [...document.images].every(i => i.complete)"))
        tall = min(value("document.documentElement.scrollHeight"), WEBSITE_SCREENS * height)
        shot = ask("Page.captureScreenshot", page, captureBeyondViewport=True,
                   clip={"x": 0, "y": 0, "width": width, "height": tall, "scale": 1})
        out.write_bytes(base64.b64decode(shot["data"]))
        ask("Browser.close")
    finally:
        socket.abort()
        try:
            running.wait(10)
        except subprocess.TimeoutExpired:
            running.kill()
            running.wait()
    return out


class Tour(Recorder):
    def finish(self) -> int:
        close_log()
        return super().finish()

    def __init__(self, out: Path | None, fps: int, home: Path, speaker=None):
        from PyQt6.QtCore import QEvent, QSettings
        from PyQt6.QtWidgets import QApplication

        from bc250_core.app import create_app
        from bc250_core.theme import PORTAL_THEMES, theme_name
        from bc250_portal import INFO, LOGO_PATH, MANIFEST, audio, autostart, music, state_dir, wallpaper
        from bc250_portal.batteries import Device
        from bc250_portal.gamepad import Gamepad
        from bc250_portal.manifest import load
        from bc250_portal.sources import Records, Sources

        self.home = home
        self.speaker = speaker
        self.website: Path | None = None                    # the picture of the website's page, for a recording
        self.cues: list[tuple[float, Path, float]] = []     # the sounds under the video: second, file, volume
        self.music_at = 0.0                                 # the music starts when the welcome has ended
        self.until = 0                                      # the frame the caption is spoken or read by
        app = QApplication.instance() or create_app(INFO, [], theme=PORTAL_THEMES[theme_name()])   # the portal's own
        for fmt in (QSettings.Format.NativeFormat, QSettings.Format.IniFormat):
            QSettings.setPath(fmt, QSettings.Scope.UserScope, str(home / ".config"))
        wallpaper.pictures_home = lambda: home / "Pictures"      # Windows names the Pictures folder itself
        autostart.startup_folder = lambda: home / "Startup"      # and the Startup folder
        entries = load(MANIFEST)
        records = {}
        for entry in entries:
            if entry.key in INSTALLED:
                for path in entry.detect:
                    target = Path(os.path.expanduser(os.path.expandvars(path)))
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.touch()
                records[entry.key] = entry.tag
                if entry.key == BEHIND:
                    major, minor, _ = entry.version.split(".")
                    records[entry.key] = f"{entry.tag.rpartition('-v')[0]}-v{major}.{max(int(minor) - 1, 0)}.0"
        state_dir().mkdir(parents=True, exist_ok=True)
        (state_dir() / "installed.json").write_text(json.dumps(records), encoding="utf-8")
        from bc250_portal.main_window import MainWindow

        class Silent(audio.Sounds):                 # the Sound pill as on a board with an output, but nothing plays
            def available(self) -> bool:
                return True

            def play(self, name: str) -> bool:
                return False

        def no_controller():
            raise OSError("no controller in the tour")

        window = MainWindow(entries, Sources(state_dir() / "releases", download=None),
                            Records(state_dir() / "installed.json"), desktop=home / "Desktop",
                            menu=home / "menu", sounds=Silent(),
                            gamepad=Gamepad(source_factory=no_controller), music_player=music.Silent(),
                            weather_fetch=sample_weather)
        window.setWindowTitle(INFO.display_name)
        window.status_timer.stop()                  # the header's sample values stay
        window.battery_timer.stop()
        window.show_status = window.show_batteries = lambda: None
        window.big.set_status(LOADS, CLOCK)
        window.big.set_batteries([Device(*BATTERY)])
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)      # the recording computer's own battery goes now
        for surface in (window.big.waves, window.big.particles, window.big.drift):   # they move by the video's frames, not the clock
            surface.timer.timeout.disconnect(surface.tick)
        tour_frames.place(window)
        window.show()
        for _ in range(3):
            app.processEvents()
        super().__init__(out, fps, window, LOGO_PATH)

    # --- the tour -------------------------------------------------------------------------------------------
    def run(self) -> None:
        from bc250_core.appinfo import SUITE_MANUAL_URL
        from bc250_portal.bigpicture import DEVELOPMENT, DEVELOPMENT_LABEL
        from bc250_portal.main_window import CATEGORY_HINTS
        from bc250_portal.manifest import CATEGORIES

        w = self.window
        w.particles_box.setChecked(True)            # the portal starts with its particles (owner, 15-12-2026)
        title = self.card("BC250 Windows Suite", ["A tour of the portal"])
        self.overlay = title
        self.emit(title, round(3.5 * self.fps))
        self.overlay = None
        self.intro(title)

        self.say("The portal installs, updates and starts every app of the suite for the AMD BC-250 on Windows.")
        self.hold(3.5)
        self.say("One fullscreen view, for the keyboard, the mouse or a controller: its header, the suite's name.")
        self.move(self.at(w.big.title))
        self.hold(3)
        self.say("A click on the play symbol plays this tour, over the whole screen.")
        self.move(self.at(w.big.tour_button))
        self.hold(2.5)
        self.say("The book opens the wiki: everything about each app.")
        self.move(self.at(w.big.wiki_button))
        self.hold(1.2)
        self.click()                                # only the ring: the tour opens no browser
        self.hold(0.8)
        self.say("")                                # the card has no caption
        shown = self.frame()
        wiki = self.card("Wiki", [SUITE_MANUAL_URL.removeprefix("https://").rstrip("/")])
        self.fade(shown, wiki, 0.6)
        self.emit(wiki, round(2.8 * self.fps))
        self.fade(wiki, shown, 0.6)
        self.say("The globe opens the suite's website.")
        self.move(self.at(w.big.website_button))
        self.hold(0.6)
        self.click()                                # only the ring: the tour opens no browser
        self.hold(0.3)
        self.show_page(self.website, "It presents the portal and every app in it, with pictures.", scroll=8, stay=1)
        self.say("The orange clock shows the changelog.")
        self.move(self.at(w.big.changelog_button))
        self.hold(2.5)
        self.say("The symbols: Refresh looks again at which apps are installed.")
        self.move(self.at(w.refresh_button), 0.6)
        self.hold(2.6)

        battery = w.big.batteries[0]
        self.say("The battery indicator shows the battery level of each connected device, your controllers included.")
        self.move(self.at(battery), 0.6)
        self.hold(3)
        self.say("Its tip names the device, here a DualSense controller.")
        self.show_tip(battery)
        self.hold(3)
        self.hide_tip()

        self.settings()
        self.weather()

        self.say("An app with a newer release gets an orange dot, and the notice beside the name counts it.")
        self.move(self.at(self.top_row_tile(installed=True, key=BEHIND), 0.5, 0.3))
        self.hold(1.6)
        self.move(self.at(w.big.notice))
        self.hold(3.5)
        first = w.big.tiles["check"]
        self.say("Every app has a tile: its own icon and its name. The icon is gray until the app is installed.")
        self.move(self.at(first, 0.5, 0.3))
        self.hold(3.5)
        self.say("Board Test checks the board. It is always installed, as the first tile on Sustainable.")
        self.hold(3)
        self.say("Hover over a tile and a tip pops up: what the app does, its release, and how to open it.")
        self.show_tip(first)
        self.hold(4.5)
        self.hide_tip()
        self.say("Every tile has one. The symbols and the pills have their own tips too.")
        self.move(self.at(w.sysinfo_button), 0.7)   # the top row's other tips reach under the caption
        self.show_tip(w.sysinfo_button)
        self.hold(4.5)
        self.hide_tip()
        self.say("A press on a tile opens its app; its menu installs, updates and uninstalls it, in a terminal.")
        self.move(self.at(first, 0.5, 0.6))
        self.click(lambda: self.open_tile_menu(first))
        self.hold(3.5)
        self.close_popup()
        board = self.top_row_tile(installed=True, key=BOARD)
        self.say("Apps that change how the board runs carry an orange triangle, and the portal asks first. "
                 "All of them are software-only and can be undone.")
        self.move(self.at(board, 0.26, 0.78))       # under its mark: its tip would reach under the caption
        self.hold(5)

        self.say("")
        for index, category in enumerate(w.big.categories[1:], 1):
            label = DEVELOPMENT_LABEL if category == DEVELOPMENT else CATEGORIES[category]
            self.say(f"{label}: {CATEGORY_HINTS[category]}")
            self.move(self.tab_at(w.big.bar, index), 0.7)
            self.click(lambda i=index: w.big.bar.setCurrentIndex(i))
            self.hold(3.8)
            board = next((t for k, t in w.big.tiles.items() if t.isVisible() and k.startswith(BOARD_TIP)
                          and w.states[k].entry.changes_board), None)
            if board is not None:
                self.say("The tip of a marked app says what it changes, and how you undo that.")
                self.move(self.at(board, 0.5, 0.3), 0.6)
                self.show_tip(board)                # with "Changes the board"
                self.hold(5)
                self.hide_tip()
        self.say("")
        self.move(self.tab_at(w.big.bar, 0), 0.7)
        self.click(lambda: w.big.bar.setCurrentIndex(0))
        self.hold(0.6)

        self.wallpapers()
        self.controller()
        self.themes()
        self.say("")
        last = self.frame()
        end = self.card("BC250 Windows Suite", ["Everything about each app is in the wiki:",
                                               SUITE_MANUAL_URL.removeprefix("https://").rstrip("/")])
        self.fade(last, end, 0.8)
        self.overlay = end
        self.say(CLOSING)
        self.hold(5)
        self.wait()

    def settings(self) -> None:
        """The Settings page: what each pill does, the particles off and on again, and the weather's place chosen."""
        w = self.window
        self.say("☰ opens the Settings page, as the ☰ button on a controller does.")
        self.move(self.at(w.settings_button), 0.6)
        self.click(w.toggle_settings)
        self.hold(1.4)
        for pill, text in ((w.icons_box, "Icons on Desktop: one icon per app on the Desktop, or only the portal's."),
                           (w.sound_box, "Sound: the intro, the welcome and the clicks, on or off."),
                           (w.music_box, "Music: a quiet track while the portal is in front."),
                           (w.track_pill, "The music track: the portal's own, or yours."),
                           (w.theme_pill, "The theme switcher: one look for every app in the suite."),
                           (w.wallpaper_pill, "A wallpaper of your own behind the portal, seen through the pills."),
                           (w.clock_pill, "The clock: 12 or 24 hours, the seconds, and the time zone."),
                           (w.touch_pill, "The touchpad: how fast a controller's touchpad moves the mouse pointer."),
                           (w.login_box, "Start at login: the portal opens when you sign in to Windows.")):
            self.say(text)
            self.move(self.at(pill), 0.6)
            self.hold(2)
        self.say("Particles: the small glowing sparks that fall behind the portal. A click turns them off.")
        self.move(self.at(w.particles_box), 0.6)
        self.hold(1.2)
        self.click(lambda: w.particles_box.setChecked(False))
        self.hold(2)
        self.say("Another click, and they fall again. They belong to the Gunmetal theme, without a wallpaper.")
        self.click(lambda: w.particles_box.setChecked(True))
        self.hold(2.5)
        self.say("Particles II: sparks in many sizes. They follow the motion sensor of a DualSense controller.")
        self.move(self.at(w.drift_box), 0.6)
        self.click(lambda: w.drift_box.setChecked(True))
        self.hold(3)
        self.say("One kind shows at a time, so a click on Particles brings the falling ones back.")
        self.move(self.at(w.particles_box), 0.6)
        self.click(lambda: w.particles_box.setChecked(True))
        self.hold(2)

        self.say("Weather: choose a place, and its weather shows at the top.")
        self.move(self.at(w.weather_pill), 0.6)
        self.click(lambda: self.open_menu(w.weather_menu(), w.weather_pill))
        choose = next(a for a in self.popup.actions() if a.text().startswith("Choose a place"))
        self.move(self.at_action(choose), 0.5)
        self.click(self.popup.close)
        self.dialog(w.choose_place, self.place)
        self.until_true(lambda: w.weather is not None)
        w.weather_at = WEATHER_AT                   # its tip names the time of the sample clock
        w._show_weather()
        self.hold(1)
        self.say("B, Escape or ☰ again goes back to the apps.")
        self.move(self.at(w.settings_button), 0.6)
        self.click(w.toggle_settings)
        self.hold(1.4)

    def place(self, dialog) -> None:
        """The weather's place in its window: typed, searched for and used."""
        self.say("Type a city or town, then press Search.")
        self.move(self.over(dialog.name, 0.3), 0.5)
        for end in range(1, len(TOWN) + 1):
            dialog.name.setText(TOWN[:end])
            self.stay(3)
        self.move(self.over(dialog.search_button), 0.5)
        self.click(dialog.search)
        self.until_true(lambda: dialog.places)
        self.hold(0.8)
        self.say("Pick the right one from the list, then press Use this place.")
        self.move(self.over(dialog.results, 0.3), 0.5)
        self.hold(0.8)
        self.move(self.over(dialog.use_button), 0.5)
        self.hold(0.3)
        self.click(dialog.use)

    def weather(self) -> None:
        """The weather in the header, its tip, and the forecast a click on it opens."""

        w = self.window
        weather = w.big.status.weather
        self.say("The weather now starts the line at the top: its symbol, the place, the temperature and the sky.")
        self.move(self.at(weather, 0.3))
        self.hold(3)
        self.say("Its tip has the wind and the humidity too.")
        self.show_tip(weather)
        self.hold(3)
        self.hide_tip()
        self.say("A click on it opens the forecast for the next days, in Brave Browser.")
        self.hold(0.6)
        self.click()                                # only the ring: the tour opens no browser
        self.hold(0.5)
        self.show_page(FORECAST,
                       "It shows the weather now, and under it a table of the days to come.", scroll=2, stay=5)

    def show_page(self, source: Path | None, text: str, scroll: float, stay: float) -> None:
        """The web page a click opens, as a picture over the whole screen: *text* is its caption, and it scrolls down
        to its end in *scroll* seconds and stays there for *stay*."""
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QColor, QImage, QPainter
        shown = self.frame()
        page = None
        if shown is not None:                       # a timeline draws no frames
            picture = QImage(str(source))
            if picture.isNull():
                raise FileNotFoundError(source)
            page = QImage(shown.size(), shown.format())
            page.fill(QColor("black"))
            painter = QPainter(page)
            top = picture.scaledToWidth(page.width(), Qt.TransformationMode.SmoothTransformation)
            painter.drawImage(0, 0, top)
            painter.end()
        self.fade(shown, page, 0.6)
        self.overlay = page
        self.hold(1)
        self.say(text)
        self.hold(1)
        frames = round(scroll * self.fps)
        for i in range(1, frames + 1):
            if page is not None:
                part = i / frames
                page = page.copy()
                painter = QPainter(page)
                painter.drawImage(0, -round((top.height() - page.height()) * part * part * (3 - 2 * part)), top)
                painter.end()
                self.overlay = page
            self.emit(self.frame())
        self.hold(stay)
        self.wait()
        self.overlay = None
        self.say("")
        self.fade(page, self.frame(), 0.6)

    def wallpapers(self) -> None:
        """The Wallpaper pill: a picture chosen in the picker, its transparency, and no wallpaper again."""
        w = self.window
        self.move(self.at(w.settings_button), 0.6)
        self.click(w.toggle_settings)
        self.hold(0.6)
        self.say("The Wallpaper pill: a picture from your wallpaper folder, the portal's example, or none.")
        self.move(self.at(w.wallpaper_pill))
        self.click(lambda: self.open_menu(w.wallpaper_menu(), w.wallpaper_pill))
        self.hold(2.5)
        choose = next(a for a in self.popup.actions() if a.text().startswith("Choose a wallpaper"))
        self.say("Choose a wallpaper opens the picker. It shows the pictures of that folder, one at a time.")
        self.move(self.at_action(choose), 0.6)
        self.click(self.popup.close)
        self.dialog(w.choose_wallpaper, self.picker)
        self.say("The picture fills the screen, under a veil of the theme's color so the text stays readable.")
        self.hold(4)
        self.say("Transparency sets that veil, and the view changes while you move it.")
        self.move(self.at(w.wallpaper_pill), 0.6)
        self.click(lambda: self.open_menu(w.wallpaper_menu(), w.wallpaper_pill))
        slider = w.transparency_slider
        self.move(self.at_slider(slider, slider.value()), 0.5)
        self.hold(0.3)
        for target in (85, 30):
            self.drag(slider, target, 1.2)
            self.hold(0.5)
        self.say("No wallpaper takes it away again, and the particles come back.")
        none = next(a for a in self.popup.actions() if a.text() == "No wallpaper")
        self.move(self.at_action(none), 0.5)
        self.click(lambda: (self.popup.close(), w.remove_wallpaper()))
        self.popup = None
        self.hold(2.5)
        self.say("")
        self.move(self.at(w.settings_button), 0.6)
        self.click(w.toggle_settings)
        self.hold(0.6)

    def picker(self, dialog) -> None:
        """The Wallpaper picker: the next picture, the one before, and a click that applies it."""
        from PyQt6.QtWidgets import QDialogButtonBox

        self.hold(1.5)
        self.say("The arrows go to the next picture and back. Left and right on a controller do the same.")
        self.move(self.over(dialog.next_button), 0.6)
        self.click(lambda: dialog.step(1))
        self.hold(1.6)
        self.move(self.over(dialog.back_button), 0.6)
        self.click(lambda: dialog.step(-1))
        self.hold(1)
        self.say("A click on the picture applies it. The portal asks first, and keeps its own copy.")
        self.move(self.over(dialog.preview), 0.6)
        self.hold(0.4)
        self.click()

        def answer(box) -> None:
            self.hold(1.5)
            yes = box.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Yes)
            self.move(self.over(yes), 0.6)
            self.wait()
            self.click(yes.click)

        self.dialog(dialog.ask, answer)
        dialog.reject()

    def themes(self) -> None:
        """The theme switcher through every theme, each shown by the portal itself."""
        from bc250_core.theme import PORTAL_THEMES, theme_name

        w = self.window
        self.move(self.at(w.settings_button), 0.6)
        self.click(w.toggle_settings)
        self.hold(0.6)
        self.say("The theme switcher has five looks. Each click changes the portal to the next one.")
        self.move(self.at(w.theme_pill))
        w.theme_pill.setFocus()                     # its frame has the theme's own color
        self.hold(2)
        for _ in range(len(PORTAL_THEMES) - 1):
            names = list(PORTAL_THEMES)
            name = names[(names.index(theme_name()) + 1) % len(names)]
            self.say(THEME_CAPTIONS[name])
            self.click(w._next_theme)
            self.hold(6 if PORTAL_THEMES[name].waves is not None else 2.6)

    # --- the portal's own windows ----------------------------------------------------------------------------
    def dialog(self, run, script) -> None:
        """*run* opens one of the portal's windows and waits for it, as in the portal; *script* plays in it with the
        window, which it closes. A window opened from another shows over it."""
        from PyQt6.QtCore import QTimer

        before, failed = self.popup, []

        def play() -> None:
            window = self.app.activeModalWidget()
            self.note("show", "a window opens")
            window.adjustSize()
            middle = self.window.rect().center()
            window.move(middle.x() - window.width() // 2, max(20, middle.y() - window.height() // 2 - 60))
            if before is not None and before.isVisible():
                self.below.append(before)
            self.popup = window
            self.pump()
            try:
                script(window)
            except BaseException as exc:            # raised below: an error in Qt's own loop would end the process
                failed.append(exc)
                window.close()

        QTimer.singleShot(0, play)
        run()
        self.popup = before if before in self.below else None
        if self.popup is not None:
            self.below.remove(before)
        else:
            self.window.activateWindow()            # the focus shows again, as after a window closes in the portal
        if failed:
            raise failed[0]
        self.pump()

    def over(self, widget, fx: float = 0.5, fy: float = 0.5) -> tuple[float, float]:
        """Where a point of *widget*, in a window over the portal, is in the video."""
        from PyQt6.QtCore import QPoint
        point = widget.mapToGlobal(QPoint(round(widget.width() * fx), round(widget.height() * fy))) - self.window.pos()
        return point.x() * SCALE, point.y() * SCALE

    def until_true(self, ready, seconds: float = 10) -> None:
        """The portal's own thread gets its answer: no frame passes while it does."""
        end = time.monotonic() + seconds
        while not ready():
            if time.monotonic() > end:
                raise TimeoutError("The portal did not get its sample answer.")
            self.app.processEvents()
            time.sleep(0.01)

    # --- what moves behind the portal ------------------------------------------------------------------------
    def moving(self) -> bool:
        big = self.window.big
        return self.overlay is None and any(
            surface.look() is not None for surface in (big.waves, big.particles, big.drift))

    def stay(self, frames: int) -> None:
        """Each frame of its own while the waves or the particles move, else the same picture."""
        if self.ffmpeg is None or not self.moving():
            super().stay(frames)
            return
        for _ in range(frames):
            self.pump()
            self.emit(self.frame())

    def frame(self):
        """The next frame, the waves and the particles a frame further."""
        if self.ffmpeg is not None and self.moving():
            for surface in (self.window.big.waves, self.window.big.particles, self.window.big.drift):
                look = surface.look()
                if look is not None:
                    surface.clock += 1 / self.fps
                    if hasattr(surface, "move"):
                        surface.move(look, 1 / self.fps)
        return super().frame()

    def intro(self, before) -> None:
        """The intro the portal opens with, frame by frame from the title card (the intro follows the video's
        frames, not the clock), ending with the focus on the first tile. Its sound plays as the animation starts and
        the welcome when it has ended, as in the portal, at the portal's volumes. The music starts after the
        welcome."""
        from bc250_portal import audio
        from bc250_portal.bigpicture import INTRO_MS

        w = self.window
        w.start_up()
        intro = w.intro
        intro.animation.stop()
        pointer, self.pointer = self.pointer, (-100, -100)
        self.say("")
        intro._step(0.0)
        self.pump()
        self.fade(before, self.frame(), 0.8)
        self.sound(audio.SOUNDS / f"{audio.INTRO}.wav", audio.VOLUMES.get(audio.INTRO, audio.VOLUME))
        frames = round(INTRO_MS / 1000 * self.fps)
        for i in range(1, frames + 1):
            intro._step(i / frames)
            self.pump()
            self.emit(self.frame())
        intro._done()
        self.pump()
        welcome = audio.SOUNDS / f"{audio.WELCOME}.wav"
        if welcome.is_file():                       # a suite without the file plays none, as the portal
            self.sound(welcome, audio.VOLUMES.get(audio.WELCOME, audio.VOLUME))
            self.hold(tour_frames.duration(welcome) + 0.3)
        else:
            self.hold(0.8)
        self.music_at = self.frames / self.fps
        self.pointer = pointer

    def controller(self) -> None:
        """The focus moved as a controller moves it, and the categories changed with the shoulder buttons."""
        w = self.window
        pointer, self.pointer = self.pointer, (-100, -100)
        w.big.focus_first()
        self.pump()
        self.say("The d-pad, the joystick or the arrow keys move the focus. A or Enter opens the app. "
                 "X opens its menu, and Y updates it.")
        self.hold(1.2)
        for direction in ("right", "right", "right", "right", "left", "left"):     # the top row: above the captions
            self.press(lambda: w.big.move_focus(direction))
            self.hold(0.7)
        self.hold(1)
        self.say("LB and RB, or Page Up and Page Down, change the category.")
        for _ in range(2):
            self.press(lambda: w.big.change_category(1))
            self.hold(1.8)
        self.press(lambda: w.big.change_category(-2))
        self.hold(0.6)
        self.say("Up from the top row reaches the symbols and the notices; everything works the same with a mouse.")
        self.press(lambda: w.big.move_focus("up"))
        self.hold(2.5)
        self.say("")
        w.big.focus_first()
        self.hold(0.8)
        self.pointer = pointer

    def press(self, action) -> None:
        """A press on the controller: *action* moves the focus or changes the category."""
        self.note("show", "a press on the controller")
        action()

    def open_tile_menu(self, tile) -> None:
        self.note("show", "a menu opens")
        self.popup = self.window.tile_menu(self.window.states[tile.key].entry)
        self.popup.popup(tile.mapToGlobal(tile.rect().center()))    # below the tile it would reach under the caption
        self.pump()

    def close_popup(self) -> None:
        """The menu closes when its caption is spoken."""
        self.wait()
        self.note("away", "the menu closes")
        self.popup.close()
        self.popup = None
        self.pump()

    def top_row_tile(self, installed: bool, key: str | None = None):
        """A tile of the top row (above the captions) after the first, installed or not. With *key* only that app's
        tile. Without one the tour stops: a caption would name what is not on screen (owner, 15-12-2026: the orange
        dot)."""
        w = self.window
        shown = sorted((t for t in w.big.tiles.values() if t.isVisible()), key=lambda t: (t.y(), t.x()))
        return next((t for t in shown[1:] if t.y() == shown[0].y() and w.states[t.key].installed == installed
                     and key in (None, t.key)))

    def show_tip(self, widget) -> None:
        """*widget*'s tooltip as the portal shows it under the mouse, at the pointer: core's RoundedToolTip, with its
        rounded border and padding, drawn into the frames as a menu is. It stays until hide_tip()."""
        from PyQt6.QtCore import QPoint

        from bc250_core.widgets import RoundedToolTip, show_tooltip
        self.note("show", "a tip opens")
        x, y = self.pointer
        y += 30                                     # below the drawn arrow, as under a real pointer
        show_tooltip(self.window.mapToGlobal(QPoint(round(x / SCALE), round(y / SCALE))), widget.toolTip(), widget)
        self.pump()
        self.popup = RoundedToolTip._instance.popup if RoundedToolTip._instance is not None else None

    def hide_tip(self) -> None:
        """The tip goes when its caption is spoken."""
        from bc250_core.widgets import hide_tooltip
        self.wait()
        self.note("away", "the tip closes")
        hide_tooltip()
        self.popup = None
        self.pump()

    # --- the sound and the captions' time ------------------------------------------------------------------
    def sound(self, path: Path, volume: float) -> None:
        """*path* plays from the frame the video is at."""
        self.cues.append((self.frames / self.fps, path, volume))

    def wait(self, image=None) -> None:
        """The picture stays until the caption is spoken (with the voice) or read (READ a word)."""
        left = self.until - self.frames
        if left > 0:
            if image is None:
                self.stay(left)
            else:
                self.emit(image, left)

    def say(self, text: str) -> None:
        """A new caption, spoken with the voice. It waits until the caption before it is spoken (or read), so no
        caption is cut short. What the tour does after it is that caption's picture: it shows while the caption is
        spoken. "" ends a caption: what follows has none, and waits for it too."""
        self.wait()
        super().say(text)
        if text:
            self.until = self.frames + round(len(text.split()) * READ * self.fps)
            if self.speaker is not None:
                sound, seconds = self.speaker.speak(text)
                if sound is not None:
                    self.sound(sound, VOICE_VOLUME)
                self.until = max(self.until, self.frames + round((seconds + GAP) * self.fps))
        self.note("say", text, until=self.until)

    def open_menu(self, menu, pill) -> None:
        """*menu* under its *pill*, as a click on the pill opens it."""
        self.note("show", "a menu opens")
        self.popup = menu
        self.popup.popup(pill.mapToGlobal(pill.rect().bottomLeft()))
        self.pump()

    def at_action(self, action) -> tuple[float, float]:
        rect = self.popup.actionGeometry(action)
        top_left = self.popup.pos() - self.window.pos()
        return (top_left.x() + rect.center().x()) * SCALE, (top_left.y() + rect.center().y()) * SCALE

    def at_slider(self, slider, value: int) -> tuple[float, float]:
        from PyQt6.QtCore import QPoint
        from PyQt6.QtWidgets import QStyle, QStyleOptionSlider
        option = QStyleOptionSlider()
        slider.initStyleOption(option)
        option.sliderPosition = value
        handle = slider.style().subControlRect(QStyle.ComplexControl.CC_Slider, option,
                                               QStyle.SubControl.SC_SliderHandle, slider)
        point = slider.mapToGlobal(handle.center()) - self.window.pos() + QPoint(0, 0)
        return point.x() * SCALE, point.y() * SCALE

    def drag(self, slider, target: int, seconds: float) -> None:
        self.note("show", "the slider moves")
        start, frames = slider.value(), max(1, round(seconds * self.fps))
        for i in range(1, frames + 1):
            t = i / frames
            value = round(start + (target - start) * t * t * (3 - 2 * t))
            slider.setValue(value)
            self.pointer = self.at_slider(slider, value)
            self.pump()
            self.emit(self.frame())


def speech_engine() -> list[str] | None:
    """The command that starts Nexus TTS's speech engine (dev/text), None when it is not set up. Asked in a process
    of its own, in the real home folder: the tour's home has no engine, and this one's Qt and theme stay unread."""
    code = ("import json, sys; sys.path[:0] = sys.argv[1:]; from textspeech import engine_setup as s; "
            "print(json.dumps(s.serve_command() if s.installed() else None))")
    result = subprocess.run([sys.executable, "-c", code, str(SUITE / "core"), str(TTS)], capture_output=True,
                            text=True)
    try:
        return json.loads(result.stdout) if result.returncode == 0 else None
    except ValueError:
        return None


def tiles() -> list:
    """What the video shows of portal/apps.toml (owner, 15-11-2026: new tiles need a new video): each app's tiles in
    their order, with their names, categories and marks. Its tags and checksums are left out: a release changes
    them, and the video does not show them."""
    try:
        apps = tomllib.loads(MANIFEST.read_text(encoding="utf-8")).get("apps", {})
    except (OSError, tomllib.TOMLDecodeError):
        return []
    shown = ("name", "short", "category", "required", "changes_board", "withdrawn")
    return [[key, {field: app.get(field) for field in shown},
             [[h.get("key"), h.get("name"), h.get("changes_board", False)] for h in app.get("quickfixes", [])]]
            for key, app in apps.items() if isinstance(app, dict)]


def fingerprint() -> str:
    """A hash of what the video shows: the portal's code and pictures and core's colors (SHOWN), its tiles (tiles())
    and this script.
    The portal's version is left out: the video does not show it (a release changes only that line, and the video
    is recorded before it)."""
    digest = hashlib.sha256()
    files = [path for shown in SHOWN for path in ([shown] if shown.is_file() else shown.rglob("*"))
             if path.is_file() and "__pycache__" not in path.parts]
    for path in sorted([*files, Path(__file__).resolve()]):
        data = path.read_bytes()
        if path.suffix == ".py":
            data = b"\n".join(line for line in data.split(b"\n") if not line.startswith(b"__version__ = "))
        digest.update(path.relative_to(SUITE).as_posix().encode() + b"\0" + hashlib.sha256(data).digest())
    digest.update(b"tiles\0" + hashlib.sha256(json.dumps(tiles(), sort_keys=True).encode()).digest())
    return digest.hexdigest()


def stale() -> bool:
    """Whether the portal changed since the wiki's video was recorded (or no stamp says when it was)."""
    try:
        return STAMP.read_text(encoding="utf-8").strip() != fingerprint()
    except OSError:
        return True


def write_stamp() -> None:
    STAMP.write_text(fingerprint() + "\n", encoding="utf-8", newline="\n")


def wiki_copy(video: Path) -> int:
    """The wiki's copy of *video*: 1280 x 720 and about a third of the size, so the repository stays small, and the
    title card as its poster. ffmpeg's exit code."""
    WIKI_POSTER.parent.mkdir(parents=True, exist_ok=True)
    code = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-vf", "scale=1280:720:flags=lanczos",
         "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-tune", "stillimage", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(WIKI_VIDEO)]).returncode
    return code or subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-ss", "1", "-i", str(video), "-frames:v", "1",
         "-vf", "scale=1280:720:flags=lanczos", "-c:v", "libwebp", "-quality", "85", str(WIKI_POSTER)]).returncode


NO_ENGINE = ("The voice needs Nexus TTS's speech engine. Set it up once in Nexus TTS (dev\\text\\run.ps1: Set up the "
             "speech engine), or record with --no-voice.")


def close_log() -> None:
    """The portal's log closed: Windows does not delete the temporary home while the log is open."""
    from bc250_core import applog
    from bc250_portal import INFO
    applog.close(INFO.app_id)


def timeline(args) -> int:
    """What the tour does at which second, without recording it, and where picture, caption and voice part."""
    engine = None if args.no_voice or args.pace is not None else speech_engine()
    if not args.no_voice and args.pace is None and engine is None:
        print(NO_ENGINE, file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory(prefix="portal-tour-") as folder:
        home = Path(folder)
        speaker = (tour_frames.Pace(args.pace) if args.pace is not None
                   else tour_frames.Speaker(engine, home) if engine else None)
        prepare_home(home)
        start_theme(THEME)
        tour = Tour(None, args.fps, home, speaker)
        try:
            tour.run()
        finally:
            close_log()
            if speaker is not None:
                speaker.close()
    for event in tour.events:
        what = repr(event["what"]) if event["kind"] == "say" else event["what"]
        print(f"{event['frame'] / tour.fps:7.1f} s  {event['kind']:4}  {what}")
    print(f"{tour.frames / tour.fps:7.1f} s  the end")
    problems = tour_frames.out_of_sync(tour.events, tour.fps)
    for problem in problems:
        print(f"Out of sync at {problem}", file=sys.stderr)
    return 1 if problems else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", nargs="?", default="portal-tour.mp4")
    parser.add_argument("--music", type=Path, default=MUSIC, help="the track under the video (default: the suite's)")
    parser.add_argument("--no-music", action="store_true", help="a video without music")
    parser.add_argument("--no-voice", action="store_true",
                        help="no voice reading the captions out (it needs Nexus TTS's speech engine)")
    parser.add_argument("--wiki", action="store_true", help="also write the copy on the wiki's Portal Tour page")
    parser.add_argument("--wiki-only", action="store_true",
                        help="write only the wiki's copy and its poster, not OUT: the release's one video")
    parser.add_argument("--check", action="store_true",
                        help="only say whether the portal changed since the wiki's video was recorded (exit 1)")
    parser.add_argument("--stamp", action="store_true",
                        help="mark the wiki's video as current without recording: the change does not show in it")
    parser.add_argument("--timeline", action="store_true",
                        help="record nothing: print what the tour does at which second, and where the picture, the "
                             "caption and the voice part (exit 1)")
    parser.add_argument("--pace", type=float, metavar="SECONDS",
                        help="with --timeline: a voice of SECONDS a word, in place of the speech engine")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--size", choices=tuple(tour_frames.SIZES), default="1080p",
                        help="the video's size: 1080p (the default), 1440p or 2160p (4K, for YouTube)")
    args = parser.parse_args()
    if args.stamp:
        write_stamp()
        print(f"{STAMP.relative_to(SUITE).as_posix()}: the wiki's video is marked as current")
        return 0
    if args.check:
        if stale():
            print("The portal changed since the wiki's Portal Tour was recorded: record it again with\n"
                  "  tools/record-tour.sh --wiki-only\n"
                  "or, when the change does not show in the video, python3 tools/portal_tour.py --stamp\n"
                  "When the change is one the wiki describes, its Portal page (docs/portal.md) changes with it.",
                  file=sys.stderr)
            return 1
        print("The wiki's Portal Tour is current.")
        return 0
    tour_frames.set_size(args.size)
    if args.timeline:
        # The timeline names the portal's signs, such as ☰. A pipe on Windows takes the code page otherwise.
        sys.stdout.reconfigure(encoding="utf-8")
        return timeline(args)
    if not shutil.which("ffmpeg"):
        print("ffmpeg is needed", file=sys.stderr)
        return 1
    music = None if args.no_music else args.music.resolve()
    if music is not None and not music.is_file():
        print(f"No music at {music} (--no-music for a video without music)", file=sys.stderr)
        return 1
    engine = None if args.no_voice else speech_engine()
    if not args.no_voice and engine is None:
        print(NO_ENGINE, file=sys.stderr)
        return 1
    program = browser()
    if program is None:
        print("Brave, Edge or Chrome is needed, for the picture of the website", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory(prefix="portal-tour-") as folder:
        home = Path(folder)
        out = home / "portal-tour.mp4" if args.wiki_only else Path(args.out).resolve()
        speaker = tour_frames.Speaker(engine, home) if engine else None     # before the home is the tour's own
        prepare_home(home)
        start_theme(THEME)
        silent = home / "silent.mp4"
        tour = Tour(silent, args.fps, home, speaker)
        try:
            tour.website = website_picture(program, home, tour_frames.size())
            tour.run()
        finally:
            code = tour.finish()
            if speaker is not None:
                speaker.close()
        for problem in tour_frames.out_of_sync(tour.events, tour.fps):
            print(f"Out of sync at {problem}", file=sys.stderr)
        if code == 0:
            code = tour_frames.mix(silent, out, tour.frames / tour.fps, tour.cues, music, tour.music_at,
                                   VOICE_MUSIC if speaker is not None else 1.0, FADE)
        if code == 0 and (args.wiki or args.wiki_only):     # before the temporary folder goes, with --wiki-only
            code = wiki_copy(out)
            if code == 0:
                write_stamp()
                print(f"Written in the checkout {SUITE.name}:", WIKI_VIDEO.relative_to(SUITE).as_posix(), "and",
                      WIKI_POSTER.relative_to(SUITE).as_posix())
    if code:
        print(f"ffmpeg failed ({code})")
    elif not args.wiki_only:                        # with --wiki-only, the wiki's files above are the output
        print(out)
    return code


if __name__ == "__main__":
    # The video is written and the temporary home removed when main() returns. os._exit skips the interpreter's
    # shutdown, where Python destroys the Qt objects in no fixed order: that crashed now and then (exit code 139)
    # after a complete recording.
    try:
        status = main()
    except SystemExit as exc:                       # argparse: --help, or a wrong argument
        status = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    except BaseException:
        import traceback
        traceback.print_exc()
        status = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(status)
