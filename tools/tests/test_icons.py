# SPDX-License-Identifier: GPL-3.0-or-later
"""Every program has its icon: tools/build_release.py builds images/<APP_ID>.webp into it, which the Start menu and
the Desktop show, and a renamed icon otherwise stops the release's build. And every app icon is a copy of its category's icon in icons/ (icons/categories.toml)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest
from PIL import Image

SUITE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(SUITE / "tools"))                # sync_icons.py
import sync_icons  # noqa: E402


PROGRAMS = sorted(path.parent for path in [SUITE / "portal" / "VERSION", *SUITE.glob("apps/*/VERSION")])


@pytest.mark.parametrize("folder", PROGRAMS, ids=lambda p: p.name)
def test_every_program_has_its_icon(folder):
    [init] = [main.with_name("__init__.py") for main in folder.glob("*/__main__.py")]
    app_id = re.search(r'^APP_ID = "(.*)"$', init.read_text(encoding="utf-8"), re.M)[1]
    assert (folder / "images" / f"{app_id}-128.png").is_file()
    assert (folder / "images" / f"{app_id}.webp").is_file()


def test_icon_copies_match_their_category():
    """Every copy in icons/categories.toml is its category's icon: run ../tools/sync_icons.py after changing icons/."""
    assert [p.relative_to(SUITE).as_posix() for p in sync_icons.stale(SUITE)] == []


@pytest.mark.parametrize("category", sorted(p.name for p in (SUITE / "icons").iterdir() if p.is_dir()))
def test_category_has_every_size(category):
    """WebP for Qt and the wiki; the 128 px one PNG, for menu entries, Steam and notifications."""
    for size, kind in ((1024, "webp"), (512, "webp"), (256, "webp"), (128, "png")):
        with Image.open(SUITE / "icons" / category / f"{category}-{size}.{kind}") as image:
            assert image.size == (size, size) and image.format == kind.upper()


def test_every_app_icon_comes_from_a_category():
    """No app icon, portal tile or Big Picture category icon outside icons/categories.toml: one left there keeps an
    old icon. An app's icons are found by their PNG (the screenshots beside them are WebP too)."""
    icons = {*SUITE.glob("apps/*/images/*.png"),
             *(p for p in SUITE.glob("portal/images/apps/*.*") if p.name != "portal.webp"),
             *SUITE.glob("portal/images/categories/*.*"), *SUITE.glob("portal/images/own/*.*")}
    assert sorted(p.relative_to(SUITE).as_posix() for p in icons - set(sync_icons.copies(SUITE))) == []


def test_portal_tabs_follow_the_icon_categories():
    """An app's tab in the portal (category in portal/apps.toml) is the category of its icon, and the portal knows
    every category of icons/ (owner, 27-10-2026: no development category; its development icon went with BC-250
    Installer Tests to dev/itests on 02-11-2026, where it takes Nexus's). The portal's Development tab (owner,
    05-12-2026) holds no app, so it has no category icon."""
    import tomllib
    import check_manifest
    table = tomllib.loads((SUITE / "icons" / "categories.toml").read_text(encoding="utf-8"))
    entries = check_manifest.manifest.load(SUITE / check_manifest.MANIFEST)
    assert {e.key: e.category for e in entries} == {e.key: table[e.key]["category"] for e in entries}
    folders = {p.name for p in (SUITE / "icons").iterdir() if p.is_dir()}
    assert folders - sync_icons.own_icons(SUITE) == set(check_manifest.manifest.CATEGORIES)
