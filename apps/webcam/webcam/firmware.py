# SPDX-License-Identifier: GPL-3.0-or-later
"""The camera's firmware: Sony's, so the suite does not ship it. The app downloads one pinned file per model
and checks its SHA-256, the files the BC250 Bazzite Suite's Webcam Manager pins: for the PS5 HD Camera the firmware
21.01-03.20.00.04 as the prosperodev/hdcamera project publishes it, for the PS4 Camera the firmware of PS4 system
software 1.50 to 3.15 from psxdev/luke_firmwares (the file PS Move API tested on a CUH-ZEY2). Or the user picks a file
of their own. Each model keeps its file in %LOCALAPPDATA%\\bc250-windows-suite\\win-webcam\\firmware\\<model>.bin. The
app knows a file by its SHA-256, and shows whether the file it has is one it knows; the table keeps each file's SHA-1 too, the hash the
projects that publish them quote."""

from __future__ import annotations

import hashlib
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from bc250_core.platform import app_data

from . import APP_ID, __version__
from .camera import PS4

MODEL = "cfi-zey1"                          # the PS5 HD Camera; Nexus Dependencies reads it here, with PINNED
TIMEOUT = 30
MAX_SIZE = 1024 * 1024                      # the known files are 67 KiB; anything far larger is not firmware


@dataclass(frozen=True)
class Known:
    model: str
    name: str
    short: str                              # in the Firmware box
    sha1: str                               # as the projects that publish it quote it


KNOWN = {   # by SHA-256
    "10af1aee76fe0057a88db7ebf5f3ebf32430633effb93722be4cd0a9ed4fce54":
        Known(MODEL, "21.01-03.20.00.04", "21.01", "0fa4da31a12b662a9a80abc8b84932770df8f7e1"),
    # The same with 8 bytes changed (a Windows driver package for the camera, 2024): one mode's 60 fps becomes 30,
    # and one value 4 becomes 2.
    "42ce5f7033a1115988cada3ebb8e0a143e8b241661f203a12275354dd2ba0bf6":
        Known(MODEL, "21.01-03.20.00.04 with the Discord and gamma fix", "21.01 fix",
              "a5d8aadab91d78e33f4c038798c047066e6713d7"),
    # The PS4 Camera's, as the PS4's system software carried them (psxdev/luke_firmwares, 2021).
    "8262c2a785128a04273bbcf360e29e30c10c9f3b1c3e2571a5eea5b929f41e16":
        Known(PS4, "PS4 system software 1.00 to 1.05", "PS4 1.00", "7390be76a163c2d4a68d939577d46d7c20165881"),
    "d550c4abc416385810ca181867f4dd650198e1214d371ba058005a10f420fd9b":
        Known(PS4, "PS4 system software 1.50 to 3.15", "PS4 1.50", "fe86162309518a0ffe267075a2fcf728c5856b3e"),
    "a6f99b283b707ece098602aea823415e614db3d64b21a22c53d45476e5405b24":
        Known(PS4, "PS4 system software 3.50 to 5.05", "PS4 3.50", "c556911796202deef1cbb051390b5c3a2e6c0a7a"),
    "09513d1068b9b5e23b09e03bca5640ed4d01830b034b9802395006b14a927b01":
        Known(PS4, "PS4 system software 6.00 to 7.02", "PS4 6.00", "8b8a6621d358f6782c2e3b31aac2cdfb25102c00"),
}


@dataclass(frozen=True)
class Pinned:
    url: str
    sha256: str
    size: int
    source: str                             # where it is published, as the window names it


PINNED = Pinned(url="https://raw.githubusercontent.com/prosperodev/hdcamera/"
                    "8773610978d5a4d91a6a6d8063d48a4f3afcfe5b/firmware/21.01-03.20.00.04-00.00.00.bin",
                sha256="10af1aee76fe0057a88db7ebf5f3ebf32430633effb93722be4cd0a9ed4fce54", size=68948,
                source="github.com/prosperodev/hdcamera")
PINS = {
    MODEL: PINNED,
    PS4: Pinned(url="https://raw.githubusercontent.com/psxdev/luke_firmwares/"
                    "f90eeade2256d6617753e71832c729bec86c5479/315_913F00_66608.bin",
                sha256="d550c4abc416385810ca181867f4dd650198e1214d371ba058005a10f420fd9b", size=66608,
                source="github.com/psxdev/luke_firmwares"),
}

Get = Callable[[str], bytes]


class FirmwareError(Exception):
    pass


def folder() -> Path:
    return app_data(APP_ID) / "firmware"


def path(model: str, home: Path | None = None) -> Path:
    return (home or folder()) / f"{model}.bin"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def known(data: bytes) -> Known | None:
    """The file, if its SHA-256 is one the app knows."""
    return KNOWN.get(sha256(data))


def describe(data: bytes) -> str:
    found = known(data)
    return found.name if found else f"Unknown file (SHA-256 {sha256(data)[:12]}…)"


def short(data: bytes) -> str:
    found = known(data)
    return found.short if found else "Own file"


def read(model: str, home: Path | None = None) -> bytes | None:
    try:
        return path(model, home).read_bytes() or None
    except OSError:
        return None


def check(model: str, data: bytes) -> None:
    """Refuses what cannot be this model's firmware; an unknown file of a sane size is the user's choice."""
    if not data:
        raise FirmwareError("The file is empty.")
    if len(data) > MAX_SIZE:
        raise FirmwareError(f"The file is {len(data) // 1024} KiB: too large for the camera's firmware.")
    found = known(data)
    if found and found.model != model:
        raise FirmwareError(f"This is the firmware of another camera ({found.name}).")


def store(model: str, data: bytes, home: Path | None = None) -> Path:
    check(model, data)
    target = path(model, home)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_name(target.name + ".tmp")
    temp.write_bytes(data)
    temp.replace(target)
    return target


def take(model: str, source: Path, home: Path | None = None) -> Path:
    """A file of the user's, checked and kept as this model's firmware. Raises FirmwareError."""
    try:
        size = source.stat().st_size
        if size > MAX_SIZE:
            raise FirmwareError(f"The file is {size // 1024} KiB: too large for the camera's firmware.")
        data = source.read_bytes()
    except OSError as error:
        raise FirmwareError(f"The file could not be read: {error.strerror or error}.") from None
    try:
        return store(model, data, home)
    except OSError as error:
        raise FirmwareError(f"The file could not be kept: {error.strerror or error}.") from None


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": f"{APP_ID}/{__version__}"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.read(MAX_SIZE + 1)


def download(model: str, home: Path | None = None, get: Get = _get) -> Path:
    """Fetches the model's pinned file, checks it and stores it. Raises FirmwareError with what went wrong."""
    pinned = PINS[model]
    try:
        data = get(pinned.url)
    except OSError as exc:
        reason = getattr(exc, "reason", None) or exc
        raise FirmwareError(f"The download from {pinned.source} failed: {reason}.") from None
    if len(data) != pinned.size or sha256(data) != pinned.sha256:
        raise FirmwareError(f"The file from {pinned.source} is not the expected one (size or SHA-256 differs), so it "
                            "was not used.")
    try:
        return store(model, data, home)
    except OSError as error:
        raise FirmwareError(f"The file could not be kept: {error.strerror or error}.") from None
