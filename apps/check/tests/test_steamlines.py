# SPDX-License-Identifier: GPL-3.0-or-later
"""Launch options in Steam whose game monitor can no longer start: read from localconfig.vdf, the reason, the fixed
line and the game's name; the games in Steam's libraries. Steam's folder is a temp folder, never the registry's."""

from __future__ import annotations

import os
from pathlib import Path

from board_test import steamlines

PREFIX = r'"C:\Users\x\AppData\Local\bc250-windows-suite\win-check\Win-Board-Test.exe" --gamemon'


def localconfig(apps: dict[str, str]) -> str:
    def esc(text: str) -> str:
        return text.replace("\\", "\\\\").replace('"', '\\"')
    entries = "".join(f'\t\t\t\t\t"{appid}"\n\t\t\t\t\t{{\n\t\t\t\t\t\t"LastPlayed"\t\t"1760000000"\n'
                      f'\t\t\t\t\t\t"LaunchOptions"\t\t"{esc(line)}"\n\t\t\t\t\t}}\n' for appid, line in apps.items())
    return ('"UserLocalConfigStore"\n{\n\t"Software"\n\t{\n\t\t"Valve"\n\t\t{\n\t\t\t"Steam"\n\t\t\t{\n'
            '\t\t\t\t"LaunchOptions"\t\t"not an app"\n'
            f'\t\t\t\t"apps"\n\t\t\t\t{{\n{entries}\t\t\t\t}}\n\t\t\t}}\n\t\t}}\n\t}}\n}}\n')


def program(folder: Path, name: str = "Win-Board-Test.exe") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text("", encoding="utf-8")
    return folder / name


def app_folder(folder: Path) -> Path:
    (folder / "board_test").mkdir(parents=True)
    (folder / "board_test" / "gamemon.py").write_text("", encoding="utf-8")
    return folder


def checkout_line(python: Path, app: Path, core: Path, package: str = "board_test") -> str:
    return (f"\"{python}\" -c \"import sys; sys.path[:0] = [r'{app}', r'{core}']; from {package}.gamemon import main; "
            f"sys.exit(main())\"")


def steam_with(tmp_path: Path, users: dict[str, dict[str, str]]) -> Path:
    steam = tmp_path / "Steam"
    for user, apps in users.items():
        config = steam / "userdata" / user / "config"
        config.mkdir(parents=True)
        (config / "localconfig.vdf").write_text(localconfig(apps), encoding="utf-8")
    return steam


def test_launch_options_reads_apps_only_and_unescapes():
    text = localconfig({"389730": 'FOO="a b" %command%', "10": "", "297860": PREFIX + " %command%"})
    assert steamlines.launch_options(text) == {"389730": 'FOO="a b" %command%', "297860": PREFIX + " %command%"}


def test_lines_without_gamemon_are_left_alone():
    for line in ("%command%", "-dx11", '"C:\\Tools\\wrap.exe" %command% -novid', "%command% --gamemonitor"):
        assert steamlines.gamemon_problem(line) is None


def test_release_line(tmp_path):
    exe = program(tmp_path / "my app")
    assert steamlines.gamemon_problem(f'"{exe}" --gamemon %command%') is None
    gone = tmp_path / "moved" / "Win-Board-Test.exe"
    assert steamlines.gamemon_problem(f'"{gone}" --gamemon %command% -novid') == f"its program is gone ({gone})"


def test_checkout_line_and_each_missing_part(tmp_path):
    python = program(tmp_path / "venv" / "Scripts", "pythonw.exe")
    app, core = app_folder(tmp_path / "app"), tmp_path / "core"
    core.mkdir()
    assert steamlines.gamemon_problem(checkout_line(python, app, core) + " %command%") is None
    assert steamlines.gamemon_problem(checkout_line(tmp_path / "py.exe", app, core)).startswith("its python is gone")
    assert steamlines.gamemon_problem(checkout_line(python, app, tmp_path / "gone")) == \
        f"its folder is gone ({tmp_path / 'gone'})"
    assert steamlines.gamemon_problem(checkout_line(python, app, core, "bc250_gui")) == \
        "it names the package bc250_gui, now board_test"
    assert steamlines.gamemon_problem(checkout_line(python, core, core)) == "its folders have no board_test"


def test_fixed_line_keeps_what_surrounds_the_gamemon_part(tmp_path):
    old = f'"{tmp_path / "gone.exe"}" --gamemon'
    assert steamlines.fixed_line(f"{old} %command% -novid", PREFIX) == f"{PREFIX} %command% -novid"
    python = tmp_path / "pythonw.exe"
    line = checkout_line(python, tmp_path, tmp_path) + " %command% -dx11"
    assert steamlines.fixed_line(line, PREFIX) == f"{PREFIX} %command% -dx11"


def library_with(steam: Path, tmp_path: Path) -> Path:
    (steam / "steamapps").mkdir(parents=True, exist_ok=True)
    (steam / "steamapps" / "appmanifest_389730.acf").write_text(
        '"AppState"\n{\n\t"appid"\t\t"389730"\n\t"name"\t\t"TEKKEN 7"\n\t"installdir"\t\t"TEKKEN 7"\n}\n',
        encoding="utf-8")
    library = tmp_path / "games"
    (library / "steamapps").mkdir(parents=True)
    (library / "steamapps" / "appmanifest_297860.acf").write_text(
        '"AppState"\n{\n\t"name"\t\t"Split/Second"\n\t"installdir"\t\t"Split Second"\n}\n', encoding="utf-8")
    escaped = str(library).replace("\\", "\\\\")
    (steam / "steamapps" / "libraryfolders.vdf").write_text(
        f'"libraryfolders"\n{{\n\t"0"\n\t{{\n\t\t"path"\t\t"{str(steam).replace(chr(92), chr(92) * 2)}"\n\t}}\n'
        f'\t"1"\n\t{{\n\t\t"path"\t\t"{escaped}"\n\t}}\n}}\n', encoding="utf-8")
    return library


def test_stale_lines_over_every_user_with_names_from_any_library(tmp_path):
    good = f'"{program(tmp_path / "app")}" --gamemon %command%'
    old = f'"{tmp_path / "moved" / "Win-Board-Test.exe"}" --gamemon'
    steam = steam_with(tmp_path, {
        "111": {"389730": old + " %command% -novid", "297860": old + " %command%", "570": good},
        "222": {"389730": old + " %command%", "851670": "%command%"},
    })
    library_with(steam, tmp_path)
    stale = steamlines.stale_lines(steam, PREFIX)
    assert [(s.appid, s.name, s.fixed) for s in stale] == [
        ("297860", "Split/Second", PREFIX + " %command%"),
        ("389730", "TEKKEN 7", PREFIX + " %command% -novid"),
    ]


def test_installed_games_and_the_game_of_a_program(tmp_path):
    steam = tmp_path / "Steam"
    library = library_with(steam, tmp_path)
    games = steamlines.installed_games(steam)
    assert [(g.appid, g.name, g.folder) for g in games] == [
        ("389730", "TEKKEN 7", steam / "steamapps" / "common" / "TEKKEN 7"),
        ("297860", "Split/Second", library / "steamapps" / "common" / "Split Second")]
    exe = library / "steamapps" / "common" / "split second" / "SplitSecond.exe"
    assert steamlines.game_of(exe, games).appid == "297860"
    assert steamlines.game_of(tmp_path / "other.exe", games) is None
    assert steamlines.installed_games(None) == []


def test_no_steam_or_no_name(tmp_path):
    assert steamlines.stale_lines(None, PREFIX) == []
    steam = steam_with(tmp_path, {"1": {"42": f'"{tmp_path / "gone.exe"}" --gamemon %command%'}})
    assert [s.name for s in steamlines.stale_lines(steam, PREFIX)] == ["AppID 42"]


def test_from_checkout(tmp_path):
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    (tmp_path / "repo" / "apps" / "check").mkdir(parents=True)
    (tmp_path / "local" / "win-check").mkdir(parents=True)
    assert steamlines.from_checkout(tmp_path / "repo" / "apps" / "check")
    assert not steamlines.from_checkout(tmp_path / "local" / "win-check")


def test_scan_reads_only(tmp_path):
    steam = steam_with(tmp_path, {"1": {"297860": f'"{tmp_path / "gone.exe"}" --gamemon %command%'}})
    config = steam / "userdata" / "1" / "config" / "localconfig.vdf"
    before = (config.read_bytes(), os.stat(config).st_mtime_ns)
    steamlines.stale_lines(steam, PREFIX)
    assert (config.read_bytes(), os.stat(config).st_mtime_ns) == before
