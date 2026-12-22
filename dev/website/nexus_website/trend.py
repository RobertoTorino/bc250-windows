# SPDX-License-Identifier: GPL-3.0-or-later
"""The trend page (trend.html): how each benchmark game runs on newer drivers, or on a newer kernel and Mesa, against
the first version measured, the baseline at 100% (owner, 22-12-2026).

Its data is results/trend.json in the app folder:
  * title: the page's name in the menu, such as "Driver trend"
  * system: Bazzite or Windows, for the report's color of that system
  * board, settings: the words under the title, such as "Windows on BC-250" and "1080p High"
  * versions: oldest first, the first is the baseline. Each has a name, a date and its games, each game with fps (the
    average of the counted runs) and low (their 1% low)

A game's point is its fps as a percentage of its baseline. The thick line is the average of all games, only for the
versions measured in every game. The page keeps the baseline and the newest MAX_SHOWN versions after it: older ones
stay in the benchmark apps, never on the website (owner, 22-12-2026)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

MAX_SHOWN = 10                                      # versions after the baseline (owner, 22-12-2026)
SYSTEM_COLORS = {"Bazzite": "#ff5a00", "Windows": "#1e9bff"}    # the report's colors
# The games' colors in order. Checked with the dataviz validator next to both systems' colors on the dark page.
GAME_COLORS = ("#2bb88c", "#b8891a", "#a77bdb")


@dataclass
class Trend:
    title: str
    system: str
    board: str
    settings: str
    versions: list[dict] = field(default_factory=list)

    @property
    def color(self) -> str:
        return SYSTEM_COLORS.get(self.system, "#1e9bff")

    @property
    def games(self) -> list[str]:
        """The games of the baseline, in its order: a game without a baseline has no 100%."""
        return list(self.versions[0]["games"]) if self.versions else []

    def shown(self) -> list[dict]:
        """The baseline and the newest MAX_SHOWN versions after it."""
        return self.versions[:1] + self.versions[1:][-MAX_SHOWN:]

    def percent(self, version: dict, game: str) -> float | None:
        """*game*'s fps in *version* as a percentage of its baseline; None when it was not measured."""
        found = version["games"].get(game)
        base = self.versions[0]["games"][game]["fps"]
        return round(found["fps"] / base * 100, 1) if found else None

    def average(self, version: dict) -> float | None:
        """The average of every game's percentage; None until every game was measured on *version*."""
        values = [self.percent(version, game) for game in self.games]
        return round(sum(values) / len(values), 1) if values and None not in values else None


def load(path: Path) -> Trend | None:
    """The trend in *path*; None when there is none."""
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return Trend(data["title"], data["system"], data["board"], data.get("settings", ""), data.get("versions", []))


def _number(value: float) -> str:
    return f"{value:.1f}"


def chart(trend: Trend, width: int = 1200, height: int = 400, small: bool = False) -> str:
    """The trend as an SVG: a line per game, the average thick and glowing, the baseline dashed at 100%. *small* is the
    home page's card: the average alone, without the labels."""
    shown = trend.shown()
    slots = len(shown) if small else MAX_SHOWN + 1
    values = [p for v in shown for p in [trend.average(v), *(trend.percent(v, g) for g in trend.games)] if p is not None]
    low = min([90.0, *(v - 2 for v in values)])
    high = max([110.0, *(v + 2 for v in values)])
    left, right, top, bottom = (10, 10, 20, 20) if small else (120, 20, 30, 60)
    step = (width - left - right) / max(slots - 1, 1)

    def x(index: int) -> float:
        return left + index * step

    def y(value: float) -> float:
        return top + (high - value) / (high - low) * (height - top - bottom)

    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{escape(trend.title)}">'
           '<defs><filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="6" '
           'result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>']
    if not small:
        for value in range(int(low // 5 * 5 + 5), int(high) + 1, 5):
            out.append(f'<line x1="{left}" x2="{width - right}" y1="{y(value):.1f}" y2="{y(value):.1f}" '
                       f'class="{"base" if value == 100 else "grid"}"/>'
                       f'<text x="{left - 10}" y="{y(value) + 5:.1f}" class="tick" text-anchor="end">{value}%</text>')
        names = [v["name"] for v in shown]
        for index in range(slots):
            name = names[index] if index < len(names) else ""
            if name:
                out.append(f'<text x="{x(index):.1f}" y="{height - 20}" class="ver" text-anchor="middle">{escape(name)}</text>')
        if len(shown) < slots:
            out.append(f'<text x="{x((len(shown) + slots - 1) / 2):.1f}" y="{y(low + (high - low) * .2):.1f}" class="note" '
                       f'text-anchor="middle">The next versions appear here.</text>')
    else:
        out.append(f'<line x1="0" x2="{width}" y1="{y(100):.1f}" y2="{y(100):.1f}" stroke="#4a5570" stroke-dasharray="6 4"/>')
    lines = [("Average of all games", trend.color, trend.average, True)]
    if not small:
        lines = [(game, GAME_COLORS[i % len(GAME_COLORS)], (lambda v, g=game: trend.percent(v, g)), False)
                 for i, game in enumerate(trend.games)] + lines
    for name, color, value_of, thick in lines:
        points = [(x(i), y(v), v, shown[i]) for i, v in enumerate(value_of(v) for v in shown) if v is not None]
        if len(points) > 1:
            path = " ".join(f"{px:.1f},{py:.1f}" for px, py, _, _ in points)
            out.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="{4 if thick else 2}"'
                       f'{" filter=\"url(#glow)\"" if thick else ""}/>')
        for px, py, value, version in points:
            tip = f"{name}, {version['name']}: {_number(value)}%"
            if not thick:
                game = version["games"][name]
                tip += f", {_number(game['fps'])} fps" + (f", 1% low {_number(game['low'])}" if "low" in game else "")
            tip += f", {version.get('date', '')}".rstrip(", ")
            radius = 9 if thick else 5
            out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{radius}" fill="#05060a" stroke="{"#cfe9ff" if thick else color}" '
                       f'stroke-width="{4 if thick else 2}"{" filter=\"url(#glow)\"" if thick else ""} '
                       f'data-tip="{escape(tip)}"/>')
            if thick and not small:
                out.append(f'<text x="{px:.1f}" y="{py - 22:.1f}" fill="#f3f6ff" font-size="20" font-weight="800" '
                           f'text-anchor="middle">{_number(value)}%</text>')
    out.append("</svg>")
    return "".join(out)


def page(trend: Trend | None, nav: str, script: str) -> str:
    """The body of trend.html: the title, three tiles, the chart and a bar per game for the newest version."""
    if trend is None or not trend.versions:
        title = trend.title if trend else "Trend"
        color = trend.color if trend else "#1e9bff"
        return (f'{nav}<main class="inner trend" style="--c:{color}"><h1>{escape(trend.system if trend else "")}<em>{escape(title)}</em></h1>'
                '<p class="lead">The baseline is still to be measured. Every newer version is measured the same way '
                'and shows here as a percentage of it.</p></main>')
    color = trend.color
    base, newest = trend.versions[0], trend.versions[-1]
    games = trend.games
    average = trend.average(newest)
    missing = [game for game in games if trend.percent(newest, game) is None]
    tiles = [f'<div class="tile"><small>Baseline {escape(base["name"])} = 100%</small>'
             + "".join(f'<span class="game" style="--g:{GAME_COLORS[i % len(GAME_COLORS)]}">{_number(base["games"][g]["fps"])} fps '
                       f'<span>{escape(g)}</span></span>' for i, g in enumerate(games)) + "</div>"]
    if len(trend.versions) == 1:
        tiles.append('<div class="tile"><small>Newest</small><b class="wait">the baseline only</b></div>')
    elif average is None:
        tiles.append(f'<div class="tile"><small>Newest {escape(newest["name"])}, average of all games</small>'
                     f'<b class="wait">waits for {escape(", ".join(missing))}</b></div>')
    else:
        tiles.append(f'<div class="tile"><small>Newest {escape(newest["name"])}, average of all games</small>'
                     f'<b style="color:{color}">{_number(average)}%</b></div>')
    tiles.append(f'<div class="tile"><small>Games</small><b>{len(games)}</b><small>{escape(", ".join(games))}</small></div>')
    legend = "".join(f'<span style="--g:{GAME_COLORS[i % len(GAME_COLORS)]}"><i></i>{escape(g)}</span>' for i, g in enumerate(games))
    bars = []
    for i, game in enumerate(games):
        value = trend.percent(newest, game) if newest is not base else 100.0
        g = GAME_COLORS[i % len(GAME_COLORS)]
        head = (f'<h3>{escape(game)}<small>{escape(base["name"])} {_number(base["games"][game]["fps"])} fps &rarr; '
                f'{escape(newest["name"])}</small></h3>')
        if value is None:
            bars.append(f'<div class="bar" style="--g:{g}">{head}<div class="track"></div><p class="wait">not measured yet</p></div>')
        else:
            bars.append(f'<div class="bar" style="--g:{g}">{head}<div class="track"><div class="ray" '
                        f'style="width:{min(value / 120 * 100, 100):.1f}%"></div></div><p>{_number(value)}%</p></div>')
    return f"""{nav}<main class="inner trend" style="--c:{color}">
<h1>{escape(trend.system)}<em>{escape(trend.title)}</em></h1>
<p class="lead">{escape(trend.board)}, every benchmark game at {escape(trend.settings)}. {escape(base["name"])} is our start: 100% in each game. Every newer version is measured the same way.</p>
<div class="tiles">{"".join(tiles)}</div>
<div class="chart"><figure><figcaption><b>Frame rate per version, % of {escape(base["name"])}</b>{legend}<span class="avg" style="--g:{color}"><i></i>Average of all games</span></figcaption>
{chart(trend)}</figure></div>
<div class="bars"><h2>Per game, the newest version against {escape(base["name"])}</h2>{"".join(bars)}</div>
<p class="foot">One point per version and game: the average of the counted runs, as a percentage of that game's {escape(base["name"])} series. The thick line is the average of all games, for the versions measured in every game. The page shows the baseline and the {MAX_SHOWN} newest versions.</p>
</main><div id="tip"></div><script>{script}</script>"""
