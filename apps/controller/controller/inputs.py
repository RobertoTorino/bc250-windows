# SPDX-License-Identifier: GPL-3.0-or-later
"""The controller's input reports, read beside Steam and games (Windows passes every input report to every program that
has the controller open), for the drawing to show what is pressed and for the battery. Core's dualsense.py reads what
a report holds."""

from __future__ import annotations

import threading

from bc250_core import hid
from bc250_core.dualsense import Battery, Reading, parse

READ_MS = 100                       # a read waits this long, so that closing never waits longer


class Reader:
    """The controller opened for its input reports, read in a thread of its own: read() gives the newest reading
    since the last call, or None when none came. The window asks it about 30 times a second. The battery is the
    latest one a report gave."""

    def __init__(self, info: hid.Info, open_device=hid.Device):
        self.device = open_device(info)
        self.count = 0                      # input reports read: the window's report rate
        self.battery: Battery | None = None
        self.failed = False                 # the controller left
        self._newest: Reading | None = None
        self._lock = threading.Lock()
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while self._running:
            try:
                data = self.device.read(READ_MS)
            except OSError:
                self.failed = True
                return
            if not data:
                continue
            reading = parse(data)
            with self._lock:
                self.count += 1
                if reading is not None:
                    self._newest = reading
                    self.battery = reading.battery or self.battery

    def read(self) -> Reading | None:
        if self.failed:
            raise OSError("The controller left")
        with self._lock:
            newest, self._newest = self._newest, None
        return newest

    def close(self) -> None:
        if self._running:
            self._running = False
            self._thread.join(2 * READ_MS / 1000)
            self.device.close()
