# SPDX-License-Identifier: GPL-3.0-or-later
"""A Windows board with Shadow of the Tomb Raider on it, for the series: the game answers the keys as the real one did on
Bazzite on 17-12-2026, from the screens it showed on 21-12-2026. R starts a run that ends at once and writes the results, as the game does at its results screen.
The registry is a dictionary of its own, so no test writes to Windows' registry. Cyberpunk 2077 is the other game: it
shows its screens as the real one did, B and Enter run its benchmark, which writes a folder per run."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from game_benchmark import games, measures, screen
from game_benchmark.profiles import CYBERPUNK, SOTTR

BOARD = {"Cores": "8 cores, 16 threads", "GPU clock limit": "1800 MHz", "Memory split": "8192 MB",
         "CPU clock limit": "100% of 3200 MHz, High performance", "Windows": "26H2 build 26300.10253",
         "GPU driver": "40.7.216.117", "Update waiting": "No"}


class FakeRegistry:
    """winreg's calls the app makes, on a dictionary: {key: {name: (value, type)}}."""

    HKEY_CURRENT_USER, KEY_READ, KEY_SET_VALUE, REG_DWORD = "HKCU", 1, 2, 4

    def __init__(self, keys: dict[str, dict[str, tuple[object, int]]]) -> None:
        self.keys = keys

    def OpenKey(self, root, name, _reserved, _access):  # noqa: N802 (winreg's name)
        if name not in self.keys:
            raise FileNotFoundError(name)
        return name

    def QueryValueEx(self, key, name):  # noqa: N802
        if name not in self.keys[key]:
            raise FileNotFoundError(name)
        return self.keys[key][name]

    def SetValueEx(self, key, name, _reserved, kind, value):  # noqa: N802
        self.keys[key][name] = (value, kind)

    def CloseKey(self, key):  # noqa: N802
        pass


def settings(**changed: str) -> str:
    values = {**SOTTR.checked, **changed}
    return "".join(f"{name}={value}\r\n" for name, value in values.items())


class FakeMachine:
    def __init__(self, root: Path) -> None:
        self.folder = root / "Documents" / SOTTR.documents
        self.folder.mkdir(parents=True)
        self.registry = FakeRegistry({SOTTR.registry: {"VSync": (1, 4), "AA": (2, 4)}, r"Software\Other": {"X": (1, 4)}})
        self.has_game = True
        self.log = self.folder / SOTTR.log
        self.clock = time.time()
        self.on = False
        self.pressed: list[str] = []
        self.boards = [dict(BOARD)]             # one a read; the last stays
        self.by_hand_after: int | None = None   # the keys do not start a run; it starts by hand after so many waits
        self.waits = 0
        self.wrong: dict[str, str] = {}         # settings a run has otherwise
        self.desktop = SOTTR.desktop
        self.runs = 0
        self.focused = 0
        self.cpu = 0
        self.frozen_run: int | None = None      # the run during which the game stops
        self.killed = 0
        self.boot_id = "boot-1"
        self.pointer = 0
        self.page = "off"                       # the screen Shadow of the Tomb Raider shows
        self.row = 0                            # the chosen row of its main menu: Options is 2, Quit Game 4
        self.first_row = 0                      # the row that is chosen when the main menu comes
        self.thanks = False                     # the thanks of a first start lie over the menu
        self.lost_until = 0.0                   # the game stands still until then, and loses its keys
        self.keys_at: list[tuple[str, float]] = []
        self.problem = ""                       # why the game cannot start
        self.gpu = True                         # the GPU driver's tool answers
        self.reading_now = False
        self.ready: list[object] = []           # the steps asked for, and "restored"
        self.open_steps: list = []
        self.not_right: list[str] = []          # settings of Windows or the GPU driver
        self.left_undone: list[str] = []        # steps Windows refused
        self.defender_problem = ""

    def missing(self) -> list[str]:
        return []

    def board(self) -> dict[str, str]:
        return self.boards.pop(0) if len(self.boards) > 1 else self.boards[0]

    def background(self) -> list[str]:
        return ["Programs open: explorer.exe 194 MB", "Services running: 1. RpcSs"]

    def check(self, speed: bool = True) -> list[str]:
        return list(self.not_right)

    def defender(self, profile) -> tuple[str, str]:
        return self.defender_problem, "Windows Defender's exclusions: read"

    def remember(self) -> list[str]:
        return ["Settings: Screen 1920x1080 at 60 Hz"]

    def undone(self, keys: set[str]) -> list[str]:
        return list(self.left_undone) if keys else []

    def steps(self) -> list:
        return list(self.open_steps)

    def prepare(self, keys: set[str]) -> list[str]:
        self.ready.append(sorted(keys))
        return ["Power plan: High performance"]

    def restore(self) -> None:
        self.ready.append("restored")

    def running(self, program: str) -> bool:
        return self.on

    def installed(self, profile) -> bool:
        return self.has_game

    def documents(self, profile) -> Path:
        return self.folder

    def write_settings(self, profile) -> None:
        games.write_values(profile, self.registry)

    def launch(self, profile) -> str:
        if self.problem:
            return self.problem
        self.on, self.page = True, "launcher"
        self.log.write_text(f"> [Validate Settings] Desktop settings ({self.desktop}, Multi-monitor: off)\r\n",
                            encoding="utf-8")
        return ""

    def window(self, title: str):
        return (790, 444) if self.on else None

    def focus(self, title: str) -> str:
        self.focused += 1
        return "Game window: minimized, restored to 790x444" if self.focused == 1 else "Game window: 790x444, brought to the front"

    def start_keys(self) -> bool:
        return True

    def stop_keys(self) -> None:
        pass

    def cpu_time(self, program: str):
        if not self.on:
            return None
        if self.frozen_run != self.runs:
            self.cpu += 1
        return self.cpu

    def kill(self, profile) -> None:
        self.killed += 1
        self.on = False

    def pointer_away(self) -> None:
        self.pointer += 1

    def there(self) -> set[screen.Mark]:
        """The marks on the screen now."""
        rows = {screen.SOTTR_CREDITS: 3, screen.SOTTR_QUIT: 4}      # a chosen row looks different
        return {"menu": {mark for mark, row in rows.items() if row != self.row}
                | ({screen.SOTTR_THANKS} if self.thanks else set())
                | ({screen.SOTTR_OPTIONS} if self.row == 2 else set()),
                "options": {screen.SOTTR_LIST}, "display": {screen.SOTTR_BENCHMARK},
                "results": {screen.SOTTR_BENCHMARK, screen.SOTTR_RESULTS}}.get(self.page, set())

    def look(self, marks) -> dict[screen.Mark, float]:
        there = self.there()
        return {mark: 1.0 if mark in there else 0.3 for mark in marks}

    def _menu_key(self, name: str) -> None:
        """What a key does on the game's own screens, before the benchmark."""
        if self.page == "launcher" and name == "enter":
            self.page, self.row = "menu", self.first_row
        elif self.page == "menu" and self.thanks:
            self.thanks = name != "enter"
        elif self.page == "menu" and name in ("up", "down"):
            self.row = (self.row + (1 if name == "down" else -1)) % 5
        elif self.page == "menu" and name == "enter" and self.row == 2:
            self.page, self.row = "options", 0
        elif self.page == "options" and name == "down":
            self.row += 1
        elif self.page == "options" and name == "enter" and self.row == 3:
            self.page = "display"

    def start_reading(self, profile) -> None:
        self.reading_now = True

    def reading(self) -> measures.Sample:
        gpu = (97.0, 1800.0, 63.0) if self.gpu else (None, None, None)
        return (self.clock, *gpu, 5.0, 40.0, 67.0, 43.0 if self.gpu else None, 95.0, 6.5, None, 21.0, 0.4, 3.0, 48.0)

    def stop_reading(self) -> None:
        self.reading_now = False

    def boot(self) -> str:
        return self.boot_id

    def last_boot_kernel(self) -> str:
        return ""

    def first_key_at(self, name: str) -> float:
        return next(at for key, at in self.keys_at if key == name)

    def press(self, name: str) -> bool:
        self.pressed.append(name)
        self.keys_at.append((name, self.clock))
        if self.clock < self.lost_until:
            return True
        self._menu_key(name)
        if name == "r" and self.page in ("display", "results") and self.by_hand_after is None:
            if self.frozen_run == self.runs + 1:
                self.runs += 1                  # it starts, and never ends
                with self.log.open("a", encoding="utf-8") as fh:
                    fh.write(f"> {SOTTR.started}\r\n")
                return True
            self.run()
        if self.pressed[-7:] == ["esc", "esc", "esc", "down", "down", "enter", "enter"]:
            self.on = False
        return True

    def run(self) -> None:
        self.runs += 1
        self.page = "results"
        stamp = f"2026-12-17_11.{20 + self.runs:02d}.00"
        with self.log.open("a", encoding="utf-8") as fh:
            fh.write(f"> {SOTTR.started}\r\n> {SOTTR.stopped}\r\n> {SOTTR.shown} Monitor #0\r\n")
        result = self.folder / f"SOTTR_BC-250_{stamp}.txt"
        result.write_text(f"\tAverage FPS: {70 + self.runs}.5\r\n\t\tNum Frames: 12000\r\n\r\nSettings:\r\n\r\n"
                          f"{settings(**self.wrong)}\x00", encoding="utf-8")
        frames = self.folder / f"SOTTR_BC-250_frametimes_{stamp}.txt"
        frames.write_text("Frame, Time (ms), Delta (ms) , Memory (mb)\r\n" +
                          "".join(f"{n:5d},{n * 13.0:.3f},{0 if n == 1 else 13.0:.3f},5248\r\n" for n in range(1, 400)),
                          encoding="utf-8")
        for path in (result, frames):
            os.utime(path, (self.clock, self.clock))

    def sleep(self, seconds: float) -> None:
        self.clock += seconds
        self.waits += 1
        if self.by_hand_after is not None and self.waits >= self.by_hand_after:
            self.by_hand_after = None
            self.run()                          # started by hand

    def now(self) -> float:
        return self.clock


def cyberpunk_settings(**changed: object) -> dict:
    """A UserSettings.json with the agreed values, and *changed* (group/name: value) otherwise."""
    groups: dict[str, list[dict]] = {}
    for name, value in {**CYBERPUNK.values, **changed}.items():
        group, option = name.rsplit("/", 1)
        entry = {"name": option, "type": "string_list", "value": value, "index": 0}
        if option == "LODPreset":
            entry.update(values=["Low", "Medium", "High"], index=2 if value == "High" else 0)
        groups.setdefault(group, []).append(entry)
    return {"version": 154, "data": [{"group_name": group, "options": options} for group, options in groups.items()]}


# The screens on which each mark shows
SHOWS = {screen.CYBERPUNK_INTRO: {"intro"}, screen.CYBERPUNK_TITLE: {"title"}, screen.CYBERPUNK_MENU: {"menu"},
         screen.CYBERPUNK_SETTINGS: {"settings", "graphics"}, screen.CYBERPUNK_GRAPHICS: {"graphics"},
         screen.CYBERPUNK_QUESTION: {"question"}}


class FakeCyberpunk(FakeMachine):
    """Cyberpunk 2077 from GOG: no log, its settings in a JSON file, a folder per run in benchmarkResults. Its intro
    video ends by itself after *intro* s, and a key comes in only once its screen is fully there: the title screen
    builds for *late* s, the main menu for 5 s after Space, the title comes back 16 s after Enter on the results."""

    def __init__(self, root: Path) -> None:
        FakeMachine.__init__(self, root)
        self.screen = "off"
        self.since = 0.0                        # when the screen came
        self.intro = 40.0
        self.late = 0.0
        self.tab = 0                            # Settings opens on Sound, and on the last page after that; 3 is Graphics
        self.looks = 0
        self.hidden = False                     # the screenshots show none of the marks
        self.folder = root / "Documents" / CYBERPUNK.documents / CYBERPUNK.results
        self.folder.mkdir(parents=True)
        self.settings_file = root / CYBERPUNK.settings
        self.settings_file.parent.mkdir(parents=True)
        self.settings_file.write_text(json.dumps(cyberpunk_settings(**{"/graphics/presets/ResolutionScaling": "FSR2",
                                                                     "/graphics/advanced/LODPreset": "Low"})),
                                      encoding="utf-8")

    def documents(self, profile) -> Path:
        return self.folder.parent

    def write_settings(self, profile) -> None:
        games.write_settings(self.settings_file, profile)

    def launch(self, profile) -> str:
        self.on = True
        self._show("intro")
        return ""

    def _show(self, name: str, building: float = 0.0) -> None:
        self.screen, self.since = name, self.clock + building

    def _now(self) -> str:
        """The screen, after what changes by itself."""
        if self.screen == "intro" and self.clock - self.since >= self.intro:
            self._show("title", self.late)
        return self.screen if self.clock >= self.since else "building"

    def there(self) -> set[screen.Mark]:
        self.looks += 1
        shown = self._now()
        return set() if self.hidden else {mark for mark, screens in SHOWS.items() if shown in screens}

    def press(self, name: str) -> bool:
        self.pressed.append(name)
        self.keys_at.append((name, self.clock))
        shown = self._now()
        if shown == "intro" and name == "space":
            self._show("title", self.late)
        elif shown == "title" and name == "space":
            self._show("menu", 5.0)
        elif shown == "menu" and name == "enter" and self.pressed[-3:-1] == ["down", "up"]:
            self._show("graphics" if self.tab == 3 else "settings", 1.0)
        elif shown == "menu" and name == "enter" and self.pressed[-4:-1] == ["down"] * 3:
            self.on = False                     # Quit Game
        elif shown == "settings" and name == "3":
            self.tab += 1
            self.screen = "graphics" if self.tab == 3 else "settings"
        elif shown == "graphics" and name == "b":
            self._show("question")
        elif shown == "question" and name == "enter" and self.by_hand_after is None:
            self.run()
        elif shown == "results" and name == "esc":
            self._show("leave")
        elif shown == "leave" and name == "enter":
            self._show("title", 16.0)
        return True

    def run(self) -> None:
        self.runs += 1
        stamp = f"2026-12-17_19-{10 + self.runs:02d}-00"
        run = self.folder / f"benchmark_{stamp}"
        run.mkdir()
        data = {"averageFps": 58.5 + self.runs, "frameNumber": 3800, "renderWidth": 1920, "renderHeight": 1080,
                "windowMode": 2, "verticalSync": False, "fpsClamp": -1, "upscalingType": 0,
                "frameGenerationType": 0, "textureQualityPresetLocalizedName": "UI-Settings-Video-QualitySetting-High",
                "DLSSEnabled": False, "FSR2Enabled": False, "FSR3Enabled": False, "FSR4Enabled": False,
                "XeSSEnabled": False, "DRSEnabled": False, "rayTracingEnabled": False,
                "rayTracedPathTracingEnabled": False, **self.wrong}
        (run / games.FRAMES).write_text("Frame index, Frame time (ms), DLSS Frame Generation (ms), FSR3 Frame "
                                        "Generation (ms), XeSS Frame Generation (ms), CPU memory (MB), GPU memory (MB)\n"
                                        + "".join(f"{n}, 17.00, 17.00, 17.00, 17.00, 0.00\n" for n in range(400)),
                                        encoding="utf-8")
        (run / games.SUMMARY).write_text(json.dumps({"RootType": "worldBenchmarkSummary", "Data": data}),
                                         encoding="utf-8")
        for path in (run / games.FRAMES, run / games.SUMMARY):
            os.utime(path, (self.clock, self.clock))
        self._show("results")
