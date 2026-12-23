# SPDX-License-Identifier: GPL-3.0-or-later
"""What a game shows, read off a screenshot (owner, 21-12-2026: keys on timers came before the game took them, or a
minute after it could). A mark is a spot of a screen that looks the same every time, such as a menu or a button, as a
picture of the size of the spot. The screenshot's spot is compared with that picture: the lightness of the two, each
less its mean, as a correlation. On 170 screenshots of a series of Cyberpunk 2077 a mark on screen scored 0.98 to
1.00, and other screens at most 0.30. The marks are cut from a screen of 1920 x 1080, and a screenshot of another
size is scaled to it first. Shadow of the Tomb Raider's menu sways up to 10 pixels with its camera, so a mark of it is
looked for around its spot too: on 250 screenshots it scored 0.94 to 1.00, and another row that is chosen at most 0.82.
The marks are BC-250 Game Benchmark's, cut on the Bazzite board, since the game is the same build. Windows copies
the screenshot out of the desktop itself (BitBlt), between runs only: no program starts and no window opens, which once
took the game out of full screen."""

from __future__ import annotations

import ctypes
import math
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import QImage

MARKS = Path(__file__).parent / "marks"
SIZE = QSize(1920, 1080)
SEEN = 0.9                              # the correlation from which a mark counts as on screen
STEP = 2                                # every second pixel of every second row: as sure, and four times as quick
COARSE = 4                              # and every fourth while a mark that sways is looked for
SM_CXSCREEN, SM_CYSCREEN = 0, 1
SRCCOPY = 0x00CC0020


@dataclass(frozen=True)
class Mark:
    name: str                           # its picture is marks/<name>.webp
    x: int                              # where it is on a screen of 1920 x 1080
    y: int
    sway: int = 0                       # how far from there it can be, in pixels

    def picture(self) -> QImage:
        return QImage(str(MARKS / f"{self.name}.webp")).convertToFormat(QImage.Format.Format_Grayscale8)


# Cut from the screenshots of the series of 21-12-2026 on the Bazzite board
CYBERPUNK_INTRO = Mark("cyberpunk-intro", 1500, 918)           # "Press Space to continue" below the intro video
CYBERPUNK_TITLE = Mark("cyberpunk-title", 810, 855)            # "PRESS Space TO CONTINUE" on the title screen
CYBERPUNK_MENU = Mark("cyberpunk-menu", 180, 410)              # the main menu's list
CYBERPUNK_SETTINGS = Mark("cyberpunk-settings", 840, 925)      # DEFAULTS, on every page of Settings
CYBERPUNK_GRAPHICS = Mark("cyberpunk-graphics", 120, 170)      # B RUN BENCHMARK, on the Graphics page only
CYBERPUNK_QUESTION = Mark("cyberpunk-question", 650, 310)      # the question "Run Benchmark" after B

# Cut from the screenshots of the series of 21-12-2026 on the Bazzite board, 1920 x 1080
SOTTR_THANKS = Mark("sottr-thanks", 845, 850)                  # CONTINUE, on the thanks over the menu of a first start
SOTTR_CREDITS = Mark("sottr-credits", 170, 480, sway=16)       # Credits in the main menu, not chosen
SOTTR_QUIT = Mark("sottr-quit", 170, 540, sway=16)             # Quit Game, not chosen. One of the two always is not
SOTTR_OPTIONS = Mark("sottr-options", 160, 404, sway=16)       # Options in the main menu, chosen
SOTTR_LIST = Mark("sottr-list", 175, 285, sway=16)             # Gameplay, Display and Graphics, in Options
SOTTR_BENCHMARK = Mark("sottr-benchmark", 1035, 983)           # R RUN BENCHMARK, on Display and Graphics
SOTTR_RESULTS = Mark("sottr-results", 1320, 120)               # the title of the results

# Cut from the screenshots of the Windows board of 23-12-2026, 1920 x 1080. They scored 0.99 to 1.00 there on 37 screenshots, and
# at most 0.40 on the other screens.
FC6_WELCOME = Mark("fc6-welcome", 930, 860)                    # Check My Benefits, Maybe Later: over the menu at a start
FC6_MENU = Mark("fc6-menu", 90, 150)                           # New game, Select save game in the main menu
FC6_POPUP = Mark("fc6-popup", 1500, 95)                        # Ubisoft Connect's message that the GPU driver is old
FC6_OVERLAY = Mark("fc6-overlay", 26, 480)                     # Ubisoft Connect's own bar, which Shift and F2 opens
FC6_OPTIONS = Mark("fc6-options", 88, 80)                      # the title of Options
FC6_RUNNING = Mark("fc6-running", 1512, 1018)                  # Toggle UI, Exit Benchmark: in a run only
FC6_RESULTS = Mark("fc6-results", 88, 28)                      # the title of the results
FC6_QUIT = Mark("fc6-quit", 655, 440)                          # the question Quit to desktop


class _Header(ctypes.Structure):          # BITMAPINFOHEADER, and room for its colors
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD), ("colors", wintypes.DWORD * 3)]


def grab() -> QImage | None:
    """The whole main screen as it is shown now; None when Windows gives none."""
    try:
        user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")  # type: ignore[attr-defined]  # Windows only
    except (AttributeError, OSError):
        return None
    handle, number = ctypes.c_void_p, ctypes.c_int
    for function, result, arguments in (
            (user32.GetDC, handle, [handle]), (user32.ReleaseDC, number, [handle, handle]),
            (gdi32.CreateCompatibleDC, handle, [handle]), (gdi32.CreateCompatibleBitmap, handle, [handle, number, number]),
            (gdi32.SelectObject, handle, [handle, handle]), (gdi32.DeleteObject, number, [handle]),
            (gdi32.DeleteDC, number, [handle]),
            (gdi32.BitBlt, number, [handle, *[number] * 4, handle, number, number, wintypes.DWORD]),
            (gdi32.GetDIBits, number, [handle, handle, wintypes.UINT, wintypes.UINT, handle, handle, wintypes.UINT])):
        function.restype, function.argtypes = result, arguments
    wide, high = user32.GetSystemMetrics(SM_CXSCREEN), user32.GetSystemMetrics(SM_CYSCREEN)
    shown = user32.GetDC(None)
    if not shown:
        return None
    memory = gdi32.CreateCompatibleDC(shown)
    bitmap = gdi32.CreateCompatibleBitmap(shown, wide, high)
    try:
        if not memory or not bitmap:
            return None
        before = gdi32.SelectObject(memory, bitmap)
        copied = gdi32.BitBlt(memory, 0, 0, wide, high, shown, 0, 0, SRCCOPY)
        gdi32.SelectObject(memory, before)          # GetDIBits wants the bitmap in no DC
        header = _Header(biSize=40, biWidth=wide, biHeight=-high, biPlanes=1, biBitCount=32)   # its top row first
        data = ctypes.create_string_buffer(wide * high * 4)
        if not copied or gdi32.GetDIBits(shown, bitmap, 0, high, data, ctypes.byref(header), 0) != high:
            return None
        return QImage(data.raw, wide, high, wide * 4, QImage.Format.Format_RGB32).copy()    # with bytes of its own
    finally:
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(None, shown)


def capture() -> QImage | None:
    """The whole screen, as a picture of 1920 x 1080 in shades of gray; None when Windows gives none."""
    image = grab()
    if image is None:
        return None
    if image.size() != SIZE:
        image = image.scaled(SIZE, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    return image.convertToFormat(QImage.Format.Format_Grayscale8)


def _values(image: QImage, step: int) -> list[int]:
    data = image.constBits().asstring(image.sizeInBytes())
    line = image.bytesPerLine()
    return [data[row * line + column] for row in range(0, image.height(), step)
            for column in range(0, image.width(), step)]


def _alike(screen: QImage, x: int, y: int, picture: QImage, step: int) -> float:
    """The correlation of *picture* and the screen's spot at *x*, *y*, on every *step*th pixel."""
    spot = screen.copy(QRect(x, y, picture.width(), picture.height()))
    if spot.size() != picture.size():
        return 0.0
    ours, theirs = _values(spot, step), _values(picture, step)
    mean_ours, mean_theirs = sum(ours) / len(ours), sum(theirs) / len(theirs)
    a = [value - mean_ours for value in ours]
    b = [value - mean_theirs for value in theirs]
    size = math.sqrt(sum(value * value for value in a) * sum(value * value for value in b))
    return sum(x * y for x, y in zip(a, b)) / size if size else 0.0


def score(screen: QImage, mark: Mark, picture: QImage | None = None) -> float:
    """How much the screen's spot looks like the mark, from -1 to 1. A mark that sways is looked for in steps of COARSE
    pixels, and then in single ones around the best."""
    picture = picture or mark.picture()
    x, y = mark.x, mark.y
    for reach, step in ((mark.sway, COARSE), (COARSE - 1, 1)) if mark.sway else ():
        around = range(-reach, reach + 1, step)
        _best, x, y = max((_alike(screen, x + right, y + down, picture, COARSE), x + right, y + down)
                          for right in around for down in around)
    return _alike(screen, x, y, picture, STEP)


def scores(screen: QImage | None, marks) -> dict[Mark, float]:
    """How much each of the marks is on the screen; 0 without a screenshot."""
    return {mark: score(screen, mark) if screen is not None else 0.0 for mark in marks}


def seen(screen: QImage | None, marks) -> list[Mark]:
    """The marks that are on the screen."""
    return [mark for mark, found in scores(screen, marks).items() if found >= SEEN]
