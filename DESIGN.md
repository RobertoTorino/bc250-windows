<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Design

This page lists every color of the suite, where it is defined and what it is for. A text color shows a sample
sentence in that color. Any other color shows a block. These are the surfaces, fills, borders and lines. The samples
are SVG files in `design/colors/`. A text sample sits on a dark or a light backdrop, whichever its color reads on. A
color with an opacity shows over a checkerboard. This page writes it as `#rrggbbaa`, and the Qt code as `#aarrggbb`.
`tools/make_design.py` writes this page. Change the listing there and run it.

The page has three parts:

- The rules say what makes each design recognizable.
- The color families say why each tint of a hue is there.
- The listings after them say where each color is used.

## The rules

A design is recognizable by a few colors used the same way everywhere. A palette that holds every color does not
make it recognizable. The suite and the development apps each have their own design. Neither is carried over to the
other.

### BC250 Windows Suite

- **The identity** is the Windows design: a near-black window `#121214`, cards a step lighter and one amber,
  `#f5a524`. The wiki has the same colors. The font is Inter, with heavy titles. Every app has the icon of its
  category.
- **One theme for every app** comes from `core/bc250_core/theme.py`. The user chooses Portable, Gunmetal, Silver or
  Warm. Portable is the default. The theme gives the surfaces, text and accent below. In Portable, a border that
  shows under the mouse, with the focus or on what is chosen is the amber. In Gunmetal, Silver and Warm that border
  is silver, never the accent (owner, 05-11-2026). The thin border of every tooltip is the same color. An app adds no
  surface or text color of its own.
- **One state family** is the same in every theme. A state is an edge or a dot on the theme's surface. The family
  has these colors:
  - green `#2e7d32` for ok
  - orange `#ef6c00` for warn
  - red `#c62828` for bad
  - blue `#1565c0` for info
  - yellow `#fdd835` for running
  - gray `#3a3f4b` for neutral

  A header box or pill in the neutral state shows the blue as its edge (owner, 26-10-2026). It never shows the
  theme's dark edge color. The portal's pills are the exception (owner, 01-11-2026). They are rounded rectangles in a
  row that ends level with the suite's icon. They take the theme's window color at 59 %, so the wallpaper shows
  through. An active pill is solid and framed in the theme's outline. Active red `#8b0000` is a toggled-on state,
  never an error. Under the pointer it is `#a00000`.
- **Anything else is a deviation.** Color families below lists each one with where it is used. A new color goes
  into the family it belongs to, or it needs a reason here.

### The development apps

- **Nexus's design** is near-black ink `#010101`, silver text `#c0c0c0` and one teal `#17b6a7`. The teal is the
  icon's, and it colors every link, title and icon. Nothing else is used. A Nexus app takes Nexus's design (owner,
  26-10-2026). The font is Inter, with heavy titles.
- **The apps in `dev/`** have this design in their windows, and the Nexus icon. Nexus Release Tool is one of them.
  Their design comes from core's `nexus.py`, a theme for core's widgets. An app sets it with
  `create_app(theme=NEXUS)`. The theme has ink surfaces, silver text and the teal accent.
- **Their states**, such as the working tree and a build, use the apps' state family, since a build passes or fails
  there too.

## Color families

This part lists every tint of each hue in the BC250 Windows Suite, and why it is there. The **Kind** column says what a tint is:

- *the family* is the suite's state color
- *text tint* is its lighter tint for text on a dark surface
- *brand or icon* is a color that belongs to something else, such as a ported tool or an icon
- *hardware* is a color the device shows
- *deviation* is a second color for a job the family already has a color for

There is no deviation.

### Amber

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#f5a524](design/colors/block-f5a524.svg) | `#f5a524` | the family | The suite's accent: selection, focus and the main action. It is the wiki's link color too. |
| ![#cd8b22](design/colors/block-cd8b22.svg) | `#cd8b22` | the family | The darker amber, in the wiki. |

### Red

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#c62828](design/colors/block-c62828.svg) | `#c62828` | the family | Bad: failed, an error or a problem. |
| ![#8b0000](design/colors/block-8b0000.svg) | `#8b0000` | the family | Active red: a toggle button of core while its state is on. It is not an error. |
| ![#a00000](design/colors/block-a00000.svg) | `#a00000` | the family | Active red under the pointer. |

### Orange and yellow

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | the family | Warn. |
| ![#fdd835](design/colors/block-fdd835.svg) | `#fdd835` | the family | Running. |

### Green

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#2e7d32](design/colors/block-2e7d32.svg) | `#2e7d32` | the family | Ok: passed and valid. |

### Blue

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#1565c0](design/colors/block-1565c0.svg) | `#1565c0` | the family | Info. A header box or pill in the neutral state has it as its edge. |
| ![#1d4f91](design/colors/block-1d4f91.svg) | `#1d4f91` | brand or icon | Steam artwork drawn from an icon: the accent when the icon gives no bright color. |

### Purple

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#6a1b9a](design/colors/block-6a1b9a.svg) | `#6a1b9a` | the family | A color core offers for the edge of a box. |

## The apps

The theme, the state colors and the style sheets are in `core/bc250_core/theme.py`. Core is bundled per app. The
user picks one theme, and it holds for every app. The themes are Portable, Gunmetal, Silver and Warm.

### Portable (dark, the default)

Text colors:

- `#f5f4f0` Text on every surface.

  ![Sample text in #f5f4f0](design/colors/text-f5f4f0.svg)

- `#848382` Muted text: versions, hints, placeholders and disabled buttons. It mixes the text and window colors.

  ![Sample text in #848382](design/colors/text-848382.svg)

- `#141414` Text on the accent (selected rows and items).

  ![Sample text in #141414](design/colors/text-141414.svg)

- `#f5a524` Links.

  ![Sample text in #f5a524](design/colors/text-f5a524.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#121214](design/colors/block-121214.svg) | `#121214` | Window and dialog background, and the selected tab. |
| ![#1d1e22](design/colors/block-1d1e22.svg) | `#1d1e22` | Text fields, lists, tables, tooltips, progress bars and scroll bars. It is also the bottom of a button's sheen. |
| ![#292b31](design/colors/block-292b31.svg) | `#292b31` | Every other row of a list or table. It is also the top of a button's sheen, and scroll bar handles use it. |
| ![#353840](design/colors/block-353840.svg) | `#353840` | Palette light, the button face 30 % lighter. |
| ![#35383f](design/colors/block-35383f.svg) | `#35383f` | Borders and shadows. |
| ![#f5a524](design/colors/block-f5a524.svg) | `#f5a524` | Amber, the accent: selection, progress. The theme has no outline of its own. So the amber is also the border under the mouse, with the focus and of the chosen tab or item. |

### Gunmetal (dark)

Text colors:

- `#d9dde2` Text on every surface.

  ![Sample text in #d9dde2](design/colors/text-d9dde2.svg)

- `#82868b` Muted text: versions, hints, placeholders and disabled buttons. It mixes the text and window colors.

  ![Sample text in #82868b](design/colors/text-82868b.svg)

- `#ffffff` Text on the accent (selected rows and items).

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

- `#7e97ad` Links.

  ![Sample text in #7e97ad](design/colors/text-7e97ad.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#2b2f34](design/colors/block-2b2f34.svg) | `#2b2f34` | Window and dialog background, and the selected tab. |
| ![#22262a](design/colors/block-22262a.svg) | `#22262a` | Text fields, lists, tables, tooltips, progress bars and scroll bars. |
| ![#292d32](design/colors/block-292d32.svg) | `#292d32` | Every other row of a list or table. |
| ![#4a5058](design/colors/block-4a5058.svg) | `#4a5058` | Button face, top of its sheen. Scroll bar handles use it too. |
| ![#3b4048](design/colors/block-3b4048.svg) | `#3b4048` | Button face, bottom of its sheen. |
| ![#606872](design/colors/block-606872.svg) | `#606872` | Palette light, the button face 30 % lighter. |
| ![#14171a](design/colors/block-14171a.svg) | `#14171a` | Borders and shadows. |
| ![#7e97ad](design/colors/block-7e97ad.svg) | `#7e97ad` | Accent: selection, progress. |
| ![#c0c4c9](design/colors/block-c0c4c9.svg) | `#c0c4c9` | Silver outline: the border under the mouse, with the focus and of the chosen tab or item (owner, 05-11-2026). |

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

- `#e3dfd8` Text on every surface.

  ![Sample text in #e3dfd8](design/colors/text-e3dfd8.svg)

- `#8c8984` Muted text: versions, hints, placeholders and disabled buttons.

  ![Sample text in #8c8984](design/colors/text-8c8984.svg)

- `#1b1a18` Text on the accent.

  ![Sample text in #1b1a18](design/colors/text-1b1a18.svg)

- `#b59a6e` Links.

  ![Sample text in #b59a6e](design/colors/text-b59a6e.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#35332f](design/colors/block-35332f.svg) | `#35332f` | Window and dialog background, and the selected tab. |
| ![#292826](design/colors/block-292826.svg) | `#292826` | Text fields, lists, tables, tooltips, progress bars and scroll bars. |
| ![#302e2b](design/colors/block-302e2b.svg) | `#302e2b` | Every other row of a list or table. |
| ![#57534d](design/colors/block-57534d.svg) | `#57534d` | Button face, top of its sheen. Scroll bar handles use it too. |
| ![#45423d](design/colors/block-45423d.svg) | `#45423d` | Button face, bottom of its sheen. |
| ![#716c64](design/colors/block-716c64.svg) | `#716c64` | Palette light, the button face 30 % lighter. |
| ![#181716](design/colors/block-181716.svg) | `#181716` | Borders and shadows. |
| ![#b59a6e](design/colors/block-b59a6e.svg) | `#b59a6e` | Accent: selection, progress. |
| ![#c0c4c9](design/colors/block-c0c4c9.svg) | `#c0c4c9` | Silver outline: the border under the mouse, with the focus and of the chosen tab or item (owner, 05-11-2026). |

### State colors

A state shows as a colored edge or dot on the theme's surfaces. It looks the same in every theme.

Text colors:

- `#2e7d32` Green: Passed, a valid entry.

  ![Sample text in #2e7d32](design/colors/text-2e7d32.svg)

- `#c62828` Red: Failed, errors and problems in every app. An example is the Nexus Release Tool's bad tags.

  ![Sample text in #c62828](design/colors/text-c62828.svg)

- `#ffffff` Bright text, the palette's BrightText. It is the text on the state colors.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#2e7d32](design/colors/block-2e7d32.svg) | `#2e7d32` | Green, ok. It colors a state's edge or dot. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | Orange, warn. The portal's stage pill has it too. |
| ![#c62828](design/colors/block-c62828.svg) | `#c62828` | Red, bad. |
| ![#1565c0](design/colors/block-1565c0.svg) | `#1565c0` | Blue, info. |
| ![#3a3f4b](design/colors/block-3a3f4b.svg) | `#3a3f4b` | Gray, neutral. |
| ![#6a1b9a](design/colors/block-6a1b9a.svg) | `#6a1b9a` | Purple, a color core offers for the edge of a box. |
| ![#fdd835](design/colors/block-fdd835.svg) | `#fdd835` | Yellow, running: never confused with a failed (red) state. |
| ![#8b0000](design/colors/block-8b0000.svg) | `#8b0000` | Active red: a toggle button of core while its state is on. |
| ![#a00000](design/colors/block-a00000.svg) | `#a00000` | Active red on hover. |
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

- `#f5a524` Suite soft, the amber: links, page icons, the icons on the home page's cards, footer column headings and a plain button on the page.

  ![Sample text in #f5a524](design/colors/text-f5a524.svg)

- `#141414` Text on the amber: the stage pill, the Download button and what is under the pointer.

  ![Sample text in #141414](design/colors/text-141414.svg)

- `#1d1e22` Suite deep: a button's text on hover in the dark and raised sections.

  ![Sample text in #1d1e22](design/colors/text-1d1e22.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#292b31](design/colors/block-292b31.svg) | `#292b31` | Suite primary, the raised surface: Material's primary color, table headings and the Get started section. |
| ![#f5a524](design/colors/block-f5a524.svg) | `#f5a524` | Suite secondary, the amber: the accent, the stage pill and the Download button. The accent shows as hover rings on linked images. It is also the lighter main color. |
| ![#cd8b22](design/colors/block-cd8b22.svg) | `#cd8b22` | The darker amber, as the darker main color. |
| ![#f5a5241a](design/colors/block-f5a5241a.svg) | `#f5a5241a` | The amber at 10 %, behind what is under the pointer. |
| ![#f5a52440](design/colors/block-f5a52440.svg) | `#f5a52440` | The amber glow under the pictures at the top of the home page (25 %). |
| ![#1d1e22](design/colors/block-1d1e22.svg) | `#1d1e22` | Suite deep: header and tabs, the hero's top. |
| ![#121214](design/colors/block-121214.svg) | `#121214` | Suite ink: the page background, the dark section and the home page's footer. |
| ![#00000073](design/colors/block-00000073.svg) | `#00000073` | The shadow under the board and the controller at the top of the home page (45 %). |
| ![#ffffff](design/colors/block-ffffff.svg) | `#ffffff` | Button background on hover in the dark and raised sections. |
| ![#ffffff1f](design/colors/block-ffffff1f.svg) | `#ffffff1f` | Behind a link in the header under the pointer (12 %). |
| ![#00000040](design/colors/block-00000040.svg) | `#00000040` | The shadow under a button under the pointer (25 %). |
| ![#00000059](design/colors/block-00000059.svg) | `#00000059` | The strip with the notice at the bottom of the home page's footer (35 %). |

## The development apps

Nexus's design, in the windows of the apps in `dev/`.

### Nexus Release Tool

The release tool's window takes Nexus's colors as a theme for core's widgets. It sets them with `create_app(theme=NEXUS)`. Its style is in `dev/nrt/nexus_release_tool/style.py`. Its states are the apps' state family.

Text colors:

- `#c0c0c0` Silver: the text, the title, the boxes' values and captions, the buttons, the tabs and the fields.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#010101` Ink: text on the teal accent (a selected row).

  ![Sample text in #010101](design/colors/text-010101.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#010101](design/colors/block-010101.svg) | `#010101` | Ink: the window, the header, the dialogs and every other row of a table. It is also the bottom of a button's or a box's sheen. |
| ![#0f0f0f](design/colors/block-0f0f0f.svg) | `#0f0f0f` | Main color: the fields, lists and tables. It is also the top of a button's or a box's sheen. |
| ![#17b6a7](design/colors/block-17b6a7.svg) | `#17b6a7` | Teal, the accent. It colors the selection and the outline of a selected cell or a focused field. A button or pill under the pointer takes it too. So do the main actions, such as **Commit**, **Start new release** and **Retract**, and the progress bar. |
| ![#80808066](design/colors/block-80808066.svg) | `#80808066` | Dimmed silver at 40 %. It colors the borders of the fields, boxes, tabs and buttons, and a box's neutral edge. |

## The apps' own colors

These colors come on top of the theme. They are in the code that uses them.

### The portal and the development apps

Text colors:

- `#c0c0c0` Portal: the hint over the Portal Tour's video, on black.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#1b1b1b` Nexus Release Tool: a note on a state color.

  ![Sample text in #1b1b1b](design/colors/text-1b1b1b.svg)

- `#2e7d32` Installer Tests: passed.

  ![Sample text in #2e7d32](design/colors/text-2e7d32.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#04060c](design/colors/block-04060c.svg) | `#04060c` | Portal: the intro's backdrop. |
| ![#1b1b1b](design/colors/block-1b1b1b.svg) | `#1b1b1b` | Portal: the outline of the update badge on a tile. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | Portal: behind the hint over the Portal Tour's video. |
| ![#80808028](design/colors/block-80808028.svg) | `#80808028` | Portal: a category tab on hover (16 %). |

## Tools

`tools/portal_screenshot.py` takes the portal's picture in the suite's own theme, so it has no colors of its own.

## Icons

Every icon of the suite and where it is used. `tools/design_icons.py` reads most of this from the repository, so it stays current.

### The suite's icon

| Icon | File | Used for |
| --- | --- | --- |
| <img src="portal/images/bc250-windows-suite.webp" width="48" alt=""> | `portal/images/bc250-windows-suite.webp` | The portal's header (a click opens the wiki), its window icon and its tray icon. |
| <img src="portal/images/bc250-windows-suite-1024.webp" width="48" alt=""> | `portal/images/bc250-windows-suite-1024.webp` | The portal's intro. |
| <img src="portal/images/bc250-windows-suite-128.png" width="48" alt=""> | `portal/images/bc250-windows-suite-128.png` | The portal's menu entry and Desktop icon. |
| <img src="portal/images/apps/portal.webp" width="48" alt=""> | `portal/images/apps/portal.webp` | The portal's own tile. |
| <img src="docs/images/wiki-icon.webp" width="48" alt=""> | `docs/images/wiki-icon.webp` | The wiki's header logo, its home page's footer and its favicon (with the .png). |
| <img src="dev/nrt/images/nexus-release-tool.webp" width="48" alt=""> | `dev/nrt/images/nexus-release-tool.webp` | Every development app's icon in dev/<name>/images/: the Nexus drawing, as Nexus's apps have it. |

### The category icons

Every app has the icon of its category. `icons/categories.toml` assigns them, and `tools/sync_icons.py` copies each category's icon from `icons/<category>/` to the app's `images/`, the portal's `images/apps/` and `images/categories/`, and the wiki. The wiki's App categories page shows each app with its icon.

| Icon | Category | Apps |
| --- | --- | --- |
| <img src="icons/gaming/gaming-128.png" width="64" alt=""> | Gaming |  |
| <img src="icons/graphics/graphics-128.png" width="64" alt=""> | Graphics |  |
| <img src="icons/management/management-128.png" width="64" alt=""> | Management |  |
| <img src="icons/sustainable/sustainable-128.png" width="64" alt=""> | Sustainable |  |
| <img src="icons/system/system-128.png" width="64" alt=""> | System |  |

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
| `SP_BrowserReload` | Nexus Dependencies for Windows |
| `SP_MessageBoxInformation` | Nexus Dependencies for Windows |
| `view-refresh` | Nexus Dependencies for Windows |

### Material Design icons in the wiki

Drawn by MkDocs Material in the wiki's colors.

| Icon | Name | Pages |
| --- | --- | --- |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/chip.svg" width="24" alt=""> | `material-chip` | What is the BC-250? |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/code-braces.svg" width="24" alt=""> | `material-code-braces` | Development |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/cog-outline.svg" width="24" alt=""> | `material-cog-outline` | System, Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/download.svg" width="24" alt=""> | `material-download` | Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/expansion-card.svg" width="24" alt=""> | `material-expansion-card` | Graphics, Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/eye-off-outline.svg" width="24" alt=""> | `material-eye-off-outline` | Privacy |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/gamepad-variant.svg" width="24" alt=""> | `material-gamepad-variant` | Gaming, Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/github.svg" width="24" alt=""> | `material-github` | GitHub settings |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/leaf.svg" width="24" alt=""> | `material-leaf` | Sustainable, Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/play-circle-outline.svg" width="24" alt=""> | `material-play-circle-outline` | Portal Tour |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/shape-outline.svg" width="24" alt=""> | `material-shape-outline` | App categories |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/shield-lock-outline.svg" width="24" alt=""> | `material-shield-lock-outline` | Security |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/sitemap-outline.svg" width="24" alt=""> | `material-sitemap-outline` | Architecture and consistency |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/tag-outline.svg" width="24" alt=""> | `material-tag-outline` | Releases |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/tray-arrow-down.svg" width="24" alt=""> | `material-tray-arrow-down` | Install |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/tune-variant.svg" width="24" alt=""> | `material-tune-variant` | Management, Tools for every part of the board. { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/view-dashboard-outline.svg" width="24" alt=""> | `material-view-dashboard-outline` | Dashboard |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/view-grid-outline.svg" width="24" alt=""> | `material-view-grid-outline` | The apps |

### Characters as icons

Characters of the font that the apps use as icons in labels and buttons.

| App | Characters |
| --- | --- |
| Portal | ● ☰ |
| Every app on core | ✓ ● ↻ |
| Nexus Dependencies for Windows | ✓ ✗ |
| Nexus Installer Tests | ✓ ✗ |
| Nexus Release Tool | ✓ ▶ ● ↓ ↑ |
