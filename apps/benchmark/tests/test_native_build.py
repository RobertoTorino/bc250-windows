# SPDX-License-Identifier: GPL-3.0-or-later
"""bc250bench.exe builds, and takes what the app gives it. CI has CMake and the compiler; the board has neither, so it skips
there. No scene runs here: CI has no BC-250."""

from __future__ import annotations

import re
import shutil
import subprocess

import pytest

from game_benchmark import ROOT, driver_bench

SOURCE = ROOT / "native" / "bc250bench"


@pytest.mark.skipif(shutil.which("cmake") is None, reason="needs CMake and Visual Studio's compiler")
def test_bc250bench_builds(tmp_path):
    for command in (["cmake", "-S", str(SOURCE), "-B", str(tmp_path), "-A", "x64"],
                    ["cmake", "--build", str(tmp_path), "--config", "Release"]):
        done = subprocess.run(command, capture_output=True, text=True, timeout=300, check=False)
        assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    program = tmp_path / "Release" / driver_bench.PROGRAM
    refused = subprocess.run([str(program), "--nothing"], capture_output=True, text=True, timeout=30, check=False)
    assert refused.returncode == 1 and refused.stdout.startswith("ERROR: ")


def test_the_program_knows_every_scene_and_option():
    code = (SOURCE / "main.cpp").read_text(encoding="utf-8")
    for scene in driver_bench.SCENES:
        assert f'scene == L"{scene.key}"' in code and f'L"--{scene.size[0]}"' in code
    assert all(f'L"{option}"' in code for option in ("--probe", "--scene", "--seconds", "--marker", "--frames"))
    assert re.search(r"static const int VERSION = \d+;", code)
