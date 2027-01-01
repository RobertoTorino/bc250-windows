# SPDX-License-Identifier: GPL-3.0-or-later
"""The portal window: one fullscreen view (bigpicture.py; owner, 01-11-2026: Suite Desktop Mode, the window of
tabs, is gone), opened by a short animated intro with its own sound. The header, as an app's header, from the left
edge (owner, 04-12-2026: no icon): the name with its boxes, a line that says what the open category is
for, ☰, minimize (to the system tray; owner, 25-11-2026) and the close symbol at the top right, and under them a row
of big symbols (owner, 05-11-2026: in
place of the pills): Refresh, Sys info (a small window with what the system reports about the board, sysinfo.py),
Install all apps and Install all updates (the counts in their tooltips, the updates waiting on an orange badge), then
the shortcuts (owner, 12-11-2026; shortcuts.py): Files (the file manager), Steam, Discord (in Brave Browser;
owner, 25-11-2026), YouTube (in Brave Browser), Twitch (in Brave Browser;
owner, 25-11-2026), GitHub
(in the browser Windows opens an address with; owner, 18-11-2026), and
Windows' Bluetooth, Network, Volume (sound) and Screen (display) settings, and Screenshot (Windows' Snipping Tool;
owner, 02-12-2026). On the right of the symbols
how many apps are installed (installed / listed), and under it the status, a line each (owner, 12-11-2026): the
CPU's and the GPU's load and temperature, the date and time (status.py: the loads every 2 s, the clock every
second) and, with a place chosen, the weather (weather.py, from Open-Meteo every 30 minutes): its symbol, the
place's name, the temperature and the sky; a click opens its forecast at yr.no in Brave Browser. ☰ opens the Settings page (owner, 04-11-2026, as the Windows Portable Suite's portal;
the ☰ button on the controller too, B back): the Desktop icons (Yes or No; a click switches), Sound, the theme (a
click goes to the next one), the wallpaper, the two kinds of particles, the clock (12 or 24 hours, the seconds, the board's time zone, CET or
UTC), the weather's place, the touchpad's speed and Start at login (autostart.py), each pill with a short line. Then a category strip (the category of the apps' icons, apps.toml) with the notice of updates beside it, and the tiles of
the open category; check is the first tile on Sustainable (owner, 20-10-2026). The portal always opens on the
first category (owner, 20-10-2026). Everything is reached with the keyboard, the mouse or a controller
(gamepad.py).

A tile: a click, Enter or A opens the app (an app with two windows asks which one), or offers to install one that is
not installed. An app that runs already comes to the front, also from behind the portal. Its menu (the
Menu key, M, a right click or the left button of the controller's four, SDL's X) holds every action: Open, Install
(Update, Reinstall), Uninstall and Shortcut to Desktop. Y updates (owner, 04-11-2026, as the Windows Portable Suite's
portal): the portal itself while a newer one is out, else the app's update or reinstall. A right click opens the
menu, not the update (owner, 02-12-2026). Install, update and
uninstall run the app's own installer in PowerShell without a window (owner, 31-12-2026: no terminal), its lines in a
file; the portal watches for the exit file PowerShell writes and then refreshes. When one failed, the message has the
last lines. An app that changes the board (unlocks, governor, ACPI) gets a warning before it is installed or opened.

Updates: an orange dot marks every tile whose installed app differs from the version this portal pins, an orange
circular arrow every installed app the portal has no record of (installed by hand, or under an earlier name of the app: its
version is unknown, so it needs a reinstall). Apps install from the pinned releases only
(sources.py). The orange notice beside the installed count counts them; a click lists each one, and
choosing one goes to its tile. A category's name counts those on it, so none goes unseen on a category that is not
open. At start the portal looks for a newer portal release on GitHub (which is how newer app versions arrive): an
orange banner on the intro and beside the category strip says so, and Y (or a click on the banner) downloads it
and checks it. Then the portal closes, and PowerShell without a window runs the release's install.ps1 and starts the new
portal (restart_line()): Windows does not replace a running program. The portal that starts says when it failed.

Install all updates: every app the notice names (an update or a reinstall), one after the other, as a
single install. The next one starts when the one before has ended. One question first, with the board warning when one of them
changes the board; one message at the end names those that failed. Install all apps (owner, 26-10-2026) installs
the same way every app of the open category that is not installed yet, so a portal installed for the first time
fills a category with one click.

Desktop icons: the portal's own icon is enough to reach every app, so the apps' icons on the Desktop are the user's
choice ("Icons on Desktop", desktop_icons.py). The first start asks when app icons are there; off, the portal
removes them at start and after each install (the installers write one), on, it adds one for every installed app:
a copy of the app's shortcut in the suite's folder of the Start menu.

Wallpaper: none until the user chooses one, the portal's example picture or one of their own, behind the view
(wallpaper.py), under a veil of the theme's window color so the text stays readable. The picker shows the pictures
in the Pictures folder's Wallpapers one at a time (owner, 14-12-2026), and the portal keeps a WebP copy of the one applied.
A slider in the Wallpaper pill's menu sets the veil, the picture's transparency (owner, 20-10-2026): a dark picture
can take a stronger one, so the icons on it stand out. A pill that is not active is half transparent, so the picture shows through it.

Sound (owner, 21-10-2026): the intro plays with its sound, the welcome follows when the intro has ended (owner,
20-11-2026; not after a skip), and the Sound pill turns them off (the choice is kept; without an audio output the
pill is disabled and the portal silent). Every action plays a short sound (owner,
05-11-2026), whatever it comes from: a controller SDL reads, a key (a controller Steam turns into keys too) or a
click on something that acts (_input_sound, the window's filter over the whole application).

Music (owner, 14-11-2026): a track plays quietly, over and over, while the portal is in front (music.py): the
portal's own, or one the user chooses in the Music track pill. The Music pill switches it, apart from the Sound
pill: either can be off while the other is on. It waits while the intro or the Portal Tour plays, while the portal
is minimized and while another window has the focus (_music_wanted).

The touchpad of a DualShock 4 or a DualSense moves the mouse pointer while the portal has the focus (gamepad.py,
through Windows' SendInput in pointer.py), as Steam Input does for the Steam Controller."""

from __future__ import annotations

import logging
import os
import subprocess
import weakref
import time
from html import escape
import tempfile
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePath

from PyQt6.QtCore import QCoreApplication, QEvent, QProcess, QSize, QTimer, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import (
    QActionGroup, QColor, QDesktopServices, QIcon, QImageReader, QKeyEvent, QKeySequence, QPainter, QPalette, QPixmap,
    QShortcut,
)
from PyQt6.QtWidgets import (
    QAbstractButton, QAbstractSpinBox, QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu, QPlainTextEdit, QPushButton, QSlider, QTabBar,
    QSystemTrayIcon, QTextBrowser, QTextEdit, QToolButton, QVBoxLayout, QWidget, QWidgetAction,
)

from bc250_core import SUITE_MANUAL_URL, __version__ as CORE_VERSION, applog, presses, upstream
from bc250_core.platform import allow_foreground, expand, launch_hidden, open_path, private, start_menu
from bc250_core.settings import open_settings
from bc250_core.theme import BLUE, ORANGE, RED, muted, save_theme_name, theme_name
from bc250_core.theme import PORTAL_THEMES as THEMES   # the portal's own design (owner, 05-12-2026)
from bc250_core.updates import ReleaseInfo, UpdateChecker, failure_text, version_tuple
from bc250_core.app import switch_theme
from bc250_core.full import popups
from bc250_core.full.design import POPUP_FONT
from bc250_core.full.popups import MessageBox
from bc250_core.widgets import Pill, current_theme

from . import audio, batteries, desktop_icons, glyphs, keyboard, music, pointer, shortcuts, status, sysinfo, tour
from . import autostart, changelog, wallpaper, weather
from .bigpicture import INTRO_BANNER, UPDATE_BANNER, BigPicture, HeaderPill, Intro, SymbolButton
from .design import PREVIEW_SIZE, SECTION_GAP, STEP_BUTTON, VALUE_PX
from .gamepad import TOUCH_SPEED, Gamepad
from .looks import VEIL
from . import APP_ICONS, APP_ID, APP_NAME, INFO, ROOT, STAGE, STAGE_BADGE, STAGE_NOTE, __version__
from .manifest import CATEGORIES, AppEntry
from .portal_update import PortalUpdate

PROGRESS_MS = 500                       # how often a download's size is shown (a 90 MB release looked like a hang)
# Asked only while a download or an install runs, with what exiting does to it; else the portal closes at once
# (owner, 12-11-2026: no question on exit).
EXIT_QUESTION = "Exit the portal?"
# B counts once the portal has had the focus this long (owner, 12-11-2026: B closes an app): the portal reads the
# controller too, and gets the focus back the moment the app closes, so the press that closed the app would close
# the portal with it.
BACK_GRACE_S = 0.5
# The header's shortcuts (owner, 12-11-2026): what a message calls each one, and what finds its program.
SHORTCUTS = {"files": ("The file manager", shortcuts.files), "steam": ("Steam", shortcuts.steam),
             "discord": ("Discord", shortcuts.discord),
             "youtube": ("YouTube", shortcuts.youtube), "twitch": ("Twitch", shortcuts.twitch),
             "github": ("GitHub", shortcuts.github),
             "bluetooth": ("The Bluetooth settings", shortcuts.bluetooth_settings),
             "network": ("The network settings", shortcuts.network_settings),
             "sound": ("The sound settings", shortcuts.sound_settings),
             "display": ("The display settings", shortcuts.display_settings),
             "screenshot": ("The screenshot app", shortcuts.screenshot)}
# A key for each controller action that has none of its own, so a pad Steam turns into keys (its desktop layout) can
# do all of them: map the buttons to these keys in Steam (owner, 05-11-2026).
ACTION_KEYS = {Qt.Key.Key_U: "update", Qt.Key.Key_S: "settings", Qt.Key.Key_K: "keyboard", Qt.Key.Key_M: "menu"}
# The keys that act, with the short sound as the controller's buttons (owner, 05-11-2026: every input, not only a
# controller SDL reads): the moves, Enter and Space, Escape, Tab, the category keys and the Menu key. ACTION_KEYS
# and Escape are shortcuts, which sound in their own slot (a shortcut's key press never reaches a widget).
SOUND_KEYS = {Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Return,
              Qt.Key.Key_Enter, Qt.Key.Key_Space, Qt.Key.Key_Escape, Qt.Key.Key_Tab, Qt.Key.Key_Backtab,
              Qt.Key.Key_PageUp, Qt.Key.Key_PageDown, Qt.Key.Key_Q, Qt.Key.Key_E, Qt.Key.Key_Menu}
TYPING_KEYS = {Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape, Qt.Key.Key_Tab, Qt.Key.Key_Backtab}
TEXT_INPUTS = (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox)     # where only TYPING_KEYS sound
from .sources import (Records, SourceError, Sources, fetch_portal, installed_from, is_installed)

POLL_MS = 1000
STATUS_MS = 2000                # the status on the right of the symbols: load and temperatures this often,
CLOCK_MS = 1000                 # the date and time this often (the seconds may show)
WAIT_UPDATE = "A download or an installer is still running. Press Y again when it has finished."
VEIL_MAX = 90                   # the slider's end: the picture still shows; "No wallpaper" takes it away
VEIL_STEP = 5
VEIL_KEY = "portal/wallpaper_transparency"
WALLPAPER_PREVIEW = QSize(*PREVIEW_SIZE)     # the Wallpaper picker's preview
DESKTOP_ICONS_KEY = "portal/desktop_icons"
# The shortcuts the user put on the Desktop with a tile's menu (owner, 02-12-2026), "<app key>|<file name>" each: the
# "Icons on Desktop" pill switched off leaves them, and the app's removal takes them along.
DESKTOP_SHORTCUTS_KEY = "portal/desktop_shortcuts"
SOUND_KEY = "portal/sound"
MUSIC_KEY = "portal/music"
PARTICLES_KEY = "portal/particles"         # the Particles pill (owner, 14-12-2026)
CLOCK_KEYS = ("portal/clock_hours", "portal/clock_seconds", "portal/clock_zone")
PLACE_KEY = "portal/weather_place"
TOUCH_KEY = "portal/touchpad_speed"
PARTICLES_TIP = ("Small orange particles that fall behind the main view. They move only while the portal is in "
                 "front. Click to switch.")
DRIFT_KEY = "portal/particles_2"            # the Particles II pill (owner, 16-12-2026)
DRIFT_TIP = ("Orange particles in different sizes that drift behind the main view. They follow a DualSense or a "
             "DualShock 4 as you move it, while the portal is in front. It turns Particles off. Click to switch.")
PARTICLES_OFF = "Only in the Gunmetal theme, without a wallpaper."
WEBSITE_URL = "https://robertotorino.github.io/bc250-windows-suite/"    # the suite's website (owner, 01-12-2026)
TOUCH_SPEEDS = (50, 75, 100, 125, 150)    # % of gamepad.TOUCH_SPEED: the Touchpad pill's steps, a click the next
SYSINFO_OPACITY = 85            # % of the window color behind the Sys info text: what lies behind shows through
LAUNCH_ICON_FILES: dict[tuple[str, str], str] = {}  # (key, label): an icon of one way to open an app; else the app's
# What each category holds (docs/apps/categories.md says the same): the tooltip of its tab.
CATEGORY_HINTS = {
    "sustainable": "The board itself: test it, tune it, unlock it, cool it, and keep it running well for a long time.",
    "graphics": "Graphics features for games on the board's GPU.",
    "system": "Handy tools for the board, such as the BIOS settings and small quickfixes.",
    "management": "Manage what goes with the board. They include the Turing Smart Screen, the PS5 HD Camera as a "
                  "webcam and the DualSense's firmware. Others cover file transfer and passwords.",
    "gaming": "Apps for playing games. They include the emulators, Remote Play with your console and PlayStation "
              "trivia.",
    "development": "Nexus Dashboard for Windows, the tools for working on the suite. It runs from a checkout of the "
                   "repository.",
}
# The Development tab's tile starts Nexus Dashboard by the Start-menu entry its dev\dash\install.ps1 writes
# (owner, 05-12-2026)
DASHBOARD_NAME = "Nexus Dashboard for Windows"
DASHBOARD_FOUND = "Open Nexus Dashboard for Windows."
DASHBOARD_MISSING = ("Nexus Dashboard for Windows is not installed. Run dev\\dash\\install.ps1 in a checkout of "
                     "the suite.")

BOARD_WARNING = (
    "It changes clocks, voltages, unlocked units or firmware tables.\n\n"
    "A wrong setting can make the board unstable or stop it from booting until the change is undone.\n\n"
    "Read the app's manual first and know how to undo the change. Keep a way to reach the board without its "
    "desktop.")
BATCH_LINES = 6                                     # apps a question lists one under the other
YES_NO = MessageBox.Button.Yes | MessageBox.Button.No
YES_CANCEL = MessageBox.Button.Yes | MessageBox.Button.Cancel


@dataclass
class Pending:
    entry: AppEntry
    action: str                 # "install" | "uninstall"
    exit_file: Path
    tag: str
    log: Path                   # what the installer prints
    process: subprocess.Popen | None = None


def ps_quote(text: str | PurePath) -> str:
    return "'" + str(text).replace("'", "''") + "'"


def ps_line(folder: PurePath, commands: tuple[str, ...]) -> str:
    """Into the extracted app and its commands in order, stopping at the first that fails (a command's own exit
    status is not an error to PowerShell, so each is checked)."""
    steps = [f"Set-Location -LiteralPath {ps_quote(folder)}"]
    for command in commands:
        steps += [command, 'if ($LASTEXITCODE -ne 0) { throw "ended with exit status $LASTEXITCODE" }']
    return "; ".join(steps)


def restart_line(folder: PurePath, exe: str, failed: PurePath) -> str:
    """The portal's own update, run without a window after this portal has ended, because Windows does not
    replace a running program: the release's install.ps1, then the new portal (Windows Portable's portal does the
    same). PowerShell starts in the portal's working directory, its program folder, which a process's working
    directory keeps from being replaced: Set-Location alone does not move the process, so
    [Environment]::CurrentDirectory moves it to the release folder too. *exe* is "" from a checkout: nothing to start.
    An update that fails leaves the file *failed*, and the portal starts all the same and says so; when it is not
    there to start, Windows shows the message."""
    steps = [f"Wait-Process -Id {os.getpid()} -ErrorAction SilentlyContinue",
             f"Set-Location -LiteralPath {ps_quote(folder)}",
             f"[Environment]::CurrentDirectory = {ps_quote(folder)}",
             "powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1",
             'if ($LASTEXITCODE -ne 0) { throw "install.ps1 ended with exit status $LASTEXITCODE" }']
    start = (f"if (Test-Path -LiteralPath {ps_quote(exe)}) {{ Start-Process -FilePath {ps_quote(exe)} }} else " if exe else
             "if (-not $done) ")
    told = ps_quote(f"The portal's update failed. Run install.ps1 in {private(folder)} to try again.")
    return (f"$done = $false; try {{ {'; '.join(steps)}; $done = $true }} catch {{ Write-Host $_; "
            f"Set-Content -LiteralPath {ps_quote(failed)} -Value failed -Encoding Ascii; $global:LASTEXITCODE = 1 }}; "
            f"{start}{{ [void](New-Object -ComObject WScript.Shell).Popup({told}, 0, {ps_quote(APP_NAME)}, 48) }}")


def last_lines(log: Path, count: int = 8) -> str:
    """The end of what an installer printed, for the message that it failed: without the empty lines and the user's
    folders. "" when it printed nothing."""
    try:
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return private("\n".join([line.rstrip() for line in text.splitlines() if line.strip()][-count:]))


def screens_in_use(window: QWidget | None = None) -> dict[str, sysinfo.Mode]:
    """The screens the desktop shows now, by output name, as Qt reports them: the resolution in pixels (its size
    times the scale), the refresh rate and the scale. The screen *window* is on takes the window's scale: a screen
    reports a fractional scale rounded up (175 % as 200 %), a shown window the real one."""
    found = {}
    handle = window.windowHandle() if window is not None else None
    for screen in QApplication.screens():
        scale, size = screen.devicePixelRatio(), screen.geometry().size()
        if handle is not None and handle.screen() is screen:
            scale = handle.devicePixelRatio()
        found[screen.name()] = (round(size.width() * scale), round(size.height() * scale), screen.refreshRate(), scale)
    return found


def on_off(value: bool) -> str:
    """A switch as the log writes it."""
    return "on" if value else "off"


def short_name(name: str) -> str:
    """The name on a tile: the suite's prefix is understood in the portal ("Win Board Test": "Board Test")."""
    for prefix in ("Win ",):
        if name.startswith(prefix):
            return name[len(prefix):]
    return name


class AppState:
    """What the portal knows of one app, as its tile shows it: its short name, whether it is installed, its state
    (Not installed, Installed, Update, Reinstall needed, App not available, or what runs on it), its mark on the icon,
    what its menu offers, and the text on hover."""

    def __init__(self, entry: AppEntry):
        self.entry = entry
        self.title = entry.short or short_name(entry.name)
        self.installed = False
        self.status = ""
        self.detail = ""
        self.busy = ""                      # "Downloading…", "Installing…", ...: what runs on it
        self.runs = ""                      # the same as its symbol: "updating", "installing" or "removing"
        self.update = False
        self.reinstall = False
        self.opens = False                  # installed, idle, a program: a click opens it
        self.action = "Install"             # the menu's install entry: Install, Update or Reinstall
        self.action_tip = ""
        self.tooltip = ""
        self.outside = ""                   # a newer program outside the suite the app can install: on its tile
        file = APP_ICONS / f"{entry.key}.webp"
        self.icon = QIcon(str(file)) if file.is_file() else QIcon()      # the small icon, for the menu's Open
        self.has_icon = not self.icon.isNull()

    def launch_icon(self, label: str) -> QIcon:
        """The icon of one way to open the app when LAUNCH_ICON_FILES names one, else the app's."""
        own = APP_ICONS / f"{LAUNCH_ICON_FILES.get((self.entry.key, label), '')}.webp"
        return QIcon(str(own)) if (self.entry.key, label) in LAUNCH_ICON_FILES and own.is_file() else self.icon

    def show_state(self, installed: bool, installed_tag: str, busy: str = "", removing: bool = False) -> str:
        """Take the app's state; "update" when an update is available, "reinstall" when a reinstall is needed, else
        "". *removing*: what runs uninstalls the app."""
        entry = self.entry
        # An update needs a known, different version. An app installed some other way (by hand, or under an earlier
        # name of the app) has none recorded: its version is unknown, so it needs a reinstall.
        differs, unknown = bool(installed_tag) and installed_tag != entry.tag, not installed_tag
        update = installed and differs and not entry.withdrawn
        reinstall = installed and unknown and not entry.withdrawn
        self.update, self.reinstall = update, reinstall
        if busy:
            self.status, detail = busy, busy
        elif entry.withdrawn:
            self.status = "App not available"
            detail = (f"App not available. Its release was withdrawn ({entry.withdrawn}). "
                      + ("The portal removes it from the board." if installed else "It cannot be installed."))
        elif not installed:
            self.status, detail = "Not installed", "Not installed. Press it to install it, or choose Install in its menu."
        elif update:
            self.status = "Update"
            detail = f"Update available. Installed {installed_from(installed_tag)}. This portal pins {entry.tag}."
        elif reinstall:
            self.status = "Reinstall needed"
            detail = ("Reinstall needed. This portal did not install it, so its version is unknown. It was "
                      "installed by hand, or under an earlier name of the app. Reinstall it from its menu.")
        else:
            self.status = "Installed"
            detail = f"Installed {installed_from(installed_tag)}."
        self.detail = detail
        self.busy = busy
        # By the record, not by *installed*: an installer writes the launcher while it still runs
        self.runs = "" if not busy else "removing" if removing else "updating" if installed_tag else "installing"
        self.installed = installed
        self.opens = installed and not busy and bool(entry.launch) and not entry.withdrawn
        how = ("Press it to open it." if len(entry.launch) == 1 else
               "Press it to open: " + ", ".join(label for label, _ in entry.launch) + "." if entry.launch else
               "It is not a program, so there is nothing to open.")
        source = entry.tag
        # An app that changes the board says on hover what it touches and how that is undone (apps.toml's
        # board_change), in orange as the triangle on its tile. One that only asks Windows for an administrator says that, as its shield does.
        board = (f"<p style='color:{ORANGE};'><b>Changes the board.</b> {escape(entry.board_change)}</p>"
                 if entry.changes_board and entry.board_change else
                 f"<p style='color:{ORANGE};'><b>Asks for an administrator.</b></p>" if entry.administrator else "")
        self.tooltip = (f"<p><b>{escape(entry.name)}</b></p><p>{escape(entry.summary)}</p>" + board
                        + f"<p style='color:gray;'>{escape(detail)}<br>{escape(source)}"
                        + (f"<br>{escape(how)}" if installed else "") + "</p>")
        self.action = "Update" if update else "Reinstall" if (reinstall or installed) else "Install"
        self.action_tip = (f"{self.action} {entry.release_name}" + (f" v{entry.version}" if entry.tag else "")
                           if not entry.withdrawn else f"App not available: {entry.withdrawn}")
        return "update" if update else "reinstall" if reinstall else ""

    def mark(self) -> str:
        """The mark at the lower right of the tile's icon: what runs, an update, a reinstall, or an update outside the
        suite, which has the update's dot."""
        if self.runs or self.entry.withdrawn:
            return self.runs
        return "update" if self.update else "reinstall" if self.reinstall else "update" if self.outside else ""

    def tip(self) -> str:
        """The text on hover, with the update outside the suite."""
        return self.tooltip + (f"<p style='color:{ORANGE};'>{escape(self.outside)}</p>" if self.outside else "")


class TogglePill(HeaderPill):
    """A pill that is on or off, Yes or No: a click switches it (as a check box, with its isChecked, setChecked and
    toggled)."""

    toggled = pyqtSignal(bool)

    def __init__(self, caption: str, tooltip: str = "", checked: bool = False):
        self.checked = checked
        super().__init__("Yes" if checked else "No", caption, tooltip)
        self.clicked.connect(lambda: self.setChecked(not self.checked))

    def isChecked(self) -> bool:  # noqa: N802 (as QCheckBox)
        return self.checked

    def setChecked(self, checked: bool) -> None:  # noqa: N802 (as QCheckBox)
        if checked == self.checked:
            return
        self.checked = checked
        self.set_value("Yes" if checked else "No", self.toolTip())
        self.toggled.emit(checked)


class SysInfoDialog(QDialog):
    """What the system reports about the board (sysinfo.py): a section per part in two columns of about the same
    length, the names muted, the values selectable; Copy puts it all on the clipboard as plain text. Its background
    is the window color at SYSINFO_OPACITY (owner, 20-10-2026); the text stays opaque, so it reads as well."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME}: Sys info")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.sections: list[sysinfo.Section] = []
        layout = QVBoxLayout(self)
        self.grids = (QGridLayout(), QGridLayout())     # each column its own, so their rows need not line up
        columns = QHBoxLayout()
        columns.setSpacing(32)
        for grid in self.grids:
            grid.setHorizontalSpacing(16)
            grid.setVerticalSpacing(2)
            grid.setAlignment(Qt.AlignmentFlag.AlignTop)
            columns.addLayout(grid)
        layout.addLayout(columns)
        layout.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.copy_button = buttons.addButton("Copy", QDialogButtonBox.ButtonRole.ActionRole)
        self.copy_button.setToolTip("Copy everything as text, for an issue or a forum post.")
        self.copy_button.clicked.connect(self.copy)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)

    def fill(self, sections: list[sysinfo.Section]) -> None:
        self.sections = sections
        for grid in self.grids:
            while grid.count():
                item = grid.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
        half = sum(len(rows) + 1 for _, rows in sections) / 2
        grid, row = self.grids[0], 0
        for title, rows in sections:
            if grid is self.grids[0] and row and row + (len(rows) + 1) / 2 > half:     # the rest on the right
                grid, row = self.grids[1], 0
            heading = QLabel(title)
            heading.setStyleSheet("font-weight:700;" + (f" margin-top:{SECTION_GAP}px;" if row else ""))
            grid.addWidget(heading, row, 0, 1, 2)
            row += 1
            for key, value in rows:
                name = QLabel(key)
                name.setStyleSheet(f"color:{muted(current_theme())};")
                text = QLabel(value)
                text.setWordWrap(True)
                text.setFixedWidth(VALUE_PX)            # a long name wraps, at a height the layout knows
                text.setMinimumHeight(text.heightForWidth(VALUE_PX))
                text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                grid.addWidget(name, row, 0, Qt.AlignmentFlag.AlignTop)
                grid.addWidget(text, row, 1, Qt.AlignmentFlag.AlignTop)
                row += 1
        self.adjustSize()

    def copy(self) -> None:
        QApplication.clipboard().setText(sysinfo.as_text(self.sections))

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)    # replace, not blend
        colour = QColor(self.palette().color(QPalette.ColorRole.Window))
        colour.setAlphaF(SYSINFO_OPACITY / 100)
        painter.fillRect(self.rect(), colour)
        painter.end()


class PlaceDialog(QDialog):
    """The weather's place: a name searched for at Open-Meteo (off the GUI thread), the places it finds in a list,
    and Use this place. With a controller: Tab between the field, Search, the list and the buttons, R3 for the
    keyboard."""

    def __init__(self, fetch: weather.Fetch, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME}: Weather")
        self.fetch = fetch
        self.places: list[weather.Place] = []
        self.chosen: weather.Place | None = None
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.name = QLineEdit()
        self.name.setPlaceholderText("City or town")
        self.name.returnPressed.connect(self.search)
        self.search_button = QPushButton("Search")
        self.search_button.setAutoDefault(False)
        self.search_button.clicked.connect(self.search)
        row.addWidget(self.name, 1)
        row.addWidget(self.search_button)
        layout.addLayout(row)
        self.results = QComboBox()
        self.results.setEnabled(False)
        layout.addWidget(self.results)
        self.note = QLabel("The name you search for goes to Open-Meteo. After that, the place's coordinates go there "
                           "every 30 minutes while the portal shows. The portal sends nothing else about you.")
        self.note.setWordWrap(True)
        self.note.setStyleSheet(f"color:{muted(current_theme())};")
        layout.addWidget(self.note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.use_button = buttons.addButton("Use this place", QDialogButtonBox.ButtonRole.AcceptRole)
        self.use_button.setEnabled(False)
        buttons.accepted.connect(self.use)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.job = UpdateChecker(self)
        self.job.finished.connect(self._found)
        self.job.failed.connect(self._search_failed)
        self.setMinimumWidth(520)

    def search(self) -> None:
        name = self.name.text().strip()
        fetch = self.fetch

        def find() -> list[weather.Place] | weather.WeatherError:
            try:
                return weather.search(name, fetch)
            except weather.WeatherError as exc:
                return exc
        if name and self.job.start(find):
            self.search_button.setEnabled(False)
            self.note.setText(f"Looking for {name}…")

    def _search_failed(self, error: BaseException) -> None:
        """The search raised (it is in the portal's log): said as Open-Meteo's own errors are."""
        self._found(weather.WeatherError(failure_text(error)))

    def _found(self, result: object) -> None:
        self.search_button.setEnabled(True)
        if isinstance(result, weather.WeatherError):
            self.note.setText(str(result))
            return
        self.places = list(result or [])
        self.results.clear()
        self.results.addItems([place.label for place in self.places])
        self.results.setEnabled(bool(self.places))
        self.use_button.setEnabled(bool(self.places))
        self.note.setText(f"{len(self.places)} found. Choose one, then press Use this place." if self.places else
                          "Nothing found by that name.")
        if self.places:
            self.results.setFocus()

    def use(self) -> None:
        if 0 <= self.results.currentIndex() < len(self.places):
            self.chosen = self.places[self.results.currentIndex()]
            self.accept()

    def done(self, result: int) -> None:  # Qt override: the search stops with the dialog
        self.job.stop(2000)
        super().done(result)


class ChangelogDialog(QDialog):
    """The changelog (owner, 29-11-2026): the Added, Fixed and Breaking entries of the portal and of each installed
    app, the portal first, then the apps with the newest change first."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME}: Changelog")
        layout = QVBoxLayout(self)
        self.view = QTextBrowser()
        layout.addWidget(self.view, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)
        self.resize(820, 680)

    def fill(self, sections: list[tuple[str, list[changelog.Entry]]]) -> None:
        """A heading per part, *sections* in their order, each with its entries."""
        grey = muted(current_theme())
        parts = []
        for title, entries in sections:
            parts.append(f"<h2>{escape(title)}</h2>")
            for entry in entries:
                kind, _, rest = entry.text.partition(" ")
                body = "<br><br>".join(escape(part) for part in rest.split("\n\n"))
                parts.append(f"<p><span style='color:{grey};'>{escape(entry.stamp)}</span><br>"
                             f"<b>{escape(kind)}</b> {body}</p>")
        self.view.setHtml("".join(parts))


class WallpaperDialog(QDialog):
    """The Wallpaper picker (owner, 14-12-2026): the pictures in the Wallpapers folder one at a time, a preview of
    WALLPAPER_PREVIEW with its name, ◀ ▶ (Left and Right, on the controller too) for the one before or after, and a
    click on the preview (A) to apply it after Apply this wallpaper? A picture that breaks the rules says why and
    cannot be applied, the current one says so. Open folder shows the folder in Explorer."""

    applied = pyqtSignal(Path)
    open_folder = pyqtSignal()

    def __init__(self, folder: Path, current: Path | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME}: Wallpapers")
        self.folder, self.current = folder, current
        self.pictures: list[Path] = []
        self.index = 0
        layout = QVBoxLayout(self)
        self.preview = QToolButton()
        self.preview.setIconSize(WALLPAPER_PREVIEW)
        self.preview.setFixedSize(WALLPAPER_PREVIEW + QSize(8, 8))
        self.preview.setToolTip("Click to apply this wallpaper.")
        self.preview.clicked.connect(self.ask)
        layout.addWidget(self.preview, 0, Qt.AlignmentFlag.AlignHCenter)
        row = QHBoxLayout()
        self.back_button = QPushButton("◀")
        self.back_button.setToolTip("The picture before. Left does the same.")
        self.next_button = QPushButton("▶")
        self.next_button.setToolTip("The next picture. Right does the same.")
        for button, step in ((self.back_button, -1), (self.next_button, 1)):
            button.setFixedWidth(STEP_BUTTON)
            button.setAutoDefault(False)
            button.clicked.connect(lambda _=False, s=step: self.step(s))
        self.name = QLabel()
        self.name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name.setStyleSheet("font-weight:700;")
        row.addWidget(self.back_button)
        row.addWidget(self.name, 1)
        row.addWidget(self.next_button)
        layout.addLayout(row)
        self.hint = QLabel()
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet(f"color:{muted(current_theme())};")
        layout.addWidget(self.hint)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.folder_button = buttons.addButton("Open folder", QDialogButtonBox.ButtonRole.ActionRole)
        self.folder_button.setToolTip(f"Open {private(str(folder))} in Explorer, to add your own pictures.")
        self.folder_button.setAutoDefault(False)
        self.folder_button.clicked.connect(self.open_folder)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        for key, step in ((Qt.Key.Key_Left, -1), (Qt.Key.Key_Right, 1)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(lambda s=step: self.step(s))
        self.fill()

    def fill(self) -> None:
        """The folder read again, on the current wallpaper when it is there, else on the first picture."""
        self.pictures = wallpaper.pictures(self.folder)
        self.index = self.pictures.index(self.current) if self.current in self.pictures else 0
        self.show_picture()
        self.preview.setFocus()

    def step(self, step: int) -> None:
        """The picture *step* places on, round the end."""
        if self.pictures:
            self.index = (self.index + step) % len(self.pictures)
            self.show_picture()

    def arrow(self, direction: str) -> None:
        """Left or right on the controller: the picture before or after (other dialogs move the focus)."""
        self.step(-1 if direction == "left" else 1)

    def show_picture(self) -> None:
        many = len(self.pictures) > 1
        self.back_button.setEnabled(many)
        self.next_button.setEnabled(many)
        if not self.pictures:
            self.preview.setIcon(QIcon())
            self.preview.setEnabled(False)
            self.name.setText("No pictures")
            self.hint.setText(f"Put PNG, JPEG or WebP pictures in {private(str(self.folder))}.")
            return
        path = self.pictures[self.index]
        reader = QImageReader(str(path))
        reader.setScaledSize(reader.size().scaled(WALLPAPER_PREVIEW, Qt.AspectRatioMode.KeepAspectRatio))
        reason = wallpaper.problem(path)
        self.preview.setIcon(QIcon() if reason else QIcon(QPixmap.fromImage(reader.read())))
        self.name.setText(f"{path.name}   {self.index + 1} of {len(self.pictures)}")
        self.preview.setEnabled(not reason and path != self.current)
        self.hint.setText(reason or ("This is the wallpaper now." if path == self.current else
                                     "Click the picture or press A to apply it. ◀ ▶ or left and right show another."))

    def ask(self) -> None:
        """Apply this wallpaper? for the picture shown; Yes applies it."""
        if not self.pictures:
            return
        path = self.pictures[self.index]
        answer = MessageBox.question(self, "Apply this wallpaper?", f"{path.name} goes behind the portal.\n"
                                     "The portal keeps its own copy of it.", YES_NO, MessageBox.Button.Yes,
                                     yes="Apply", no="Cancel")
        if answer == MessageBox.Button.Yes:
            self.applied.emit(path)


PORTAL_TOUR_URL = SUITE_MANUAL_URL + "portal-tour/"     # the wiki's Portal Tour page
PORTAL_TOUR_VIDEO_URL = SUITE_MANUAL_URL + "videos/portal-tour.mp4"     # its video, which the portal plays itself


class MainWindow(QMainWindow):
    def __init__(self, entries: list[AppEntry], sources: Sources, records: Records,
                 portal_check: Callable[[], ReleaseInfo] | None = None, local_build: Path | None = None,
                 desktop: Path | None = None, menu: Path | None = None, parent: QWidget | None = None,
                 exe: str = "", launch: Callable[[list[str]], bool] | None = None,
                 sounds: audio.Sounds | None = None, gamepad: Gamepad | None = None, build: str | None = None,
                 weather_fetch: weather.Fetch | None = None,
                 open_target: Callable[[str], bool] | None = None,
                 mouse: pointer.VirtualMouse | None = None, music_player: music.Player | None = None):
        """*portal_check* returns the newest portal release (run once, off the GUI thread); None: no check. *build*
        is the sha256 of the zip this portal was installed from (portal_update.running_build), "" when not
        known, None from a checkout: a release built again under this portal's own version is offered when it
        differs.
        *local_build* is the checkout this portal is started from: a banner says so.
        *desktop* and *menu* are the Desktop folder and the app menu entries' folder (default: the user's).
        *exe* is the installed portal's program, which its own update starts again; "" from a checkout. *launch* starts a program detached (default QProcess.startDetached; tests pass a fake). *sounds* and
        *gamepad* are the portal's sound player and controller reader, *weather_fetch* asks Open-Meteo and *mouse* is
        the touchpad's pointer (tests pass fakes)."""
        super().__init__(parent)
        self.entries = entries
        self.desktop = desktop or desktop_icons.desktop_dir()
        self.menu = menu or desktop_icons.menu_dir()
        self.sources = sources
        self.records = records
        self.build = build
        self.pending: Pending | None = None
        self.exit_confirmed = False                     # the exit was decided already: close without asking
        self.progress_timer = QTimer(self)              # while a release downloads: its size on the tile
        self.progress_timer.setInterval(PROGRESS_MS)
        self.progress_timer.timeout.connect(self.refresh)
        self.worker = UpdateChecker(self)               # generic: runs one job off the GUI thread
        self.worker.finished.connect(self._prepared)
        self.worker.failed.connect(self._prepare_failed)
        self._job: tuple[AppEntry, str] | None = None
        self._withdrawal_tried: set[str] = set()        # withdrawn apps the portal tried to remove this time
        self.portal_update: PortalUpdate | None = None  # a newer portal release, or a new build of this version
        self.portal_stage = ""                          # its own update: "download" or "" (none runs)
        self.portal_fetcher = UpdateChecker(self)       # downloads and checks it off the GUI thread
        self.portal_fetcher.finished.connect(self._portal_fetched)
        self.portal_fetcher.failed.connect(self._portal_fetch_failed)
        self.batch: list[AppEntry] | None = None        # Install all updates: the apps still to go; None: no batch
        self.batch_what = "updates"                     # the batch's word: "updates" or "apps" (Install all apps)
        self.batch_button: SymbolButton | None = None   # the symbol that shows the batch's progress
        self.batch_size = 0
        self.batch_failed: list[str] = []
        self.settings = open_settings(INFO, self)
        self.sounds = sounds or audio.Sounds()
        self.sounds.enabled = self.settings.value(SOUND_KEY, True, type=bool)
        self.music = music_player or music.Player()     # the background music, with a switch of its own
        self.music_on = self.settings.value(MUSIC_KEY, True, type=bool)
        self.music.set_track(music.track())
        self.tour: tour.TourPlayer | None = None
        self.gamepad = gamepad or Gamepad(self)
        # R3. The window is held weakly: the keyboard is the window's, and a cycle would keep a closed window alive
        said = weakref.WeakMethod(self._keyboard_problem)
        self.keyboard = keyboard.OnScreenKeyboard(problem=lambda text: said() and said()(text))
        self.gamepad.action.connect(self._gamepad_action)
        self.active_since = 0.0                         # when the portal last got the focus (BACK_GRACE_S)
        QApplication.instance().applicationStateChanged.connect(self._focus_changed)
        self.mouse = mouse or pointer.VirtualMouse()
        self.gamepad.pointer_moved.connect(self._pointer_moved)
        self.gamepad.pointer_pressed.connect(self._pointer_pressed)
        self.started: dict[str, subprocess.Popen] = {}  # each launch command: the process the portal started for it
        self.weather_fetch = weather_fetch or weather.http_fetch(INFO.user_agent)
        self.place = weather.Place.from_json(self.settings.value(PLACE_KEY, "", type=str))
        self.weather: weather.Weather | None = None
        self.weather_error = ""
        self.weather_at = ""                            # when the weather shown came: "14:32"
        self.weather_skipped = False                    # a time to ask came while the portal was minimized
        self.intro: Intro | None = None
        self.started_up = False                         # start_up() ran and the window is not closing
        self.exe = exe
        self.launch = launch or (lambda argv: QProcess.startDetached(argv[0], argv[1:])[0])
        self.open_target = open_target or open_path     # a folder, an address or a page of Settings (a shortcut's)
        self.setWindowTitle(INFO.display_name)
        self.resize(1600, 900)                          # the portal runs fullscreen; this when it is not

        # A tile each: an app's, or one per quickfix of an app made of quickfixes (AppEntry.tiles); its state by its key.
        self.tile_entries = [tile for entry in entries for tile in entry.tiles()]
        self.by_key = {entry.key: entry for entry in entries}
        self.states: dict[str, AppState] = {tile.tile: AppState(tile) for tile in self.tile_entries}
        self.big = BigPicture(self.tile_entries, CATEGORIES, CATEGORY_HINTS)
        self.big.set_veil(self.transparency())
        self.big.open_requested.connect(self._open_tile)
        self.big.menu_requested.connect(self._tile_menu)
        self.big.update_banner.clicked.connect(self.portal_update_action)
        self.big.wiki_requested.connect(self.open_wiki)
        self.big.website_requested.connect(self.open_website)
        self.big.changelog_requested.connect(self.show_changelog)
        self.changelog_window: ChangelogDialog | None = None
        self.big.tour_requested.connect(self.open_tour)
        self.big.weather_requested.connect(self.open_weather)
        self.big.dashboard_requested.connect(self.open_dashboard)
        self.big.bar.currentChanged.connect(self._category_changed)
        self.big.notice.clicked.connect(self._notice_menu)
        self.big.installEventFilter(self)               # the intro follows its size
        self.setCentralWidget(self.big)
        # Escape closes the portal (owner, 01-11-2026), as B does; a menu or a question takes it first, and during
        # the intro it skips the intro.
        self.escape_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self, self._escape_key)
        self.action_shortcuts = {QShortcut(QKeySequence(key), self, self._action_key): action
                                 for key, action in ACTION_KEYS.items()}      # a bound method: no lambda keeps self
        if local_build is not None:
            self.big.set_banner(f"Local build. This portal comes from the checkout {local_build}, "
                                "not from a published release.")
        source = "Apps are installed from the releases pinned by this portal version and verified using checksums."
        self.source_text = source
        released = changelog.release_stamp(changelog.read(ROOT / "CHANGELOG"), __version__)
        self.big.set_about(f"<p><b>{APP_NAME} {__version__}</b>" + (f" · {released}" if released else "")
                           + f" · core {CORE_VERSION}"
                           + (f"</p><p><b>{escape(STAGE_BADGE)}</b><br>{escape(STAGE_NOTE)}" if STAGE else "")
                           + f"</p><p>{escape(source)}</p>")

        self.refresh_button = SymbolButton(glyphs.refresh, "Refresh: look again at which apps are installed.")
        self.refresh_button.clicked.connect(self._on_refresh)
        self.sysinfo_button = SymbolButton(glyphs.chip, "Sys info: the board, BIOS, CPU, GPU, memory, drives and OS, "
                                           "as the system reports them.")
        self.sysinfo_button.clicked.connect(self.show_sysinfo)
        self.sysinfo_window: SysInfoDialog | None = None
        # The counts in the tooltips (owner, 01-11-2026). Orange with something to install, gray with nothing (owner,
        # 01-01-2027): a symbol that is off is muted whatever its color.
        self.apps_button = SymbolButton(glyphs.install_apps, "", ORANGE)
        self.apps_button.clicked.connect(self.install_missing)
        self.updates_button = SymbolButton(glyphs.install_updates, "", ORANGE)
        self.updates_button.clicked.connect(self.install_all)
        self.settings_button = SymbolButton(glyphs.menu, "Settings: Desktop icons, sound, music, theme, wallpaper, particles, "
                                            "clock, weather, touchpad and start at login. The ☰ button on the controller "
                                            "opens them too.")
        self.settings_button.clicked.connect(self.toggle_settings)
        self.close_button = SymbolButton(glyphs.close, "Exit: close the portal. B on the controller and Escape close "
                                         "it too.")
        self.close_button.clicked.connect(self.exit_portal)
        # Left of the close symbol (owner, 25-11-2026): the portal hides in the system tray, its icon there brings it
        # back. The tray icon shows only while the portal is hidden.
        self.minimize_button = SymbolButton(glyphs.minimize, "Minimize: hide the portal in the system tray. Click "
                                            "its icon there to bring it back.")
        self.minimize_button.clicked.connect(self.hide_to_tray)
        self.tray: QSystemTrayIcon | None = None       # made on the first minimize
        self.tray_fullscreen = True                     # how the window comes back from the tray
        # The shortcuts (owner, 12-11-2026): programs outside the suite, started from the header (shortcuts.py).
        self.files_button = SymbolButton(glyphs.folder, "Files: open Explorer on your home folder.")
        self.steam_button = SymbolButton(glyphs.steam, "Steam: open Steam.")
        self.discord_button = SymbolButton(glyphs.discord, "Discord: open Discord in a maximized window of Brave "
                                           "Browser, which must be installed.")
        self.youtube_button = SymbolButton(glyphs.youtube, "YouTube: open YouTube in a maximized window of Brave "
                                           "Browser, which must be installed.")
        self.twitch_button = SymbolButton(glyphs.twitch, "Twitch: open Twitch in a maximized window of Brave "
                                          "Browser, which must be installed.")
        self.github_button = SymbolButton(glyphs.github, "GitHub: open github.com in your browser.")
        self.bluetooth_button = SymbolButton(glyphs.bluetooth, "Bluetooth: open Windows' Bluetooth settings.")
        self.network_button = SymbolButton(glyphs.network, "Network: open Windows' network settings.")
        self.volume_button = SymbolButton(glyphs.volume, "Volume: open Windows' sound settings.")
        self.screen_button = SymbolButton(glyphs.screen, "Screen: open Windows' display settings.")
        self.screenshot_button = SymbolButton(glyphs.camera, "Screenshot: open Windows' Snipping Tool.")
        # In the row's order: Files before Steam (owner, 12-11-2026), Discord after Steam (owner, 25-11-2026),
        # Twitch after YouTube (owner, 25-11-2026), GitHub after them (owner, 18-11-2026), Screenshot last, before
        # the changelog (owner, 02-12-2026)
        self.shortcuts = {self.files_button: "files", self.steam_button: "steam", self.discord_button: "discord",
                          self.youtube_button: "youtube", self.twitch_button: "twitch",
                          self.github_button: "github", self.bluetooth_button: "bluetooth",
                          self.network_button: "network",
                          self.volume_button: "sound", self.screen_button: "display",
                          self.screenshot_button: "screenshot"}
        for button in self.shortcuts:
            button.clicked.connect(self._shortcut_clicked)      # a bound method: no lambda keeps self
        self.icons_box = TogglePill(
            "Icons on Desktop", "On: every installed app gets an icon on the Desktop. Off: only the portal's icon and "
            "the shortcuts you added are there, and you start the apps from here. The apps stay in the Start menu "
            "either way. Click to switch.",
            self.settings.value(DESKTOP_ICONS_KEY, False, type=bool))
        self.icons_box.toggled.connect(self._show_icons)
        self.sound_tip = ("The sound of the intro when the portal opens, and a short one for each action. Click to "
                          "switch.")
        self.sound_box = TogglePill("Sound", self.sound_tip, self.sounds.enabled)
        self.sound_box.toggled.connect(self._set_sound)
        self.music_tip = ("Music that plays quietly, over and over, while the portal is in front. It has its own "
                          "switch, apart from Sound. Either can be off while the other is on. Click to switch.")
        self.music_box = TogglePill("Music", self.music_tip, self.music_on)
        self.music_box.toggled.connect(self._set_music)
        self.track_pill = HeaderPill("Built-in", "Music track")
        self.track_pill.clicked.connect(self._track_menu)
        self.theme_pill = HeaderPill(THEMES[theme_name()].label, "Theme switcher",
                                     "The look of the portal and Win BIOS Reader. Click for the next theme. The portal "
                                     "shows it at once, and Win BIOS Reader the next time it starts.")
        self.theme_pill.clicked.connect(self._next_theme)
        self.wallpaper_pill = HeaderPill("None", "Wallpaper")
        self.wallpaper_pill.clicked.connect(self._wallpaper_menu)
        # Particles (owner, 14-12-2026): falling orange particles behind the view, in Gunmetal without a wallpaper
        self.particles_on = self.settings.value(PARTICLES_KEY, False, type=bool)
        self.particles_box = TogglePill("Particles", PARTICLES_TIP, self.particles_on)
        self.particles_box.toggled.connect(self._set_particles)
        # Particles II (owner, 16-12-2026): they follow the controller's motion; one of the two is on at a time
        self.drift_on = self.settings.value(DRIFT_KEY, False, type=bool)
        self.drift_box = TogglePill("Particles II", DRIFT_TIP, self.drift_on)
        self.drift_box.toggled.connect(self._set_drift)
        self.big.drift.motion = self.gamepad.turning
        self.clock_pill = HeaderPill("12 h", "Clock")
        self.clock_pill.clicked.connect(self._clock_menu)
        self.weather_pill = HeaderPill("None", "Weather")
        self.weather_pill.clicked.connect(self._weather_menu)
        self.touch_pill = HeaderPill("100 %", "Touchpad")
        self.touch_pill.clicked.connect(self._next_touch_speed)
        # Start at login (owner, 14-12-2026, as Steam's Big Picture Mode): the Startup shortcut itself is the setting
        self.login_box = TogglePill(
            "Start at login", "On: the portal opens fullscreen when you sign in to Windows. Click to switch.",
            autostart.enabled())
        self.login_box.toggled.connect(self._set_login)
        # The settings have a page of their own behind ☰ (owner, 04-11-2026, as the Windows Portable Suite's portal);
        # what acts on the apps stays in the header, as big symbols (owner, 05-11-2026), ☰ at the top right, and
        # the close symbol in the corner itself (owner, 12-11-2026), minimize left of it (owner, 25-11-2026).
        self.shortcut_buttons = list(self.shortcuts)
        self.header_buttons = [self.refresh_button, self.sysinfo_button, self.apps_button, self.updates_button,
                               *self.shortcut_buttons]
        self.big.place_symbols(self.header_buttons, [self.settings_button, self.minimize_button, self.close_button])
        self.status = status.Status()
        self.loads = self.status.loads()                # the first line at once, the load from the next sample
        self.loads_at = time.monotonic()
        self.status_timer = QTimer(self)                # the clock every second, the loads every STATUS_MS
        self.status_timer.setInterval(CLOCK_MS)
        self.status_timer.timeout.connect(self.show_status)
        self.status_timer.start()
        self._show_clock()
        # The devices' batteries left of ☰ (owner, 22-11-2026): read from Windows' device properties every BATTERY_MS (batteries.py)
        self.battery_timer = QTimer(self)
        self.battery_timer.setInterval(batteries.BATTERY_MS)
        self.battery_timer.timeout.connect(self.show_batteries)
        self.battery_timer.start()
        self.show_batteries()
        self.weather_timer = QTimer(self)
        self.weather_timer.setInterval(weather.INTERVAL_S * 1000)
        self.weather_timer.timeout.connect(self.update_weather)
        self.weather_job = UpdateChecker(self)
        self.weather_job.finished.connect(self._weather_came)
        self.weather_job.failed.connect(self._weather_failed)
        self.setting_pills = [self.icons_box, self.sound_box, self.music_box, self.track_pill, self.theme_pill,
                              self.wallpaper_pill, self.particles_box, self.drift_box, self.clock_pill,
                              self.weather_pill, self.touch_pill, self.login_box]
        self.big.place_settings(self.setting_pills)

        self._show_sound()
        self._show_music()
        self._show_wallpaper()
        self._show_weather()
        self.update_weather()
        self._show_touch_speed()
        self.poll = QTimer(self)
        self.poll.setInterval(POLL_MS)
        self.poll.timeout.connect(self._check_pending)
        self.marked: list[tuple[AppEntry, str]] = []
        self.notice_lines: list[tuple[str, str]] = []       # the notice's menu: the app's key, its line
        self.refresh()
        self.portal_checker = UpdateChecker(self)
        self.portal_checker.finished.connect(self._portal_checked)
        self.portal_checker.failed.connect(self._portal_check_failed)
        if portal_check is not None:
            self.portal_checker.start(portal_check)
        QTimer.singleShot(0, self.settle_icons)          # once the window shows: it may ask
        QTimer.singleShot(0, self.remove_withdrawn)
        self._last_press = -1                           # the mouse press that sounded: once as it goes up the parents
        QApplication.instance().installEventFilter(self)    # the short sound on a key or a click (_input_sound)

    # ------------------------------------------------------------------------------------------- layout
    def show_app(self, key: str) -> None:
        """Open the category of the app and put the focus on its tile: a line of the notice."""
        self.big.show_app(key)

    def eventFilter(self, watched, event) -> bool:
        kind = event.type()
        if kind in (QEvent.Type.KeyPress, QEvent.Type.MouseButtonPress) and event.spontaneous():
            self._input_sound(watched, event)
        elif self.intro is not None and watched is self.big and kind == QEvent.Type.Resize:
            self.intro.setGeometry(self.big.rect())
        return super().eventFilter(watched, event)

    # ------------------------------------------------------------------------------------------- sound
    def _input_sound(self, watched, event) -> None:
        """The short sound on a key that acts or a click on something that acts, in the portal or one of its menus
        and questions: the same as a controller's button, for a mouse, a keyboard and a controller Steam turns into
        keys. Only what the user did (spontaneous): the keys _gamepad_action sends to a menu have sounded already.
        Silent while the intro plays: the press that skips it stays silent, as the controller's button does."""
        if self.intro is not None or not isinstance(watched, QWidget) or not self._mine(watched):
            return
        if event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if event.isAutoRepeat() or key not in SOUND_KEYS:
                return
            if isinstance(QApplication.focusWidget(), TEXT_INPUTS) and key not in TYPING_KEYS:
                return                                  # typing in a text field
            self.sounds.play(audio.ACTION)
            return
        if event.button() not in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton):
            return
        if event.timestamp() == self._last_press:      # the same press, handed on to a parent
            return
        if self._clickable(watched, event.globalPosition().toPoint()):
            self._last_press = event.timestamp()
            self.sounds.play(audio.ACTION)

    def _mine(self, widget: QWidget) -> bool:
        """Whether *widget* is the portal's: in its window, or in a menu or a question it opened."""
        while widget is not None:
            if widget is self:
                return True
            widget = widget.parentWidget()
        return False

    @staticmethod
    def _clickable(widget: QWidget, where) -> bool:
        """Whether a press at *where* (global) on *widget* acts: a tile, a pill, a button, a category or an entry of a
        menu, not the empty room around them or a pill that only shows."""
        while widget is not None:
            if isinstance(widget, QMenu):
                action = widget.actionAt(widget.mapFromGlobal(where))
                return action is not None and action.isEnabled() and not action.isSeparator()
            if isinstance(widget, QTabBar):
                return widget.tabAt(widget.mapFromGlobal(where)) >= 0
            if isinstance(widget, (QAbstractButton, QComboBox)):
                return widget.isEnabled()
            if isinstance(widget, Pill):
                return widget.isEnabled() and widget.focusPolicy() != Qt.FocusPolicy.NoFocus
            if widget.isWindow():
                return False
            widget = widget.parentWidget()
        return False

    def _key_sound(self) -> None:
        """A shortcut's key (Escape, U, S, K, M): the short sound, but not when it skips the intro."""
        if self.intro is None:
            self.sounds.play(audio.ACTION)

    # ------------------------------------------------------------------------------------------- state
    def busy(self) -> bool:
        return self.pending is not None or self._job is not None or bool(self.portal_stage)

    def downloading(self) -> bool:
        return self._job is not None or self.portal_stage == "download"

    def refresh(self) -> None:
        marked: list[tuple[AppEntry, str]] = []
        for entry in self.entries:
            busy, action = "", ""
            if self._job and self._job[0] is entry:
                action = self._job[1]
                busy = f"Downloading…{self.downloaded_text(entry)}"
            elif self.pending and self.pending.entry is entry:
                action = self.pending.action
                busy = "Installing…" if action == "install" else "Removing…"
            shown = [tile.show_state(is_installed(entry), self.records.get(entry.key), busy,
                                     removing=action == "uninstall")
                     for tile in self.tile_states(entry)]
            state = shown[0] if shown else ""
            if state:
                marked.append((entry, state))
        self.marked = marked
        self.show_notice(marked)
        self.show_dashboard()
        self.show_counts()
        self.show_update_banner()

    def tile_states(self, entry: AppEntry) -> list[AppState]:
        """The states of an app's tiles: its own, or one per quickfix."""
        return [self.states[tile.tile] for tile in entry.tiles() if tile.tile in self.states]

    def state_of(self, entry: AppEntry) -> AppState:
        """The state of the tile *entry* is (an app's, or one quickfix's); for an app made of quickfixes, its first."""
        return self.states.get(entry.tile) or self.tile_states(entry)[0]

    def app_of(self, entry: AppEntry) -> AppEntry:
        """The app a tile belongs to: what is installed, updated and recorded."""
        return self.by_key.get(entry.key, entry)

    def downloaded_text(self, entry: AppEntry) -> str:
        """How much of the release has come in: " 40 MB", or "" before the first bytes (sources.downloaded)."""
        size = self.sources.downloaded(entry)
        return f" {size / 1_000_000:.0f} MB" if size else ""

    def show_counts(self) -> None:
        """The installed apps (installed / listed, a withdrawn app not counted), the Install all updates symbol
        (enabled when the notice names any, how many on its badge; during its batch, which one of how many) and the
        Install all apps symbol."""
        listed = [entry for entry in self.entries if not entry.withdrawn]
        installed = sum(is_installed(entry) for entry in listed)
        self.big.set_installed(f"{installed}/{len(listed)} installed", f"{installed} of the {len(listed)} apps in "
                               "this portal are installed.")
        if self.batch is not None and self.batch_button is self.updates_button:
            self._show_batch()
        else:
            count = len(self.marked)
            self.updates_button.set_badge(str(count) if count else "")
            self.updates_button.setToolTip("Install all updates. " + ((
                f"Click to install {'all ' * (count > 1)}{count} the notice names, updates and reinstalls, one "
                "after the other. The next one waits until the one before has ended.") if count else
                "No updates. Every installed app is the version this portal pins."))
            self.updates_button.setEnabled(bool(count) and not self.busy())
        self._show_apps_button()

    def _show_batch(self) -> None:
        """The batch's progress, on its symbol's badge: Install all updates or Install all apps."""
        assert self.batch is not None and self.batch_button is not None
        done = self.batch_size - len(self.batch)
        self.batch_button.set_badge(f"{done}/{self.batch_size}", BLUE)
        self.batch_button.setToolTip(
            f"Installing {self.batch_what[:-1]} {done} of {self.batch_size}. The next one starts "
            "when it has ended.")
        self.batch_button.setEnabled(False)

    def shown_category(self) -> str:
        """The category that is open."""
        return self.big.current_category()

    def _category_changed(self, _index: int) -> None:
        # A bound method, not a lambda over self: a lambda would keep the window in a reference cycle, alive until
        # the interpreter's shutdown, where Qt is gone already (tools/portal_screenshot.py crashed at exit).
        self._show_apps_button()

    def _show_apps_button(self) -> None:
        """The Install all apps symbol: enabled when the open category has apps not installed yet (how many, in its
        tooltip), disabled when every app of the category is installed; during its batch, which one of how many."""
        if self.batch is not None and self.batch_button is self.apps_button:
            self._show_batch()
            return
        category = self.shown_category()
        label = CATEGORIES.get(category, category)
        count = len(self.missing(category))
        if count:
            tip = (f"Install all apps. Click to install {'all ' * (count > 1)}{count} app{'s' * (count != 1)} on {label} not installed "
                   "yet, one after the other. The next one waits until the one before has ended.")
        elif any(entry.category == category for entry in self.entries):
            tip = f"Install all apps. Every app on {label} is installed."
        else:
            tip = f"Install all apps. There are no apps on {label}."
        self.apps_button.set_badge("")
        self.apps_button.setToolTip(tip)
        self.apps_button.setEnabled(bool(count) and not self.busy())

    def missing(self, category: str) -> list[AppEntry]:
        """Install all apps: the listed apps of *category* that are not installed."""
        return [entry for entry in self.entries if entry.category == category and not entry.withdrawn
                and not is_installed(entry)]

    def outside_updates(self) -> list[tuple[AppEntry, upstream.Outside]]:
        """Updates outside the suite that an installed app can install now, as the apps last recorded them
        (bc250_core.upstream), in the order of the tiles."""
        recorded = upstream.read_all()
        return [(entry, outside) for entry in self.entries if entry.key in recorded and is_installed(entry)
                for outside in recorded[entry.key]]

    def show_notice(self, marked: list[tuple[AppEntry, str]]) -> None:
        """The orange notice beside the installed count: how many apps have an update or need a reinstall; its menu
        names each one, and choosing one goes to its tile. On each category's name the number of them on it. An
        update outside the suite that an installed app can install now is on the app's tile (owner, 02-12-2026: its
        orange notice is gone)."""
        updates = sum(state == "update" for _, state in marked)
        reinstalls = len(marked) - updates
        self.notice_lines = []
        for entry, state in marked:
            where = f" ({CATEGORIES[entry.category]})" if entry.category in CATEGORIES else ""
            what = (f"update to v{entry.version}, installed {installed_from(self.records.get(entry.key))}"
                    if state == "update" else "reinstall needed, its version is unknown")
            self.notice_lines.append((entry.key, f"{entry.short or short_name(entry.name)}{where}: {what}"))
        count = ", ".join([f"{updates} update{'s' if updates != 1 else ''}"] * bool(updates)
                          + [f"{reinstalls} reinstall{'s' if reinstalls != 1 else ''}"] * bool(reinstalls))
        self.big.notice.set_notice(f"● {count}" if marked else "", (
            "Updates are apps whose installed version differs from the one this portal pins. Each has an orange dot in "
            "its icon, and Update in its menu installs the pinned version. Reinstalls are apps the portal did not "
            "install, so their version is unknown. They were installed by hand, or under an earlier name of the app. "
            "Each has an orange circular arrow in its icon, and Reinstall in its menu. Click to list them, then choose "
            "one to go to its tile.")
            if marked else "")
        for state in self.states.values():
            state.outside = ""
        for entry, update in self.outside_updates():
            for tile in self.tile_states(entry):
                tile.outside = f"{update.name} {update.latest} is out"
        counts: dict[str, int] = {}
        for entry, _ in marked:
            counts[entry.category] = counts.get(entry.category, 0) + 1
        self.big.set_counts(counts)
        self.big.sync(self.states)

    def notice_menu(self) -> QMenu:
        """The notice's list: each app with an update or a reinstall; choosing one goes to its tile."""
        return self._lines_menu(self.notice_lines)

    def _lines_menu(self, lines: list[tuple[str, str]]) -> QMenu:
        menu = popups.Menu(self, keep=True)
        for key, line in lines:
            menu.add_icon(self.states[key].icon, line).setData(("show", key, ""))
        menu.triggered.connect(self._menu_action)
        return menu

    def _notice_menu(self) -> None:
        self._show_menu(self.notice_menu(), self.big.notice)

    def _show_menu(self, menu: QMenu, under: QWidget) -> None:
        menu.exec(under.mapToGlobal(under.rect().bottomLeft()))
        menu.deleteLater()

    def _portal_check_failed(self, _error: BaseException) -> None:
        self._portal_checked(None)                      # in the log: no newer one

    def _portal_checked(self, result: object) -> None:
        """A newer portal release (newer pinned app versions come with it), or a new build of this version: the
        orange banner, on the intro too while it plays."""
        update = result if isinstance(result, PortalUpdate) else PortalUpdate(result) \
            if isinstance(result, ReleaseInfo) else None
        release = update.release if update else None
        if release is None or release.error or not release.version or not release.tag:
            return                                      # offline or no release yet: nothing to announce
        if version_tuple(release.version) < version_tuple(__version__):
            return
        new_build = version_tuple(release.version) == version_tuple(__version__)
        if new_build and not (self.build is not None and update.sha256 and update.sha256 != self.build):
            return                                      # this version, and the build this portal came from
        self.portal_update = update
        if self.intro is not None:
            self.intro.set_banner(INTRO_BANNER)
        self.show_update_banner()

    def update_available(self) -> bool:
        """A newer portal is out. None can be installed under this one by hand meanwhile: install.ps1 does not replace
        a running portal."""
        return self.portal_update is not None

    def portal_tooltip(self) -> str:
        update = self.portal_update
        assert update is not None
        release = update.release
        new_build = version_tuple(release.version) == version_tuple(__version__)
        what = (f"Portal {release.version}: a new build of this version" if new_build
                else f"Portal {release.version}: {update.summary()}" if update.summary()
                else f"Portal {release.version} is available")
        released = f" Released {release.published}." if release.published else ""
        if update.changes:
            brings = ("App updates come with the portal. After the portal's update, each installed app listed here "
                      f"shows Update.\n\n{update.details()}")
        elif update.changes == []:
            brings = "It pins the same app versions as this portal."
        else:
            brings = "A new portal version pins newer app versions."
        return (f"{what}.{released} {brings}\n\nPress Y, or click here, to update. The portal downloads the update "
                "and checks it. Then the portal closes, and the new portal starts when it is installed.")

    def show_update_banner(self) -> None:
        """The banner beside the category strip: while a newer portal is out, UPDATE_BANNER; while it downloads, how
        far it is; else none."""
        if self.portal_stage == "download":
            size = self.portal_downloaded()
            self.big.update_banner.set_banner(f"DOWNLOADING THE UPDATE…{size}", "The portal's update downloads.")
        elif self.update_available():
            self.big.update_banner.set_banner(UPDATE_BANNER, self.portal_tooltip())
        else:
            self.big.update_banner.set_banner("")

    def portal_work(self) -> Path:
        return self.sources.work.parent / "portal-update"

    @property
    def update_log(self) -> Path:
        """What the installer of the portal's own update prints."""
        return self.portal_work().with_name("portal-update.log")

    @property
    def update_failed(self) -> Path:
        """There after a portal's update that failed, until the portal has said so."""
        return self.portal_work().with_name("portal-update.failed")

    def say_failed_update(self) -> None:
        """Once, at the start after a portal's update that failed: its installer had no window to say it in."""
        if not self.update_failed.is_file():
            return
        self.update_failed.unlink(missing_ok=True)
        lines = last_lines(self.update_log)
        applog.result(f"The portal's update failed: {' / '.join(lines.splitlines()) or 'its installer printed nothing'}", logging.ERROR)
        MessageBox.critical(self, "The portal's update failed", f"{lines}\n\nPress Y to try again.".strip())

    def portal_downloaded(self) -> str:
        """How much of the portal's zip has come in: " 40 MB", or "" before the first bytes."""
        tag = self.portal_update.release.tag if self.portal_update else ""
        try:
            size = (self.portal_work() / f"{tag}.zip.part").stat().st_size
        except OSError:
            return ""
        return f" {size / 1_000_000:.0f} MB" if size else ""

    def portal_update_action(self) -> None:
        """Y or a click on the banner while a newer portal is out: its download and install. While an
        app is downloaded or installed it waits, and says so."""
        if not self.update_available() or self.portal_stage:
            return
        if self.busy():
            MessageBox.information(self, "The update waits", WAIT_UPDATE)
            return
        self.install_portal_update()

    def install_portal_update(self) -> None:
        """Download the newer portal and check it as an app's release (its sha256 from the release's SHA256SUMS),
        then close this portal and run its install.ps1 without a window, which starts the new portal when it
        has ended (owner, 04-11-2026: as the Windows Portable Suite's portal, no browser needed)."""
        update, download = self.portal_update, self.sources.download
        if update is None or download is None:
            return
        tag, want, work, repo = update.release.tag, update.sha256, self.portal_work(), self.sources.repo_url
        self.portal_stage = "download"
        applog.action(f"Update the portal: {__version__} to {update.release.version}")
        self.progress_timer.start()
        self.refresh()

        def fetch() -> Path | Exception:
            try:
                return fetch_portal(download, repo, tag, work, want)
            except (SourceError, OSError) as exc:
                return exc
        self.portal_fetcher.start(fetch)

    def _portal_fetch_failed(self, error: BaseException) -> None:
        """The download raised (it is in the portal's log): said as an update that could not be prepared."""
        self._portal_fetched(RuntimeError(failure_text(error)))

    def _portal_fetched(self, result: object) -> None:
        if self.portal_stage != "download":
            return
        if self._job is None:                           # no app's download to count either
            self.progress_timer.stop()
        if isinstance(result, Exception) or result is None:
            self.portal_stage = ""
            MessageBox.critical(self, "The update could not be prepared", str(result))
            self.refresh()
            return
        folder = Path(result)
        try:
            allow_foreground()                          # the new portal, started from the background, to the front
            launch_hidden(restart_line(folder, self.exe, self.update_failed), log=self.update_log)
        except (RuntimeError, OSError) as exc:
            self.portal_stage = ""
            MessageBox.critical(self, "The installer could not be started", f"{exc}\n\nRun "
                                 f"install.ps1 in {private(folder)} by hand instead.")
            self.refresh()
            return
        self.portal_stage = ""
        applog.result("The portal's update is downloaded and checked. Its installer starts, and this portal closes.")
        self.exit_confirmed = True                      # nothing runs any more: the update needs this portal gone
        self.close()
        QCoreApplication.quit()

    def show_status(self) -> None:
        """The status on the right of the symbols: the clock every CLOCK_MS, the loads sampled every STATUS_MS;
        none while the portal is minimized or hidden, so it costs nothing behind a game."""
        if self.isMinimized() or not self.isVisible():
            return
        now = time.monotonic()
        if now - self.loads_at >= STATUS_MS / 1000 - 0.1:
            self.loads, self.loads_at = self.status.loads(), now
        self.big.set_status(self.loads, status.clock_text(style=self.clock_style()))

    def show_batteries(self) -> None:
        """A battery left of ☰ for each connected device with one; none read while the portal is minimized or in
        the tray."""
        if not self.isMinimized() and not self.in_tray():
            self.big.set_batteries(batteries.read())

    # -------------------------------------------------------------------------------------------- the tray
    def hide_to_tray(self) -> None:
        """The minimize symbol: the portal hides, and its icon in the system tray brings it back. A desktop without
        a system tray gets a plain minimize to its taskbar."""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.showMinimized()
            return
        if self.tray is None:
            self.tray = QSystemTrayIcon(QApplication.windowIcon(), self)
            self.tray.setToolTip(f"{APP_NAME}: click to show the portal.")
            self.tray.activated.connect(self._tray_activated)
            menu = QMenu(self)                          # Windows draws the tray's menu itself
            presses.follow(menu)
            menu.addAction("Show the portal", self.show_from_tray)
            menu.addAction("Exit", self._exit_from_tray)
            self.tray.setContextMenu(menu)
        self.tray_fullscreen = self.isFullScreen()
        self.tray.show()
        self.hide()

    def in_tray(self) -> bool:
        """Whether the portal is hidden in the system tray."""
        return self.tray is not None and self.tray.isVisible()

    def _exit_from_tray(self) -> None:
        """Exit in the tray icon's menu: as the close symbol, and the application ends too, as a hidden window's
        close does not end it by itself."""
        if self.confirm_exit():
            self.exit_confirmed = True
            self.close()
            QCoreApplication.quit()

    def quit_when_asked(self) -> None:
        """Another app asked the portal to close (owner, 20-12-2026: Win Game Benchmark before a series): as Exit in the
        tray's menu, without its question, since core's instance server asks only while nothing runs."""
        self.exit_confirmed = True
        self.close()
        QCoreApplication.quit()

    def _tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show_from_tray()

    def show_from_tray(self) -> None:
        """The portal back from the tray, as it was: fullscreen or not, in front, the tray icon gone."""
        if self.tray_fullscreen:
            self.showFullScreen()
        else:
            self.showNormal()
        self.raise_()
        self.activateWindow()

    def showEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """Shown again, from the tray or by a second launch: the tray icon goes, and what waited goes on."""
        super().showEvent(event)
        if self.tray is not None:
            self.tray.hide()
        if self.weather_skipped:
            self.update_weather()
        if self.started_up:                             # the first show comes before the intro
            self._sync_music()

    def hideEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().hideEvent(event)
        if self.started_up:                             # closing: the music stopped already
            self._sync_music()                          # in the tray: the music waits

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.type() == QEvent.Type.WindowStateChange and not self.isMinimized() and self.weather_skipped:
            self.update_weather()                       # restored: the weather skipped while it was minimized
        if event.type() == QEvent.Type.WindowStateChange and self.started_up:
            self._sync_music()                          # minimized: the music waits
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            self.show_notice(self.marked)               # back from an app that checked its program's newest
        super().changeEvent(event)

    @staticmethod
    def open_wiki() -> None:
        """The wiki's home page, from the book beside the title."""
        QDesktopServices.openUrl(QUrl(SUITE_MANUAL_URL))

    @staticmethod
    def open_website() -> None:
        """The suite's website, from the globe beside the title."""
        QDesktopServices.openUrl(QUrl(WEBSITE_URL))

    def changelog_sections(self) -> list[tuple[str, list[changelog.Entry]]]:
        """The portal's changes, then each installed app's, from the release folder the portal kept for it; an app
        without such a folder (installed with the portal itself, or by hand) has none to show."""
        apps = []
        for key, record in self.records.tags().items():
            entry = self.by_key.get(key)
            if entry is None or not record or not is_installed(entry):
                continue
            folder = self.sources.work / record
            entries = changelog.changes(changelog.read(folder / "CHANGELOG"))
            if entries:
                apps.append((entry.name, entries))
        apps.sort(key=lambda section: section[1][0].when, reverse=True)
        return [(APP_NAME, changelog.changes(changelog.read(ROOT / "CHANGELOG"))), *apps]

    def show_changelog(self) -> None:
        """The changelog window, read again each time it opens."""
        if self.changelog_window is None:
            self.changelog_window = ChangelogDialog(self)
        self.changelog_window.fill(self.changelog_sections())
        self.changelog_window.show()
        self.changelog_window.raise_()
        self.changelog_window.activateWindow()

    def open_tour(self) -> None:
        """The Portal Tour, played over the portal (tour.py), from a click on the play symbol; its sound follows
        the Sound setting, and the portal's music waits until it closes. When it cannot be played here, the wiki's
        Portal Tour page opens in the browser."""
        self.tour = tour.TourPlayer(PORTAL_TOUR_VIDEO_URL, self.sounds.enabled and self.sounds.available(), self)
        applog.action("Play the Portal Tour")
        self.tour.failed.connect(self._tour_failed)
        self.tour.finished.connect(self._sync_music)
        self.tour.start()
        self._sync_music()

    @staticmethod
    def _tour_failed(reason: str) -> None:
        applog.result(f"The Portal Tour did not play: {reason}", logging.ERROR)
        QDesktopServices.openUrl(QUrl(PORTAL_TOUR_URL))

    # ----------------------------------------------------------------------------------------- actions
    def _confirm_board_change(self, entry: AppEntry, action: str) -> bool:
        if not entry.changes_board:
            return True
        answer = MessageBox.warning(self, f"{entry.name} changes how your BC-250 runs", BOARD_WARNING, YES_CANCEL,
                                    MessageBox.Button.Cancel, yes=action.partition(" ")[0])
        return answer == MessageBox.Button.Yes

    def settle_icons(self) -> None:
        """At start: ask the first time, when app icons are on the Desktop, whether to keep them; then, when they are
        switched off, remove the ones installers added since (an update of the portal puts Board Test's back)."""
        if not self.settings.contains(DESKTOP_ICONS_KEY):
            there = bool(desktop_icons.on_desktop(self.desktop, self.menu))
            show = there and MessageBox.question(
                self, "Keep the app icons on the Desktop?", "The portal starts every app, so its own icon "
                "is enough.\nThe apps stay in the Start menu either way.\nYou can change this at any time with the "
                "\"Icons on Desktop\" pill on the portal's Settings page (☰).",
                YES_NO, MessageBox.Button.Yes, yes="Keep", no="Remove") == MessageBox.Button.Yes
            self.settings.setValue(DESKTOP_ICONS_KEY, show)
            if there:                                   # asked: the user's own choice
                applog.change(f"Icons on Desktop: {on_off(show)}")
            self.icons_box.blockSignals(True)
            self.icons_box.setChecked(show)
            self.icons_box.blockSignals(False)
        if not self.icons_box.isChecked():
            desktop_icons.remove(self.desktop, self.menu, self.kept_shortcuts())

    def _next_theme(self) -> None:
        """The theme pill: the next theme. The portal shows it at once and stays open (owner, 15-11-2026). Win
        BIOS Reader takes it the next time it starts. The other apps have their own design."""
        names = list(THEMES)
        name = names[(names.index(theme_name()) + 1) % len(names)]
        save_theme_name(name)
        applog.change(f"Theme: {THEMES[name].label}")
        switch_theme(THEMES[name])
        self.big.restyle()
        popups.set_scale(self.big.scale)                # the hover text in the new theme
        self.big.sync(self.states)
        self.theme_pill.set_value(THEMES[name].label, self.theme_pill.toolTip())
        self._show_particles()

    def _show_wallpaper(self) -> None:
        shown = wallpaper.shown()
        self.big.set_picture(shown)
        self._show_particles()
        value, what = ("None", "No picture behind the portal. ") if shown is None else \
            ("Example", "The portal's example picture behind it. ") if wallpaper.current() is None else \
            ("Custom", "Your own picture behind the portal. ")
        if shown is not None:
            what += f"Transparency {self.big.veil} %. "
        self.wallpaper_pill.set_value(value, what + "Click to choose a picture from your Wallpapers folder, the "
                                      "example or none. You can also set its transparency there. " + wallpaper.RULES)

    def transparency(self) -> int:
        """The wallpaper's transparency in %: how much of the theme's window color lies over it."""
        value = self.settings.value(VEIL_KEY, VEIL, type=int)
        return min(max(value, 0), VEIL_MAX)

    def set_transparency(self, percent: int) -> None:
        self.settings.setValue(VEIL_KEY, percent)
        self.big.set_veil(percent)
        self._show_wallpaper()

    def _transparency_action(self, menu: QMenu) -> QWidgetAction:
        """The menu's slider for the wallpaper's transparency, which changes the window while it moves."""
        row = QWidget()
        row.setStyleSheet(f"QLabel {{ font-size:{popups.px(POPUP_FONT)}px; font-weight:600; }}")
        line = QHBoxLayout(row)
        line.setContentsMargins(popups.px(24), popups.px(12), popups.px(24), popups.px(12))
        line.setSpacing(popups.px(20))
        line.addWidget(QLabel("Transparency"))
        slider = self.transparency_slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, VEIL_MAX)
        slider.setSingleStep(VEIL_STEP)
        slider.setPageStep(VEIL_STEP * 2)
        slider.setTickInterval(VEIL_STEP * 2)
        slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        slider.setMinimumWidth(popups.px(320))
        slider.setValue(self.big.veil)
        slider.setToolTip("A higher value puts more of the theme's color over the picture, for a dark or busy one. "
                          "A lower value shows more of the picture.")
        shown = QLabel(f"{slider.value()} %")
        shown.setStyleSheet(row.styleSheet())
        shown.ensurePolished()
        shown.setMinimumWidth(shown.fontMetrics().horizontalAdvance("100 %"))
        line.addWidget(slider, 1)
        line.addWidget(shown)

        def moved(value: int) -> None:
            value = round(value / VEIL_STEP) * VEIL_STEP
            shown.setText(f"{value} %")
            self.set_transparency(value)

        slider.valueChanged.connect(moved)
        before = self.transparency()

        def settled() -> None:                          # one line for the choice, not one per step of the slider
            if self.transparency() != before:
                applog.change(f"Wallpaper transparency: {self.transparency()} %")
        menu.aboutToHide.connect(settled)
        action = QWidgetAction(menu)
        action.setDefaultWidget(row)
        action.setText("Transparency")
        action.setEnabled(wallpaper.shown() is not None)
        return action

    def show_sysinfo(self) -> None:
        """The Sys info window, read again each time it opens; one at a time."""
        if self.sysinfo_window is None:
            self.sysinfo_window = SysInfoDialog(self)
        self.sysinfo_window.fill(sysinfo.collect(in_use=screens_in_use(self)))
        self.sysinfo_window.show()
        self.sysinfo_window.raise_()
        self.sysinfo_window.activateWindow()

    def _wallpaper_menu(self) -> None:
        self.wallpaper_menu().exec(self.wallpaper_pill.mapToGlobal(self.wallpaper_pill.rect().bottomLeft()))

    def wallpaper_menu(self) -> QMenu:
        """The Wallpaper pill's menu: the picker for the Wallpapers folder, the example, none, and the slider."""
        menu = popups.Menu(self, symbols=False, keep=True)
        menu.addAction("Choose a wallpaper…", self.choose_wallpaper)
        example = menu.addAction("Example wallpaper", self.example_wallpaper)
        example.setCheckable(True)
        example.setChecked(wallpaper.current() is None and wallpaper.shown() is not None)
        example.setEnabled(wallpaper.EXAMPLE.is_file() and not example.isChecked())
        menu.addAction("No wallpaper", self.remove_wallpaper).setEnabled(wallpaper.shown() is not None)
        menu.addSeparator()
        menu.addAction(self._transparency_action(menu))
        return menu

    def wallpaper_picker(self) -> WallpaperDialog:
        """The picker on the Wallpapers folder (made with the shipped pictures when it is not there), on the current
        wallpaper."""
        try:
            folder = wallpaper.prepare()
        except OSError as exc:
            applog.once(f"The Wallpapers folder could not be prepared: {exc}")
            folder = wallpaper.pictures_folder()
        dialog = WallpaperDialog(folder, wallpaper.source(), self)
        dialog.applied.connect(lambda path: self._picked(dialog, path))
        dialog.open_folder.connect(lambda: self.open_folder(folder))
        return dialog

    def choose_wallpaper(self) -> None:
        self.wallpaper_picker().exec()

    def _picked(self, dialog: WallpaperDialog, path: Path) -> None:
        if self.apply_wallpaper(path):
            dialog.current = wallpaper.source()
            dialog.show_picture()

    def open_folder(self, folder: Path) -> None:
        """*folder* in Explorer, which may take the front, as the Files shortcut opens the home folder."""
        allow_foreground()
        if not self.open_target(str(folder)):
            MessageBox.critical(self, "The folder did not open", f"Windows could not open {private(str(folder))}.")

    def apply_wallpaper(self, path: Path) -> bool:
        """*path* as the wallpaper, saved as WebP when it can be; a warning and False when it cannot be."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)       # a 4K picture takes a second as WebP
        try:
            wallpaper.choose(path)
        except ValueError as exc:
            QApplication.restoreOverrideCursor()
            MessageBox.warning(self, "This picture cannot be the wallpaper", str(exc))
            return False
        except OSError as exc:
            QApplication.restoreOverrideCursor()
            MessageBox.warning(self, "The wallpaper could not be saved", str(exc))
            return False
        QApplication.restoreOverrideCursor()
        applog.change("Wallpaper: a picture of the user's own")
        self._show_wallpaper()
        return True

    def remove_wallpaper(self) -> None:
        wallpaper.remove()
        applog.change("Wallpaper: none")
        self._show_wallpaper()

    def example_wallpaper(self) -> None:
        wallpaper.use_example()
        applog.change("Wallpaper: the example")
        self._show_wallpaper()

    # ------------------------------------------------------------------------------------- clock and weather
    def clock_style(self) -> status.ClockStyle:
        """The clock as the Settings page sets it; the clock as it always was until it is set."""
        hours, seconds, zone = CLOCK_KEYS
        style = status.ClockStyle()
        zone_key = self.settings.value(zone, style.zone, type=str)
        return status.ClockStyle(24 if self.settings.value(hours, style.hours, type=int) == 24 else 12,
                                 self.settings.value(seconds, style.seconds, type=bool),
                                 zone_key if zone_key in status.ZONES else style.zone)

    def _show_clock(self) -> None:
        """The Clock pill and the status in the clock's style."""
        style = self.clock_style()
        zone = status.ZONES[style.zone]
        self.clock_pill.set_value(f"{style.hours} h", (
            f"The clock in the header shows {style.hours} hours, {'with' if style.seconds else 'without'} the seconds, in "
            + ("the board's own time zone" if style.zone == "local" else zone) + ". Click to change it."))
        self.big.set_status(self.loads, status.clock_text(style=style))

    def clock_menu(self) -> QMenu:
        """The Clock pill's menu: 12 or 24 hours, the seconds, and the time zone (the board's, CET or UTC)."""
        style = self.clock_style()
        menu = popups.Menu(self, symbols=False, keep=True)
        hours = QActionGroup(menu)
        for value in (12, 24):
            action = menu.addAction(f"{value}-hour clock" + (" (AM/PM)" if value == 12 else ""))
            action.setCheckable(True)
            action.setChecked(style.hours == value)
            action.setData(("hours", value))
            hours.addAction(action)
        menu.addSeparator()
        seconds = menu.addAction("Seconds")
        seconds.setCheckable(True)
        seconds.setChecked(style.seconds)
        seconds.setData(("seconds", not style.seconds))
        menu.addSeparator()
        menu.addAction("Time zone").setEnabled(False)   # the heading of what follows
        zones = QActionGroup(menu)
        local = status.clock_text(style=status.ClockStyle()).rpartition(" ")[2]
        for key, label in status.ZONES.items():
            text = {"local": f"The board's own ({local})", "cet": "CET, Central European Time (CEST in summer)",
                    "utc": "UTC"}[key]
            action = menu.addAction(text)
            action.setCheckable(True)
            action.setChecked(style.zone == key)
            action.setData(("zone", key))
            zones.addAction(action)
        menu.triggered.connect(self._clock_action)
        return menu

    def _clock_menu(self) -> None:
        self._show_menu(self.clock_menu(), self.clock_pill)

    def _clock_action(self, action) -> None:
        what, value = action.data()
        self.settings.setValue(CLOCK_KEYS[("hours", "seconds", "zone").index(what)], value)
        applog.change({"hours": f"Clock: {value} hours", "seconds": f"Clock, seconds: {on_off(value)}",
                       "zone": f"Clock, time zone: {value}"}[what])
        self._show_clock()

    def weather_menu(self) -> QMenu:
        """The Weather pill's menu: choose a place, the weather again now, or none."""
        menu = popups.Menu(self, symbols=False, keep=True)
        menu.addAction("Choose a place…").setData("choose")
        menu.addAction("Update the weather now").setData("update")
        menu.addAction("No weather").setData("none")
        for action in menu.actions()[1:]:
            action.setEnabled(self.place is not None)
        menu.triggered.connect(self._weather_action)
        return menu

    def _weather_menu(self) -> None:
        self._show_menu(self.weather_menu(), self.weather_pill)

    def _weather_action(self, action) -> None:
        what = action.data()
        if what == "choose":
            self.choose_place()
        elif what == "update":
            self.update_weather()
        elif what == "none":
            self.set_place(None)

    def choose_place(self) -> None:
        dialog = PlaceDialog(self.weather_fetch, self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.chosen is not None:
            self.set_place(dialog.chosen)
        dialog.deleteLater()

    def set_place(self, place: weather.Place | None) -> None:
        """The weather's place, kept; None: no weather, and nothing goes to Open-Meteo any more."""
        self.place, self.weather, self.weather_error = place, None, ""
        self.settings.setValue(PLACE_KEY, place.to_json() if place else "")
        applog.change(f"Weather: {'a place is chosen' if place else 'none'}")       # never which place
        self._show_weather()
        self.update_weather()

    def update_weather(self) -> None:
        """The weather of the place, off the GUI thread; every INTERVAL_S, and not while the portal is minimized.
        Without a place nothing is asked."""
        if self.place is None:
            self.weather_timer.stop()
            return
        self.weather_timer.start()
        self.weather_skipped = self.isMinimized() or self.in_tray()
        if self.weather_skipped:
            return
        place, fetch = self.place, self.weather_fetch

        def ask() -> weather.Weather | weather.WeatherError:
            try:
                return weather.current(place, fetch)
            except weather.WeatherError as exc:
                return exc
        self.weather_job.start(ask)

    def _weather_failed(self, _error: BaseException) -> None:
        self._weather_came(None)                        # in the log: the last weather stays

    def _weather_came(self, result: object) -> None:
        if self.place is None:
            return
        if isinstance(result, weather.WeatherError):
            # Open-Meteo busy or down, or no network: the last weather stays, the tooltip says why it is old
            self.weather_error = str(result)
            applog.once(self.weather_error)
        elif isinstance(result, weather.Weather):
            self.weather, self.weather_error = result, ""
            self.weather_at = time.strftime("%H:%M")
        self._show_weather()

    def _show_weather(self) -> None:
        """The Weather pill (the place, or None) and the status' third line: the sky's symbol, the place's name, the
        temperature and the sky, the wind, the humidity and the time it came in its tooltip; no line without a
        place."""
        place, now = self.place, self.weather
        name = place.name if place else ""
        self.weather_pill.set_value(name or "None",
            (f"The weather at {place.label} from Open-Meteo, at the start of the status. " if place else
             "No weather. The portal sends nothing to Open-Meteo. ")
            + "Click to choose a place, to update the weather now, or for no weather.")
        if place is None:
            self.big.set_weather("", "", None, False, "")
            return
        if now is not None:
            sky = now.description or f"weather code {now.code}"
            wind = f", wind {now.wind_kmh:.0f} km/h" if now.wind_kmh is not None else ""
            humidity = f", humidity {now.humidity} %" if now.humidity is not None else ""
            tip = f"{place.label}: {sky}, {now.temperature:.0f}°C{wind}{humidity}. From Open-Meteo at {self.weather_at}."
            detail, glyph = f"{now.temperature:.0f}°C  {sky}", glyphs.weather(now.symbol, now.is_day)
        else:
            tip, glyph = f"{place.label}: the weather is on its way from Open-Meteo.", glyphs.weather("cloudy")
            detail = ""
        if self.weather_error:
            tip += f"\n\n{self.weather_error} The portal asks again in {weather.INTERVAL_S // 60} minutes."
        self.big.set_weather(name, detail, glyph, now is not None,
                             tip + "\n\nClick for the forecast at yr.no in Brave Browser. The Weather pill on the "
                             "Settings page updates it or changes the place.")

    # ------------------------------------------------------------------------------------------- the touchpad
    def touch_speed(self) -> int:
        """The touchpad's speed in % of gamepad.TOUCH_SPEED, one of TOUCH_SPEEDS; 100 until it is set."""
        value = self.settings.value(TOUCH_KEY, 100, type=int)
        return value if value in TOUCH_SPEEDS else 100

    def _show_touch_speed(self) -> None:
        percent = self.touch_speed()
        self.gamepad.touch_speed = TOUCH_SPEED * percent / 100
        self.touch_pill.set_value(f"{percent} %", (
            f"The touchpad of a DualShock 4 or a DualSense moves the mouse pointer at {percent} % of its normal "
            "speed. Click for the next speed: " + ", ".join(f"{p} %" for p in TOUCH_SPEEDS) + "."))

    def _next_touch_speed(self) -> None:
        """The Touchpad pill: the next speed, at once, and kept."""
        steps = TOUCH_SPEEDS
        self.settings.setValue(TOUCH_KEY, steps[(steps.index(self.touch_speed()) + 1) % len(steps)])
        applog.change(f"Touchpad speed: {self.touch_speed()} %")
        self._show_touch_speed()

    def _pointer_moved(self, dx: float, dy: float) -> None:
        """A finger on the controller's touchpad: the mouse pointer moves, while the portal has the focus."""
        if QApplication.activeWindow() is not None and self.intro is None:
            self.mouse.move(dx, dy)

    def _pointer_pressed(self, right: bool, down: bool) -> None:
        """The touchpad pressed: a click (with two fingers on it, a right click). A release always goes through, so
        no button stays down."""
        if down and (QApplication.activeWindow() is None or self.intro is not None):
            return
        self.mouse.press(pointer.BTN_RIGHT if right else pointer.BTN_LEFT, down)

    def _show_icons(self, show: bool) -> None:
        self.settings.setValue(DESKTOP_ICONS_KEY, show)
        try:
            if show:
                desktop_icons.add(self.desktop, self.menu)
            else:
                desktop_icons.remove(self.desktop, self.menu, self.kept_shortcuts())
        except OSError as exc:
            MessageBox.warning(self, "The Desktop icons could not be changed", str(exc))
            return
        applog.change(f"Icons on Desktop: {on_off(show)}")

    def _set_login(self, on: bool) -> None:
        """Start at login: the shortcut in the Startup folder is written or removed. The pill then shows what is
        there, so it goes back when Windows refused."""
        try:
            autostart.set_enabled(on)
        except (OSError, RuntimeError) as exc:
            self.login_box.blockSignals(True)
            self.login_box.setChecked(autostart.enabled())
            self.login_box.blockSignals(False)
            MessageBox.warning(self, "The Startup shortcut could not be changed", private(str(exc)))
            return
        applog.change(f"Start at login: {on_off(on)}")

    # --------------------------------------------------------------------------------- sound and the intro
    def _show_sound(self) -> None:
        """The Sound pill: the user's choice, or No and disabled without an audio output."""
        available = self.sounds.available()
        on = self.sounds.enabled and available
        self.sound_box.blockSignals(True)
        self.sound_box.setChecked(on)
        self.sound_box.blockSignals(False)
        self.sound_box.set_value("Yes" if on else "No", self.sound_tip if available else audio.NO_OUTPUT)
        self.sound_box.setEnabled(available)

    def _set_sound(self, on: bool) -> None:
        self.sounds.enabled = on
        self.settings.setValue(SOUND_KEY, on)
        applog.change(f"Sound: {on_off(on)}")
        if not on:
            self.sounds.stop()
        self._show_sound()

    # ------------------------------------------------------------------------------------------- music
    def _music_wanted(self) -> bool:
        """Whether the music plays now: switched on, the portal shown and in front, and neither the intro nor the
        Portal Tour playing; never without an audio output."""
        return (self.music_on and self.intro is None and self.isVisible() and not self.isMinimized()
                and QApplication.applicationState() == Qt.ApplicationState.ApplicationActive
                and not (self.tour is not None and self.tour.isVisible()) and self.sounds.available())

    def _sync_music(self, *_args) -> None:
        """Play the music or let it wait, as _music_wanted says."""
        if self._music_wanted():
            self.music.play()
        else:
            self.music.pause()

    def _show_music(self) -> None:
        """The Music pill: the user's choice, or No and disabled without an audio output; and the Music track pill:
        Built-in for the portal's own track, Custom for the user's."""
        available = self.sounds.available()
        on = self.music_on and available
        self.music_box.blockSignals(True)
        self.music_box.setChecked(on)
        self.music_box.blockSignals(False)
        self.music_box.set_value("Yes" if on else "No", self.music_tip if available else audio.NO_OUTPUT)
        self.music_box.setEnabled(available)
        value, what = ("Custom", "Your own track. ") if music.current() is not None else \
            ("Built-in", "The portal's own track. ")
        self.track_pill.set_value(value, what + "Click to choose a track of your own, or the portal's again. "
                                  + music.RULES)

    def _set_music(self, on: bool) -> None:
        self.music_on = on
        self.settings.setValue(MUSIC_KEY, on)
        applog.change(f"Music: {on_off(on)}")
        self._show_music()
        self._sync_music()

    def _show_particles(self) -> None:
        """The Particles and Particles II pills: the user's choice, or No and grayed out in a theme without them or
        with a wallpaper, the tooltip saying why. The view's particles follow them."""
        theme, plain = current_theme(), wallpaper.shown() is None
        for pill, look, chosen, tip, show in (
                (self.particles_box, theme.particles, self.particles_on, PARTICLES_TIP, self.big.set_particles),
                (self.drift_box, theme.drift, self.drift_on, DRIFT_TIP, self.big.set_drift)):
            available = look is not None and plain
            on = chosen and available
            pill.blockSignals(True)
            pill.setChecked(on)
            pill.blockSignals(False)
            pill.set_value("Yes" if on else "No", tip if available else PARTICLES_OFF)
            pill.setEnabled(available)
            show(on)

    def _set_particles(self, on: bool) -> None:
        self._choose_particles(on, self.drift_on and not on)

    def _set_drift(self, on: bool) -> None:
        self._choose_particles(self.particles_on and not on, on)

    def _choose_particles(self, particles: bool, drift: bool) -> None:
        """One kind at a time: turning one on turns the other off (owner, 16-12-2026)."""
        self.particles_on, self.drift_on = particles, drift
        self.settings.setValue(PARTICLES_KEY, particles)
        self.settings.setValue(DRIFT_KEY, drift)
        applog.change(f"Particles: {on_off(particles)}, Particles II: {on_off(drift)}")
        self._show_particles()

    def _track_menu(self) -> None:
        self.track_menu().exec(self.track_pill.mapToGlobal(self.track_pill.rect().bottomLeft()))

    def track_menu(self) -> QMenu:
        """The Music track pill's menu: choose a track, or the portal's own (ticked while it is the one)."""
        menu = popups.Menu(self, symbols=False, keep=True)
        menu.addAction("Choose a track…", self.choose_track)
        own = menu.addAction("The portal's track", self.remove_track)
        own.setCheckable(True)
        own.setChecked(music.current() is None)
        own.setEnabled(not own.isChecked())
        return menu

    def choose_track(self) -> None:
        file, _ = QFileDialog.getOpenFileName(self, "Choose a music track", str(Path.home()), music.FILTER)
        if file:
            self.apply_track(Path(file))

    def apply_track(self, path: Path) -> None:
        """*path* as the music's track, played from its start; a warning when it cannot be."""
        try:
            music.choose(path)
        except ValueError as exc:
            MessageBox.warning(self, "This file cannot be the music's track", str(exc))
            return
        except OSError as exc:
            MessageBox.warning(self, "The track could not be saved", str(exc))
            return
        applog.change("Music track: a file of the user's own")
        self._track_changed()

    def remove_track(self) -> None:
        music.remove()
        applog.change("Music track: the portal's own")
        self._track_changed()

    def _track_changed(self) -> None:
        self.music.set_track(music.track())
        self._show_music()
        self._sync_music()

    def start_up(self) -> None:
        """Once the window is shown: the intro over it, with its sound, and the controller; when the intro ends,
        the focus is on the first tile, the welcome plays (not after a skip), and the music starts."""
        self._show_sound()
        self._show_music()
        self.gamepad.start()
        self.started_up = True
        self.intro = Intro(self.big)
        self.intro.finished.connect(self._intro_done)
        self.intro.skipped.connect(self.sounds.stop)
        self.intro.begin()
        self.sounds.play(audio.INTRO)
        self.sounds.prepare(audio.WELCOME)

    def _intro_done(self) -> None:
        intro, self.intro = self.intro, None
        if intro is not None and not intro.was_skipped:
            self.sounds.play(audio.WELCOME)
        self._sync_music()
        self.big.focus_first()
        self.say_failed_update()

    def toggle_keyboard(self) -> None:
        """R3: Windows' touch keyboard shown or hidden; when it cannot be opened, the window says why."""
        try:
            self.keyboard.toggle()
        except keyboard.KeyboardError as exc:
            self._keyboard_problem(str(exc))

    def _keyboard_problem(self, text: str) -> None:
        MessageBox.information(self, "The touch keyboard did not open", text)

    def toggle_settings(self) -> None:
        """The ☰ symbol or the controller's ☰ button: the Settings page, or back to the tiles."""
        self.big.show_settings(not self.big.in_settings())

    def escape(self) -> None:
        """Escape, or B with nothing open: skip the intro while it plays, leave the Settings page, else close the
        portal."""
        if self.intro is not None:
            self.intro.skip()
        elif self.big.in_settings():
            self.big.show_settings(False)               # B on the Settings page goes back to the tiles
        else:
            self.exit_portal()

    def exit_portal(self) -> None:
        """The close symbol, and B or Escape with nothing open: the portal closes."""
        if self.confirm_exit():
            self.exit_confirmed = True
            self.close()

    def confirm_exit(self) -> bool:
        """The exit asks nothing (owner, 12-11-2026: the question on every exit, of 05-11-2026, is gone). Only while a
        download or an install runs it asks, No the default, and says what exiting does to it: the download stops,
        or the installer finishes, unrecorded."""
        if not self.busy():
            return True
        text = ("The download stops." if self.downloading() else
                "The installer finishes, but the portal does not record it.")
        answer = MessageBox.question(self, EXIT_QUESTION, text, YES_NO, MessageBox.Button.No, yes="Exit", no="Stay")
        return answer == MessageBox.Button.Yes

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """The window closed by the desktop (its close button, Alt+F4) closes as Escape, B and the close symbol do:
        at once, or after the question while a download or an install runs; a close of the portal's own (a restart)
        never asks."""
        if event.spontaneous() and not self.exit_confirmed and not self.confirm_exit():
            event.ignore()
            return
        self._close_window(event)

    # ---------------------------------------------------------------------------------------- the tiles
    def _open_tile(self, entry: AppEntry) -> None:
        """A tile pressed: open the app (one with two windows asks which one), or offer to install one that is not
        installed."""
        state = self.state_of(entry)
        if entry.withdrawn or state.busy:
            return
        if not state.installed:
            self.install_from_tile(entry)
            return
        if not entry.launch:
            return
        if len(entry.launch) == 1:
            self.open_app(entry, entry.launch[0][1])
            return
        menu = popups.Menu(self, keep=True)
        for label, command in entry.launch:
            menu.add_icon(state.launch_icon(label), label).setData(("open", entry.tile, command))
        menu.triggered.connect(self._menu_action)
        tile = self.big.tiles[entry.tile]
        menu.exec(tile.mapToGlobal(tile.rect().bottomLeft()))
        menu.deleteLater()

    def install_from_tile(self, entry: AppEntry) -> None:
        """A tile of an app that is not installed: install it after one question; for an app that changes the board
        the board warning is that question."""
        if self.busy() or entry.withdrawn:
            return
        entry = self.app_of(entry)
        if entry.changes_board:
            self.install(entry)
            return
        answer = MessageBox.question(
            self, f"Install {entry.name}?", "The portal refreshes when its installer has ended.", YES_NO,
            MessageBox.Button.Yes, yes="Install", no="Cancel")
        if answer == MessageBox.Button.Yes:
            self._start(entry, "install")

    def tile_menu(self, entry: AppEntry) -> QMenu:
        """A tile's menu, every action on the app: Open (each window of an app with two), Install (Update,
        Reinstall), for every app but check Uninstall, and Shortcut to Desktop (owner, 02-12-2026). What cannot be
        done now is grayed out, as a shortcut that is on the Desktop already."""
        # The actions carry what to do as data and one bound method does it (_menu_action): a lambda over self in
        # a menu that is the window's child would keep the window in a reference cycle.
        state = self.state_of(entry)
        ink = self.palette().color(QPalette.ColorRole.WindowText).name()
        menu = popups.Menu(self, keep=True)
        if entry.launch:
            for label, command in entry.launch:
                action = menu.add_icon(state.launch_icon(label), label if len(entry.launch) > 1 else "Open")
                action.setData(("open", entry.tile, command))
                action.setEnabled(state.opens)
            menu.addSeparator()
        install = menu.add_icon(glyphs.reinstall(RED) if state.reinstall else
                                 glyphs.install(RED if state.update else ink), state.action)
        install.setData(("install", entry.tile, ""))
        install.setToolTip(state.action_tip)
        install.setEnabled(not self.busy() and not entry.withdrawn)
        if not entry.required:                          # check and the quickfixes go with the portal (install.ps1)
            uninstall = menu.add_icon(glyphs.uninstall(ink), "Uninstall")
            uninstall.setData(("uninstall", entry.tile, ""))
            uninstall.setEnabled(state.installed and not self.busy())
        if entry.launch:
            menu.addSeparator()
        for label, command in entry.launch:
            found = desktop_icons.shortcut(entry.name, command) if state.installed else None
            shortcut = menu.add_icon(glyphs.screen(ink), "Shortcut to Desktop" if len(entry.launch) == 1
                                      else f"Shortcut to Desktop: {label}")
            shortcut.setData(("shortcut", entry.tile, command))
            shortcut.setEnabled(found is not None and not (self.desktop / found.name).is_file())
        menu.setToolTipsVisible(True)
        menu.triggered.connect(self._menu_action)
        return menu

    def _menu_action(self, action) -> None:
        """What an entry of a tile's menu, the launch menu or a notice's menu does, from the entry's data."""
        kind, key, command = action.data()
        if kind == "show":                              # a notice's line: the app's key
            self.show_app(key)
            return
        entry = self.states[key].entry
        if kind == "open":
            self.open_app(entry, command)
        elif kind == "install":
            self.install(entry)
        elif kind == "uninstall":
            self.uninstall(entry)
        elif kind == "shortcut":
            self.add_shortcut(entry, command)

    def kept_shortcuts(self) -> tuple[str, ...]:
        """The file names of the shortcuts the user put on the Desktop."""
        return tuple(one.partition("|")[2] for one in self.settings.value(DESKTOP_SHORTCUTS_KEY, [], type=list))

    def add_shortcut(self, entry: AppEntry, command: str) -> None:
        """The app's icon on the Desktop, which the portal then leaves there; a quickfix's tile gets one that opens
        the quickfix."""
        found = desktop_icons.shortcut(entry.name, command)
        if found is None:
            return
        name = found.name
        try:
            desktop_icons.add_shortcut(self.desktop, found, entry.summary)
        except (OSError, RuntimeError) as exc:
            MessageBox.warning(self, "The shortcut could not be made", str(exc))
            return
        applog.change(f"Shortcut to Desktop: {entry.name}")
        kept = self.settings.value(DESKTOP_SHORTCUTS_KEY, [], type=list)
        if f"{entry.key}|{name}" not in kept:
            self.settings.setValue(DESKTOP_SHORTCUTS_KEY, [*kept, f"{entry.key}|{name}"])

    def drop_shortcuts(self, entry: AppEntry) -> None:
        """A removed app's shortcuts: off the Desktop, and forgotten."""
        kept = self.settings.value(DESKTOP_SHORTCUTS_KEY, [], type=list)
        for one in kept:
            key, _, name = one.partition("|")
            if key == entry.key:
                (self.desktop / name).unlink(missing_ok=True)
        self.settings.setValue(DESKTOP_SHORTCUTS_KEY, [one for one in kept if one.partition("|")[0] != entry.key])

    def update_action(self, entry: AppEntry | None) -> bool:
        """Y: the portal's own update while a newer portal is out, else the app's update
        or reinstall (with the board warning for an app that changes the board). False when there is nothing to
        update."""
        if self.update_available():
            self.portal_update_action()
            return True
        state = self.state_of(entry) if entry is not None else None
        if state is None or not (state.update or state.reinstall) or entry.withdrawn:
            return False
        if not state.busy:
            self.install(entry)
        return True

    def _tile_menu(self, entry: AppEntry) -> None:
        tile = self.big.tiles[entry.tile]
        menu = self.tile_menu(entry)
        menu.exec(tile.mapToGlobal(tile.rect().bottomLeft()))
        menu.deleteLater()

    def _focus_changed(self, state) -> None:
        if state == Qt.ApplicationState.ApplicationActive:
            self.active_since = time.monotonic()
        self._sync_music()                              # behind a game or an app the music waits

    def _gamepad_action(self, action: str) -> None:
        """What the controller does reaches the portal as the keys it would press: in a menu or a dialog the keys
        Qt knows, in the view its own moves. Only while the portal's window has the focus, and B only once it has
        had it for a moment (BACK_GRACE_S)."""
        if QApplication.activeWindow() is None:
            return
        if action == "back" and time.monotonic() - self.active_since < BACK_GRACE_S:
            return
        if self.intro is not None:
            self.intro.skip()
            return
        self.sounds.play(audio.ACTION)                  # every controller action (owner, 05-11-2026)
        if action == "keyboard":                        # R3, in a dialog too: where text is typed
            self.toggle_keyboard()
            return
        popup, dialog = QApplication.activePopupWidget(), QApplication.activeModalWidget()
        if popup is not None or dialog is not None:
            target = popup or QApplication.focusWidget() or dialog
            keys = {"up": Qt.Key.Key_Up, "down": Qt.Key.Key_Down, "left": Qt.Key.Key_Left,
                    "right": Qt.Key.Key_Right, "back": Qt.Key.Key_Escape,
                    "accept": Qt.Key.Key_Return if popup is not None else Qt.Key.Key_Space}
            if popup is None and action in ("left", "right") and isinstance(dialog, WallpaperDialog):
                dialog.arrow(action)                    # the picker: the picture before or after
                return
            if popup is None:                           # a dialog's buttons: the focus moves with Tab
                keys.update(up=Qt.Key.Key_Backtab, left=Qt.Key.Key_Backtab, down=Qt.Key.Key_Tab,
                            right=Qt.Key.Key_Tab)
            key = keys.get(action)
            if key is not None and target is not None:
                for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
                    QApplication.sendEvent(target, QKeyEvent(kind, key, Qt.KeyboardModifier.NoModifier))
            return
        self.act(action)

    def _action_key(self) -> None:
        self._key_sound()
        self.act(self.action_shortcuts[self.sender()])

    def _escape_key(self) -> None:
        self._key_sound()
        self.escape()

    def act(self, action: str) -> None:
        """An action in the view, from the controller or from its key (ACTION_KEYS)."""
        if action == "keyboard":
            self.toggle_keyboard()
        elif action in ("up", "down", "left", "right"):
            self.big.move_focus(action)
        elif action == "accept":
            item = self.big.focused_item()
            if item is not None:
                item.click()
            else:
                self.big.focus_first()
        elif action == "menu":
            tile = self.big.focused_tile()
            if tile is not None:
                self._tile_menu(self.states[tile.key].entry)
        elif action == "settings":
            self.toggle_settings()
        elif action == "update":
            tile = self.big.focused_tile()
            self.update_action(self.states[tile.key].entry if tile is not None else None)
        elif action in ("previous", "next"):
            self.big.change_category(-1 if action == "previous" else 1)
        elif action == "back":
            self.escape()

    def remove_withdrawn(self) -> None:
        """A withdrawn app still on the board goes, one at a time, with its own uninstaller (the portal's uninstall,
        without the question): the next one when this one has ended. One that cannot be removed stays listed with
        Uninstall in its menu."""
        if self.busy():
            return
        for entry in self.entries:
            if entry.withdrawn and is_installed(entry) and entry.key not in self._withdrawal_tried:
                self._withdrawal_tried.add(entry.key)
                MessageBox.information(
                    self, f"{entry.name} is withdrawn", "Its release is not available anymore.\n\n"
                    f"{entry.withdrawn}\n\nThe portal removes it now.")
                self._start(entry, "uninstall")
                return

    def install(self, entry: AppEntry) -> None:
        entry = self.app_of(entry)                      # a quickfix's tile installs its app
        if self.busy() or not self._confirm_board_change(entry, f"Install {entry.name}"):
            return
        self._start(entry, "install")

    def uninstall(self, entry: AppEntry) -> None:
        entry = self.app_of(entry)
        if self.busy():
            return
        answer = MessageBox.question(self, f"Uninstall {entry.name}?", "Its own uninstaller removes it.\nIt "
                                     "keeps your settings and results.",
                                     yes="Uninstall", no="Cancel")
        if answer == MessageBox.Button.Yes:
            self._start(entry, "uninstall")

    def install_all(self) -> None:
        """Install all updates: every app the notice names, after one question (with the board warning when one of
        them changes the board), one after the other."""
        self._start_batch([entry for entry, _ in self.marked], "updates", self.updates_button)

    def install_missing(self) -> None:
        """Install all apps: every app of the open category that is not installed yet, the same way (owner,
        26-10-2026); its symbol shows the batch's progress."""
        category = self.shown_category()
        self._start_batch(self.missing(category), "apps", self.apps_button, CATEGORIES.get(category, ""))

    def _start_batch(self, entries: list[AppEntry], what: str, button: SymbolButton, where: str = "") -> None:
        if self.busy() or not entries:
            return
        names = [escape(entry.name) + (f" <b style='color:{ORANGE};'>(changes&nbsp;the&nbsp;board)</b>"
                                       if entry.changes_board else "") for entry in entries]
        # One under the other, and a long list as a sentence: at the size for the couch it is higher than the screen.
        listed = (f"<ul>{''.join(f'<li>{name}</li>' for name in names)}</ul>" if len(names) <= BATCH_LINES
                  else f"<p>{', '.join(names)}.</p>")
        board = [entry.name for entry in entries if entry.changes_board]
        warning = ("<p><b>Some of them change how your BC-250 runs.</b> They change clocks, voltages, unlocked units "
                   "or firmware tables. A wrong setting can make the board unstable or stop it from booting until "
                   "the change is undone. Read their manuals first.</p>") if board else ""
        answer = MessageBox.question(
            self, f"Install these {len(entries)} {what}{f' on {where}' if where else ''}?",
            f"{listed}{warning}<p>They install one after the other. The next one waits until the one before has "
            "ended.</p>", YES_CANCEL, MessageBox.Button.Cancel, yes="Install", rich=True)
        if answer != MessageBox.Button.Yes:
            return
        self.batch, self.batch_size, self.batch_failed = entries, len(entries), []
        self.batch_what, self.batch_button = what, button
        self._next_in_batch()

    def _next_in_batch(self) -> None:
        """The batch's next install; at its end, the ones that failed in one message."""
        if self.batch is None:
            return
        if self.batch:
            self._start(self.batch.pop(0), "install")
            return
        failed, self.batch = self.batch_failed, None
        self.refresh()
        if failed:
            MessageBox.warning(self, f"{len(failed)} of the {self.batch_size} {self.batch_what} did not install",
                               "\n".join(failed) + "\n\nInstall in each tile's menu tries again.")
        self.remove_withdrawn()

    def _start(self, entry: AppEntry, action: str) -> None:
        self._job = (entry, action)
        known = self.records.get(entry.key)
        what = "Uninstall" if action == "uninstall" else "Install" if not is_installed(entry) else \
            "Update" if known and known != entry.tag else "Reinstall"
        applog.action(f"{what}: {entry.name} ({(known if what == 'Uninstall' else entry.tag) or 'version unknown'})")
        self.progress_timer.start()
        self.refresh()
        self.worker.start(lambda: self._prepare(entry, action))

    def _prepare(self, entry: AppEntry, action: str) -> Path | Exception:
        """Worker thread: fetch or stage the app. Returns the folder, or the error to show."""
        try:
            return self.sources.prepare(entry, program=action == "install")
        except (SourceError, OSError) as exc:
            return exc

    def _prepare_failed(self, error: BaseException) -> None:
        """Preparing raised (it is in the portal's log): said as an app that could not be prepared."""
        self._prepared(RuntimeError(failure_text(error)))

    def _prepared(self, result: object) -> None:
        entry, action = self._job or (None, "")
        self._job = None
        self.progress_timer.stop()
        if entry is None:
            return
        if isinstance(result, Exception):
            if self.batch is not None:
                self.batch_failed.append(f"{entry.name}: could not be prepared ({result})")
                applog.result(self.batch_failed[-1], logging.ERROR)
                self._next_in_batch()
                return
            MessageBox.critical(self, f"{entry.name} could not be prepared", str(result))
            self.refresh()
            return
        folder = Path(result)
        commands = entry.install if action == "install" else entry.uninstall
        # A fresh name; PowerShell creates the file when the commands end.
        exit_file = Path(tempfile.gettempdir()) / f"bc250-portal-{entry.key}-{uuid.uuid4().hex}.exit"
        log = exit_file.with_suffix(".log")
        try:
            allow_foreground()                          # an installer that asks Windows for an administrator
            process = launch_hidden(ps_line(folder, commands), exit_file=exit_file, log=log)
        except (RuntimeError, OSError) as exc:
            self.batch = None                           # no PowerShell for the next one either
            log.unlink(missing_ok=True)
            MessageBox.critical(self, "The installer could not be started", f"{exc}\n\n"
                                 f"Run it by hand instead, in PowerShell:\n{ps_line(folder, commands)}")
            self.refresh()
            return
        self.pending = Pending(entry, action, exit_file, entry.tag, log, process)
        self.poll.start()
        self.refresh()

    def _check_pending(self) -> None:
        pending = self.pending
        if pending is None:
            self.poll.stop()
            return
        ended = pending.process.poll() if pending.process is not None else None
        if pending.process is not None and ended is None:
            return                                      # still running
        try:
            status = pending.exit_file.read_text(encoding="utf-8").strip()
        except OSError:
            if ended is None:
                return                                  # still running
            status = str(ended or "?")                  # ended by something else: it wrote no file
        self.poll.stop()
        self.pending = None
        lines = last_lines(pending.log) if status != "0" else ""
        for path in (pending.exit_file, pending.log):
            self._drop(path)
        entry = pending.entry
        ok = status == "0"
        applog.result(f"{entry.name}: the {pending.action} {'is done' if ok else 'failed'}, "
                      f"exit status {status or '?'}{': ' + ' / '.join(lines.splitlines()) if lines else ''}",
                      logging.INFO if ok else logging.ERROR)
        if ok and pending.action == "install":
            self.records.set(entry.key, pending.tag)
            self.sources.prune(entry)                   # an update: the previous release's folder goes
            if not self.icons_box.isChecked():          # the installer put its icon on the Desktop
                desktop_icons.remove(self.desktop, self.menu, self.kept_shortcuts())
        elif ok:
            self.records.remove(entry.key)
            self.sources.forget(entry)
            self.drop_shortcuts(entry)
        if self.batch is not None:
            if not ok:
                self.batch_failed.append(f"{entry.name}: exit status {status or '?'}" + (
                    "\n" + "\n".join(lines.splitlines()[-2:]) if lines else ""))
            self._next_in_batch()
            return
        self.refresh()
        if not ok:
            MessageBox.warning(self, f"{entry.name}: the {pending.action} failed", f"{lines}\n\nIt ended with "
                               f"exit status {status or '?'}.".strip())
        self.remove_withdrawn()                         # the next withdrawn app, if any

    @staticmethod
    def _drop(path: Path) -> None:
        """An installer's exit file or log goes; one that is still written to stays, in Windows' Temp folder."""
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass

    def _on_refresh(self) -> None:
        if self.pending is not None:
            rest = f" The rest of the batch ({len(self.batch)}) is not installed then." if self.batch else ""
            answer = MessageBox.question(
                self, f"Stop waiting for the {self.pending.action}?", f"The {self.pending.action} of "
                f"{self.pending.entry.name} has not ended yet. The portal does not record it when you stop "
                f"waiting.{rest}", yes="Stop waiting", no="Wait")
            if answer == MessageBox.Button.Yes:
                self.cancel_pending()
                return
        self.refresh()

    def cancel_pending(self) -> None:
        """Stop waiting for an installer that does not end, and for the rest of a batch."""
        self.batch = None
        if self.pending is not None:
            for path in (self.pending.exit_file, self.pending.log):
                self._drop(path)
            self.pending = None
            self.poll.stop()
        self.refresh()

    def open_app(self, entry: AppEntry, command: str) -> None:
        """Start the app. One that runs already gets its window to the front (owner, 05-11-2026): its second start
        asks it to show itself, and the portal, the app in front, lets it take the front (core's allow_foreground):
        Windows leaves a window started from the background behind."""
        argv = desktop_icons.launch_argv(command)
        running = self.started.get(command)
        if not (running is not None and running.poll() is None) and \
                not self._confirm_board_change(entry, f"Open {entry.name}"):
            return
        applog.action(f"Open: {entry.name}")
        allow_foreground()
        try:
            process = subprocess.Popen(argv, start_new_session=True, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as exc:
            MessageBox.critical(self, f"{entry.name} could not be started", str(exc))
            return
        if running is None or running.poll() is not None:
            self.started[command] = process             # the app's own process: its launcher execs it
            applog.result(f"{entry.name} started.")
        else:
            applog.result(f"{entry.name} runs already. Its window comes to the front.")

    def dashboard_launcher(self) -> Path | None:
        """Nexus Dashboard's Start-menu entry; None when it is not installed."""
        launcher = start_menu() / f"{DASHBOARD_NAME}.lnk"
        return launcher if launcher.is_file() else None

    def show_dashboard(self) -> None:
        """The Development tab's tile: gray, and its tooltip says how to install it, while the entry is missing."""
        found = self.dashboard_launcher() is not None
        self.big.set_dashboard(found, DASHBOARD_FOUND if found else DASHBOARD_MISSING)

    def open_dashboard(self) -> None:
        """The Development tab's tile pressed: start Nexus Dashboard through its Start-menu entry, as Windows opens
        it (core's open_path), and let its window take the front (core's allow_foreground). Without the entry, say
        how to install it."""
        launcher = self.dashboard_launcher()
        applog.action(f"Open: {DASHBOARD_NAME}")
        if launcher is None:
            self.show_dashboard()
            MessageBox.information(self, f"{DASHBOARD_NAME} is missing", DASHBOARD_MISSING)
            return
        allow_foreground()
        if not self.open_target(launcher):
            MessageBox.critical(self, f"{DASHBOARD_NAME} could not be started", private(launcher))

    def _shortcut_clicked(self) -> None:
        self.open_shortcut(self.shortcuts[self.sender()])

    def open_shortcut(self, which: str) -> None:
        """A shortcut's symbol pressed: start its program. One whose program is missing says what is needed."""
        name, find = SHORTCUTS[which]
        applog.action(f"Open: {name}")
        try:
            start = find()
        except shortcuts.Missing as exc:
            MessageBox.information(self, f"{name} did not open", str(exc))
            return
        if not self.start_shortcut(start):
            MessageBox.critical(self, f"{name} could not be started", start.line())

    def open_weather(self) -> None:
        """A click on the weather: the place's forecast at yr.no in Brave Browser, or what is needed for it."""
        if self.place is None:
            return
        applog.action("Open: the weather's forecast")
        try:
            start = shortcuts.weather(self.place.latitude, self.place.longitude)
        except shortcuts.Missing as exc:
            MessageBox.information(self, "The weather did not open", str(exc))
            return
        if not self.start_shortcut(start):
            # not start.line(): its address holds the place, and a message is in the log
            MessageBox.critical(self, "The weather could not be opened", "Brave Browser did not start.")

    def start_shortcut(self, start: shortcuts.Start) -> bool:
        """A program started with its arguments, or a folder, an address or a page of Settings opened as Windows
        opens it (core's open_path); False when it could not be."""
        return self.open_target(start.target) if start.target else self.launch(list(start.argv))

    def _close_window(self, event) -> None:
        if self.intro is not None:
            self.intro.skip()
        QApplication.instance().removeEventFilter(self)
        self.gamepad.stop()
        if self.tray is not None:
            self.tray.hide()
        self.weather_timer.stop()
        self.weather_job.stop(2000)
        self.sounds.stop()
        self.started_up = False
        self.music.stop()
        self.worker.stop(2000)
        self.portal_checker.stop(2000)
        self.portal_fetcher.stop(2000)
        super().closeEvent(event)
