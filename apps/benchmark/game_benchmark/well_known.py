# SPDX-License-Identifier: GPL-3.0-or-later
"""The well-known tests beside our own scenes (owner, 29-12-2026): 3DMark Steel Nomad and Geekbench 7, six runs each as ours.
The app starts them as the user would, because their free versions have no other way (measured on Windows on BC-250, 29-12-2026):

- 3DMark is started, and its button is found by reading the screen with Windows' own text recognition. The score is in the
  name of the file that 3DMark saves. The file itself is never opened or shared: it holds an upgrade key.
- Geekbench has a command. It prints the total and the address of the result's page. The parts are on that page only, so it opens
  in the user's browser, and one screen of it is read. Together the parts must give the total, else they do not count.

Nobody may use the mouse meanwhile."""

from __future__ import annotations

import ctypes
import math
import os
import re
import subprocess
import tempfile
import time
from collections.abc import Callable
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QStandardPaths

from bc250_core import applog
from bc250_core.platform import NO_WINDOW, open_path, outside_bundle, powershell_argv

from . import keys, screen

TOTAL = "score"                         # the test's own score, beside its parts
STEEL, GEEKBENCH = "steelnomad", "geekbench"
WM_CLOSE, WHEEL, NOTCH = 0x0010, 0x0800, 120
ALT, KEY_UP = 0x12, 0x0002
SAME_ROW = 8                            # px between the middles of two words of one row
EXACT = 2                               # points between the total and what the parts give: they are rounded
PAGE = re.compile(r"https://browser\.geekbench\.com/v7/gpu/\d+")
SCORE = re.compile(r"GPU Score\s+(\d+)")
SAVED = "3DMark-SteelNomad-*.3dmark-result"
REASON = re.compile(r"Message: ([^\r\n]+)")
INSTALLED = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
LOG_END = 64 << 10                      # bytes of 3DMark's log to look for the reason in

_READ = r"""
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$task = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and
    $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -like 'IAsyncOperation?1' } | Select-Object -First 1
function Wait-For($asked, $type) { $one = $task.MakeGenericMethod($type).Invoke($null, @($asked)); $one.Wait(); $one.Result }
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$file = Wait-For ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:BC250_PICTURE)) ([Windows.Storage.StorageFile])
$stream = Wait-For ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Wait-For ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Wait-For ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
$found = Wait-For ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
foreach ($line in $found.Lines) { foreach ($word in $line.Words) { $box = $word.BoundingRect
    '{0}|{1}|{2}|{3}|{4}' -f [int]$box.X, [int]$box.Y, [int]$box.Width, [int]$box.Height, $word.Text } }
$stream.Dispose()
"""


class KnownError(RuntimeError):
    """Why a test gave no score, as the window says it."""


@dataclass(frozen=True)
class Part:
    name: str
    clear: float                        # % from which it counts as faster or slower


@dataclass(frozen=True)
class Known:
    key: str
    name: str
    what: str
    clear: float                        # % for the total
    length: int                         # s of one run, with what goes around it
    parts: tuple[Part, ...] = ()

    @property
    def names(self) -> list[str]:
        return [part.name for part in self.parts]


# The limits are how far five runs of one driver were apart (Windows on BC-250, 29-12-2026), rounded up
TESTS = (Known(STEEL, "3DMark Steel Nomad", "DirectX 12, draws as a game does", 1.0, 112),
         Known(GEEKBENCH, "Geekbench 7", "Vulkan, lets the GPU calculate", 4.0, 205,
               (Part("Background Blur", 18.0), Part("Face Tracking", 2.0), Part("Super Resolution", 2.0),
                Part("Horizon Detection", 3.0), Part("Photo Filter", 2.0), Part("Video Filter", 4.0), Part("RAW", 7.0),
                Part("Feature Matching", 5.0), Part("Path Tracer", 10.0), Part("Particle Physics", 3.0),
                Part("Fluid Simulation", 1.0))))


def test(key: str) -> Known:
    return next(one for one in TESTS if one.key == key)


@dataclass(frozen=True)
class Word:
    x: int
    y: int
    w: int
    h: int
    text: str

    @property
    def middle(self) -> tuple[int, int]:
        return self.x + self.w // 2, self.y + self.h // 2


def words(said: str) -> list[Word]:
    """What the text recognition printed: x|y|width|height|word."""
    found = []
    for line in said.splitlines():
        cells = line.split("|", 4)
        if len(cells) == 5 and all(cell.lstrip("-").isdigit() for cell in cells[:4]):
            found.append(Word(*map(int, cells[:4]), cells[4].strip()))
    return found


def _light(name: Word, found: list[Word]) -> bool:
    """Whether *name*, a Nomad, is the one of Steel Nomad Light, which is another test: Light is beside it or right under it."""
    return any(word.text.lower() == "light" and -name.h <= word.y - name.y <= 2 * name.h
               and abs(word.x - name.x) <= name.w + 4 * name.h for word in found)


def button(found: list[Word]) -> tuple[int, int] | None:
    """Where Steel Nomad starts: RUN AGAIN under its result, else the RUN under its name. None on a screen that has Steel Nomad
    Light alone."""
    nomads = [word for word in found if word.text.lower() == "nomad"]
    names = [word for word in nomads if not _light(word, found)]
    if nomads and not names:
        return None
    for word in found:
        if word.text.upper() == "AGAIN":
            return word.middle
    for name in names:
        under = [word for word in found if word.text.upper() == "RUN" and word.y > name.y and abs(word.x - name.x) < 200]
        if under:
            return min(under, key=lambda word: word.y).middle
    return None


def parts(found: list[Word], known: Known) -> dict[str, int]:
    """The score of each part on the screen. A row is known by its first word: the second was misread at times."""
    scores = {}
    for name in known.names:
        for word in found:
            if word.text != name.split()[0]:
                continue
            row = sorted((other for other in found if other.x > word.x and abs(other.middle[1] - word.middle[1]) <= SAME_ROW),
                         key=lambda other: other.x)
            digits = [re.sub(r"[.,\s]", "", other.text) for other in row]
            if score := next((int(one) for one in digits if re.fullmatch(r"\d{4,6}", one)), None):
                scores[name] = score
                break
    return scores


def right(scores: dict[str, int], known: Known, total: int) -> bool:
    """Geekbench's total is the geometric mean of its parts, so a number that was misread shows."""
    if any(name not in scores for name in known.names):
        return False
    return abs(math.exp(sum(math.log(scores[name]) for name in known.names) / len(known.names)) - total) <= EXACT


def why(log: str) -> str:
    """The reason of the last failed test in 3DMark's *log*."""
    found = REASON.findall(log)
    if not found:
        return "3DMark gave no reason."
    if "full screen" in found[-1].lower():
        return "3DMark could not switch to full screen. Another window came in front of it."
    return f"3DMark says: {found[-1].strip()}"


def listed_version(name: str) -> str:
    """The version of the program called *name* in Windows' list of installed programs, "" without it."""
    try:
        import winreg
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):  # type: ignore[attr-defined]
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, INSTALLED, 0, winreg.KEY_READ | view) as top:  # type: ignore[attr-defined]
                for place in range(winreg.QueryInfoKey(top)[0]):  # type: ignore[attr-defined]
                    with winreg.OpenKey(top, winreg.EnumKey(top, place)) as key:  # type: ignore[attr-defined]
                        try:
                            if winreg.QueryValueEx(key, "DisplayName")[0] == name:  # type: ignore[attr-defined]
                                return str(winreg.QueryValueEx(key, "DisplayVersion")[0])  # type: ignore[attr-defined]
                        except OSError:                 # a program without a name or a version
                            continue
    except (ImportError, OSError):
        pass
    return ""


def _programs() -> Path:
    return Path(os.environ.get("ProgramFiles", r"C:\Program Files"))


class Desk:
    """The screen, the mouse and the windows of this board. Tests use one of their own."""

    sleep = staticmethod(time.sleep)
    clock = staticmethod(time.monotonic)

    def __init__(self) -> None:
        self.size = (1, 1)

    def program(self, key: str) -> Path:
        return _programs() / {STEEL: r"UL\3DMark\3DMark.exe", GEEKBENCH: r"Geekbench 7\geekbench7.exe"}[key]

    def installed(self, key: str) -> bool:
        return self.program(key).is_file()

    def version(self, key: str) -> str:
        """As Windows lists the program: the files of both give no version of their own (Windows on BC-250, 31-12-2026). "" when
        it is not in the list."""
        return listed_version({STEEL: "3DMark", GEEKBENCH: "Geekbench 7"}[key])

    def saved(self) -> set[str]:
        """The names of Steel Nomad's results. The files are not opened."""
        documents = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation))
        return {path.name for path in (documents / "3DMark").glob(SAVED)}

    def reason(self) -> str:
        """Why 3DMark's last test failed, in plain words. 3DMark says it only in its log."""
        documents = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation))
        try:
            with (documents / "3DMark" / "3DMark.log").open("rb") as file:
                file.seek(max(0, file.seek(0, os.SEEK_END) - LOG_END))
                said = file.read().decode("utf-8", "replace")
        except OSError:
            said = ""
        return why(said)

    def start(self, key: str) -> None:
        with outside_bundle():
            subprocess.Popen([str(self.program(key))], cwd=self.program(key).parent, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)

    def ask(self, key: str, *arguments: str, seconds: float) -> str:
        """What the program prints. It holds the key of the result's page, so it is never logged or kept."""
        with outside_bundle():
            running = subprocess.Popen([str(self.program(key)), *arguments], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        try:
            return running.communicate(timeout=seconds)[0].decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            running.kill()
            running.communicate()
            return ""

    def open(self, address: str) -> bool:
        return open_path(address)

    def words(self) -> list[Word]:
        """The screen, read by Windows. The picture is gone right after: anything can be on a screen."""
        image = screen.grab()
        if image is None:
            return []
        self.size = (image.width(), image.height())
        handle, name = tempfile.mkstemp(suffix=".png", prefix="benchmark-")
        os.close(handle)
        try:
            image.save(name)
            done = subprocess.run(powershell_argv(_READ), capture_output=True, encoding="utf-8", errors="replace", timeout=60,
                                  creationflags=NO_WINDOW, env={**os.environ, "BC250_PICTURE": name})
            return words(done.stdout)
        except (OSError, subprocess.TimeoutExpired):
            return []
        finally:
            Path(name).unlink(missing_ok=True)

    def click(self, x: int, y: int) -> None:
        keys.Keys().click(x, y, self.size)

    def there(self, title: str) -> bool:
        return keys.window(title) is not None

    def front(self, title: str) -> bool:
        """The window with *title* in front. Windows lets a program do that after a key, so it gets Alt."""
        found = keys._windows(title)
        if not found:
            return False
        user32 = keys._user32()
        user32.keybd_event(ALT, 0, 0, 0)
        user32.SetForegroundWindow(wintypes.HWND(found[0]))
        user32.keybd_event(ALT, 0, KEY_UP, 0)
        self.sleep(0.6)
        user32.GetForegroundWindow.restype = wintypes.HWND
        return user32.GetForegroundWindow() == found[0]

    def wheel(self, title: str, notches: int) -> None:
        """Down, with the pointer in the middle of the window with *title*."""
        found, user32, box = keys._windows(title), keys._user32(), wintypes.RECT()
        if not found:
            return
        user32.GetWindowRect(wintypes.HWND(found[0]), ctypes.byref(box))
        user32.SetCursorPos((box.left + box.right) // 2, (box.top + box.bottom) // 2)
        for _ in range(notches):
            user32.mouse_event(WHEEL, 0, 0, ctypes.c_uint32(-NOTCH), 0)
            self.sleep(0.12)

    def close(self, title: str) -> None:
        for window in keys._windows(title):
            keys._user32().PostMessageW(wintypes.HWND(window), WM_CLOSE, 0, 0)

    def close_tab(self) -> None:
        keys.Keys().press("ctrl+w")


class _Runs:
    def __init__(self, desk: Desk) -> None:
        self.desk = desk

    def wait(self, true: Callable[[], object], seconds: float, step: float = 1.0) -> bool:
        until = self.desk.clock() + seconds
        while not true():
            if self.desk.clock() >= until:
                return False
            self.desk.sleep(step)
        return True


class SteelNomad(_Runs):
    WINDOW, RUNNING = r"^3DMark$", r"^3DMark Steel Nomad"
    OPENS, SHOWS, ENDS = 120, 90, 420                   # s for 3DMark to open, to show its button, and for one run
    BEGINS, TRIES = 40, 4                               # s from the button to the test's own window, and how often to press it

    def run(self) -> tuple[dict[str, int], str]:
        desk = self.desk
        if not desk.there(self.WINDOW):
            desk.start(STEEL)
            if not self.wait(lambda: desk.there(self.WINDOW), self.OPENS):
                raise KnownError("3DMark did not open.")
        before = desk.saved()
        # 3DMark shows its button before it listens to it (Windows on BC-250, 29-12-2026), so a press can do nothing
        for _ in range(self.TRIES):
            self.press()
            if self.wait(lambda: desk.there(self.RUNNING) or desk.saved() - before, self.BEGINS):
                break
        else:
            raise KnownError("3DMark did not start Steel Nomad.")
        if not self.wait(lambda: desk.saved() - before, self.ENDS):
            raise KnownError("Steel Nomad gave no result. Was the mouse or the keyboard used?")
        score = re.search(r"SteelNomad-(\d+)-", max(desk.saved() - before))
        if score is None:
            raise KnownError(f"Steel Nomad failed. {desk.reason()}")
        return {TOTAL: int(score[1])}, ""

    def press(self) -> None:
        place = None

        def shown() -> bool:
            """Twice at the same place: the page slides in while 3DMark opens."""
            nonlocal place
            before, place = place, button(self.desk.words()) if self.desk.front(self.WINDOW) else None
            return place is not None and before is not None and math.dist(place, before) <= 3
        if not self.wait(shown, self.SHOWS):
            raise KnownError("3DMark did not show the button that starts Steel Nomad.")
        self.desk.click(*place)

    def close(self) -> None:
        self.desk.close(self.WINDOW)
        self.wait(lambda: not self.desk.there(self.WINDOW), 30)


class Geekbench(_Runs):
    WINDOW = r"Geekbench.* - "                          # the result's page in a browser: its title, and the browser's name
    ENDS, OPENS, TURNS, NOTCHES = 900, 40, 14, 2

    def run(self) -> tuple[dict[str, int], str]:
        said = self.desk.ask(GEEKBENCH, "--gpu", "Vulkan", seconds=self.ENDS)
        total, page = SCORE.search(said), PAGE.search(said)
        if total is None or page is None:
            raise KnownError("Geekbench gave no result. It needs the internet.")
        scores: dict[str, int] = {}
        for _ in range(2):                              # a page that loads slowly gets a second chance
            scores = self.read(page[0], int(total[1]))
            if scores:
                break
        if not scores:
            applog.result("Geekbench: the app could not read the parts from the page. Only the total of this run counts.")
        return {TOTAL: int(total[1]), **scores}, page[0]

    def read(self, page: str, total: int) -> dict[str, int]:
        """The parts, from the screen where they are all in view; {} when they do not give the total."""
        desk, known, scores = self.desk, test(GEEKBENCH), {}
        if not desk.open(page) or not self.wait(lambda: desk.there(self.WINDOW), self.OPENS):
            return {}
        desk.sleep(3)
        try:
            for _ in range(self.TURNS):
                if not desk.front(self.WINDOW):
                    return {}
                scores.update(parts(desk.words(), known))
                if right(scores, known, total):
                    return scores
                desk.wheel(self.WINDOW, self.NOTCHES)
                desk.sleep(0.8)
            return {}
        finally:
            if desk.front(self.WINDOW):                 # never another page of the user's
                desk.close_tab()
                desk.sleep(2)

    def close(self) -> None:
        """Its command ended by itself, and the page is closed."""


def runner(key: str, desk: Desk) -> SteelNomad | Geekbench:
    return {STEEL: SteelNomad, GEEKBENCH: Geekbench}[key](desk)
