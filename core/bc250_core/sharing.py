# SPDX-License-Identifier: GPL-3.0-or-later
"""Copies of logs that can be shared (owner, 20-12-2026): what says who the user is or which PC this is gets a word in its
place. The logs themselves stay as they are.

A driver's version has four numbers as an address has, so a number with a version's word before it, or with 0 in front,
stays. What is left is for the user to read before it goes out: no list of patterns knows every private thing."""

from __future__ import annotations

import os
import re
import zipfile
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from .platform import private

GENERIC = {"bc-250", "bc250", "localhost", "system", "user", "users", "public", "default"}      # these tell nothing
_NUMBER = r"(?:25[0-5]|2[0-4]\d|1?\d?\d)"
_VERSION = re.compile(r"(?:version|driver|build|release|\bver|\bv)[\s:=\"'(v-]*(?:\d+/\d+/\d+,)?$", re.IGNORECASE)
_ADDRESS = re.compile(rf"(?<![\w.]){_NUMBER}(?:\.{_NUMBER}){{3}}(?![\w.]*\d)")
_PATTERNS = (
    ("<account>", re.compile(r"\bS-1-5-21(?:-\d+){3,4}\b")),
    ("<e-mail>", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    ("<network card>", re.compile(r"(?<![\w:-])(?:[0-9a-f]{2}([:-]))(?:[0-9a-f]{2}\1){4}[0-9a-f]{2}(?![\w:-])", re.IGNORECASE)),
    ("<address>", re.compile(r"(?<![\w:])(?:fe80|fd[0-9a-f]{2}|2[0-9a-f]{3})(?::[0-9a-f]{0,4}){2,7}(?:%\d+)?(?![\w:])", re.IGNORECASE)),
)
_SERIAL = re.compile(r"(\bserial(?:[ _]?(?:number|no))?\s*[:=]\s*\"?)([\w-]{4,})", re.IGNORECASE)
# A key or a password: by the word in front of it, or by its form (GitHub's, a web page's, a program's license)
_SECRET = re.compile(r"((?<![a-z])(?<!PublicKey)(?:pass(?:word|wd|phrase)?|pwd|secret|token|api[ _-]?key|access[ _-]?key|private[ _-]?key|client[ _-]?secret)"
                     r"\"?\s*(?:[:=]|\s-\s)\s*[\"']?|\bbearer\s+|[?&](?:key|token|code|sig|signature|claim)=)"
                     r"([^\s\"'&<>;,]{4,})", re.IGNORECASE)
_KEYS = re.compile(r"\b(?:gh[pousr]_\w{20,}|github_pat_\w{20,}|sk-[\w-]{20,}|3DM-[\w*-]{8,}|(?:[A-Z0-9]{5}-){4}[A-Z0-9]{5})(?![\w*-])")
_PROFILE = re.compile(r"([\\/]Users[\\/]+)(?!Public\b|Default\b|<user>)[^\\/\"'<>|:*?\r\n]+(?=[\\/])", re.IGNORECASE)


def names() -> dict[str, str]:
    """This user's and this PC's name, and the word for each. A name that tells nothing stays."""
    found = {os.environ.get("USERNAME", ""): "<user>", os.environ.get("COMPUTERNAME", ""): "<pc>"}
    return {name: word for name, word in found.items() if len(name) > 2 and name.lower() not in GENERIC}


def mask(text: str, known: dict[str, str] | None = None, count: Counter | None = None) -> str:
    """*text* without what is private. *count* gets how many of each word went in."""
    count = Counter() if count is None else count

    def put(word: str):
        def swap(_match: re.Match) -> str:
            count[word] += 1
            return word
        return swap

    def address(match: re.Match) -> str:
        if match[0].startswith(("0.", "127.")) or _VERSION.search(match.string[max(0, match.start() - 24):match.start()]):
            return match[0]
        count["<address>"] += 1
        return "<address>"
    shorter = private(text)
    count["folders"] += sum(shorter.count(name) - text.count(name) for name in ("%LOCALAPPDATA%", "%APPDATA%", "%USERPROFILE%"))
    text = _PROFILE.sub(lambda match: match[1] + put("<user>")(match), shorter)
    for word, pattern in _PATTERNS:
        text = pattern.sub(put(word), text)
    text = _ADDRESS.sub(address, text)
    text = _SERIAL.sub(lambda match: match[1] + put("<serial>")(match), text)
    text = _KEYS.sub(put("<key>"), text)
    text = _SECRET.sub(lambda match: match[1] + put("<key>")(match), text)
    for name, word in (names() if known is None else known).items():
        text = re.sub(rf"(?<![\w]){re.escape(name)}(?![\w])", put(word), text, flags=re.IGNORECASE)
    return text


def pack(files: Iterable[Path], target: Path, known: dict[str, str] | None = None) -> Counter:
    """Masked copies of *files* in the zip *target*, their names masked too. Gives how many of each word went in."""
    count: Counter = Counter()
    used: set[str] = set()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for number, path in enumerate(files, 1):
            name = mask(path.name, known)
            name = re.sub(r'[<>]', "", name)
            name = f"{number}-{name}" if name.lower() in used else name
            used.add(name.lower())
            with path.open(encoding="utf-8", errors="replace", newline="") as source, archive.open(name, "w") as copy:
                for line in source:                     # a recording can be 80 MB
                    copy.write(mask(line, known, count).encode("utf-8"))
    return +count
