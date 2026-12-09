# SPDX-License-Identifier: GPL-3.0-or-later
"""Masking of personal data in the window's saved reports (Settings > Privacy > masked logs), as Bazzite's.

The output in the window shows everything; only what is kept on the disk is masked. Values known on this machine
are replaced literally: the computer and user names, the user's folders, the drives' and volumes' serial numbers,
the firmware's serials and system UUID, and the MAC addresses (hardware.py reads them as any user may). Patterns
catch the rest: IP and MAC addresses of other devices, serial numbers in a tool's output, other users' folders, the
speed test's ISP and result URL.

Windows keeps its machine GUID (Cryptography\\MachineGuid) only in the registry, which the suite does not read: the
firmware's system UUID is masked as the machine's ID in its place. A computer named as the board (BC-250) keeps its
name: the reports name the board so in every run."""

from __future__ import annotations

import getpass
import os
import re
import socket
from collections.abc import Callable, Iterable
from pathlib import Path

from bc250_core.platform import private

from . import hardware

_KEEP_IPV4 = ("127.", "0.0.0.0", "255.255.255.255")
_IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.]|\.\d)")
_MAC = re.compile(r"(?<![\w:-])(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}(?![\w:-])")
# Needs 3+ colons or a '::' so clock times (07:01:13) are left alone.
_IPV6 = re.compile(r"(?<![\w:])(?:(?:[0-9A-Fa-f]{1,4}:){3,7}[0-9A-Fa-f]{1,4}"
                   r"|(?:[0-9A-Fa-f]{1,4}:){1,6}:(?:[0-9A-Fa-f]{1,4}(?::[0-9A-Fa-f]{1,4})*)?)(?![\w:])")
_SERIAL = re.compile(r"(?i)(\"?serial(?:[ _]?number|_no)?\"?\s*[:=]\s*\"?)([A-Za-z0-9._-]{4,})")
_ISP = re.compile(r"(ISP: )[^;]+")
_RESULT_URL = re.compile(r"https://www\.speedtest\.net/result/\S+")
_ENV_USER = re.compile(r"(?i)(USERNAME=|USERDOMAIN=|COMPUTERNAME=|USER=|LOGNAME=)[^\s;]+")
# Another user's folder: C:\Users\<name>; the folders every Windows has keep their names
_HOME_PATH = re.compile(r"(?i)([A-Z]:\\Users\\)(?!(?:Public|Default|Default User|All Users)(?:\\|\b))[^\\\s]+")
_BOARD = re.compile(r"(?i)^bc-?250$")      # the board's own name, which reports use as a word


def _names() -> set[str]:
    """The computer's and the user's names, as long as they are not words a report uses."""
    names = set()
    for name in (socket.gethostname(), socket.gethostname().split(".")[0], os.environ.get("COMPUTERNAME", ""),
                 getpass.getuser(), os.environ.get("USERNAME", ""), os.environ.get("USERDOMAIN", "")):
        if len(name) >= 3 and name.lower() not in ("localhost", "workgroup") and not _BOARD.match(name):
            names.add(name)
    return names


def machine_secrets() -> dict[str, str]:
    """Literal values of this machine -> their mask."""
    found: dict[str, str] = {}
    firmware = hardware.smbios()
    for serial in firmware.serials:
        if len(serial) >= 4:
            found[serial] = "<serial>"
    if firmware.uuid:
        found[firmware.uuid] = found[firmware.uuid.lower()] = "<machine-id>"
    for drive in hardware.drives():
        for serial in {drive.serial, drive.serial.rstrip("."), drive.serial.replace("_", "")}:
            if len(serial) >= 4:
                found[serial] = "<serial>"
    for serial in hardware.volume_serials():
        found[serial] = found[serial.replace("-", "")] = "<serial>"
    for mac in hardware.mac_addresses():
        for form in (mac, mac.replace("-", ":"), mac.lower(), mac.lower().replace("-", ":"), mac.replace("-", "")):
            found[form] = "<mac>"
    return found


class Redactor:
    """A line in, the line masked out. *secrets* and *names* default to this machine's (the tests give their own)."""

    def __init__(self, secrets: dict[str, str] | None = None, names: Iterable[str] | None = None,
                 folders: Callable[[str], str] = private) -> None:
        self._folders = folders
        secrets = machine_secrets() if secrets is None else secrets
        self._literals = sorted(secrets.items(), key=lambda kv: -len(kv[0]))
        names = sorted(_names() if names is None else names, key=len, reverse=True)
        # Whole words only, and not inside paths or names such as bc250-board-test or win-check.
        self._names = (re.compile(r"(?<![\w.\-/:@%])(?:" + "|".join(map(re.escape, names)) + r")(?![\w\-/:%])")
                       if names else None)
        self._user_at = (re.compile(r"(?<=\w@)(?:" + "|".join(map(re.escape, names)) + r")\b") if names else None)

    def __call__(self, line: str) -> str:
        line = self._folders(line)                  # the user's folders as %LOCALAPPDATA%, %APPDATA%, %USERPROFILE%
        for value, mask in self._literals:
            line = line.replace(value, mask)
        line = _HOME_PATH.sub(r"\1<name>", line)
        if self._names:
            line = self._user_at.sub("<name>", line)
            line = self._names.sub("<name>", line)
        line = _ENV_USER.sub(r"\1<name>", line)
        line = _SERIAL.sub(lambda m: m.group(1) + "<serial>", line)
        line = _MAC.sub("<mac>", line)
        line = _IPV6.sub("<ip>", line)
        line = _IPV4.sub(lambda m: m.group(0) if m.group(0).startswith(_KEEP_IPV4) else "<ip>", line)
        line = _ISP.sub(r"\1<isp>", line)
        return _RESULT_URL.sub("<result-url>", line)


def mask_file(path: Path, redact: Callable[[str], str]) -> bool:
    """A finished report masked in place: written beside it first, then put in its place. False when it could not
    be read or written; the report is then as it was."""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return False
    masked = "\n".join(redact(line) for line in text.split("\n"))
    if masked == text:
        return True
    part = path.with_name(path.name + ".part")
    try:
        part.write_text(masked, encoding="utf-8")
        os.replace(part, path)
    except OSError:
        part.unlink(missing_ok=True)
        return False
    return True
