#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write DESIGN.md: every color of the suite, where it is defined and what it is for:

    python3 tools/make_design.py            # write DESIGN.md and its samples in design/colors/
    python3 tools/make_design.py --check    # only list what is out of date; exit 1 when anything is

A text color shows a sample sentence, any other color a block, each an SVG in design/colors/; a sample no
color uses any more is removed. The listing is the data below: change it here and run the script, not DESIGN.md
itself. The wiki's and the website's stylesheets are compared with their listings (STYLESHEETS): a color in the
stylesheet that the listing lacks, or a listed color the stylesheet no longer has, is reported by --check and by
tools/tests."""

from __future__ import annotations

import argparse
import re
import sys
import textwrap
from pathlib import Path

import design_icons                    # DESIGN.md's Icons, read from the repository

S = ("The BC250 Windows Suite: tools for the AMD BC-250 running Windows, each one a tile in the portal, built the "
     "same way, in the same colors, and released together.")
ROOT = Path(__file__).resolve().parent.parent
SPDX = "<!-- SPDX-License-Identifier: GPL-3.0-or-later -->\n"   # every file opens with it (tools/tests/test_spdx.py)
COLORS = "design/colors"                # beside DESIGN.md (owner, 28-10-2026)
DARK, LIGHT = "#22262a", "#eceef0"      # the backdrops: Gunmetal's and Silver's fields
FILES: dict[str, str] = {}              # what build() writes: path in the checkout -> text


def luminance(hex_):
    def channel(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(hex_[i:i + 2]) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def write(name, svg):
    FILES[f"{COLORS}/{name}"] = svg
    return f"{COLORS}/{name}"


def text_svg(hex_):
    backdrop = DARK if contrast(hex_, DARK) >= contrast(hex_, LIGHT) else LIGHT
    lines = textwrap.wrap(S, 74)
    width, height = 600, 16 + 20 * len(lines)
    spans = "".join(f'<tspan x="12" dy="{20 if i else 0}">{line}</tspan>' for i, line in enumerate(lines))
    return write(f"text-{hex_[1:]}.svg",
                 SPDX + f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                 f'viewBox="0 0 {width} {height}">\n'
                 f'  <rect width="{width}" height="{height}" rx="6" fill="{backdrop}"/>\n'
                 f'  <text x="12" y="25" fill="{hex_}" font-family="Inter, Segoe UI, Helvetica, Arial, sans-serif" '
                 f'font-size="14">{spans}</text>\n'
                 f'</svg>\n')


def block_svg(hex_):
    colour, alpha = hex_[:7], int(hex_[7:9], 16) / 255 if len(hex_) == 9 else None
    fill = f'<rect width="64" height="24" fill="{colour}"/>'
    checker = ""
    if alpha is not None:       # a translucent color over a checkerboard, so its opacity shows
        checker = ('  <defs><pattern id="c" width="8" height="8" patternUnits="userSpaceOnUse">'
                   '<rect width="8" height="8" fill="#ffffff"/><rect width="4" height="4" fill="#c4c8cd"/>'
                   '<rect x="4" y="4" width="4" height="4" fill="#c4c8cd"/></pattern></defs>\n'
                   '  <rect width="64" height="24" fill="url(#c)"/>\n')
        fill = f'<rect width="64" height="24" fill="{colour}" fill-opacity="{alpha:.3f}"/>'
    return write(f"block-{hex_[1:]}.svg",
                 SPDX + '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="24" viewBox="0 0 64 24">\n'
                 f'{checker}  {fill}\n'
                 '  <rect x="0.5" y="0.5" width="63" height="23" fill="none" stroke="#808080" stroke-opacity="0.5"/>\n'
                 '</svg>\n')


def text(rows):
    out = []
    for hex_, use in rows:
        out.append(f"- `{hex_}` {use}\n\n  ![Sample text in {hex_}]({text_svg(hex_)})\n")
    return "\n".join(out)


def blocks(rows):
    out = ["| Color | Hex | Used for |", "| --- | --- | --- |"]
    for hex_, use in rows:
        out.append(f"| ![{hex_}]({block_svg(hex_)}) | `{hex_}` | {use} |")
    return "\n".join(out) + "\n"


THEMES = [
    ("Portable (dark, the default)",
     [("#c0c0c0", "Text on every surface, silver as in CU Unlock, in the apps and the portal."),
      ("#606060", "Muted text: hints, placeholders and disabled buttons. It mixes the text and window colors."),
      ("#141414", "Text on the accent (selected rows and items)."),
      ("#f5a524", "Links.")],
     [("#000000", "Window and dialog background, and the selected tab. Black, as in CU Unlock."),
      ("#1d1e22", "Text fields, lists, tables, tooltips, progress bars and scroll bars. It is also the bottom of the "
                  "sheen on the portal's pills."),
      ("#292b31", "Every other row of a list or table. It is also the top of the sheen on the portal's pills."),
      ("#1a1a1a", "The apps' pills and buttons, top of their sheen, as in CU Unlock. Scroll bar handles use it too."),
      ("#0a0a0a", "The apps' pills and buttons, bottom of their sheen."),
      ("#222222", "Palette light, the apps' button face 30 % lighter."),
      ("#000000", "The apps' menus, a right-click menu too."),
      ("#333333", "A menu's edge and a round symbol's ring."),
      ("#35383f", "Borders and shadows."),
      ("#f5a524", "Amber, the accent: selection, progress. The theme has no outline of its own, so the amber is "
                  "also the border under the mouse, with the focus and of the chosen tab or item.")]),
    ("Gunmetal (dark)",
     [("#c0c0c0", "Text on every surface, silver as in CU Unlock, in the apps and the portal."),
      ("#606060", "Muted text: hints, placeholders and disabled buttons."),
      ("#ffffff", "Text on the accent (selected rows and items)."),
      ("#7e97ad", "Links.")],
     [("#000000", "Window and dialog background, and the selected tab. Black, as in CU Unlock."),
      ("#22262a", "Text fields, lists, tables, tooltips, progress bars and scroll bars."),
      ("#292d32", "Every other row of a list or table."),
      ("#1a1a1a", "The apps' pills and buttons, top of their sheen, as in CU Unlock. Scroll bar handles use it too."),
      ("#0a0a0a", "The apps' pills and buttons, bottom of their sheen."),
      ("#4a5058", "The portal's pills and buttons, top of their sheen."),
      ("#3b4048", "The portal's pills and buttons, bottom of their sheen."),
      ("#222222", "Palette light, the apps' button face 30 % lighter."),
      ("#000000", "The apps' menus, a right-click menu too."),
      ("#333333", "A menu's edge and a round symbol's ring."),
      ("#14171a", "Borders and shadows."),
      ("#7e97ad", "Accent: selection, progress."),
      ("#c0c4c9", "Silver outline: the border under the mouse, with the focus and of the chosen tab or item "
                  "(owner, 05-11-2026).")]),
    ("Gunmetal Waves (dark)", [],
     [("#6a1b9a", "Three of the six wave lines and their glow, the logo's purple, drawn 90 % transparent."),
      ("#aa2bf6", "The bright line in the middle of a purple wave line, the purple 60 % lighter."),
      ("#ef6c00", "The other three wave lines and their glow, the suite's orange, drawn 90 % transparent."),
      ("#ffb97f", "The bright line in the middle of an orange wave line, the orange 60 % lighter.")],
     "Gunmetal's colors, with six slow wave lines behind the portal's main view (owner, 14-12-2026). The portal "
     "shows them only without a wallpaper. The apps look as in Gunmetal. The lines and their glow are `WAVES` in "
     "`core/bc250_core/theme.py`."),
    ("Gunmetal's particles", [],
     [("#ffd9b0", "The hot center of a falling particle's head."),
      ("#ffb97f", "The head's glow around that center."),
      ("#ef6c00", "The head's outer glow and the start of its tail, the suite's orange."),
      ("#5a3a2a", "The end of the tail, where the smoke turns gray-brown and fades.")],
     "The small orange particles that fall behind the portal's main view, with a tail of smoke (owner, "
     "14-12-2026). The **Particles** pill turns them on, in Gunmetal alone and only without a wallpaper. They are "
     "`PARTICLES` in `core/bc250_core/theme.py`."),
    ("Gunmetal's drifting particles", [],
     [("#ffd9b0", "The hot center of a small particle."),
      ("#ffb97f", "The glow around that center, and the middle of a big particle."),
      ("#ef6c00", "The outer glow of every particle, the suite's orange.")],
     "The orange particles in eight sizes that drift behind the portal's main view and follow the controller's "
     "motion (owner, 16-12-2026). Their radius goes from 1.6 to 30 px. The **Particles II** pill turns them on, in "
     "Gunmetal alone and only without a wallpaper. They are `DRIFT` in `core/bc250_core/theme.py`."),
    ("Silver (light)",
     [("#1e2226", "Text on every surface."),
      ("#7a7d81", "Muted text: versions, hints, placeholders and disabled buttons."),
      ("#ffffff", "Text on the accent."),
      ("#5f7f9c", "Links.")],
     [("#d5d8dc", "Window and dialog background, and the selected tab."),
      ("#eceef0", "Text fields, lists, tables, tooltips, progress bars and scroll bars."),
      ("#e2e5e8", "Every other row of a list or table."),
      ("#eef0f2", "Button face, top of its sheen. Scroll bar handles use it too."),
      ("#c4c8cd", "Button face, bottom of its sheen."),
      ("#ffffff", "Palette light, the button face 30 % lighter."),
      ("#8d9298", "Borders and shadows."),
      ("#5f7f9c", "Accent: selection, progress."),
      ("#7d8389", "Silver outline, darker on the light theme. It colors the border under the mouse, the border "
                  "with the focus and the border of the chosen tab or item.")]),
    ("Warm (dark)",
     [("#c0c0c0", "Text on every surface, silver as in CU Unlock, in the apps and the portal."),
      ("#606060", "Muted text: hints, placeholders and disabled buttons."),
      ("#1b1a18", "Text on the accent."),
      ("#b59a6e", "Links.")],
     [("#000000", "Window and dialog background, and the selected tab. Black, as in CU Unlock."),
      ("#292826", "Text fields, lists, tables, tooltips, progress bars and scroll bars."),
      ("#302e2b", "Every other row of a list or table."),
      ("#1a1a1a", "The apps' pills and buttons, top of their sheen, as in CU Unlock. Scroll bar handles use it too."),
      ("#0a0a0a", "The apps' pills and buttons, bottom of their sheen."),
      ("#57534d", "The portal's pills and buttons, top of their sheen."),
      ("#45423d", "The portal's pills and buttons, bottom of their sheen."),
      ("#222222", "Palette light, the apps' button face 30 % lighter."),
      ("#000000", "The apps' menus, a right-click menu too."),
      ("#333333", "A menu's edge and a round symbol's ring."),
      ("#181716", "Borders and shadows."),
      ("#b59a6e", "Accent: selection, progress."),
      ("#c0c4c9", "Silver outline: the border under the mouse, with the focus and of the chosen tab or item "
                  "(owner, 05-11-2026).")]),
]

STATE_TEXT = [
    ("#2e7d32", "Green: Passed, a valid entry."),
    ("#ef6c00", "Orange: Failed, errors and problems in every app and the portal. There is no red (owner, "
                "05-12-2026)."),
    ("#ffffff", "Bright text, the palette's BrightText. It is also the text on the state colors."),
]
STATE_BLOCKS = [
    ("#2e7d32", "Green, ok. It colors a state's edge or dot."),
    ("#ef6c00", "Orange, warn. The portal's banners have it too."),
    ("#ef6c00", "Orange, bad too: `RED` in `theme.py` is this orange."),
    ("#1565c0", "Blue, info."),
    ("#3a3f4b", "Gray, neutral."),
    ("#6a1b9a", "Purple, a color core offers for the edge of a box."),
    ("#fdd835", "Yellow, running: never confused with a failed (orange) state."),
    ("#ef6c00", "Active: a toggle button of core while its state is on."),
    ("#f57c00", "Active, under the pointer."),
    ("#1d4f91", "Steam artwork: the accent when an icon gives no bright color."),
]

WIKI_TEXT = [
    ("#ffffff", "Text in the header, hero, cards and footer. It also colors table headings and the buttons on the "
                "dark and raised sections."),
    ("#f5f4f0", "Text on the main color."),
    ("#a5a5ab", "Suite mist: card text and footer links. It is also the dimmed text on the main color, for the search "
                "field's hint."),
    ("#f5a524", "Suite soft, the amber. It colors links, page icons, the icons on the home page's cards, footer "
                "column headings and a plain button on the page."),
    ("#141414", "Text on the amber, in the stage pill, the Download button and what is under the pointer."),
    ("#2a2622", "Suite deep: a button's text on hover in the dark and raised sections."),
]
WIKI_BLOCKS = [
    ("#3a322a", "Suite primary, the raised surface: Material's primary color, table headings and the Get started "
                "section."),
    ("#f5a524", "Suite secondary, the amber. It colors the accent, the stage pill and the Download button. The accent "
                "shows as hover rings on linked images. It is also the lighter main color."),
    ("#cd8b22", "The darker amber, as the darker main color."),
    ("#f5a5241a", "The amber at 10 %, behind what is under the pointer."),
    ("#f5a52440", "The amber glow under the pictures at the top of the home page (25 %)."),
    ("#2a2622", "Suite deep: header and tabs, the hero's top."),
    ("#262220", "Suite surface: the home page's dark section, a step lighter than the page."),
    ("#1c1a17", "Suite ink, warm graphite, for the page background and the home page's footer."),
    ("#00000073", "The shadow under the board and the controller at the top of the home page (45 %)."),
    ("#ffffff", "Button background on hover in the dark and raised sections."),
    ("#ffffff1f", "Behind a link in the header under the pointer (12 %)."),
    ("#00000040", "The shadow under a button under the pointer (25 %)."),
    ("#00000059", "The strip with the notice at the bottom of the home page's footer (35 %)."),
]

NEXUS_APP_TEXT = [
    ("#c0c0c0", "Silver: the text, the title, the boxes' values and captions, the buttons, the tabs and the fields."),
    ("#010101", "Ink: text on the teal accent (a selected row)."),
]
NEXUS_APP_BLOCKS = [
    ("#010101", "Ink: the window, the header, the dialogs and every other row of a table. It is also the bottom of the "
                "sheen on a button or a box."),
    ("#0f0f0f", "Main color: the fields, lists and tables. It is also the top of the sheen on a button or a box."),
    ("#17b6a7", "Teal, the accent. It colors the selection and the outline of a selected cell or a focused field. "
                "A button or pill under the pointer takes it too. So do the main actions, such as **Commit**, "
                "**Start new release** and **Retract**, and the progress bar."),
    ("#80808066", "Dimmed silver at 40 %. It colors the borders of the fields, boxes, tabs and buttons, and a box's "
                  "neutral edge."),
]
RULES = """## The rules

A few colors, used the same way everywhere, make a design recognizable. A palette that holds every color does not. The
suite and the development apps each have their own design. Neither design carries over to the other.

### BC250 Windows Suite

- **The identity** is the Windows design. The window is black, `#000000`, and the cards are a step lighter. There is
  one amber, `#f5a524`. The wiki has the same amber, on a warm graphite page. The font is Inter, with heavy titles.
  Every app has the icon of its category.
- **The themes** come from `core/bc250_core/theme.py`. The user chooses Portable, Gunmetal, Gunmetal Waves, Silver or
  Warm. Portable is the default. The windows of the portal and Win BIOS Reader take the chosen theme. The
  window of every other app has the black design of `core/bc250_core/gaming.py`, whatever the theme.
- **A theme** gives the surfaces, text and accent below. A control shows a border under the mouse, with the focus and
  when it is chosen. In Portable that border is the amber. In the other themes it is silver, never the accent (owner,
  05-11-2026). The thin border of every tooltip is the same color. An app adds no surface or text color of its own.
- **One state family** is the same in every theme. A state is an edge or a dot on the theme's surface. The family
  has these colors:
  - green `#2e7d32` for ok
  - orange `#ef6c00` for warn
  - orange `#ef6c00` for bad too, since there is no red (owner, 05-12-2026)
  - blue `#1565c0` for info
  - yellow `#fdd835` for running
  - gray `#3a3f4b` for neutral

  A header box or pill in the neutral state shows the blue as its edge (owner, 26-10-2026). It never shows the
  theme's dark edge color. The portal's pills are the exception (owner, 01-11-2026). They are rounded rectangles in
  rows. They take the theme's window color at 59 %, so the wallpaper shows through. An active pill is solid and has a
  frame in the theme's outline color. A toggled-on state is the orange, and `#f57c00` under the pointer.
- **No long text in a window.** A hint under a control is core's `hint_label`, with one or two short lines. A longer
  explanation goes behind core's `InfoButton`, which opens the text on a click, with a link to the wiki.
  `tools/text_check.py` lists every hint that is too long.
- **A title is one line** (owner, 22-12-2026). The name of an app or a quickfix fits on one line of its tile in the
  portal. `portal/tests/test_titles.py` fails on a longer one.
- **Text in a state color sits on a dark surface** in a lighter tint of the same hue. The state colors themselves
  read poorly there. The log in Win Board Test uses these tints from Material:
  - orange 300, `#ffb74d`, for errors too
  - green 300, `#81c784`
  - blue 300, `#64b5f6`
  - purple 200, `#ce93d8`
- **Brand and hardware colors stay what they are.** These are:
  - PlayStation's face-button colors in Win Controller Manager
  - the pure colors of the light bar in Win Controller Manager
  - a game's own artwork
  - the red `#c62828` of a real LED, `LED_RED` in `theme.py`
- **Anything else is a deviation.** Color families below says where each one is and why. A new color goes into the
  family it belongs to, or it needs a reason here.

### The development apps

- **Nexus's design** is near-black ink `#010101`, silver text `#c0c0c0` and one teal `#17b6a7`. The teal is the
  icon's, and it colors every link, title and icon. There is no other color. A Nexus app takes Nexus's design (owner,
  26-10-2026). The font is Inter, with heavy titles.
- **The apps in `dev/`** have this design in their windows, and the Nexus icon. Nexus Release Tool is one of them.
  Their design comes from core's `nexus.py`, a theme for core's widgets. An app sets it with
  `create_app(theme=NEXUS)`. The theme has ink surfaces, silver text and the teal accent.
- **Their states**, such as the working tree and a build, use the apps' state family, since a build passes or fails
  there too. A failure stays red, `#c62828`, Nexus's own `RED` in `nexus.py`. Their info and refresh symbols stay
  filled in the teal.
"""

# The hues of the BC250 Windows Suite: every tint in use, what it is and why. kind: family, tint, brand, hardware,
# deviation. A deviation is a second color for a job the family already has a color for.
FAMILIES = [
    ("Amber", [
        ("#f5a524", "family", "The suite's accent: selection, focus and the main action. It is also the wiki's "
                              "link color."),
        ("#cd8b22", "family", "The darker amber, in the wiki."),
    ]),
    ("Red", [
        ("#c62828", "family", "Nexus's failure color, `RED` in `nexus.py`, in the development apps. The apps and "
                              "the portal have no red. Only a real LED's red has it too, `LED_RED`."),
        ("#e8505b", "brand", "PlayStation's circle, for Win Controller Manager's circle button."),
        ("#ff2020", "hardware", "The light bar's red."),
    ]),
    ("Orange and yellow", [
        ("#ef6c00", "family", "Warn and bad: failed, an error or a problem. A toggle button while its state is on "
                              "uses it too."),
        ("#f57c00", "family", "A toggle button that is on, under the pointer."),
        ("#fdd835", "family", "Running."),
        ("#ffb74d", "tint", "Orange text on a dark surface. Win Board Test's log uses it for warnings and errors."),
        ("#ff9833", "tint", "The words and lines of what is slower in Win Game Benchmark."),
        ("#d28e05", "deviation", "Windows' bars and line in Win Game Benchmark, a darker amber that a color-blind "
                                 "person can tell from Bazzite's purple."),
        ("#ffb97f", "line", "The bright line in the middle of Gunmetal Waves' orange lines, the orange 60 % lighter."),
        ("#ffd9b0", "line", "The hot center of the particles in Gunmetal."),
    ]),
    ("Green", [
        ("#2e7d32", "family", "Ok: passed and valid."),
        ("#81c784", "tint", "Green text on a dark surface. Win Board Test's log uses it for success."),
        ("#66bb6a", "tint", "The words and lines of what is faster in Win Game Benchmark."),
        ("#3dbf9c", "brand", "PlayStation's triangle, for Win Controller Manager's triangle button."),
        ("#10d040", "hardware", "The light bar's green."),
    ]),
    ("Blue", [
        ("#1565c0", "family", "Info. A header box or pill in the neutral state has it as its edge."),
        ("#64b5f6", "tint", "Blue text on a dark surface, for the info lines of Win Board Test's log."),
        ("#6f9fe8", "brand", "PlayStation's cross, for Win Controller Manager's cross button. The square is "
                             "`#e48fc0`."),
        ("#1f3e9c", "brand", "Win BIOS Reader's bar and selection, with `#0b2a8a` and `#10205a`. Together they look "
                             "like a classic BIOS screen."),
        ("#0050ff", "hardware", "The light bar's blue, the default."),
        ("#1d4f91", "brand", "The accent of Steam artwork drawn from an icon, when the icon gives no bright color."),
    ]),
    ("Purple", [
        ("#6a1b9a", "family", "A color core offers for the edge of a box."),
        ("#ce93d8", "tint", "Purple text on a dark surface, for the hints in Win Board Test's log."),
        ("#ba68c8", "deviation", "Bazzite's bars and line in Win Game Benchmark, a purple light enough for the dark "
                                 "window."),
        ("#a020f0", "hardware", "The light bar's purple."),
        ("#aa2bf6", "line", "The bright line in the middle of Gunmetal Waves' purple lines, the purple 60 % lighter."),
    ]),
]
KINDS = {"family": "the family", "tint": "text tint", "line": "line tint", "brand": "brand or icon",
         "hardware": "hardware", "deviation": "deviation"}


def families() -> str:
    out = ["## Color families", "",
           "This part lists every tint of each hue in the BC250 Windows Suite, and why it is there. The **Kind** "
           "column says what a tint is:", "",
           "- *the family* is the suite's state color",
           "- *text tint* is its lighter tint for text on a dark surface",
           "- *line tint* is its lighter tint for the bright middle of a glowing line or particle",
           "- *brand or icon* is a color that belongs to something else, such as PlayStation, a ported tool or an icon",
           "- *hardware* is a color the device shows",
           "- *deviation* is a second color for a job the family already has a color for", "",
           "Two tints are deviations, the colors of Windows and Bazzite in Win Game Benchmark. All others were "
           "unified on 26-10-2026.", ""]
    for hue, rows in FAMILIES:
        out += [f"### {hue}", "", "| Color | Hex | Kind | Where and why |", "| --- | --- | --- | --- |"]
        for hex_, kind, use in rows:
            out.append(f"| ![{hex_}]({block_svg(hex_)}) | `{hex_}` | {KINDS[kind]} | {use} |")
        out.append("")
    return "\n".join(out)


WEBSITE = "dev/website/nexus_website/article.css"   # the website's stylesheet, compared with its listing too
WEBSITE_TEXT = [
    ("#f3f6ff", "Headings, numbers, links and the open page in the menu bar."),
    ("#ffffff", "A link and a button under the pointer, the blue button's text, the hover tip and the end of a bar."),
    ("#b9c1d4", "Running text."),
    ("#8791a8", "Captions, the menu bar and the small words over a part."),
    ("#c0c0c0", "Silver: the license and the disclaimer, on every page (owner, 25-12-2026)."),
    ("#4a5570", "A result that is still to come. It is also the dashed 100% line, and a version without a "
                "result for a game."),
]
WEBSITE_BLOCKS = [
    ("#05060a", "Page background, near-black."),
    ("#1c2130", "The edge of a box and the line between two parts."),
    ("#1e9bff", "Windows' blue: the main button, marks, the open page's line and Windows in every result."),
    ("#ff5a00", "Bazzite's orange: Bazzite in every result and the orange words of the headline."),
    ("#ef6c00", "Changes the board: the portal's orange."),
    ("#2a3245", "The edge of a button."),
    ("#2f3850", "The edge of a box under the pointer."),
    ("#222a3d", "The floor under the run lines."),
    ("#141925", "The lines of a graph's grid."),
    ("#10131d", "The track behind a bar."),
    ("#0b0d14", "The band with the safety notice."),
    ("#0d1018", "The hover tip."),
    ("#323a50", "The hover tip's edge."),
    ("#05060ab2", "Behind the play symbol on the video (70 %)."),
    ("#00000099", "The shadow under a picture (60 %)."),
    ("#ffffff05", "A box (2 %)."),
    ("#ffffff06", "An app's card (2.5 %)."),
    ("#ffffff08", "A box in the And more part, and a step of Get it (3 %)."),
    ("#ffffff0f", "A button under the pointer (6 %)."),
    ("#ff5a0014", "The orange glow behind the title and the And more part (8 %)."),
    ("#1e9bff12", "The box with the line on what comes next (7 %)."),
    ("#1e9bff59", "That box's edge (35 %)."),
    ("#1e9bff4c", "The blue glow behind the large ring of Scores (30 %)."),
    ("#2ebd8a", "The green glow behind Geekbench's part on Scores (10 %)."),
    ("#1e9bff1a", "The blue glow behind a part (10 %)."),
    ("#1e9bff1f", "The blue glow around a picture (12 %)."),
    ("#1e9bff26", "The glow of a box under the pointer (15 %)."),
    ("#1e9bff29", "The blue glow behind the title (16 %)."),
    ("#1e9bff2e", "The glow of an app's card under the pointer (18 %)."),
    ("#1e9bff80", "The glow of the main button (50 %)."),
    ("#1e9bffb2", "The glow of the play symbol (70 %)."),
    ("#1e9bffcc", "The glow of the main button under the pointer (80 %)."),
]
# The colors the trend page's code draws with (dev/website/nexus_website/trend.py, scores.py and peaks.py)
WEBSITE_GRAPHS = [
    ("#2bb88c", "The first game."),
    ("#b8891a", "The second game."),
    ("#a77bdb", "The third game."),
    ("#cfe9ff", "The ring of a point in Home's small graph."),
    ("#9fd4ff", "The bright middle of a run line."),
    ("#a77bdb", "A Radeon card on Scores."),
    ("#2bb88c", "A GeForce card on Scores."),
    ("#ff9d1e", "The time of a shader on Scores."),
    ("#2ebd8a", "A peak: better than the line."),
    ("#4fe3ae", "A peak's edge and its words."),
    ("#ff5a00", "A valley: worse than the line."),
    ("#ff8a45", "A valley's edge and its words."),
    ("#1e9bff", "The line of the peaks, where nothing changed."),
]
# The website's font sizes, read from its stylesheet: the selector and what it is
WEBSITE_SIZES = [
    ("body", "Running text"),
    (".site .name", "The suite's name in the menu bar"),
    (".site a", "The menu bar's links"),
    (".slogan", "The slogan over Home's title"),
    (".hero--trend .slogan", "The slogan over the title of Driver trends"),
    (".hero h1", "Home's title"),
    (".trend h1", "The trend page's title"),
    (".hero__claim", "The words under Home's title"),
    ("section h2", "The title of a part"),
    (".kicker", "The small words over a part"),
    (".tile b", "The large number in a box"),
    (".tile .game", "A game's frame rate in a box"),
    (".tile small", "The caption in a box"),
    (".level b", "The card at the top of Scores"),
    (".ring .big", "The number in a ring on Scores"),
    (".rival h3", "A graphics card's name on Scores"),
    (".under h3", "A test's name on Scores"),
    (".geekbench h2", "Geekbench's name on Scores"),
    (".total b", "Geekbench's total score on Scores"),
    (".peaks .change", "The percentage at a peak or a valley"),
    (".legal, .legal h4", "The license and the disclaimer on Home"),
    (".sitefoot p", "The line with the license and the disclaimer on the other pages"),
]
WEBSITE_RULES = """The website of the BC250 Windows Suite has the look of the benchmark report. Its stylesheet is
`dev/website/nexus_website/article.css`. The page is near-black, with one blue for Windows and one orange for Bazzite,
and both glow. The font is Saira, in `dev/website/nexus_website/fonts/`. Titles are wide and heavy.
The report keeps its own style inside its file, with the same colors and font.

These parts are the same on every page:

- The menu bar is on top, with the suite's name at the left. The open page has a blue line under it.
- A box has a thin edge, corners of 18 px and a black that is a step lighter than the page.
- A game has one color, in every graph and bar.
- The runs are lines behind each other, from the games' own frame times.

These are the owner's decisions:

- The website gives no counts of apps, categories or quickfixes, as they go out of date (25-12-2026). Home has the lines
  "A Smart Ecosystem." in their place.
- A slogan is a row of short lines, each with an exclamation mark.
- The license and the disclaimer are silver and smaller than the other text (25-12-2026). Home has them in full. The
  other pages end with one line that links to them.
- On Driver trends, the title's second line starts one letter to the right. The newest driver is on top, with the
  others under it (25-12-2026).
- The page Driver trends has the start and the 10 newest versions. It keeps every result of those versions.
- "Powered by" with the Nagi logo is on this website only. On Driver trends it is in a box as high as the title's first
  line.
- Scores opens with the board's 3DMark score in a large ring, with a ring for each known graphics card under it
  (28-12-2026). A ring is three quarters of a circle, with lit segments, a glow and a white needle.
- Scores is on the website only when every number on it was measured (28-12-2026).
- Geekbench has a part of its own on Scores, with its total score and its tests as peaks (29-12-2026). The line is the
  total score at first, which shows what the board is good at. With a newer driver, the line is our start.
- Every benchmark runs six times (29-12-2026). The first run warms up and does not count. The result is the average of
  the other five. The lowest and the highest run are beside a score, as no single run is the truth.
- Home's license and disclaimer also have a part about the website and its design (29-12-2026).
- The name of a game says when it is a trial version, such as Far Cry 6 [Trial version].

### The website's designs to use again

A new page takes its drawings from this list (owner, 29-12-2026). Pick the one that fits what the numbers say. They have
this in common:

- Strong colors that glow on near-black
- Large numbers
- A drawing that shows good or bad at a glance

A plain list of bars alone looks dead.

| Design | What it looks like | Use it for | Where it is |
| --- | --- | --- | --- |
| The run lines | A landscape of glowing lines behind each other, one for each run. They rise one after the other. | The top of a page, from real frame times | `run_lines()` in `trend.py` |
| The peaks | Green mountains above a glowing line, orange valleys below it, with the percentage at each. The same landscape stands behind it three times. | Up to about eleven results that go up or down | `peaks()` in `peaks.py` |
| The ring | Three quarters of a circle in lit segments, with a glow, a white needle and the number in the middle. Marks beside it show other values. | One score against a maximum, large or small | `ring()` in `scores.py` |
| The duel | Two rings in each other, one for each system, with the lead in the middle and both numbers under it. | Two systems against each other in one game | `.duel` and `.gauge` in the report |
| The beams | A glowing bar for each system, with a white mark for every run on it. | The details under a duel | `.beam` in the report |
| The graph of versions | A thick glowing line with a dot for each version, the newest one white, and 100% dashed. | One game or an average over driver versions | `panel()` in `trend.py` |
| The picture card | A picture on top, with the name, the number and a small ring under it. | A test or a game that has a picture of its own | `scene_card()` in `scores.py` |
| The wide picture | A ring at the left and an explanation at the right, over a dark picture as wide as the page. | One thing that needs words | `shader_part()` in `scores.py` |
| The large number | A title in two colors at the left and a huge glowing number at the right. | The start of a part with one total score | `geekbench_part()` in `scores.py` |
| The boxes | Three boxes beside each other, each with a large number and a few words. | Results of one version in short | `tiles()` in `trend.py` |

The code is in `dev/website/nexus_website/`. The report is `dev/website/results/benchmark-2026-12.html`, with its style at
the top of the file. Under every drawing goes a line that says what you see and what is better.
"""

# A stylesheet and the listing of its colors, the wiki's and the website's: the two must name the same colors.
STYLESHEETS = {
    "docs/stylesheets/suite.css": (WIKI_TEXT, WIKI_BLOCKS),
    WEBSITE: (WEBSITE_TEXT, WEBSITE_BLOCKS),
}

OTHER_TEXT = [
    ("#c0c0c0", "Portal: the line of keys under the Portal Tour's video, on black."),
    ("#1b1b1b", "A note on a state color in Nexus Release Tool."),
    ("#8a8a8a", "The text of the disabled **Record** button in Nexus Release Tool."),
    ("#2e7d32", "Installer Tests: passed."),
    ("#0b2a8a", "The screen's text in Win BIOS Reader."),
    ("#10205a", "Subtitles in Win BIOS Reader."),
    ("#ffffff", "Tabs, crumbs, the legend and the selection in Win BIOS Reader."),
    ("#6e6e6e", "Hidden items in Win BIOS Reader."),
    ("#7d7d8c", "Locked items in Win BIOS Reader."),
]
OTHER_BLOCKS = [
    ("#04060c", "Portal: the intro's backdrop, `PORTAL_COLORS.intro_backdrop`."),
    ("#1b1b1b", "Portal: the outline of the update badge on a tile, `PORTAL_COLORS.mark_edge`."),
    ("#000000", "Portal: around the Portal Tour's video and behind its line of keys, `PORTAL_COLORS.tour_backdrop`."),
    ("#80808028", "Portal: a category tab on hover (16 %), `PORTAL_COLORS.tab_hover`."),
    ("#1f3e9c", "Win BIOS Reader: the bar and the selection."),
    ("#c6c6c6", "Win BIOS Reader: the screen."),
    ("#3dbf9c", "Win Controller Manager: the triangle button."),
    ("#e8505b", "Win Controller Manager: the circle button."),
    ("#6f9fe8", "Win Controller Manager: the cross button."),
    ("#e48fc0", "Win Controller Manager: the square button."),
    ("#0050ff", "Win Controller Manager: the light bar's blue, the default."),
    ("#ff2020", "Win Controller Manager: the light bar's red."),
    ("#10d040", "Win Controller Manager: the light bar's green."),
    ("#a020f0", "Win Controller Manager: the light bar's purple."),
    ("#ffffff", "Win Controller Manager: the light bar's white."),
    ("#2b2f34", "The window of Gunmetal and Gunmetal Waves before 04-12-2026, `GRAY_WINDOW`, for an app that keeps it."),
    ("#35332f", "The window of Warm before 04-12-2026, `GRAY_WINDOW`."),
]

# Win Board Test: the lines of the log.
CHECK_TEXT = [
    ("#81c784", "Success."),
    ("#64b5f6", "Info."),
    ("#ffb74d", "A warning or an error. There is no red (owner, 05-12-2026)."),
    ("#ce93d8", "A hint."),
    ("#90a4ae", "A note."),
    ("#ffffff", "A heading."),
]

# Win Game Benchmark: the bars on the page Driver, the two systems' bars and lines, and the drawing of peaks and valleys.
BENCHMARK_TEXT = [
    ("#66bb6a", "Words and lines of what is faster."),
    ("#ff9833", "Words and lines of what is slower."),
]
BENCHMARK_BLOCKS = [
    ("#ef6c00", "The bar of a part or a game that is slower."),
    ("#43a047", "The bar of a part or a game that is faster."),
    ("#6b6b6b", "The bar of what stayed the same, and the line of the driver compared with."),
    ("#ba68c8", "Bazzite's bars and line."),
    ("#d28e05", "Windows' bars and line."),
    ("#9a9a9a", "The middle of the peaks' line, where nothing changed."),
]

# Win PlayStation Quiz: the full-screen design with the suite's amber, and these on top of it.
QUIZ_TEXT = [
    ("#ffd700", "Gold: a perfect round and gold stars."),
    ("#c0c0c0", "Silver stars."),
    ("#cd7f32", "Bronze stars."),
]
QUIZ_BLOCKS = [
    ("#ef6c00", "The frame of a wrong answer, and the time when little is left."),
    ("#2e7d32", "The frame of the right answer."),
]

# Logwatch Manager: the full-screen design with the suite's amber, and these on top of it.
LOGWATCH_TEXT = [
    ("#ef6c00", "The word ERROR, and the line of a message on top of the portal."),
    ("#f5a524", "The word WARNING, and the words you searched for in a line."),
    ("#909090", "The word INFO, and the edge of a dashboard box that counts nothing or says that the service is off."),
    ("#000000", "The word CRITICAL, on orange."),
    ("#c4c4c4", "The small words of the dashboard, which read on a picture too."),
]
LOGWATCH_BLOCKS = [
    ("#ef6c00", "The badge behind the word CRITICAL, and the edge of a box that counts CRITICAL or ERROR."),
    ("#000000", "The dashboard, at 59 %, and the boxes on it, at 43 %."),
    ("#0a0a0a", "The search field."),
    ("#f5a524", "The edge and the sign of a message on top of the portal, which stands on black."),
    ("#555555", "The dashboard's round edge, when it does not fill the screen."),
]

GAMING_TEXT = [
    ("#c0c0c0", "Silver, every text in the game managers. It is also the info symbol's sign and text."),
    ("#141414", "Text on the amber, on the main button, the table header and the chosen tab."),
]
GAMING_BLOCKS = [
    ("#f5a524", "The amber: the main button, a tab's left edge, the chosen tab, the table header and the "
                "selection."),
    ("#ffb640", "The amber under the pointer."),
    ("#c4841d", "The amber while pressed."),
    ("#f5a5241a", "The amber at 10 %, for a button under the pointer and every other table row."),
    ("#f5a52459", "The amber at 35 %, for the outline of the buttons, fields and tables."),
    ("#f5a5244d", "The amber at 30 %, for a table's chosen row."),
    ("#2e7d32", "Green: a state symbol's sign while all is well."),
    ("#ef6c00", "Orange: a state symbol's sign when not all is well, and error text. It takes the place of red."),
    ("#000000", "The game managers' window, whatever the theme, and the round symbols' circle."),
    ("#050505", "The game managers' fields and tables."),
    ("#0c0c0c", "Every other row, as `THEME` sets it. A table in the game managers has the amber at 10 % there instead."),
    ("#1a1a1a", "The top of a pill's sheen in the game managers."),
    ("#0a0a0a", "The bottom of a pill's sheen in the game managers."),
    ("#30281b", "The top of a pill's sheen under the pointer, 10 % amber."),
    ("#221a0d", "The bottom of a pill's sheen under the pointer, 10 % amber."),
    ("#333333", "The game managers' lines and the round symbols' ring."),
    ("#80808080", "A disabled button: gray at 50 %."),
]


def section(title, intro, text_rows, block_rows):
    parts = [f"### {title}\n", intro + "\n" if intro else ""]
    if text_rows:
        parts += ["Text colors:\n", text(text_rows)]
    if block_rows:
        parts += ["Background colors:\n", blocks(block_rows)]
    return "\n".join(p for p in parts if p)


PORTAL_DESIGN = "portal/bc250_portal/design.py"     # the portal's sizes and fonts (owner, 05-12-2026)
# Nexus Dashboard: the portal's Big Picture layout in Nexus's colors (owner, 11-12-2026)
DASHBOARD = """The dashboard has the portal's Big Picture layout in Nexus's colors. It opens fullscreen. Its sizes are the portal's
`design.py`, copied in `dev/dash/nexus_dashboard/bigview.py`. `dev/dash/tests/test_bigview.py` fails when the two
differ. Its tiles are 244 px wide, and as high as what the tiles of the tab show. The icon is 184 px. The title
is 44 px. Minimize and close are the portal's 78 px symbols.

- `#c0c0c0` Silver: the open tab's frame and the line under the header, where the portal has white.
- `#17b6a7` Teal: a tile's or a symbol's frame with the focus, and its fill under the mouse.
- The output box under the tabs is 170 px high, the dashboard's own size."""
THEME_FILE = "core/bc250_core/theme.py"             # PortalColors: the portal's own colors in PORTAL_THEMES
_COLOR = re.compile(r'^    ([a-z_]+): str = "([^"]+)"\s+# (.*)$')
_VALUE = re.compile(r"^([A-Z][A-Z_0-9]*(?:, [A-Z][A-Z_0-9]*)*) = (.+?)(?:\s+# (.*))?$")


def portal_colors(root: Path = ROOT) -> list[str]:
    """The table of the portal's own colors, read from PortalColors in core's theme.py: a row for each with its
    comment."""
    lines = (root / THEME_FILE).read_text(encoding="utf-8").split("class PortalColors:", 1)[1].split("\n\n\n")[0]
    rows = [m.groups() for m in map(_COLOR.match, lines.splitlines()) if m]
    return ["### The portal's own colors", "",
            "Every color of the portal is in `PORTAL_THEMES`. Its own colors are `PORTAL_COLORS`, a `PortalColors` in "
            f"`{THEME_FILE}`, the same in each of its themes. The rest come from the theme.", "",
            "| Name | Color | What it is |", "|---|---|---|", *(f"| `{n}` | `{v}` | {c} |" for n, v, c in rows), ""]


def portal_sizes(root: Path = ROOT) -> str:
    """DESIGN.md's section on the portal's colors, sizes and fonts: its own colors (portal_colors), then its sizes
    and fonts read from its design.py, a table for each of its groups (a comment line of its own), a row for each value
    with its comment."""
    out = ["## The portal's colors, sizes and fonts", "",
           f"The portal's default design is `{PORTAL_DESIGN}`, beside its colors in `PORTAL_THEMES`. A size is in "
           "pixels on a window 1000 pixels high or higher. A lower window draws the view smaller. `Size(full, least)` "
           "is a size at full scale and the least it shrinks to. A share is a part of the screen.", "",
           *portal_colors(root)]
    rows: list[list[str]] = []
    started = False
    for line in (root / PORTAL_DESIGN).read_text(encoding="utf-8").splitlines():
        if line.startswith("# ") and not line.startswith("# SPDX"):
            started = True
            if rows:
                out += ["| Name | Value | What it is |", "|---|---|---|",
                        *(f"| `{n}` | `{v}` | {c} |" for n, v, c in rows), ""]
                rows = []
            out += [f"### {line[2:]}", ""]
        elif started and (match := _VALUE.match(line)):
            rows.append([match[1], match[2], match[3] or ""])
        elif started and rows and line.strip().startswith("# "):
            rows[-1][2] += " " + line.strip()[2:]
    if rows:
        out += ["| Name | Value | What it is |", "|---|---|---|", *(f"| `{n}` | `{v}` | {c} |" for n, v, c in rows), ""]
    return "\n".join(out)


def website_section(root: Path = ROOT) -> str:
    """DESIGN.md's part on the website: its rules, colors and the font sizes as its stylesheet has them now."""
    css = re.sub(r"/\*.*?\*/", "", (root / WEBSITE).read_text(encoding="utf-8"), flags=re.S)
    out = ["## The website\n", WEBSITE_RULES, "### The website's colors\n", "Text colors:\n", text(WEBSITE_TEXT),
           "Background colors, edges and glows:\n", blocks(WEBSITE_BLOCKS), "The graphs' own colors:\n",
           blocks(WEBSITE_GRAPHS), "### The website's font sizes\n", "| What it is | Size | In the stylesheet |", "| --- | --- | --- |"]
    for selector, use in WEBSITE_SIZES:
        rule = re.search(r"^%s\s*\{([^}]*)\}" % re.escape(selector), css, flags=re.M).group(1)
        size = re.search(r"font-size:\s*([^;]+);|font:\s*\d+ (\d+px)", rule)
        out.append(f"| {use} | {size.group(1) or size.group(2)} | `{selector}` |")
    return "\n".join(out) + "\n"


def build() -> dict[str, str]:
    """DESIGN.md and its samples: each path in the checkout with its text."""
    FILES.clear()
    out = [SPDX + """
# Design

This page lists every color of the suite, with its place in the code and its purpose. A text color shows a sample
sentence in that color. Any other color shows a block. These are the surfaces, fills, borders and lines. The samples
are SVG files in `design/colors/`. A text sample sits on a dark or a light backdrop, whichever its color reads on. A
color with an opacity shows over a checkerboard. This page writes it as `#rrggbbaa`, and the Qt code as `#aarrggbb`.
`tools/make_design.py` writes this page. Change the listing there and run it.

The page has five parts:

- The rules say what makes each design recognizable.
- The color families say why each tint of a hue is there.
- The listings after them say what uses each color.
- The next part has the portal's colors, sizes and fonts.
- The last part has the icons.
""", RULES, families(), """## The apps

The theme, the state colors and the style sheets are in `core/bc250_core/theme.py`. Every app has its own copy of core
and takes them from there. The user picks one theme. The themes are Portable, Gunmetal, Gunmetal Waves, Silver and Warm.

The windows of the portal and Win BIOS Reader take the chosen theme. In the listings of the themes, "the apps" are the
apps that take the chosen theme. The window of every other app has the black design under Game managers.
"""]
    for title, t, b, *intro in THEMES:
        out.append(section(title, intro[0] if intro else "", t, b))
    out.append(section("State colors", "A state shows as a colored edge or dot on the theme's surfaces. It looks "
                       "the same in every theme.", STATE_TEXT, STATE_BLOCKS))
    out.append("## The wiki\n\n`docs/stylesheets/suite.css`, Material's slate scheme with the suite's amber.\n")
    out.append(section("Wiki", "", WIKI_TEXT, WIKI_BLOCKS))
    out.append(website_section())
    out.append("## The development apps\n\nNexus's design, in the windows of the apps in `dev/`.\n")
    out.append(section("Nexus Release Tool", "The release tool's window takes Nexus's colors as a theme for core's "
                       "widgets. It sets them with `create_app(theme=NEXUS)`. Its style is in "
                       "`dev/nrt/nexus_release_tool/style.py`. Its states are the apps' state family. The pill of the step "
                       "that runs now is dark blue `#2f5d7c` all over, with white text.",
                       NEXUS_APP_TEXT, NEXUS_APP_BLOCKS))
    out.append(section("Nexus Dashboard for Windows", DASHBOARD, [], []))
    out.append("## The apps' own colors\n\nThese colors come on top of the theme. They are in each app's "
               "`style.py` or in the code that uses them.\n")
    out.append(section("Game managers", "These apps take their look from `core/bc250_core/gaming.py`:\n\n"
                       "- Win KytyPS5 Manager\n- Win PCSX2 Manager\n- Win PPSSPP Manager\n- Win RPCS3 Manager\n"
                       "- Win shadPS4 Manager\n- Win Vita3K Manager\n- Win Xenia Manager\n\n"
                       "They have a black design of their own, whatever the theme. Its five colors are black, the "
                       "amber, green, orange and silver. The windows of the other apps take `THEME` from that file too, "
                       "except Win BIOS Reader's.", GAMING_TEXT,
                       GAMING_BLOCKS))
    out.append(section("Win Game Benchmark", "The full-screen design from `core/bc250_core/full/`, with the suite's "
                       "amber. These colors are in its graphs. The words beside each bar say it too, so a color is "
                       "never the only sign.", BENCHMARK_TEXT, BENCHMARK_BLOCKS))
    out.append(section("Win Board Test", "The full-screen design from `core/bc250_core/full/`, with the suite's amber. "
                       "These colors are in its log.", CHECK_TEXT, []))
    out.append(section("Win PlayStation Quiz", "The full-screen design from `core/bc250_core/full/`, with the "
                       "suite's amber. These colors come on top of it.", QUIZ_TEXT, QUIZ_BLOCKS))
    out.append(section("Logwatch Manager", "The full-screen design from `core/bc250_core/full/`, with the suite's amber. "
                       "These colors come on top of it. The words of the levels stand in capitals, so a color is never the "
                       "only sign.", LOGWATCH_TEXT, LOGWATCH_BLOCKS))
    out.append(section("The portal, the other apps and the development apps", "", OTHER_TEXT, OTHER_BLOCKS))
    out.append(portal_sizes())
    out.append(design_icons.section(ROOT))
    FILES["DESIGN.md"] = "\n".join(out).rstrip("\n") + "\n"
    return dict(FILES)


def stylesheet_colours(css: str) -> set[str]:
    """The colors written in a stylesheet (its comments left out), as #rrggbb or #rrggbbaa in lower case."""
    code = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    found = set()
    for hex_ in re.findall(r"#[0-9a-fA-F]{3,8}\b", code):
        hex_ = hex_.lower()
        if len(hex_) in (4, 5):                         # #rgb and #rgba, written out
            hex_ = "#" + "".join(c + c for c in hex_[1:])
        found.add(hex_)
    for red, green, blue, seen in re.findall(r"rgba\((\d+), (\d+), (\d+), ([\d.]+)\)", code):
        found.add(f"#{int(red):02x}{int(green):02x}{int(blue):02x}{round(float(seen) * 255):02x}")
    if re.search(r":\s*silver\b", code):
        found.add("#c0c0c0")
    return found


def unlisted(root: Path = ROOT) -> list[str]:
    """What a stylesheet, the wiki's or the website's, and its listing disagree on: a color in the one but not in the other."""
    out = []
    for path, (text_rows, block_rows) in STYLESHEETS.items():
        sheet = root / path
        if not sheet.is_file():
            out.append(f"{path} is missing")
            continue
        listed = {hex_.lower() for hex_, _ in text_rows + block_rows}
        found = stylesheet_colours(sheet.read_text(encoding="utf-8"))
        out += [f"{path} has {hex_}, which the listing lacks" for hex_ in sorted(found - listed)]
        out += [f"{path} no longer has {hex_}, which the listing has" for hex_ in sorted(listed - found)]
    return out


def differences(files: dict[str, str], root: Path = ROOT) -> tuple[list[str], list[str]]:
    """The files that are missing or differ from *files*, and the samples in design/colors/ no color uses."""
    changed = [name for name, text in files.items()
               if not (root / name).is_file() or (root / name).read_text(encoding="utf-8") != text]
    folder = root / COLORS
    stale = sorted(f"{COLORS}/{p.name}" for p in folder.glob("*.svg") if f"{COLORS}/{p.name}" not in files) \
        if folder.is_dir() else []
    return changed, stale


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only list what is out of date")
    args = parser.parse_args(argv)
    files = build()
    changed, stale = differences(files)
    disagree = unlisted() + [f"{name} is missing (the Icons listing names it)" for name in design_icons.missing(ROOT)]
    if args.check:
        for name in changed:
            print(f"out of date: {name}")
        for name in stale:
            print(f"no longer used: {name}")
        for line in disagree:
            print(f"not listed: {line}")
        if disagree:
            print("change the listing in tools/make_design.py and run it")
        if changed or stale:
            print("run python3 tools/make_design.py")
        if changed or stale or disagree:
            return 1
        print("DESIGN.md and its samples are up to date")
        return 0
    for line in disagree:
        print(f"not listed: {line}")
    for name in changed:
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(files[name], encoding="utf-8", newline="\n")
    for name in stale:
        (ROOT / name).unlink()
    print(f"wrote {len(changed)} files, removed {len(stale)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
