# SPDX-License-Identifier: GPL-3.0-or-later
"""The Games page: the sessions of every game with the chosen one's numbers and verdicts, a game's settings, a session's
graphs and the launch lines in Steam that will not start. Steam is a temp folder or none."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QApplication

from bc250_core.full import popups
from board_test import gamecfg, gamemon, ingame

from test_steamlines import steam_with

FIELDS = ",".join(gamemon.FIELDS)


@pytest.fixture(autouse=True)
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(gamecfg, "CONFIG_PATH", tmp_path / "data" / "games.ini")
    monkeypatch.setattr(gamecfg, "LOG_DIR", tmp_path / "data" / "game-logs")
    return tmp_path / "data" / "game-logs"


def page(qapp, graphs: list | None = None, steam: Path | None = None, presentmon: Path | None = None):
    return ingame.InGamePage((graphs if graphs is not None else []).append, steam=lambda: steam,
                             presentmon=lambda: presentmon)


def session(folder: Path, key: str, stamp: str, rows: list[str], summary: dict | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"bc250-game-{key}-{stamp}.csv"
    path.write_text("\n".join([FIELDS, *rows]) + "\n", encoding="utf-8")
    if summary is not None:
        path.with_suffix(".json").write_text(json.dumps(summary), encoding="utf-8")
    return path


def row(**values) -> str:
    return ",".join(str(values.get(name, "")) for name in gamemon.FIELDS)


def test_helpers(tmp_path):
    assert (ingame.fmt_duration(30), ingame.fmt_duration(600), ingame.fmt_duration(3900)) == \
        ("< 1 min", "10 min", "1 h 05 min")
    path = session(tmp_path, "k", "1", [row(elapsed_s=2.0), row(elapsed_s=754.5)])
    assert ingame.session_duration(path) == 754.5
    assert ingame.session_duration(tmp_path / "gone.csv") is None
    stats = ingame.session_stats([{"fps": "50"}, {"fps": "70"}], {})
    assert (stats["fps"], stats["fps_low"]) == (60.0, 50.0)
    ft = {"avg_fps": 61.0, "low1_fps": 40.0, "stutter_pct": 0.5}
    assert ingame.session_stats([{"fps": "50"}], {"frametime": ft})["fps_low"] == 40.0


def rows_of(p) -> list[list[str]]:
    return [[p.table.item(y, x).text() for x in range(p.table.columnCount())] for y in range(p.table.rowCount())]


def test_empty_page(qapp):
    p = page(qapp)
    p.reload()
    assert p.table.rowCount() == 0 and "No games recorded yet." in p.note()
    assert not any(button.isEnabled() for button in (p.record, p.every, p.graph, p.verdict))
    assert p.copy.isEnabled() and p.box_fps.value == "—"


def test_the_sessions_of_every_game(qapp, data):
    gamecfg.save(gamecfg.GameConfig("steam-1", "Zeta Game", interval_s=5, last_runtime_s=600, total_runtime_s=4000))
    gamecfg.save(gamecfg.GameConfig("hades", "Hades"))
    old = session(data, "steam-1", "20261201-100000", [row(elapsed_s=2)])
    newest = session(data, "steam-1", "20261209-100000",
                     [row(elapsed_s=2, gpu_pct=90, gpu_temp_c=70, gpu_power_w=60, vram_used_mib=7800),
                      row(elapsed_s=700, gpu_pct=94, gpu_temp_c=72, gpu_power_w=62, vram_used_mib=7000)],
                     {"budget": {"vram_total_mib": 7904}, "fps_note": "PresentMon recorded fewer than 100 frames.",
                      "events": []})
    os.utime(old, (1_000_000_000, 1_000_000_000))
    graphs: list[Path] = []
    p = page(qapp, graphs, presentmon=Path(r"C:\Tools\PresentMon.exe"))
    p.reload()
    shown = rows_of(p)
    assert [line[0] for line in shown] == ["Zeta Game", "Zeta Game", "Hades"]
    assert shown[0][2:] == ["11 min", "—", "—", "92%"] and shown[2][1] == "None yet"
    assert (p.box_sessions.value, p.box_gpu.value, p.box_temp.value, p.box_power.value, p.box_fps.value) == \
        ("2", "92%", "71 °C", "61 W", "—")
    assert "Played 1 h 06 min in all." in p.box_sessions.toolTip() and p.every.text() == "Every 5 s"
    assert p.note().startswith("The chosen session: ") and "VRAM ran out" in p.note()
    text = p.checks_html()
    assert "VRAM ran out" in text and "No FPS recorded" in text and "Nothing in Windows' event logs" in text
    p.graph.click()
    assert graphs == [newest]
    p.table.selectRow(2)
    assert not p.graph.isEnabled() and p.record.isEnabled() and p.note() == ingame.NO_SESSION


def test_a_session_is_read_once(qapp, data, monkeypatch):
    gamecfg.save(gamecfg.GameConfig("hades", "Hades"))
    path = session(data, "hades", "20261209-100000", [row(elapsed_s=2, gpu_pct=90)])
    p = page(qapp)
    p.reload()
    read, real = [], ingame.session_duration
    monkeypatch.setattr(ingame, "session_duration", lambda path: read.append(path) or real(path))
    p.reload()
    assert read == []
    path.write_text(path.read_text(encoding="utf-8") + row(elapsed_s=90, gpu_pct=50) + "\n", encoding="utf-8")
    os.utime(path, (2_000_000_000, 2_000_000_000))
    p.reload()
    assert read == [path] and p.box_gpu.value == "70%"


def test_without_presentmon_it_says_so(qapp):
    gamecfg.save(gamecfg.GameConfig("hades", "Hades"))
    p = page(qapp)
    p.reload()
    assert p.note() == "PresentMon is not installed, so no FPS is recorded. Win Quickfix installs it."


def test_settings_are_saved(qapp):
    gamecfg.save(gamecfg.GameConfig("steam-1", "Game"))
    p = page(qapp)
    p.reload()
    p.record.click()
    p.set_interval(10)
    cfg = gamecfg.load("steam-1")
    assert (cfg.enabled, cfg.interval_s) == (False, 10.0)
    assert p.record.caption == "This game: off" and p.every.text() == "Every 10 s"


def test_copy_gives_the_launch_line(qapp):
    p, said = page(qapp), []
    p.said.connect(said.append)
    p.copy.click()
    assert QApplication.clipboard().text() == gamemon.launch_line()
    assert said[0].startswith("Copied.") and "Launch options" in said[0]


def test_the_games_that_will_not_start(qapp, tmp_path, monkeypatch):
    old = f'"{tmp_path / "moved" / "Win-Board-Test.exe"}" --gamemon %command%'
    steam = steam_with(tmp_path, {"1": {"297860": old}})
    p = page(qapp, steam=steam)
    p.reload()
    assert p.note().startswith("1 game in Steam will not start") and "will not start" in p.checks_html()
    offered = []
    monkeypatch.setattr(popups.Menu, "popup", lambda self, _place: offered.extend(self.actions()))
    p.copy.click()
    assert len(offered) == 2 and offered[0].text().startswith("The fixed line for ")
    offered[0].trigger()
    assert QApplication.clipboard().text() == gamemon.gamemon_prefix() + " %command%"
    config = steam / "userdata" / "1" / "config" / "localconfig.vdf"
    config.write_text(config.read_text(encoding="utf-8").replace(
        old.replace("\\", "\\\\").replace('"', '\\"'), "%command%"), encoding="utf-8")
    p.reload()
    assert "will not start" not in p.note()
