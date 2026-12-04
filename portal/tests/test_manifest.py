# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import pytest

from bc250_portal import MANIFEST
from bc250_portal.manifest import CATEGORIES, LEGACY_CATEGORIES, ManifestError, load, parse
from conftest import SAMPLE, SUITE

MINIMAL = """
[apps.compute]
name = "CU"
summary = "s"
tag = "win-compute-v1.2.3"
install = ["bash a.sh"]
uninstall = ["bash b.sh"]
detect = ["~/.local/bin/x"]
launch = [["Bisect", "~/.local/bin/x"], ["Unlock", "~/.local/bin/y"]]

[apps.check]
name = "BT"
summary = "s"
tag = "win-check-v0.1.0"
required = true
install = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1"]
uninstall = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]
detect = ["~/.local/bin/bt"]
"""


QUICKFIXES = MINIMAL + """
[apps.quickfix]
name = "Win Quickfix"
summary = "s"
tag = "win-quickfix-v0.1.0"
required = true
install = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1"]
uninstall = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]
detect = ["~/.local/bin/h"]
launch = [["Open", "~/.local/bin/h"]]

[[apps.quickfix.quickfixes]]
key = "one"
name = "One"
summary = "the first"
launch = "~/.local/bin/h one"

[[apps.quickfix.quickfixes]]
key = "two"
name = "Two"
summary = "the second"
launch = "~/.local/bin/h two"
changes_board = true
board_change = \"\"\"
Writes a file.
It stays.
\"\"\"
"""


def test_required_apps_first_check_before_the_others():
    assert [e.key for e in parse(QUICKFIXES)] == ["check", "quickfix", "compute"]
    moved = QUICKFIXES.replace("[apps.check]", "[apps.other]\nname = \"o\"\nsummary = \"s\"\n"
                            "tag = \"win-other-v1.0.0\"\ninstall = [\"a\"]\nuninstall = [\"b\"]\n"
                            "detect = [\"c\"]\n\n[apps.check]")
    assert [e.key for e in parse(moved)][:2] == ["check", "quickfix"]


def test_an_app_of_quickfixes_has_a_tile_per_quickfix():
    quickfixes = parse(QUICKFIXES)[1]
    one, two = quickfixes.tiles()
    assert (one.tile, two.tile) == ("quickfix/one", "quickfix/two")
    # A quickfix's tile is its app for installing and the records (key, tag, detect), the quickfix for the rest.
    assert one.key == two.key == "quickfix" and one.tag == quickfixes.tag and one.detect == quickfixes.detect
    assert (one.name, one.short, one.summary, one.launch) == ("One", "One", "the first", (("Open", "~/.local/bin/h one"),))
    assert not one.changes_board and two.changes_board and two.board_change == "Writes a file. It stays."
    assert one.release_name == "Win Quickfix" and one.quickfixes == ()
    compute = parse(QUICKFIXES)[2]
    assert compute.tiles() == (compute,) and compute.tile == "compute" and compute.release_name == "CU"


@pytest.mark.parametrize("change, message", [
    (('key = "two"', 'key = "one"'), "two quickfixes have the same key"),
    (('key = "two"', 'key = "Two"'), "is not lowercase"),
    (('launch = "~/.local/bin/h two"', 'launch = ""'), "non-empty launch"),
    (('name = "Two"\n', ''), "non-empty name"),
])
def test_rejects_a_bad_quickfix(change, message):
    with pytest.raises(ManifestError, match=message):
        parse(QUICKFIXES.replace(*change))


def test_required_first_then_file_order():
    entries = parse(MINIMAL)
    assert [e.key for e in entries] == ["check", "compute"]
    cu = entries[1]
    assert (cu.version, cu.asset) == ("1.2.3", "win-compute-v1.2.3.zip")
    assert cu.launch == (("Bisect", "~/.local/bin/x"), ("Unlock", "~/.local/bin/y"))
    assert not cu.required and not cu.changes_board and cu.sha256 == ""


@pytest.mark.parametrize("change, message", [
    (('tag = "win-compute-v1.2.3"', 'tag = "bc250-cores-bisect-v1.2.3"'), "is not win-compute-v"),
    (('tag = "win-compute-v1.2.3"', 'tag = "compute-v1.2"'), "is not win-compute-v"),
    (('install = ["bash a.sh"]', 'install = []'), "must not be empty"),
    (('install = ["bash a.sh"]', 'install = "bash a.sh"'), "list of non-empty strings"),
    (('launch = [["Bisect", "~/.local/bin/x"], ["Unlock", "~/.local/bin/y"]]', 'launch = [["Bisect"]]'), "pairs"),
    (("required = true", "required = false"), "must have a required app"),
    (('name = "CU"', 'name = ""'), "non-empty name"),
])
def test_rejects(change, message):
    with pytest.raises(ManifestError, match=message):
        parse(MINIMAL.replace(*change, 1))


def test_a_withdrawn_release():
    assert parse(MINIMAL)[1].withdrawn == ""
    withdrawn = parse(MINIMAL.replace('name = "CU"', 'name = "CU"\nwithdrawn = " Shows the account ID. "', 1))
    assert withdrawn[1].withdrawn == "Shows the account ID." and withdrawn[1].tag == "win-compute-v1.2.3"
    with pytest.raises(ManifestError, match="must say why"):
        parse(MINIMAL.replace('name = "CU"', 'name = "CU"\nwithdrawn = ""', 1))
    with pytest.raises(ManifestError, match="required app cannot be withdrawn"):
        parse(MINIMAL.replace('name = "BT"', 'name = "BT"\nwithdrawn = "broken"', 1))


def test_board_change_text():
    """What an app changes on the board, for its tooltip and the box at the top of its wiki chapter: one line of
    plain sentences, however the manifest wraps it; "" in a manifest from before it."""
    assert parse(MINIMAL)[1].board_change == ""
    cu = parse(MINIMAL.replace('name = "CU"', 'name = "CU"\nchanges_board = true\nboard_change = """\n'
                               'Writes GPU registers.\n  Undo: a cold boot.\n"""', 1))[1]
    assert cu.changes_board and cu.board_change == "Writes GPU registers. Undo: a cold boot."
    with pytest.raises(ManifestError, match="board_change must be a string"):
        parse(MINIMAL.replace('name = "CU"', 'name = "CU"\nboard_change = true', 1))


def test_a_category_for_its_tab():
    assert parse(MINIMAL)[1].category == ""                                # a manifest from before categories
    cu = parse(MINIMAL.replace('name = "CU"', 'name = "CU"\ncategory = "gaming"', 1))[1]
    assert cu.category == "gaming"
    with pytest.raises(ManifestError, match="category must be one of sustainable, graphics, system, management, gaming$"):
        parse(MINIMAL.replace('name = "CU"', 'name = "CU"\ncategory = "games"', 1))


def test_no_development_tab_but_earlier_manifests_still_read():
    """The Development tab went with the checkout-only apps (owner, 27-10-2026). A manifest of an earlier portal
    release, which the tools compare with, still reads: its development apps, and its [checkout.*] tables unread."""
    assert "development" not in CATEGORIES and LEGACY_CATEGORIES == ("development",)
    earlier = parse(MINIMAL.replace('name = "CU"', 'name = "CU"\ncategory = "development"', 1) + CHECKOUT)
    assert [(e.key, e.category) for e in earlier] == [("check", ""), ("compute", "development")]


def test_shipped_manifest_has_a_category_for_every_app():
    entries = load(MANIFEST)
    assert all(e.category in CATEGORIES for e in entries)
    assert "[checkout." not in MANIFEST.read_text(encoding="utf-8")           # only released apps


def test_a_manifest_without_apps_is_a_suite_without_apps_yet():
    assert parse("# no app yet\n") == []
    with pytest.raises(ManifestError, match="not a table"):
        parse('apps = "none"\n')


def test_short_name_for_the_tile():
    assert parse(MINIMAL)[1].short == ""
    assert parse(MINIMAL.replace('name = "CU"', 'name = "CU"\nshort = "C-U"', 1))[1].short == "C-U"
    with pytest.raises(ManifestError, match="short must be a string"):
        parse(MINIMAL.replace('name = "CU"', 'name = "CU"\nshort = 1', 1))


def test_bad_sha_and_toml():
    with pytest.raises(ManifestError, match="sha256"):
        parse(MINIMAL.replace('summary = "s"\ntag = "win-co', 'summary = "s"\nsha256 = "abc"\ntag = "win-co', 1))
    with pytest.raises(ManifestError, match="not valid TOML"):
        parse("[apps")


def test_shipped_manifest_lists_every_app_with_board_test_first():
    entries = load(MANIFEST)
    assert not entries or (entries[0].key == "check" and entries[0].required)
    apps = SUITE / "apps"
    listed = {p.name for p in apps.iterdir() if p.is_dir() and not (p / ".standalone").is_file()} if apps.is_dir() \
        else set()
    assert {e.key for e in entries} == listed


def test_shipped_manifest_install_scripts_exist():
    for entry in load(MANIFEST):
        for command in (*entry.install, *entry.uninstall):
            script = command.split()[-1] if command.split()[-1].endswith(".sh") else \
                [w for w in command.split() if w.endswith(".sh")][0]
            assert (SUITE / "apps" / entry.key / script).is_file(), f"{entry.key}: {command}"


def test_board_changing_apps_are_marked():
    marked = {e.key for e in load(SAMPLE) if e.changes_board}
    assert {"compute", "cores", "acpi", "gpu"} <= marked
    assert "check" not in marked
    assert all(e.board_change for e in load(MANIFEST) if e.changes_board)


CHECKOUT = """
[checkout.gui]
name = "GUI"
summary = "s"
install = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1"]
uninstall = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]
detect = ["~/.local/bin/gui"]
"""
