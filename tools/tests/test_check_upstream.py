# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/check_upstream.py on a fake GitHub, no network: a pin read from an app's files, a pinned release against a
newer one (with and without a tag prefix), a pinned build (a later build, a replaced or vanished asset), the exit
codes and the report for the Upstream review issue. The suite has no app that pins an upstream yet, so the pins here
are the tests' own."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_upstream  # noqa: E402

RELEASE = check_upstream.Release("Tool", "Win Tool Manager", "maker/tool", "1.20.4",
                                 "VERSION in apps/tool/tool_manager/emulator.py")
PREFIXED = check_upstream.Release("Patch", "Win Patch", "maker/patches", "v1.3.1",
                                  "PATCH in apps/patch/win-patch.sh", "patch-")
NUMBERED = check_upstream.Build("Daily", "the Win Daily Manager", "maker/daily", "4186", "Daily.zip", "ab" * 32,
                                where="BUILD, SHA256 in apps/daily/daily_manager/emulator.py")
COMMITS = check_upstream.Build("Nightly", "the Win Nightly Manager", "maker/nightly", "e6cd2e4", "Nightly.zip",
                               "cd" * 32, "2026-10-01T00:00:00Z",
                               "BUILD, SHA256 in apps/nightly/nightly_manager/emulator.py (and PUBLISHED)")


def test_the_suite_pins_no_upstream_yet(capsys, tmp_path):
    """Without a check the tool is in step and the report is empty: the weekly workflow opens no issue."""
    report = tmp_path / "upstream.md"
    assert check_upstream.CHECKS == {}
    assert check_upstream.main(["--report", str(report)]) == 0 and report.read_text() == ""
    assert capsys.readouterr().out == ""


def test_a_pin_is_read_from_the_apps_files(tmp_path, monkeypatch):
    """A module's constants without importing it, and a script's value or the default of its ${NAME:-value}."""
    module = tmp_path / "emulator.py"
    module.write_text('import PyQt6_that_is_not_here\nREPO = "maker/tool"\nVERSION = "1.20.4"\nBUILD = 4186\n'
                      'NAMES = ("a", "b")\n', encoding="utf-8")
    assert check_upstream._string_constants(module) == {"REPO": "maker/tool", "VERSION": "1.20.4"}
    assert check_upstream._string_constants(module, (str, int))["BUILD"] == 4186
    script = tmp_path / "build.sh"
    script.write_text('TOOL_VERSION=7.1.2\nOTHER_VERSION="${OTHER_VERSION:-1.2.0}"\n', encoding="utf-8")
    monkeypatch.setattr(check_upstream, "SUITE", tmp_path)
    assert check_upstream.shell_value(script, "TOOL_VERSION") == "7.1.2"
    assert check_upstream.shell_value(script, "OTHER_VERSION") == "1.2.0"
    with pytest.raises(ValueError, match="build.sh sets no MISSING"):
        check_upstream.shell_value(script, "MISSING")


def test_exit_codes(monkeypatch, capsys, tmp_path):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    answers = latest_github(RELEASE, f"v{RELEASE.pinned}")
    get = lambda url: json.dumps(answers[url]).encode()
    monkeypatch.setattr(check_upstream, "CHECKS", {"tool": ("Tool", lambda: check_upstream.check_release(RELEASE, get))})
    assert check_upstream.main(["tool"]) == 0 and "In step." in summary.read_text()
    answers.update(latest_github(RELEASE, "v1.20.5"))
    assert check_upstream.main(["tool"]) == 1

    def offline():
        raise check_upstream.CheckError("https://api.github.com/...: GitHub answered 403")
    monkeypatch.setattr(check_upstream, "CHECKS", {"tool": ("Tool", offline)})
    assert check_upstream.main(["tool"]) == 2 and "could not be checked" in capsys.readouterr().err
    assert check_upstream.main(["nothing"]) == 2 and "Unknown: nothing" in capsys.readouterr().err


# --- A release: a pin a newer release moves -------------------------------------------------------------------

def latest_github(pin, tag: str):
    answer = {"tag_name": tag, "published_at": "2026-11-20T10:00:00Z", "html_url": f"https://github.com/x/{tag}"}
    return {f"{check_upstream.API.format(repo=pin.repo)}/releases/latest": answer}


def test_a_newer_release_moves_a_pin():
    pin = RELEASE
    answers = latest_github(pin, f"v{pin.pinned}")
    report = check_upstream.check_release(pin, lambda url: json.dumps(answers[url]).encode())
    assert report.drift == [] and "In step." in report.text()
    newer = ".".join(pin.pinned.split(".")[:-1] + [str(int(pin.pinned.split(".")[-1]) + 1)])
    answers = latest_github(pin, f"v{newer}")
    report = check_upstream.check_release(pin, lambda url: json.dumps(answers[url]).encode())
    assert report.drift[0].startswith(f"v{newer} is out (2026-11-20): a new version of Win Tool Manager")
    assert pin.where in report.drift[0]


def test_a_prefix_takes_its_own_tags_only():
    pin = PREFIXED
    url = f"{check_upstream.API.format(repo=pin.repo)}/releases?per_page=100"

    def get(releases):
        return lambda asked: json.dumps({url: releases}[asked]).encode()
    same = {"tag_name": f"patch-{pin.pinned}", "published_at": "2026-10-01T00:00:00Z"}
    other = [{"tag_name": "v99.0", "published_at": ""},                                   # not the prefix's tag
             {"tag_name": "patch-v9.0", "prerelease": True, "published_at": ""},
             {"tag_name": "patch-v131-auto-975ec91", "published_at": ""}]                # a candidate, not v131
    assert check_upstream.check_release(pin, get([same, *other])).drift == []
    newer = {"tag_name": "patch-v9.1", "published_at": "2026-11-01T00:00:00Z", "html_url": "u"}
    report = check_upstream.check_release(pin, get([same, newer, *other]))
    assert report.latest == "v9.1" and report.drift[0].startswith("v9.1 is out (2026-11-01)")
    assert check_upstream.check_release(pin, get([])).latest == ""


def test_the_report_for_the_issue(monkeypatch, tmp_path):
    moved = check_upstream.Report("v1.0", name="Tool", short="Tool", latest="v1.1", drift=["v1.1 is out"])
    fine = check_upstream.Report("v2.0", name="Patch", short="Patch", latest="v2.0", fine=["in step"])
    calls = {"tool": lambda: moved, "patch": lambda: fine}

    def offline():
        raise check_upstream.CheckError("GitHub answered 403")
    calls["daily"] = offline
    monkeypatch.setattr(check_upstream, "CHECKS", {k: (k.upper(), v) for k, v in calls.items()})
    report = tmp_path / "upstream.md"
    assert check_upstream.main(["--report", str(report), "tool", "patch"]) == 1
    text = report.read_text()
    assert "### Tool\n\nPinned v1.0, latest stable v1.1.\n\n- v1.1 is out" in text and "Patch" not in text
    assert check_upstream.main(["--report", str(report), "patch"]) == 0 and report.read_text() == ""
    assert check_upstream.main(["--report", str(report), "tool", "daily"]) == 2
    assert "Not checked this week: DAILY (GitHub answered 403)" in report.read_text()
    assert check_upstream.main(["--report"]) == 2


# --- A build: the one an app brings of a project that publishes a build per change -----------------------------------

def build_github(pin, latest: str, published: str, digest: str | None = "pinned", gone: bool = False):
    api = check_upstream.API.format(repo=pin.repo)
    asset = {"name": pin.asset, "digest": f"sha256:{pin.sha256}" if digest == "pinned" else digest}
    answers = {f"{api}/releases/latest": {"tag_name": latest, "published_at": published, "html_url": f"u/{latest}"},
               f"{api}/releases/tags/{pin.build}": {"assets": [] if digest == "no asset" else [asset]}}

    def get(url: str) -> bytes:
        if gone and url.endswith(f"/tags/{pin.build}"):
            raise check_upstream.CheckError(f"{url}: GitHub answered 404")
        return json.dumps(answers[url]).encode()
    return get


def test_a_higher_build_number_is_newer():
    pin = NUMBERED
    report = check_upstream.check_build(pin, build_github(pin, pin.build, "2026-10-01T00:00:00Z"))
    assert report.drift == [] and "newest build" in report.text() and "In step." in report.text()
    later = str(int(pin.build) + 3)
    report = check_upstream.check_build(pin, build_github(pin, later, "2026-11-04T12:00:00Z"))
    assert report.drift[0].startswith(f"build {later} is out (2026-11-04, 3 builds later): a new version of the Win Daily")
    assert check_upstream.check_build(pin, build_github(pin, "continuous", "2026-11-04T12:00:00Z")).drift == []


def test_a_build_published_later_is_newer():
    pin = COMMITS
    assert check_upstream.check_build(pin, build_github(pin, pin.build, pin.published)).drift == []
    assert check_upstream.check_build(pin, build_github(pin, "0000001", "2020-01-01T00:00:00Z")).drift == []
    report = check_upstream.check_build(pin, build_github(pin, "abc1234", "2099-01-01T00:00:00Z"))
    assert report.drift[0].startswith("build abc1234 is out (2099-01-01): a new version of the Win Nightly Manager")


@pytest.mark.parametrize("pin", [NUMBERED, COMMITS], ids=lambda pin: pin.name)
def test_the_pinned_asset(pin):
    same = (pin.build, pin.published or "2026-10-01T00:00:00Z")
    assert "still the pinned file" in check_upstream.check_build(pin, build_github(pin, *same)).fine[-1]
    assert "without a SHA-256" in check_upstream.check_build(pin, build_github(pin, *same, digest=None)).fine[-1]
    replaced = check_upstream.check_build(pin, build_github(pin, *same, digest="sha256:" + "0" * 64))
    assert "the asset was replaced" in replaced.drift[0]
    assert "anymore" in check_upstream.check_build(pin, build_github(pin, *same, digest="no asset")).drift[0]
    assert "is gone from GitHub" in check_upstream.check_build(pin, build_github(pin, *same, gone=True)).drift[0]
