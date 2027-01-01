# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, full screen and in the portal's look (owner, 19-12-2026), on core's FullWindow: the big symbols and the
games as squares, eight in a row (owner, 26-12-2026). Only a game that was just started is still watched while another window has the focus."""

from __future__ import annotations

import json
import logging
import math
import time
from collections import Counter
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QFileDialog, QFrame, QGridLayout, QInputDialog, QScrollArea, QWidget

from bc250_core import applog, pauses, pc_games, programs, recorder, window_title
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import before, design, glyphs, popups
from bc250_core.full.view import GameTile, InfoSymbol, SymbolButton
from bc250_core.full.window import EVERY, FullWindow
from bc250_core.platform import app_data, open_path
from bc250_core.widgets import about

from . import APP_ID, APP_NAME, INFO, __version__, games, run, session

WIKI = f"{SUITE_MANUAL_URL}apps/loader/"
ABOUT = ("Starts a game directly, without Steam or GOG Galaxy. The list has the GOG games on this PC, the PS5 games in "
         "Games\\PS5, the PS4 games in Games\\PS4, the PS3 games in Games\\PS3, the PS2 games in Games\\PS2, the PSP "
         "games in Games\\PSP, the PS Vita games installed in Vita3K, the XBOX 360 games in Games\\XBOX360 and the "
         "programs you add.<br>"
         "A PS5 game plays with KytyPS5, which Win KytyPS5 Manager installs. A PS4 game plays with "
         "shadPS4, which Win shadPS4 Manager installs. A PS3 game plays with RPCS3, which Win "
         "RPCS3 Manager installs. A PS2 game plays with PCSX2, which Win PCSX2 Manager installs. A PSP game plays with "
         "PPSSPP, which Win PPSSPP Manager installs. A PS Vita game plays with Vita3K, which Win Vita3K Manager "
         "installs. An XBOX 360 game plays with Xenia, which Win Xenia Manager installs.<br>"
         "GOG's cloud saves are not synced. Start the game in GOG Galaxy when you want to sync them.<br>"
         "A game that needs Steam or the Epic Games Launcher opens it, or does not start.<br>"
         "You can close this window while you play.<br>"
         f"<b>Record a game</b>: {recorder.RECORD_KEYS}<br><b>Screenshot</b>: {recorder.SHOT_KEYS}<br>"
         "A video goes to your Videos folder and a screenshot to your Pictures folder. ffmpeg must be installed."
         f'<br><a href="{WIKI}">The wiki</a> has the details.')
LEGEND = "A / Enter  Play or pause    Y  Stop    PS + Options  Pause in the game    ☰  Settings    B / Esc  Close"
LOST = "What it did not save is lost."
NO_GAMES = ("No games yet. Install a GOG game, or choose Add. You can also put a PS5 game in Games\\PS5, a PS4 game in "
            "Games\\PS4, a PS3 game in Games\\PS3, a PS2 game in Games\\PS2, a PSP game in Games\\PSP or an XBOX 360 "
            "game in Games\\XBOX360 in your user folder. Win Vita3K Manager installs a PS Vita game.")
GAMES_KEY = "games"                     # the added games: a JSON list of titles and programs
ASK_KEY = "ask_before_game"             # whether to ask what to close
PAUSED = ("Everything",)                # the services that can stop for a game, beside the updaters
BACK = "Asks for an administrator. Back after the game"
ANSWERS = {before.PLAY: "Just play", before.CLOSE: "Close and play"}      # to the question before a game, in the log
PAUSE_WAIT = 5                          # s for a service to stop: the window waits for it
SHORT = 60                              # seconds: a game that ended sooner may not have started well


class MainWindow(FullWindow):
    def __init__(self) -> None:
        super().__init__(INFO, WIKI, LEGEND, batteries=True)
        self.games: list[games.Game] = []
        self.boxes: list[GameTile] = []
        self.selected = ""                                          # the chosen game's key
        self.runs: dict[str, list[pc_games.processes.Detail]] = {}
        self.held = ""                                              # the paused game's key
        self.started: tuple[games.Game, float] | None = None        # the game this window started, and when
        self.preparing = False                                      # programs close before a game
        self.pauses = pauses.Pauses(app_data(APP_ID))
        self.columns = self.side = 0
        self.large = ""                                             # the line with what uses memory now
        self._build()
        self.start_looking()
        self.refresh()
        if not self.runs:
            self.pauses.back()                                      # a session that was cut off did not
        self.resize(1280, 800)

    def _build(self) -> None:
        self.play_button = SymbolButton(glyphs.play, "Play: start the chosen game")
        self.pause_button = SymbolButton(glyphs.pause, "Pause: hold the chosen game, or let it go on")
        self.stop_button = SymbolButton(glyphs.stop, "Stop: end the chosen game, without saving")
        self.add_button = SymbolButton(glyphs.add, "Add: a game that is not in the list")
        self.remove_button = SymbolButton(glyphs.remove, "Remove: take an added game off the list, its files stay")
        self.refresh_button = SymbolButton(glyphs.refresh, "Refresh: read the games again")
        self.info_button = InfoSymbol(about(APP_NAME, __version__, ABOUT))
        self.log_button = SymbolButton(glyphs.log, "Log: how the last games ran and ended")
        self.exit_button = SymbolButton(glyphs.leave, "Exit: end the game that runs, without saving, and close")
        row = [self.play_button, self.pause_button, self.stop_button, self.add_button, self.remove_button,
               self.refresh_button, self.info_button, self.log_button, self.exit_button]
        for button, action in ((self.play_button, self.start_game), (self.pause_button, self.pause_game),
                               (self.stop_button, self.stop_game), (self.add_button, self.add_game),
                               (self.remove_button, self.remove_game), (self.refresh_button, self.refresh),
                               (self.log_button, self.open_log), (self.exit_button, self.exit)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        self.page = QWidget()
        self.grid = QGridLayout(self.page)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.page)
        self.build(row, self.scroll)

    # --- The window -------------------------------------------------------------------------------------------

    def first(self) -> QWidget:
        return self.boxes[0] if self.boxes else self.add_button

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        self.place_boxes()

    def rescale(self, px) -> None:
        self.grid.setSpacing(px(design.GAP))
        for box in self.boxes:
            box.set_scale(self.scale)

    def place_boxes(self, again: bool = False) -> None:
        """The games as squares that fill the row. The room of the scroll bar stays free, so they keep their size when it
        comes."""
        if not self.scale:                          # the window has no size yet
            return
        gap = self.grid.spacing()
        room = self.width() - 2 * round(design.MARGIN * self.scale) - self.scroll.verticalScrollBar().sizeHint().width()
        columns = max(design.TILES, math.ceil((room + gap) / (round(design.TILE_MAX * self.scale) + gap)))
        side = (room - (columns - 1) * gap) // columns
        if again or (columns, side) != (self.columns, self.side):
            self.columns, self.side = columns, side
            for number, box in enumerate(self.boxes):
                box.set_side(side)
                self.grid.addWidget(box, number // columns, number % columns)

    def pad_button(self, name: str) -> None:
        super().pad_button(name)
        if name == "y":
            self.stop_button.click()                # does nothing while the symbol is off

    # --- The games --------------------------------------------------------------------------------------------

    def entries(self) -> list[dict]:
        try:
            found = json.loads(self.settings.value(GAMES_KEY, "[]"))
        except (TypeError, ValueError):
            applog.once("The games you added could not be read from the settings.")
            return []
        return [entry for entry in found if isinstance(entry, dict)] if isinstance(found, list) else []

    def keep(self, entries: list[dict]) -> None:
        self.settings.setValue(GAMES_KEY, json.dumps(entries))
        self.settings.sync()

    def game(self) -> games.Game | None:
        """The chosen game."""
        return next((game for game in self.games if game.key == self.selected), None)

    def select(self, key: str) -> None:
        if key != self.selected:
            self.said = ""
        self.selected = key
        for game, box in zip(self.games, self.boxes):
            box.set_selected(game.key == key)
        self.show_buttons()
        self.show_hint()

    def show_hint(self) -> None:
        """The line under the games: the chosen game, its system and its state, then what uses memory now."""
        box = next((box for box in self.boxes if box.selected), None)
        about_game = (box.title, box.source, box.state) if box else ()
        self.hint = "  |  ".join(part for part in (*about_game, self.large) if part)
        self.show_message()

    def refresh(self) -> None:
        """Reads the games again."""
        self.games = games.find(self.entries())
        if self.games:
            counts = Counter(game.source for game in self.games)
            applog.result("Games in the list: " + ", ".join(f"{source} {counts[source]}" for source in sorted(counts)) + ".")
        for box in self.boxes:
            self.grid.removeWidget(box)
            box.hide()
            box.deleteLater()
        self.boxes = []
        for game in self.games:
            box = GameTile(game.title, game.source, QIcon(str(game.icon)) if game.icon else None)
            box.set_scale(self.scale or 1.0)
            box.moved.connect(self.moved)
            box.focused.connect(lambda key=game.key: self.select(key))
            box.play.connect(lambda key=game.key: self.play(key))
            box.right_clicked.connect(lambda key=game.key: self.right_click(key))
            self.boxes.append(box)
        self.place_boxes(again=True)
        self.select(self.selected if self.game() else self.games[0].key if self.games else "")
        self.say("" if self.games else NO_GAMES)
        self.tick()

    # --- What the games do ------------------------------------------------------------------------------------

    def watching(self) -> bool:
        return bool(self.started)

    def look(self) -> None:
        """What runs now."""
        self.runs = pc_games.running(self.games)
        self.held = next((key for key, found in self.runs.items() if pc_games.paused(found)), "")
        for game, box in zip(self.games, self.boxes):
            running = game.key in self.runs
            box.set_state("Paused" if game.key == self.held else "Running" if running else game.problem, running)
        if self.started and self.started[0].key not in self.runs:
            game, seconds = self.started[0], round(time.monotonic() - self.started[1])
            if seconds * 1000 >= EVERY:             # its first process can take a moment
                self.started = None
                self.say(f"{game.title} ended after {seconds} seconds. Choose Log to see why." if seconds < SHORT else "",
                         logging.WARNING)
                self.come_back()
        self.large = programs.text([] if self.runs else programs.programs())
        self.show_hint()
        self.show_buttons()

    def show_buttons(self) -> None:
        game = self.game()
        held = bool(game and game.key == self.held)
        self.play_button.setEnabled(held or bool(
            game and not game.problem and not self.runs and not self.preparing))
        self.pause_button.setEnabled(bool(game and game.key in self.runs))
        self.pause_button.set_lit(held)
        self.stop_button.setEnabled(bool(game and game.key in self.runs))
        self.remove_button.setEnabled(bool(game and game.source == "Added" and game.key not in self.runs))
        self.log_button.setEnabled(run.log_file(game).is_file())

    # --- The symbols ------------------------------------------------------------------------------------------

    def play(self, key: str) -> None:
        """A click on a game, or A: it starts, is held, or goes on."""
        self.select(key)
        game = self.game()
        if key in self.runs:
            self.pause_game()
        elif self.runs:
            self.say("Another game runs. Stop it first.")
        elif game and game.problem:
            self.say(f"{game.title} does not start. {game.problem}.", logging.ERROR)
        else:
            self.start_game()

    def right_click(self, key: str) -> None:
        self.select(key)
        self.stop_game()

    def start_game(self) -> None:
        game = self.game()
        if not self.play_button.isEnabled() or not game:
            return
        if game.key == self.held:
            self.pause_game()
            return
        listed = before.found() if self.asks() else []
        steps = self.pauses.rows(BACK, PAUSED) if self.asks() else []
        if not before.worth_asking(listed) and not steps:
            self.launch(game)
            return
        listed += steps
        dialog = before.CheckDialog(game.title, listed, self.settings, self)
        answer = popups.ask(dialog)
        applog.answered(dialog.windowTitle(), ANSWERS.get(answer, "Cancel"))
        if answer == before.PLAY:
            self.launch(game)
        elif answer == before.CLOSE:
            self.prepare(game, dialog.chosen())

    def asks(self) -> bool:
        return self.settings.value(ASK_KEY, True, type=bool)

    def set_asks(self, on: bool) -> None:
        self.settings.setValue(ASK_KEY, on)
        self.settings.sync()
        applog.change(f"Ask before a game starts: {'on' if on else 'off'}")

    def fill_menu(self, menu: popups.Menu) -> None:
        menu.add(glyphs.ask, "Ask before a game starts", lambda: self.set_asks(not self.asks()), on=self.asks())

    def prepare(self, game: games.Game, chosen: list[programs.Program]) -> None:
        """Closes what was *chosen*, then starts the game."""
        self.preparing = True
        self.show_buttons()
        keys = {program.key for program in chosen if not program.pids}
        before.close_then(self, [program for program in chosen if program.pids], lambda: self.launch(game, keys))

    def launch(self, game: games.Game, keys: set[str] | None = None) -> None:
        applog.action(f"Play: {game.title}")
        stopped = self.pauses.stop(keys or set(), PAUSE_WAIT)
        for line in stopped:
            applog.result(line, logging.WARNING if line.startswith(("Not stopped", "Still running")) else logging.INFO)
        paused = bool(stopped)
        self.preparing = False
        try:
            run.start(game, paused)
        except OSError as error:
            self.pauses.back()
            self.say(f"{game.title} did not start: {error.strerror}.", logging.ERROR)
            self.show_buttons()
            return
        self.started = (game, time.monotonic())
        self.play_button.setEnabled(False)          # until the next look finds it
        self.say(f"{game.title} is starting. This can take a minute.")
        self.step_aside()

    def pause_game(self) -> None:
        """Holds the chosen game, or lets a held one go on, with the window out of its way again."""
        game = self.game()
        if not game or game.key not in self.runs:
            return
        hold = game.key != self.held
        applog.action(f"{'Pause' if hold else 'Go on'}: {game.title}")
        pc_games.pause(self.runs[game.key], hold)
        self.say(f"{game.title} is paused." if hold else "")
        self.look()
        if not hold:
            self.step_aside()

    def stop_game(self) -> None:
        game = self.game()
        if game and game.key in self.runs and popups.confirm(self, f"Stop {game.title}?", LOST, "Stop"):
            self.started = None
            run.stop(pc_games.running([game]).get(game.key, []))       # read again: it was a while
            self.say(f"{game.title} was ended.")
            QTimer.singleShot(EVERY // 2, self.look)

    def exit(self) -> None:
        """Ends what runs, read again at this moment, and closes. Close leaves a game running."""
        runs = pc_games.running(self.games)
        titles = " and ".join(game.title for game in self.games if game.key in runs)
        if titles and not popups.confirm(self, f"Stop {titles} and close?", LOST, "Stop"):
            return
        for found in pc_games.running(self.games).values():
            run.stop(found)
        self.close()

    def add_game(self) -> None:
        program, _filter = QFileDialog.getOpenFileName(self, window_title("Add a game"), str(Path.home()),
                                                       "Programs (*.exe)")
        if not program:
            return
        program = str(Path(program))                    # Qt writes / where Windows has a backslash
        entries = self.entries()
        if any(entry.get("program") == program for entry in entries):
            self.say("This game is in the list already.")
            return
        dialog = QInputDialog(self)
        dialog.setWindowTitle("Add a game")
        dialog.setLabelText("The game's name")
        dialog.setTextValue(Path(program).stem)
        chosen, title = popups.ask(dialog), dialog.textValue().strip()
        if not chosen or not title:
            return
        self.keep([*entries, {"title": title, "program": program}])
        applog.action(f"Add: {title} ({program})")
        self.refresh()
        self.select(f"added:{program}")

    def remove_game(self) -> None:
        game = self.game()
        if game and self.remove_button.isEnabled():
            self.keep([entry for entry in self.entries() if entry.get("program") != str(game.program)])
            applog.action(f"Remove from the list: {game.title}")
            self.refresh()

    def open_log(self) -> None:
        if not open_path(run.log_file(self.game())):
            self.say("Windows did not open the log.", logging.ERROR)
