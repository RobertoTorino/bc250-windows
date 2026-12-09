# SPDX-License-Identifier: GPL-3.0-or-later
"""The counts of the newest results, the health score made from them, and the results card drawn from the window's
boxes."""

from __future__ import annotations

from bc250_core.theme import BLUE, GREEN, GREY, ORANGE, RED
from board_test.runner import ERROR, INFO, SUCCESS, WARNING
from board_test.scores import CPU_SCORE, GPU_SCORE, Stats, card_tiles, results_card, score_color

RESULTS = {"00": SUCCESS, "02": WARNING, "14": SUCCESS, "24": ERROR, "41": INFO}


def test_stats_count_each_result():
    s = Stats.from_results(50, RESULTS, hints=3)
    assert (s.total, s.passed, s.warnings, s.failures, s.info, s.hints) == (50, 2, 1, 1, 1, 3)
    assert s.ran == 5 and s.unrun == 45


def test_health_score_counts_passed_and_info_fully_warnings_half_failures_zero():
    assert Stats.from_results(50, RESULTS, 0).score == 70               # (2 + 1 + 0.5 + 0) / 5
    assert Stats.from_results(50, {"00": SUCCESS, "41": INFO}, 0).score == 100
    assert Stats.from_results(50, {"24": ERROR}, 0).score == 0
    assert Stats(50).score is None                                      # nothing ran yet


def test_score_color_steps():
    assert score_color(None) == GREY
    assert score_color(100) == score_color(90) == GREEN
    assert score_color(89) == score_color(70) == ORANGE
    assert score_color(69) == RED == ORANGE                             # no red: our orange


def test_card_tiles_are_the_windows_boxes():
    tiles = card_tiles(Stats.from_results(50, RESULTS, 3), cpu=112, gpu=None)
    assert [caption for _v, caption, _c in tiles] == ["Passed", "Warnings", "Errors", "Hints", "Not run", "Tests",
                                                       "Health score", "CPU score", "GPU score"]
    values = {caption: (value, colour) for value, caption, colour in tiles}
    assert values["Passed"] == ("3", GREEN)                             # passed and info, as the window's box
    assert values["Warnings"] == ("1", ORANGE) and values["Errors"] == ("1", ORANGE)
    assert values["Hints"] == ("3", BLUE) and values["Not run"] == ("45", GREY)
    assert values["Health score"] == ("70%", ORANGE)
    assert values["CPU score"] == ("112", CPU_SCORE) and values["GPU score"] == ("—", GREY)
    assert GPU_SCORE == BLUE


def test_card_tiles_before_any_run():
    values = {caption: value for value, caption, _c in card_tiles(Stats(50))}
    assert values["Health score"] == "—" and values["Not run"] == "50"


def test_results_card_draws_offscreen(qapp):
    card = results_card(Stats.from_results(50, RESULTS, 3), base=88, extended=104, cpu=100, gpu=None)
    assert not card.isNull()
    assert card.width() > card.height() > 200
