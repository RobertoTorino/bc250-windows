# SPDX-License-Identifier: GPL-3.0-or-later
"""The part of the app that talks to the TV. The GPU driver lets only an administrator send, so the window starts one copy
of the app as administrator, and Windows asks once. That copy takes the words of bus.WORDS from the window, and nothing
else. It ends when the window closes, and switches CEC off.

They talk over a pipe with a new name each time, which the window makes and only its own user can open. Each word is a
line, and each answer is a line of JSON."""

from __future__ import annotations

import json
import re
import secrets
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtNetwork import QLocalServer, QLocalSocket

from bc250_core import elevated

from . import ROOT
from .bus import WORDS, Bus, Trouble
from .driver import Driver

NAME = re.compile(r"win-cec-[0-9a-f]{32}")
DONE, NO_WINDOW = 0, 3                  # the exit codes
CONNECT_MS = 5000
QUIET_MS = 500                          # between two looks at what the TV asks, while the window is open


def serve(name: str, open_driver: Callable[[], object] = Driver) -> int:
    """The elevated copy: answers the window until it closes."""
    socket = QLocalSocket()
    if not NAME.fullmatch(name):
        return NO_WINDOW
    socket.connectToServer(name)
    if not socket.waitForConnected(CONNECT_MS):
        return NO_WINDOW
    bus = driver = None
    try:
        while socket.state() == QLocalSocket.LocalSocketState.ConnectedState:
            if not socket.canReadLine() and not socket.waitForReadyRead(QUIET_MS):
                if bus is not None and bus.place:
                    _quietly(lambda: [None for _ in range(8) if bus.listen()])
                continue
            while socket.canReadLine():
                word = bytes(socket.readLine()).decode("ascii", "replace").strip()
                reply = {"word": word if word in WORDS else "", "power": None, "why": ""}
                try:
                    if bus is None:
                        driver = open_driver()
                        bus = Bus(driver)
                    reply["power"] = bus.do(word)
                except (Trouble, OSError) as error:
                    reply["why"] = str(error)
                socket.write(json.dumps(reply).encode() + b"\n")
                socket.waitForBytesWritten(CONNECT_MS)
    finally:
        if driver is not None:
            if bus.place:
                _quietly(bus.leave)
            driver.close()
    return DONE


def _quietly(do: Callable[[], object]) -> None:
    """What the TV asks between two words, and the goodbye: nobody waits for them, so a fault there is no news."""
    try:
        do()
    except OSError:
        pass


class Link(QObject):
    """The window's end. say() starts the helper when it does not run, and Windows then asks for permission."""

    answered = pyqtSignal(str, object, str)     # the word, the TV's power or None, why it failed
    lost = pyqtSignal(str, bool)                # why there is no helper, and whether the user said no

    def __init__(self, parent: QObject | None = None, launch=elevated.ElevatedProcess, root: Path = ROOT) -> None:
        super().__init__(parent)
        self._root, self._waiting, self._socket = root, [], None
        self._server = QLocalServer(self)
        self._server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self._server.newConnection.connect(self._connected)
        self.runner = elevated.Runner(self, launch)
        self.runner.declined.connect(lambda: self._lose("You did not give Windows permission.", True))
        self.runner.failed.connect(lambda why: self._lose(
            f"Windows did not start the part of the app that talks to the TV: {why}.", False))
        self.runner.ended.connect(lambda _code: self._lose("The part of the app that talks to the TV stopped.", False))

    @property
    def ready(self) -> bool:
        return self._socket is not None

    def say(self, word: str) -> None:
        if self.ready:
            self._socket.write(f"{word}\n".encode())
            return
        if word not in self._waiting:
            self._waiting.append(word)
        if not self.runner.busy:
            name = f"win-cec-{secrets.token_hex(16)}"
            self._server.close()
            if not self._server.listen(name):
                self._lose("Windows did not open a pipe to the part of the app that talks to the TV.", False)
                return
            self.runner.start(elevated.command("hdmi_cec", self._root, "--helper", name))

    def _connected(self) -> None:
        self._socket = self._server.nextPendingConnection()
        self._server.close()                                # one helper, and nobody after it
        self._socket.readyRead.connect(self._read)
        self._socket.disconnected.connect(self._gone)
        waiting, self._waiting = self._waiting, []
        for word in waiting:
            self.say(word)

    def _read(self) -> None:
        while self._socket is not None and self._socket.canReadLine():
            reply = json.loads(bytes(self._socket.readLine()))
            self.answered.emit(reply["word"], reply["power"], reply["why"])

    def _gone(self) -> None:
        if self._socket is not None:
            self._socket.deleteLater()
            self._socket = None

    def _lose(self, why: str, declined: bool) -> None:
        self._waiting = []
        self._server.close()
        self._gone()
        self.lost.emit(why, declined)

    def close(self) -> None:
        """The helper sees the pipe close, switches CEC off and ends."""
        self._server.close()
        if self._socket is not None:
            self._socket.disconnectFromServer()
            self._socket = None
