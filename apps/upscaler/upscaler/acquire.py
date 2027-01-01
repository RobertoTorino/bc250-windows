# SPDX-License-Identifier: GPL-3.0-or-later
"""Getting HelixSR onto this PC and keeping it current.

* supported_release(): the newest GitHub release of HelixSR that this app sets up (SUPPORTED_MAJOR, the latest
  HelixSR only, owner 08-12-2026), and a newer major one it does not, for the update check (this app is updated by the
  portal).
* parse_pins(): the exact URLs and SHA-256 sums that a HelixSR release's setup scripts pin for NVIDIA's DLSS DLL,
  Microsoft's DXC, the embeddable Python and numpy, so the app downloads what the script would download, in parallel.
* SetupWorker: downloads the release zip, the prerequisites it still needs, then builds the network with its output
  streamed to the GUI. The drop-in, HLX FSR 4, comes built in the release. HelixSR's own builder
  (setup/helixsr_setup.py) builds HLX DLSS's network into HelixSR/helixsr.dll, for HelixSR Scaler. It runs as
  helixsr-setup.ps1 runs it, with the embeddable Python and Microsoft's dxc.exe, and without the game installer that
  follows it in the script. The network it builds is NVIDIA's property and stays on this PC. A build that fails leaves
  HLX FSR 4 usable: the outcome is ready, with the reason in its warning.

Nothing here is Qt except the thread wrappers at the bottom; the functions can be tested with file:// URLs."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QObject, QThread, pyqtSignal

from . import APP_ID, DATA_HOME, HELIXSR_RELEASES_URL, __version__
from .backend import HELIX_DATA, HLX_DIR, HLX_DLL, HelixError, file_digest, is_hlx, version_key

HELIXSR_API = "https://api.github.com/repos/lonewolf0622/HelixSR/releases?per_page=30"
# The HelixSR major version this app sets up: the latest only (owner, 08-12-2026). Nexus Dependencies reports a newer
# major.
SUPPORTED_MAJOR = 3
# The newest HelixSR release this app was checked against. Nexus Dependencies reports a newer one.
KNOWN_VERSION = "3.4.1"
NGX_DIR, NGX_NAME = "HelixSR", "helixsr.dll"        # HLX DLSS in the release, which the builder builds
# The setup's Python and shader compiler: helixsr-setup.ps1 keeps them in %LOCALAPPDATA%\HelixSR, the app in its own
# folder (workspace rule 53), in the script's layout: python\python.exe with numpy beside it, dxc\dxc.exe.
HELIXSR_DATA_DIR = HELIX_DATA
WORK_DIR = DATA_HOME / "work"                       # downloaded releases live here until imported
SETUP_SCRIPT = "helixsr-setup.ps1"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # the builder's console stays hidden; its output is in the log
# The release's builder, which HelixSR's Windows setup runs on HelixSR\helixsr.dll: the app runs it unchanged (its
# license allows running the setup, not changing it), with the Python, the shader compiler and NVIDIA's DLL the app
# fetched, and stops before the script's game installer. The games stay the Deploy and Games pages'.
BUILDER = "setup/helixsr_setup.py"
# The setup also builds frame generation for HelixSR Scaler (about 400 MB from NVIDIA), which the app does not
# deploy: --no-fg skips it.
DLSS_DLL = "nvngx_dlss.dll"
# What a setup takes while it runs: the release, NVIDIA's DLL, the shader compiler, a portable Python with numpy and
# the build's temporary files. The setup does not start with less free space.
REQUIRED_DISK_MB = 1500
TIMEOUT = 15
CHUNK = 1 << 18
# A server that is busy for a moment (GitHub's raw files answer 502 now and then): the download tries this often in
# all, RETRY_PAUSE seconds apart, before it says the server is not available.
DOWNLOAD_TRIES = 5
RETRY_CODES = (502, 503, 504)
RETRY_PAUSE = 3
_VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")
_USER_AGENT = f"{APP_ID}/{__version__}"


version_tuple = version_key


# ------------------------------------------------------------------------------------------ releases
@dataclass
class ReleaseInfo:
    version: str = ""               # "3.4.1", "" when unknown
    tag: str = ""
    url: str = ""                   # release page
    published: str = ""             # YYYY-MM-DD
    asset_name: str = ""            # the release's HelixSR-x.y.z.zip, else its first zip
    asset_url: str = ""
    asset_size: int = 0
    asset_sha256: str = ""          # from GitHub's digest of the zip, "" when it gives none
    error: str = ""


def _get_json(url: str, timeout: int = TIMEOUT) -> dict:
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": _USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def _fetch(api_url: str, page_url: str) -> tuple[object, ReleaseInfo | None]:
    """GitHub's answer for *api_url*, or a ReleaseInfo that carries the error."""
    try:
        return _get_json(api_url), None
    except urllib.error.HTTPError as exc:
        return None, ReleaseInfo(url=page_url, error="GitHub answered {0}".format(exc.code))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        reason = str(getattr(exc, "reason", exc)).split(":")[0].strip() or exc.__class__.__name__
        return None, ReleaseInfo(url=page_url, error="no connection ({0})".format(reason[:60]))


def latest_release(api_url: str, page_url: str) -> ReleaseInfo:
    """The release *api_url* answers with (one by tag); never raises, errors land in .error."""
    data, failed = _fetch(api_url, page_url)
    return failed or release_info(data, page_url)


def supported_release(api_url: str = HELIXSR_API, page_url: str = HELIXSR_RELEASES_URL) -> tuple[ReleaseInfo, str]:
    """From GitHub's list of releases: the newest stable one of SUPPORTED_MAJOR with its HelixSR-x.y.z.zip, and the
    version of a newer stable release of a later major ("" when there is none). Never raises, errors land in .error."""
    data, failed = _fetch(api_url, page_url)
    if failed:
        return failed, ""
    if not isinstance(data, list):
        return ReleaseInfo(url=page_url, error="unexpected answer from GitHub"), ""
    stable = [release_info(r, page_url) for r in data
              if isinstance(r, dict) and not r.get("draft") and not r.get("prerelease")]
    stable = [r for r in stable if not r.error]
    newest = max(stable, key=lambda r: version_tuple(r.version), default=None)
    supported = [r for r in stable if version_tuple(r.version)[:1] == (SUPPORTED_MAJOR,)
                 and r.asset_name.lower() == f"helixsr-{r.version}.zip"]
    best = max(supported, key=lambda r: version_tuple(r.version), default=None)
    if best is None:
        best = ReleaseInfo(url=page_url, error="no HelixSR {0}.x release found".format(SUPPORTED_MAJOR))
    newer = newest.version if newest and version_tuple(newest.version)[0] > SUPPORTED_MAJOR else ""
    return best, newer


def release_info(data: dict, page_url: str) -> ReleaseInfo:
    """One release of GitHub's answer; errors land in .error."""
    tag = str(data.get("tag_name", ""))
    match = _VERSION_RE.search(tag)
    if not match:
        return ReleaseInfo(tag=tag, url=page_url, error="unexpected tag {0}".format(repr(tag)))
    info = ReleaseInfo(match.group(0), tag, str(data.get("html_url") or page_url),
                       str(data.get("published_at", ""))[:10])
    zips = [a for a in data.get("assets", []) if str(a.get("name", "")).lower().endswith(".zip")]
    # A release has other zips too (HelixSR Scaler): HelixSR's own is the one named after the version.
    zips.sort(key=lambda a: str(a.get("name", "")).lower() != f"helixsr-{info.version}.zip")
    if zips:
        info.asset_name, info.asset_url = str(zips[0]["name"]), str(zips[0]["browser_download_url"])
        info.asset_size = int(zips[0].get("size") or 0)
        digest = str(zips[0].get("digest") or "")
        info.asset_sha256 = digest[len("sha256:"):].lower() if digest.startswith("sha256:") else ""
    return info


@dataclass
class UpdateStatus:
    """What the update check tells about the HelixSR payload."""

    name: str
    installed: str                  # "" when nothing is installed
    latest: ReleaseInfo             # the newest release of SUPPORTED_MAJOR
    unsupported: str = ""           # a newer major release this app does not set up yet, "" when there is none

    @property
    def update_available(self) -> bool:
        return bool(self.installed and self.latest.version) and \
            version_tuple(self.latest.version) > version_tuple(self.installed)

    @property
    def kind(self) -> str:
        if self.latest.error or not self.latest.version:
            return "neutral"
        if not self.installed:
            return "info"
        return "warn" if self.update_available else "ok"

    @property
    def summary(self) -> str:
        installed = self.installed or "not installed"
        latest = self.latest
        if latest.error:
            return "{0} (latest: unknown, {1})".format(installed, latest.error)
        if not latest.version:
            return "{0} (latest: unknown)".format(installed)
        if self.update_available:
            text = "{0} → {1} available ({2})".format(installed, latest.version, latest.published)
        elif self.installed:
            text = "{0} (up to date, released {1})".format(installed, latest.published)
        else:
            text = "{0}; latest release {1} ({2})".format(installed, latest.version, latest.published)
        if self.unsupported:
            text += "; HelixSR {0} is out, this app does not support it yet".format(self.unsupported)
        return text


def check_updates(payload_version: str) -> dict[str, UpdateStatus]:
    # This app itself is updated through the BC250 Windows Suite portal.
    latest, unsupported = supported_release()
    return {"helixsr": UpdateStatus("HelixSR", payload_version, latest, unsupported)}


# ---------------------------------------------------------------------------------------- downloads
Progress = Callable[[str, int, int], None]      # name, bytes done, bytes total (0 when unknown)
Cancelled = Callable[[], bool]


class Aborted(HelixError):
    pass


def download(url: str, dest: Path, sha256: str = "", progress: Progress | None = None,
             cancelled: Cancelled | None = None, name: str = "") -> Path:
    """Fetch url to dest (through a .part file), verify the SHA-256 when given. Raises HelixError."""
    name = name or dest.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    for attempt in range(1, DOWNLOAD_TRIES + 1):
        try:
            digest = _download_once(request, part, name, progress, cancelled)
            break
        except urllib.error.HTTPError as exc:
            part.unlink(missing_ok=True)
            if exc.code not in RETRY_CODES:
                raise HelixError("{0}: server answered {1} for {2}".format(name, exc.code, url)) from exc
            if attempt == DOWNLOAD_TRIES:
                raise HelixError("{0}: Server currently not available. Try again later.".format(name)) from exc
        _pause(RETRY_PAUSE, cancelled)
    if sha256 and digest.hexdigest() != sha256.lower():
        part.unlink(missing_ok=True)
        raise HelixError(("{0}: The checksum is wrong. The download is not the file HelixSR expects. "
                          "Nothing was kept.").format(name))
    part.replace(dest)
    return dest


def _pause(seconds: float, cancelled: Cancelled | None) -> None:
    """Wait *seconds* before the next try, in short steps so a cancel is not kept waiting."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if cancelled and cancelled():
            raise Aborted("cancelled")
        time.sleep(min(0.2, max(0.0, end - time.monotonic())))


def _download_once(request: urllib.request.Request, part: Path, name: str, progress: Progress | None,
                   cancelled: Cancelled | None):
    """One try at fetching *request* to *part*; returns its SHA-256 object. HTTP errors are the caller's."""
    digest = hashlib.sha256()
    done = 0
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response, open(part, "wb") as out:
            total = int(response.headers.get("Content-Length") or 0)
            if progress:
                progress(name, 0, total)
            while True:
                if cancelled and cancelled():
                    raise Aborted("cancelled")
                chunk = response.read(CHUNK)
                if not chunk:
                    break
                out.write(chunk)
                digest.update(chunk)
                done += len(chunk)
                if progress:
                    progress(name, done, total)
    except Aborted:
        part.unlink(missing_ok=True)
        raise
    except urllib.error.HTTPError:
        raise
    except (urllib.error.URLError, OSError) as exc:
        part.unlink(missing_ok=True)
        raise HelixError("{0}: download failed ({1})".format(name, getattr(exc, "reason", exc))) from exc
    return digest


# ------------------------------------------------------------------------------------ pinned sources
@dataclass
class Pin:
    key: str                        # dlss | dxc | python | numpy
    url: str
    sha256: str
    label: str

    @property
    def filename(self) -> str:
        return urllib.request.unquote(self.url.rsplit("/", 1)[-1]) or self.key


def _ps1_pin(key: str) -> tuple[str, str]:
    """The url and sha of *key* in helixsr-setup.ps1's $Downloads table: key = @{ url = '...' sha = '...' }."""
    head = r"(?m)^\s*" + key + r"\s*=\s*@\{\s*url\s*=\s*'([^']+)'"
    return head, head + r"\s*sha\s*=\s*'([0-9a-fA-F]{64})'"


_PIN_PATTERNS = {
    # key: (file in the release, url regex, sha regex (its last group), label)
    "dlss": ("setup/helixsr_setup.py", r"DLSS_URL\s*=\s*['\"]([^'\"]+)['\"]",
             r"DLSS_SHA256\s*=\s*['\"]([0-9a-fA-F]{64})['\"]", "NVIDIA DLSS DLL"),
    "dxc": (SETUP_SCRIPT, *_ps1_pin("dxc"), "DirectX Shader Compiler"),
    "python": (SETUP_SCRIPT, *_ps1_pin("python"), "embeddable Python"),
    "numpy": (SETUP_SCRIPT, *_ps1_pin("numpy"), "numpy"),
}


def parse_pins(release_dir: Path) -> dict[str, Pin]:
    """The downloads a release's setup scripts pin (URL + SHA-256). Missing ones are simply absent: the script
    then fetches them itself."""
    pins: dict[str, Pin] = {}
    for key, (rel, url_re, sha_re, label) in _PIN_PATTERNS.items():
        try:
            text = (release_dir / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        url, sha = re.search(url_re, text), re.search(sha_re, text)
        if url and sha:
            pins[key] = Pin(key, url.group(1), sha.group(sha.lastindex).lower(), label)
    return pins


def find_release_dir(extracted: Path) -> Path:
    """The folder that holds helixsr-setup.ps1 (the zip extracts into HelixSR-x.y.z/)."""
    if (extracted / SETUP_SCRIPT).is_file():
        return extracted
    for child in sorted(p for p in extracted.iterdir() if p.is_dir()):
        if (child / SETUP_SCRIPT).is_file():
            return child
    raise HelixError("No {0} in {1}. This is not a HelixSR release.".format(SETUP_SCRIPT, extracted))


def extract_zip(archive: Path, dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zf:
        for member in zf.infolist():
            target = (dest / member.filename).resolve()
            if not str(target).startswith(str(dest.resolve())):
                raise HelixError("{0} contains an unsafe path: {1}".format(archive.name, member.filename))
        zf.extractall(dest)
    return find_release_dir(dest)


# --------------------------------------------------------------------------------- prerequisites
def dxc_present(helix_data: Path) -> bool:
    return (helix_data / "dxc" / "dxc.exe").is_file()


def portable_python(helix_data: Path) -> Path:
    return helix_data / "python" / "python.exe"


def portable_python_present(helix_data: Path) -> bool:
    return portable_python(helix_data).is_file()


def numpy_present(helix_data: Path) -> bool:
    """numpy unpacked beside the embeddable Python, where helixsr-setup.ps1 puts it (python\numpy)."""
    return (helix_data / "python" / "numpy").is_dir()


def _unpack(archive: Path, folder: Path, take=lambda name: name) -> int:
    """The members of *archive* that *take* gives a path for, into *folder*; the count. A path out of *folder* is
    refused."""
    count = 0
    root = folder.resolve()
    with zipfile.ZipFile(archive) as zf:
        for name in zf.namelist():
            inside = take(name.replace("\\", "/"))
            if not inside or inside.endswith("/"):
                continue
            target = (folder / inside).resolve()
            if not target.is_relative_to(root):
                raise HelixError("unsafe path in {0}: {1}".format(archive.name, name))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(name))
            count += 1
    return count


def unpack_dxc(archive: Path, helix_data: Path) -> None:
    """bin/x64/* of Microsoft's zip (which stores Windows paths) to <data>/dxc, as helixsr-setup.ps1 does."""
    prefix = "bin/x64/"
    if not _unpack(archive, helix_data / "dxc", lambda name: name[len(prefix):] if name.startswith(prefix) else ""):
        raise HelixError("The shader compiler archive has no bin/x64 folder")


def unpack_python(archive: Path, helix_data: Path) -> None:
    """python.org's embeddable package to <data>/python, as helixsr-setup.ps1 unpacks it."""
    _unpack(archive, helix_data / "python")
    if not portable_python_present(helix_data):
        raise HelixError("The embeddable Python archive did not produce python\\python.exe")


def unpack_numpy(archive: Path, helix_data: Path) -> None:
    """numpy's wheel (a zip) into <data>/python, beside the embeddable Python, as helixsr-setup.ps1 unpacks it."""
    _unpack(archive, helix_data / "python")
    if not numpy_present(helix_data):
        raise HelixError("The numpy wheel did not produce python\\numpy")


def needed_pins(pins: dict[str, Pin], helix_data: Path, dlss_file: Path | None) -> list[Pin]:
    """Which of the pinned downloads the setup would still fetch on this PC."""
    needed = []
    if "dlss" in pins and dlss_file is None:
        needed.append(pins["dlss"])
    if "dxc" in pins and not dxc_present(helix_data):
        needed.append(pins["dxc"])
    if not numpy_present(helix_data):           # helixsr-setup.ps1 fetches both while numpy is not there
        needed += [pins[key] for key in ("python", "numpy") if key in pins]
    return needed


def free_mb(path: Path) -> int:
    """Free space in MB where *path* is (or would be created); -1 when it cannot be read."""
    for folder in (path, *path.parents):
        if folder.exists():
            try:
                return shutil.disk_usage(folder).free // (1 << 20)
            except OSError:
                return -1
    return -1


def find_dlss_dlls(libraries: list[Path], sha256: str, max_depth: int = 8,
                   cancelled: Cancelled | None = None) -> list[Path]:
    """nvngx_dlss.dll files in the Steam libraries whose checksum is the one HelixSR pins (only those are
    accepted by the setup without a download)."""
    hits: list[Path] = []
    for library in libraries:
        common = library / "common"
        base_depth = len(common.parts)
        for root, dirs, files in os.walk(common):
            if cancelled and cancelled():
                return hits
            if len(Path(root).parts) - base_depth >= max_depth:
                dirs[:] = []
            for file in files:
                if file.lower() == DLSS_DLL:
                    path = Path(root) / file
                    try:
                        if file_digest(path) == sha256:
                            hits.append(path)
                    except OSError:
                        pass
    return hits


# ------------------------------------------------------------------------------------ the whole run
@dataclass
class SetupRequest:
    release: ReleaseInfo | None = None          # None: look up the latest
    work_dir: Path = WORK_DIR
    helix_data: Path = HELIXSR_DATA_DIR
    dlss_file: Path | None = None               # a local nvngx_dlss.dll instead of the download
    extra_args: list[str] = field(default_factory=list)
    script_env: dict[str, str] = field(default_factory=dict)
    python: Path | None = None                  # the builder's Python instead of the embeddable one (the tests)
    vulkan: bool = False                        # HLX DLSS's native Vulkan kernels too (--vulkan, slower)


@dataclass
class SetupOutcome:
    ok: bool
    release_dir: Path | None
    version: str
    message: str
    seconds: float
    warning: str = ""                           # ready, with something not built (HelixSR Scaler's network)


class SetupWorker(QThread):
    """Runs the whole acquisition off the GUI thread. Signals arrive on the GUI thread."""

    log = pyqtSignal(str)
    progress = pyqtSignal(str, int, int)        # name, done, total
    stage = pyqtSignal(str)
    finished_with = pyqtSignal(object)          # SetupOutcome

    def __init__(self, request: SetupRequest, parent: QObject | None = None):
        super().__init__(parent)
        self.request = request
        self.warning = ""
        self._cancel = False
        self._process: subprocess.Popen | None = None

    def cancel(self) -> None:
        self._cancel = True
        process = self._process
        if process is not None and process.poll() is None:
            process.terminate()

    def _cancelled(self) -> bool:
        return self._cancel

    def _say(self, text: str) -> None:
        self.log.emit(text)

    def run(self) -> None:
        started = time.monotonic()
        try:
            release_dir, version = self._run()
        except Aborted:
            self.finished_with.emit(SetupOutcome(False, None, "", "Canceled.", time.monotonic() - started))
        except (HelixError, OSError) as exc:
            self.finished_with.emit(SetupOutcome(False, None, "", str(exc), time.monotonic() - started))
        else:
            done = "downloaded" if self.warning else "built"
            self.finished_with.emit(SetupOutcome(True, release_dir, version,
                                                 "HelixSR {0} is {1} in {2}".format(version, done, release_dir),
                                                 time.monotonic() - started, self.warning))

    def _run(self) -> tuple[Path, str]:
        req = self.request
        release = req.release or supported_release()[0]
        if release.error:
            raise HelixError("Could not look up the latest HelixSR release: {0}".format(release.error))
        if not release.asset_url:
            raise HelixError("HelixSR {0} has no zip to download. See {1}".format(release.version, release.url))
        if version_tuple(release.version)[:1] != (SUPPORTED_MAJOR,):
            raise HelixError("HelixSR {0} is not supported. This app sets up HelixSR {1}.x.".format(
                release.version, SUPPORTED_MAJOR))
        for folder in (req.work_dir, req.helix_data):
            free = free_mb(folder)
            if 0 <= free < REQUIRED_DISK_MB:
                raise HelixError(("Only {free} MB free for {folder}. The setup needs about {need:.1f} GB while it "
                                  "runs. Free some space and start again.").format(
                                      free=free, folder=folder, need=REQUIRED_DISK_MB / 1000))
        req.work_dir.mkdir(parents=True, exist_ok=True)

        self.stage.emit("Downloading HelixSR {0}".format(release.version))
        archive = req.work_dir / release.asset_name
        if archive.is_file() and (not release.asset_size or archive.stat().st_size == release.asset_size) and \
                (not release.asset_sha256 or file_digest(archive) == release.asset_sha256):
            self._say("Using the already downloaded {0}".format(archive.name))
        else:
            self._say("Downloading {0}".format(release.asset_url))
            download(release.asset_url, archive, release.asset_sha256, progress=self.progress.emit,
                     cancelled=self._cancelled, name=release.asset_name)
        extracted = req.work_dir / f"HelixSR-{release.version}"
        if extracted.exists():
            shutil.rmtree(extracted)
        release_dir = extract_zip(archive, extracted)
        self._say("Extracted to {0}".format(release_dir))
        if not is_hlx(release_dir / HLX_DIR / HLX_DLL):
            raise HelixError("The release has no HLX FSR 4 ({0}/{1}).".format(HLX_DIR, HLX_DLL))
        self._say("HLX FSR 4 comes built in the release. HLX DLSS's network, for HelixSR Scaler, is next.")
        try:
            self._prerequisites_and_build(release, release_dir)
        except Aborted:
            raise
        except (HelixError, OSError) as exc:
            self.warning = ("HLX FSR 4 is ready. HLX DLSS's network for HelixSR Scaler was not built: {0}"
                            .format(exc))
            self._say(self.warning)
        return release_dir, release.version

    def _prerequisites_and_build(self, release: ReleaseInfo, release_dir: Path) -> None:
        """What the release's scripts pin and this PC still needs, downloaded in parallel and checked, then the build
        of the network (HelixError when it fails)."""
        req = self.request
        pins = parse_pins(release_dir)
        needed = needed_pins(pins, req.helix_data, req.dlss_file)
        unparsed = [k for k in ("dlss", "dxc", "python", "numpy") if k not in pins]
        if unparsed:
            self._say("Could not read the pinned downloads for {0} from the setup scripts.".format(", ".join(unparsed)))
        downloads: dict[str, Path] = {}
        if needed:
            self.stage.emit("Downloading {0} in parallel".format(", ".join(p.label for p in needed)))
            for pin in needed:
                self._say(f"{pin.label}: {pin.url}")
            with ThreadPoolExecutor(max_workers=len(needed)) as pool:
                futures = {pin.key: pool.submit(download, pin.url, req.work_dir / pin.filename, pin.sha256,
                                                self.progress.emit, self._cancelled, pin.label) for pin in needed}
                errors = []
                for key, future in futures.items():
                    try:
                        downloads[key] = future.result()
                    except Aborted:
                        raise
                    except HelixError as exc:
                        errors.append(str(exc))
            if errors:
                raise HelixError("\n".join(errors))
            if "dxc" in downloads:
                unpack_dxc(downloads["dxc"], req.helix_data)
                downloads["dxc"].unlink(missing_ok=True)
                self._say("Shader compiler unpacked to {0}".format(req.helix_data / "dxc"))
            if "python" in downloads:
                unpack_python(downloads["python"], req.helix_data)
                downloads["python"].unlink(missing_ok=True)
                self._say("Embeddable Python unpacked to {0}".format(req.helix_data / "python"))
            if "numpy" in downloads:
                unpack_numpy(downloads["numpy"], req.helix_data)
                downloads["numpy"].unlink(missing_ok=True)
                self._say("numpy unpacked beside it")
        if self._cancelled():
            raise Aborted("cancelled")

        dlss = req.dlss_file or downloads.get("dlss")
        try:
            code = self._build(release_dir, dlss)
        finally:
            if "dlss" in downloads:
                downloads["dlss"].unlink(missing_ok=True)     # NVIDIA's DLL is used once and deleted
                self._say("Deleted the downloaded {0}".format(DLSS_DLL))
        if self._cancelled():
            raise Aborted("cancelled")
        if code != 0:
            raise HelixError("{0} exited with code {1}. See the output on the Setup page.".format(BUILDER, code))

    def _stream(self, command: list[str], cwd: Path, env: dict[str, str], name: str) -> int:
        """Runs *command* with its output in the log, with no console window."""
        self._say("> " + subprocess.list2cmdline(command))
        try:
            self._process = subprocess.Popen(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                             stderr=subprocess.STDOUT, text=True, errors="replace", bufsize=1, env=env,
                                             creationflags=NO_WINDOW)
        except OSError as exc:
            raise HelixError("Could not start {0}: {1}".format(name, exc)) from exc
        assert self._process.stdout is not None
        for line in self._process.stdout:
            self._say(line.rstrip("\n"))
        code = self._process.wait()
        self._process = None
        return code

    def _python(self) -> str:
        """The builder's Python: the embeddable one with numpy, as helixsr-setup.ps1 runs it."""
        req = self.request
        if req.python is not None:
            return str(req.python)
        if not (portable_python_present(req.helix_data) and numpy_present(req.helix_data)):
            raise HelixError("The setup's Python with numpy is missing in {0}.".format(req.helix_data / "python"))
        return str(portable_python(req.helix_data))

    def _build(self, release_dir: Path, dlss: Path | None) -> int:
        """HelixSR's builder, as helixsr-setup.ps1 runs it: on HelixSR (HLX DLSS's helixsr.dll), without frame
        generation (--no-fg) and without the games."""
        req = self.request
        if not dxc_present(req.helix_data):
            raise HelixError("The shader compiler is missing in {0}.".format(req.helix_data / "dxc"))
        payload = release_dir / NGX_DIR
        if not (payload / NGX_NAME).is_file():
            raise HelixError("The release has no HLX DLSS ({0}/{1}).".format(NGX_DIR, NGX_NAME))
        env = {**os.environ, **req.script_env}
        python = self._python()
        dxc = req.helix_data / "dxc" / "dxc.exe"
        builder = release_dir / BUILDER
        command = [python, str(builder), str(payload), "--dxc", str(dxc), "--yes", *req.extra_args, "--no-fg"]
        if req.vulkan:
            command.append("--vulkan")
        if dlss is not None:
            command += ["--dlss", str(dlss)]
        # The build's time on Windows is not measured yet: the stage line shows the time since it started.
        self.stage.emit("Building the network with its Vulkan kernels" if req.vulkan else "Building the network")
        code = self._stream(command, release_dir, env, BUILDER)
        if code != 0 or self._cancelled():
            return code
        try:
            status = subprocess.run([python, str(builder), str(payload), "--status"], capture_output=True, text=True,
                                    errors="replace", timeout=60, env=env, creationflags=NO_WINDOW).stdout.strip()
        except (OSError, subprocess.SubprocessError) as exc:
            status = str(exc)
        self._say("{0}: {1}".format(payload.name, status))
        if "network=1" not in status.split():
            raise HelixError("The build finished, but {0} does not carry the network ({1}).".format(payload.name,
                                                                                                  status))
        return 0


class UpdateChecker(QObject):
    """check_updates() off the GUI thread; finished(dict[str, UpdateStatus]) on the GUI thread."""

    finished = pyqtSignal(object)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._thread: _UpdateThread | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None

    def start(self, payload_version: str) -> bool:
        if self._thread is not None:
            return False
        self._thread = _UpdateThread(payload_version)
        self._thread.result.connect(self._done)
        self._thread.start()
        return True

    def _done(self, result: dict) -> None:
        thread, self._thread = self._thread, None
        if thread is not None:
            thread.wait()
            thread.deleteLater()
        self.finished.emit(result)

    def stop(self) -> None:
        if self._thread is not None:
            self._thread.wait(TIMEOUT * 2000 + 1000)
            self._thread = None


class _UpdateThread(QThread):
    result = pyqtSignal(object)

    def __init__(self, payload_version: str):
        super().__init__()
        self.payload_version = payload_version

    def run(self) -> None:
        self.result.emit(check_updates(self.payload_version))


class DlssFinder(QThread):
    """Scans the Steam libraries for a DLSS DLL with the pinned checksum."""

    found = pyqtSignal(object)      # list[Path]

    def __init__(self, libraries: list[Path], sha256: str, parent: QObject | None = None):
        super().__init__(parent)
        self.libraries, self.sha256 = libraries, sha256
        self._cancel = False

    def cancel(self) -> None:
        self._cancel = True

    def run(self) -> None:
        self.found.emit(find_dlss_dlls(self.libraries, self.sha256, cancelled=lambda: self._cancel))


def pinned_dlss_sha(release_dir: Path | None) -> str:
    """The DLSS checksum from an extracted release, or the one HelixSR 1.2.0 pins when none is at hand."""
    if release_dir is not None:
        pin = parse_pins(release_dir).get("dlss")
        if pin:
            return pin.sha256
    return "be6e434a94ca32499515eb62ca0e6c274526055d568d0426e4c652dcdfb6ee6e"


def latest_work_release(work_dir: Path = WORK_DIR) -> Path | None:
    """The newest extracted release in the work folder, if any."""
    found: list[tuple[tuple[int, ...], Path]] = []
    try:
        for child in work_dir.iterdir():
            if child.is_dir():
                try:
                    found.append((version_tuple(child.name), find_release_dir(child)))
                except (HelixError, OSError):
                    pass
    except OSError:
        return None
    return max(found, default=(None, None))[1]
