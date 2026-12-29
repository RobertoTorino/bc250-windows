# SPDX-License-Identifier: GPL-3.0-or-later
"""Reading the kinds of log, and the math: the same as BC-250 Board Test's."""

from __future__ import annotations

import pytest
from samples import game, mangohud, presentmon

from game_benchmark import frames

TIMES = [10.0] * 990 + [50.0] * 10


def test_both_kinds_of_log_give_the_same_numbers(tmp_path):
    ours = frames.read(mangohud(tmp_path / "Game_2026-12-16_16-21-30.csv", TIMES))
    theirs = frames.read(presentmon(tmp_path / "bc250-game-1-1.csv", TIMES))
    assert (ours.system, ours.game, ours.kernel) == ("Bazzite", "Game", "7.3.6-ogc4.1.fc45.x86_64")
    assert (theirs.system, theirs.game) == ("Windows", "Game")
    assert frames.stats(ours.times) == frames.stats(theirs.times)
    found = frames.stats(ours.times)
    assert (round(found.low1), round(found.low01), found.stutter) == (20, 20, 1.0)
    assert found.avg == pytest.approx(1000 * 1000 / 10400)


def test_a_games_own_log_is_of_the_system_it_is_read_for(tmp_path):
    path = game(tmp_path / "SOTTR_BC250-1_frametimes_2026-12-17_11.24.31.txt", TIMES)
    found = frames.read(path)
    assert (found.system, found.game, len(found.times)) == ("Bazzite", "SOTTR", 1000)
    assert frames.stats(found.times) == frames.stats(TIMES)
    assert frames.read(path, frames.WINDOWS).system == "Windows"


def test_a_log_without_every_frame_is_refused(tmp_path):
    path = mangohud(tmp_path / "Game_2026-12-16_16-21-30.csv", [8.0] * 20000, every=60)
    with pytest.raises(frames.LogError, match="Only some of the frames"):
        frames.read(path)


def test_other_files_are_refused(tmp_path):
    other = tmp_path / "x.csv"
    other.write_text("elapsed_s,fps\n2,60\n")            # Board Test's own samples
    with pytest.raises(frames.LogError, match="Not a log"):
        frames.read(other)
    with pytest.raises(frames.LogError, match="Fewer than 100"):
        frames.read(presentmon(tmp_path / "short.csv", [10.0] * 50))
    with pytest.raises(frames.LogError, match="Not readable"):
        frames.read(tmp_path / "gone.csv")


def test_older_mangohud_writes_microseconds(tmp_path):
    path = mangohud(tmp_path / "Game_2026-12-16_16-21-30.csv", [10.0] * 200)
    path.write_text(path.read_text().replace(",10.0,", ",10000,"))
    assert frames.stats(frames.read(path).times).avg == pytest.approx(100)


def test_cut():
    times = [100.0] * 100
    assert len(frames.cut(times, 0, 0)) == 100
    assert len(frames.cut(times, 2, 0)) == 80 and len(frames.cut(times, 2, 5)) == 30


def test_difference_is_clear_only_when_the_runs_do_not_overlap():
    assert frames.difference([60, 61, 62], [61, 62, 63]) == (pytest.approx(100 / 61), False)
    assert frames.difference([60, 61, 62], [70, 71, 72])[1] is True
    assert frames.difference([], [70]) is None


def test_difference_is_of_the_averages():
    assert frames.difference([50, 50, 80], [60, 60, 60]) == (0.0, False)       # the middle runs differ by 20%


def test_middle_run():
    assert frames.middle([[10.0], [30.0], [20.0]]) == [20.0] and frames.middle([]) == []
