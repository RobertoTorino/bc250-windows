# SPDX-License-Identifier: GPL-3.0-or-later
"""The board on the HDMI-CEC bus: its address, the six things it asks the TV, and what it answers the TV. The messages are
the ones BC-250 CEC Manager sends on Bazzite."""

from __future__ import annotations

import time
from collections.abc import Callable

from . import driver

TV, EVERYONE = 0, 15
PLACES = (4, 8, 11)                     # the addresses of a playback device
ALWAYS = 1 << EVERYONE                  # the cable's chip refuses a mask without it (31-12-2026)
NAME = b"BC-250"                        # what the TV shows for the board
VIEW_ON, STANDBY, PRESSED, RELEASED, REFUSED = 0x04, 0x36, 0x44, 0x45, 0x00
GIVE_NAME, SET_NAME, ACTIVE_SOURCE, GIVE_ADDRESS, ADDRESS = 0x46, 0x47, 0x82, 0x83, 0x84
WHO_IS_SOURCE, GIVE_POWER, POWER, VERSION, GIVE_VERSION = 0x85, 0x8F, 0x90, 0x9E, 0x9F
PLAYBACK, CEC_1_4, UNKNOWN = 4, 5, 0    # a device type, a version, a reason to refuse
KEYS = {"up": 0x41, "down": 0x42, "mute": 0x43}
WORDS = ("ask", "on", "standby", "switch", *KEYS)
TRIES = 3
WAIT = 1.5                              # seconds for the TV's answer


class Trouble(Exception):
    """Why the TV was not reached, for the user."""


class Bus:
    def __init__(self, call: Callable[..., driver.Reply], clock=time.monotonic, sleep=time.sleep) -> None:
        self.call, self.clock, self.sleep = call, clock, sleep
        self.place = self.physical = 0
        self.power: int | None = None       # the TV's last answer: 0 on, 1 standby, 2 turning on, 3 turning off
        self.source = False                 # the TV was switched to this board

    # --- The address --------------------------------------------------------------------------------------------

    def join(self) -> None:
        """Switches CEC on and takes an address, unless both still count. The driver forgets them when the TV goes away."""
        now = self.call(driver.INFO)
        if not now.flags & driver.CONNECTED:
            raise Trouble("The board sees no TV. The TV may have no power, or the cable may be unplugged.")
        if not now.flags & driver.SUPPORTED:
            raise Trouble("The DP-to-HDMI cable does not pass HDMI-CEC on.")
        if not now.flags & driver.ADDRESS:
            raise Trouble("The TV does not say which input the board is on.")
        if self.place and now.flags & driver.ENABLED and now.physical == self.physical:
            return
        self.place, self.physical, self.source = 0, now.physical, False
        self._config(ALWAYS)
        for place in PLACES:
            if self.call(driver.SEND, message=bytes([place << 4 | place]), tries=1).sent == driver.NOBODY:
                break
        else:
            raise Trouble("No address is free on the HDMI-CEC bus.")
        self._config(ALWAYS | 1 << place)
        self.place = place
        self.tell(EVERYONE, ADDRESS, *self._where(), PLAYBACK)

    def _config(self, mask: int) -> None:
        reply = self.call(driver.CONFIG, mask=mask, enable=True)
        if reply.status == driver.NOT_ADMIN:
            raise Trouble("The GPU driver lets only an administrator send to the TV.")
        if reply.status:
            raise Trouble(f"The GPU driver did not turn on HDMI-CEC (0x{reply.error:08X}).")

    def _where(self) -> tuple[int, int]:
        return self.physical >> 8, self.physical & 0xFF

    def leave(self) -> None:
        """CEC off again. The driver says it failed, because it then writes a mask the cable's chip refuses, but by that time
        CEC is off."""
        self.call(driver.CONFIG)

    # --- The messages -------------------------------------------------------------------------------------------

    def tell(self, to: int, *message: int) -> bool:
        """Sends one message. Whether it was taken."""
        reply = self.call(driver.SEND, message=bytes([self.place << 4 | to, *message]), tries=TRIES)
        return reply.status == 0 and reply.sent == driver.SENT

    def tell_tv(self, *message: int) -> None:
        if not self.tell(TV, *message):
            raise Trouble("The TV does not answer. Check whether HDMI-CEC is on in its settings.")

    def listen(self) -> bool:
        """Takes one message that came in, and answers it. Whether there was one."""
        message = self.call(driver.RECEIVE).message
        if len(message) < 2:                                # nothing, or a poll
            return bool(message)
        sender, to, what = message[0] >> 4, message[0] & 15, message[1]
        if sender == TV and what == POWER and len(message) > 2:
            self.power = message[2]
        elif what == WHO_IS_SOURCE and self.source:
            self.tell(EVERYONE, ACTIVE_SOURCE, *self._where())
        elif what == ACTIVE_SOURCE:
            self.source = False                             # another device is shown now
        elif to == self.place and to != EVERYONE:
            self._answer(sender, what)
        return True

    def _answer(self, to: int, what: int) -> None:
        if what == GIVE_NAME:
            self.tell(to, SET_NAME, *NAME)
        elif what == GIVE_ADDRESS:
            self.tell(EVERYONE, ADDRESS, *self._where(), PLAYBACK)
        elif what == GIVE_POWER:
            self.tell(to, POWER, 0)
        elif what == GIVE_VERSION:
            self.tell(to, VERSION, CEC_1_4)
        elif what not in (REFUSED, STANDBY, PRESSED, RELEASED, SET_NAME, VERSION):
            self.tell(to, REFUSED, what, UNKNOWN)

    # --- What the window asks ----------------------------------------------------------------------------------

    def do(self, word: str) -> int | None:
        """Does one of WORDS. "ask" returns the TV's power, the others None. Trouble when the TV was not reached."""
        if word not in WORDS:
            raise Trouble("The app asked for something it cannot do.")
        self.join()
        if word == "ask":
            return self.ask()
        if word in KEYS:
            self.tell_tv(PRESSED, KEYS[word])
            self.tell_tv(RELEASED)
        elif word == "standby":
            self.tell_tv(STANDBY)
        else:                                               # "on" also switches, as on Bazzite
            if word == "on":
                self.tell_tv(VIEW_ON)
            self.source = True
            if not self.tell(EVERYONE, ACTIVE_SOURCE, *self._where()):
                raise Trouble("The TV did not take the message.")
        return None

    def ask(self) -> int:
        self.power = None
        self.tell_tv(GIVE_POWER)
        until = self.clock() + WAIT
        while self.power is None and self.clock() < until:
            if not self.listen():
                self.sleep(0.05)
        if self.power is None:
            raise Trouble("The TV got the question, but did not say whether it is on.")
        return self.power
