# SPDX-License-Identifier: GPL-3.0-or-later
"""The other releases the suite's apps pin, and whether their upstream moved (owner, 06-12-2026: "move the missing
upstreams into Nexus Dependencies first, then drop the tool"). The emulators' builds are upstreams.py's, the Python
packages dependencies.py's.

Each pin is read from the app's own file in the checkout, without importing the app, and asked at its upstream:

* the file Xenia's, PCSX2's, PPSSPP's, RPCS3's and Vita3K's managers download (BUILD, TAG or VERSION, ASSET and
  SHA256 in their emulator.py): the pinned
  release must still have the file, published with the pinned SHA-256 (or without one, which older uploads lack: the
  app checks the download itself). And shadPS4's newest nightly, which its Install takes: it must have the Windows SDL zip with a SHA-256, or
  Install fails.
* the webcam's firmware (PINNED in apps/webcam/webcam/firmware.py): the file must still be the pinned one at its
  commit (SHA-256), and the same on the repository's default branch.

A card each: the emulators' files under Emulators, the webcam's firmware under Pinned releases. Each card is "by hand": a new pin comes with a release of the app, after a try on a board, and
nothing is installed or changed from here. The card's row says what moved, its "i" what to do and where the pin is
written. An app that is not in the checkout has no card."""

from __future__ import annotations

import ast
import hashlib
import re
import urllib.error
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

from . import CHECKOUT
from . import upstreams
from .system import Source, Update

API = "https://api.github.com/repos/{repo}"
SHAD_ASSET = re.compile(r"shadps4-win64-sdl-(.+)\.zip")      # the zip Install takes, as emulator.py's _ASSET
FILES = {"xenia": ("REPO", "BUILD"), "pcsx2": ("REPO", "TAG"), "ppsspp": ("REPO", "TAG"),
         "rpcs3": ("BUILDS", "TAG"), "vita3k": ("BUILDS", "VERSION")}
# A manager whose emulator.py pins one file: its repository's and tag's names (RPCS3's Windows builds and Vita3K's
# builds are in a repository of their own, BUILDS; a Vita3K build's tag is its number, VERSION)
FIRMWARE_RAW = re.compile(r"https://raw\.githubusercontent\.com/([^/]+/[^/]+)/([0-9a-f]{40})/(.+)")
MOVED = "{name} moved. The i beside the name says what to do."

Fetch = upstreams.Fetch                  # a GitHub API URL -> its decoded JSON
Get = upstreams.Get                      # any other URL -> its body


def _gone(error: OSError) -> bool:
    return isinstance(error, urllib.error.HTTPError) and error.code == 404


@dataclass
class Report:
    """What one check found: the rows that moved (the card), what to do for each (the card's "i") and what is fine."""
    pinned: str
    held: str = "Pinned"                        # HelixSR: "Known", the newest release the app was checked against
    newest: str = "Latest stable"               # what *latest* is: "Newest release", "Default branch"
    latest: str = ""
    rows: list[Update] = field(default_factory=list)
    drift: list[str] = field(default_factory=list)
    fine: list[str] = field(default_factory=list)
    links: list[tuple[str, str]] = field(default_factory=list)

    def moved(self, name: str, was: str, now: str, line: str, link: tuple[str, str] | None = None) -> None:
        self.rows.append(Update(name, was, now))
        self.drift.append(line)
        if link and link[1]:
            self.links.append(link)


def emulator_module(checkout: Path, app: str) -> Path | None:
    return next(iter(sorted((checkout / "apps" / app).glob("*/emulator.py"))), None)


def check_files(checkout: Path = CHECKOUT, fetch: Fetch = upstreams._fetch) -> Report:
    """The file each of FILES' managers downloads: still in its pinned release, with the pinned SHA-256. And the
    newest shadPS4 nightly: what that manager's Install takes."""
    report = Report("", newest="On GitHub")
    asked, changed = [], []
    files = []
    for app, (repo_name, tag_name) in FILES.items():
        module = emulator_module(checkout, app)
        if module is not None:
            values = upstreams.constants(module)
            files.append((app, *(str(values[name]) for name in (repo_name, tag_name, "ASSET", "SHA256"))))

    def release(file: tuple[str, ...]) -> object:
        """The pinned release, or the error GitHub answered with."""
        try:
            return fetch(f"{API.format(repo=file[1])}/releases/tags/{file[2]}")
        except OSError as error:
            return error

    with ThreadPoolExecutor(max_workers=max(1, len(files))) as pool:       # every release asked at the same time
        releases = list(pool.map(release, files))
    for (app, repo, tag, asset, sha256), pinned in zip(files, releases):
        asked.append(f"{app} {tag}")
        if isinstance(pinned, OSError):
            if not _gone(pinned):
                raise pinned
            changed.append(app)
            report.moved(f"{app}'s release {tag}", "on GitHub", "gone",
                         f"{tag} is gone from {repo}: the app cannot download it anymore.")
            continue
        assets = {a.get("name"): a for a in pinned.get("assets", [])}
        digest = str(assets.get(asset, {}).get("digest") or "")
        if asset not in assets:
            changed.append(app)
            report.moved(f"{app}'s {asset}", "in the release", "gone",
                         f"{tag} has no {asset} anymore: the app cannot download it.")
        elif not digest:
            report.fine.append(f"{tag}'s {asset} is there, published without a SHA-256 (the app checks its own)")
        elif digest != f"sha256:{sha256}":
            changed.append(app)
            report.moved(f"{app}'s {asset}", "the pinned file", "replaced",
                         f"{tag}'s {asset} is published with {digest}, not the pinned sha256:{sha256}: the asset "
                         f"was replaced.")
        else:
            report.fine.append(f"{tag}'s {asset} is still the pinned file")
    module = emulator_module(checkout, "shadps4")
    if module is not None:
        repo = str(upstreams.constants(module)["REPO"])
        asked.append("shadps4's newest nightly")
        releases = fetch(f"{API.format(repo=repo)}/releases?per_page=30")
        nightly = next((r for r in releases if isinstance(r, dict) and r.get("prerelease")), None)
        found = next((a for a in (nightly or {}).get("assets", [])
                      if SHAD_ASSET.fullmatch(str(a.get("name", "")))), None)
        tag = str((nightly or {}).get("tag_name", ""))
        if nightly is None:
            changed.append("shadps4")
            report.moved("shadps4's nightly", "on GitHub", "none", "GitHub has no shadPS4 nightly: Install in the "
                         "app fails.")
        elif found is None:
            changed.append("shadps4")
            report.moved("shadps4's Windows SDL zip", "in the nightly", "missing",
                         f"{tag} has no Windows SDL zip: Install in the app fails.")
        elif not str(found.get("digest") or "").startswith("sha256:"):
            changed.append("shadps4")
            report.moved("shadps4's Windows SDL zip", "with a SHA-256", "without one",
                         f"{tag}'s {found.get('name')} is published without a SHA-256: Install in the app refuses "
                         f"it.")
        else:
            report.fine.append(f"{found.get('name')}, {found.get('digest')}: what Install takes")
    report.pinned = ", ".join(asked)
    report.latest = f"changed for {', '.join(changed)}" if changed else "the same files"
    return report


# --- The cards ----------------------------------------------------------------------------------------------------

@dataclass
class Firmware:
    """The firmware file the webcam app downloads, pinned at a commit of a GitHub repository (firmware.PINNED)."""
    model: str
    repo: str
    commit: str
    path: str
    sha256: str


def load_firmware(path: Path) -> list[Firmware]:
    """firmware.py's PINNED, read without importing the app: Pinned(url=..., sha256=...), for the camera MODEL
    names."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found, model = [], ""
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)):
            continue
        name, value = node.targets[0].id, node.value
        if name == "MODEL" and isinstance(value, ast.Constant):
            model = str(value.value)
        if name == "PINNED" and isinstance(value, ast.Call):
            values = {k.arg: ast.literal_eval(k.value) for k in value.keywords if k.arg in ("url", "sha256")}
            where = FIRMWARE_RAW.fullmatch(str(values.get("url", "")))
            if where and "sha256" in values:
                found.append(Firmware("", where.group(1), where.group(2), where.group(3), str(values["sha256"])))
    if not found or not model:
        raise ValueError(f"{path.name} pins no firmware")
    for firmware in found:
        firmware.model = model
    return found


def check_webcam(pins: list[Firmware], get: Get = upstreams._get) -> Report:
    """Each pinned firmware file: still there at the pinned commit with its SHA-256, and the same on the repository's
    default branch (a changed or removed file there means a new version of the app could follow it)."""
    report = Report(", ".join(f"{p.model} {p.commit[:7]}" for p in pins), newest="Default branch")
    moved = []
    for pin in pins:
        raw = f"https://raw.githubusercontent.com/{pin.repo}/{{ref}}/{pin.path}"
        try:
            pinned = hashlib.sha256(get(raw.format(ref=pin.commit))).hexdigest()
        except OSError as error:
            if not _gone(error):
                raise
            report.moved(f"{pin.model} at {pin.commit[:7]}", "there", "gone",
                         f"{pin.model}'s {pin.path} is gone from {pin.repo} at {pin.commit[:7]}: the app cannot "
                         f"download it anymore.")
            continue
        if pinned != pin.sha256:
            report.moved(f"{pin.model} at {pin.commit[:7]}", "the pinned file", "another file",
                         f"{pin.model}'s {pin.path} at {pin.commit[:7]} is not the pinned file (SHA-256 "
                         f"{pinned[:12]}…): every download of it fails the check.")
        else:
            report.fine.append(f"{pin.model}'s file at {pin.commit[:7]} is the pinned one")
        try:
            head = hashlib.sha256(get(raw.format(ref="HEAD"))).hexdigest()
        except OSError as error:
            if not _gone(error):
                raise
            moved.append(pin.model)
            report.moved(f"{pin.model} on the default branch", "there", "gone",
                         f"{pin.model}'s {pin.path} is gone from {pin.repo}'s default branch (the app still "
                         f"downloads it at {pin.commit[:7]}): see what replaced it.",
                         (f"{pin.repo} on GitHub", f"https://github.com/{pin.repo}"))
            continue
        if head != pin.sha256:
            moved.append(pin.model)
            report.moved(f"{pin.model} on the default branch", "the pinned file", "changed",
                         f"{pin.model}'s {pin.path} changed on {pin.repo}'s default branch: a new version of the app "
                         f"could pin it (PINNED in apps/webcam/webcam/firmware.py), after it is tried with the "
                         f"camera.",
                         (f"{pin.model}'s changes", f"https://github.com/{pin.repo}/commits/HEAD/{pin.path}"))
        else:
            report.fine.append(f"{pin.model}'s file is the same on the default branch")
    report.latest = f"changed for {', '.join(moved)}" if moved else "the same files"
    return report



def _file(*parts: str) -> Callable[[Path], Path | None]:
    return lambda checkout: checkout.joinpath(*parts) if checkout.joinpath(*parts).is_file() else None


@dataclass(frozen=True)
class Pin:
    """One card: where its pin is, which apps it is for, and how to read and ask it."""
    id: str
    name: str                               # the card's title
    what: str                               # the first sentence of the card's "i"
    apps: tuple[str, ...]                   # the apps' keys in the portal's apps.toml
    path: Callable[[Path], Path | None]     # the file with the pin, None when the checkout has none
    check: Callable[[Path, Path], Report]   # (that file, the checkout) -> what was found
    project: tuple[str, str]                # the upstream's page
    group: str = "pins"
    where: str = ""                         # where the pin is, when it is in more than one file
    holders: tuple[str, ...] | None = None  # the apps the card's line names, when not all of *apps* hold the pin


def _first_emulator(checkout: Path) -> Path | None:
    return next((module for module in (emulator_module(checkout, app) for app in (*FILES, "shadps4")) if module), None)


PINS = (
    Pin("files", "Emulator downloads", "the files the emulator managers download from GitHub",
        ("xenia", "pcsx2", "ppsspp", "rpcs3", "vita3k", "shadps4"), _first_emulator,
        lambda _path, checkout: check_files(checkout), ("", ""), group="emulators",
        where="each manager's emulator.py", holders=()),
    Pin("webcam", "Webcam firmware", "the firmware file the app downloads for the PS5 HD Camera", ("webcam",),
        _file("apps", "webcam", "webcam", "firmware.py"), lambda path, _checkout: check_webcam(load_firmware(path)),
        ("", "")),
)


def app_names(pin: Pin, checkout: Path = CHECKOUT, apps: tuple[str, ...] | None = None) -> str:
    """The apps the pin is for (or *apps*), as the portal names them."""
    names = []
    for app in pin.apps if apps is None else apps:
        try:
            names.append(str(upstreams._portal_app(checkout, app)["name"]))
        except (upstreams.UpstreamError, OSError, KeyError):
            names.append(app)
    return " and ".join(filter(None, (", ".join(names[:-1]), *names[-1:])))


def _sentence(line: str) -> str:
    line = line[0].upper() + line[1:]
    return line if line.endswith(".") else line + "."


def about(pin: Pin, path: Path, report: Report | None, checkout: Path = CHECKOUT) -> str:
    """The card's "i": what it is, where its pin is, what moved and what to do, and what was fine."""
    try:
        where = pin.where or path.relative_to(checkout)
    except ValueError:
        where = path
    text = (f"<p>{escape(pin.what[0].upper() + pin.what[1:])}. It is for {escape(app_names(pin, checkout))}.</p>"
            f"<p>The pin is in {escape(str(where))}. A new pin comes with a release of the app, after a try on a "
            f"board. Nothing is installed or changed from here.</p>")
    if report and report.drift:
        text += "<p><b>What moved</b></p><ul>" + "".join(f"<li>{escape(_sentence(line))}</li>"
                                                         for line in report.drift) + "</ul>"
    if report and report.fine:
        text += "<p><b>In step</b></p><ul>" + "".join(f"<li>{escape(_sentence(line))}</li>"
                                                      for line in report.fine) + "</ul>"
    return text


def card(pin: Pin, checkout: Path = CHECKOUT, check: Callable[[Path, Path], Report] | None = None) -> Source | None:
    """The pin's card; None when the checkout has no such app."""
    path = pin.path(checkout)
    if path is None:
        return None
    key = f"pin-{pin.id}"
    project = (pin.project,) if pin.project[1] else ()
    try:
        report = (check or pin.check)(path, checkout)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return Source(key, pin.name, error=f"It could not be asked: {error}", group=pin.group,
                      about=about(pin, path, None, checkout), links=project)
    holders = app_names(pin, checkout, pin.holders)
    detail = (f"{report.held}{' in ' + holders if holders else ''}: {report.pinned}. "
              f"{report.newest}: {report.latest or 'unknown'}.")
    return Source(key, pin.name, tuple(report.rows), note=MOVED.format(name=pin.name) if report.rows else "",
                  group=pin.group, detail=detail, about=about(pin, path, report, checkout),
                  links=project + tuple(link for link in report.links if link[1] not in {pin.project[1]}))


def read(section: str = "seen", checkout: Path = CHECKOUT, state: Path | None = None,
         pins: tuple[Pin, ...] = PINS) -> tuple[Source, ...]:
    """Every pin's card. For the reminder (*section* "notified"), a card names what moved once, as an emulator's
    card does (upstreams.py)."""
    with ThreadPoolExecutor(max_workers=max(1, len(pins))) as pool:          # every pin asked at the same time
        sources = [source for source in pool.map(lambda pin: card(pin, checkout), pins) if source is not None]
    if section == "notified":
        remembered = upstreams.read_state(state)
        named = remembered.setdefault("named", {})
        sources = [upstreams._named_once(source, named) for source in sources]
        upstreams.write_state(remembered, state)
    return tuple(sources)
