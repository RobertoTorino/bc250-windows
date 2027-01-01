# SPDX-License-Identifier: GPL-3.0-or-later
"""The idle watch (python -m controller --idle-watch): a controller on Bluetooth that nobody uses is switched off,
as a PS5 switches its controllers off. Windows leaves it connected, and it drains its battery in a few hours.

The shortcut install.ps1 puts in the Startup folder starts it at sign-in. It runs without a window, also with the
app's window closed. It reads each Bluetooth controller's input reports beside Steam and games (hid.py), and a
controller whose buttons, sticks and triggers were at rest for the minutes chosen in the window is switched off by
ending its Bluetooth connection (bluetooth.disconnect, what Turn Bluetooth off in the window does). The motion
sensors are not looked at: a controller lying on a table is not in use. One on the USB cable is left alone: the
cable powers it.

While Steam runs a game, nothing is switched off: a game does not always pick a controller up again that went away
and came back. Steam names the game it runs in its registry key (HKCU\\Software\\Valve\\Steam, RunningAppID; only
read), 0 while none runs. The wait starts over when the game ends.

What the watch does goes to the app's log, and so to Logwatch Manager: that it started, each controller that came
and whether it answered the question for its full reports, each one that left or stopped answering with the reports
it had sent, and each one switched off. A controller is named by its model, never by its device ID.

When each controller was last used goes to a small file in the app's folder, for the window's countdown. The
controllers are named there by a hash of their device ID, which holds the Bluetooth address."""

from __future__ import annotations

import hashlib
import json
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

from bc250_core import applog, dualsense as controller, hid

from . import bluetooth, inputs

CHOICES = (0, 10, 30, 60)           # minutes, as a PS5 offers them; 0 is Off
DEFAULT_MINUTES = 10
STICK = 0.25                        # off the middle by more than this is a stick in use, not its drift
TRIGGER = 0.1
PERIOD = 0.2                        # how often the watched controllers are asked whether they were used
SAVE = 5.0                          # the last-used times go to the state file at most this often
LOOK = 2.0                          # how often Windows is asked for the controllers, and the pause while none is there
RETRY = 10.0                        # the pause after a step that failed
MESSAGE_MS = 10_000                 # how long Windows shows the message
STEAM_KEY, RUNNING_APP = r"Software\Valve\Steam", "RunningAppID"


def active(reading: inputs.Reading) -> bool:
    return (bool(reading.pressed) or any(abs(value) > STICK for value in reading.sticks)
            or any(value > TRIGGER for value in reading.triggers))


def state_path() -> Path:
    """Where the watch keeps when each controller was last used, for the window's countdown: in the app's folder."""
    from bc250_core import platform

    from . import APP_ID
    return platform.app_data(APP_ID) / "idle.json"


def key(node: str) -> str:
    """A controller's name in the state file: a hash, since its device ID holds its Bluetooth address."""
    return hashlib.sha256(node.encode()).hexdigest()[:16]


def read_state(path: Path) -> dict[str, float]:
    """key(node) -> when it was last used (time.monotonic(), the same clock in every process); {} without the
    file."""
    try:
        data = json.loads(path.read_text())
        return {str(node): float(last) for node, last in data.get("last_used", {}).items()}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def running_app() -> int:
    """The game Steam runs, as its registry key names it; 0 when none, without Steam and off Windows."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STEAM_KEY) as steam:
            return int(winreg.QueryValueEx(steam, RUNNING_APP)[0])
    except (ImportError, OSError, ValueError, TypeError):
        return 0


def game_running(read: Callable[[], int] = running_app) -> bool:
    return bool(read())


def _lock():
    from bc250_core import instance
    from PyQt6.QtCore import QLockFile

    from . import APP_ID
    lock = QLockFile(instance.lock_path(instance.server_name(f"{APP_ID}-idle")))
    lock.setStaleLockTime(0)                                    # stale only when its process is gone
    return lock


def hold():
    """The watch's lock, held while it runs; None when another watch of this user holds it."""
    lock = _lock()
    return lock if lock.tryLock(0) else None


def running() -> bool:
    """Whether the watch runs: its lock is held."""
    lock = _lock()
    if lock.tryLock(0):
        lock.unlock()
        return False
    return True


class Reports:
    """A controller's input reports, read in a thread of its own: whether any report since the last question shows
    the controller in use."""

    def __init__(self, info: hid.Info, open_device=hid.Device):
        self.device = open_device(info)
        self.problem = ""                   # why the question for the full reports got no answer
        try:
            controller.read_info(self.device)       # on Bluetooth it turns on the full input reports
        except (OSError, ValueError) as error:
            self.problem = f"{type(error).__name__}: {error}"
        self.used = False
        self.failed = False                 # the controller left
        self.error = ""                     # why the reading stopped
        self.count, self.last = 0, 0.0      # the reports read, and when the last one came: for the log
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while self._running:
            try:
                data = self.device.read(inputs.READ_MS)
            except OSError as error:
                self.error = str(error)
                self.failed = True
                return
            if data:
                self.count, self.last = self.count + 1, time.monotonic()
            reading = inputs.parse(data) if data else None
            if reading is not None and active(reading):
                self.used = True

    def in_use(self) -> bool:
        if self.failed:
            raise OSError("The controller left")
        used, self.used = self.used, False
        return used

    def summary(self) -> str:
        """For the log: how many reports came, and how long ago the last one."""
        if not self.count:
            return "It sent no report."
        return f"It sent {self.count} reports, the last {time.monotonic() - self.last:.1f} s ago."

    def close(self) -> None:
        if self._running:
            self._running = False
            self._thread.join(2 * inputs.READ_MS / 1000)
            self.device.close()


class Watcher:
    """The controllers on Bluetooth and when each was last used. step() is one look: call it every PERIOD."""

    def __init__(self, minutes: Callable[[], int], find=controller.find, open_reports=Reports,
                 address=bluetooth.address, disconnect=bluetooth.disconnect, clock=time.monotonic, log=print,
                 notify: Callable[[str, str], bool] = lambda summary, body: False, state: Path | None = None,
                 game=game_running):
        self.minutes, self.find, self.open_reports = minutes, find, open_reports
        self.address, self.disconnect, self.clock, self.log, self.notify = address, disconnect, clock, log, notify
        self.game = game
        self.in_game = False                                    # Steam runs a game: nothing goes off
        self.watched: dict[str, tuple[object, float]] = {}      # node -> (its reports, last used)
        self.present: dict[str, controller.Controller] = {}
        self.names: dict[str, str] = {}                         # node -> its model, for the log when it left
        self.refused: set[str] = set()                          # could not be opened: said once in the log
        self.looked = float("-inf")
        self.state, self.saved, self.saved_at = state, None, float("-inf")

    def step(self) -> None:
        now = self.clock()
        limit = self.minutes() * 60
        if not limit:                       # Off: nothing is read
            if self.watched:
                self.log("Off when unused is set to Never. The app watches no controller.")
            self.close()
            self._save(now)
            return
        if now - self.looked >= LOOK:
            self.looked = now
            self.present = {found.node: found for found in self.find() if found.bus == "bluetooth"}
            for node in list(self.watched):
                if node not in self.present:
                    reports = self.watched.pop(node)[0]
                    self.log(f"{self.names.pop(node, 'A controller')} on Bluetooth left. {reports.summary()}")
                    reports.close()
            self.refused &= set(self.present)
            in_game = bool(self.present) and self.game()        # looked for only while a controller is there
            if in_game != self.in_game:
                self.log("Steam runs a game. The controllers stay on." if in_game else
                         "The game ended. The wait of each controller starts over.")
            self.in_game = in_game
        for node, found in self.present.items():
            if node not in self.watched:
                try:
                    self.watched[node] = (self.open_reports(found.info), now)
                except OSError as error:
                    if node not in self.refused:
                        self.refused.add(node)
                        self.log(f"{found.name} on Bluetooth came, but it could not be opened: {error}")
                    continue
                self.refused.discard(node)
                self.names[node] = found.name
                problem = self.watched[node][0].problem
                self.log(f"{found.name} on Bluetooth came and is watched."
                         + (f" It did not answer the question for its full reports: {problem}" if problem else ""))
            reports, last = self.watched[node]
            try:
                if reports.in_use() or self.in_game:                # a game runs: as good as in use
                    last = now
            except OSError:                 # it left between the look and the read
                reports = self.watched.pop(node)[0]
                self.log(f"{found.name} on Bluetooth stopped answering: {reports.error or 'no reason given'}. "
                         f"{reports.summary()}")
                reports.close()
                self.looked = float("-inf")
                continue
            if limit and now - last >= limit:
                name = found.name
                address = self.address(node)
                problem = self.disconnect(address) if address else "Windows did not give its Bluetooth address."
                minutes = self.minutes()
                self.log(f"{name} on Bluetooth was not used for {minutes} minutes. "
                         + (f"It could not be switched off. {problem}" if problem else "It is switched off."))
                if problem:
                    self.notify(f"{name} not switched off", f"It was not used for {minutes} minutes, but "
                                f"switching it off failed. {problem} Hold the PS button for 10 seconds to switch it "
                                "off.")
                else:
                    self.notify(f"{name} switched off", f"Not used for {minutes} minutes. Press the PS button "
                                "to switch it on again.")
                last = now                  # if it stayed, the next try comes after another full wait
            self.watched[node] = (reports, last)
        self._save(now)

    def _save(self, now: float) -> None:
        """The last-used times for the window: when a controller came or went at once, else at most every SAVE."""
        if self.state is None:
            return
        last_used = {key(node): last for node, (_reports, last) in self.watched.items()}
        if last_used == self.saved or (self.saved is not None and set(last_used) == set(self.saved)
                                       and now - self.saved_at < SAVE):
            return
        try:
            self.state.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.state.with_suffix(".tmp")
            temporary.write_text(json.dumps({"last_used": last_used}))
            temporary.replace(self.state)
        except OSError:
            return
        self.saved, self.saved_at = last_used, now

    def close(self) -> None:
        for reports, _last in self.watched.values():
            reports.close()
        self.watched.clear()


def minutes_setting() -> Callable[[], int]:
    """The minutes chosen in the window, read again each time: the window may change them while the watch runs."""
    from . import INFO
    from .settings import ControlSettings
    settings = ControlSettings(INFO)

    def minutes() -> int:
        settings.sync()
        value = settings.get("idle_minutes")
        return value if value in CHOICES else DEFAULT_MINUTES
    return minutes


def next_step(watcher: Watcher) -> float:
    """One step of the watch, and the seconds until the next. One that fails goes to the app's log and is tried again:
    nothing on Windows starts the watch again before the next sign-in."""
    try:
        watcher.step()
    except Exception as error:  # noqa: BLE001 (the watch goes on)
        applog.once(f"The idle watch could not look at the controllers. {type(error).__name__}: {error}")
        return RETRY
    return PERIOD if watcher.watched else LOOK


def run() -> int:
    """The process the Startup shortcut starts: one per user, no window, until sign-out. What it did goes to the
    app's log, and a message from an icon in the notification area says which controller went off."""
    from PyQt6.QtCore import QTimer
    from PyQt6.QtGui import QIcon
    from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

    from . import APP_NAME, INFO, LOGO_PATH
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    lock = hold()
    if lock is None:
        return 0                                                # it runs already: one watch per user
    applog.setup(INFO.app_id, private=True)
    tray = QSystemTrayIcon(QIcon(str(LOGO_PATH)))
    tray.setToolTip(APP_NAME)
    hide = QTimer(singleShot=True)
    hide.timeout.connect(tray.hide)

    def notify(summary: str, body: str) -> bool:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return False
        tray.show()
        tray.showMessage(summary, body, tray.icon(), MESSAGE_MS)
        hide.start(2 * MESSAGE_MS)                              # the icon is only there for the message
        return True

    minutes, log = minutes_setting(), applog.logger(INFO.app_id).info
    log("The idle watch started. " + (f"It switches off a controller on Bluetooth after {minutes()} minutes "
                                       "without use." if minutes() else "Off when unused is set to Never."))
    watcher = Watcher(minutes, log=log, notify=notify, state=state_path())
    timer = QTimer(singleShot=True)

    def step() -> None:
        timer.start(round(next_step(watcher) * 1000))
    timer.timeout.connect(step)
    step()
    try:
        return app.exec()
    finally:
        watcher.close()
        state_path().unlink(missing_ok=True)
        lock.unlock()
        log("The idle watch ended.")
