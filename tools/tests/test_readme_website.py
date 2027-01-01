# SPDX-License-Identifier: GPL-3.0-or-later
"""The suite's website in the READMEs (owner, 22-12-2026): at the top of the main README, and in the README of the
portal and of every app, so a new app cannot come without it. The main README ends with the websites of the suites
for other hardware and operating systems."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OTHERS = ("- BC-250 Bazzite: [BC250 Bazzite Suite](https://robertotorino.github.io/bc250-bazzite-suite/)",
          "- PS5 Bazzite: [PS5 Bazzite Suite](https://robertotorino.github.io/ps5-bazzite-suite/)")


def website() -> str:
    """The address the portal's Website symbol opens."""
    source = (ROOT / "portal" / "bc250_portal" / "main_window.py").read_text(encoding="utf-8")
    return re.search(r'^WEBSITE_URL = "([^"]+)"', source, re.MULTILINE)[1]


def test_the_main_readme_links_the_website_at_the_top():
    lines = (ROOT / "README.md").read_text(encoding="utf-8").split("\n")
    top = lines[:next(n for n, line in enumerate(lines) if line.startswith("## "))]
    assert f"> **[Visit the BC250 Windows Suite website]({website()}).** It shows every app," in top


def test_the_portal_and_every_app_link_the_website():
    apps = sorted(path.name for path in (ROOT / "apps").iterdir() if path.is_dir())
    assert apps
    line = f"The suite's website: [BC250 Windows Suite]({website()})."
    for readme in [ROOT / "portal" / "README.md", *(ROOT / "apps" / app / "README.md" for app in apps)]:
        assert line in readme.read_text(encoding="utf-8").split("\n"), readme.relative_to(ROOT).as_posix()


def test_the_main_readme_ends_with_the_other_suites():
    lines = (ROOT / "README.md").read_text(encoding="utf-8").rstrip("\n").split("\n")
    assert tuple(lines[-4:]) == ("## Suites for other hardware and operating systems", "", *OTHERS)
