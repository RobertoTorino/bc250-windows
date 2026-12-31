# SPDX-License-Identifier: GPL-3.0-or-later
"""What opens over a window is read from the couch (owner, 22-12-2026): the hover text, the menus and the questions of
the portal and of every app are core's large ones, full/popups.py. Qt's own QMenu, QMessageBox and QToolTip are tiny on a TV."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

SUITE = Path(__file__).resolve().parents[2]
PLAIN = re.compile(r"\b(?:QMenu\(|QMessageBox\((?!\))|QMessageBox\.(?:question|warning|critical|information|about)\b|QToolTip\b)")
# Where Qt's own stays, with how many times and why
ALLOWED = {
    "portal/bc250_portal/__main__.py": 2,       # the portal crashed or has no app list: nothing of its own to draw with
    "portal/bc250_portal/main_window.py": 1,    # the tray icon's menu, which Windows draws
    "apps/consoles/consoles_link/direct.py": 1,     # a wrong console name on the command line, before there is a window
}
OWN_LOOK = {"bios"}                             # it looks like a real BIOS page (owner)
FOLDERS = [SUITE / "portal", *(p for p in sorted((SUITE / "apps").iterdir()) if p.is_dir() and p.name not in OWN_LOOK)]


def sources(folder: Path) -> list[Path]:
    return [p for p in folder.glob("*/**/*.py") if "tests" not in p.relative_to(folder).parts
            and not any(part.startswith(".") for part in p.relative_to(folder).parts)]


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_no_small_menu_message_or_hover_text(folder):
    found = {}
    for path in sources(folder):
        count, name = len(PLAIN.findall(path.read_text(encoding="utf-8"))), path.relative_to(SUITE).as_posix()
        if count > ALLOWED.get(name, 0):
            found[name] = count
    assert not found, "use popups.Menu, popups.confirm() or popups.MessageBox of bc250_core.full, and setToolTip()"


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_every_window_has_the_large_hover_text(folder):
    """A FullWindow sets it itself. Another main window calls popups.fit_screen() or set_scale()."""
    windows = [p for p in sources(folder) if re.search(r"^class \w+\(QMainWindow\)", p.read_text(encoding="utf-8"), re.M)]
    text = "".join(p.read_text(encoding="utf-8") for p in sources(folder))
    assert not windows or re.search(r"popups\.(?:fit_screen|set_scale)\(", text)
