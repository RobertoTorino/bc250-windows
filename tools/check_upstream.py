#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Upstream check: are the apps that pin an upstream release still in step with it?

    python3 tools/check_upstream.py [--report FILE] [NAME ...]

No app of the suite pins an upstream yet, so CHECKS is empty and the tool reports nothing. An app that pins one gets
an entry there, and the path of the file that holds its pin beside SUITE. Two kinds of pin are ready:

 * a release (Release, check_release): the app brings one release of a GitHub repository, read from its files
   without importing them (_string_constants for a Python module, shell_value for a script). The newest stable
   release (with a prefix: the newest tag that starts with it) newer than the pin means a new version of the app,
   tried on the board first.
 * a build (Build, check_build): the app brings one build of a project that publishes a build per change, with the
   asset's name and SHA-256. A later build is reported; the pinned build must still be there, its asset the pinned
   file (GitHub's digest of it, which older uploads lack: the app checks the download itself).

Exit code 0: all in step; 1: an upstream moved (the report says what); 2: one could not be checked (network, GitHub's
rate limit) or a name is unknown. --report FILE writes what moved as Markdown, for the Upstream review issue (empty
when nothing moved).

The weekly workflow .github/workflows/upstream.yml runs it; with GITHUB_TOKEN set it asks GitHub's API as that token.
Nothing is changed or published."""

from __future__ import annotations

import ast
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

SUITE = Path(__file__).resolve().parent.parent
RELEASE_TAG = re.compile(r"v?\d+(\.\d+)+")      # after the prefix: a release's version, nothing more
API = "https://api.github.com/repos/{repo}"
TIMEOUT = 30

Fetch = Callable[[str], bytes]


class CheckError(Exception):
    pass


def fetch(url: str) -> bytes:
    headers = {"User-Agent": "win-check-upstream"}
    github = "github" in url.split("/")[2]      # GitHub's API and raw files; another server as it is
    if github:
        headers["Accept"] = "application/vnd.github+json"
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise CheckError(f"{url}: {'GitHub' if github else 'the server'} answered {error.code}") from error
    except (urllib.error.URLError, OSError) as error:
        raise CheckError(f"{url}: {getattr(error, 'reason', error)}") from error


def _string_constants(path: Path, kinds: type | tuple[type, ...] = str) -> dict[str, str]:
    """A module's top-level string constants (or of *kinds*), without importing it (the apps import PyQt6 and core)."""
    values = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, kinds)):
            values[node.targets[0].id] = node.value.value
    return values


def _version(tag: str) -> tuple[int, ...]:
    parts = tag.lstrip("v.").split("-")[0].split(".")
    return tuple(int(p) for p in parts if p.isdigit())


@dataclass
class Report:
    pinned: str
    name: str
    short: str
    held: str = "pinned"                        # "known": the newest release the app was checked against
    newest: str = "latest stable"               # what *latest* is: the daily builds' "newest build", the branch heads
    latest: str = ""
    drift: list[str] = field(default_factory=list)
    fine: list[str] = field(default_factory=list)

    def text(self) -> str:
        head = (f"{self.name}: {self.held} {self.pinned}, {self.newest} {self.latest or 'unknown'}. "
                + ("In step." if not self.drift else f"{self.short} moved:"))
        return "\n".join([head] + [f"  - {line}" for line in self.drift] + [f"  ok {line}" for line in self.fine])


@dataclass
class Release:
    """A pinned release that only a newer one can move: what an app brings, read from its files."""
    name: str                                   # "Fan Control"
    app: str                                    # "Win Fan Control"
    repo: str                                   # where its releases are
    pinned: str                                 # "1.20.4", "v1.3.1"
    where: str                                  # the constant to move: "VERSION in apps/<app>/.../<file>.py"
    prefix: str = ""                            # only the tags that start with it, newest by number


def check_release(pin: Release, get: Fetch = fetch) -> Report:
    report = Report(pin.pinned, name=pin.name, short=pin.name)
    api = API.format(repo=pin.repo)
    if pin.prefix:
        releases = json.loads(get(f"{api}/releases?per_page=100"))
        # Only a version after the prefix ("tool-v1.3.1"): a tag with more after it is a development candidate
        # ("tool-v131-auto-975ec91"), never a newer release.
        candidates = [r for r in releases if not r.get("draft") and not r.get("prerelease")
                      and str(r.get("tag_name", "")).startswith(pin.prefix)
                      and RELEASE_TAG.fullmatch(str(r["tag_name"])[len(pin.prefix):])]
        latest = max(candidates, key=lambda r: _version(str(r["tag_name"])[len(pin.prefix):]), default={})
        tag = str(latest.get("tag_name", ""))[len(pin.prefix):]
    else:
        latest = json.loads(get(f"{api}/releases/latest"))
        tag = str(latest.get("tag_name", ""))
    report.latest = tag
    if tag and _version(tag) > _version(pin.pinned):
        report.drift.append(f"{tag} is out ({str(latest.get('published_at', ''))[:10]}): a new version of {pin.app} "
                            f"brings it, after it is tried on the board ({pin.where}). {latest.get('html_url', '')}")
    else:
        report.fine.append(f"no stable release newer than {pin.pinned}")
    return report


@dataclass
class Build:
    """The build an app brings of a project that publishes a build per change, read from the app's files."""
    name: str                                   # the project
    app: str                                    # the app, as the report names it
    repo: str                                   # where its builds are released
    build: str                                  # the tag: "4186", "e6cd2e4"
    asset: str
    sha256: str
    published: str = ""                         # when tags are commits, so a later build is one published later
    where: str = ""


def _newer_build(pin: Build, tag: str, published: str) -> bool:
    if pin.published:
        return bool(tag) and tag != pin.build and published > pin.published     # ISO 8601 in UTC: compared as text
    return tag.isdigit() and int(tag) > int(pin.build)


def check_build(pin: Build, get: Fetch = fetch) -> Report:
    report = Report(pin.build, name=pin.name, short=pin.name, held="brings build", newest="newest build")
    api = API.format(repo=pin.repo)

    latest = json.loads(get(f"{api}/releases/latest"))
    tag, published = str(latest.get("tag_name", "")), str(latest.get("published_at", ""))
    report.latest = tag
    if _newer_build(pin, tag, published):
        behind = f", {int(tag) - int(pin.build)} builds later" if not pin.published else ""
        report.drift.append(f"build {tag} is out ({published[:10]}{behind}): a new version of {pin.app} could bring "
                            f"it, after it is tried on the board ({pin.where}); the app already tells its users. "
                            f"{latest.get('html_url', '')}")
    else:
        report.fine.append(f"no build newer than {pin.build}")

    try:
        pinned = json.loads(get(f"{api}/releases/tags/{pin.build}"))
    except CheckError as error:
        if ": GitHub answered 404" not in str(error):
            raise
        report.drift.append(f"build {pin.build} is gone from GitHub: {pin.app} cannot download it anymore.")
        return report
    assets = {a.get("name"): a for a in pinned.get("assets", [])}
    digest = str(assets.get(pin.asset, {}).get("digest") or "")
    if pin.asset not in assets:
        report.drift.append(f"build {pin.build} has no {pin.asset} anymore: {pin.app} cannot download it.")
    elif not digest:
        report.fine.append(f"build {pin.build}'s {pin.asset} is there, published without a SHA-256 (the app checks "
                           f"its own)")
    elif digest != f"sha256:{pin.sha256}":
        report.drift.append(f"build {pin.build}'s {pin.asset} is published with {digest}, not the pinned "
                            f"sha256:{pin.sha256}: the asset was replaced.")
    else:
        report.fine.append(f"build {pin.build}'s {pin.asset} is still the pinned file")
    return report


def shell_value(path: Path, name: str) -> str:
    """A shell script's NAME=value, or the default of NAME="${NAME:-value}"."""
    text = path.read_text(encoding="utf-8")
    found = re.search(rf'^{name}="?(?:\$\{{{name}:-)?([^"\s}}]+)', text, re.MULTILINE)
    if not found:
        raise ValueError(f"{path.relative_to(SUITE)} sets no {name}")
    return found.group(1)


# name: (title, check). An app that pins an upstream adds its entry: "<name>": ("<title>", lambda: check_release(...)).
CHECKS: dict[str, tuple[str, Callable[[], Report]]] = {}


def markdown(reports: list[Report], failed: list[str]) -> str:
    """The issue's body: each upstream that moved with what to do, and those that could not be checked."""
    parts = [f"### {report.name}\n\n{report.held.capitalize()} {report.pinned}, {report.newest} "
             f"{report.latest or 'unknown'}.\n\n" + "\n".join(f"- {line}" for line in report.drift)
             for report in reports if report.drift]
    if parts and failed:
        parts.append("Not checked this week: " + "; ".join(failed))
    if parts:
        parts.insert(0, "The weekly upstream check (tools/check_upstream.py) found upstreams that moved since the "
                        "repository last followed them. Close this issue once they are handled; next week opens a "
                        "new one when something moved again.")
    return "\n\n".join(parts) + ("\n" if parts else "")


def main(argv: list[str] | None = None) -> int:
    argv = list(argv or [])
    report_file = None
    if "--report" in argv:
        at = argv.index("--report")
        if at + 1 >= len(argv):
            print("--report needs a file", file=sys.stderr)
            return 2
        report_file = Path(argv[at + 1])
        del argv[at:at + 2]
    names = argv or list(CHECKS)
    unknown = [n for n in names if n not in CHECKS]
    if unknown:
        print(f"Unknown: {', '.join(unknown)}; known: {', '.join(CHECKS)}", file=sys.stderr)
        return 2
    code = 0
    reports, failed = [], []
    for name in names:
        title, run = CHECKS[name]
        try:
            report = run()
        except (CheckError, ValueError) as error:
            print(f"{title} could not be checked: {error}", file=sys.stderr)
            failed.append(f"{title} ({error})")
            code = 2
            continue
        reports.append(report)
        text = report.text()
        print(text)
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as out:
                out.write("```\n" + text + "\n```\n")
        if report.drift and code == 0:
            code = 1
    if report_file is not None:
        report_file.write_text(markdown(reports, failed), encoding="utf-8")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
