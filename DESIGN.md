<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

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

## The rules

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

## Color families

This part lists every tint of each hue in the BC250 Windows Suite, and why it is there. The **Kind** column says what a tint is:

- *the family* is the suite's state color
- *text tint* is its lighter tint for text on a dark surface
- *line tint* is its lighter tint for the bright middle of a glowing line or particle
- *brand or icon* is a color that belongs to something else, such as PlayStation, a ported tool or an icon
- *hardware* is a color the device shows
- *deviation* is a second color for a job the family already has a color for

Two tints are deviations, the colors of Windows and Bazzite in Win Game Benchmark. All others were unified on 26-10-2026.

### Amber

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#f5a524](design/colors/block-f5a524.svg) | `#f5a524` | the family | The suite's accent: selection, focus and the main action. It is also the wiki's link color. |
| ![#cd8b22](design/colors/block-cd8b22.svg) | `#cd8b22` | the family | The darker amber, in the wiki. |

### Red

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#c62828](design/colors/block-c62828.svg) | `#c62828` | the family | Nexus's failure color, `RED` in `nexus.py`, in the development apps. The apps and the portal have no red. Only a real LED's red has it too, `LED_RED`. |
| ![#e8505b](design/colors/block-e8505b.svg) | `#e8505b` | brand or icon | PlayStation's circle, for Win Controller Manager's circle button. |
| ![#ff2020](design/colors/block-ff2020.svg) | `#ff2020` | hardware | The light bar's red. |

### Orange and yellow

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | the family | Warn and bad: failed, an error or a problem. A toggle button while its state is on uses it too. |
| ![#f57c00](design/colors/block-f57c00.svg) | `#f57c00` | the family | A toggle button that is on, under the pointer. |
| ![#fdd835](design/colors/block-fdd835.svg) | `#fdd835` | the family | Running. |
| ![#ffb74d](design/colors/block-ffb74d.svg) | `#ffb74d` | text tint | Orange text on a dark surface. Win Board Test's log uses it for warnings and errors. |
| ![#ff9833](design/colors/block-ff9833.svg) | `#ff9833` | text tint | The words and lines of what is slower in Win Game Benchmark. |
| ![#d28e05](design/colors/block-d28e05.svg) | `#d28e05` | deviation | Windows' bars and line in Win Game Benchmark, a darker amber that a color-blind person can tell from Bazzite's purple. |
| ![#ffb97f](design/colors/block-ffb97f.svg) | `#ffb97f` | line tint | The bright line in the middle of Gunmetal Waves' orange lines, the orange 60 % lighter. |
| ![#ffd9b0](design/colors/block-ffd9b0.svg) | `#ffd9b0` | line tint | The hot center of the particles in Gunmetal. |

### Green

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#2e7d32](design/colors/block-2e7d32.svg) | `#2e7d32` | the family | Ok: passed and valid. |
| ![#81c784](design/colors/block-81c784.svg) | `#81c784` | text tint | Green text on a dark surface. Win Board Test's log uses it for success. |
| ![#66bb6a](design/colors/block-66bb6a.svg) | `#66bb6a` | text tint | The words and lines of what is faster in Win Game Benchmark. |
| ![#3dbf9c](design/colors/block-3dbf9c.svg) | `#3dbf9c` | brand or icon | PlayStation's triangle, for Win Controller Manager's triangle button. |
| ![#10d040](design/colors/block-10d040.svg) | `#10d040` | hardware | The light bar's green. |

### Blue

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#1565c0](design/colors/block-1565c0.svg) | `#1565c0` | the family | Info. A header box or pill in the neutral state has it as its edge. |
| ![#64b5f6](design/colors/block-64b5f6.svg) | `#64b5f6` | text tint | Blue text on a dark surface, for the info lines of Win Board Test's log. |
| ![#6f9fe8](design/colors/block-6f9fe8.svg) | `#6f9fe8` | brand or icon | PlayStation's cross, for Win Controller Manager's cross button. The square is `#e48fc0`. |
| ![#1f3e9c](design/colors/block-1f3e9c.svg) | `#1f3e9c` | brand or icon | Win BIOS Reader's bar and selection, with `#0b2a8a` and `#10205a`. Together they look like a classic BIOS screen. |
| ![#0050ff](design/colors/block-0050ff.svg) | `#0050ff` | hardware | The light bar's blue, the default. |
| ![#1d4f91](design/colors/block-1d4f91.svg) | `#1d4f91` | brand or icon | The accent of Steam artwork drawn from an icon, when the icon gives no bright color. |

### Purple

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#6a1b9a](design/colors/block-6a1b9a.svg) | `#6a1b9a` | the family | A color core offers for the edge of a box. |
| ![#ce93d8](design/colors/block-ce93d8.svg) | `#ce93d8` | text tint | Purple text on a dark surface, for the hints in Win Board Test's log. |
| ![#ba68c8](design/colors/block-ba68c8.svg) | `#ba68c8` | deviation | Bazzite's bars and line in Win Game Benchmark, a purple light enough for the dark window. |
| ![#a020f0](design/colors/block-a020f0.svg) | `#a020f0` | hardware | The light bar's purple. |
| ![#aa2bf6](design/colors/block-aa2bf6.svg) | `#aa2bf6` | line tint | The bright line in the middle of Gunmetal Waves' purple lines, the purple 60 % lighter. |

## The apps

The theme, the state colors and the style sheets are in `core/bc250_core/theme.py`. Every app has its own copy of core
and takes them from there. The user picks one theme. The themes are Portable, Gunmetal, Gunmetal Waves, Silver and Warm.

The windows of the portal and Win BIOS Reader take the chosen theme. In the listings of the themes, "the apps" are the
apps that take the chosen theme. The window of every other app has the black design under Game managers.

### Portable (dark, the default)

Text colors:

- `#c0c0c0` Text on every surface, silver as in CU Unlock, in the apps and the portal.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#606060` Muted text: hints, placeholders and disabled buttons. It mixes the text and window colors.

  ![Sample text in #606060](design/colors/text-606060.svg)

- `#141414` Text on the accent (selected rows and items).

  ![Sample text in #141414](design/colors/text-141414.svg)

- `#f5a524` Links.

  ![Sample text in #f5a524](design/colors/text-f5a524.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#000000](design/colors/block-000000.svg) | `#000000` | Window and dialog background, and the selected tab. Black, as in CU Unlock. |
| ![#1d1e22](design/colors/block-1d1e22.svg) | `#1d1e22` | Text fields, lists, tables, tooltips, progress bars and scroll bars. It is also the bottom of the sheen on the portal's pills. |
| ![#292b31](design/colors/block-292b31.svg) | `#292b31` | Every other row of a list or table. It is also the top of the sheen on the portal's pills. |
| ![#1a1a1a](design/colors/block-1a1a1a.svg) | `#1a1a1a` | The apps' pills and buttons, top of their sheen, as in CU Unlock. Scroll bar handles use it too. |
| ![#0a0a0a](design/colors/block-0a0a0a.svg) | `#0a0a0a` | The apps' pills and buttons, bottom of their sheen. |
| ![#222222](design/colors/block-222222.svg) | `#222222` | Palette light, the apps' button face 30 % lighter. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | The apps' menus, a right-click menu too. |
| ![#333333](design/colors/block-333333.svg) | `#333333` | A menu's edge and a round symbol's ring. |
| ![#35383f](design/colors/block-35383f.svg) | `#35383f` | Borders and shadows. |
| ![#f5a524](design/colors/block-f5a524.svg) | `#f5a524` | Amber, the accent: selection, progress. The theme has no outline of its own, so the amber is also the border under the mouse, with the focus and of the chosen tab or item. |

### Gunmetal (dark)

Text colors:

- `#c0c0c0` Text on every surface, silver as in CU Unlock, in the apps and the portal.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#606060` Muted text: hints, placeholders and disabled buttons.

  ![Sample text in #606060](design/colors/text-606060.svg)

- `#ffffff` Text on the accent (selected rows and items).

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

- `#7e97ad` Links.

  ![Sample text in #7e97ad](design/colors/text-7e97ad.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#000000](design/colors/block-000000.svg) | `#000000` | Window and dialog background, and the selected tab. Black, as in CU Unlock. |
| ![#22262a](design/colors/block-22262a.svg) | `#22262a` | Text fields, lists, tables, tooltips, progress bars and scroll bars. |
| ![#292d32](design/colors/block-292d32.svg) | `#292d32` | Every other row of a list or table. |
| ![#1a1a1a](design/colors/block-1a1a1a.svg) | `#1a1a1a` | The apps' pills and buttons, top of their sheen, as in CU Unlock. Scroll bar handles use it too. |
| ![#0a0a0a](design/colors/block-0a0a0a.svg) | `#0a0a0a` | The apps' pills and buttons, bottom of their sheen. |
| ![#4a5058](design/colors/block-4a5058.svg) | `#4a5058` | The portal's pills and buttons, top of their sheen. |
| ![#3b4048](design/colors/block-3b4048.svg) | `#3b4048` | The portal's pills and buttons, bottom of their sheen. |
| ![#222222](design/colors/block-222222.svg) | `#222222` | Palette light, the apps' button face 30 % lighter. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | The apps' menus, a right-click menu too. |
| ![#333333](design/colors/block-333333.svg) | `#333333` | A menu's edge and a round symbol's ring. |
| ![#14171a](design/colors/block-14171a.svg) | `#14171a` | Borders and shadows. |
| ![#7e97ad](design/colors/block-7e97ad.svg) | `#7e97ad` | Accent: selection, progress. |
| ![#c0c4c9](design/colors/block-c0c4c9.svg) | `#c0c4c9` | Silver outline: the border under the mouse, with the focus and of the chosen tab or item (owner, 05-11-2026). |

### Gunmetal Waves (dark)

Gunmetal's colors, with six slow wave lines behind the portal's main view (owner, 14-12-2026). The portal shows them only without a wallpaper. The apps look as in Gunmetal. The lines and their glow are `WAVES` in `core/bc250_core/theme.py`.

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#6a1b9a](design/colors/block-6a1b9a.svg) | `#6a1b9a` | Three of the six wave lines and their glow, the logo's purple, drawn 90 % transparent. |
| ![#aa2bf6](design/colors/block-aa2bf6.svg) | `#aa2bf6` | The bright line in the middle of a purple wave line, the purple 60 % lighter. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | The other three wave lines and their glow, the suite's orange, drawn 90 % transparent. |
| ![#ffb97f](design/colors/block-ffb97f.svg) | `#ffb97f` | The bright line in the middle of an orange wave line, the orange 60 % lighter. |

### Gunmetal's particles

The small orange particles that fall behind the portal's main view, with a tail of smoke (owner, 14-12-2026). The **Particles** pill turns them on, in Gunmetal alone and only without a wallpaper. They are `PARTICLES` in `core/bc250_core/theme.py`.

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#ffd9b0](design/colors/block-ffd9b0.svg) | `#ffd9b0` | The hot center of a falling particle's head. |
| ![#ffb97f](design/colors/block-ffb97f.svg) | `#ffb97f` | The head's glow around that center. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | The head's outer glow and the start of its tail, the suite's orange. |
| ![#5a3a2a](design/colors/block-5a3a2a.svg) | `#5a3a2a` | The end of the tail, where the smoke turns gray-brown and fades. |

### Gunmetal's drifting particles

The orange particles in eight sizes that drift behind the portal's main view and follow the controller's motion (owner, 16-12-2026). Their radius goes from 1.6 to 30 px. The **Particles II** pill turns them on, in Gunmetal alone and only without a wallpaper. They are `DRIFT` in `core/bc250_core/theme.py`.

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#ffd9b0](design/colors/block-ffd9b0.svg) | `#ffd9b0` | The hot center of a small particle. |
| ![#ffb97f](design/colors/block-ffb97f.svg) | `#ffb97f` | The glow around that center, and the middle of a big particle. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | The outer glow of every particle, the suite's orange. |

### Silver (light)

Text colors:

- `#1e2226` Text on every surface.

  ![Sample text in #1e2226](design/colors/text-1e2226.svg)

- `#7a7d81` Muted text: versions, hints, placeholders and disabled buttons.

  ![Sample text in #7a7d81](design/colors/text-7a7d81.svg)

- `#ffffff` Text on the accent.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

- `#5f7f9c` Links.

  ![Sample text in #5f7f9c](design/colors/text-5f7f9c.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#d5d8dc](design/colors/block-d5d8dc.svg) | `#d5d8dc` | Window and dialog background, and the selected tab. |
| ![#eceef0](design/colors/block-eceef0.svg) | `#eceef0` | Text fields, lists, tables, tooltips, progress bars and scroll bars. |
| ![#e2e5e8](design/colors/block-e2e5e8.svg) | `#e2e5e8` | Every other row of a list or table. |
| ![#eef0f2](design/colors/block-eef0f2.svg) | `#eef0f2` | Button face, top of its sheen. Scroll bar handles use it too. |
| ![#c4c8cd](design/colors/block-c4c8cd.svg) | `#c4c8cd` | Button face, bottom of its sheen. |
| ![#ffffff](design/colors/block-ffffff.svg) | `#ffffff` | Palette light, the button face 30 % lighter. |
| ![#8d9298](design/colors/block-8d9298.svg) | `#8d9298` | Borders and shadows. |
| ![#5f7f9c](design/colors/block-5f7f9c.svg) | `#5f7f9c` | Accent: selection, progress. |
| ![#7d8389](design/colors/block-7d8389.svg) | `#7d8389` | Silver outline, darker on the light theme. It colors the border under the mouse, the border with the focus and the border of the chosen tab or item. |

### Warm (dark)

Text colors:

- `#c0c0c0` Text on every surface, silver as in CU Unlock, in the apps and the portal.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#606060` Muted text: hints, placeholders and disabled buttons.

  ![Sample text in #606060](design/colors/text-606060.svg)

- `#1b1a18` Text on the accent.

  ![Sample text in #1b1a18](design/colors/text-1b1a18.svg)

- `#b59a6e` Links.

  ![Sample text in #b59a6e](design/colors/text-b59a6e.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#000000](design/colors/block-000000.svg) | `#000000` | Window and dialog background, and the selected tab. Black, as in CU Unlock. |
| ![#292826](design/colors/block-292826.svg) | `#292826` | Text fields, lists, tables, tooltips, progress bars and scroll bars. |
| ![#302e2b](design/colors/block-302e2b.svg) | `#302e2b` | Every other row of a list or table. |
| ![#1a1a1a](design/colors/block-1a1a1a.svg) | `#1a1a1a` | The apps' pills and buttons, top of their sheen, as in CU Unlock. Scroll bar handles use it too. |
| ![#0a0a0a](design/colors/block-0a0a0a.svg) | `#0a0a0a` | The apps' pills and buttons, bottom of their sheen. |
| ![#57534d](design/colors/block-57534d.svg) | `#57534d` | The portal's pills and buttons, top of their sheen. |
| ![#45423d](design/colors/block-45423d.svg) | `#45423d` | The portal's pills and buttons, bottom of their sheen. |
| ![#222222](design/colors/block-222222.svg) | `#222222` | Palette light, the apps' button face 30 % lighter. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | The apps' menus, a right-click menu too. |
| ![#333333](design/colors/block-333333.svg) | `#333333` | A menu's edge and a round symbol's ring. |
| ![#181716](design/colors/block-181716.svg) | `#181716` | Borders and shadows. |
| ![#b59a6e](design/colors/block-b59a6e.svg) | `#b59a6e` | Accent: selection, progress. |
| ![#c0c4c9](design/colors/block-c0c4c9.svg) | `#c0c4c9` | Silver outline: the border under the mouse, with the focus and of the chosen tab or item (owner, 05-11-2026). |

### State colors

A state shows as a colored edge or dot on the theme's surfaces. It looks the same in every theme.

Text colors:

- `#2e7d32` Green: Passed, a valid entry.

  ![Sample text in #2e7d32](design/colors/text-2e7d32.svg)

- `#ef6c00` Orange: Failed, errors and problems in every app and the portal. There is no red (owner, 05-12-2026).

  ![Sample text in #ef6c00](design/colors/text-ef6c00.svg)

- `#ffffff` Bright text, the palette's BrightText. It is also the text on the state colors.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#2e7d32](design/colors/block-2e7d32.svg) | `#2e7d32` | Green, ok. It colors a state's edge or dot. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | Orange, warn. The portal's banners have it too. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | Orange, bad too: `RED` in `theme.py` is this orange. |
| ![#1565c0](design/colors/block-1565c0.svg) | `#1565c0` | Blue, info. |
| ![#3a3f4b](design/colors/block-3a3f4b.svg) | `#3a3f4b` | Gray, neutral. |
| ![#6a1b9a](design/colors/block-6a1b9a.svg) | `#6a1b9a` | Purple, a color core offers for the edge of a box. |
| ![#fdd835](design/colors/block-fdd835.svg) | `#fdd835` | Yellow, running: never confused with a failed (orange) state. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | Active: a toggle button of core while its state is on. |
| ![#f57c00](design/colors/block-f57c00.svg) | `#f57c00` | Active, under the pointer. |
| ![#1d4f91](design/colors/block-1d4f91.svg) | `#1d4f91` | Steam artwork: the accent when an icon gives no bright color. |

## The wiki

`docs/stylesheets/suite.css`, Material's slate scheme with the suite's amber.

### Wiki

Text colors:

- `#ffffff` Text in the header, hero, cards and footer. It also colors table headings and the buttons on the dark and raised sections.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

- `#f5f4f0` Text on the main color.

  ![Sample text in #f5f4f0](design/colors/text-f5f4f0.svg)

- `#a5a5ab` Suite mist: card text and footer links. It is also the dimmed text on the main color, for the search field's hint.

  ![Sample text in #a5a5ab](design/colors/text-a5a5ab.svg)

- `#f5a524` Suite soft, the amber. It colors links, page icons, the icons on the home page's cards, footer column headings and a plain button on the page.

  ![Sample text in #f5a524](design/colors/text-f5a524.svg)

- `#141414` Text on the amber, in the stage pill, the Download button and what is under the pointer.

  ![Sample text in #141414](design/colors/text-141414.svg)

- `#2a2622` Suite deep: a button's text on hover in the dark and raised sections.

  ![Sample text in #2a2622](design/colors/text-2a2622.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#3a322a](design/colors/block-3a322a.svg) | `#3a322a` | Suite primary, the raised surface: Material's primary color, table headings and the Get started section. |
| ![#f5a524](design/colors/block-f5a524.svg) | `#f5a524` | Suite secondary, the amber. It colors the accent, the stage pill and the Download button. The accent shows as hover rings on linked images. It is also the lighter main color. |
| ![#cd8b22](design/colors/block-cd8b22.svg) | `#cd8b22` | The darker amber, as the darker main color. |
| ![#f5a5241a](design/colors/block-f5a5241a.svg) | `#f5a5241a` | The amber at 10 %, behind what is under the pointer. |
| ![#f5a52440](design/colors/block-f5a52440.svg) | `#f5a52440` | The amber glow under the pictures at the top of the home page (25 %). |
| ![#2a2622](design/colors/block-2a2622.svg) | `#2a2622` | Suite deep: header and tabs, the hero's top. |
| ![#262220](design/colors/block-262220.svg) | `#262220` | Suite surface: the home page's dark section, a step lighter than the page. |
| ![#1c1a17](design/colors/block-1c1a17.svg) | `#1c1a17` | Suite ink, warm graphite, for the page background and the home page's footer. |
| ![#00000073](design/colors/block-00000073.svg) | `#00000073` | The shadow under the board and the controller at the top of the home page (45 %). |
| ![#ffffff](design/colors/block-ffffff.svg) | `#ffffff` | Button background on hover in the dark and raised sections. |
| ![#ffffff1f](design/colors/block-ffffff1f.svg) | `#ffffff1f` | Behind a link in the header under the pointer (12 %). |
| ![#00000040](design/colors/block-00000040.svg) | `#00000040` | The shadow under a button under the pointer (25 %). |
| ![#00000059](design/colors/block-00000059.svg) | `#00000059` | The strip with the notice at the bottom of the home page's footer (35 %). |

## The website

The website of the BC250 Windows Suite has the look of the benchmark report. Its stylesheet is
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

### The website's colors

Text colors:

- `#f3f6ff` Headings, numbers, links and the open page in the menu bar.

  ![Sample text in #f3f6ff](design/colors/text-f3f6ff.svg)

- `#ffffff` A link and a button under the pointer, the blue button's text, the hover tip and the end of a bar.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

- `#b9c1d4` Running text.

  ![Sample text in #b9c1d4](design/colors/text-b9c1d4.svg)

- `#8791a8` Captions, the menu bar and the small words over a part.

  ![Sample text in #8791a8](design/colors/text-8791a8.svg)

- `#c0c0c0` Silver: the license and the disclaimer, on every page (owner, 25-12-2026).

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#4a5570` A result that is still to come. It is also the dashed 100% line, and a version without a result for a game.

  ![Sample text in #4a5570](design/colors/text-4a5570.svg)

Background colors, edges and glows:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#05060a](design/colors/block-05060a.svg) | `#05060a` | Page background, near-black. |
| ![#1c2130](design/colors/block-1c2130.svg) | `#1c2130` | The edge of a box and the line between two parts. |
| ![#1e9bff](design/colors/block-1e9bff.svg) | `#1e9bff` | Windows' blue: the main button, marks, the open page's line and Windows in every result. |
| ![#ff5a00](design/colors/block-ff5a00.svg) | `#ff5a00` | Bazzite's orange: Bazzite in every result and the orange words of the headline. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | Changes the board: the portal's orange. |
| ![#2a3245](design/colors/block-2a3245.svg) | `#2a3245` | The edge of a button. |
| ![#2f3850](design/colors/block-2f3850.svg) | `#2f3850` | The edge of a box under the pointer. |
| ![#222a3d](design/colors/block-222a3d.svg) | `#222a3d` | The floor under the run lines. |
| ![#141925](design/colors/block-141925.svg) | `#141925` | The lines of a graph's grid. |
| ![#10131d](design/colors/block-10131d.svg) | `#10131d` | The track behind a bar. |
| ![#0b0d14](design/colors/block-0b0d14.svg) | `#0b0d14` | The band with the safety notice. |
| ![#0d1018](design/colors/block-0d1018.svg) | `#0d1018` | The hover tip. |
| ![#323a50](design/colors/block-323a50.svg) | `#323a50` | The hover tip's edge. |
| ![#05060ab2](design/colors/block-05060ab2.svg) | `#05060ab2` | Behind the play symbol on the video (70 %). |
| ![#00000099](design/colors/block-00000099.svg) | `#00000099` | The shadow under a picture (60 %). |
| ![#ffffff05](design/colors/block-ffffff05.svg) | `#ffffff05` | A box (2 %). |
| ![#ffffff06](design/colors/block-ffffff06.svg) | `#ffffff06` | An app's card (2.5 %). |
| ![#ffffff08](design/colors/block-ffffff08.svg) | `#ffffff08` | A box in the And more part, and a step of Get it (3 %). |
| ![#ffffff0f](design/colors/block-ffffff0f.svg) | `#ffffff0f` | A button under the pointer (6 %). |
| ![#ff5a0014](design/colors/block-ff5a0014.svg) | `#ff5a0014` | The orange glow behind the title and the And more part (8 %). |
| ![#1e9bff12](design/colors/block-1e9bff12.svg) | `#1e9bff12` | The box with the line on what comes next (7 %). |
| ![#1e9bff59](design/colors/block-1e9bff59.svg) | `#1e9bff59` | That box's edge (35 %). |
| ![#1e9bff4c](design/colors/block-1e9bff4c.svg) | `#1e9bff4c` | The blue glow behind the large ring of Scores (30 %). |
| ![#2ebd8a](design/colors/block-2ebd8a.svg) | `#2ebd8a` | The green glow behind Geekbench's part on Scores (10 %). |
| ![#1e9bff1a](design/colors/block-1e9bff1a.svg) | `#1e9bff1a` | The blue glow behind a part (10 %). |
| ![#1e9bff1f](design/colors/block-1e9bff1f.svg) | `#1e9bff1f` | The blue glow around a picture (12 %). |
| ![#1e9bff26](design/colors/block-1e9bff26.svg) | `#1e9bff26` | The glow of a box under the pointer (15 %). |
| ![#1e9bff29](design/colors/block-1e9bff29.svg) | `#1e9bff29` | The blue glow behind the title (16 %). |
| ![#1e9bff2e](design/colors/block-1e9bff2e.svg) | `#1e9bff2e` | The glow of an app's card under the pointer (18 %). |
| ![#1e9bff80](design/colors/block-1e9bff80.svg) | `#1e9bff80` | The glow of the main button (50 %). |
| ![#1e9bffb2](design/colors/block-1e9bffb2.svg) | `#1e9bffb2` | The glow of the play symbol (70 %). |
| ![#1e9bffcc](design/colors/block-1e9bffcc.svg) | `#1e9bffcc` | The glow of the main button under the pointer (80 %). |

The graphs' own colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#2bb88c](design/colors/block-2bb88c.svg) | `#2bb88c` | The first game. |
| ![#b8891a](design/colors/block-b8891a.svg) | `#b8891a` | The second game. |
| ![#a77bdb](design/colors/block-a77bdb.svg) | `#a77bdb` | The third game. |
| ![#cfe9ff](design/colors/block-cfe9ff.svg) | `#cfe9ff` | The ring of a point in Home's small graph. |
| ![#9fd4ff](design/colors/block-9fd4ff.svg) | `#9fd4ff` | The bright middle of a run line. |
| ![#a77bdb](design/colors/block-a77bdb.svg) | `#a77bdb` | A Radeon card on Scores. |
| ![#2bb88c](design/colors/block-2bb88c.svg) | `#2bb88c` | A GeForce card on Scores. |
| ![#ff9d1e](design/colors/block-ff9d1e.svg) | `#ff9d1e` | The time of a shader on Scores. |
| ![#2ebd8a](design/colors/block-2ebd8a.svg) | `#2ebd8a` | A peak: better than the line. |
| ![#4fe3ae](design/colors/block-4fe3ae.svg) | `#4fe3ae` | A peak's edge and its words. |
| ![#ff5a00](design/colors/block-ff5a00.svg) | `#ff5a00` | A valley: worse than the line. |
| ![#ff8a45](design/colors/block-ff8a45.svg) | `#ff8a45` | A valley's edge and its words. |
| ![#1e9bff](design/colors/block-1e9bff.svg) | `#1e9bff` | The line of the peaks, where nothing changed. |

### The website's font sizes

| What it is | Size | In the stylesheet |
| --- | --- | --- |
| Running text | 17px | `body` |
| The suite's name in the menu bar | 20px | `.site .name` |
| The menu bar's links | 18px | `.site a` |
| The slogan over Home's title | clamp(18px, 1.75vw, 25px) | `.slogan` |
| The slogan over the title of Driver trends | 23px | `.hero--trend .slogan` |
| Home's title | clamp(52px, min(8.4vw, 16vh), 132px) | `.hero h1` |
| The trend page's title | clamp(52px, min(8.4vw, 16vh), 132px) | `.trend h1` |
| The words under Home's title | 24px | `.hero__claim` |
| The title of a part | clamp(34px, 4.6vw, 62px) | `section h2` |
| The small words over a part | 15px | `.kicker` |
| The large number in a box | 54px | `.tile b` |
| A game's frame rate in a box | 28px | `.tile .game` |
| The caption in a box | 15px | `.tile small` |
| The card at the top of Scores | 74px | `.level b` |
| The number in a ring on Scores | 60px | `.ring .big` |
| A graphics card's name on Scores | 27px | `.rival h3` |
| A test's name on Scores | 23px | `.under h3` |
| Geekbench's name on Scores | 84px | `.geekbench h2` |
| Geekbench's total score on Scores | 104px | `.total b` |
| The percentage at a peak or a valley | 27px | `.peaks .change` |
| The license and the disclaimer on Home | 13px | `.legal, .legal h4` |
| The line with the license and the disclaimer on the other pages | 13px | `.sitefoot p` |

## The development apps

Nexus's design, in the windows of the apps in `dev/`.

### Nexus Release Tool

The release tool's window takes Nexus's colors as a theme for core's widgets. It sets them with `create_app(theme=NEXUS)`. Its style is in `dev/nrt/nexus_release_tool/style.py`. Its states are the apps' state family. The pill of the step that runs now is dark blue `#2f5d7c` all over, with white text.

Text colors:

- `#c0c0c0` Silver: the text, the title, the boxes' values and captions, the buttons, the tabs and the fields.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#010101` Ink: text on the teal accent (a selected row).

  ![Sample text in #010101](design/colors/text-010101.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#010101](design/colors/block-010101.svg) | `#010101` | Ink: the window, the header, the dialogs and every other row of a table. It is also the bottom of the sheen on a button or a box. |
| ![#0f0f0f](design/colors/block-0f0f0f.svg) | `#0f0f0f` | Main color: the fields, lists and tables. It is also the top of the sheen on a button or a box. |
| ![#17b6a7](design/colors/block-17b6a7.svg) | `#17b6a7` | Teal, the accent. It colors the selection and the outline of a selected cell or a focused field. A button or pill under the pointer takes it too. So do the main actions, such as **Commit**, **Start new release** and **Retract**, and the progress bar. |
| ![#80808066](design/colors/block-80808066.svg) | `#80808066` | Dimmed silver at 40 %. It colors the borders of the fields, boxes, tabs and buttons, and a box's neutral edge. |

### Nexus Dashboard for Windows

The dashboard has the portal's Big Picture layout in Nexus's colors. It opens fullscreen. Its sizes are the portal's
`design.py`, copied in `dev/dash/nexus_dashboard/bigview.py`. `dev/dash/tests/test_bigview.py` fails when the two
differ. Its tiles are 244 px wide, and as high as what the tiles of the tab show. The icon is 184 px. The title
is 44 px. Minimize and close are the portal's 78 px symbols.

- `#c0c0c0` Silver: the open tab's frame and the line under the header, where the portal has white.
- `#17b6a7` Teal: a tile's or a symbol's frame with the focus, and its fill under the mouse.
- The output box under the tabs is 170 px high, the dashboard's own size.

## The apps' own colors

These colors come on top of the theme. They are in each app's `style.py` or in the code that uses them.

### Game managers

These apps take their look from `core/bc250_core/gaming.py`:

- Win KytyPS5 Manager
- Win PCSX2 Manager
- Win PPSSPP Manager
- Win RPCS3 Manager
- Win shadPS4 Manager
- Win Vita3K Manager
- Win Xenia Manager

They have a black design of their own, whatever the theme. Its five colors are black, the amber, green, orange and silver. The windows of the other apps take `THEME` from that file too, except Win BIOS Reader's.

Text colors:

- `#c0c0c0` Silver, every text in the game managers. It is also the info symbol's sign and text.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#141414` Text on the amber, on the main button, the table header and the chosen tab.

  ![Sample text in #141414](design/colors/text-141414.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#f5a524](design/colors/block-f5a524.svg) | `#f5a524` | The amber: the main button, a tab's left edge, the chosen tab, the table header and the selection. |
| ![#ffb640](design/colors/block-ffb640.svg) | `#ffb640` | The amber under the pointer. |
| ![#c4841d](design/colors/block-c4841d.svg) | `#c4841d` | The amber while pressed. |
| ![#f5a5241a](design/colors/block-f5a5241a.svg) | `#f5a5241a` | The amber at 10 %, for a button under the pointer and every other table row. |
| ![#f5a52459](design/colors/block-f5a52459.svg) | `#f5a52459` | The amber at 35 %, for the outline of the buttons, fields and tables. |
| ![#f5a5244d](design/colors/block-f5a5244d.svg) | `#f5a5244d` | The amber at 30 %, for a table's chosen row. |
| ![#2e7d32](design/colors/block-2e7d32.svg) | `#2e7d32` | Green: a state symbol's sign while all is well. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | Orange: a state symbol's sign when not all is well, and error text. It takes the place of red. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | The game managers' window, whatever the theme, and the round symbols' circle. |
| ![#050505](design/colors/block-050505.svg) | `#050505` | The game managers' fields and tables. |
| ![#0c0c0c](design/colors/block-0c0c0c.svg) | `#0c0c0c` | Every other row, as `THEME` sets it. A table in the game managers has the amber at 10 % there instead. |
| ![#1a1a1a](design/colors/block-1a1a1a.svg) | `#1a1a1a` | The top of a pill's sheen in the game managers. |
| ![#0a0a0a](design/colors/block-0a0a0a.svg) | `#0a0a0a` | The bottom of a pill's sheen in the game managers. |
| ![#30281b](design/colors/block-30281b.svg) | `#30281b` | The top of a pill's sheen under the pointer, 10 % amber. |
| ![#221a0d](design/colors/block-221a0d.svg) | `#221a0d` | The bottom of a pill's sheen under the pointer, 10 % amber. |
| ![#333333](design/colors/block-333333.svg) | `#333333` | The game managers' lines and the round symbols' ring. |
| ![#80808080](design/colors/block-80808080.svg) | `#80808080` | A disabled button: gray at 50 %. |

### Win Game Benchmark

The full-screen design from `core/bc250_core/full/`, with the suite's amber. These colors are in its graphs. The words beside each bar say it too, so a color is never the only sign.

Text colors:

- `#66bb6a` Words and lines of what is faster.

  ![Sample text in #66bb6a](design/colors/text-66bb6a.svg)

- `#ff9833` Words and lines of what is slower.

  ![Sample text in #ff9833](design/colors/text-ff9833.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | The bar of a part or a game that is slower. |
| ![#43a047](design/colors/block-43a047.svg) | `#43a047` | The bar of a part or a game that is faster. |
| ![#6b6b6b](design/colors/block-6b6b6b.svg) | `#6b6b6b` | The bar of what stayed the same, and the line of the driver compared with. |
| ![#ba68c8](design/colors/block-ba68c8.svg) | `#ba68c8` | Bazzite's bars and line. |
| ![#d28e05](design/colors/block-d28e05.svg) | `#d28e05` | Windows' bars and line. |
| ![#9a9a9a](design/colors/block-9a9a9a.svg) | `#9a9a9a` | The middle of the peaks' line, where nothing changed. |

### Win Board Test

The full-screen design from `core/bc250_core/full/`, with the suite's amber. These colors are in its log.

Text colors:

- `#81c784` Success.

  ![Sample text in #81c784](design/colors/text-81c784.svg)

- `#64b5f6` Info.

  ![Sample text in #64b5f6](design/colors/text-64b5f6.svg)

- `#ffb74d` A warning or an error. There is no red (owner, 05-12-2026).

  ![Sample text in #ffb74d](design/colors/text-ffb74d.svg)

- `#ce93d8` A hint.

  ![Sample text in #ce93d8](design/colors/text-ce93d8.svg)

- `#90a4ae` A note.

  ![Sample text in #90a4ae](design/colors/text-90a4ae.svg)

- `#ffffff` A heading.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

### Win PlayStation Quiz

The full-screen design from `core/bc250_core/full/`, with the suite's amber. These colors come on top of it.

Text colors:

- `#ffd700` Gold: a perfect round and gold stars.

  ![Sample text in #ffd700](design/colors/text-ffd700.svg)

- `#c0c0c0` Silver stars.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#cd7f32` Bronze stars.

  ![Sample text in #cd7f32](design/colors/text-cd7f32.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | The frame of a wrong answer, and the time when little is left. |
| ![#2e7d32](design/colors/block-2e7d32.svg) | `#2e7d32` | The frame of the right answer. |

### Logwatch Manager

The full-screen design from `core/bc250_core/full/`, with the suite's amber. These colors come on top of it. The words of the levels stand in capitals, so a color is never the only sign.

Text colors:

- `#ef6c00` The word ERROR, and the line of a message on top of the portal.

  ![Sample text in #ef6c00](design/colors/text-ef6c00.svg)

- `#f5a524` The word WARNING, and the words you searched for in a line.

  ![Sample text in #f5a524](design/colors/text-f5a524.svg)

- `#909090` The word INFO, and the edge of a dashboard box that counts nothing or says that the service is off.

  ![Sample text in #909090](design/colors/text-909090.svg)

- `#000000` The word CRITICAL, on orange.

  ![Sample text in #000000](design/colors/text-000000.svg)

- `#c4c4c4` The small words of the dashboard, which read on a picture too.

  ![Sample text in #c4c4c4](design/colors/text-c4c4c4.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | The badge behind the word CRITICAL, and the edge of a box that counts CRITICAL or ERROR. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | The dashboard, at 59 %, and the boxes on it, at 43 %. |
| ![#0a0a0a](design/colors/block-0a0a0a.svg) | `#0a0a0a` | The search field. |
| ![#f5a524](design/colors/block-f5a524.svg) | `#f5a524` | The edge and the sign of a message on top of the portal, which stands on black. |
| ![#555555](design/colors/block-555555.svg) | `#555555` | The dashboard's round edge, when it does not fill the screen. |

### The portal, the other apps and the development apps

Text colors:

- `#c0c0c0` Portal: the line of keys under the Portal Tour's video, on black.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#1b1b1b` A note on a state color in Nexus Release Tool.

  ![Sample text in #1b1b1b](design/colors/text-1b1b1b.svg)

- `#8a8a8a` The text of the disabled **Record** button in Nexus Release Tool.

  ![Sample text in #8a8a8a](design/colors/text-8a8a8a.svg)

- `#2e7d32` Installer Tests: passed.

  ![Sample text in #2e7d32](design/colors/text-2e7d32.svg)

- `#0b2a8a` The screen's text in Win BIOS Reader.

  ![Sample text in #0b2a8a](design/colors/text-0b2a8a.svg)

- `#10205a` Subtitles in Win BIOS Reader.

  ![Sample text in #10205a](design/colors/text-10205a.svg)

- `#ffffff` Tabs, crumbs, the legend and the selection in Win BIOS Reader.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

- `#6e6e6e` Hidden items in Win BIOS Reader.

  ![Sample text in #6e6e6e](design/colors/text-6e6e6e.svg)

- `#7d7d8c` Locked items in Win BIOS Reader.

  ![Sample text in #7d7d8c](design/colors/text-7d7d8c.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#04060c](design/colors/block-04060c.svg) | `#04060c` | Portal: the intro's backdrop, `PORTAL_COLORS.intro_backdrop`. |
| ![#1b1b1b](design/colors/block-1b1b1b.svg) | `#1b1b1b` | Portal: the outline of the update badge on a tile, `PORTAL_COLORS.mark_edge`. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | Portal: around the Portal Tour's video and behind its line of keys, `PORTAL_COLORS.tour_backdrop`. |
| ![#80808028](design/colors/block-80808028.svg) | `#80808028` | Portal: a category tab on hover (16 %), `PORTAL_COLORS.tab_hover`. |
| ![#1f3e9c](design/colors/block-1f3e9c.svg) | `#1f3e9c` | Win BIOS Reader: the bar and the selection. |
| ![#c6c6c6](design/colors/block-c6c6c6.svg) | `#c6c6c6` | Win BIOS Reader: the screen. |
| ![#3dbf9c](design/colors/block-3dbf9c.svg) | `#3dbf9c` | Win Controller Manager: the triangle button. |
| ![#e8505b](design/colors/block-e8505b.svg) | `#e8505b` | Win Controller Manager: the circle button. |
| ![#6f9fe8](design/colors/block-6f9fe8.svg) | `#6f9fe8` | Win Controller Manager: the cross button. |
| ![#e48fc0](design/colors/block-e48fc0.svg) | `#e48fc0` | Win Controller Manager: the square button. |
| ![#0050ff](design/colors/block-0050ff.svg) | `#0050ff` | Win Controller Manager: the light bar's blue, the default. |
| ![#ff2020](design/colors/block-ff2020.svg) | `#ff2020` | Win Controller Manager: the light bar's red. |
| ![#10d040](design/colors/block-10d040.svg) | `#10d040` | Win Controller Manager: the light bar's green. |
| ![#a020f0](design/colors/block-a020f0.svg) | `#a020f0` | Win Controller Manager: the light bar's purple. |
| ![#ffffff](design/colors/block-ffffff.svg) | `#ffffff` | Win Controller Manager: the light bar's white. |
| ![#2b2f34](design/colors/block-2b2f34.svg) | `#2b2f34` | The window of Gunmetal and Gunmetal Waves before 04-12-2026, `GRAY_WINDOW`, for an app that keeps it. |
| ![#35332f](design/colors/block-35332f.svg) | `#35332f` | The window of Warm before 04-12-2026, `GRAY_WINDOW`. |

## The portal's colors, sizes and fonts

The portal's default design is `portal/bc250_portal/design.py`, beside its colors in `PORTAL_THEMES`. A size is in pixels on a window 1000 pixels high or higher. A lower window draws the view smaller. `Size(full, least)` is a size at full scale and the least it shrinks to. A share is a part of the screen.

### The portal's own colors

Every color of the portal is in `PORTAL_THEMES`. Its own colors are `PORTAL_COLORS`, a `PortalColors` in `core/bc250_core/theme.py`, the same in each of its themes. The rest come from the theme.

| Name | Color | What it is |
|---|---|---|
| `box` | `white` | the box of the "i" and of the installed count beside the title |
| `box_text` | `#1b1b1b` | the letter and the figure in such a box |
| `line` | `white` | the line between the row of symbols and the category strip |
| `on_orange` | `white` | text on the suite's orange: the banners, the intro's banner |
| `tab_text` | `white` | the open category's name |
| `tab_frame` | `white` | the open category's frame |
| `tab_hover` | `rgba(128,128,128,40)` | a category's name under the mouse |
| `tab_hover_frame` | `#a0a0a0` | the open category's frame and name under the mouse |
| `mark_edge` | `#1b1b1b` | the outline of the dot and the circle on a tile, and of a symbol's badge |
| `mark_text` | `white` | the sign in a tile's circle and the figure on a symbol's badge |
| `logo_ground` | `#111111` | behind the Nagi logo in a light theme: its yellow letters need it dark |
| `bolt_edge` | `black` | the outline of a charging battery's bolt |
| `intro_backdrop` | `#04060c` | behind the intro |
| `intro_text` | `#ffffff` | the suite's name on the intro, and the light of its glow |
| `tour_backdrop` | `black` | around the Portal Tour's video and under its keys' line |
| `tour_text` | `#c0c0c0` | the Portal Tour's keys' line |

### The scale

| Name | Value | What it is |
|---|---|---|
| `FULL_HEIGHT` | `1000` | a window this high or higher is drawn at full size, a lower one smaller |
| `SMALLEST` | `0.68` | 1280 x 720, the screen of a handheld, is about this |
| `SYMBOL_SMALLEST` | `0.5` | the row's symbols on a narrow screen: never smaller than this part of their size |

### The window

| Name | Value | What it is |
|---|---|---|
| `MARGIN` | `48` | left and right |
| `MARGIN_TOP, MARGIN_BOTTOM` | `28, 20` | over the header and under the keys' line |
| `ROW_GAP` | `16` | between the header, the status, the symbols, the strip, the tiles and the keys' line |
| `HEADER_GAP` | `12` | between the title and ☰, and between the parts of the title row |

### The header: the title, the line under it and the boxes beside it

| Name | Value | What it is |
|---|---|---|
| `TITLE_FONT` | `Size(44)` | the suite's name |
| `HINT_FONT` | `Size(18, 13)` | the line under the title: what the open category is for |
| `BOX_FONT` | `Size(14, 11)` | the white installed box beside the title |
| `BOX_RADIUS` | `6` | the boxes' corners |
| `BOX_PAD` | `(2, 8)` | top and bottom, left and right |
| `INFO_SIZE, INFO_SIDE` | `22, 24` | the "i" beside the title before its first set_side; then as high as the installed box |
| `INFO_RADIUS` | `0.26` | of the "i"'s side: its corners |
| `INFO_FONT` | `0.72` | of the "i"'s side: its letter |
| `BANNER_FONT` | `Size(16, 12)` | the orange line of a portal from a checkout, over the header |
| `BANNER_PAD` | `(6, 10)` | not scaled |

### The status over the symbols

| Name | Value | What it is |
|---|---|---|
| `STATUS_FONT` | `Size(22, 14)` | the weather, the loads and the clock |
| `STATUS_GAP` | `8` | between the weather's symbol, its text and the rest of the line |
| `POWERED_GAP` | `6` | between "Powered by" and the logo |
| `LOGO_LETTERS` | `1.5` | the logo's letters: this many times as high as the text's capitals |
| `LOGO_PAD` | `0.12` | round the logo on its dark ground in a light theme, of its height |
| `PLACE_W` | `220` | the weather's place name in the status: at most this wide, else it ends in … |

### The row of symbols

| Name | Value | What it is |
|---|---|---|
| `SYMBOL_PX` | `78` | a header symbol (owner, 05-11-2026): a square this large, its glyph GLYPH_PX |
| `SYMBOL_GAP` | `6` | between the row's symbols (owner, 25-11-2026: a compacter row, for Discord) |
| `GLYPH_PX` | `56` | the glyph inside a symbol |
| `SYMBOL_RADIUS` | `16` | the frame with the focus or under the mouse |
| `BADGE_FONT` | `Size(15, 11)` | the figure on a symbol's corner |
| `BADGE_PAD` | `(2, 10)` | around the figure: in height and in width |

### A device's battery in the header (owner, 22-11-2026): upright, its level under it

| Name | Value | What it is |
|---|---|---|
| `BATTERY_W, BATTERY_H` | `58, 84` | the battery with its level under it |
| `BATTERY_FONT` | `Size(17, 10)` | the level, as 82% |

### The updates' notice beside the installed count, and the orange banner beside the category strip

| Name | Value | What it is |
|---|---|---|
| `NOTICE_FONT` | `Size(18, 13)` | the notice of updates, as 1 update |
| `NOTICE_RADIUS` | `8` | the notice's and the banner's frame |
| `NOTICE_PAD` | `(4, 10)` | around the notice: top and bottom, left and right |
| `UPDATE_FONT` | `Size(18, 13)` | the banner of a newer portal |
| `UPDATE_PAD` | `(4, 14)` | around the banner: top and bottom, left and right |

### The category strip

| Name | Value | What it is |
|---|---|---|
| `TAB_FONT` | `Size(24, 15)` | a category's name |
| `TAB_PAD` | `(10, 26)` | around a category's name: top and bottom, left and right |
| `TAB_RADIUS` | `10` | the corners of the open category's frame |
| `TAB_EDGE` | `Size(2, 1)` | the white frame of the open category |
| `TAB_GAP` | `6` | between the tabs, not scaled |

### The tiles

| Name | Value | What it is |
|---|---|---|
| `TILE_W, TILE_H` | `244, 270` | no text under the name: marks on the icon say its state (owner, 16-12-2026) |
| `ICON_PX` | `184` | the icon on a tile |
| `GAP` | `20` | between the tiles |
| `TILE_RADIUS` | `22` | the frame with the focus or under the mouse |
| `ICON_TOP` | `18` | the icon's distance from the tile's top |
| `MARK_PX` | `28` | a mark in the icon's lower corners: the triangle with a ! of an app that changes the board at the left, and the dot of an update or the symbol of what runs at the right |
| `REINSTALL_BADGE` | `36` | the circle of a reinstall on the icon |
| `NAME_FONT` | `Size(22, 15)` | the app's name on its tile |
| `NAME_GAP, NAME_H` | `12, 56` | the name under the icon: its distance from it and its room (two lines) |

### The Settings page

| Name | Value | What it is |
|---|---|---|
| `PILL_W` | `300` | a pill on the Settings page: a rounded rectangle (owner, 01-11-2026) as wide as an emulator manager's pill (owner, 04-12-2026) |
| `PILL_MIN_H` | `64` | the least height of a pill |
| `PILL_RADIUS` | `16` | a pill's corners |
| `PILL_ALPHA` | `150` | a pill that is not active (no focus, no mouse) shows the wallpaper through it |
| `PILL_PAD` | `6` | around a pill's value and caption |
| `PILL_VALUE_FONT` | `Size(22, 14)` | a pill's value |
| `PILL_CAPTION_FONT` | `Size(13, 11)` | a pill's caption under its value |
| `SETTING_H` | `84` | a pill on the Settings page: its value and its caption, this high (owner, 04-12-2026) |
| `SETTING_COLUMNS` | `5` | the Settings page's pills in rows of this many (owner, 04-12-2026) |
| `SETTING_GAPS` | `(24, 14)` | between the pills: across and down |
| `SETTINGS_GAP` | `16` | between the Settings heading and the pills |

### The line at the bottom that says what the keys do

| Name | Value | What it is |
|---|---|---|
| `KEYS_FONT` | `Size(24, 16)` | what the keys and the buttons do |

### The intro: its parts as a share of the screen

| Name | Value | What it is |
|---|---|---|
| `LOGO_SHARE` | `0.26` | the intro's icon: this part of the screen's shorter side |
| `INTRO_NAME` | `(0.055, 18)` | the suite's name: this part of the screen's height, at least this many px |
| `INTRO_BANNER_FONT` | `(0.03, 14)` | the update banner on the intro |

### The Sys info window and the Portal Tour

| Name | Value | What it is |
|---|---|---|
| `VALUE_PX` | `300` | a value in the Sys info window wraps beyond this width |
| `SECTION_GAP` | `8` | over a Sys info section's heading, but the first |
| `TOUR_HINT_FONT, TOUR_HINT_PAD` | `16, 8` | the keys' line under the Portal Tour |

### The Wallpaper picker

| Name | Value | What it is |
|---|---|---|
| `PREVIEW_SIZE` | `(640, 360)` | the preview of a picture: 16:9 |
| `STEP_BUTTON` | `56` | the width of ◀ and ▶ |

## Icons

Every icon of the suite and where it is used. `tools/design_icons.py` reads most of this from the repository, so it stays current.

### The suite's icon

| Icon | File | Used for |
| --- | --- | --- |
| <img src="portal/images/bc250-windows-suite.webp" width="48" alt=""> | `portal/images/bc250-windows-suite.webp` | The portal's window icon and its tray icon. |
| <img src="portal/images/bc250-windows-suite-1024.webp" width="48" alt=""> | `portal/images/bc250-windows-suite-1024.webp` | The portal's intro. |
| <img src="portal/images/bc250-windows-suite-128.png" width="48" alt=""> | `portal/images/bc250-windows-suite-128.png` | The portal's menu entry and Desktop icon. |
| <img src="portal/images/apps/portal.webp" width="48" alt=""> | `portal/images/apps/portal.webp` | The portal's own tile. |
| <img src="docs/images/wiki-icon.webp" width="48" alt=""> | `docs/images/wiki-icon.webp` | The wiki's header logo, its home page's footer and its favicon (with the .png). |
| <img src="dev/nrt/images/nexus-release-tool.webp" width="48" alt=""> | `dev/nrt/images/nexus-release-tool.webp` | Every development app's icon in dev/<name>/images/: the Nexus drawing, as Nexus's apps have it. |

### The category icons

Every app has the icon of its category. `icons/categories.toml` assigns them, and `tools/sync_icons.py` copies each category's icon from `icons/<category>/` to the app's `images/`, the portal's `images/apps/` and `images/categories/`, and the wiki. The wiki's App categories page shows each app with its icon.

| Icon | Category | Apps |
| --- | --- | --- |
| <img src="icons/gaming/gaming-128.png" width="64" alt=""> | Gaming | Win DatStation (`datstation`)<br>Win Game Loader (`loader`)<br>Win KytyPS5 Manager (`kytyps5`)<br>Win PCSX2 Manager (`pcsx2`)<br>Win PPSSPP Manager (`ppsspp`)<br>Win PS Remote Play (`consoles`)<br>Win PlayStation Quiz (`quiz`)<br>Win RPCS3 Manager (`rpcs3`)<br>Win Vita3K Manager (`vita3k`)<br>Win XB Remote Play (`clb`)<br>Win Xenia Manager (`xenia`)<br>Win shadPS4 Manager (`shadps4`) |
| <img src="icons/graphics/graphics-128.png" width="64" alt=""> | Graphics | Win GPU Driver (`driver`)<br>Win Game Benchmark (`benchmark`)<br>Win Upscaler Manager (`upscaler`) |
| <img src="icons/management/management-128.png" width="64" alt=""> | Management | Win CEC Manager (`cec`)<br>Win Controller Manager (`controller`)<br>Win Password Manager (`password`)<br>Win SFTP Manager (`sftp`)<br>Win Screen Manager (`turing`)<br>Win Webcam Manager (`webcam`) |
| <img src="icons/sustainable/sustainable-128.png" width="64" alt=""> | Sustainable | EFI Bootloader (`bootloader`)<br>Win Board Test (`check`)<br>Win CU Unlock (`compute`)<br>Win Core Unlock (`cores`)<br>Win Memory Manager (`vram`)<br>Win SSD Check (`ssd`)<br>Win System Overlay (`overlay`) |
| <img src="icons/system/system-128.png" width="64" alt=""> | System | Logwatch Manager (`logwatch`)<br>Win BIOS Reader (`bios`)<br>Win Garbage Remover (`garbage`)<br>Win Quickfix (`quickfix`)<br>Win Settings Manager (`settings`) |

### The portal's symbols

Drawn with QPainter in the portal's `glyphs.py`, in the theme's text color. Each function draws one.

| Name | What it shows |
| --- | --- |
| `install` | An arrow down into a tray. |
| `reinstall` | A circular arrow. |
| `uninstall` | A waste bin. |
| `refresh` | Two arrows that chase each other around a circle. |
| `chip` | A processor: a square with pins on every side. |
| `install_apps` | Three apps of a grid of four, an arrow down in the place of the fourth. |
| `install_updates` | A circular arrow around an arrow down. |
| `menu` | ☰: three bars. |
| `minimize` | A bar: the portal hides in the system tray. As bold as the close symbol beside it. |
| `close` | A cross: the portal's exit. |
| `book` | An open book: the wiki. |
| `play` | A play triangle in a circle: the Portal Tour. |
| `globe` | A globe: the website. |
| `changelog` | A clock: the changelog. |
| `steam` | Steam: a disc with a piston's rod cut out of it, a large ring at its head and a small one at its foot. |
| `discord` | Discord: a round, wide face on two short legs, its two eyes cut out of it. |
| `folder` | A folder: the file manager. |
| `youtube` | A screen with a play triangle. |
| `twitch` | Twitch: a speech bubble with its lower right corner cut off, a tail at the bottom left and two eyes inside. |
| `github` | GitHub: a disc with a cat cut out of it, its head with two ears, its body and its tail. |
| `bluetooth` | The Bluetooth rune. |
| `network` | Three arcs over a dot: the network. |
| `volume` | A loudspeaker with two waves of sound: the volume. |
| `screen` | A screen on its foot: the display. |
| `camera` | A camera: the screenshot app. |

### The desktop style's icons

Icons the apps take from the desktop's style or icon theme, so they look different on every desktop. The name is Qt's standard pixmap or the icon theme's name.

| Name | Used by |
| --- | --- |
| `SP_MessageBoxInformation` | Nexus Dependencies for Windows |

### Material Design icons in the wiki

Drawn by MkDocs Material in the wiki's colors.

| Icon | Name | Pages |
| --- | --- | --- |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/cast.svg" width="24" alt=""> | `material-cast` | Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/chip.svg" width="24" alt=""> | `material-chip` | What is the BC-250? |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/clipboard-check-outline.svg" width="24" alt=""> | `material-clipboard-check-outline` | Board Test: the script |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/code-braces.svg" width="24" alt=""> | `material-code-braces` | Development |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/download.svg" width="24" alt=""> | `material-download` | Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/eye-off-outline.svg" width="24" alt=""> | `material-eye-off-outline` | Privacy |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/gamepad-variant.svg" width="24" alt=""> | `material-gamepad-variant` | Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/github.svg" width="24" alt=""> | `material-github` | GitHub settings |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/play-circle-outline.svg" width="24" alt=""> | `material-play-circle-outline` | Portal Tour |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/record-rec.svg" width="24" alt=""> | `material-record-rec` | Recording and screenshots |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/shape-outline.svg" width="24" alt=""> | `material-shape-outline` | App categories |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/shield-lock-outline.svg" width="24" alt=""> | `material-shield-lock-outline` | Security |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/sitemap-outline.svg" width="24" alt=""> | `material-sitemap-outline` | Architecture and consistency |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/speedometer.svg" width="24" alt=""> | `material-speedometer` | Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/stethoscope.svg" width="24" alt=""> | `material-stethoscope` | Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/tag-outline.svg" width="24" alt=""> | `material-tag-outline` | Releases |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/toolbox-outline.svg" width="24" alt=""> | `material-toolbox-outline` | Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/tray-arrow-down.svg" width="24" alt=""> | `material-tray-arrow-down` | Install |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/trophy-outline.svg" width="24" alt=""> | `material-trophy-outline` | Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/view-dashboard-outline.svg" width="24" alt=""> | `material-view-dashboard-outline` | Dashboard |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/view-grid-outline.svg" width="24" alt=""> | `material-view-grid-outline` | The apps |

### Characters as icons

Characters of the font that the apps use as icons in labels and buttons.

| App | Characters |
| --- | --- |
| Portal | ▶ ◀ ● ☰ |
| Every app on core | ✓ ● ☰ ↻ |
| Nexus Dependencies for Windows | ✓ ✗ |
| Nexus Installer Tests | ✓ ✗ |
| Nexus Release Tool | ● ↓ ↑ |
| Win BIOS Reader | ▶ ↓ ↑ ← › |
| Win Board Test | ✔ ✖ ⚠ |
| Win Controller Manager | ✕ › △ ○ □ |
| Win Game Benchmark | ✓ ⚠ ▶ ■ ◀ |
| Win Game Loader | ☰ |
| Win PS Remote Play | ✓ ✗ |
| Win PlayStation Quiz | ★ |
| Win SFTP Manager | ↓ ↑ |
| Win Screen Manager | ↓ ↑ |
| Win Settings Manager | ☰ |
| Win System Overlay | ↓ ↑ |
| Win Webcam Manager | ● |
