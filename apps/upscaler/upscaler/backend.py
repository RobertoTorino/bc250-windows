# SPDX-License-Identifier: GPL-3.0-or-later
"""Everything that touches files, without Qt: the imported HelixSR payload, finding a game's FSR 3.1 DLL, the DLL
swap (deploy / remove), HelixSR Scaler through HelixSR's own bridge, the list of known deployments and the Steam
libraries of the user.

HelixSR (github.com/lonewolf0622/HelixSR) 3 brings HLX FSR 4, a drop-in for a game's AMD FidelityFX upscaler DLL (owner,
20-11-2026: the default for a game with FSR 3.1). It is one DLL that comes built in the release
(HLX-FSR4/amd_fidelityfx_upscaler_dx12.dll), with its network inside. The game's amd_fidelityfx_upscaler_dx12.dll (or
amd_fidelityfx_dx12.dll) is renamed to *.original.dll and HLX FSR 4 goes in under the game's name for it, as
HelixSR's own installer does; HLX FSR 4 lists that file's upscalers after its own and falls back to it. No launch
options are needed. The app sets up the latest HelixSR only (owner, 08-12-2026).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import zipfile
from dataclasses import asdict, dataclass, fields
from datetime import datetime
from pathlib import Path
from typing import Callable

from bc250_core import processes
from bc250_core.steam import windows_steam

from . import DATA_HOME


HELIX_DATA = DATA_HOME / "HelixSR"                  # the setup's Python and shader compiler (acquire.py)
FIDELITYFX_DLL = "amd_fidelityfx_dx12.dll"
UPSCALER_DLL = "amd_fidelityfx_upscaler_dx12.dll"
GAME_DLLS = (UPSCALER_DLL, FIDELITYFX_DLL)          # what a game ships, and what HLX FSR 4 replaces
# The builder appends the network to HLX DLSS's DLL: [DLL][weights][pak] and a 32-byte footer that starts with this
# magic, followed by the two sizes and a format number (u64 each).
EMBED_MAGIC = b"HXSRNET1"
ORIGINAL_SUFFIX = ".original.dll"
MAX_SCAN_DEPTH = 12
MODE_REPLACE = "replace"
# HLX FSR 4, the FSR drop-in, built in the release's HLX-FSR4 folder under the game's upscaler DLL's name.
# Its file names its version ("HLX FSR 4 (4.1.2)") in its first megabyte and ends with a footer that starts HLXFSR4D.
HLX_DIR = "HLX-FSR4"
HLX_DLL = UPSCALER_DLL
HLX_MARK = b"HLX FSR 4 ("
HLX_FOOTER = b"HLXFSR4D"
HLX_DOCS = ("README.md", "LICENSE", "THIRD_PARTY_NOTICES.md", "SOURCE.md")
# What HLX FSR 4 writes next to its DLL: its log, and the shader sets that ended a game (left out at the next start)
HLX_FILES = ("HLX_FSR.log", "HLX_FSR_skip.txt")
# HelixSR Scaler (OptiScaler with HelixSR) for games without FSR 3.1 (owner, 20-11-2026). It runs HLX DLSS, the
# network HelixSR's setup builds into HelixSR/helixsr.dll.
# The app keeps the whole release in the payload and installs and removes HelixSR Scaler with HelixSR's own bridge
# (setup/helixsr_bridge.py, the one HelixSR Desktop runs), so a game gets the same files as from HelixSR's setup, and
# each can update or remove what the other installed.
MODE_SCALER = "scaler"
SCALER_RELEASE = "release"                          # the release in the payload folder
BRIDGE = "setup/helixsr_bridge.py"
SCALER_PKG = "helixsr-scaler"                       # HelixSR Scaler's download, in the release
NGX_DLL = "HelixSR/helixsr.dll"                     # HLX DLSS, with the network built into it; also in the game
SCALER_RECORD = "HelixSR-Scaler.files"              # what HelixSR Scaler put into the game's .exe folder
BRIDGE_TIMEOUT = 600                                # seconds: the bridge looks through every game it knows first
BUILD_RECORD = "helixsr_setup.json"                 # what the builder built, in the release ("vulkan": true or false)


class HelixError(Exception):
    """A payload or deployment problem the user can act on; the message is shown as is."""


# ---------------------------------------------------------------------------------------------- files
_DIGESTS: dict[tuple[str, int, int], str] = {}


def file_digest(path: Path) -> str:
    """The file's SHA-256, kept while its size and time stay the same: the window compares DLLs every few seconds,
    and HelixSR's are 58 MB and more."""
    info = os.stat(path)
    key = (str(Path(path).resolve()), info.st_size, info.st_mtime_ns)
    if key not in _DIGESTS:
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
        _DIGESTS[key] = digest.hexdigest()
    return _DIGESTS[key]


def same_file(a: Path, b: Path) -> bool:
    try:
        if a.stat().st_size != b.stat().st_size:
            return False
        return file_digest(a) == file_digest(b)
    except OSError:
        return False


def network_embedded(dll: Path) -> bool:
    """True when the DLL carries the network the builder built into it (HLX DLSS's helixsr.dll)."""
    try:
        with open(dll, "rb") as handle:
            handle.seek(-32, os.SEEK_END)
            return handle.read(8) == EMBED_MAGIC
    except OSError:
        return False


def is_hlx(dll: Path) -> bool:
    """HLX FSR 4's DLL (the FSR drop-in): its footer, or its name in the first 4 MB."""
    try:
        with open(dll, "rb") as handle:
            handle.seek(-24, os.SEEK_END)
            if handle.read(8) == HLX_FOOTER:
                return True
            handle.seek(0)
            return HLX_MARK in handle.read(4 << 20)
    except OSError:
        return False


def payload_dll(payload_dir: Path) -> Path:
    """The DLL a deploy puts into a game: the payload's HLX FSR 4."""
    return payload_dir / HLX_DLL


def original_path(dll: Path) -> Path:
    """amd_fidelityfx_upscaler_dx12.dll -> amd_fidelityfx_upscaler_dx12.original.dll (the game's own file)."""
    return dll.with_name(dll.name[:-len(".dll")] + ORIGINAL_SUFFIX)


# -------------------------------------------------------------------------------------------- payload
@dataclass
class PayloadStatus:
    path: Path
    version: str = ""           # from the README.md that comes with the release, "" when unknown
    hlx: bool = False           # HLX FSR 4: one built DLL, nothing else needed
    scaler: bool = False        # the release with HLX DLSS's network built: HelixSR Scaler can go in
    vulkan: bool = False        # and with HLX DLSS's native Vulkan kernels (the build's --vulkan)

    @property
    def ready(self) -> bool:
        return self.hlx


def payload_version(payload_dir: Path) -> str:
    """From the release's README.md: its title, "# HelixSR 3.4.1"."""
    readme = payload_dir / "README.md"
    try:
        text = readme.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    match = re.search(r"^# HelixSR (\d+(?:\.\d+)+)", text, re.M)
    return match.group(1) if match else ""


def version_key(version: str) -> tuple[int, ...]:
    """The x.y.z in a version text as a tuple, e.g. (1, 4, 3); () when there is none."""
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", version or "")
    return tuple(int(p) for p in match.groups()) if match else ()


def payload_status(payload_dir: Path) -> PayloadStatus:
    return PayloadStatus(payload_dir, payload_version(payload_dir), is_hlx(payload_dir / HLX_DLL),
                         scaler_ready(payload_dir), scaler_vulkan(payload_dir))


def _hlx_in_folder(source: Path) -> Path | None:
    """HLX FSR 4 in an extracted HelixSR release: <release>/HLX-FSR4/, the release folder or one inside source."""
    for folder in (source, *(c for c in sorted(source.iterdir()) if c.is_dir())):
        if is_hlx(folder / HLX_DIR / HLX_DLL):
            return folder / HLX_DIR / HLX_DLL
    return None


def _import_hlx(source: Path, payload_dir: Path) -> list[str] | None:
    """A HelixSR release (folder or zip) into the payload: HLX FSR 4's DLL, the release's notices and the whole
    release. None when *source* has no HLX FSR 4."""
    copied: list[str] = []
    if source.is_file():
        with zipfile.ZipFile(source) as archive:
            names = {m.filename: m for m in archive.infolist() if not m.is_dir()}
            dll = next((n for n in sorted(names, key=lambda n: n.count("/"))
                        if n.endswith(f"{HLX_DIR}/{HLX_DLL}")), None)
            if dll is None:
                return None
            root = dll[:-len(f"{HLX_DIR}/{HLX_DLL}")]
            for member, name in ((dll, HLX_DLL), *((root + doc, doc) for doc in HLX_DOCS)):
                if member in names:
                    with archive.open(names[member]) as src, open(payload_dir / name, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    copied.append(name)
    else:
        dll = _hlx_in_folder(source)
        if dll is None:
            return None
        for path, name in ((dll, HLX_DLL), *((dll.parent.parent / doc, doc) for doc in HLX_DOCS)):
            if path.is_file():
                shutil.copy2(path, payload_dir / name)
                copied.append(name)
    if not is_hlx(payload_dir / HLX_DLL):
        raise HelixError("{0} in {1} is not HLX FSR 4.".format(HLX_DLL, source))
    _keep_release(source, root if source.is_file() else dll.parent.parent, payload_dir)
    if scaler_available(payload_dir):
        copied.append(SCALER_RELEASE + "/")
    return copied


def _link_or_copy(src: str, dst: str) -> None:
    """A hard link where the payload is on the same file system as the source (no second copy), else a copy."""
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _keep_release(source: Path, root: Path | str, payload_dir: Path) -> None:
    """The whole release into the payload's release folder (HelixSR Scaler and the bridge run from it): from
    the extracted folder *root*, or the zip *source* below its folder *root* ("HelixSR-3.4.1/")."""
    target = scaler_release(payload_dir)
    work = payload_dir / (SCALER_RELEASE + ".new")
    shutil.rmtree(work, ignore_errors=True)
    if source.is_file():
        work.mkdir(parents=True)
        base = work.resolve()
        with zipfile.ZipFile(source) as archive:
            for member in archive.infolist():
                if not member.filename.startswith(str(root)) or member.is_dir():
                    continue
                dest = (work / member.filename[len(str(root)):]).resolve()
                if base not in dest.parents:
                    raise HelixError("{0} has a file outside its folder: {1}".format(source.name, member.filename))
                dest.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as src, open(dest, "wb") as dst:
                    shutil.copyfileobj(src, dst)
    else:
        shutil.copytree(Path(root), work, copy_function=_link_or_copy, symlinks=True)
    shutil.rmtree(target, ignore_errors=True)
    work.rename(target)


def import_payload(source: Path, payload_dir: Path) -> list[str]:
    """HLX FSR 4 and the whole release from an extracted release folder (or the release zip) into the payload
    folder; the files copied. Existing payload files are replaced."""
    if not source.exists():
        raise HelixError("{0} does not exist.".format(source))
    if source.is_file() and not zipfile.is_zipfile(source):
        raise HelixError("{0} is not a zip archive or a folder.".format(source.name))
    payload_dir.mkdir(parents=True, exist_ok=True)
    copied = _import_hlx(source, payload_dir)
    if copied is None:
        raise HelixError(("No {0}\\{1} found in {2}. The app takes HelixSR 3. Pick the folder you "
                          "extracted the release to, or the release zip itself.").format(HLX_DIR, HLX_DLL, source))
    return copied


# ------------------------------------------------------------------------------------- game discovery
@dataclass
class GameDll:
    """One FSR 3.1 upscaler DLL found in a game folder, with what is next to it."""

    path: Path
    has_backup: bool            # *.original.dll exists: HelixSR (some build) replaced the game's file
    matches_payload: bool       # the file is byte-identical to the payload's DLL
    restored: bool = False      # a backup is there, but the DLL is the game's again (a game update or a Steam check)

    @property
    def original(self) -> Path:
        return original_path(self.path)

    @property
    def deployed(self) -> bool:
        return self.has_backup or self.matches_payload

    @property
    def state(self) -> str:
        if self.has_backup and self.matches_payload:
            return "HelixSR deployed"
        if self.restored:
            return "Game's own DLL again"
        if self.has_backup:
            return "HelixSR deployed (other build)"
        if self.matches_payload:
            return "HelixSR (no original kept)"
        return "Game's own DLL"


def inspect_dll(path: Path, payload_dir: Path) -> GameDll:
    deployed_dll = payload_dll(payload_dir)
    has_backup = original_path(path).is_file()
    matches = deployed_dll.is_file() and same_file(path, deployed_dll)
    return GameDll(path, has_backup, matches, has_backup and not matches and not is_hlx(path))


def find_game_dlls(game_dir: Path, payload_dir: Path, max_depth: int = MAX_SCAN_DEPTH,
                   cancelled: Callable[[], bool] | None = None) -> list[GameDll]:
    """Every amd_fidelityfx_upscaler_dx12.dll / amd_fidelityfx_dx12.dll under the game folder (Unreal games keep
    it under Engine/Plugins/.../ThirdParty/Win64), shallowest first. *.original.dll backups are not listed.
    *canceled* stops the walk early (what was found so far is returned)."""
    names = {name.lower() for name in GAME_DLLS}
    found: list[Path] = []
    base_depth = len(game_dir.parts)
    for root, dirs, files in os.walk(game_dir):
        if cancelled is not None and cancelled():
            break
        depth = len(Path(root).parts) - base_depth
        if depth >= max_depth:
            dirs[:] = []
        dirs.sort()
        for file in files:
            if file.lower() in names:
                found.append(Path(root) / file)
    found.sort(key=lambda p: (len(p.parts), str(p).lower()))
    return [inspect_dll(path, payload_dir) for path in found]


# ------------------------------------------------------------------------------------- deploy / remove
def _require_ready(payload_dir: Path) -> PayloadStatus:
    status = payload_status(payload_dir)
    if not status.ready:
        raise HelixError("The payload has no HLX FSR 4 yet. Get HelixSR on the Setup page, or import a release.")
    return status


def deploy(target: Path, payload_dir: Path) -> list[Path]:
    """Replace the game's upscaler DLL at `target` with HLX FSR 4. The game's file is kept as *.original.dll (an
    existing backup is never overwritten, so deploying a newer build keeps the real original). Returns the files
    written."""
    _require_ready(payload_dir)
    if target.name.lower() not in {n.lower() for n in GAME_DLLS}:
        raise HelixError("{0} is not an FSR 3.1 upscaler DLL ({1})."
                         .format(target.name, " / ".join(GAME_DLLS)))
    if not target.is_file():
        raise HelixError("{0} does not exist.".format(target))
    backup = original_path(target)
    if not backup.exists():
        target.rename(backup)
    shutil.copy2(payload_dll(payload_dir), target)
    return [target]


def remove(target: Path, payload_dir: Path) -> list[Path]:
    """Undo deploy(): delete HLX FSR 4's files next to `target` and rename *.original.dll back. Refuses when
    `target` is neither a known HelixSR build (no backup) nor identical to the payload DLL."""
    backup = original_path(target)
    deployed_dll = payload_dll(payload_dir)
    if not backup.exists() and not (deployed_dll.is_file() and target.is_file() and same_file(target, deployed_dll)):
        raise HelixError("{0} is not HelixSR. It differs from the payload, and there is no {1} next to it. "
                         "Nothing was changed."
            .format(target.name, backup.name))
    removed = []
    for name in HLX_FILES:
        path = target.parent / name
        if path.exists():
            path.unlink()
            removed.append(path)
    if target.exists():
        target.unlink()
        removed.append(target)
    if backup.exists():
        backup.rename(target)
    return removed


# ------------------------------------------------------------------------------------------ HelixSR Scaler
def scaler_release(payload_dir: Path) -> Path:
    return payload_dir / SCALER_RELEASE


def scaler_available(payload_dir: Path) -> bool:
    """The payload has the release with its bridge and HelixSR Scaler's download."""
    release = scaler_release(payload_dir)
    return (release / BRIDGE).is_file() and (release / SCALER_PKG / "OptiScaler.dll").is_file()


def scaler_ready(payload_dir: Path) -> bool:
    """HelixSR Scaler can go into a game: the release is there and HLX DLSS carries the network built by the setup."""
    return scaler_available(payload_dir) and network_embedded(scaler_release(payload_dir) / NGX_DLL)


def scaler_vulkan(payload_dir: Path) -> bool:
    """HLX DLSS was built with its native Vulkan kernels (owner, 20-11-2026: an option, off by default): Vulkan games
    then run it in Vulkan instead of through HelixSR Scaler's DirectX 12 bridge. From the builder's record."""
    if not scaler_ready(payload_dir):
        return False
    try:
        record = json.loads((scaler_release(payload_dir) / BUILD_RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(record, dict) and record.get("vulkan") is True


Runner = Callable[..., subprocess.CompletedProcess]
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def setup_python() -> Path:
    """The embeddable Python the setup fetched (python.exe in the setup's folder), which runs HelixSR's bridge as
    helixsr-setup.ps1 runs HelixSR's own scripts."""
    return HELIX_DATA / "python" / "python.exe"


def run_bridge(payload_dir: Path, command: str, *args: str, runner: Runner | None = None,
               python: str | None = None) -> dict:
    """HelixSR's bridge on the payload's release: *command* with *args*, its JSON answer. HelixError with its message
    when it says no, or gives no answer."""
    release = scaler_release(payload_dir)
    if python is None:
        if not setup_python().is_file():
            raise HelixError("The setup's Python is missing in {0}. Get HelixSR on the Setup page."
                             .format(setup_python().parent))
        python = str(setup_python())
    argv = [python, "-I", str(release / BRIDGE), str(release), command, *args]
    try:
        done = (runner or subprocess.run)(argv, capture_output=True, text=True, errors="replace",
                                          timeout=BRIDGE_TIMEOUT, cwd=release, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError) as exc:
        raise HelixError("HelixSR's bridge did not run: {0}".format(exc)) from exc
    try:
        answer = json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        answer = None
    if not isinstance(answer, dict):
        raise HelixError("HelixSR's bridge gave no answer: {0}".format(
            done.stderr.strip()[-400:] or "exit code {0}".format(done.returncode)))
    if not answer.get("ok"):
        raise HelixError(str(answer.get("error") or "HelixSR's bridge failed."))
    return answer


def scaler_install(game_dir: Path, payload_dir: Path, runner: Runner | None = None) -> dict:
    """HelixSR Scaler into the game in *game_dir* (next to its .exe), or an update of it; without HelixSR's frame
    generation, which the app does not build. Returns the bridge's answer: its "game" (exe_folder, scaler_dll,
    launch_options) and its "messages"."""
    if not scaler_ready(payload_dir):
        raise HelixError("HelixSR Scaler needs HLX DLSS's network. Get HelixSR on the Setup page builds it.")
    return run_bridge(payload_dir, "install", "--game", str(game_dir), "--way", "scaler",
                      "--scaler", str(scaler_release(payload_dir) / SCALER_PKG), "--fg", "off", runner=runner)


def scaler_remove(game_dir: Path, payload_dir: Path, runner: Runner | None = None,
                  exe_folder: Path | None = None) -> dict:
    """HelixSR Scaler out of the game, the game's own files it replaced put back (the bridge's remove). The bridge
    looks the game up again afterwards for its answer, and does not find a folder outside the stores' libraries once
    Scaler's files are gone: with HelixSR Scaler's record gone from *exe_folder*, the removal stands all the same."""
    if not scaler_available(payload_dir):
        raise HelixError("The payload has no HelixSR release to remove HelixSR Scaler with. Import it again.")
    try:
        return run_bridge(payload_dir, "remove", "--game", str(game_dir), runner=runner)
    except HelixError:
        if exe_folder is not None and exe_folder.is_dir() and not (exe_folder / SCALER_RECORD).exists():
            return {"ok": True, "messages": ["HelixSR Scaler removed"]}
        raise


# ------------------------------------------------------------------------------------------ deployments
@dataclass
class Deployment:
    path: str                   # the replaced DLL (MODE_REPLACE) or the game folder (MODE_SCALER)
    mode: str
    game: str                   # display name: the game folder
    deployed_at: str = ""       # ISO timestamp of the last deploy
    helixsr_version: str = ""
    target: str = ""            # MODE_SCALER: the game's .exe folder, where HelixSR Scaler is (path: the game)

    @property
    def location(self) -> Path:
        return Path(self.path)

    @property
    def folder(self) -> Path:
        if self.mode == MODE_SCALER:
            return Path(self.target) if self.target else self.location
        return self.location.parent


OLDER, RESTORED = "Older build", "Original restored"     # the states Update older games puts right


def _other_build(dep: Deployment, payload_dir: Path) -> tuple[str, str]:
    """A deployment whose DLL is not the payload's: newer when an older release was imported, older otherwise."""
    deployed, payload = version_key(dep.helixsr_version), version_key(payload_version(payload_dir))
    if deployed and payload and deployed > payload:
        return "warn", "Newer build"
    return "warn", OLDER


def deployment_state(dep: Deployment, payload_dir: Path) -> tuple[str, str]:
    """(kind, text) for a status pill: ok = HelixSR in place, warn = partly, bad = gone / original restored."""
    folder = dep.folder
    if not folder.is_dir():
        return "bad", "Folder gone"
    if dep.mode == MODE_SCALER:
        if not (folder / SCALER_RECORD).is_file():
            return "bad", "Removed"
        dll = folder / NGX_DLL
        if not dll.is_file() or not network_embedded(dll):
            return "warn", "Network files missing"
        built = scaler_release(payload_dir) / NGX_DLL
        if built.is_file() and not same_file(dll, built):
            return _other_build(dep, payload_dir)
        return "ok", "In place"
    info = inspect_dll(dep.location, payload_dir) if dep.location.is_file() else None
    if info is None:
        return (("bad", "DLL missing") if not original_path(dep.location).exists()
                else ("warn", "Only the backup is left"))
    if not info.deployed or info.restored:
        return "bad", RESTORED
    return ("ok", "In place") if info.matches_payload else _other_build(dep, payload_dir)


def needs_update(dep: Deployment, payload_dir: Path) -> bool:
    """A deployment Update older games brings to the payload: an older build, or the game's DLL back in place."""
    return deployment_state(dep, payload_dir)[1] in (OLDER, RESTORED) and \
        ((dep.mode == MODE_SCALER and scaler_ready(payload_dir)) or dep.location.is_file())


def update_deployment(dep: Deployment, payload_dir: Path) -> list[Path]:
    """Put the payload's HelixSR where *dep* is, as Deploy did. A game's backup is never overwritten (deploy())."""
    if dep.mode == MODE_SCALER:                 # the bridge keeps the game's OptiScaler.ini (the settings)
        scaler_install(dep.location, payload_dir)
        return [dep.folder]
    return deploy(dep.location, payload_dir)


class DeploymentStore:
    """deployments.json: where HelixSR was put, so the window can show their state and Remove finds them."""

    def __init__(self, path: Path):
        self.path = path
        self.items: list[Deployment] = []
        self.load()

    def load(self) -> None:
        self.items = []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        known = {f.name for f in fields(Deployment)}
        for raw in data.get("deployments", []) if isinstance(data, dict) else []:
            if isinstance(raw, dict) and {"path", "mode", "game"} <= raw.keys():
                self.items.append(Deployment(**{k: str(v) for k, v in raw.items() if k in known}))

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps({"deployments": [asdict(d) for d in self.items]}, indent=2)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(text + "\n", encoding="utf-8", newline="")
        tmp.replace(self.path)

    def find(self, location: Path) -> Deployment | None:
        key = str(location)
        return next((d for d in self.items if d.path == key), None)

    def record(self, location: Path, mode: str, game: str, version: str) -> Deployment:
        dep = self.find(location)
        if dep is None:
            dep = Deployment(str(location), mode, game)
            self.items.append(dep)
        dep.mode, dep.game, dep.helixsr_version = mode, game, version
        dep.deployed_at = datetime.now().isoformat(timespec="seconds")
        self.items.sort(key=lambda d: (d.game.lower(), d.path))
        self.save()
        return dep

    def forget(self, location: Path) -> None:
        before = len(self.items)
        self.items = [d for d in self.items if d.path != str(location)]
        if len(self.items) != before:
            self.save()


def game_name(path: Path, libraries: list[Path] | None = None) -> str:
    """The game folder's name: the steamapps/common child when the path is inside a Steam library, else the
    first folder above the DLL that is not a plain engine subfolder."""
    for library in libraries or []:
        common = library / "common"
        try:
            relative = path.resolve().relative_to(common.resolve())
        except (ValueError, OSError):
            continue
        if relative.parts:
            return relative.parts[0]
    folder = path if path.is_dir() else path.parent
    skip = {"win64", "binaries", "thirdparty", "plugins", "engine", "bin", "x64", "helixsr"}
    for parent in (folder, *folder.parents):
        if parent.name.lower() not in skip and parent.name:
            return parent.name
    return folder.name or str(folder)


# ------------------------------------------------------------------------------------------------ steam
def steam_roots(folder: Path | None = None) -> list[Path]:
    """Steam's folder (*folder*, else the one Steam's registry key names), when it has a steamapps folder."""
    folder = folder or windows_steam()
    if folder is None:
        return []
    try:
        resolved = folder.resolve()
    except OSError:
        return []
    return [resolved] if (resolved / "steamapps").is_dir() else []


_VDF_PATH_RE = re.compile(r'"path"\s+"((?:[^"\\]|\\.)*)"')


def steam_libraries(folder: Path | None = None) -> list[Path]:
    """Every steamapps folder: the Steam roots plus the libraries listed in libraryfolders.vdf."""
    libraries: list[Path] = []

    def add(path: Path) -> None:
        try:
            resolved = path.resolve()
        except OSError:
            return
        if (resolved / "common").is_dir() and resolved not in libraries:
            libraries.append(resolved)

    for root in steam_roots(folder):
        add(root / "steamapps")
        vdf = root / "steamapps" / "libraryfolders.vdf"
        try:
            text = vdf.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for raw in _VDF_PATH_RE.findall(text):
            add(Path(raw.replace("\\\\", "\\")) / "steamapps")
    return libraries


def steam_games(libraries: list[Path]) -> list[Path]:
    games: list[Path] = []
    for library in libraries:
        try:
            games.extend(p for p in (library / "common").iterdir() if p.is_dir())
        except OSError:
            continue
    return sorted(games, key=lambda p: p.name.lower())


_STEAM_TOOL_RE = re.compile(r"^(Steamworks Shared|Steam Controller Configs)$", re.IGNORECASE)
_ACF_RE = {"appid": re.compile(r'"appid"\s+"(\d+)"'), "installdir": re.compile(r'"installdir"\s+"([^"]+)"')}


def is_steam_tool(folder: Path) -> bool:
    """Steam's own folders in steamapps/common (the redistributables, the controller configs), not games."""
    return bool(_STEAM_TOOL_RE.match(folder.name))


def steam_app_ids(libraries: list[Path]) -> dict[Path, str]:
    """The Steam AppID of each installed game folder, from the libraries' appmanifest_<id>.acf files."""
    ids: dict[Path, str] = {}
    for library in libraries:
        try:
            manifests = sorted(library.glob("appmanifest_*.acf"))
        except OSError:
            continue
        for manifest in manifests:
            try:
                text = manifest.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            app_id = _ACF_RE["appid"].search(text)
            folder = _ACF_RE["installdir"].search(text)
            if app_id and folder:
                ids[library / "common" / folder.group(1)] = app_id.group(1)
    return ids


def game_running(game_dir: Path, take: processes.Snapshot | None = None, max_depth: int = 7) -> bool:
    """True when a program of the game's folder runs: the name of an .exe in *game_dir* in Windows' list of
    processes. Windows starts a Steam game as its own .exe, so its name is the sign."""
    names: set[str] = set()
    base_depth = len(game_dir.parts)
    for root, dirs, files in os.walk(game_dir):
        if len(Path(root).parts) - base_depth >= max_depth:
            dirs[:] = []
        names.update(name.lower() for name in files if name.lower().endswith(".exe"))
    if not names:
        return False
    return bool(processes.find(lambda name, _pid: name.lower() in names, take))


# ------------------------------------------------------------------------------------------ games list
@dataclass
class GameScan:
    """What HelixSR could do for one game, from the FSR 3.1 DLLs in its folder."""

    folder: Path
    dlls: list[GameDll]
    app_id: str = ""            # Steam's AppID, "" outside Steam
    payload_version: str = ""

    @property
    def usable(self) -> bool:
        return bool(self.dlls)

    def targets(self) -> list[GameDll]:
        """Where Run with HelixSR puts HelixSR: the DLLs HelixSR is in (or was, before the game put its own back);
        else in each folder with FSR 3.1 its upscaler DLL, or amd_fidelityfx_dx12.dll where that is the only one."""
        deployed = [d for d in self.dlls if d.deployed]
        if deployed:
            return deployed
        per_folder: dict[Path, GameDll] = {}
        for dll in self.dlls:
            best = per_folder.get(dll.path.parent)
            if best is None or dll.path.name.lower() == UPSCALER_DLL:
                per_folder[dll.path.parent] = dll
        return list(per_folder.values())

    def state(self) -> tuple[str, str]:
        """(kind, text) for the games list."""
        if not self.dlls:
            return "neutral", "No AMD FSR 3.1 DLL. This game needs HelixSR Scaler."
        targets = self.targets()
        if any(d.restored for d in targets):
            return "bad", "The game put its own DLL back"
        if not any(d.deployed for d in targets):
            return "info", "Not installed"
        if all(d.matches_payload for d in targets):
            return "ok", " ".join(filter(None, ("HelixSR", self.payload_version, "installed")))
        available = "HelixSR {0}".format(self.payload_version) if self.payload_version else "The payload's"
        return "warn", "Another HelixSR build installed. {0} is available.".format(available)


def scan_game(folder: Path, payload_dir: Path, app_id: str = "",
              cancelled: Callable[[], bool] | None = None) -> GameScan:
    return GameScan(folder, find_game_dlls(folder, payload_dir, cancelled=cancelled), app_id,
                    payload_version(payload_dir))
