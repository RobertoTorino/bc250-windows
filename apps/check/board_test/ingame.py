# SPDX-License-Identifier: GPL-3.0-or-later
"""The Games page: the recorded sessions of every game with the chosen one's numbers, its graphs and its verdicts
(gamecheck), each game's settings, and the launch line for Steam.

The game monitor (gamemon) records a CSV per session and lists the games it has seen in games.ini (gamecfg). The page
opens a session's graphs with the open_graph it is given (the window passes graph.py's). Launch lines already in Steam
whose monitor is gone are named with the current line in their place (steamlines)."""

from __future__ import annotations

import html
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QTableWidgetItem, QVBoxLayout, QWidget

from bc250_core import applog
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, Table, ValueBox, rows
from bc250_core.platform import open_path, private
from bc250_core.steam import find_steam
from bc250_core.theme import BLUE, GREEN, GREY, ORANGE

from . import ROOT, dialogs, gamecfg, gamecheck, gamemon, steamlines

COLUMNS = ("Game", "Session", "Length", "Average FPS", "1% low FPS", "GPU load")
INTERVALS = (1, 2, 5, 10, 30, 60)
# A verdict's color and mark
CHECK_COLORS = {"ok": GREEN, "info": BLUE, "warn": ORANGE, "error": ORANGE}
CHECK_MARKS = {"ok": "✔", "info": "•", "warn": "!", "error": "✖"}
NO_SESSION = "No session recorded for this game yet."


def fmt_duration(seconds: float) -> str:
    s = int(seconds)
    if s < 60:
        return "< 1 min"
    h, m = divmod(s // 60, 60)
    return f"{h} h {m:02d} min" if h else f"{m} min"


def session_duration(path: Path) -> float | None:
    """A session's length: the last elapsed_s in its CSV, read from its end."""
    try:
        with path.open("rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 4096))
            lines = fh.read().decode("utf-8", "replace").strip().splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        try:
            return float(line.split(",", 1)[0])
        except ValueError:
            continue
    return None


def session_stats(rows: list[dict[str, str]], summary: dict) -> dict[str, float]:
    """The numbers of the boxes: FPS, its 1% low and stutter, GPU load, temperature and power. The 1% low and the
    stutter come from PresentMon's frames when the session has them; without them the 1% low is the worst 1% of the
    sampled rates, which hides single hitches."""
    found: dict[str, float] = {}
    for name in ("fps", "gpu_pct", "gpu_temp_c", "gpu_power_w"):
        if values := gamecheck.column(rows, name):
            found[name] = sum(values) / len(values)
    ft = summary.get("frametime")
    if isinstance(ft, dict) and ft.get("avg_fps") and ft.get("low1_fps"):
        found["fps"] = ft["avg_fps"]
        found["fps_low"] = ft["low1_fps"]
        found["stutter_pct"] = ft["stutter_pct"]
    elif values := gamecheck.column(rows, "fps"):
        worst = sorted(values)[:max(1, len(values) // 100)]
        found["fps_low"] = sum(worst) / len(worst)
    return found


@dataclass(frozen=True)
class Session:
    """A row of the table: a recorded session, or a game without one."""

    key: str
    title: str
    path: Path | None = None
    started: float = 0.0
    length: float | None = None
    stats: dict[str, float] | None = None


class InGamePage(QWidget):
    """*open_graph*: shows a session's CSV as graphs. *steam*: Steam's folder, or None (core's find_steam)."""

    said = pyqtSignal(str)                  # a line for the window
    noted = pyqtSignal()                    # note() says something else

    def __init__(self, open_graph: Callable[[Path], None], parent: QWidget | None = None,
                 steam: Callable[[], Path | None] = find_steam,
                 presentmon: Callable[[], Path | None] = gamemon.find_presentmon) -> None:
        super().__init__(parent)
        self.open_graph, self.steam, self.presentmon = open_graph, steam, presentmon
        self.sessions: list[Session] = []
        self.stale: list = []
        self.checks: list[gamecheck.Check] = []
        self._read: dict[Path, tuple[int, float | None, dict[str, float]]] = {}      # by the file's time in ns
        self.box_sessions, self.box_fps, self.box_low, self.box_stutter, self.box_gpu, self.box_temp, self.box_power = (
            ValueBox(name) for name in ("Sessions", "Average FPS", "1% low FPS", "Stutter", "GPU load",
                                        "GPU temperature", "GPU power"))
        self.record = ActionButton("Record", "This game: on", "Whether the sessions of the chosen game are recorded.")
        self.every = ActionButton("Every 2 s", "Sample", "The time between two samples of the chosen game.")
        self.graph = ActionButton("Graph", "The chosen session", "Show the chosen session as graphs.")
        self.verdict = ActionButton("Checks", "The chosen session", "What the chosen session says about the board.")
        self.copy = ActionButton("Copy", "Steam launch line", "Copy the launch line for Steam.")
        self.folder = ActionButton("Folder", "Sessions", "Open the folder of the recorded sessions.")
        for button, action in ((self.record, self.turn_record), (self.every, self.choose_interval),
                               (self.graph, self._graph), (self.verdict, self.show_checks), (self.copy, self.copy_line),
                               (self.folder, self._open_folder)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        self.table = Table(COLUMNS, wide=0)
        self.table.itemSelectionChanged.connect(self._show_chosen)
        self.table.activated.connect(lambda _index: self._graph())
        layout = QVBoxLayout(self)
        layout.addWidget(rows([self.box_sessions, self.box_fps, self.box_low, self.box_stutter, self.box_gpu,
                               self.box_temp, self.box_power]))
        layout.addWidget(rows([self.record, self.every, self.graph, self.verdict, self.copy, self.folder]))
        layout.addWidget(self.table, 1)
        self._show_chosen()

    # --- What the page shows ----------------------------------------------------------------------------------

    def reload(self) -> None:
        """Reads games.ini, the sessions and Steam's launch options again. The window calls it when the page opens."""
        self.stale = steamlines.stale_lines(self.steam(), gamemon.gamemon_prefix())
        before = self.chosen()
        self.sessions = []
        for cfg in gamecfg.load_all():
            title = cfg.title or cfg.key
            found = [self._session(cfg.key, title, path) for path in gamecfg.session_files(cfg.key)]
            self.sessions += found or [Session(cfg.key, title)]
        self.sessions.sort(key=lambda session: (-session.started, session.title.lower()))
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.sessions))
        for y, session in enumerate(self.sessions):
            stats = session.stats or {}
            cells = [session.title,
                     time.strftime("%Y-%m-%d %H:%M", time.localtime(session.started)) if session.path else "None yet",
                     fmt_duration(session.length) if session.length else "—",
                     _number(stats, "fps", "{:.0f}"), _number(stats, "fps_low", "{:.0f}"), _number(stats, "gpu_pct", "{:.0f}%")]
            for x, text in enumerate(cells):
                self.table.setItem(y, x, QTableWidgetItem(text))
        same = [y for y, session in enumerate(self.sessions)
                if before is not None and (session.key, session.path) == (before.key, before.path)]
        if self.sessions:
            self.table.selectRow(same[0] if same else 0)
        self.table.blockSignals(False)
        self._show_chosen()

    def _session(self, key: str, title: str, path: Path) -> Session:
        """A session's numbers, read from its files once."""
        try:
            changed = path.stat().st_mtime_ns
        except OSError:
            return Session(key, title, path)
        known = self._read.get(path)
        if known is None or known[0] != changed:
            known = (changed, session_duration(path),
                     session_stats(gamecheck.read_rows(path), gamecheck.load_summary(path)))
            self._read[path] = known
        return Session(key, title, path, changed / 1e9, known[1], known[2])

    def chosen(self) -> Session | None:
        found = self.table.selectionModel().selectedRows()
        return self.sessions[found[0].row()] if found and found[0].row() < len(self.sessions) else None

    def _show_chosen(self) -> None:
        session = self.chosen()
        path = session.path if session else None
        for button in (self.record, self.every):
            button.setEnabled(session is not None)
        self.graph.setEnabled(path is not None)
        self.checks = gamecheck.session_checks(gamecheck.read_rows(path), gamecheck.load_summary(path)) if path else []
        self.verdict.setEnabled(bool(self.checks or self.stale))
        count = sum(1 for other in self.sessions if session and other.key == session.key and other.path)
        cfg = gamecfg.load(session.key) if session else gamecfg.GameConfig("")
        played = f"\nPlayed {fmt_duration(cfg.total_runtime_s)} in all." if cfg.total_runtime_s > 0 else ""
        self.box_sessions.set_value(str(count) if count else "—", f"Recorded sessions of this game.{played}")
        stats = (session.stats if session else None) or {}
        for box, key, form, tip in (
                (self.box_fps, "fps", "{:.0f}", "The session's average frame rate, from PresentMon."),
                (self.box_low, "fps_low", "{:.0f}", "The average of the slowest 1% of frames."),
                (self.box_stutter, "stutter_pct", "{:.1f}%", "Frames that took over twice the median."),
                (self.box_gpu, "gpu_pct", "{:.0f}%", "The session's average GPU load."),
                (self.box_temp, "gpu_temp_c", "{:.0f} °C", "The session's average GPU temperature."),
                (self.box_power, "gpu_power_w", "{:.0f} W", "The session's average GPU power.")):
            box.set_value(_number(stats, key, form), tip)
        self._show_settings(cfg)
        self.noted.emit()

    def _show_settings(self, cfg: gamecfg.GameConfig) -> None:
        self.record.caption = f"This game: {'on' if cfg.enabled else 'off'}"
        self.record.update()
        self.every.setText(f"Every {cfg.interval_s:.0f} s")

    def note(self) -> str:
        """The page's hint: what needs doing first, else what the chosen session says."""
        if self.stale:
            games = f"{len(self.stale)} game{'s' if len(self.stale) != 1 else ''}"
            return f"{games} in Steam will not start: the monitor in the launch line is gone. Copy has the fixed line."
        if not self.sessions:
            return "No games recorded yet. Copy the line into a game's launch options in Steam and play it."
        if self.presentmon() is None:
            return "PresentMon is not installed, so no FPS is recorded. Win Quickfix installs it."
        if not self.checks:
            return NO_SESSION
        found = [check.title for check in self.checks if check.level in ("warn", "error")]
        return f"The chosen session: {', '.join(found)}." if found else "The chosen session: no problems found."

    def checks_html(self) -> str:
        """The launch lines that will not start, and every verdict of the chosen session."""
        parts = [f"<p><span style='color:{ORANGE}; font-weight:700;'>{CHECK_MARKS['error']}</span> "
                 f"<b>{html.escape(line.name)}</b> will not start. {html.escape(private(line.reason))}</p>"
                 for line in self.stale]
        for check in self.checks:
            parts.append(f"<p><span style='color:{CHECK_COLORS.get(check.level, GREY)}; font-weight:700;'>"
                         f"{CHECK_MARKS.get(check.level, '•')}</span> <b>{html.escape(check.title, quote=False)}</b>. "
                         f"{html.escape(check.text, quote=False)}</p>")
        return "".join(parts)

    # --- Actions ----------------------------------------------------------------------------------------------

    def turn_record(self) -> None:
        self._save(lambda cfg: setattr(cfg, "enabled", not cfg.enabled))

    def set_interval(self, seconds: int) -> None:
        self._save(lambda cfg: setattr(cfg, "interval_s", float(seconds)))

    def _save(self, change: Callable[[gamecfg.GameConfig], None]) -> None:
        session = self.chosen()
        if session is not None:
            cfg = gamecfg.load(session.key)
            change(cfg)
            gamecfg.save(cfg)
            applog.change(f"Record {cfg.title}: {'on' if cfg.enabled else 'off'}, every {cfg.interval_s:g} s")
            self._show_settings(cfg)

    def choose_interval(self) -> None:
        session = self.chosen()
        if session is None:
            return
        now, menu = round(gamecfg.load(session.key).interval_s), popups.Menu(self.window())
        for seconds in sorted({*INTERVALS, now}):
            menu.add(glyphs.edit, f"Every {seconds} s", lambda seconds=seconds: self.set_interval(seconds), on=seconds == now)
        menu.open_under(self.every)

    def show_checks(self) -> None:
        dialogs.show(dialogs.TextDialog("Checks", self.checks_html(), self.window()))

    def copy_line(self) -> None:
        """The launch line, or first which one when a game in Steam needs a fixed line."""
        if not self.stale:
            self.copy_text(gamemon.launch_line())
            return
        menu = popups.Menu(self.window())
        for line in self.stale:
            menu.add(glyphs.edit, f"The fixed line for {line.name}", lambda line=line: self.copy_text(line.fixed))
        menu.add(glyphs.add, "The line for another game", lambda: self.copy_text(gamemon.launch_line()))
        menu.open_under(self.copy)

    def copy_text(self, line: str) -> None:
        QGuiApplication.clipboard().setText(line)
        moving = " It names the checkout, so it stops working when the checkout moves." if steamlines.from_checkout(ROOT) else ""
        self.said.emit(f"Copied. Paste it in the game's Properties in Steam, under Launch options.{moving}")

    def _open_folder(self) -> None:
        gamecfg.LOG_DIR.mkdir(parents=True, exist_ok=True)
        if not open_path(gamecfg.LOG_DIR):
            self.said.emit("Windows could not open the folder.")

    def _graph(self) -> None:
        session = self.chosen()
        if session is not None and session.path is not None:
            self.open_graph(session.path)


def _number(stats: dict[str, float], key: str, form: str) -> str:
    return form.format(stats[key]) if key in stats else "—"
