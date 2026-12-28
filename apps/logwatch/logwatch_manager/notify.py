# SPDX-License-Identifier: GPL-3.0-or-later
"""--notify: the message about a CRITICAL line, started by the service in the user's session. It waits until no game or
other program is full screen, shows one message, and ends. On top of the portal and the suite's own apps it is a message
of our own (on_top.py), else one of Windows. Without a CRITICAL line that is new it shows nothing.

--failed: the message that the service itself failed, started by a task of Windows (control.py): with the number of the
event when the service failed, and without one a minute after the user signed in. Then it only speaks up when the service
does not run."""

from __future__ import annotations

import ctypes
import sys
import time
from collections.abc import Callable

from PyQt6.QtCore import QTimer

from bc250_core import applog, instance, notify as shown
from bc250_core.app import create_app, exec_app
from bc250_core.settings import open_settings

from . import APP_NAME, INFO, LOGO_PATH, control, on_top, options, places, store
from .records import CRITICAL, SERVICE, Record

TOLD = "told"                           # in the settings: the time of the last line there was a message about
LOOK, SHOWN = 5000, 12000               # ms between two looks at the screen, and how long the message has
BUSY = (2, 3, 4)                        # QUNS_BUSY, _RUNNING_D3D_FULL_SCREEN and _PRESENTATION_MODE


def full_screen() -> bool:
    if sys.platform != "win32":
        return False
    state = ctypes.c_int()
    return ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0 and state.value in BUSY


def busy() -> bool:
    """Something is full screen that a message would disturb."""
    return full_screen() and not on_top.ours_in_front()


def tell(title: str, text: str) -> str:
    """The message, and where it was shown, for the log."""
    if full_screen():
        on_top.show(title, text)
        QTimer.singleShot(SHOWN, on_top.hide)
        return "on top"
    shown.notify(APP_NAME, title, text, LOGO_PATH)
    return "by Windows"


def news(settings, findings: Callable[[], list[Record]]) -> list[Record]:
    """The CRITICAL lines there was no message about yet, the newest first."""
    told = settings.value(TOLD, 0.0, type=float)
    return [r for r in findings() if r.level == CRITICAL and r.time > told]


def main() -> int:
    app = create_app(INFO)
    if instance.already_running(INFO.app_id + "-notify"):       # one is waiting already, and tells about this line too
        return 0
    settings, log = open_settings(INFO), applog.logger(INFO.app_id)

    def look() -> None:
        if busy():
            QTimer.singleShot(LOOK, look)
            return
        found = news(settings, lambda: store.findings(places.days()))
        if not found or not options.from_values(settings_values(settings)).notify:
            app.quit()
            return
        settings.setValue(TOLD, found[0].time)
        settings.sync()
        more = f" And {len(found) - 1} more." if len(found) > 1 else ""
        log.info("A message about a CRITICAL line, shown %s.", tell(found[0].name, found[0].finding + "." + more))
        QTimer.singleShot(SHOWN, app.quit)
    QTimer.singleShot(0, look)
    return exec_app(app)


AGAIN, STOPPED, END = "again", "stopped", "end"
TEXTS = {AGAIN: "It failed and was started again. Some lines can be missing.",
         STOPPED: "It does not run. Nothing is recorded now."}
DOWN, STEADY = 15, 12                   # looks: Windows waits up to a minute before a start, and it can fail once more
QUIET = 3600                            # s before the same message comes again


class Watch:
    """What to say about the service, look by look."""

    def __init__(self, event: bool) -> None:
        self.event, self.told = event, False    # it failed, or somebody signed in
        self.down = self.steady = 0

    def look(self, state: int | None, busy: bool) -> str:
        """AGAIN or STOPPED to say it, END when there is nothing more to say, "" to look again."""
        if state is None:                       # turned off by the user
            return END
        if state == control.RUNNING:
            self.down, self.steady = 0, self.steady + 1
            if self.event and not self.told:
                self.told = not busy
                return "" if busy else AGAIN
            return "" if self.event and self.steady < STEADY else END
        self.down, self.steady = self.down + 1, 0
        return "" if self.down < DOWN or busy else STOPPED


def is_news(settings, what: str, now: float) -> bool:
    """Whether *what* was not said in the last hour. It counts as said from now on."""
    if 0 <= now - settings.value(f"failed_{what}", 0.0, type=float) < QUIET:
        return False
    settings.setValue(f"failed_{what}", now)
    settings.sync()
    return True


def failed(given: list[str]) -> int:
    app = create_app(INFO)
    if instance.already_running(INFO.app_id + "-failed"):
        return 0
    settings, log = open_settings(INFO), applog.logger(INFO.app_id)
    watch = Watch(bool(given) and given[0].isdigit())

    def look() -> None:
        what = watch.look(control.state(), busy())
        if what in TEXTS and options.from_values(settings_values(settings)).notify and is_news(settings, what, time.time()):
            log.log(30 if what == AGAIN else 40, "%s: %s Shown %s.", SERVICE, TEXTS[what], tell(SERVICE, TEXTS[what]))
        if what in (STOPPED, END):
            QTimer.singleShot(SHOWN if what == STOPPED else 0, app.quit)
        else:
            QTimer.singleShot(LOOK, look)
    QTimer.singleShot(0, look)
    return exec_app(app)


def settings_values(settings) -> dict[str, str]:
    """Qt's settings as the service reads them from the file."""
    return {key: str(settings.value(key)) for key in settings.allKeys()}
