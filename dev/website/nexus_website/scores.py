# SPDX-License-Identifier: GPL-3.0-or-later
"""The page Scores (scores.html): the board's score in 3DMark next to the graphics cards people know, then the scenes of
Win Game Benchmark's driver test, and what a shader costs (owner, 28-12-2026).

The page is a template. Everything on it comes from results/scores.json in the app folder:
  * title, system, board, slogan: as in trend.json
  * mark: the 3DMark test: its name, top (the points of a full ring), runs (the board's own scores), cards (each with a
    name, a maker and its points, the middle score of all users) and read, the date those were read
  * scenes: per scene its picture in images/scenes/, its name, what it is, start (its fps in the test that is 100%) and
    fps, the newest one. Without fps the start is the newest
  * shader_ms: how long the driver takes to translate one new shader
  * geekbench: Geekbench's part. start has the board's total score of every run, which together are 100%, and points those of
    the newest driver. Its parts, the tests, each have a name, a start and points too. Without points the start is the newest

A score is the average of all its RUNS runs, with the lowest and the highest beside it: no single run is the truth (owner,
29-12-2026). A warm-up run goes before them and is not in the file. The page is on the website only when it is complete(): all runs are
there and every scene has its start. A first score never gets published that way. Geekbench's part does not hold the page up:
it is left out until its total and every test have RUNS runs."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from html import escape
from math import cos, pi, radians, sin
from pathlib import Path

from .peaks import DOWN_INK, UP_INK, Peak, ink, peaks, sign
from .trend import SYSTEM_COLORS

UL = "https://benchmarks.ul.com/"                    # 3DMark's developer, linked beside its scores
RUNS = 5                                            # the runs of 3DMark and of Geekbench, which all count
SAME = 2.0                                          # percent: closer than this is as fast
FRAME_MS = 1000 / 60                                # a picture at 60 fps
SHADER_COLOR = "#ff9d1e"
MAKER_COLORS = {"Radeon": "#a77bdb", "GeForce": "#2bb88c"}


def average(runs: list[int]) -> int:
    return round(sum(runs) / len(runs))


def spread(runs: list[int]) -> str:
    """The lowest and the highest run in words, so a reader sees how far the runs are apart."""
    return f"lowest {min(runs):,}, highest {max(runs):,}"


@dataclass
class Scores:
    title: str
    system: str
    board: str
    mark: dict
    slogan: list[str] = field(default_factory=list)
    scenes: list[dict] = field(default_factory=list)
    shader_ms: float | None = None
    geekbench: dict = field(default_factory=dict)

    @property
    def color(self) -> str:
        return SYSTEM_COLORS.get(self.system, "#1e9bff")

    @property
    def points(self) -> int:
        """The board's score: the average of all its runs."""
        return average(self.mark["runs"])

    @property
    def cards(self) -> list[dict]:
        """The other graphics cards, the fastest first."""
        return sorted(self.mark["cards"], key=lambda card: -card["points"])

    def complete(self) -> bool:
        """Whether every number of the page was measured."""
        return (len(self.mark["runs"]) >= RUNS and bool(self.scenes) and all(scene.get("start") for scene in self.scenes)
                and self.shader_ms is not None)

    def shows_geekbench(self) -> bool:
        """Whether Geekbench's part is on the page: the total and every test have all their runs."""
        parts = self.geekbench.get("parts", [])
        kinds = ("start", "points") if "points" in self.geekbench else ("start",)
        return bool(parts) and all(len(entry.get(kind, [])) >= RUNS for entry in (self.geekbench, *parts) for kind in kinds)


def load(path: Path) -> Scores | None:
    """The scores in *path*; None when there are none."""
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return Scores(data["title"], data["system"], data["board"], data["mark"], data.get("slogan", []),
                  data.get("scenes", []), data.get("shader_ms"), data.get("geekbench", {}))


def against(points: int, card: dict) -> str:
    """The words under a card: how the board's *points* compare with it."""
    share = points / card["points"] * 100
    if abs(share - 100) < SAME:
        return "<b>as fast</b> as the BC&#8209;250"
    if share > 100:
        return f"BC&#8209;250 is <b>{share - 100:.0f}% faster</b>"
    return f"BC&#8209;250 reaches <b>{share:.0f}%</b> of it"


def level(scores: Scores) -> tuple[str, str]:
    """The words at the top and the card they name: the one with the nearest score."""
    card = min(scores.cards, key=lambda card: abs(scores.points - card["points"]))
    away = scores.points / card["points"] * 100 - 100
    words = "On the level of the" if abs(away) < SAME else f"{abs(away):.0f}% {'faster' if away > 0 else 'slower'} than the"
    return words, card["name"]


def ring(value: float, top: float, color: str, label: str, words: list[tuple[str, str]], segments: int = 60,
         inner: int = 116, marks: list[tuple[float, str]] | None = None) -> str:
    """A gauge of lit segments, as the report has them: three quarters of a circle are *top*, and the white needle is at
    *value*. *words*: the lines in the middle, each with its class. *marks*: other values beside the ring, each with its
    color."""
    outer = inner + 26

    def line(at: float, start: float, end: float) -> str:
        angle = radians(-135 + 270 * at)
        return "".join(f"{letter}{150 + r * sin(angle):.1f},{150 - r * cos(angle):.1f}" for letter, r in (("M", start), ("L", end)))

    share = min(value / top, 1)
    lit = round(share * segments)
    paths = [line((i + .5) / segments, inner, outer) for i in range(segments)]
    thick = 1.5 * pi * (inner + 13) / segments * .62
    out = [f'<svg class="ring" viewBox="0 0 300 300" style="--g:{color}" role="img" aria-label="{escape(label)}">'
           f'<path class="off" d="{"".join(paths[lit:])}" stroke-width="{thick:.1f}"/>'
           f'<path class="halo" d="{"".join(paths[:lit])}" stroke-width="{thick * 2.4:.1f}"/>'
           f'<path class="lit" d="{"".join(paths[:lit])}" stroke-width="{thick:.1f}"/>'
           f'<path class="needle" d="{line(share, inner - 7, outer + 7)}"/>']
    out += [f'<path class="mark" style="--g:{tint}" d="{line(at / top, outer + 4, outer + 12)}"/>' for at, tint in marks or []]
    return "".join(out) + "".join(f'<text x="150" class="{name}">{escape(text)}</text>' for text, name in words) + "</svg>"


def percent(share: float) -> str:
    """A share of the start in words, with a decimal only when it says something."""
    return f"{share:.0f}%" if abs(share - 100) < .05 else f"{share:.1f}%"


def geekbench_part(geekbench: dict) -> str:
    """Geekbench's total score, and its tests as peaks: against the start once a newer driver was measured, and before that
    against the total, which shows what the board is good at."""
    newer = "points" in geekbench
    runs = geekbench["points" if newer else "start"]
    start, total, found = average(geekbench["start"]), average(runs), []
    for part in geekbench["parts"]:
        points = average(part["points" if newer else "start"])
        found.append(Peak(part["name"], points, points / (average(part["start"]) if newer else total) * 100 - 100))
    change = total / start * 100 - 100
    against_start = ("" if not newer else f'<strong style="color:{ink(change)}">'
                     + ("as fast as our start" if sign(change) == "0%" else f"{sign(change)} against our start") + "</strong>")
    good, bad = f'<b style="color:{UP_INK}">Green</b>', f'<b style="color:{DOWN_INK}">Orange</b>'
    words = (f"{good} became faster with the new driver. {bad} became slower. The line in the middle is our start." if newer else
             f"{good} is what the BC&#8209;250 is good at. Those tests have more points than its total score. "
             f"{bad} is its weak side. Those tests have fewer points. "
             "A new driver can move every peak.")
    name, _, version = geekbench["name"].partition("bench")
    return (f'<section class="geekbench"><div class="inner top"><div><h2>{escape(name)}<em>bench{escape(version)}</em></h2>'
            "<p>3DMark draws a scene, as a game does. Geekbench lets the GPU <b>calculate</b>, as photo and video programs do.</p></div>"
            f'<div class="total"><b>{total:,}</b><span>points in {escape(geekbench["api"])}</span><small>{spread(runs)}</small>{against_start}</div></div>'
            + peaks(found, f'{geekbench["name"]}: each test')
            + f'<div class="inner"><p class="words">{words} Every score is the average of {len(runs)} runs.</p></div></section>\n')


def scene_card(scene: dict, color: str) -> str:
    """A scene of the driver test: its picture, its frame rate and its ring against the start."""
    fps = scene.get("fps", scene["start"])
    share = fps / scene["start"] * 100
    text = percent(share)
    return (f'<div class="scene"><div class="pic {scene["picture"]}" style="background-image:url(images/scenes/{scene["picture"]}.webp)"></div>'
            f'<div class="under"><div><h3>{escape(scene["name"])}</h3><small>{escape(scene["about"])}</small><p><b>{fps:.1f}</b> fps</p></div>'
            + ring(share, 120, color, f"{scene['name']}: {text} of our start", [(text, "one")], 44, 108) + "</div></div>")


def shader_part(ms: float, picture: str) -> str:
    """What a shader is, and how long the driver takes for a new one, over a scene's *picture*."""
    cost = "a whole picture or more" if ms >= FRAME_MS else f"{ms / FRAME_MS * 100:.0f}% of a picture"
    gauge = ring(ms, max(20, ms * 1.15), SHADER_COLOR, f"{ms:.0f} ms for one new shader",
                 [(f"{ms:.0f} ms", "big"), ("for one new shader", "small")], 80, marks=[(FRAME_MS, "var(--ink)")])
    return (f'<div class="shader" style="--picture:url(images/scenes/{picture}.webp)">{gauge}<div><h2>Shaders</h2><p>A shader is a small program for the GPU. The first time a game uses '
            'one, <b>the driver must translate it, and the game waits.</b> That is the short stutter in a new area.</p>'
            f'<p>At 60 fps, a picture lasts {FRAME_MS:.1f} ms. The white mark shows that time. One new shader of our test costs {cost}. '
            'After that, the shader comes from the shader cache on the SSD.</p></div></div>')


def page(scores: Scores, nav: str, runs: str = "", powered: str = "", foot: str = "") -> str:
    """The body of scores.html. *runs* are the run lines of the trend, *powered* the line with the driver's logo, *foot*
    the line at the bottom of the page."""
    color, points, top, name = scores.color, scores.points, scores.mark["top"], escape(scores.mark["name"])
    slogan = "".join(f"<li>{escape(line)}</li>" for line in scores.slogan)
    words, nearest = level(scores)
    large = ring(points, top, color, f"BC-250: {points} points",
                 [("AMD BC-250", "top"), (str(points), "big"), (f"points in {scores.mark['name']}", "small"),
                  (spread(scores.mark["runs"]), "range")], 100, 108,
                 [(card["points"], MAKER_COLORS[card["maker"]]) for card in scores.cards])
    cards = "".join(f'<div class="rival" style="--g:{MAKER_COLORS[card["maker"]]}"><h3>{escape(card["name"])}</h3>'
                    + ring(card["points"], top, MAKER_COLORS[card["maker"]], f"{card['name']}: {card['points']} points",
                           [(str(card["points"]), "big"), ("points", "small")], marks=[(points, color)])
                    + f"<p>{against(points, card)}</p></div>" for card in scores.cards)
    keys = "".join(f'<span style="--g:{tint}"><i></i>{maker}</span>' for maker, tint in (("BC&#8209;250", color), *MAKER_COLORS.items()))
    scenes = "".join(scene_card(scene, color) for scene in scores.scenes)
    geekbench = geekbench_part(scores.geekbench) if scores.shows_geekbench() else ""
    return f"""{nav}<header class="hero hero--trend hero--scores"><div class="inner trend" style="--c:{color}">
<ul class="slogan">{slogan}</ul>
<div class="versus"><div><h1>{escape(scores.system)}<em>{escape(scores.title)}</em></h1>
<p class="level">{words}<b>{escape(nearest)}</b></p>
<p class="lead">{escape(scores.board)} in 3DMark {name}, next to the graphics cards you know.</p>
{powered}</div>{large}</div></div></header>
<main class="inner trend" style="--c:{color}"><div class="rivals">{cards}</div>
<p class="keys">{keys}</p>
<p class="foot">Every ring goes to {top} points. A higher score is faster, and 100 points is 1 frame per second. The blue mark on a ring is the BC&#8209;250, with the average of {len(scores.mark["runs"])} runs. The other cards have the middle score of all 3DMark users. We read it on {escape(scores.mark["read"])} from <a href="{UL}">UL Solutions</a>, the developer of 3DMark.</p></main>
{geekbench}<div class="wave">{runs}</div>
<main class="inner trend" style="--c:{color}"><div class="chart"><h2>Our own tests</h2><p class="how">Each test keeps one part of the driver busy. Our start is 100%. A faster driver fills the ring further, and a slower one less far. The pictures show the tests themselves. The first one has stronger colors.</p></div>
<div class="scenes">{scenes}</div>
{shader_part(scores.shader_ms, scores.scenes[-1]["picture"])}
</main>{foot}"""
