# SPDX-License-Identifier: GPL-3.0-or-later
"""The other releases the apps pin (pins.py): read from the apps' own files and asked at their upstream, here with
GitHub's answers made up. In this suite that is the file each emulator manager downloads, and the webcam's firmware."""

from __future__ import annotations

import hashlib
import urllib.error

import pytest

from nexus_deps import CHECKOUT, pins, upstreams
from nexus_deps.system import Update


def gone(url: str) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(url, 404, "Not Found", {}, None)


# --- The files the emulator managers download ---------------------------------------------------------------------

def files_github(replaced: str = "", lost: str = "", no_asset: str = "", no_digest: str = "", nightly: str = "ok"):
    """GitHub for check_files: each pinned release with its file, and shadPS4's releases."""
    answers = {}
    for app, (repo_name, tag_name) in pins.FILES.items():
        values = upstreams.constants(pins.emulator_module(CHECKOUT, app))
        digest = None if app == no_digest else "sha256:" + ("0" * 64 if app == replaced else values["SHA256"])
        assets = [] if app == no_asset else [{"name": values["ASSET"], "digest": digest}]
        url = f"{pins.API.format(repo=values[repo_name])}/releases/tags/{values[tag_name]}"
        answers[url] = None if app == lost else {"assets": assets}
    shad = {"tag_name": "Pre-release-shadPS4-2026-12-05-abc", "prerelease": True,
            "assets": {"ok": [{"name": "shadps4-win64-sdl-2026-12-05-abc.zip", "digest": "sha256:" + "1" * 64}],
                       "no digest": [{"name": "shadps4-win64-sdl-2026-12-05-abc.zip"}], "no zip": []}.get(nightly, [])}
    releases = [{"tag_name": "v.0.15.0"}] + ([] if nightly == "none" else [shad])

    def fetch(url: str) -> object:
        if url.endswith("shadPS4/releases?per_page=30"):
            return releases
        if answers[url] is None:
            raise gone(url)
        return answers[url]
    return fetch


def test_the_pinned_files_of_the_emulator_managers():
    same = pins.check_files(CHECKOUT, files_github())
    assert same.drift == [] and same.latest == "the same files" and len(same.fine) == 6
    assert same.fine[-1].endswith("what Install takes") and "xenia " in same.pinned
    replaced = pins.check_files(CHECKOUT, files_github(replaced="xenia"))
    assert "the asset was replaced" in replaced.drift[0] and replaced.latest == "changed for xenia"
    assert replaced.rows[0].latest == "replaced"
    assert "anymore" in pins.check_files(CHECKOUT, files_github(no_asset="xenia")).drift[0]
    assert "is gone from" in pins.check_files(CHECKOUT, files_github(lost="xenia")).drift[0]
    plain = pins.check_files(CHECKOUT, files_github(no_digest="xenia"))
    assert plain.drift == [] and any("without a SHA-256 (the app checks its own)" in line for line in plain.fine)


def test_the_nightly_asset_is_the_one_install_takes():
    """The zip the Windows manager installs: the same pattern as its emulator.py's."""
    source = pins.emulator_module(CHECKOUT, "shadps4").read_text(encoding="utf-8")
    assert f'_ASSET = re.compile(r"{pins.SHAD_ASSET.pattern}")' in source
    assert pins.SHAD_ASSET.fullmatch("shadps4-win64-sdl-2026-12-05-abc.zip")
    assert not pins.SHAD_ASSET.fullmatch("shadps4-linux-sdl-2026-12-05-abc.zip")


@pytest.mark.parametrize("nightly, said", [("none", "GitHub has no shadPS4 nightly"),
                                           ("no zip", "has no Windows SDL zip"),
                                           ("no digest", "is published without a SHA-256")])
def test_a_nightly_install_cannot_take(nightly, said):
    report = pins.check_files(CHECKOUT, files_github(nightly=nightly))
    assert len(report.drift) == 1 and said in report.drift[0] and report.latest == "changed for shadps4"


# --- The cards ----------------------------------------------------------------------------------------------------

def pin(key: str) -> pins.Pin:
    return next(item for item in pins.PINS if item.id == key)


def test_a_card_in_step_and_one_that_moved():
    fine = pins.check_files(CHECKOUT, files_github())
    source = pins.card(pin("files"), check=lambda path, checkout: fine)
    assert (source.key, source.name, source.group) == ("pin-files", "Emulator downloads", "emulators")
    assert source.updates == () and source.note == "" and not source.outdated
    assert source.detail.startswith("Pinned: xenia ") and source.detail.endswith("On GitHub: the same files.")
    assert "The pin is in each manager&#x27;s emulator.py." in source.about
    assert ("Win Xenia Manager, Win PCSX2 Manager, Win PPSSPP Manager, Win RPCS3 Manager, Win Vita3K Manager and Win "
            "shadPS4 Manager") in source.about and "<b>In step</b>" in source.about

    moved = pins.check_files(CHECKOUT, files_github(replaced="xenia"))
    source = pins.card(pin("files"), check=lambda path, checkout: moved)
    assert source.updates == (Update("xenia's xenia_canary_windows.7z", "the pinned file", "replaced"),)
    assert source.manual and source.step is None                     # by hand: no step
    assert source.note == "Emulator downloads moved. The i beside the name says what to do."
    assert "<b>What moved</b>" in source.about


def test_a_card_that_could_not_be_asked_and_an_app_the_checkout_lacks(tmp_path):
    def offline(path, checkout):
        raise OSError("offline")
    failed = pins.card(pin("files"), check=offline)
    assert failed.error == "It could not be asked: offline" and failed.group == "emulators" and failed.updates == ()
    assert pins.card(pin("files"), checkout=tmp_path) is None
    assert pins.read(checkout=tmp_path) == ()


def test_the_webcam_apps_pin_is_read_from_its_file():
    [firmware] = pins.load_firmware(CHECKOUT / "apps" / "webcam" / "webcam" / "firmware.py")
    assert firmware.model == "cfi-zey1" and firmware.repo == "prosperodev/hdcamera"
    assert len(firmware.commit) == 40 and len(firmware.sha256) == 64 and firmware.path.endswith(".bin")


def test_webcam_firmware():
    """The file at the pinned commit, and the same file on the default branch: changed or gone there is a row."""
    firmware = [pins.Firmware("cam", "someone/fw", "a" * 40, "fw/cam.bin", hashlib.sha256(b"fw").hexdigest())]

    def raw(head: bytes | None, pinned: bytes = b"fw"):
        def get(url: str) -> bytes:
            if url == f"https://raw.githubusercontent.com/someone/fw/{'a' * 40}/fw/cam.bin":
                return pinned
            if url == "https://raw.githubusercontent.com/someone/fw/HEAD/fw/cam.bin":
                if head is None:
                    raise gone(url)
                return head
            raise AssertionError(url)
        return get
    same = pins.check_webcam(firmware, raw(b"fw"))
    assert same.drift == [] and same.latest == "the same files"
    changed = pins.check_webcam(firmware, raw(b"new"))
    assert changed.drift[0].startswith("cam's fw/cam.bin changed on someone/fw's default branch: a new version of")
    assert changed.latest == "changed for cam" and changed.rows[0].latest == "changed"
    [line] = pins.check_webcam(firmware, raw(None)).drift
    assert "is gone from someone/fw's default branch" in line
    replaced = pins.check_webcam(firmware, raw(b"fw", pinned=b"other")).drift
    assert "is not the pinned file" in replaced[0]


def test_the_cards_name_the_suites_apps():
    assert [item.id for item in pins.PINS] == ["files", "webcam"]
    assert all(item.path(CHECKOUT) is not None for item in pins.PINS)
    for item in pins.PINS:                      # every app a card names is in the suite
        for app in item.apps:
            assert upstreams._portal_app(CHECKOUT, app)["name"]


def test_the_reminder_names_what_moved_once(tmp_path):
    moved = pins.Report("1.2.0", latest="1.3.0")
    moved.moved("xenia", "1.2.0", "1.3.0", "xenia 1.3.0 is out")
    one = (pins.Pin("xenia", "Xenia", "a file", ("xenia",), lambda checkout: CHECKOUT / "README.md",
                    lambda path, checkout: moved, ("", "")),)
    state = tmp_path / "state.json"
    [first] = pins.read("notified", state=state, pins=one)
    [again] = pins.read("notified", state=state, pins=one)
    [window] = pins.read("seen", state=state, pins=one)
    assert first.updates and not again.updates and again.note == "" and window.updates
