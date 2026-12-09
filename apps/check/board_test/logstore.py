# SPDX-License-Identifier: GPL-3.0-or-later
"""The engine's reports, one per run: <YYYYmmdd-HHMMSS>_<scope>.log in reports_dir(), and the last result of each
test read back from them."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .runner import parse_report, reports_dir

MAX_VIEW_BYTES = 2 * 1024 * 1024
RECENT = 30                         # the reports read for the last results, newest first


def list_logs(scope: str | list[str] | None = None, folder: Path | None = None) -> list[Path]:
    """The stored reports, newest first. *scope*: one scope name, a list of them, or None for all."""
    files = sorted((folder or reports_dir()).glob("*_*.log"), reverse=True)
    if scope:
        wanted = {scope} if isinstance(scope, str) else set(scope)
        files = [f for f in files if f.stem.split("_", 1)[-1] in wanted]
    return files


def read_for_view(path: Path) -> str:
    """A report for the viewer: its last MAX_VIEW_BYTES, or why it cannot be read."""
    try:
        size = path.stat().st_size
        with path.open("rb") as fh:
            head = ""
            if size > MAX_VIEW_BYTES:
                fh.seek(size - MAX_VIEW_BYTES)
                head = f"[showing the last {MAX_VIEW_BYTES // 1048576} MiB of {size / 1048576:.1f} MiB]\n"
            return head + fh.read().decode("utf-8-sig", errors="replace")
    except FileNotFoundError:
        return f"{path.name} is no longer there."
    except OSError as exc:
        return f"Could not read {path.name}: {exc.strerror or exc}"


def when(path: Path) -> str:
    """The time of a report from its name, as 2026-12-09 16:11."""
    try:
        return datetime.strptime(path.stem.split("_", 1)[0], "%Y%m%d-%H%M%S").strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return ""


def last_results(folder: Path | None = None) -> dict[str, tuple[str, int, str, Path]]:
    """Each test's newest result in the recent reports: its status, its hints, when it ran and its report."""
    found: dict[str, tuple[str, int, str, Path]] = {}
    for path in list_logs(None, folder)[:RECENT]:
        try:
            lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError:
            continue
        statuses, hints = parse_report(lines)
        for test_id, status in statuses.items():
            found.setdefault(test_id, (status, hints.get(test_id, 0), when(path), path))
    return found
