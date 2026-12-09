# SPDX-License-Identifier: GPL-3.0-or-later
"""Integrity of the test engine (board-test.ps1), checked before every run.

The engine runs as administrator, from the app's folder under %LOCALAPPDATA%. The user's own programs may change
that folder without a prompt, so a changed engine would get the administrator's rights at the next run. Before each
run the engine must be a plain file with the SHA-256 recorded when the release was built (tools/stage_app.py writes
_build_info.ENGINE_SHA256).

* Release build (a checksum recorded): a failed check blocks the run.
* Development (no checksum, the checkout): a banner says so, and the run goes ahead.

The folder's rights stay as Windows gives them: the user, the administrators and SYSTEM may change it. The check
finds a damaged or changed engine. A program with the user's rights could also change the app itself, its checksum
included."""

from __future__ import annotations

import hashlib
import os
import stat
from dataclasses import dataclass, field
from pathlib import Path

from PyQt6.QtWidgets import QLabel, QWidget

from bc250_core import plain_tooltip
from bc250_core.platform import private
from bc250_core.theme import BLUE, ORANGE

try:
    from ._build_info import ENGINE_SHA256      # written by tools/stage_app.py when the release is built
except ImportError:
    ENGINE_SHA256 = {}

MAX_ENGINE_BYTES = 4 * 1024 * 1024
BLOCKED = "Tests are blocked: the test engine failed its integrity check. Reinstall the app."
DEVELOPMENT = "Development mode. The test engine's checksum is not checked."


@dataclass
class Verdict:
    path: Path
    release: bool
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems

    @property
    def blocked(self) -> bool:
        return self.release and not self.ok


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_engine(script: str | Path, expected_sha256: str | None = None, release: bool | None = None) -> Verdict:
    """The engine's verdict. *expected_sha256* and *release* stand in for the recorded checksum in the tests."""
    path = Path(os.path.realpath(script))      # links resolved: the real file is what runs
    expected = ENGINE_SHA256.get(path.name) if expected_sha256 is None else expected_sha256
    v = Verdict(path, bool(expected) if release is None else release)
    shown = private(path)
    try:
        st = path.stat()
    except OSError as exc:
        v.problems.append(f"Test engine {shown} cannot be read: {exc.strerror}.")
        return v
    if not stat.S_ISREG(st.st_mode):
        v.problems.append(f"Test engine {shown} is not a regular file.")
        return v
    if st.st_size > MAX_ENGINE_BYTES:
        v.problems.append(f"Test engine {shown} is unexpectedly large ({st.st_size} bytes).")
        return v
    if expected:
        try:
            actual = sha256_of(path)
        except OSError as exc:
            v.problems.append(f"Test engine {shown} cannot be read: {exc.strerror}.")
        else:
            if actual != expected.lower():
                v.problems.append(f"Test engine {shown} does not match this release (SHA-256 {actual[:16]}…, "
                                  f"expected {expected[:16]}…). It was changed or replaced.")
    elif v.release:
        v.problems.append("No checksum of the test engine was recorded for this release.")
    else:
        v.problems.append("No checksum of the test engine was recorded: this copy runs from the checkout.")
    return v


def blocked_message(verdict: Verdict) -> str:
    """The text of the message a blocked run shows."""
    problems = "\n".join(f"• {p}" for p in verdict.problems)
    return ("The test engine failed its integrity check, so no tests are run.\n\n"
            f"{problems}\n\nReinstall the app to restore it.")


class IntegrityBanner(QLabel):
    """The line above the pages while the engine is not a release's checked engine: orange when runs are blocked,
    blue in development. Hidden while all is well."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWordWrap(True)
        self.hide()

    def show_verdict(self, verdict: Verdict) -> None:
        if verdict.ok:
            self.hide()
            return
        text, colour = (BLOCKED, ORANGE) if verdict.blocked else (DEVELOPMENT, BLUE)
        self.setText(f"⚠  {text}  (hover for details)")
        self.setToolTip(plain_tooltip("\n".join(f"• {p}" for p in verdict.problems)))
        self.setStyleSheet(f"background:{colour}; color:white; font-weight:600; padding:6px 10px;"
                           " border-radius:6px;")
        self.show()
