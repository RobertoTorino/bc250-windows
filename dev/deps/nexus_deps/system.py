# SPDX-License-Identifier: GPL-3.0-or-later
"""What has a newer version on this machine besides the suite's apps: what winget can upgrade of the programs the suite
uses, the Rust toolchain and the checkout's development venv (.venv-windows). The winget card leaves out the
machine's other programs (owner, 15-12-2026: until then it listed every winget upgrade): it keeps the catalog's
tools, the development machine's tools of the Development chapter and Python.

Each source is asked with its own tool; a source whose tool is not on the machine is left out. A source with updates
has a Step, which Fix and the source's card run after asking: winget upgrade of those packages (Windows asks for an
administrator for each package installed for all users), rustup update, and pip for the venv within what
requirements-dev.txt allows (it keeps MkDocs below 2 on purpose): what the requirements hold back is shown, not
updated.

Every source says what its Update does and how to handle what goes wrong (about, behind the card's "i"); an update
that needs care says so on the card (note): a new major version."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from . import CATALOG, CHECKOUT
from .dependencies import load_tools, venv_python
from .fixes import Step

Run = Callable[..., subprocess.CompletedProcess]
Which = Callable[[str], "str | None"]

TIMEOUT = 300                           # winget, pip and rustup ask the network
VENV = ".venv-windows"
REQUIREMENTS = "requirements-dev.txt"


def _major(version: str) -> str | None:
    """The first number of a version with a dot after it ("26" of "26.13.0_1"); None for a date or a hash."""
    found = re.match(r"\s*v?(\d+)\.", version)
    return found.group(1) if found else None


@dataclass(frozen=True)
class Update:
    name: str
    current: str = ""                   # "" when the source does not say (Flatpak) or the package is new (pip)
    latest: str = ""

    @property
    def major(self) -> bool:
        """A new major version ("26.13.0_1" → "27.0.0"): it may change how the thing behaves."""
        old, new = _major(self.current), _major(self.latest)
        return old is not None and new is not None and old != new


@dataclass(frozen=True)
class Source:
    key: str                            # "winget", "rust" or "venv"; upstreams.py and pins.py add their own
    name: str                           # the card's title
    updates: tuple[Update, ...] = ()
    held: tuple[Update, ...] = ()       # newer than the requirements allow (the venv): shown, not updated
    error: str = ""                     # why it could not be checked (offline, ...)
    step: Step | None = None            # what installs the updates; None when there are none
    move: Step | None = None            # an emulator's Move pin (upstreams.py): the card's own button, never Fix's
    note: str = ""                      # what needs care, on the card (a new major version, a restart, ...)
    about: str = ""                     # what Update does and how to handle it: rich text behind the card's "i"
    group: str = "system"               # "system": this machine's; "apps": what the suites' apps use and
    #                                     "emulators" (upstreams.py); "pins": the other pinned releases (pins.py)
    detail: str = ""                    # a line beside the updates (the latest versions known)
    checked: bool = True                # False: nothing a program can ask; the card says how (about)
    known: tuple[tuple[str, str], ...] = ()  # the versions just read, remembered for the next look (Sony's)
    links: tuple[tuple[str, str], ...] = ()  # (text, URL) shown on the card, clickable (owner, 28-11-2026)

    @property
    def outdated(self) -> bool:
        return bool(self.updates) and not self.error

    @property
    def manual(self) -> bool:
        """Updates no click installs: the card says how (about)."""
        return self.outdated and self.step is None


def majors(updates: tuple[Update, ...]) -> str:
    """The note for new major versions among *updates*, "" when there are none."""
    names = [f"{update.name} {_major(update.latest)}" for update in updates if update.major]
    if not names:
        return ""
    return (f"New major version{'s' if len(names) > 1 else ''}: {', '.join(names)}. A major version can change how "
            "it behaves. It can also drop deprecated features. Try what uses it afterward.")


def _notes(*notes: str) -> str:
    return " ".join(note for note in notes if note)


def _tail(done: subprocess.CompletedProcess) -> str:
    text = (done.stderr or done.stdout or "").strip().splitlines()
    return text[-1][-200:] if text else f"exit code {done.returncode}"


RUSTUP_LINE = re.compile(r"^(\S+) - update available : (\S+).*?-> (\S+)")


def parse_rustup(text: str) -> tuple[Update, ...]:
    """`rustup check`: "stable-x86_64-pc-windows-msvc - update available : 1.99.1 (...) -> 1.100.0 (...)" and
    "rustup - update available : 1.29.2 -> 1.29.3"; "- up to date" lines are left out."""
    return tuple(Update(*found.groups()) for line in text.splitlines() if (found := RUSTUP_LINE.match(line.strip())))


RUST_ABOUT = ("<p>The Rust toolchains and rustup itself, when rustup is installed on this machine. <b>Update</b> runs "
              "<code>rustup update</code>. Nothing needs a restart.</p>"
              "<p>A new Rust can warn where the old one did not, so run clippy afterward. To go back to an older "
              "toolchain, run <code>rustup default &lt;version&gt;</code>.</p>")


def check_rust(run: Run, rustup: str) -> Source:
    name = "Rust"
    done = run([rustup, "check"], capture_output=True, text=True, timeout=TIMEOUT)
    if done.returncode not in (0, 100):                             # 100: updates available
        return Source("rust", name, error=f"rustup check failed: {_tail(done)}", about=RUST_ABOUT)
    updates = parse_rustup(done.stdout)
    step = Step("rustup", "the Rust toolchain and rustup", (rustup, "update"))
    return Source("rust", name, updates, step=step if updates else None, about=RUST_ABOUT)


# --- The development venv -------------------------------------------------------------------------------------

def _canonical(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


VENV_ABOUT = ("<p>The checkout's development venv, where <code>./test.sh</code>, the docs and the Nexus apps run. "
              "<b>Update</b> runs pip within what <code>requirements-dev.txt</code> allows.</p>"
              "<p>Some limits are set on purpose, such as MkDocs below 2 and Pillow below 13. Update keeps them. The "
              "card lists those packages as held back. To raise a limit, change the requirements. Then test with "
              "<code>./test.sh</code> and <code>tools/ci-local.sh</code>.</p>"
              "<p>After a major version, run <code>./test.sh</code>. To start over, run "
              "<code>Remove-Item -Recurse .venv-windows; py -m venv .venv-windows; "
              ".venv-windows\\Scripts\\python.exe -m pip install -r requirements-dev.txt</code>.</p>")


def made_with(venv: Path) -> str:
    """The Python version the venv was made with (pyvenv.cfg's version, "3.14"), "" when it does not say."""
    try:
        text = (venv / "pyvenv.cfg").read_text(encoding="utf-8")
    except OSError:
        return ""
    found = re.search(r"^version(?:_info)?\s*=\s*(\d+\.\d+)", text, re.MULTILINE)
    return found.group(1) if found else ""


def check_venv(run: Run, checkout: Path) -> Source:
    """A dry run of the upgrade within requirements-dev.txt, with pip's outdated packages: what it would install is
    the update (a missing package too), what stays below PyPI's latest is held back by the requirements. A venv
    whose base Python was replaced by a newer one runs it without the packages it had for the older: while packages
    are missing, the note says so (pyvenv.cfg keeps the older version once they are installed again, so the version
    alone says nothing)."""
    venv = checkout / VENV
    python = str(venv_python(venv))
    requirements = str(checkout / REQUIREMENTS)
    name = f"Python venv ({VENV})"
    pip = [python, "-m", "pip", "--disable-pip-version-check"]
    with ThreadPoolExecutor(max_workers=3) as pool:     # the Python, what is installed and what is outdated, at once
        asked = [pool.submit(run, argv, capture_output=True, text=True, timeout=TIMEOUT) for argv in (
            [python, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"], [*pip, "list", "--format", "json"],
            [*pip, "list", "--outdated", "--format", "json"])]
        version, listed, done = (job.result() for job in asked)
    running, made = version.stdout.strip() if version.returncode == 0 else "", made_with(venv)
    if done.returncode != 0:
        return Source("venv", name, error=f"pip list --outdated failed: {_tail(done)}", about=VENV_ABOUT)
    try:
        outdated = {_canonical(item["name"]): (item["name"], item["version"], item["latest_version"])
                    for item in json.loads(done.stdout or "[]")}
    except (ValueError, KeyError, TypeError) as exc:
        return Source("venv", name, error=f"pip list could not be read: {exc}", about=VENV_ABOUT)
    names = sorted(original for original, _current, _latest in outdated.values())
    upgrade = ("install", "--upgrade", *names, "-r", requirements)
    done = run([*pip, *upgrade[:1], "--dry-run", "--quiet", "--report", "-", *upgrade[1:]], capture_output=True,
               text=True, timeout=TIMEOUT)
    if done.returncode != 0:
        return Source("venv", name, error=f"pip could not resolve requirements-dev.txt: {_tail(done)}", about=VENV_ABOUT)
    try:
        installed = {_canonical(item["name"]): item["version"] for item in json.loads(listed.stdout or "[]")}
        report = json.loads(done.stdout)
        resolved = {_canonical(item["metadata"]["name"]): (item["metadata"]["name"], item["metadata"]["version"])
                    for item in report.get("install", [])}
    except (ValueError, KeyError, TypeError) as exc:
        return Source("venv", name, error=f"pip's report could not be read: {exc}", about=VENV_ABOUT)
    updates = tuple(Update(original, installed.get(key, ""), version) for key, (original, version)
                    in sorted(resolved.items()) if installed.get(key) != version)
    updated = {_canonical(update.name): update.latest for update in updates}
    held = tuple(Update(original, current, latest) for key, (original, current, latest) in sorted(outdated.items())
                 if updated.get(key) != latest)
    missing = sum(not update.current for update in updates)
    note = ""
    if missing and made and running and made != running:
        note = (f"The venv was made with Python {made}. It runs Python {running} now (a new Python install). The "
                f"packages it had for {made} are not used. Update installs requirements-dev.txt for {running}.")
    title = f"{len(updates)} package(s) into {VENV}" + (f", {missing} of them missing" if missing else "")
    return Source("venv", name, updates, held, step=Step("pip", title, (*pip, *upgrade)) if updates else None,
                  note=_notes(note, majors(updates)), about=VENV_ABOUT)


# --- winget ---------------------------------------------------------------------------------------------------

# winget answers in English with --output-locale, so its table reads the same on every Windows. Its exit code when
# nothing is installed that it knows: APPINSTALLER_CLI_ERROR_NO_APPLICATIONS_FOUND (0x8A150014).
WINGET_LIST = ("upgrade", "--output-locale", "en-US", "--accept-source-agreements", "--disable-interactivity")
WINGET_UPGRADE = ("upgrade", "--exact", "--accept-source-agreements", "--accept-package-agreements",
                  "--disable-interactivity")   # then the package IDs
DEVELOPMENT = Path("docs") / "development" / "index.md"     # in the checkout: The development machine's tools
WINGET_ID = re.compile(r"winget install --id ([A-Za-z0-9][A-Za-z0-9.+_-]*)")
PYTHON = re.compile(r"Python\.(?:Python\.3\.\d+|Launcher)", re.IGNORECASE)     # "Python 3.11 or newer, with the py launcher"
WINGET_NONE = (0x8A150014, 0x8A150014 - (1 << 32))
WINGET_ROW = re.compile(r"^(?P<name>.+?)\s+(?P<id>\S+)\s+(?P<current>(?:[<>]\s)?\S+)\s+(?P<latest>\S+)\s+(?P<source>\S+)$")
WINGET_ABOUT = ("<p>The programs the suite uses that have a newer version in winget:</p><ul>"
                "<li>the tools in the catalog</li><li>the tools of the development machine</li><li>Python</li></ul>"
                "<p>The card leaves out the machine's other programs. <code>winget upgrade</code> lists them all.</p>"
                "<p><b>Update</b> runs <code>winget upgrade</code> for the ones you check. Windows asks for an "
                "administrator for each program installed for all users. A program that is open may ask you to close "
                "it first.</p>"
                "<p>To keep one program where it is, run <code>winget pin add --id &lt;id&gt;</code>. To go back, "
                "run <code>winget install --id &lt;id&gt; --version &lt;version&gt; --force</code>.</p>")


def parse_winget(text: str) -> tuple[Update, ...]:
    """`winget upgrade` in English: the rows of its first table, under the header (Name, Id, Version, Available,
    Source) and its line of dashes, up to the summary line. A version winget does not know exactly reads "< 2.0"."""
    updates, rows = [], False
    for line in text.splitlines():
        line = line.rstrip()
        if not rows:
            rows = line.startswith("---")
            continue
        if not line or not (found := WINGET_ROW.match(line)) or line.endswith("available."):
            break
        updates.append(Update(found["id"], found["current"], found["latest"]))
    return tuple(updates)


def suite_packages(checkout: Path = CHECKOUT, catalog: Path = CATALOG) -> frozenset[str]:
    """The winget IDs the suite names, in lower case: the catalog's tools and the Development chapter's."""
    ids = {tool.winget for tool in load_tools(catalog) if tool.winget} if catalog.is_file() else set()
    development = checkout / DEVELOPMENT
    if development.is_file():
        ids.update(WINGET_ID.findall(development.read_text(encoding="utf-8")))
    return frozenset(i.lower() for i in ids)


def check_winget(run: Run, winget: str, known: frozenset[str] = frozenset()) -> Source:
    name = "winget"
    done = run([winget, *WINGET_LIST], capture_output=True, text=True, encoding="utf-8", errors="replace",
               timeout=TIMEOUT)
    if done.returncode not in (0, *WINGET_NONE):
        return Source("winget", name, error=f"winget upgrade failed: {_tail(done)}", about=WINGET_ABOUT)
    updates = tuple(u for u in parse_winget(done.stdout) if u.name.lower() in known or PYTHON.fullmatch(u.name))
    ids = tuple(update.name for update in updates)
    step = Step("winget", f"{len(updates)} winget upgrade(s)", (winget, *WINGET_UPGRADE, *ids), ids)
    return Source("winget", name, updates, step=step if updates else None, note=majors(updates), about=WINGET_ABOUT)


# --- Every source ---------------------------------------------------------------------------------------------

def _guarded(key: str, name: str, job: Callable[[], Source]) -> Source:
    try:
        return job()
    except subprocess.TimeoutExpired:
        return Source(key, name, error="it took too long (offline?)")
    except (OSError, subprocess.SubprocessError) as exc:
        return Source(key, name, error=str(exc))


def jobs(run: Run = subprocess.run, which: Which = shutil.which,
         checkout: Path = CHECKOUT) -> list[Callable[[], Source]]:
    """A job per source this machine has, in a fixed order, each guarded: a failure is its card's error. The window
    runs each on its own, so a slow source holds back only its own card."""
    jobs: list[tuple[str, str, Callable[[], Source]]] = []
    if winget := which("winget"):
        known = suite_packages(checkout)
        jobs.append(("winget", "winget", lambda: check_winget(run, winget, known)))
    if rustup := which("rustup"):
        jobs.append(("rust", "Rust", lambda: check_rust(run, rustup)))
    if venv_python(checkout / VENV).is_file():
        jobs.append(("venv", f"Python venv ({VENV})", lambda: check_venv(run, checkout)))
    return [lambda job=job: _guarded(*job) for job in jobs]


def read_sources(run: Run = subprocess.run, which: Which = shutil.which,
                 checkout: Path = CHECKOUT) -> tuple[Source, ...]:
    """Every source this machine has (jobs), asked at the same time; in a fixed order."""
    found = jobs(run, which, checkout)
    if not found:
        return ()
    with ThreadPoolExecutor(max_workers=len(found)) as pool:
        return tuple(pool.map(lambda job: job(), found))


def steps(sources: tuple[Source, ...]) -> tuple[Step, ...]:
    return tuple(source.step for source in sources if source.step is not None and not source.error)


def summary(sources: tuple[Source, ...]) -> str:
    """"Rust (1), Python venv (.venv-windows) (3)": the sources with updates, for the header's box."""
    return ", ".join(f"{source.name} ({len(source.updates)})" for source in sources if source.outdated)
