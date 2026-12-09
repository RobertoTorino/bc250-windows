# SPDX-License-Identifier: GPL-3.0-or-later
"""The Game details page: the launch line for Steam with a Copy pill, each game's settings and its recorded
sessions, with the verdicts of the newest one (gamecheck) and a session's samples as graphs.

The game monitor (gamemon) records a CSV per session and lists the games it has seen in games.ini (gamecfg). The
page opens a session's graphs with the open_graph it is given (the window passes graph.py's). Launch lines already in
Steam whose monitor is gone are listed with the current line in their place (steamlines)."""

from __future__ import annotations

import html
import time
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtGui import QGuiApplication, QShowEvent
from PyQt6.QtWidgets import (
    QCheckBox, QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QSplitter,
    QVBoxLayout, QWidget,
)

from bc250_core.platform import open_path, private
from bc250_core.steam import find_steam
from bc250_core.theme import BLUE, GREEN, GREY, ORANGE, surface_style
from bc250_core.widgets import ActionPill, MetricBox, hint_label, same_width

from . import ROOT, gamecfg, gamecheck, gamemon, steamlines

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


class InGamePage(QWidget):
    """*open_graph*: shows a session's CSV as graphs. *steam*: Steam's folder, or None (core's find_steam)."""

    def __init__(self, open_graph: Callable[[Path], None], parent: QWidget | None = None,
                 steam: Callable[[], Path | None] = find_steam,
                 presentmon: Callable[[], Path | None] = gamemon.find_presentmon) -> None:
        super().__init__(parent)
        self.open_graph = open_graph
        self.steam = steam
        self.presentmon = presentmon
        self._loading = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        head = QHBoxLayout()
        title = QLabel("Game details")
        title.setStyleSheet("font-size:20px; font-weight:700;")
        head.addWidget(title)
        head.addStretch(1)
        self.copy_pill = ActionPill("Copy", "Launch line", "Copy the launch line for Steam.")
        self.copy_pill.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.cmd.text()))
        self.folder_pill = ActionPill("Folder", "Sessions", "Open the folder of the recorded sessions.")
        self.folder_pill.clicked.connect(self._open_folder)
        head.addWidget(self.copy_pill)
        head.addWidget(self.folder_pill)
        layout.addLayout(head)

        layout.addWidget(hint_label("Put this line in a game's Properties in Steam, under Launch options."))
        self.cmd = QLineEdit(gamemon.launch_line())
        self.cmd.setReadOnly(True)
        self.cmd.setToolTip("The game starts unchanged. Each session is recorded while it runs.")
        layout.addWidget(self.cmd)
        if steamlines.from_checkout(ROOT):
            layout.addWidget(hint_label("This line names the checkout. It stops working when the checkout moves."))
        self.fps_note = hint_label("")
        layout.addWidget(self.fps_note)
        # Launch lines in Steam whose monitor cannot start: their game never starts
        self.stale_box = QVBoxLayout()
        self.stale_box.setSpacing(4)
        layout.addLayout(self.stale_box)

        split = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        column = QVBoxLayout(left)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(QLabel("Games"))
        self.games = QListWidget()
        self.games.currentItemChanged.connect(lambda *_: self._show_game())
        column.addWidget(self.games, 1)
        split.addWidget(left)

        right = QWidget()
        body = QVBoxLayout(right)
        body.setContentsMargins(8, 0, 0, 0)
        body.setSpacing(8)
        self.game_title = QLabel()
        self.game_title.setStyleSheet("font-size:20px; font-weight:700;")
        self.game_title.setWordWrap(True)
        body.addWidget(self.game_title)
        self.playtime = hint_label("")
        body.addWidget(self.playtime)
        settings = QHBoxLayout()
        self.enabled = QCheckBox("Record this game")
        self.enabled.toggled.connect(self._save)
        settings.addWidget(self.enabled)
        settings.addSpacing(16)
        settings.addWidget(QLabel("Sample every"))
        self.interval = QDoubleSpinBox()
        self.interval.setRange(gamecfg.MIN_INTERVAL_S, gamecfg.MAX_INTERVAL_S)
        self.interval.setDecimals(0)
        self.interval.setSuffix(" s")
        self.interval.valueChanged.connect(self._save)
        settings.addWidget(self.interval)
        settings.addStretch(1)
        body.addLayout(settings)

        boxes = QHBoxLayout()
        self.box_sessions = MetricBox("Sessions")
        self.box_fps = MetricBox("Average FPS")
        self.box_low = MetricBox("1% low FPS")
        self.box_stutter = MetricBox("Stutter")
        self.box_gpu = MetricBox("GPU load")
        self.box_temp = MetricBox("GPU temperature")
        self.box_power = MetricBox("GPU power")
        self.boxes = [self.box_sessions, self.box_fps, self.box_low, self.box_stutter, self.box_gpu, self.box_temp,
                      self.box_power]
        for box in self.boxes:
            boxes.addWidget(box)
        boxes.addStretch(1)
        same_width(self.boxes)
        body.addLayout(boxes)

        # The verdicts of the newest session (gamecheck)
        self.checks_frame = QFrame()
        self.checks_frame.setStyleSheet(surface_style(None) + "QLabel { background:transparent; border:none; }")
        self.checks_box = QVBoxLayout(self.checks_frame)
        self.checks_box.setContentsMargins(12, 8, 12, 10)
        self.checks_box.setSpacing(3)
        self.checks_frame.installEventFilter(self)
        body.addWidget(self.checks_frame)

        sessions_head = QHBoxLayout()
        sessions_head.addWidget(QLabel("Sessions, newest first"))
        sessions_head.addStretch(1)
        self.graph_pill = ActionPill("Graph", "Session", "Show the chosen session as graphs.")
        self.graph_pill.clicked.connect(self._graph)
        sessions_head.addWidget(self.graph_pill)
        body.addLayout(sessions_head)
        self.sessions = QListWidget()
        self.sessions.itemDoubleClicked.connect(lambda _item: self._graph())
        body.addWidget(self.sessions, 1)
        split.addWidget(right)
        split.setSizes([230, 700])
        layout.addWidget(split, 1)

        self.empty = hint_label("No games recorded yet. Put the line in a game's launch options and play it.")
        layout.addWidget(self.empty)
        self.reload()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt override)
        # The verdicts wrap: the frame asks for the height its lines need at its width, which its layout does not do
        if watched is self.checks_frame and event.type() in (QEvent.Type.Resize, QEvent.Type.LayoutRequest):
            need = self.checks_box.totalHeightForWidth(self.checks_frame.width())
            if need > 0 and need != self.checks_frame.minimumHeight():
                self.checks_frame.setMinimumHeight(need)
        return super().eventFilter(watched, event)

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 (Qt override)
        super().showEvent(event)
        self.reload()

    # --- What the page shows ----------------------------------------------------------------------------------

    def reload(self) -> None:
        """Reads games.ini, the sessions and Steam's launch options again."""
        self._show_fps_note()
        self._show_stale()
        current = self._current_key()
        self.games.blockSignals(True)
        self.games.clear()
        for cfg in sorted(gamecfg.load_all(), key=lambda c: (c.title or c.key).lower()):
            item = QListWidgetItem(cfg.title or cfg.key)
            item.setData(Qt.ItemDataRole.UserRole, cfg.key)
            self.games.addItem(item)
            if cfg.key == current:
                self.games.setCurrentItem(item)
        self.games.blockSignals(False)
        has_games = self.games.count() > 0
        self.empty.setVisible(not has_games)
        if has_games and self.games.currentRow() < 0:
            self.games.setCurrentRow(0)
        self._show_game()

    def _current_key(self) -> str | None:
        item = self.games.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _show_fps_note(self) -> None:
        exe = self.presentmon()
        self.fps_note.setText("FPS comes from PresentMon." if exe else
                              "PresentMon is not installed, so no FPS is recorded. Win Quickfix installs it.")
        self.fps_note.setToolTip(private(exe) if exe else "")

    def _show_game(self) -> None:
        key = self._current_key()
        for widget in (self.enabled, self.interval, self.sessions, self.graph_pill):
            widget.setEnabled(key is not None)
        self.sessions.clear()
        if key is None:
            self.game_title.setText("")
            self.playtime.setText("")
            self._set_boxes(0, {})
            self._set_checks([])
            return
        cfg = gamecfg.load(key)
        self._loading = True
        self.game_title.setText(html.escape(cfg.title or key))
        self.enabled.setChecked(cfg.enabled)
        self.interval.setValue(cfg.interval_s)
        self._loading = False
        files = gamecfg.session_files(key)
        for path in files:
            try:
                stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime(path.stat().st_mtime))
            except OSError:
                stamp = path.stem
            length = session_duration(path)
            item = QListWidgetItem(f"{stamp}, {fmt_duration(length)}" if length else stamp)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setToolTip(private(path))
            self.sessions.addItem(item)
        if self.sessions.count():
            self.sessions.setCurrentRow(0)
        played = [f"Played {fmt_duration(cfg.total_runtime_s)}"] if cfg.total_runtime_s > 0 else []
        if cfg.last_runtime_s > 0:
            played.append(f"the last session {fmt_duration(cfg.last_runtime_s)}")
        self.playtime.setText(", ".join(played) + "." if played else "")
        self.playtime.setVisible(bool(played))
        rows = gamecheck.read_rows(files[0]) if files else []
        summary = gamecheck.load_summary(files[0]) if files else {}
        self._set_boxes(len(files), session_stats(rows, summary))
        self._set_checks(gamecheck.session_checks(rows, summary) if files else [])

    def _set_boxes(self, count: int, stats: dict[str, float]) -> None:
        def num(key: str, form: str) -> str:
            return form.format(stats[key]) if key in stats else "—"
        self.box_sessions.set_value(str(count) if count else "—", "Recorded sessions of this game.")
        self.box_fps.set_value(num("fps", "{:.0f}"), "The newest session's average frame rate, from PresentMon.")
        self.box_low.set_value(num("fps_low", "{:.0f}"), "The average of the slowest 1% of frames.")
        self.box_stutter.set_value(num("stutter_pct", "{:.1f}%"), "Frames that took over twice the median.")
        self.box_gpu.set_value(num("gpu_pct", "{:.0f}%"), "The newest session's average GPU load.")
        self.box_temp.set_value(num("gpu_temp_c", "{:.0f} °C"), "The newest session's average GPU temperature.")
        self.box_power.set_value(num("gpu_power_w", "{:.0f} W"), "The newest session's average GPU power.")

    def _set_checks(self, checks: list[gamecheck.Check]) -> None:
        while (item := self.checks_box.takeAt(0)) is not None:
            if (widget := item.widget()) is not None:
                widget.hide()                       # gone at once: deleteLater waits for the event loop
                widget.deleteLater()
        self.checks_box.addWidget(QLabel("<b>The newest session</b>"))
        if not checks:
            self.checks_box.addWidget(hint_label(NO_SESSION))
            return
        for check in checks:
            color = CHECK_COLORS.get(check.level, GREY)
            label = QLabel(f"<span style='color:{color}; font-weight:700;'>{CHECK_MARKS.get(check.level, '•')}"
                           f"</span> <b>{html.escape(check.title, quote=False)}</b>. "
                           f"{html.escape(check.text, quote=False)}")
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.checks_box.addWidget(label)

    def _clear_stale(self) -> None:
        while (item := self.stale_box.takeAt(0)) is not None:
            if (widget := item.widget()) is not None:
                widget.deleteLater()
            elif (row := item.layout()) is not None:
                while (inner := row.takeAt(0)) is not None:
                    if (widget := inner.widget()) is not None:
                        widget.deleteLater()
                row.deleteLater()

    def _show_stale(self) -> None:
        self._clear_stale()
        stale = steamlines.stale_lines(self.steam(), gamemon.gamemon_prefix())
        if not stale:
            return
        count = f"{len(stale)} game{'s' if len(stale) != 1 else ''}"
        head = QLabel(f"<span style='color:{ORANGE}'>{CHECK_MARKS['error']}</span> <b>{count} in Steam will not "
                      "start.</b> Their launch line names a monitor that is gone. Copy the line below into them.")
        head.setWordWrap(True)
        self.stale_box.addWidget(head)
        for line in stale:
            label = QLabel(f"<b>{html.escape(line.name)}</b>: {html.escape(private(line.reason))}")
            label.setWordWrap(True)
            label.setToolTip(private(f"Now in Steam: {line.line}"))
            self.stale_box.addWidget(label)
            row = QHBoxLayout()
            field = QLineEdit(line.fixed)
            field.setReadOnly(True)
            copy = ActionPill("Copy", "Fixed line", f"Copy the fixed line for {line.name}.")
            copy.clicked.connect(lambda f=field: QGuiApplication.clipboard().setText(f.text()))
            row.addWidget(field, 1)
            row.addWidget(copy)
            self.stale_box.addLayout(row)

    # --- Actions ----------------------------------------------------------------------------------------------

    def _save(self) -> None:
        key = self._current_key()
        if key is None or self._loading:
            return
        cfg = gamecfg.load(key)
        cfg.enabled = self.enabled.isChecked()
        cfg.interval_s = self.interval.value()
        gamecfg.save(cfg)

    def _open_folder(self) -> None:
        gamecfg.LOG_DIR.mkdir(parents=True, exist_ok=True)
        open_path(gamecfg.LOG_DIR)

    def _graph(self) -> None:
        item = self.sessions.currentItem()
        if item is not None:
            self.open_graph(Path(item.data(Qt.ItemDataRole.UserRole)))
