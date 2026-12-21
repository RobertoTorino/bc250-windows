# SPDX-License-Identifier: GPL-3.0-or-later
"""The comparison as one page: the numbers as a table, the charts as a picture in it. It needs no other file."""

from __future__ import annotations

import base64
import statistics
from html import escape

from . import APP_NAME, frames
from .charts import NUMBERS, verdict

STYLE = ("body{font-family:sans-serif;background:#000;color:#c0c0c0;max-width:900px;margin:2em auto;padding:0 1em}"
         "table{border-collapse:collapse;margin:1em 0}td,th{border-bottom:1px solid #333;padding:.4em 1em;text-align:left}"
         "img{max-width:100%}")


def _cell(runs: list[frames.Stats], key: str) -> str:
    values = [getattr(run, key) for run in runs]
    if not values:
        return "—"
    return f"{statistics.median(values):.1f} ({min(values):.1f}–{max(values):.1f})"


def page(game: str, stats: dict[str, list[frames.Stats]], ran_on: dict[str, list[list[str]]], picture: bytes) -> str:
    """*ran_on*: the kernels and the drivers of each system's runs."""
    rows = "".join(
        f"<tr><th>{name}</th>" + "".join(f"<td>{_cell(stats.get(s, []), key)}</td>" for s in frames.SYSTEMS)
        + f"<td>{escape(verdict(stats, key)) if key != 'stutter' else ''}</td></tr>"
        for name, key in (*NUMBERS, ("Stutter, % of frames", "stutter")))
    heads = "".join(f"<th>{s}, {len(stats.get(s, []))} runs</th>" for s in frames.SYSTEMS)
    names = {frames.BAZZITE: ("kernel", "driver"), frames.WINDOWS: ("version", "GPU driver")}
    versions = "".join(f"<p>{system}'s {name}: {escape(', '.join(found))}</p>" for system in frames.SYSTEMS
                       for name, found in zip(names[system], ran_on.get(system, [])) if found)
    image = base64.b64encode(picture).decode("ascii")
    return (f'<!DOCTYPE html>\n<!-- SPDX-License-Identifier: GPL-3.0-or-later -->\n<html lang="en"><head>'
            f'<meta charset="utf-8"><title>{escape(game)}</title><style>{STYLE}</style></head><body>'
            f"<h1>{escape(game)}</h1><p>Frames per second. Each number is the median of the runs, with the worst and "
            f"the best run after it. The white line on a bar runs from the worst run to the best.</p><table><tr><th></th>{heads}<th>Difference</th></tr>{rows}</table>{versions}"
            f'<img alt="The charts of the table and of the frame times" src="data:image/webp;base64,{image}">'
            f"<p>Made with {APP_NAME}.</p></body></html>\n")
