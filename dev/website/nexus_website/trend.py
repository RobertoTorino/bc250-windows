# SPDX-License-Identifier: GPL-3.0-or-later
"""The trend page (trend.html): how each benchmark game runs on every driver version, against one version, the start at
100% (owner, 22-12-2026; the page's new form, 25-12-2026).

The page is a template. Everything on it comes from results/trend.json in the app folder, so a new benchmark is one more
version there:
  * title: the page's name in the menu and its header, such as "Driver trends"
  * system: Bazzite or Windows, for the report's color of that system
  * board, settings: the words under the title, such as "Windows on BC-250" and "1080p High"
  * slogan: the short lines above the title; next: the line in the box, with **bold** words. Both may be left out
  * versions: oldest first, and the page shows the newest on top. Each has a name, a date and its games, each game with fps
    (the average of the counted runs) and low (their 1% low). "with" is the second half of a name, in the system's
    color, such as "with sbl". "short" is the name in the graphs. "note" is a sentence for the foot of the page. "start"
    marks the version that is 100%, else it is the oldest
  * lines: the runs drawn under the title: the game, the version's full name and per run its fps in every second, as
    seconds() reads them from the game's own files

A game's point is its fps as a percentage of its start. The average of all games is only for the versions measured in
every game. The page keeps the start and the newest MAX_SHOWN versions beside it: older ones stay in the benchmark
apps, never on the website (owner, 22-12-2026)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from html import escape
from math import ceil, floor
from pathlib import Path

MAX_SHOWN = 10                                      # versions beside the start (owner, 22-12-2026)
SYSTEM_COLORS = {"Bazzite": "#ff5a00", "Windows": "#1e9bff"}    # the report's colors
# The games' colors in order. Checked with the dataviz validator next to both systems' colors on the dark page.
GAME_COLORS = ("#2bb88c", "#b8891a", "#a77bdb")
COUNTS = ("No", "One", "Two", "Three", "Four", "Five", "Six")


@dataclass
class Trend:
    title: str
    system: str
    board: str
    settings: str
    versions: list[dict] = field(default_factory=list)
    slogan: list[str] = field(default_factory=list)
    next: str = ""
    lines: dict = field(default_factory=dict)

    @property
    def color(self) -> str:
        return SYSTEM_COLORS.get(self.system, "#1e9bff")

    @property
    def start(self) -> dict:
        """The version that is 100%: the one marked "start", else the oldest."""
        return next((version for version in self.versions if version.get("start")), self.versions[0])

    @property
    def games(self) -> list[str]:
        """The games of the start, in its order: a game that was not measured on it has no 100%."""
        return list(self.start["games"]) if self.versions else []

    def shown(self) -> list[dict]:
        """The start and the newest MAX_SHOWN versions beside it, oldest first."""
        newest = [version for version in self.versions if version is not self.start][-MAX_SHOWN:]
        return [version for version in self.versions if version is self.start or any(version is v for v in newest)]

    def percent(self, version: dict, game: str) -> float | None:
        """*game*'s fps in *version* as a percentage of its start; None when it was not measured."""
        found = version["games"].get(game)
        return round(found["fps"] / self.start["games"][game]["fps"] * 100, 1) if found else None

    def average(self, version: dict) -> float | None:
        """The average of every game's percentage; None until every game was measured on *version*."""
        values = [self.percent(version, game) for game in self.games]
        return round(sum(values) / len(values), 1) if values and None not in values else None

    def game_color(self, game: str) -> str:
        return GAME_COLORS[self.games.index(game) % len(GAME_COLORS)]


def load(path: Path) -> Trend | None:
    """The trend in *path*; None when there is none."""
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return Trend(data["title"], data["system"], data["board"], data.get("settings", ""), data.get("versions", []),
                 data.get("slogan", []), data.get("next", ""), data.get("lines", {}))


def full_name(version: dict) -> str:
    """A version's whole name: "39v10 with sbl"."""
    return f"{version['name']} {version.get('with', '')}".strip()


def short_name(version: dict) -> str:
    """A version's name in the graphs."""
    return version.get("short") or full_name(version)


def seconds(path: Path) -> list[float]:
    """The frames in every whole second of a run, from the frame times Shadow of the Tomb Raider writes: a heading, then
    a line per frame with its number, its time in ms and more. Each second is the average of itself and its neighbors."""
    counts: dict[int, int] = {}
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        parts = line.split(",")
        if len(parts) >= 3:
            second = int(float(parts[1]) // 1000)
            counts[second] = counts.get(second, 0) + 1
    frames = [counts.get(second, 0) for second in range(max(counts, default=0))]    # the last second is not whole
    around = [frames[max(0, i - 1):i + 2] for i in range(len(frames))]
    return [round(sum(part) / len(part), 1) for part in around]


def _number(value: float) -> str:
    return f"{value:.1f}"


def _change(value: float) -> str:
    """A percentage as its distance from 100%: "+1.1%"."""
    away = round(value - 100, 1)
    return f"{'+' if away > 0 else '&minus;' if away < 0 else ''}{_number(abs(away))}%"


def _bold(text: str) -> str:
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", escape(text, quote=False))


def card_chart(trend: Trend, width: int = 560, height: int = 120) -> str:
    """The home page's card: the average of all games over the versions measured in every game, 100% dashed."""
    values = [value for value in (trend.average(version) for version in trend.shown()) if value is not None]
    low, high = min([90.0, *(v - 2 for v in values)]), max([110.0, *(v + 2 for v in values)])
    step = (width - 20) / max(len(values) - 1, 1)

    def y(value: float) -> float:
        return 20 + (high - value) / (high - low) * (height - 40)

    points = [(10 + i * step, y(value)) for i, value in enumerate(values)]
    path = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
    return (f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{escape(trend.title)}">'
            f'<line x1="0" x2="{width}" y1="{y(100):.1f}" y2="{y(100):.1f}" stroke="#4a5570" stroke-dasharray="6 4"/>'
            + (f'<polyline points="{path}" fill="none" stroke="{trend.color}" stroke-width="4"/>' if len(points) > 1 else "")
            + "".join(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="#05060a" stroke="#cfe9ff" stroke-width="4"/>'
                      for px, py in points) + "</svg>")


def run_lines(trend: Trend) -> str:
    """The runs of trend.json's lines as ridges behind each other, and the words under them. Empty without lines."""
    runs = trend.lines.get("runs", [])
    if not runs:
        return ""
    length = min(len(run) for run in runs)
    runs = [run[:length] for run in runs]
    scale = 91 / (sum(map(sum, runs)) / (len(runs) * length))         # the ridges are as high for every game
    count, game = COUNTS[len(runs)] if len(runs) < len(COUNTS) else str(len(runs)), escape(trend.lines["game"])
    out = [f'<svg viewBox="0 90 1600 540" class="land" preserveAspectRatio="xMidYMax slice" role="img" aria-label="{count} '
           f'runs of {game}, frame rate over time"><defs><linearGradient id="ridge" x1="0" x2="0" y1="0" y2="1">'
           + "".join(f'<stop offset="{at}" stop-color="{trend.color}" stop-opacity="{seen}"/>'
                     for at, seen in ((0, .62), (.55, .13), (1, 0))) + "</linearGradient></defs>"]
    for i, run in enumerate(runs):
        left, right, foot, high = 135 - i * 85, 1465 + i * 85, 430 + i * 78, (1.85 + i * .3) * scale
        line = "M" + " L".join(f"{left + (right - left) * j / (length - 1):.1f},{foot - value * high:.1f}"
                               for j, value in enumerate(run))
        area = f"{line} L{right},{foot + 50} L{left},{foot + 50} Z"
        out.append(f'<g class="ridge" style="--i:{i}"><path d="{area}" fill="#05060a" fill-opacity=".8"/>'
                   f'<path d="{area}" fill="url(#ridge)"/>'
                   + "".join(f'<path d="{line}" fill="none" stroke="{color}" {rest}/>' for color, rest in (
                       (trend.color, 'stroke-width="7" opacity=".22"'), (trend.color, 'stroke-width="2.6"'),
                       ("#9fd4ff", 'stroke-width="1.1"'))) + "</g>")
    return ("".join(out) + '</svg><div class="inner land-caption"><p><b>What you see here is our own data.</b> Each line is one '
            f'benchmark run of {game} on {escape(trend.lines["version"])}. From left to right the game plays its benchmark. '
            'The higher the line, the more frames per second.</p></div>')


def panel(trend: Trend, name: str, color: str, values: list[tuple[float, str, str] | None], newest: dict) -> str:
    """One game's graph, or the average's. *values*: per shown version its percentage, the words at its dot and its tip,
    None when it was not measured."""
    shown = trend.shown()
    width, height, left, right, top, bottom = 600, 330, 58, 52, 46, 54
    seen = [value[0] for value in values if value]
    low, high = min([95.0, *(v - 1 for v in seen)]), max([103.0, *(v + 1 for v in seen)])
    step = next((s for s in (2, 5, 10, 20) if (high - low) / s <= 5), 50)
    slot = (width - left - right - 34) / max(len(shown) - 1, 1)

    def y(value: float) -> float:
        return top + (high - value) / (high - low) * (height - top - bottom)

    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{escape(name)} per driver version">']
    for tick in range(ceil(low / step) * step, floor(high) + 1, step):
        out.append(f'<line x1="{left}" x2="{width - 8}" y1="{y(tick):.1f}" y2="{y(tick):.1f}" '
                   f'class="{"base" if tick == 100 else "grid"}"/>'
                   f'<text x="{left - 10}" y="{y(tick) + 5:.1f}" class="tick" text-anchor="end">{tick}%</text>')
    points = []
    for i, (version, value) in enumerate(zip(shown, values)):
        x = left + 34 + i * slot
        lift = 18 if len(shown) > 5 and (len(shown) - i) % 2 == 0 else 0      # many versions: their names in two rows
        out.append(f'<text x="{x:.1f}" y="{height - 14 - lift}" class="ver{"" if value else " off"}" '
                   f'text-anchor="middle">{escape(short_name(version))}</text>')
        if value:
            points.append((x, y(value[0]), value))
    path = "M" + " L".join(f"{x:.1f},{at:.1f}" for x, at, _ in points)
    if len(points) > 1:
        out += [f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{thick}" stroke-linejoin="round" '
                f'stroke-linecap="round"{rest}/>' for thick, rest in ((12, ' opacity=".18"'), (4, ""))]
    for i, (x, at, (_, words, tip)) in enumerate(points):
        last = i == len(points) - 1
        out.append(f'<circle cx="{x:.1f}" cy="{at:.1f}" r="{9 if last else 7}" fill="{"#fff" if last else "#05060a"}" '
                   f'stroke="{color}" stroke-width="4" data-tip="{escape(tip)}"/>'
                   f'<text x="{x:.1f}" y="{at - 20:.1f}" class="val" text-anchor="middle">{words}</text>')
    now = values[-1]
    change = (f"<b>{_change(now[0])}</b> {escape(newest.get('with') or newest['name'])}" if now else "not measured yet")
    return (f'<div class="pan" style="--g:{color}"><div class="ph"><h3><i></i>{escape(name)}</h3><p>{change}</p></div>'
            f'{"".join(out)}</svg></div>')


def panels(trend: Trend) -> str:
    """A graph per game and one of the average of all games."""
    shown = trend.shown()
    out = []
    for game in trend.games:
        values = []
        for version in shown:
            value = trend.percent(version, game)
            if value is None:
                values.append(None)
                continue
            found = version["games"][game]
            tip = f"{game}, {full_name(version)}: {_number(value)}%, {_number(found['fps'])} fps"
            tip += f", 1% low {_number(found['low'])}" if "low" in found else ""
            values.append((value, _number(found["fps"]), f"{tip}, {version.get('date', '')}".rstrip(", ")))
        out.append(panel(trend, game, trend.game_color(game), values, shown[-1]))
    averages = [(value, f"{_number(value)}%", f"Average of all games, {full_name(version)}: {_number(value)}%")
                if value is not None else None for version, value in ((v, trend.average(v)) for v in shown)]
    out.append(panel(trend, "Average of all games", trend.color, averages, shown[-1]))
    return "".join(out)


def tiles(trend: Trend, version: dict) -> str:
    """A version's three boxes: its frame rates, its average against the start, its games."""
    start = escape(full_name(trend.start))
    games = [game for game in trend.games if game in version["games"]]
    rates = "".join(f'<span class="game" style="--g:{trend.game_color(game)}">{_number(version["games"][game]["fps"])} fps '
                    f'<span>{escape(game)}</span></span>' for game in games)
    average = trend.average(version)
    if version is trend.start:
        middle = (f'<small>Our start</small><b style="color:{trend.color}">100%</b>'
                  '<small>Every other version is compared with this one.</small>')
    elif average is None:
        waits = ", ".join(game for game in trend.games if game not in version["games"])
        middle = f'<small>Average of all games</small><b class="wait">waits for {escape(waits)}</b>'
    else:
        middle = (f'<small>Average of all games</small><b style="color:{trend.color}">{_number(average)}%</b>'
                  f'<small>of the frame rate of {start}.<br>100% is equally fast. Higher is faster.</small>')
    return (f'<div class="tiles"><div class="tile"><small>Frame rate</small>{rates}</div><div class="tile">{middle}</div>'
            f'<div class="tile"><small>Games</small><b>{len(games)}</b><small>{"<br>".join(map(escape, games))}</small></div></div>')


def bars(trend: Trend, version: dict, title: str = "") -> str:
    """A bar per game of *version*, against the start."""
    out = [f"<h2>{escape(title)}</h2>"] if title else []
    for game in trend.games:
        found, value = version["games"].get(game), trend.percent(version, game)
        if value is None:
            continue
        low = f", 1% low {_number(found['low'])}" if "low" in found else ""
        out.append(f'<div class="bar" style="--g:{trend.game_color(game)}"><h3>{escape(game)}<small>{_number(found["fps"])} fps{low}'
                   f'</small></h3><div class="track"><div class="ray" style="width:{min(value / 1.2, 100):.1f}%"></div></div>'
                   f'<p>{_number(value)}%</p></div>')
    return f'<div class="bars">{"".join(out)}</div>'


def heading(kicker: str, version: dict) -> str:
    return (f'<div class="vh"><small>{escape(kicker)}</small><h2>{escape(version["name"])} <em>{escape(version.get("with", ""))}</em></h2>'
            f'<small>{escape(version.get("date", ""))}</small></div>')


def version_part(trend: Trend, version: dict, kicker: str) -> str:
    """An older version: the start with its boxes, any other with its bars."""
    return heading(kicker, version) + (tiles(trend, version) if version is trend.start else bars(trend, version))


def page(trend: Trend | None, nav: str, script: str, powered: str = "", foot: str = "") -> str:
    """The body of trend.html: the header with the runs, the newest version with a graph per game, then the versions before
    it, newest first. *powered* is the line with the driver's logo, *foot* the line at the bottom of the page."""
    color = trend.color if trend else "#1e9bff"
    title = trend.title if trend else "Trend"
    head = (f'<h1>{escape(trend.system if trend else "")}<em>{escape(title)}</em></h1>')
    if trend is None or not trend.versions:
        return (f'{nav}<main class="inner trend" style="--c:{color}">{head}'
                '<p class="lead">The start is still to be measured. Every newer version is measured the same way '
                f'and shows here as a percentage of it.</p></main>{foot}')
    start, shown = escape(full_name(trend.start)), trend.shown()
    newest, before = shown[-1], shown[-2::-1]
    slogan = f'<ul class="slogan">{"".join(f"<li>{escape(line)}</li>" for line in trend.slogan)}</ul>' if trend.slogan else ""
    upcoming = f'<p class="next">{_bold(trend.next)}</p>' if trend.next else ""
    older = f'<div class="sec">{version_part(trend, before[0], "Before that")}</div>' if before else ""
    if before[1:]:
        older += '<div class="sec">' + "".join(version_part(trend, version, "" if i else "Earlier drivers")
                                               for i, version in enumerate(before[1:])) + "</div>"
    notes = " ".join(escape(version["note"]) for version in shown if version.get("note"))
    return f"""{nav}<header class="hero hero--trend"><div class="inner trend" style="--c:{color}">
{slogan}<div class="title">{head}{powered}</div>
<p class="lead">{escape(trend.board)}, every benchmark game at {escape(trend.settings)}. {start} is our start, which is 100% in each game. Every newer version is measured the same way.</p></div>
{run_lines(trend)}</header><main class="inner trend" style="--c:{color}">{upcoming}
{heading("Newest", newest)}{tiles(trend, newest)}
<div class="chart"><h2>Frame rate per driver version</h2><p class="how">The number at each dot is the average frame rate in fps. The dashed line is {start}, our 100%. A dot above it is faster. A dot below it is slower.</p><div class="pgrid">{panels(trend)}</div></div>
{bars(trend, newest, f"Per game, against {full_name(trend.start)}")}
{older}
<p class="foot">Each point is one game on one version. It is the average of the counted runs, as a percentage of that game on {start}. A game without a point was not measured for this page on that version. {notes}{" " if notes else ""}The average of all games is shown for the versions measured in every game.</p>
</main>{foot}<div id="tip"></div><script>{script}</script>"""
