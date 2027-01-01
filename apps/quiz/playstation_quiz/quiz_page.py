# SPDX-License-Identifier: GPL-3.0-or-later
"""The Quiz page: the categories, a round in play and its results, on the Quiz engine (quiz.py). The page owns the
clocks (a tick a second, the delay after an answer) and the music (the Android app's sea_breeze, looped while a game
is on and not muted), and hands every finished round to the score store."""

from __future__ import annotations

import html
import logging
from collections.abc import Sequence
from pathlib import Path

from PyQt6.QtCore import QSettings, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QGridLayout, QStackedWidget, QVBoxLayout, QWidget

from bc250_core import applog
from bc250_core.full.pages import ActionButton
from bc250_core.theme import GREEN, ORANGE

from . import SOUNDS_DIR
from .parts import Answer, Card, Tile, TimeBar, Value, Write
from .quiz import (CATEGORIES, PENALTY, QUICK, QUICK_QUESTIONS, ROUND_GROWTH, START_TIME, Question, Quiz, Result, State,
                   category_name, load_questions, review)
from .scores import ScoreStore, Trophy

MUSIC_FILE = SOUNDS_DIR / "sea_breeze.ogg"
MUSIC_VOLUME = 0.35
MUTED_KEY = "quiz/muted"
COLUMNS = 5                             # of the categories; the quick quiz takes two places
MAX_OPTIONS = 4
LITTLE_TIME = 10                        # seconds: from here on the time is orange
STAR_COLORS = {"bronze": "#cd7f32", "silver": "#c0c0c0", "gold": "#ffd700"}
CHOOSING, PLAYING, RESULTS = range(3)   # the screens


class Music:
    """The background music through Qt Multimedia; silent, without complaint, when the module or the file is not
    there (the tests, a system without an audio output)."""

    def __init__(self, path: Path = MUSIC_FILE):
        self.path = path
        self.player = None
        self.output = None
        self.failed = False

    def _ensure(self) -> bool:
        if self.player is not None:
            return True
        if self.failed or not self.path.is_file():
            return False
        try:
            from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
            self.output = QAudioOutput()
            self.output.setVolume(MUSIC_VOLUME)
            self.player = QMediaPlayer()
            self.player.setAudioOutput(self.output)
            self.player.setSource(QUrl.fromLocalFile(str(self.path)))
            self.player.setLoops(QMediaPlayer.Loops.Infinite)
        except Exception as error:  # noqa: BLE001  (any failure of the multimedia stack: the quiz plays without music)
            applog.result(f"The quiz cannot play its music: {error}", logging.WARNING)
            self.failed = True
            self.player = self.output = None
            return False
        return True

    def play(self) -> None:
        if self._ensure():
            self.player.play()

    def pause(self) -> None:
        if self.player is not None:
            self.player.pause()

    def stop(self) -> None:
        if self.player is not None:
            self.player.stop()

    @property
    def playing(self) -> bool:
        if self.player is None:
            return False
        from PyQt6.QtMultimedia import QMediaPlayer
        return self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState


def _line(text: str, size: int, color: str = "", bold: bool = True) -> str:
    style = f"font-size:{size}px; font-weight:{700 if bold else 400};" + (f" color:{color};" if color else "")
    return f"<div style='{style}'>{html.escape(text)}</div>"


def _row(widgets: Sequence[QWidget]) -> QGridLayout:
    """Equal places. A grid, because the template gives every grid its gaps."""
    row = QGridLayout()
    for x, widget in enumerate(widgets):
        row.addWidget(widget, 0, x)
        row.setColumnStretch(x, 1)
    return row


class QuizPage(QWidget):
    changed = pyqtSignal()                  # another screen, a pause or its end

    def __init__(self, store: ScoreStore, settings: QSettings, questions: list[Question] | None = None,
                 music: Music | None = None) -> None:
        super().__init__()
        self.store, self.settings, self.music = store, settings, music or Music()
        self.quiz = Quiz(questions if questions is not None else load_questions(), on_finished=self._on_finished)
        self.earned: list[Trophy] = []
        self.tick_timer = QTimer(self)
        self.tick_timer.setInterval(1000)
        self.tick_timer.timeout.connect(self._tick)
        self.feedback_timer = QTimer(self)
        self.feedback_timer.setSingleShot(True)
        self.feedback_timer.timeout.connect(self._advance)
        self.screens = QStackedWidget()
        for screen in (self._build_categories(), self._build_playing(), self._build_results()):
            screen.layout().setContentsMargins(0, 0, 0, 0)
            self.screens.addWidget(screen)
        QVBoxLayout(self).addWidget(self.screens)

    # --- Building ---------------------------------------------------------------------------------------------

    def _build_categories(self) -> QWidget:
        screen = QWidget()
        grid = QGridLayout(screen)
        self.quick_button = Tile("Quick quiz", f"{QUICK_QUESTIONS} questions, no score saved")
        self.quick_button.clicked.connect(lambda: self.start(QUICK))
        grid.addWidget(self.quick_button, 0, 0, 1, 2)
        self.category_buttons: dict[str, Tile] = {}
        for place, category in enumerate(CATEGORIES, 2):
            button = Tile(category_name(category), f"{self.quiz.count(category):,} questions")
            button.clicked.connect(lambda _checked=False, category=category: self.start(category))
            grid.addWidget(button, place // COLUMNS, place % COLUMNS)
            self.category_buttons[category] = button
        for x in range(COLUMNS):
            grid.setColumnStretch(x, 1)
        for y in range(grid.rowCount()):
            grid.setRowStretch(y, 1)
        return screen

    def _build_playing(self) -> QWidget:
        screen = QWidget()
        grid = QGridLayout(screen)
        self.score_value, self.round_value, self.question_value, self.time_value = (
            Value(caption) for caption in ("Score", "Round", "Question", "Time"))
        self.pause_button = ActionButton("Pause", "The clock stops")
        self.pause_button.clicked.connect(self.toggle_pause)
        self.skip_button = ActionButton("Skip", f"Costs {PENALTY} seconds",
                                        "Go on to the next question. A skip counts as a wrong answer")
        self.skip_button.clicked.connect(self._skip)
        self.stop_button = ActionButton("Stop", "The round is lost", "Go back to the categories")
        self.stop_button.clicked.connect(self.show_categories)
        grid.addLayout(_row((self.score_value, self.round_value, self.question_value, self.time_value,
                             self.pause_button, self.skip_button, self.stop_button)), 0, 0)
        self.time_bar = TimeBar(START_TIME)
        grid.addWidget(self.time_bar, 1, 0)
        self.question_card = Card()
        grid.addWidget(self.question_card, 2, 0)
        grid.setRowStretch(2, 1)
        answers = QGridLayout()
        self.option_buttons = [Answer() for _ in range(MAX_OPTIONS)]
        for n, button in enumerate(self.option_buttons):
            button.clicked.connect(lambda _checked=False, n=n: self._answer(n))
            QShortcut(QKeySequence(str(n + 1)), screen).activated.connect(lambda n=n: self._answer(n))
            answers.addWidget(button, n // 2, n % 2)
            answers.setColumnStretch(n % 2, 1)
        grid.addLayout(answers, 3, 0)
        return screen

    def _build_results(self) -> QWidget:
        screen = QWidget()
        grid = QGridLayout(screen)
        self.total_value, self.right_value, self.wrong_value, self.left_value = (
            Value(caption) for caption in ("Score", "Right", "Wrong", "Time left"))
        grid.addLayout(_row((self.total_value, self.right_value, self.wrong_value, self.left_value)), 0, 0)
        self.result_card = Card()
        grid.addWidget(self.result_card, 1, 0)
        grid.setRowStretch(1, 1)
        self.again_button = ActionButton("Retry", "This category from the start")
        self.again_button.clicked.connect(self._again)
        self.change_button = ActionButton("Categories", "Choose another one")
        self.change_button.clicked.connect(self.show_categories)
        grid.addLayout(_row((self.again_button, self.change_button)), 2, 0)
        return screen

    # --- The page ---------------------------------------------------------------------------------------------

    def set_scale(self, scale: float) -> None:
        """What the template does not scale itself."""
        for part in (self.question_card, self.result_card, self.time_bar):
            part.set_scale(scale)

    @property
    def screen_(self) -> int:
        return self.screens.currentIndex()

    @property
    def in_game(self) -> bool:
        return self.quiz.state is not State.SELECTING

    def first(self) -> QWidget:
        if self.screen_ == CHOOSING:
            return self.quick_button
        if self.screen_ == RESULTS:
            return self.again_button
        return self.pause_button if self.quiz.paused or self.quiz.feedback is not None else self.option_buttons[0]

    def _show(self, screen: int) -> None:
        self.screens.setCurrentIndex(screen)
        self._focus()
        self.play_music()
        self.changed.emit()

    def _focus(self) -> None:
        if self.isVisible():
            self.first().setFocus()

    def leave(self) -> None:
        """Another page opens: a round waits for the player."""
        if self.quiz.state is State.PLAYING and not self.quiz.paused:
            self.toggle_pause()

    def close_down(self) -> None:
        self._stop_clocks()
        self.music.stop()

    # --- The music --------------------------------------------------------------------------------------------

    @property
    def muted(self) -> bool:
        return self.settings.value(MUTED_KEY, False, type=bool)

    def toggle_mute(self) -> None:
        self.settings.setValue(MUTED_KEY, not self.muted)
        self.settings.sync()
        applog.change(f"Music: {'off' if self.muted else 'on'}")
        self.play_music()

    def play_music(self) -> None:
        """The music plays while the page is open and a game is on, not paused and not muted."""
        if self.isVisible() and self.in_game and not self.quiz.paused and not self.muted:
            self.music.play()
        else:
            self.music.pause()

    # --- The categories ---------------------------------------------------------------------------------------

    def show_categories(self) -> None:
        self._stop_clocks()
        self.quiz.to_selection()
        self._show(CHOOSING)

    def start(self, category: str) -> None:
        applog.action(f"A round: {category}")
        self.quiz.start(category)
        self._enter_round()

    # --- A round ----------------------------------------------------------------------------------------------

    def _enter_round(self) -> None:
        self.earned = []
        if self.quiz.state is State.RESULTS:        # a category with no question at all
            self._show_results()
            return
        self._show_question()
        self.tick_timer.start()
        self._show(PLAYING)

    def _show_question(self, feedback: str = "") -> None:
        """The question with its answers, or the pause. With *feedback* the right answer and the chosen one are framed,
        and none can be chosen."""
        quiz, question = self.quiz, self.quiz.current
        if question is None:
            return
        for n, button in enumerate(self.option_buttons):
            button.setVisible(n < len(question.options) and not quiz.paused)
            if n < len(question.options):
                option = question.options[n]
                right = bool(feedback) and option == question.correct
                chosen = bool(feedback) and quiz.feedback is not None and option == quiz.feedback[0]
                button.show_answer(option, n + 1)
                button.setEnabled(not feedback or right or chosen)
                button.setFocusPolicy(Qt.FocusPolicy.NoFocus if feedback else Qt.FocusPolicy.StrongFocus)
                if right or chosen:
                    button.show_state(f"{n + 1}, {'the right answer' if right else 'your answer'}",
                                      GREEN if right else ORANGE)
        self.question_card.show_text(self._paused_text if quiz.paused else self._question_text(question.text, feedback))
        self.skip_button.setEnabled(not feedback and not quiz.paused)
        self.pause_button.setText("Resume" if quiz.paused else "Pause")
        self.pause_button.caption = "The clock goes on" if quiz.paused else "The clock stops"
        self.pause_button.setAccessibleName(f"{self.pause_button.text()}, {self.pause_button.caption}")
        self.pause_button.update()
        self._show_values()

    @staticmethod
    def _paused_text(px, dim) -> str:
        return _line("Paused", px(44)) + _line("The clock stands still.", px(24), dim, False)

    @staticmethod
    def _question_text(text: str, feedback: str) -> Write:
        def write(px, _dim):
            return _line(text, px(34)) + "".join(_line(line, px(26), bold=False) for line in feedback.splitlines())
        return write

    def _show_values(self) -> None:
        quiz, low = self.quiz, self.quiz.time_left < LITTLE_TIME
        self.score_value.set_value(str(quiz.score))
        self.round_value.set_value(str(quiz.round))
        self.question_value.set_value(f"{min(quiz.answered + 1, quiz.in_round)} of {quiz.in_round}")
        self.time_value.set_value(f"{quiz.time_left} s", color=ORANGE if low else None)
        self.time_bar.show_time(quiz.time_left, low)

    def _tick(self) -> None:
        ended = self.quiz.tick()
        self._show_values()
        if ended:
            self._show_results()

    def _answer(self, index: int) -> None:
        question = self.quiz.current
        if self.screen_ != PLAYING or question is None or index >= len(question.options):
            return
        right = self.quiz.submit(question.options[index])
        if right is None:
            return
        self.pause_button.setFocus()                # before the answers let go of the focus
        self._show_question(self._feedback(question, right))
        self.feedback_timer.start(self.quiz.delay_ms)

    @staticmethod
    def _feedback(question: Question, right: bool) -> str:
        if right:
            return "Right!"
        number = question.options.index(question.correct) + 1
        end = "" if question.correct.endswith((".", "!", "?")) else "."
        return (f'Not right. The right answer is number {number}, "{question.correct}"{end}\n'
                f"{question.explanation}").rstrip()

    def _advance(self) -> None:
        self.quiz.advance()
        self._next()

    def _skip(self) -> None:
        if self.quiz.skip():
            self._next()

    def _next(self) -> None:
        if self.quiz.state is State.PLAYING:
            self._show_question()
            self._focus()
        else:
            self._show_results()

    def toggle_pause(self) -> None:
        quiz, paused = self.quiz, self.quiz.toggle_pause()
        self.pause_button.setFocus()                # before the answers hide
        feedback = ""
        if paused:
            self.feedback_timer.stop()
        elif quiz.feedback is not None:
            feedback = self._feedback(quiz.current, quiz.feedback[1])
            self.feedback_timer.start(quiz.delay_ms)
        self._show_question(feedback)
        self._show(PLAYING)

    def _stop_clocks(self) -> None:
        self.tick_timer.stop()
        self.feedback_timer.stop()

    # --- The results ------------------------------------------------------------------------------------------

    def _on_finished(self, result: Result) -> None:
        applog.result(f"The round is over. Score {result.score}, {result.category}")
        self.earned = self.store.add(result)

    def _show_results(self) -> None:
        self._stop_clocks()
        quiz, result = self.quiz, self.quiz.result
        if result is None:
            return
        self.total_value.set_value(str(result.score))
        self.right_value.set_value(f"{result.correct} of {result.in_round}")
        self.wrong_value.set_value(str(result.wrong))
        self.left_value.set_value(f"{result.time_left} s", color=None if result.time_left else ORANGE)
        self.result_card.show_text(self._result_text(result))
        again = quiz.retry_needed
        self.again_button.setText("Retry" if again else "Next round")
        self.again_button.caption = ("This category from the start" if again else
                                     f"{result.in_round + ROUND_GROWTH} questions, your score and time stay")
        self.again_button.setAccessibleName(f"{self.again_button.text()}, {self.again_button.caption}")
        self.again_button.update()
        self._show(RESULTS)

    def _result_text(self, result: Result) -> Write:
        words, star = review(self.quiz.percentage) if result.saves and result.completed else ("", "")
        words = f"{self.quiz.percentage} % right. {words}".rstrip()
        title = ("Perfect round!" if result.perfect else "Time is up" if not result.completed and not result.time_left
                 else "Round complete")
        name = category_name(result.category)
        if self.earned:
            saved = f"Trophy earned: {', '.join(trophy.kind for trophy in self.earned)}, {name}. Your score is saved."
        else:
            saved = f"{name}. Your score is saved." if result.saves else f"{name}. No score saved."
        color = STAR_COLORS.get("gold" if result.perfect else star, "")

        def write(px, dim):
            return ((_line("★", px(64), color) if color else "") + _line(title, px(44))
                    + _line(words, px(28), bold=False) + _line(saved, px(24), dim, False))
        return write

    def _again(self) -> None:
        if self.quiz.retry_needed:
            self.quiz.restart()
        else:
            self.quiz.next_round()
        self._enter_round()
