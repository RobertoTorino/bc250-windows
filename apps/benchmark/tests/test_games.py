# SPDX-License-Identifier: GPL-3.0-or-later
"""A game's files on Windows: Steam's library, its registry values, the results of its own benchmark, and the board."""

from __future__ import annotations

import json
import os
from types import SimpleNamespace

from fake_game import FakeRegistry, settings
from samples import DPM as ANSWER

from game_benchmark import board, games
from game_benchmark.profiles import CYBERPUNK, SOTTR, for_title


def gog_cyberpunk(tmp_path, gog):
    """Cyberpunk 2077 as GOG installs it; its registered program is the launcher. Its game program."""
    folder = tmp_path / "Games/Cyberpunk 2077"
    program = folder / "bin/x64/Cyberpunk2077.exe"
    program.parent.mkdir(parents=True)
    program.write_bytes(b"MZ")
    (folder / f"goggame-{CYBERPUNK.gog}.info").write_text(json.dumps({"name": "Cyberpunk 2077", "playTasks": [
        {"category": "launcher", "isPrimary": True, "path": "REDprelauncher.exe", "type": "FileTask"},
        {"category": "game", "path": "bin\\x64\\Cyberpunk2077.exe", "type": "FileTask"}]}), encoding="utf-8")
    (folder / f"goggame-{CYBERPUNK.gog}.ico").write_bytes(b"icon")
    gog.append({"gameid": CYBERPUNK.gog, "path": str(folder), "exe": str(folder / "REDprelauncher.exe")})
    return program


def test_a_gog_game_comes_before_steams(tmp_path, gog, steam):
    assert games.source(tmp_path, CYBERPUNK) == "Not installed" and games.place(tmp_path, CYBERPUNK) is None
    program = gog_cyberpunk(tmp_path, gog)
    game = games.gog_game(CYBERPUNK)
    assert game.program == program and game.arguments == ["--launcher-skip"]
    assert games.source(tmp_path, CYBERPUNK) == "GOG" and games.place(tmp_path, CYBERPUNK) == program.parents[2]
    assert games.picture(CYBERPUNK).suffix == ".ico" and games.picture(SOTTR) is None


def test_the_game_is_installed_in_one_of_steams_libraries(tmp_path, steam):
    other = tmp_path / "disk"
    (steam / "steamapps").mkdir(parents=True)
    (steam / "steamapps/libraryfolders.vdf").write_text(f'"0" {{ "path" "{other.as_posix()}" }}', encoding="utf-8")
    assert not games.steam_library(tmp_path, SOTTR)
    (other / "steamapps").mkdir(parents=True)
    (other / "steamapps/appmanifest_750920.acf").write_text('"AppState"\n{\n}\n', encoding="utf-8")
    assert games.steam_library(tmp_path, SOTTR)
    assert games.launch_address(SOTTR) == "steam://rungameid/750920"


def test_values_are_written_once():
    registry = FakeRegistry({SOTTR.registry: {"AA": (2, 4), "VSync": (1, 4)}})
    assert games.write_values(SOTTR, registry) == len(SOTTR.values) - 1   # AA was right already
    assert games.write_values(SOTTR, registry) == 0
    assert registry.keys[SOTTR.registry]["VSync"] == (0, 4)


def test_a_result_and_its_frame_times(tmp_path):
    result = tmp_path / "SOTTR_BC-250_2026-12-17_11.24.31.txt"
    result.write_text("Raw Benchmark Statistics for 1 run:\r\n\t\tAverage FPS: 76.6\r\n\t\tNum Frames: 12051\r\n"
                      f"\r\nSettings:\r\n\r\n{settings(VSync='true')}\x00", encoding="utf-8")
    twin = tmp_path / "SOTTR_BC-250_frametimes_2026-12-17_11.24.31.txt"
    twin.write_text("Frame, Time (ms), Delta (ms) , Memory (mb)\r\n", encoding="utf-8")
    read = games.read_result(result)
    assert (read.average, read.frames, read.frametimes) == (76.6, 12051, twin)
    assert games.differences(read, SOTTR) == ["VSync"]
    os.utime(result, (100, 100))
    assert games.results(tmp_path, 50) == [result] and games.results(tmp_path, 200) == []


def test_the_profile_is_found_by_its_title():
    assert for_title("shadow of the tomb raider") is SOTTR and for_title("Other") is None
    assert SOTTR.values["FullscreenWidth"] == 1920 and SOTTR.checked["VSync"] == "false"


def answer(found: dict):
    text = json.dumps(found)
    return lambda *_a, **_k: type("Out", (), {"stdout": text})()


def test_the_board_is_read_without_an_administrator():
    found = board.read(answer({"cores": 8, "threads": 16, "clock": 3200, "gpu": "BC-250 GPU", "driver": "40.7.216.117",
                               "memory": 8 * 2**30, "plan": "High performance",
                               "limit": "    Current AC Power Setting Index: 0x00000064", "build": "26300.10253",
                               "version": "26H2", "waiting": False, "file": "0123456789ABCDEF"}), SimpleNamespace(lines=lambda *_a: ANSWER))
    assert found == {"Cores": "8 cores, 16 threads", "GPU clock limit": "1800 MHz", "Memory split": "8192 MB",
                     "CPU clock limit": "100% of 3200 MHz, High performance", "Windows": "26H2 build 26300.10253",
                     "GPU driver": "40.7.216.117", "Driver file": "0123456789ab", "Update waiting": "No"}
    assert board.changed(found, {**found, "GPU driver": "40.8", "Update waiting": "Yes"}) == ["GPU driver"]


def test_no_answer_from_windows_is_dashes():
    found = board.read(lambda *_a, **_k: type("Out", (), {"stdout": "not json"})(), SimpleNamespace(lines=lambda *_a: []))
    assert set(found.values()) == {"—"}
