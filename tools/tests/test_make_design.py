# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/make_design.py: DESIGN.md and its samples are what the script writes, each sample on a backdrop its color
reads on, a translucent color over a checkerboard; and the stylesheets of the wiki and the website have exactly the
colors their listings name, so a color added to one of them is added to DESIGN.md too."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_design  # noqa: E402


def test_design_is_up_to_date():
    changed, stale = make_design.differences(make_design.build())
    assert not changed and not stale, f"run python3 tools/make_design.py: {changed + stale}"


def test_a_text_sample_sits_on_the_backdrop_it_reads_on():
    make_design.FILES.clear()
    light_text = make_design.FILES[make_design.text_svg("#ffffff")]
    dark_text = make_design.FILES[make_design.text_svg("#1e2226")]
    assert f'fill="{make_design.DARK}"' in light_text and f'fill="{make_design.LIGHT}"' in dark_text


def test_a_translucent_colour_shows_over_a_checkerboard():
    make_design.FILES.clear()
    tint = make_design.FILES[make_design.block_svg("#f5a5241a")]
    solid = make_design.FILES[make_design.block_svg("#f5a524")]
    assert "<pattern" in tint and 'fill="#f5a524" fill-opacity="0.102"' in tint
    assert "<pattern" not in solid and "fill-opacity" not in solid.split("stroke")[0]


def test_every_colour_of_the_wiki_and_the_website_is_listed():
    assert make_design.unlisted() == [], "change the listing in tools/make_design.py and run it"


def test_unlisted_reports_both_directions(tmp_path):
    sheet = tmp_path / "docs" / "stylesheets" / "suite.css"
    sheet.parent.mkdir(parents=True)
    listed = {hex_ for hex_, _ in make_design.WIKI_TEXT + make_design.WIKI_BLOCKS}
    sheet.write_text("/* #abcdef in a comment is not a color */\n:root { --a: #123; --b: #CD8B22; }\n",
                     encoding="utf-8")
    report = make_design.unlisted(tmp_path)
    assert "docs/stylesheets/suite.css has #112233, which the listing lacks" in report
    assert "#abcdef" not in "\n".join(report) and "#cd8b22" not in "\n".join(report)
    assert sum("no longer has" in line for line in report) == len(listed) - 1
    assert make_design.unlisted(tmp_path / "nowhere") == ["docs/stylesheets/suite.css is missing",
                                                          f"{make_design.WEBSITE} is missing"]


def test_the_websites_part_has_its_rules_and_the_sizes_its_stylesheet_has(tmp_path):
    """The website's design is in DESIGN.md too (owner, 25-12-2026). A size there is read, so it never goes out of date."""
    part = make_design.website_section()
    assert part in make_design.build()["DESIGN.md"] and "no counts of apps" in part
    assert "| The license and the disclaimer on Home | 13px |" in part
    sheet = tmp_path / make_design.WEBSITE
    sheet.parent.mkdir(parents=True)
    css = (make_design.ROOT / make_design.WEBSITE).read_text(encoding="utf-8")
    sheet.write_text(css.replace("color: silver; font-size: 13px;", "color: silver; font-size: 12px;"), encoding="utf-8")
    assert "| The license and the disclaimer on Home | 12px |" in make_design.website_section(tmp_path)
    assert {"#c0c0c0", "#1e9bffcc"} <= make_design.stylesheet_colours("a { color: silver; b: rgba(30, 155, 255, .8); }")


def test_every_design_to_use_again_is_where_the_list_says():
    """The website's drawings are kept for a new page (owner, 29-12-2026), so the list may not name one that is gone."""
    listed = make_design.website_section().split("### The website's designs to use again")[1].split("###")[0]
    places = re.findall(r"\| `(\w+)\(\)` in `(\w+\.py)` \|", listed)
    assert {name for name, _ in places} >= {"run_lines", "peaks", "ring", "panel", "scene_card"}
    code = make_design.ROOT / "dev/website/nexus_website"
    for name, module in places:
        assert f"\ndef {name}(" in (code / module).read_text(encoding="utf-8"), f"{module} has no {name}()"
    report = (make_design.ROOT / "dev/website/results/benchmark-2026-12.html").read_text(encoding="utf-8")
    for name in ("duel", "gauge", "beam"):
        assert f"`.{name}`" in listed and f"\n.{name} {{" in report


def test_check_lists_changed_and_unused_samples(tmp_path):
    folder = tmp_path / make_design.COLORS
    folder.mkdir(parents=True)
    (folder / "block-123456.svg").write_text("old", encoding="utf-8")
    (tmp_path / "DESIGN.md").write_text("# Design\n", encoding="utf-8")
    changed, stale = make_design.differences({"DESIGN.md": "# Design, new\n"}, tmp_path)
    assert changed == ["DESIGN.md"] and stale == [f"{make_design.COLORS}/block-123456.svg"]
