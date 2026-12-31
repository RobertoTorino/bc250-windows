# SPDX-License-Identifier: GPL-3.0-or-later
"""A made-up GPU driver with a TV behind it. It refuses what the cable's chip refused on the board on 31-12-2026."""

from __future__ import annotations

from hdmi_cec import driver
from hdmi_cec.driver import Reply

THERE = driver.SUPPORTED | driver.ADDRESS | driver.CONNECTED


class Tv:
    def __init__(self, power=0, physical=0x1000, flags=THERE, taken=(), silent=False):
        self.power, self.physical, self.flags, self.taken, self.silent = power, physical, flags, taken, silent
        self.on, self.masks, self.heard, self.waiting, self.closed = False, [], [], [], False

    def __call__(self, what, mask=0, enable=False, message=b"", tries=0):
        flags = self.flags | (driver.ENABLED if self.on else 0)
        if what == driver.INFO:
            return Reply(flags=flags, physical=self.physical)
        if what == driver.CONFIG:
            self.masks.append((mask, enable))
            if not mask & 0x8000:
                return Reply(2, 0xC0000185, flags)
            self.on = True
            return Reply(flags=flags)
        if what == driver.RECEIVE:
            return Reply(message=self.waiting.pop(0) if self.waiting else b"")
        assert self.on, "sent while CEC was off"
        if len(message) == 1:
            return Reply(sent=driver.SENT if message[0] & 15 in self.taken else driver.NOBODY)
        self.heard.append(message.hex())
        if self.silent:
            return Reply(sent=driver.NOBODY)
        if message[1] == 0x8F:
            self.waiting.append(bytes([message[0] >> 4, 0x90, self.power]))
        return Reply(sent=driver.SENT)

    def close(self):
        self.closed = True
