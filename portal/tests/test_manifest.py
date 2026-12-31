# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import re

import pytest

from bc250_portal import MANIFEST
from bc250_portal.manifest import CATEGORIES, ManifestError, load, parse
from conftest import SAMPLE, SUITE

MINIMAL = """
[apps.compute]
name = "CU"
summary = "s"
tag = "win-compute-v1.2.3"
install = ["powershell -File a.ps1"]
uninstall = ["powershell -File b.ps1"]
detect = ["%LOCALAPPDATA%\\\\x\\\\app\\\\X.exe"]
launch = [["Bisect", "%LOCALAPPDATA%\\\\x\\\\app\\\\X.exe"], ["Unlock", "%LOCALAPPDATA%\\\\y\\\\app\\\\Y.exe"]]

[apps.check]
name = "BT"
summary = "s"
tag = "win-check-v0.1.0"
required = true
install = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1"]
uninstall = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]
detect = ["%LOCALAPPDATA%\\\\bt\\\\app\\\\BT.exe"]
"""


QUICKFIXES = MINIMAL + """
[apps.quickfix]
name = "Win Quickfix"
summary = "s"
tag = "win-quickfix-v0.1.0"
required = true
install = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1"]
uninstall = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]
detect = ["%LOCALAPPDATA%\\\\h\\\\app\\\\H.exe"]
launch = [["Open", "%LOCALAPPDATA%\\\\h\\\\app\\\\H.exe"]]

[[apps.quickfix.quickfixes]]
key = "one"
name = "One"
summary = "the first"
launch = "%LOCALAPPDATA%\\\\h\\\\app\\\\H.exe one"

[[apps.quickfix.quickfixes]]
key = "two"
name = "Two"
summary = "the second"
launch = "%LOCALAPPDATA%\\\\h\\\\app\\\\H.exe two"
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
    assert (one.name, one.short, one.summary, one.launch) == ("One", "One", "the first",
                                                              (("Open", "%LOCALAPPDATA%\\h\\app\\H.exe one"),))
    assert not one.changes_board and two.changes_board and two.board_change == "Writes a file. It stays."
    assert one.release_name == "Win Quickfix" and one.quickfixes == ()
    compute = parse(QUICKFIXES)[2]
    assert compute.tiles() == (compute,) and compute.tile == "compute" and compute.release_name == "CU"


@pytest.mark.parametrize("change, message", [
    (('key = "two"', 'key = "one"'), "two quickfixes have the same key"),
    (('key = "two"', 'key = "Two"'), "is not lowercase"),
    (('launch = "%LOCALAPPDATA%\\\\h\\\\app\\\\H.exe two"', 'launch = ""'), "non-empty launch"),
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
    assert cu.launch == (("Bisect", "%LOCALAPPDATA%\\x\\app\\X.exe"), ("Unlock", "%LOCALAPPDATA%\\y\\app\\Y.exe"))
    assert not cu.required and not cu.changes_board and cu.sha256 == ""


@pytest.mark.parametrize("change, message", [
    (('tag = "win-compute-v1.2.3"', 'tag = "bc250-cores-bisect-v1.2.3"'), "is not win-compute-v"),
    (('tag = "win-compute-v1.2.3"', 'tag = "compute-v1.2"'), "is not win-compute-v"),
    (('install = ["powershell -File a.ps1"]', 'install = []'), "must not be empty"),
    (('install = ["powershell -File a.ps1"]', 'install = "powershell -File a.ps1"'), "list of non-empty strings"),
    (('launch = [["Bisect", "%LOCALAPPDATA%\\\\x\\\\app\\\\X.exe"], ["Unlock", "%LOCALAPPDATA%\\\\y\\\\app\\\\Y.exe"]]',
      'launch = [["Bisect"]]'), "pairs"),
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


def test_no_app_in_the_development_tab():
    """The Development tab holds only Nexus Dashboard's tile: a manifest that puts an app there is refused. The
    suite has no earlier portal release whose manifest would."""
    assert "development" not in CATEGORIES
    with pytest.raises(ManifestError, match="category must be one of"):
        parse(MINIMAL.replace('name = "CU"', 'name = "CU"\ncategory = "development"', 1))


def test_shipped_manifest_has_a_category_for_every_app():
    entries = load(MANIFEST)
    assert all(e.category in CATEGORIES for e in entries)
    assert "sftp" in {e.key for e in entries if e.category == "management"}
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
    # Board Test and the quickfixes come with the portal (owner, 15-11-2026); every other app is optional.
    assert [e.key for e in entries if e.required] == ["check", "quickfix"]
    apps = SUITE / "apps"
    listed = {p.name for p in apps.iterdir() if p.is_dir() and not (p / ".standalone").is_file()} if apps.is_dir() \
        else set()
    assert {e.key for e in entries} == listed


def test_shipped_manifest_keeps_what_the_uninstall_reads_on_one_line():
    """install.ps1 --uninstall reads name, tag, required, detect and uninstall of each [apps.<key>] line by line
    (PowerShell has no TOML reader): each must be one line, a string, true or false, or an array of strings."""
    import re
    one_line = re.compile(r'^(name|tag) = "[^"]*"$|^required = (true|false)$|^(detect|uninstall) = \[("[^"]*"(, )?)*\]$')
    section = None
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if line.startswith("["):
            section = line if line.startswith("[apps.") and not line.startswith("[[") else None
        elif section and re.match(r"^(name|tag|required|detect|uninstall) =", line):
            assert one_line.match(line), f"{section}: {line}"


def test_shipped_manifest_install_scripts_exist():
    for entry in load(MANIFEST):
        for command in (*entry.install, *entry.uninstall):
            script = command.split()[-1] if command.split()[-1].endswith(".ps1") else \
                [w for w in command.split() if w.endswith(".ps1")][0]
            assert (SUITE / "apps" / entry.key / script).is_file(), f"{entry.key}: {command}"


def test_board_changing_apps_are_marked():
    marked = {e.key for e in load(SAMPLE) if e.changes_board}
    assert {"compute", "cores", "acpi", "gpu"} <= marked
    assert "check" not in marked
    assert all(e.board_change for e in load(MANIFEST) if e.changes_board)


def test_apps_that_ask_for_an_administrator_are_marked():
    """The shield on the tile (owner, 31-12-2026), read from the code, so that no app is forgotten."""
    asks = re.compile(r'"runas"|-Verb RunAs|\belevated\.(Runner|ElevatedProcess)|\bpauses\.', re.IGNORECASE)
    for entry in load(MANIFEST):
        code = [path.read_text(encoding="utf-8") for path in (SUITE / "apps" / entry.key).glob("*/*.py")
                if path.parent.name != "tests"]
        found = any(asks.search(text) for text in code)
        marked = entry.administrator or entry.changes_board or any(q.changes_board for q in entry.quickfixes)
        assert not found or marked, entry.key
        assert found or not entry.administrator, entry.key


CHECKOUT = """
[checkout.gui]
name = "GUI"
summary = "s"
install = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1"]
uninstall = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]
detect = ["%LOCALAPPDATA%\\\\gui\\\\app\\\\GUI.exe"]
"""
