# SPDX-License-Identifier: GPL-3.0-or-later
"""catalogs/upstreams.json in sync with the apps, and the cards of Sony's firmware from Sony's answers (as they were
on 09-11-2026). The cards are tested with sample_upstreams.json, a sample list, and the sync with a checkout
made here."""

from __future__ import annotations

import json
from pathlib import Path

from nexus_deps import upstreams
from nexus_deps.upstreams import CATALOG

INFO = json.dumps({"ApplicationLatestVersion": "2.2.1.2", "FwUpdate0004LatestVersion": "0x0630",
                   "FwUpdate000BLatestVersion": "0x0630", "FwUpdate000ELatestVersion": "0x0641",
                   "FwUpdate0044LatestVersion": "0x0217"}).encode()
PS4 = (b'<?xml version="1.0" ?>\n<update_data_list>\n\t<region id="us">\n\t\t<system_pup ex_version="0" '
       b'label="14.02" sdk_version="14.020.001" version="14.020.000">\n\t\t</system_pup>\n\t</region>\n'
       b'</update_data_list>\n')
PAGE = (b'<html><head><meta name="version" content="3.48.0-hotfix-2026.11.0-1.0"><script>{"version":"3.48.0"}'
        b'</script></head><body><h2>PS5 system software update</h2><h3>Version: 26.07</h3><p>Fixes.</p>'
        b'<h3>Version: 26.06</h3></body></html>')


SAMPLE = Path(__file__).with_name("sample_upstreams.json")


def catalog():
    return upstreams.load(SAMPLE)


def checkout(tmp_path):
    """A checkout with the two apps the sync is tested with: their entries in the portal's apps.toml as the sample
    has them, and PCSX2 Manager's emulator.py with its pin."""
    pcsx2 = next(item for item in catalog()["github"] if item["id"] == "pcsx2")["apps"][0]
    controller = entry("dualsense")["apps"][0]
    (tmp_path / "portal").mkdir()
    (tmp_path / "portal" / "apps.toml").write_text("".join(
        f'[apps.{app["app"]}]\nname = "{app["name"]}"\ndetect = ["{app["launcher"]}"]\n\n'
        for app in (pcsx2, controller)), encoding="utf-8")
    module = tmp_path / "apps" / pcsx2["app"] / pcsx2["module"]
    module.parent.mkdir(parents=True)
    module.write_text(f'REPO = "{pcsx2["repo"]}"\nVERSION = "{pcsx2["pin"]}"\n', encoding="utf-8")
    return tmp_path


def only(data, *ids):
    """*data* with the entries *ids* name and no others."""
    return {**data, **{kind: [item for item in data[kind] if item["id"] in ids] for kind in ("github", "sony")}}


def entry(key, data=None):
    data = data or catalog()
    return next(item for item in data["sony"] if item["id"] == key)


def test_the_catalog_is_in_sync_with_the_apps():
    """The apps' names and launchers are the portal's: dev\\deps\\run.ps1 --sync-upstreams fixes this."""
    assert upstreams.dump(upstreams.sync(upstreams.load())) == CATALOG.read_text(encoding="utf-8")


def test_every_emulator_app_is_listed(tmp_path):
    """Every app with an emulator.py has its card, with its pins read from that file (owner, 28-11-2026)."""
    listed = {item["apps"][0]["app"] for item in upstreams.load()["github"]}
    assert listed == upstreams.emulator_apps()
    assert upstreams.emulator_apps(checkout(tmp_path)) == {"pcsx2"}
    for item in [*upstreams.load()["github"], *catalog()["github"]]:
        assert item["compare"] in ("version", "build", "published") and isinstance(item["stable"], bool)
        assert all(item["apps"][0][field] for field in ("repo", "pin", "version", "name", "launcher"))


def test_a_new_pin_makes_the_catalog_stale(tmp_path):
    data = only(catalog(), "pcsx2", "dualsense")
    next(item for item in data["github"] if item["id"] == "pcsx2")["apps"][0]["pin"] = "2.0.0"
    assert upstreams.sync(data, checkout(tmp_path)) == only(catalog(), "pcsx2", "dualsense")


def test_a_constant_made_of_a_slice_is_read(tmp_path):
    """RPCS3's ASSET names its commit by the first eight characters (COMMIT[:8]); a slice not by numbers is left out."""
    module = tmp_path / "emulator.py"
    module.write_text('COMMIT = "67d376314e61"\nASSET = f"rpcs3-{COMMIT[:8]}_win64.7z"\nODD = COMMIT[:"x"]\n',
                      encoding="utf-8")
    values = upstreams.constants(module)
    assert values["ASSET"] == "rpcs3-67d37631_win64.7z" and "ODD" not in values


def test_the_synced_catalog_is_written_with_lf(tmp_path):
    """On Windows too: every text file is LF (the suite's text rule)."""
    data = only(catalog(), "pcsx2", "dualsense")
    next(item for item in data["github"] if item["id"] == "pcsx2")["apps"][0]["pin"] = "2.0.0"
    path = tmp_path / "upstreams.json"
    path.write_bytes(upstreams.dump(data).encode("utf-8"))
    assert upstreams.write(path, checkout(tmp_path))
    assert b"\r" not in path.read_bytes() and upstreams.load(path) == only(catalog(), "pcsx2", "dualsense")


def test_newer_by_version_build_and_date():
    assert upstreams.newer("version", {"tag_name": "v2.8.3"}, "2.8.2")
    assert not upstreams.newer("version", {"tag_name": "v.0.21.0"}, "0.21.0")
    assert not upstreams.newer("version", {"tag_name": "v0.0.43"}, "0.0.43")
    assert upstreams.newer("build", {"tag_name": "4460"}, "4377")
    assert not upstreams.newer("build", {"tag_name": "continuous"}, "4377")
    assert upstreams.newer("published", {"published_at": "2026-11-28T02:44:00Z"}, "2026-11-27")
    assert not upstreams.newer("published", {"published_at": "2026-11-27T23:59:00Z"}, "2026-11-27")      # same day
    assert upstreams.newer("published", {"published_at": "2026-11-28T01:06:00Z"}, "2026-11-19T20:05:38Z")


def _github(entry_id):
    return next(item for item in catalog()["github"] if item["id"] == entry_id)


def test_a_newer_build_offers_move_pin_and_fix_never_moves_it(tmp_path):
    """Move pin (owner, 03-12-2026): the checkout's tools/move_pin.py for that emulator, on a card of its own."""
    import sys

    from nexus_deps import CHECKOUT, system
    xenia = _github("xenia")
    pin = xenia["apps"][0]["pin"]
    later = lambda url: {"tag_name": "b85977e", "published_at": "2099-01-01T00:00:00Z"}      # noqa: E731
    source = upstreams.check_github(xenia, fetch=later)
    assert source.move.kind == "pin" and "in this checkout" in source.move.title
    assert source.move.command == (sys.executable, str(CHECKOUT / "tools" / "move_pin.py"), "xenia")
    assert source.step is None and system.steps((source,)) == ()                 # Fix and the reminder leave it
    assert "Move pin" in source.about
    assert upstreams.check_github(xenia, fetch=later, checkout=tmp_path).move is None        # no such tool there
    same = upstreams.check_github(xenia, fetch=lambda url: {"tag_name": "x", "published_at": pin})
    assert same.updates == () and same.move is None                               # nothing newer: nothing to move


def test_move_pin_is_offered_for_every_emulator_the_tool_knows():
    """The ids Move pin is offered for are the ones tools/move_pin.py takes, and every emulator's card has one."""
    import sys

    from nexus_deps import CHECKOUT
    sys.path.insert(0, str(CHECKOUT / "tools"))
    try:
        import move_pin
    finally:
        sys.path.pop(0)
    assert set(upstreams.MOVABLE) == set(move_pin.PINS)
    assert {item["id"] for item in upstreams.load()["github"]} == set(upstreams.MOVABLE)     # the suite's own catalog


def test_an_emulator_card_compares_the_pin_with_github():
    vita = _github("vita3k")
    pin = vita["apps"][0]["pin"]
    newer_tag = str(int(pin) + 83)
    seen = []
    source = upstreams.check_github(vita, fetch=lambda url: seen.append(url) or {
        "tag_name": newer_tag, "published_at": "2026-11-28T00:00:00Z", "html_url": "https://github.com/x/releases/1"})
    assert seen == [f"https://api.github.com/repos/{vita['apps'][0]['repo']}/releases/latest"]
    assert source.group == "emulators" and source.step is None
    assert [(u.current, u.latest) for u in source.updates] == [(vita["apps"][0]["version"], newer_tag)]
    assert "no stable releases" in source.detail and "after a test on a board" in source.note
    assert 'href="https://github.com/x/releases/1"' in source.about
    assert source.links == (("Vita3K on GitHub", "https://github.com/Vita3K/Vita3K"),        # the project, not
                            ("The latest release", "https://github.com/x/releases/1"))       # its builds' repository
    pcsx2 = _github("pcsx2")                    # nightlies (owner, 28-11-2026): the newest release of all
    asked = []
    same = upstreams.check_github(pcsx2, fetch=lambda url: asked.append(url)
                                  or [{"tag_name": "v" + pcsx2["apps"][0]["pin"]}])
    assert same.updates == () and "Latest nightly on GitHub" in same.detail
    assert asked == ["https://api.github.com/repos/PCSX2/pcsx2/releases?per_page=1"]
    later = upstreams.check_github(pcsx2, fetch=lambda url: [{"tag_name": "v2.9.999"}])
    assert [u.latest for u in later.updates] == ["v2.9.999"] and "after a test on a board" in later.note
    shad = _github("shadps4")                   # its Install takes the newest nightly itself
    newer = upstreams.check_github(shad, fetch=lambda url: [{"tag_name": "Pre-release-shadPS4-2099-01-01-abc",
                                                              "published_at": "2099-01-01T00:00:00Z"}])
    assert newer.updates and newer.note.startswith("A newer nightly is out. Install in")
    failed = upstreams.check_github(_github("pcsx2"), fetch=lambda url: (_ for _ in ()).throw(OSError("offline")))
    assert failed.error.startswith("GitHub could not be asked") and failed.group == "emulators"


def _own(key):
    """The emulator's entry in the suite's own catalog."""
    return next(item for item in upstreams.load()["github"] if item["id"] == key)


def test_a_card_shows_both_kinds_of_release_where_the_emulator_has_both():
    """Owner, 03-12-2026: always both, the latest stable release and the latest build or nightly."""
    api = "https://api.github.com/repos/"

    def github(answers):
        return lambda url: answers[url.removeprefix(api)]

    rpcs3 = upstreams.check_github(_own("rpcs3"), fetch=github({
        "RPCS3/rpcs3/releases/latest": {"tag_name": "v0.0.44", "html_url": "https://github.com/l"},
        "RPCS3/rpcs3-binaries-win/releases/latest": {"tag_name": "build-67d3", "name": "0.0.44-20684",
                                                     "html_url": "https://github.com/b"}}))
    assert rpcs3.detail.endswith("Latest stable on GitHub: v0.0.44. Latest build on GitHub: 0.0.44-20684.")
    assert rpcs3.links[1:] == (("The latest release", "https://github.com/l"),
                               ("The latest build", "https://github.com/b"))
    pcsx2 = upstreams.check_github(_own("pcsx2"), fetch=github({
        "PCSX2/pcsx2/releases?per_page=1": [{"tag_name": "v2.0.0"}],
        "PCSX2/pcsx2/releases/latest": {"tag_name": "v2.99.0", "html_url": "https://github.com/s"}}))
    assert pcsx2.detail.endswith("Latest nightly on GitHub: v2.0.0. Latest stable on GitHub: v2.99.0.")
    assert pcsx2.links[-1] == ("The latest stable release", "https://github.com/s")
    assert pcsx2.updates == ()                                  # the other kind never makes a card newer

    def offline_beside(url):
        if url.endswith("releases/latest"):
            raise OSError("offline")
        return [{"tag_name": "v2.0.0"}]
    half = upstreams.check_github(_own("pcsx2"), fetch=offline_beside)
    assert not half.error and half.detail.endswith("Latest stable on GitHub: could not be asked.")
    for one in ("ppsspp", "vita3k", "xenia", "kytyps5"):        # one kind of release only
        assert "other" not in _own(one)
    assert upstreams.other_release(_own("xenia"), fetch=lambda url: 1 / 0) == ("", ())


def test_the_suites_firmware_is_listed_with_its_apps():
    """The DualSense's firmware with Win Controller Manager, the consoles' with Win PS Remote Play."""
    listed = {item["id"]: [app["app"] for app in item["apps"]] for item in upstreams.load()["sony"]}
    assert listed == {"dualsense": ["controller"], "ps4": ["consoles"], "ps5": ["consoles"], "psportal": []}


def test_gh_is_asked_for_its_token_once(monkeypatch):
    """The cards are asked at the same time: the first one asks gh, the others wait for its answer."""
    import subprocess
    import time
    from concurrent.futures import ThreadPoolExecutor
    asked = []

    def run(argv, **_kwargs):
        asked.append(argv)
        time.sleep(0.05)
        return subprocess.CompletedProcess(argv, 0, "token\n", "")
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.setattr(upstreams, "_token", None)
    monkeypatch.setattr(upstreams.shutil, "which", lambda name: name)
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(lambda _n: upstreams.github_token(run), range(4))) == ["token"] * 4
    assert len(asked) == 1


def test_the_reminder_names_a_newer_build_once(tmp_path):
    state = tmp_path / "state.json"
    catalog_ = {"github": [_github("xenia")], "sony": []}
    fetch = lambda url: {"tag_name": "b85977e", "published_at": "2099-01-01T00:00:00Z"}      # noqa: E731
    assert upstreams.read("notified", catalog_, state=state, fetch=fetch)[0].updates
    assert upstreams.read("notified", catalog_, state=state, fetch=fetch)[0].updates == ()
    assert upstreams.read("seen", catalog_, state=state, fetch=fetch)[0].updates                  # the window keeps it


def test_a_renamed_app_makes_the_catalog_stale(tmp_path):
    data, root = only(catalog(), "pcsx2", "dualsense"), checkout(tmp_path)
    entry("dualsense", data)["apps"][0]["name"] = "Old name"
    assert upstreams.sync(data, root) != data
    assert entry("dualsense", upstreams.sync(data, root))["apps"][0]["name"] == entry("dualsense")["apps"][0]["name"]


def test_sonys_firmware_is_news_once(tmp_path):
    """The first look learns the versions; a later one names what changed; the one after says nothing again."""
    state = tmp_path / "state.json"
    catalog_ = {"sony": [entry("dualsense"), entry("ps4")]}
    first = upstreams.read("seen", catalog_, get=lambda url: INFO if url.endswith(".json") else PS4, state=state)
    assert all(source.updates == () for source in first)
    assert first[0].detail.startswith("Latest: DualSense (0x0004) 0x0630") and first[1].detail == "Latest: PS4 14.02."
    newer_info = INFO.replace(b'"0x0217"', b'"0x0218"')
    second = upstreams.read("seen", catalog_, get=lambda url: newer_info if url.endswith(".json") else PS4,
                            state=state)
    assert [(u.name, u.current, u.latest) for u in second[0].updates] == [("DualSense Edge (0x0044)", "0x0217",
                                                                          "0x0218")]
    assert "USB cable" in second[0].note and second[0].manual
    third = upstreams.read("seen", catalog_, get=lambda url: newer_info if url.endswith(".json") else PS4,
                           state=state)
    assert third[0].updates == ()
    # The reminder keeps its own memory: the window's look does not use up its news
    assert upstreams.read("notified", catalog_, get=lambda url: newer_info if url.endswith(".json") else PS4,
                          state=state)[0].updates == ()                    # its first look


def test_the_ps4_list_is_read_by_its_one_attribute():
    assert upstreams.parse_ps4(PS4) == {"PS4": "14.02"}
    for bad in (b"<x/>", b'<system_pup label="14.02; rm -rf"/>', b"<!DOCTYPE x [<!ENTITY a 'b'>]><x>&a;</x>"):
        try:
            upstreams.parse_ps4(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_the_system_software_pages_give_their_newest_version(tmp_path):
    """The PS5's and the Portal's pages: the first version a person reads, not the site's own numbers."""
    assert upstreams.parse_page(PAGE, "PS5") == {"PS5": "26.07"}
    assert upstreams.parse_page(b"<h3>Version 7.3.2</h3><p>Version 7.3.0</p>", "PlayStation Portal") == {
        "PlayStation Portal": "7.3.2"}
    for bad in (b"<p>No versions here</p>", b'<script>{"Version": "26.08"}</script>', b'<meta version="3.48.0">'):
        try:
            upstreams.parse_page(bad, "PS5")
        except ValueError:
            continue
        raise AssertionError(bad)
    state = tmp_path / "state.json"
    catalog_ = {"sony": [entry("ps5")]}
    first = upstreams.read("seen", catalog_, get=lambda url: PAGE, state=state)
    assert first[0].detail == "Latest: PS5 26.07." and first[0].updates == ()
    newer = PAGE.replace(b"Version: 26.07", b"Version: 26.08")
    assert [(u.current, u.latest) for u in upstreams.read("seen", catalog_, get=lambda url: newer,
                                                          state=state)[0].updates] == [("26.07", "26.08")]


def test_every_card_links_to_sonys_pages():
    for item in catalog()["sony"]:
        source = upstreams.check_sony(item, None, get=lambda url: INFO if url.endswith(".json") else PAGE
                                      if item["kind"] == "page" else PS4)
        assert item["pages"] and all(f'href="{page["url"]}"'.replace("&", "&amp;") in source.about
                                     for page in item["pages"])
        assert all(page["url"].startswith("https://www.playstation.com/") and "srsltid" not in page["url"]
                   for page in item["pages"])
        assert source.links == tuple((page["text"], page["url"]) for page in item["pages"])   # on the card too

def test_every_emulator_card_links_to_its_project_on_github():
    """Owner, 28-11-2026: the GitHub link on each emulator's card, also when GitHub could not be asked."""
    for item in catalog()["github"]:
        offline = upstreams.check_github(item, fetch=lambda url: (_ for _ in ()).throw(OSError("offline")))
        project = item.get("project") or item["apps"][0]["repo"]
        assert offline.links == ((f"{item['name']} on GitHub", f"https://github.com/{project}"),)


def test_the_info_says_which_build_the_app_installs():
    """shadPS4 Manager installs the newest nightly, the other managers the build they were tested with."""
    entry = {"what": "an emulator", "apps": [{"name": "Win X", "version": "1.0", "repo": "a/b"}]}
    assert "installs the build it was tested with" in upstreams._github_about(entry, {})
    newest = upstreams._github_about({**entry, "newest": True}, {})
    assert "installs the newest nightly" in newest and "comes with a release" not in newest
