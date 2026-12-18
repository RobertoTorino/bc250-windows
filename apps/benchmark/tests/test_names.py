# SPDX-License-Identifier: GPL-3.0-or-later
"""One name for a game whose program has another name on each system."""

from __future__ import annotations

from pathlib import Path

import pytest

from game_benchmark import logs, names
from samples import mangohud, presentmon

TOMB = "Shadow of the Tomb Raider"


def program(path: Path, mode: int = 0o755) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    path.chmod(mode)


def steam_game(library: Path, number: int, title: str, folder: str, *programs: str) -> None:
    apps = library / "steamapps"
    apps.mkdir(parents=True, exist_ok=True)
    escaped = title.replace('"', '\\"')
    (apps / f"appmanifest_{number}.acf").write_text(
        f'"AppState"\n{{\n\t"name"\t\t"{escaped}"\n\t"installdir"\t\t"{folder}"\n}}\n', encoding="utf-8")
    for name in programs:
        program(apps / "common" / folder / name)


@pytest.mark.parametrize("name, key", [
    ("Polaris-Win64-Shipping", "polaris"), ("TEKKEN 8", "tekken8"), ("game_dx12", "game"), ("Win64", "win64"),
    ("Cyberpunk 2077", "cyberpunk2077")])
def test_key(name, key):
    assert names.key(name) == key


@pytest.mark.parametrize("title, initials", [
    (TOMB, "sottr"), ("ShadowOfTheTombRaider", "sottr"), ("Red Dead Redemption 2", "rdr2"), ("TEKKEN 8", "")])
def test_initials(title, initials):
    assert names.initials(title) == initials


def test_steams_games_in_every_library(tmp_path, steam):
    other = tmp_path / "disk"
    steam_game(steam, 1, TOMB, "Tomb", "SOTTR.exe")
    steam_game(other, 2, 'The "Best" 8', "Best", "Polaris/Binaries/Win64/Polaris-Win64-Shipping.exe")
    (steam / "steamapps/libraryfolders.vdf").write_text(f'"0" {{ "path" "{other.as_posix()}" }}', encoding="utf-8")
    known = names.installed(tmp_path)
    assert known.titles == [TOMB, 'The "Best" 8']
    assert names.games(["SOTTR", "ShadowOfTheTombRaider", "Polaris-Win64-Shipping"], known) == {
        "SOTTR": TOMB, "ShadowOfTheTombRaider": TOMB, "Polaris-Win64-Shipping": 'The "Best" 8'}


def test_nothing_is_joined_when_two_games_fit(tmp_path, steam):
    steam_game(steam, 1, "Son of the Test Run", "One", "game.exe")
    steam_game(steam, 2, TOMB, "Two", "game.exe")
    assert names.games(["SOTTR", "game"], names.installed(tmp_path)) == {"SOTTR": "SOTTR", "game": "game"}


def test_a_game_that_is_not_installed():
    """The two names of the logs come together, and the capitals do not matter."""
    found = names.games(["SOTTR", "ShadowOfTheTombRaider", "vkcube", "VKCube"], names.Titles())
    assert found == {"SOTTR": "ShadowOfTheTombRaider", "ShadowOfTheTombRaider": "ShadowOfTheTombRaider",
                     "vkcube": "vkcube", "VKCube": "vkcube"}


def test_the_logs_of_both_systems_are_one_game(tmp_path, steam):
    steam_game(steam, 1, TOMB, "Tomb", "SOTTR.exe")
    paths = [mangohud(tmp_path / "ShadowOfTheTombRaider_2026-12-16_16-20-30.csv", [10.0] * 200),
             presentmon(tmp_path / "run.csv", [12.0] * 200, "SOTTR.exe")]
    assert [entry.game for entry in logs.read(paths, names.installed(tmp_path))] == [TOMB, TOMB]
