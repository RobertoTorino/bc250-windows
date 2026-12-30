# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: its two pages, the categories, a round with its pause and its results, what Escape does, the scores, the
music and Steam in the menu, and that every question and answer has the room it needs."""

from __future__ import annotations

import random
import time

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFontMetrics
from PyQt6.QtTest import QTest

from bc250_core import gaming, steam
from bc250_core.full import popups
from bc250_core.full.view import InfoSymbol
from bc250_core.theme import GREEN, ORANGE
from playstation_quiz import APP_ID, INFO, LOGO_PATH, ROOT, __main__, __version__
from playstation_quiz.main_window import (CLOCK, HINT_CHOOSING, HINT_EMPTY, HINT_RESULTS, HINT_SCORES, QUIZ, SCORES,
                                          STEAM_CLOSES, MainWindow)
from playstation_quiz.quiz import ALL, CATEGORIES, QUICK, Question, Result, State, load_questions
from playstation_quiz.quiz_page import CHOOSING, PLAYING, RESULTS
from playstation_quiz.scores import ScoreStore


@pytest.fixture
def window(qapp, tmp_path, questions):
    (tmp_path / "Steam" / "userdata" / "1000" / "config").mkdir(parents=True)
    launcher = tmp_path / "app" / "Win-PlayStation-Quiz.exe"
    launcher.parent.mkdir()
    launcher.write_bytes(b"MZ")
    win = MainWindow(ScoreStore(tmp_path / "scores.json"), steam_dir=tmp_path / "Steam", launcher=launcher,
                     confirm=lambda *_: pytest.fail("a question"))
    win.quiz.music.failed = True                        # no sound in a test
    win.quiz.quiz.questions, win.quiz.quiz.rng = questions, random.Random(7)
    win.resize(1920, 1080)
    win.show()
    win.timer.stop()
    win.first().setFocus()
    qapp.processEvents()
    yield win
    win.close()


def answer(page, right=True):
    question = page.quiz.current
    page.option_buttons[next(n for n, o in enumerate(question.options) if (o == question.correct) is right)].click()


def go_on(page):
    page.feedback_timer.stop()
    page._advance()


def finish(page):
    while page.quiz.state is State.PLAYING:
        answer(page)
        go_on(page)


def test_the_pages_and_the_info_symbol(window):
    assert [page.name for page in window.pages] == ["Quiz", "Scores"] and window.page == QUIZ
    for page in window.pages:
        text = next(symbol for symbol in page.symbols if isinstance(symbol, InfoSymbol)).text_
        assert "apps/quiz/" in text and __version__ in text
    assert window.hint == HINT_CHOOSING and window.focusWidget() is window.quiz.quick_button


def test_the_categories(window):
    buttons = window.quiz.category_buttons
    assert tuple(buttons) == CATEGORIES
    assert buttons["ALL"].text() == "All" and buttons["ALL"].caption == "1,436 questions"
    assert buttons["TRUE/FALSE"].text() == "True or false" and buttons["PSVITA"].text() == "PS Vita"
    buttons["PS1"].click()
    assert window.quiz.quiz.category == "PS1" and window.quiz.screen_ == PLAYING


def test_a_round(window):
    page = window.quiz
    page.category_buttons["PS1"].click()                # four questions of the test's set
    question = page.quiz.current
    assert page.tick_timer.isActive() and window.focusWidget() is page.option_buttons[0] and window.hint == CLOCK
    assert question.text in page.question_card.text() and page.question_value.value == "1 of 10"
    shown = [button for button in page.option_buttons if button.isVisible()]
    assert [button.text() for button in shown] == list(question.options)
    assert [button.caption for button in shown] == [str(n + 1) for n in range(len(shown))]
    answer(page, right=False)                           # the right one is framed green, the chosen one orange
    colors = {button.text(): button.color for button in shown}
    assert colors[question.correct] == GREEN and sorted(filter(None, colors.values())) == sorted((GREEN, ORANGE))
    assert "Not right. The right answer is" in page.question_card.text() and window.focusWidget() is page.pause_button
    assert not page.skip_button.isEnabled() and page.feedback_timer.isActive() and page.quiz.wrong == 1
    shown[0].click()                                    # one answer to a question
    assert page.quiz.wrong == 1 and page.quiz.correct == 0
    go_on(page)
    assert page.question_value.value == "2 of 10" and window.focusWidget() is page.option_buttons[0]
    assert not any(button.color for button in page.option_buttons)
    page.skip_button.click()
    assert page.quiz.answered == 2
    finish(page)
    assert page.screen_ == RESULTS and not page.tick_timer.isActive() and window.hint == HINT_RESULTS
    assert page.right_value.value == "2 of 10" and page.wrong_value.value == "2"
    assert "20 % right." in page.result_card.text()
    assert "Round complete" in page.result_card.text() and "PS1. Your score is saved." in page.result_card.text()
    assert "★" not in page.result_card.text() and len(window.scores.store.scores) == 1
    assert window.focusWidget() is page.again_button and page.again_button.text() == "Retry"
    page.again_button.click()
    assert page.screen_ == PLAYING and page.quiz.round == 1 and page.quiz.score == 0
    page.stop_button.click()
    assert page.screen_ == CHOOSING and page.quiz.state is State.SELECTING


def test_the_number_keys_answer(window):
    page = window.quiz
    page.start(ALL)
    QTest.keyClick(page.option_buttons[0], Qt.Key.Key_2)
    assert page.quiz.feedback is not None and page.quiz.feedback[0] == page.quiz.current.options[1]


def test_true_or_false_has_two_answers_and_an_explanation(window, qapp):
    page = window.quiz
    page.quiz.questions = [question for question in page.quiz.questions if question.id == "tf1"]
    page.start("TRUE/FALSE")
    qapp.processEvents()
    place = page.question_card.geometry()
    assert [button.isVisible() for button in page.option_buttons] == [True, True, False, False]
    answer(page, right=False)
    assert "not Blu-ray discs." in page.question_card.text()
    qapp.processEvents()
    assert page.question_card.geometry() == place


def test_a_perfect_round_and_the_next(window):
    page = window.quiz
    page.start(ALL)
    finish(page)
    text = page.result_card.text()
    assert "100 % right." in text
    assert "Perfect round!" in text and "★" in text and "Trophy earned: Perfect, All." in text
    assert page.again_button.text() == "Next round" and page.again_button.caption.startswith("15 questions")
    page.again_button.click()
    assert page.quiz.round == 2 and page.round_value.value == "2" and page.score_value.value == "100"


def test_a_quick_quiz_saves_nothing(window):
    page = window.quiz
    page.quick_button.click()
    assert page.quiz.category == QUICK and page.question_value.value == "1 of 6"
    finish(page)
    assert "Quick quiz. No score saved." in page.result_card.text() and window.scores.empty


def test_the_time(window):
    page = window.quiz
    page.start(ALL)
    page.quiz.time_left = 11
    page._tick()
    assert page.time_value.value == "10 s" and page.time_value.color is None and not page.time_bar.low
    page._tick()
    assert page.time_value.color == ORANGE and page.time_bar.low and page.time_bar.value() == 9
    page.quiz.time_left = 1
    page._tick()
    assert page.screen_ == RESULTS and "Time is up" in page.result_card.text()


def test_a_pause(window):
    page = window.quiz
    page.start(ALL)
    page.pause_button.click()
    assert page.quiz.paused and page.pause_button.text() == "Resume" and "Paused" in page.question_card.text()
    assert not any(button.isVisible() for button in page.option_buttons) and not page.skip_button.isEnabled()
    before = page.quiz.time_left
    page._tick()
    assert page.quiz.time_left == before
    page.pause_button.click()
    assert not page.quiz.paused and window.focusWidget() is page.option_buttons[0]
    answer(page, right=False)                           # a pause while the answer is shown
    page.pause_button.click()
    assert not page.feedback_timer.isActive()
    page.pause_button.click()
    assert page.feedback_timer.isActive() and "Not right." in page.question_card.text()


def test_escape_goes_one_step_back(window):
    page = window.quiz
    page.start(ALL)
    assert "Categories" in window.keys.text()
    QTest.keyClick(window.focusWidget(), Qt.Key.Key_Escape)
    assert page.screen_ == CHOOSING and window.isVisible() and "Close" in window.keys.text()
    assert window.focusWidget() is page.quick_button


def test_the_scores_pause_a_round(window):
    page = window.quiz
    page.start(ALL)
    question = page.quiz.current
    window.step_page(1)
    assert window.page == SCORES and page.quiz.paused and window.focusWidget() is window.scores.scores_table
    assert "Quiz" in window.keys.text()
    QTest.keyClick(window.focusWidget(), Qt.Key.Key_Escape)
    assert window.page == QUIZ and page.quiz.current is question and window.focusWidget() is page.pause_button
    page.pause_button.click()
    assert not page.quiz.paused


def test_the_scores(window):
    window.open_page(SCORES)
    assert window.hint == HINT_EMPTY and not window.clear_symbol.isEnabled()
    window.scores.store.add(Result("PSVITA", 120, 2, 15, 15, 15, 0, 30, True), "2026-10-15T09:00:00")
    window.open_page(SCORES)
    table, trophies = window.scores.scores_table, window.scores.trophies_table
    assert [table.item(0, x).text() for x in range(4)] == ["120", "PS Vita", "2", "15-10-2026 09:00"]
    assert [trophies.item(0, x).text() for x in range(3)] == ["★ Perfect", "PS Vita", "15-10-2026 09:00"]
    assert window.hint == HINT_SCORES and window.scores.best_value.value == "120"
    window.confirm = lambda *_: False
    window.clear_symbol.click()
    assert table.rowCount() == 1
    window.confirm = lambda *_: True
    window.clear_symbol.click()
    assert table.rowCount() == 0 and window.scores.empty and not window.clear_symbol.isEnabled()
    assert window.message.text() == "The scores and trophies are removed."


class FakeMusic:
    def __init__(self):
        self.on = False

    def play(self):
        self.on = True

    def pause(self):
        self.on = False

    stop = pause


def test_the_music(window):
    page = window.quiz
    page.music = music = FakeMusic()
    page.start(ALL)
    assert music.on
    page.toggle_pause()
    assert not music.on
    page.toggle_pause()
    window.open_page(SCORES)
    assert not music.on
    window.open_page(QUIZ)
    assert not music.on                                 # the round is still paused
    page.toggle_pause()
    assert music.on
    page.toggle_mute()
    assert page.muted and not music.on and window.settings.value("quiz/muted", type=bool)
    page.toggle_mute()
    page.show_categories()
    assert not music.on


def entries(window):
    menu = popups.Menu(window)
    window.fill_menu(menu)
    return [action.text() for action in menu.actions()]


def wait(qapp, worker):
    end = time.monotonic() + 10
    while worker.running and time.monotonic() < end:
        qapp.processEvents()
        time.sleep(0.005)
    assert not worker.running


def test_adding_to_steam_and_removing(window, qapp, monkeypatch):
    monkeypatch.setattr(steam, "with_steam_closed", lambda change: bool(change()) and False)
    monkeypatch.setattr("playstation_quiz.steam_shortcut.add.__defaults__",
                        (None, None, lambda change: bool(change()) and False, False))
    monkeypatch.setattr("playstation_quiz.steam_shortcut.remove.__defaults__",
                        (None, None, lambda change: bool(change()) or True))
    window.confirm = lambda *_: True
    assert entries(window) == ["Music", "Add to Steam"]
    window.add_to_steam()
    wait(qapp, window.steam_worker)
    assert window.message.text() == "Win PlayStation Quiz was added to Steam."
    assert entries(window) == ["Music", "Remove from Steam"]
    window.remove_from_steam()
    wait(qapp, window.steam_worker)
    assert window.message.text() == "Win PlayStation Quiz was removed from Steam. Steam was started again."
    assert entries(window) == ["Music", "Add to Steam"]


def test_the_question_says_that_a_running_steam_closes(window, monkeypatch):
    monkeypatch.setattr(steam, "steam_running", lambda: True)
    asked = []
    window.confirm = lambda *words: asked.append(words[2]) and False
    window.add_to_steam()
    assert not window.steam_worker.running and STEAM_CLOSES in asked[0]


@pytest.mark.parametrize("size", ((1920, 1080), (1280, 720), (1024, 768)))
def test_every_question_and_answer_has_its_room(window, qapp, size):
    window.resize(*size)
    page = window.quiz
    page.start(ALL)
    qapp.processEvents()
    card = page.question_card
    widest = {button: 0.0 for button in page.option_buttons}
    for question in load_questions():
        options = question.options
        page.quiz.current = Question(question.id, question.text, question.type, question.category, options,
                                     question.correct, question.points, question.explanation)
        page._show_question(page._feedback(page.quiz.current, False))
        assert card.heightForWidth(card.width()) <= card.height(), (size, question.text)
        for button in page.option_buttons[:len(options)]:
            widest[button] = max(widest[button], button.full / button.scale)
    assert max(widest.values()) < 1.6, size             # the smallest letters are still to be read
    for button in (page.pause_button, page.skip_button, page.stop_button):
        font = button.font()
        font.setPixelSize(round(20 * button.scale))
        room = button.width() - 2 * round(12 * button.scale)
        assert QFontMetrics(font).horizontalAdvance(button.caption) <= room, size


def test_the_app_starts_with_the_suites_amber(monkeypatch):
    seen = {}

    def create(info, args, theme=None):
        seen["theme"] = theme
        raise SystemExit

    monkeypatch.setattr(__main__, "create_app", create)
    monkeypatch.setattr("sys.argv", ["quiz"])
    with pytest.raises(SystemExit):
        __main__.main()
    assert seen["theme"] is gaming.THEME


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()
