# SPDX-License-Identifier: GPL-3.0-or-later
"""The PS4 games in the list: where they are looked for, what starts them and what is missing."""

from __future__ import annotations

import pytest
import samples

from bc250_core import builds
from game_loader import games


@pytest.fixture
def manager(tmp_path, monkeypatch):
    """Win shadPS4 Manager's folder, still empty."""
    monkeypatch.setattr(games, "app_data", lambda app_id: tmp_path / "data" / app_id)
    return tmp_path / "data/win-shadps4"


def test_the_ps4_games_of_the_user_folder_and_a_drive(tmp_path, manager):
    first = samples.put(tmp_path / "home/Games/PS4/[PS4] Beta/eboot.bin")
    picture = samples.put(first.parent / "sce_sys/icon0.png")
    second = samples.put(tmp_path / "card/Games/PS4/Alpha/eboot.bin")
    samples.put(tmp_path / "card/elsewhere/Gamma/eboot.bin")
    samples.put(manager / "app/Win-shadPS4-Manager.exe")
    alpha, beta = games.ps4(tmp_path / "home", lambda: [tmp_path / "card", tmp_path / "empty"])
    assert (alpha.title, alpha.file, alpha.icon) == ("Alpha", second, None)
    assert (beta.title, beta.source, beta.file, beta.icon) == ("Beta", "PS4", first, picture)
    assert beta.command == [str(manager / "app/Win-shadPS4-Manager.exe"), "--play", "-f", "true", "-g", str(first)]
    assert beta.root == manager


def test_it_says_what_is_missing(tmp_path, manager):
    samples.put(tmp_path / "Games/PS4/A/eboot.bin")

    def problem():
        game, = games.ps4(tmp_path, lambda: [])
        return game.problem
    assert problem() == "Install Win shadPS4 Manager first"
    samples.put(manager / "app/Win-shadPS4-Manager.exe")
    assert problem() == "Install shadPS4 in Win shadPS4 Manager first"
    samples.put(manager / "emulator/build/shadPS4.exe")
    samples.put(manager / "emulator" / builds.CURRENT, "build")
    assert problem() == ""


def test_no_folder_is_made(tmp_path, manager):
    assert games.ps4(tmp_path, lambda: []) == [] and not (tmp_path / "Games").exists()
