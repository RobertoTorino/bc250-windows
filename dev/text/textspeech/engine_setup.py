# SPDX-License-Identifier: GPL-3.0-or-later
r"""Where the speech engine lives and how it gets there. The engine needs onnxruntime, which has wheels for Python
3.10 to 3.13 only, so it cannot run in the checkout's dev venv: it gets a venv of its own beside its model files, in
%LOCALAPPDATA%\bc250-windows-suite\nexus-text-to-speech\ (venv\ and models\), outside the checkout. steps() are the
commands that set it up, run by the window one after the other: the venv (uv brings the right Python by itself;
without uv a Python 3.10 to 3.13 that the py launcher knows makes it), the packages of engine-requirements.txt, and the
model files (engine.py fetch)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from bc250_core.platform import app_data

from . import APP_ID, ROOT
from .engine import missing_files

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)     # a background command shows no console window

ENGINE_DIR = app_data(APP_ID)
ENGINE = Path(__file__).with_name("engine.py")
REQUIREMENTS = ROOT / "engine-requirements.txt"
UV_PYTHON = "3.13"                      # the Python uv brings: the newest one onnxruntime has wheels for
PYTHONS = ("3.13", "3.12", "3.11", "3.10")    # asked of the py launcher, newest first
PACKAGES = ("kokoro_onnx", "soundfile", "msvc_runtime")   # the last: Microsoft's runtime, which onnxruntime needs
NO_PYTHON = ("The speech engine needs uv, or a Python from 3.10 to 3.13 that the Python launcher knows. The app "
             "found neither. Run winget install --id astral-sh.uv, then click Set up the speech engine again.")


class SetupError(Exception):
    """The engine cannot be set up on this machine as it is; the message says what to install."""


def python(root: Path = ENGINE_DIR) -> Path:
    return root / "venv" / "Scripts" / "python.exe"


def models(root: Path = ENGINE_DIR) -> Path:
    return root / "models"


def installed(root: Path = ENGINE_DIR) -> bool:
    """The engine's Python, its packages and the model files are all there."""
    return (python(root).is_file()
            and all(any((root / "venv" / "Lib" / "site-packages").glob(f"{name}*")) for name in PACKAGES)
            and not missing_files(models(root)))


def serve_command(root: Path = ENGINE_DIR) -> list[str]:
    return [str(python(root)), str(ENGINE), "serve", "--models", str(models(root))]


def launcher_python(which=shutil.which, run=subprocess.run) -> list[str] | None:
    """The py launcher's command for the newest Python from 3.10 to 3.13 on this machine ("py -3.12"); None when it
    has none, or there is no py launcher. The launcher ends with an error for a version it does not know."""
    py = which("py")
    if not py:
        return None
    for version in PYTHONS:
        try:
            done = run([py, f"-{version}", "-c", "pass"], capture_output=True, timeout=30, creationflags=NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.returncode == 0:
            return [py, f"-{version}"]
    return None


def steps(root: Path = ENGINE_DIR, which=shutil.which, run=subprocess.run) -> list[list[str]]:
    """The commands that set the engine up in *root*, in order. Running them again repairs an engine: the venv is
    made anew, the packages are brought up to date, and only a missing or damaged model file is downloaded."""
    venv, uv = str(root / "venv"), which("uv")
    if uv:
        make = [[uv, "venv", "--clear", "--python", UV_PYTHON, venv],
                [uv, "pip", "install", "--python", str(python(root)), "--upgrade", "-r", str(REQUIREMENTS)]]
    else:
        found = launcher_python(which, run)
        if not found:
            raise SetupError(NO_PYTHON)
        make = [[*found, "-m", "venv", "--clear", venv],
                [str(python(root)), "-m", "pip", "install", "--upgrade", "-r", str(REQUIREMENTS)]]
    return [*make, [str(python(root)), str(ENGINE), "fetch", "--models", str(models(root))]]


__all__ = ["ENGINE", "ENGINE_DIR", "NO_PYTHON", "PACKAGES", "PYTHONS", "REQUIREMENTS", "SetupError", "UV_PYTHON",
           "installed", "launcher_python", "models", "python", "serve_command", "steps"]
