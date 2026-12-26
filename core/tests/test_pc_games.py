# SPDX-License-Identifier: GPL-3.0-or-later
"""The GOG games of this PC from GOG's own files, and the processes of one that runs."""

from __future__ import annotations

import json
import os

import pytest

from bc250_core import pc_games
from bc250_core.pc_games import Game
from bc250_core.processes import Detail


def entry(folder, number="7", tasks=None, **values):
    folder.mkdir(parents=True, exist_ok=True)
    if tasks is not None:
        (folder / f"goggame-{number}.info").write_text(
            json.dumps({"name": "A Game", "buildId": "12", "playTasks": tasks}), encoding="utf-8")
    return {"gameid": number, "gamename": "Its name in the registry", "path": str(folder), **values}


def test_the_game_itself_comes_before_its_launcher(tmp_path):
    tasks = [{"type": "FileTask", "category": "launcher", "isPrimary": True, "path": "launcher.exe"},
             {"type": "FileTask", "category": "game", "path": "bin\\game.exe", "arguments": '-a "b c"', "workingDir": "bin"}]
    game, = pc_games.gog([entry(tmp_path / "A", tasks=tasks, exe="launcher.exe")])
    assert (game.title, game.build, game.arguments) == ("A Game", "12", ["-a", "b c"])
    assert game.program == tmp_path / "A/bin/game.exe" and game.starts_in == tmp_path / "A/bin"
    assert game.problem == "Its program is not there"
    (tmp_path / "A/bin").mkdir()
    (tmp_path / "A/bin/game.exe").write_text("")
    assert not game.problem


def test_the_registry_is_enough_without_gogs_file(tmp_path):
    game, = pc_games.gog([entry(tmp_path / "A", exe=str(tmp_path / "A/old.exe"), launchparam="-w")])
    assert (game.title, game.program, game.arguments) == ("Its name in the registry", tmp_path / "A/old.exe", ["-w"])


def test_an_addition_and_a_game_that_is_gone_are_left_out(tmp_path):
    assert pc_games.gog([entry(tmp_path / "A", dependson="6", exe="x.exe"), entry(tmp_path / "B"),
                         {"gameid": "8", "path": str(tmp_path / "gone"), "exe": "x.exe"}]) == []


def listed(*rows):
    return lambda: [Detail(pid, parent, "x.exe", pid, 0, held) for pid, parent, held in rows]


def test_a_game_is_every_program_in_its_folder(tmp_path):
    game = Game("a", "A", "GOG", tmp_path / "A/game.exe", root=tmp_path / "A")
    paths = {5: tmp_path / "A/bin/game.exe", 6: tmp_path / "A2/other.exe", 7: "", os.getpid(): tmp_path / "A/game.exe"}
    found = pc_games.running([game], listed((5, 1, True), (6, 1, False), (7, 1, False), (os.getpid(), 1, False)),
                             lambda pid: str(paths[pid]))
    assert [one.pid for one in found["a"]] == [5] and pc_games.paused(found["a"])


def test_an_added_program_is_itself_and_what_it_started(tmp_path):
    game = Game("a", "A", "Added", tmp_path / "game.exe")
    paths = {5: tmp_path / "game.exe", 6: "C:/Windows/child.exe", 8: tmp_path / "neighbor.exe"}
    found = pc_games.running([game], listed((5, 1, False), (6, 5, False), (8, 1, False)), lambda pid: str(paths[pid]))
    assert sorted(one.pid for one in found["a"]) == [5, 6] and not pc_games.paused(found["a"])


def test_an_emulators_program_counts_for_the_game_it_plays(tmp_path):
    root = tmp_path / "manager"
    one, two = (Game(name, name, "PS4", root / "app/manager.exe", root=root, file=tmp_path / name / "eboot.bin")
                for name in ("one", "two"))
    paths = {5: root / "app/manager.exe", 6: root / "emulator/emulator.exe", 7: root / "app/manager.exe"}
    lines = {5: f'manager.exe --play -g "{one.file}"', 6: f'emulator.exe -g "{one.file}"', 7: "manager.exe"}
    found = pc_games.running([one, two], listed((5, 1, False), (6, 5, False), (7, 1, False)),
                             lambda pid: str(paths[pid]), lines.get)
    assert {key: [each.pid for each in runs] for key, runs in found.items()} == {"one": [5, 6]}


def test_a_folder_that_starts_with_the_name_of_another_is_another_game(tmp_path):
    root = tmp_path / "manager"
    names = ("Tony's", "Tony's 2", "Tony's-3")
    listed_games = [Game(name, name, "PS5", None, root=root, file=tmp_path / name) for name in names]
    for name in names:
        written = f'"{tmp_path / name}"' if " " in str(tmp_path / name) else str(tmp_path / name)
        found = pc_games.running(listed_games, listed((5, 1, False)), lambda pid: str(root / "emulator.exe"),
                                 lambda pid: f"emulator.exe --game {written} --fullscreen")     # noqa: B023
        assert list(found) == [name]


def test_only_what_is_not_in_that_state_yet_changes(monkeypatch):
    changed = []
    monkeypatch.setattr(pc_games.processes, "hold", lambda pids, on: changed.append((pids, on)))
    both = listed((5, 1, True), (6, 1, False))()
    pc_games.pause(both, True)
    pc_games.pause(both, False)
    assert changed == [([6], True), ([5], False)]


@pytest.mark.skipif(os.name != "nt", reason="Windows' own list of processes")
def test_a_real_process_is_held_goes_on_and_ends():
    import subprocess
    import time
    from bc250_core import processes
    program = os.path.join(os.environ["SystemRoot"], "System32", "PING.EXE")
    process = subprocess.Popen([program, "-n", "60", "127.0.0.1"], stdout=subprocess.DEVNULL,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    game = Game("a", "A", "Added", pc_games.Path(program))

    def now():
        return [one for one in pc_games.running([game]).get("a", []) if one.pid == process.pid]
    try:
        time.sleep(0.5)
        assert now() and not pc_games.paused(now()) and now()[0].name.lower() == "ping.exe" and now()[0].memory > 0
        assert "127.0.0.1" in processes.command_line(process.pid)
        pc_games.pause(now(), True)
        assert pc_games.paused(now())
        pc_games.pause(now(), False)
        assert not pc_games.paused(now())
        processes.end([process.pid])
        assert process.wait(5) == 1 and not now()
    finally:
        process.kill()
