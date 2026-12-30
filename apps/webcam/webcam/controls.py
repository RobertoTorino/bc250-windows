# SPDX-License-Identifier: GPL-3.0-or-later
"""The camera's picture settings: brightness, contrast, gain, white balance and the mains frequency against flicker.
They are the kernel streaming properties DirectShow's IAMVideoProcAmp uses (PROPSETID_VIDCAP_VIDEOPROCAMP), through the
driver that picture.py keeps open. The camera says itself which it has, with the range, step and default of each: the
app has no numbers of its own. A setting that the camera does not report is left out.

The camera forgets them when it is unplugged, so the app keeps the user's own values and sets them again each time the
camera is ready. They count for every app that shows the camera meanwhile."""

from __future__ import annotations

import struct
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from .picture import FLAGS_AUTO, FLAGS_MANUAL

PROPSETID_VIDCAP_VIDEOPROCAMP = "C6E13360-30AC-11D0-A18C-00A0C9118956"
# The settings in the window's order: the key the app keeps each under, and its KSPROPERTY_VIDEOPROCAMP_ number
IDS = {"brightness": 0, "contrast": 1, "gain": 9, "white_balance": 7, "flicker": 13}
NAMES = {"brightness": "Brightness", "contrast": "Contrast", "gain": "Gain", "white_balance": "White balance",
         "flicker": "Against flicker"}
FLICKER = {0: "Off", 1: "50 Hz", 2: "60 Hz", 3: "Automatic"}       # USB Video Class, power line frequency
AUTO = "auto"                               # the value of a setting the camera decides itself
PRESSES = 20                                # about so many presses go from the lowest value to the highest
DESCRIPTION, HEADER, STEPPED = 40, 16, 16   # bytes: KSPROPERTY_DESCRIPTION, _MEMBERSHEADER and _STEPPING_LONG
RANGES, STEPPED_RANGES, VALUES, FLAG_DEFAULT = 1, 2, 3, 0x1


@dataclass(frozen=True)
class Range:
    low: int
    high: int
    step: int
    default: int | None


@dataclass(frozen=True)
class Control:
    key: str
    range: Range
    value: int
    automatic: bool = False                 # the camera decides the value now
    can_auto: bool = False

    @property
    def shown(self) -> str:
        if self.automatic:
            return "Automatic"
        if self.key == "flicker":
            return FLICKER.get(self.value, str(self.value))
        return f"{self.value} K" if self.key == "white_balance" else str(self.value)

    @property
    def original(self) -> int | str | None:
        """The camera's own value: automatic where it can, else the default it reports."""
        return AUTO if self.can_auto else self.range.default

    def moved(self, direction: int) -> int:
        """The value one press lower (-1) or higher (1), on a step of the camera and within its range."""
        low, high, step = self.range.low, self.range.high, self.range.step
        stride = 1 if self.key == "flicker" else max(1, round((high - low) / PRESSES / step))
        at = round((self.value - low) / step) + direction * stride
        return low + max(0, min((high - low) // step, at)) * step


@dataclass(frozen=True)
class Answer:
    controls: tuple[Control, ...]
    refused: tuple[str, ...] = ()           # the keys of the values the camera did not take


def _members(data: bytes) -> Iterator[tuple[int, int, int]]:
    """Each group of values in a driver's answer: its kind, its flags, and where its first value starts."""
    if len(data) < DESCRIPTION:
        return
    at = DESCRIPTION
    for _ in range(struct.unpack_from("<I", data, 32)[0]):
        if at + HEADER > len(data):
            return
        kind, size, count, flags = struct.unpack_from("<4I", data, at)
        at += HEADER
        if count and at + size <= len(data):
            yield kind, flags, at
        at += size * count


def parse(*answers: bytes) -> Range | None:
    """The range and the default out of the driver's *answers*; None without a usable range. Windows' webcam driver
    gives the range as RANGES, with a step all the same, and the default in an answer of its own (the PS5 HD Camera on
    Windows on BC-250, 30-12-2026)."""
    found, default = None, None
    for data in answers:
        for kind, flags, at in _members(data):
            if kind in (RANGES, STEPPED_RANGES) and at + STEPPED <= len(data):
                step, _reserved, low, high = struct.unpack_from("<IIii", data, at)
                found = (low, high, max(1, step))
            elif kind == VALUES and flags & FLAG_DEFAULT and at + 4 <= len(data):
                default = struct.unpack_from("<i", data, at)[0]
    if found is None or found[0] >= found[1]:
        return None
    return Range(*found, default if default is not None and found[0] <= default <= found[1] else None)


def read(driver) -> tuple[Control, ...]:
    """The settings the camera has, each with its value now. *driver* is picture.Driver."""
    found = []
    for key, number in IDS.items():
        which = (PROPSETID_VIDCAP_VIDEOPROCAMP, number)
        try:
            limits = parse(driver.describe(which), driver.defaults(which))
            if limits is None:
                continue
            value, flags, can = driver.read(which)
        except OSError:
            continue                        # the camera does not have it
        found.append(Control(key, limits, value, bool(flags & FLAGS_AUTO), bool(can & FLAGS_AUTO)))
    return tuple(found)


def apply(driver, wanted: Mapping[str, int | str]) -> Answer:
    """Sets the *wanted* values (a number, or AUTO) and reads every setting back. A number outside the camera's range
    goes to the nearest one in it."""
    refused = []
    for control in read(driver) if wanted else ():
        value = wanted.get(control.key)
        if value is None:
            continue
        which = (PROPSETID_VIDCAP_VIDEOPROCAMP, IDS[control.key])
        try:
            if value == AUTO:
                driver.write(which, control.value, FLAGS_AUTO)
            else:
                driver.write(which, max(control.range.low, min(control.range.high, int(value))), FLAGS_MANUAL)
        except OSError:
            refused.append(control.key)
    return Answer(read(driver), tuple(refused))
