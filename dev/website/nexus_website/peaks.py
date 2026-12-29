# SPDX-License-Identifier: GPL-3.0-or-later
"""The peaks: a row of results as a landscape, green above a line and orange below it (owner, 29-12-2026).

It shows at a glance which parts are good and which are not. A part of the website's design, for any page with results
that go up or down: a peak is better than the line, a valley is worse, and a glow makes both stand out. What the line is
belongs in the words under it. No red: a bad result is orange.

    peaks([Peak("Path Tracer", 53056, -40.4), ...], "Geekbench 7, each test against the total score")

article.css has its sizes, under "the peaks"."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from math import exp, sin

UP, DOWN, LEVEL = "#2ebd8a", "#ff5a00", "#1e9bff"    # the fill of a peak and of a valley, and the line where nothing changed
UP_INK, DOWN_INK = "#4fe3ae", "#ff8a45"              # the same two in lines and words, lighter to read well
WIDTH, HEIGHT, LINE = 1500, 640, 330                 # of the drawing, and where the line is
RISE, FALL, SIDE = 215, 125, 100                     # the highest peak, the deepest valley, the room at both sides
RIDGES = 4                                           # the same landscape behind itself, as the website's run lines are
STILL = .05                                          # percent: less than this is no change


@dataclass
class Peak:
    name: str
    points: int
    change: float                                    # percent above the line, or below it


def sign(change: float) -> str:
    """A change in words, with a decimal only when it is small."""
    if abs(change) < STILL:
        return "0%"
    return ("+" if change > 0 else "−") + (f"{abs(change):.0f}%" if abs(change) >= 10 else f"{abs(change):.1f}%")


def ink(change: float) -> str:
    return "var(--ink)" if abs(change) < STILL else UP_INK if change > 0 else DOWN_INK


def _shades(ridge: int, line: float) -> str:
    """The colors of a ridge: they fade towards its line, and the edge changes color where it crosses it."""
    middle = RISE / (RISE + FALL)
    return (f'<linearGradient id="peak{ridge}" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{line - RISE}" y2="{line + FALL}">'
            f'<stop offset="0" stop-color="{UP}" stop-opacity=".95"/><stop offset="{middle:.3f}" stop-color="{UP}" stop-opacity=".04"/>'
            f'<stop offset="{middle:.3f}" stop-color="{DOWN}" stop-opacity=".04"/><stop offset="1" stop-color="{DOWN}" stop-opacity=".95"/>'
            f'</linearGradient><linearGradient id="edge{ridge}" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{line - 6}" y2="{line + 6}">'
            f'<stop offset="0" stop-color="{UP_INK}"/><stop offset=".5" stop-color="{LEVEL}"/><stop offset="1" stop-color="{DOWN_INK}"/>'
            "</linearGradient>")


def peaks(found: list[Peak], label: str) -> str:
    """The landscape of *found*, in its order, so that a result keeps its place. *label*: what it is, for a screen reader."""
    if not found:
        return ""
    step = (WIDTH - 2 * SIDE) / len(found)
    places = [SIDE + step * (i + .5) for i in range(len(found))]
    changes = [peak.change for peak in found]
    most = max(map(abs, changes))
    scale = min(RISE / max(max(changes), STILL), FALL / max(-min(changes), STILL)) if most >= STILL else 0
    out = [f'<div class="peaks"><svg viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{escape(label)}"><defs>'
           + "".join(_shades(ridge, LINE - 15 * ridge) for ridge in range(RIDGES))
           + '<filter id="peakglow" x="-5%" y="-30%" width="110%" height="160%"><feGaussianBlur stdDeviation="9"/></filter></defs>']
    for ridge in reversed(range(RIDGES)):
        line, dots = LINE - 15 * ridge, []
        for x in range(-40, WIDTH + 41, 5):
            change = sum(value * exp(-(abs(x - 17 * ridge - place) / (step * .36)) ** 2.2) for value, place in zip(changes, places))
            change += most * .012 * sin(x / 23 + ridge * 1.7)                    # a line that is alive
            dots.append(f"{x},{line - change * scale * (1 - .13 * ridge):.1f}")
        edge = "M" + "L".join(dots)
        out.append(f'<g class="ridge" style="--i:{RIDGES - ridge}" opacity="{1 - .2 * ridge:.1f}">'
                   f'<path d="{edge}L{WIDTH + 40},{line}L-40,{line}Z" fill="url(#peak{ridge})" opacity=".75"/>'
                   + (f'<path d="{edge}" class="glow" stroke="url(#edge0)"/>' if ridge == 0 else "")
                   + f'<path d="{edge}" class="edge" stroke="url(#edge{ridge})"/></g>')
    for peak, x in zip(found, places):
        y, color = LINE - peak.change * scale, ink(peak.change)
        first, _, rest = peak.name.partition(" ")
        out.append(f'<circle cx="{x:.0f}" cy="{y:.1f}" r="6" stroke="{color}"/>'
                   f'<text x="{x:.0f}" y="{y + 36 if peak.change <= -STILL else y - 20:.0f}" class="change" style="fill:{color}">{sign(peak.change)}</text>'
                   f'<text x="{x:.0f}" y="536" class="name">{escape(first)}</text><text x="{x:.0f}" y="557" class="name">{escape(rest)}</text>'
                   f'<text x="{x:.0f}" y="592" class="points">{peak.points:,}</text><text x="{x:.0f}" y="613" class="unit">points</text>')
    return "".join(out) + "</svg></div>"
