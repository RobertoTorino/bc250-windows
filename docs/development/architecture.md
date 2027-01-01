<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-sitemap-outline:</span>

# Architecture and consistency

Once you know one app of the suite, you can find your way in every other one. Each app has the same parts:

- the same folders and files
- the same start-up
- the same window templates
- the same installer
- the same tests

A new app starts as a copy of that structure. This chapter describes the structure. It also lists the checks that
keep it in place.

## Principles

- **One layout.** Every app folder looks the same, without an extra folder around it.
- **One way to do a thing.** Shared code lives in `bc250_core`. An app adds only what is its own.
- **Our tools, not Windows.** The suite answers for the portal and its apps. A part of Windows is in scope only
  where one of our apps uses it. Its updates are Windows's.
- **Not limited to one setup.** Apps read what the hardware reports and offer every option it supports. The
  owner's board and TV are test data, not the target.
- **Released code is the baseline.** Moving code must not change what an app does. Prove it with the tests, the
  installer tests and screenshots.
- **Checked by CI.** Each rule below names the check that enforces it. A mistake then fails a test instead of
  waiting for a review.

## The app folder

The repository is the suite, with `core/` and its tools in `tools/`. This chapter writes paths from the root of the
repository. The folder name is the app's key. The suite uses that same name in these places:

- `portal/apps.toml`
- the release tag (`win-<name>-v<x.y.z>`)
- the installer test
- the wiki chapter

```
apps/<name>/
├── <package>/                 the Python package, directly in the app folder
│   ├── __init__.py            APP_NAME, APP_ID, __version__, ROOT, LOGO_PATH, INFO
│   ├── __main__.py            start-up: python -m <package>
│   ├── main_window.py         the window
│   └── ...                    the app's own modules, and data it reads (a catalog, tables)
├── images/                    <app-id>.webp (512 px) and <app-id>-128.png for a shortcut in Steam
├── tests/                     conftest.py and test_*.py
├── install.ps1                install, update and uninstall for your own user
├── run.ps1                    start it from the checkout
├── requirements.txt           runtime Python packages (PyQt6, ...)
├── requirements-dev.txt       -r requirements.txt plus pytest
├── VERSION                    the version: the single source
├── CHANGELOG                  the history, newest first
├── LICENSE                    GPL-3.0-or-later, or the app's own license
├── .gitignore
└── README.md                  title, one paragraph, link to the manual, license
```

- The **package** sits directly in `apps/<name>/`. It never sits in a wrapper folder such as
  `apps/<name>/<name>/<package>`.
- `<name>` is a short name for the app.
- The package name is the app's name without its Win prefix, written as a Python identifier. Win Fan Control would
  be `fan_control`.
- The short name may also differ from the app's name, so that no folder has the name test.
- **Data** the package reads ships inside the package. It may also sit next to the package in the app folder. It
  never sits one folder up from where the installer copies the app.
- An app with a script as its engine keeps that script in the app folder too.
- **No placeholder folders** for future work. Plans and status stay out of the app and the wiki.

`tools/tests/test_layout.py` checks that the packages and `images/` sit at the app root, with no wrapper folder.
CI's `rules` job checks the rest:

- `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore` in every folder
- LF line endings
- executable `.sh` files, which `bash -n` can read

A development app in `dev/` does not need a `VERSION`, because the suite never releases it.

## The package

`__init__.py` holds the app's constants. It holds nothing that needs Qt:

```python
APP_NAME = "Win Example"
APP_ID = "win-example"
EXE_NAME = "Win-Example"                  # the program's file name in a release
SUITE = "bc250-windows-suite"
__version__ = "0.1.0"                     # equal to VERSION; tools/check_versions.py checks it

from pathlib import Path

from bc250_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="win-example-v",
               settings_org=SUITE, settings_ini=True)
```

`__main__.py` starts every app the same way, in three steps:

1. `create_app()` sets the names, style, fonts and icon, and starts [the app's log](#every-app-has-a-log). With it, the
   mouse wheel changes a list, a number field or a slider only after a click on it.
2. `instance.already_running()` brings an open window to the front instead of opening a second one.
3. `exec_app()` runs the event loop and handles SIGTERM. It hides the terminal that `run.ps1` runs in, and shows it again
   when the app ends.

```python
def main() -> int:
    app = create_app(INFO, sys.argv[1:])
    if instance.already_running(INFO.app_id):
        return 0
    window = MainWindow()
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)
```

Some apps open what the command line names, such as a file, or a host and port. A second start of such an app hands
those arguments to the open window instead of losing them:

- `instance.already_running(INFO.app_id, args)` sends them along.
- `instance.serve(INFO.app_id, window, on_args=...)` gives them to the running window.
- The window opens them as it would at start-up. Win shadPS4 Manager, for example, opens the package in Extract PKG.

Another app may ask an open app to close, as Win Game Benchmark does with the portal before a series:

- `instance.serve(INFO.app_id, window, busy=..., on_quit=...)` lets it answer.
- `instance.ask(app_id, instance.BUSY)` answers "yes" or "no". `instance.ask(app_id, instance.QUIT)` answers "yes"
  when the app closes, and "no" while it is busy.
- An app served without these answers neither.

`--version` prints the app's version and the core it runs on.

### Every app has a log

The log shows what the app and its user did before something went wrong. It is
`%LOCALAPPDATA%\bc250-windows-suite\<app-id>\<app-id>.log`. `create_app()` and `exec_app()` take care of it. They write
these lines by themselves:

- the start, with the versions of the app, core, Python, PyQt and Windows, and the end
- every error the code does not catch, in the window, in a thread and while Python cleans up, with its traceback
- Qt's own warnings
- a crash of Python itself, which the app's next start puts in the log
- the messages a window shows, through `say()` and core's `MessageBox`
- each press of a button and each choice in a menu, before what it does
- the answer to a question, with the question
- each run as administrator, with its exit code
- each change on core's settings page

Every line has the same tags, so [Logwatch Manager](../apps/logwatch.md) finds it:

```text
27-12-2026 20:47:12.345 Logwatch | INFO | Win Game Loader | ACTION | Play: Far Cry 6
```

The fourth part says what kind of line it is.

| Kind | What it is | Written with |
|---|---|---|
| `START`, `END` | The app starts or ends | core |
| `ACTION` | What the user did | `applog.action()` |
| `RESULT` | What came of it, or an error | `applog.result()` |
| `CHANGE` | A setting that is different now | `applog.change()` |

The app adds what the user does and what went wrong, with these functions. A line without a kind is a `RESULT`. A
failure has the level `ERROR`, from `applog.result(text, logging.ERROR)` or `say(text, logging.ERROR)`. The function
`applog.once()` is for something that fails at every look, such as a sensor.

A warning or an error that keeps coming gets one line a minute, with how many times it came. A message that counts
seconds gets one line.

A log never holds a password, a key, an account name or a typed search. An app whose messages can name one sets
`private_messages=True` in its `AppInfo`. Core then leaves its messages and questions out of the log. The app writes its
own lines without the private part.

The log has the words on a pressed button. When those words are somebody's data, such as a host or a place, the app
gives the button another name with `presses.named(button, "Host")`.

An `except` that catches every error writes what it caught. When that says nothing new, its comment starts with
`silent:` and the reason.

An app that also wants to show an uncaught error gives a function to `applog.on_error()`. It never sets
`sys.excepthook` itself.

`tools/tests/test_app_logs.py` starts the log of every app. It fails when the start, the end, a pressed button or an
uncaught error is missing. It also fails on an `except` that has neither a line in the log nor
`silent:`.

## The window

A new app gets [the full-screen window](#the-full-screen-window), which has a header of its own. A window built
with core's `AppHeader`, such as that of most game managers, starts with the header below. This header starts at the
left edge and has no icon.

The first row has the name and no other words. The title shows no version. The right end of the row holds these
symbols:

- the app's state, which a click shows in words
- the actions
- the info symbol, which a click opens to show the version and what the app does

The second row has the status boxes and the action pills. A row holds five boxes and pills at most. The rest goes on a
row under it, which `header.add_row()` gives. No action pill stands alone in the first row.

```
Win Example                                      (✓) (↻) (i)
┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
│  6.0 GiB │ │   on     │ │  1.0.0.0 │ │    —     │
└──────────┘ └──────────┘ └──────────┘ └──────────┘
```

An app builds it like this:

```python
from bc250_core.symbols import StateInfo, check
from bc250_core.widgets import AppHeader, MetricBox

header = AppHeader(APP_NAME, __version__, ABOUT)   # the info symbol: the version, then ABOUT
self.badge = StateInfo("State", check, GREEN, ORANGE)
header.add_action(self.badge)              # the state's symbol, at the right end
header.add_action(self.refresh_button)     # after it, before the info symbol
for box in (self.vram_box, self.gtt_box):
    header.add_second(box)                 # the second row, left to right
header.add_second(self.apply_pill)         # the action pills after the boxes
more = header.add_row()                    # a row under it, when the second holds five already
layout.addLayout(header)
```

### The full-screen window

A new app's window is the full-screen window, in the portal's look. `PagedWindow` in core's `full/pages.py` is its
template, and `tools/new_app.py` starts an app with it:

```
Win Example                                                        (☰) (–) (×)
CPU 4% 44°C | GPU 1% 46°C | VRAM 1.2 of 8.0 GB | RAM 10.4 GB free | the time
(●) (■) (↻) (i)                                            [ One ] [ Two ]
──────────────────────────────────────────────────────────────────────────────
┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│     box      │ │     box      │ │     box      │ │     box      │
└──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘
                              one short line
               A / Enter Choose   LB / RB Page   ☰ Settings   B / Esc Close
```

- **A `Page`** has a name, its symbols at the left, its contents and one short line for the bottom.
- **The page buttons** are there from two pages on. LB and RB go from page to page.
- **The contents** come from `rows()`. Each row has equal places over the whole width.
- **`ValueBox`** shows what the app reads. A color becomes its frame.
- **`ActionButton`** is a button of two lines, a word over what it works on.
- **`StateButton`** is an `ActionButton` with a frame in the color of its state, and a caption that names it.
- **`Output`** shows what a step prints.
- **`Table`** shows rows to read. The arrow keys and a controller go through them, and leave the table at its edges.
- **The footer** is a few words in the header, for whose work the app runs on. They stand after the title and a
  divider. An SVG file as `logo` stands after the words.
- **The sizes** are in `full/design.py`. They follow the window's height, so an app sets none of its own.
- **The colors** are `THEME` of core's `gaming.py`, CU Unlock's black with the suite's amber.

```python
from bc250_core.full import glyphs
from bc250_core.full.pages import Page, PagedWindow, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton

class MainWindow(PagedWindow):
    def __init__(self):
        super().__init__(INFO, WIKI_URL)
        self.box = ValueBox("Status")
        again = SymbolButton(glyphs.refresh, "Read it again")
        again.clicked.connect(lambda: self.look())
        self.set_pages(Page("Status", (again, InfoSymbol("What the app does.")), rows([self.box]), "One short line."))

    def look(self):                         # at every look at the board, every 3 seconds
        ...
```

The window is light on the board, because a game needs the board's power. It has no animations. It reads the board only
while it has the focus. An app that has to watch something behind a game says so in `watching()`.

The title row has a house symbol, left of Settings. It brings the portal to the front, or starts a closed portal
(`portal_link`). The app stays open. Without an installed portal the symbol does not show. Some apps close the portal
for their own work, as Win Game Benchmark does during a series. Such an app says why the portal stays closed in
`portal_stays_closed()`.

The app starts it with `create_app(INFO, args, theme=THEME)`, `Keys(app)` of `full/keys.py` and `window.open()`.

Menus and questions come from `full/popups.py`, at a size to read from the couch:

- **`Menu`** is a menu with symbols.
- **`confirm()`** asks one question.
- **`ask()`** shows a dialog of core's.
- **`MessageBox`** has the calls of Qt's QMessageBox, for a message or a question. `yes=` and `no=` name its buttons.

Each of them has the window's own black behind it. A hover text in these windows is 70 % dark, so the picture
under it shows through (`TIP_ALPHA` in `full/design.py`). An app without `FullWindow` calls `fit_screen()` once, which
sets the size of menus, questions and hover texts by the screen. The test `tools/tests/test_large_popups.py` fails on
an app that uses Qt's own small menu or message instead.

The module `full/before.py` asks before a game what to close. Its `close()` closes the programs. Its `close_then()` also
waits until they are gone, for 15 seconds at most.

### One step as administrator

An app runs as its user. One step may need an administrator. For that step, the app starts a second copy of itself
through Windows' prompt. Core's `elevated.py` does that:

- `command()` gives the app's own command with other arguments.
- `Runner` starts it and reports its exit code. The window keeps drawing.

The second copy does that one step and opens no window. It accepts only the values the app itself can send.

### The card

A card is a small window with a few boxes and pills. `CardWindow` in core's `card.py` is its template:

```
Win Example                                      (✓) (↻) (i)
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│  box   │ │  box   │ │  pill  │ │  pill  │ │  pill  │
└────────┘ └────────┘ └────────┘ └────────┘ └────────┘
the page: what the card holds
```

- **The title row** holds the name. The state's symbol, the refresh symbol and the info symbol sit at its right
  end. A card gets its state's symbol as `state=StateInfo(...)`, from core's `symbols.py`.
- **The info symbol** shows the version and what the app does. In other windows it holds a text the window has no
  room for.
- **The rows** hold five boxes and pills at most. They are all as wide as the widest.
- **The width** is exactly a full row, so the fifth place ends at the right border. A place is 120 px at least.
- **The height** is what the page holds.
- **Hover texts:** a box or pill takes its tooltip together with its value.

```python
from bc250_core.card import CardWindow

class Window(CardWindow):
    def __init__(self):
        super().__init__(APP_NAME, __version__, "What the app does.")
        self.set_rows([self.one_box, self.two_box, self.on_pill, self.off_pill])   # a second list is a second row
        self.page.addWidget(self.note)

    def refresh(self):                      # the refresh symbol calls it
        ...
```

A card that needs another layout or width is an exception, and the owner's decision.

An app that builds the same layout in its own code uses the same sizes:

- no icon, the title at the left edge
- a 24 px bold title without the version
- the info symbol with the version in the title row
- 6 px between the rows

Below the header, the rest of the window uses core's widgets:

- `MetricBox` shows figures.
- `StatusPill` and `StatusText` show states: `ok`, `warn`, `bad`, `info` and `neutral`, in the theme's colors.
  There is no red. A failure is orange, `#ef6c00`, and `RED` in `theme.py` is that orange.
- `hint_label()` gives a short line under a control.
- `InfoButton` holds an explanation that would take up too much room. It is a round "i" in a thin ring, 28 px, at
  the end of the control's row. A click opens the text below it, with its links. The text stays until you click
  elsewhere. `RefreshButton` and `ShareButton` have the same look, which is CU Unlock's.
- `ActionPill` is an action. It shows the action in large type and what it works on under it, as the status boxes
  look. An action is never a small button.
- `accent_button()` is the page's main action.

A window carries no long lines of text. What needs more than a line goes behind the info symbol. The wiki chapter
has the rest. A window does not offer an action that is already applied. Its button is off until you pick another
value. Secondary windows get their title from `window_title()`.

The suite's theme is the look of the portal and of Win BIOS Reader. The suite's other apps have their own design. They
pass the black theme of core's `gaming.py` to `create_app()`.

The suite's theme is portable (the default), gunmetal, gunmetal-waves, silver or warm. You choose it in the portal. The
portal keeps it in `%APPDATA%\bc250-windows-suite\theme`. `create_app()` applies it to an app that passes no theme of
its own. An app that makes its own application calls core's `apply_theme()`. The window is black in every theme but silver.
The theme gives their colors to these parts:

- the window
- the buttons
- the tabs
- the fields

A status box, pill or banner is the theme's surface, with its state or color as a thick left edge
(`MetricBox.set_colour()`, `surface_style()`). It is never a filled box with white text. That way it reads in a
light and a dark theme alike. Text takes the theme's colors (`THEME.text`, `muted()`), not white or a fixed gray.

Some borders show only at certain times:

- under the mouse
- with the keyboard or controller focus
- on what is chosen, such as a tab or a page in a list

Each of those borders is the theme's outline, `OUTLINE` in `theme.py`, or `outline()` in the widgets. The outline
depends on the theme:

- a light silver on gunmetal, gunmetal-waves, warm and the black theme of `gaming.py`
- a darker silver on the light silver theme
- the amber accent on portable, which has no outline of its own

A `style.py` keeps its own color for fills and edges that are always there. It uses `OUTLINE` for those borders too. In
the full-screen window, what has the focus gets the accent instead.

The text of the dark themes is silver, `#c0c0c0`. `THEMES` holds the themes for an app. In the dark ones the pills
and buttons have CU Unlock's black sheen. Every menu is black there, a right-click menu too. `PORTAL_THEMES`
holds the portal's themes. The portal keeps its own pills and Qt's own menus. It passes its theme to `create_app()`
and `switch_theme()`. Nexus's development apps keep their own design, with its red and its filled symbols.

Gunmetal Waves is Gunmetal with slow wave lines behind the portal's main view. An app looks as in Gunmetal. The
lines are `WAVES`, a `WaveLook` in `theme.py`. They hold the lines' colors, the glow, the opacity, the speed and the
frame rate. Core's `WaveSurface` in `waves.py` draws them on one widget. The portal's view has one, and hides it
while a wallpaper shows. It draws each line's glow once, as a strip one column wide. Each frame stamps that strip
along the wave. That keeps a frame at about 5 ms on a 1920 x 1080 window. Frames come 10 times a second, and only
while the portal has the focus. Otherwise, the view keeps its last frame. An app without a `WaveSurface` filters and
draws nothing.

Gunmetal also has falling particles, which the portal's **Particles** pill turns on. They are `PARTICLES`, a
`ParticleLook` in `theme.py`. They hold the colors, the glow, the tail, the size, the speed and the frame rate.
The other themes have none. Core's `ParticleSurface` in `particles.py` draws them on one widget.
The portal's view has one. It shows the particles only while the pill is on and no wallpaper shows. Each particle
is a picture drawn once, its head under a tail of soft puffs. A frame only moves the pictures and draws them.
Frames come 20 times a second, and only while the portal has the focus. Otherwise, the view keeps its last frame.

Gunmetal's second kind is the drifting particles, which the **Particles II** pill turns on. They are `DRIFT`, a
`DriftLook` in `theme.py`. They hold the colors, the sizes and the share of each. They also hold how much the
particles follow the controller. Core's `DriftSurface` in `drift.py` is a `ParticleSurface`, so the same rules stop
its frames. Frames come 30 times a second. Each frame asks its `motion` how fast the controller turns. In the portal,
that is `Gamepad.turning()` in `gamepad.py`. pygame-ce has no call for the motion sensor. So `gamepad.py` asks the
SDL that pygame-ce has loaded, through `ctypes`. The sensor goes on at the first question. It goes off half a second
after the last one. The first question also turns on SDL's hints in `FULL_REPORTS`. Over Bluetooth on Windows, a
PlayStation controller has no motion sensor and no touchpad for SDL without them.

Every color of the portal is in `PORTAL_THEMES`. Its own colors are `PORTAL_COLORS`, the same in each of its
themes:

- the white boxes
- the tab strip's frame
- the marks on a tile
- the colors of the intro and the tour

The portal reads them with `colors()` in its `looks.py`. The portal's own code names no color.

The portal's sizes and fonts sit in one file, `portal/bc250_portal/design.py`. That file is the portal's default
design, beside its colors in `PORTAL_THEMES`. It holds the tiles, the symbols, the tabs, the pills, the margins and
every font size. Each size is in pixels on a window 1000 pixels high or higher. A lower window draws the view smaller.
A font never shrinks below its own smallest size, so it stays readable on a handheld. Change a size there, and the
whole portal follows.

Escape and a controller's B close an app's window. The controller also works the app. `__main__.py` turns this on right
after it makes the application. An app on the full-screen window calls `Keys(app)` of `full/keys.py`. Any other app of
the suite calls `exit_keys.install(app)` of core's `exit_keys`, which `Keys` builds on. The controller works like this:

- The d-pad and the left stick move the focus to the nearest control in that direction (`ExitKeys.nearest()`). They
  move through a list's rows and an open menu first.
- A sends Space to what has the focus. It sends Enter to an open menu, and to a list row without a box.
- LB and RB change the tab of the `QTabWidget` around the focus. They pass over each `ActionTab`. In a full-screen
  window they change the page.
- The touchpad moves the Windows pointer and clicks, through Windows' own mouse input (SendInput). That mouse is
  core's `VirtualMouse`. It moves at the speed of the portal's **Touchpad** setting (`portal_touch_speed()`).
- The portal keeps that setting in `%APPDATA%\bc250-windows-suite\bc250-windows-suite-portal.ini`.

A key that the window or one of its widgets takes for itself comes first. So an app's own Escape, such as back from
a page, keeps working. The window closes through its `closeEvent`, which still asks what it asks. In some apps the
controller belongs to something else. Such an app passes `controller=False`. A window that must keep every
key, such as a stream, sets the class attribute `exit_keys = False`.

An app may have its own color, in a `style.py` beside its window. The game managers share one look, core's
`gaming.py`, with the suite's amber. Their `style.py` takes it from there. The managers pass its black theme to
`create_app()`, so they stay black whatever theme you choose. Their states are round symbols from core's `symbols.py` at
the right end of the title row. The app's version is behind the info symbol after them, not in the title. These parts
take the color, over the theme:

- the main buttons
- the table headers
- the selection
- the links

The text on the color reads at 4.5:1 or more. On the amber it is dark, `#141414`. The color stays
easy on the eye. Without a `style.py`, the app takes the accent of its theme.

### Icons

Every app in a category has the same icon. The repository keeps each category's icon once, in `icons/<category>/`, at
1024, 512, 256 and 128 px. `icons/categories.toml` gives each app its category. It also names the icon's copies:

- `images/<app-id>.webp` (512 px) in the app
- `images/<app-id>-128.png` in the app
- the app's tile in `portal/images/apps/<name>.webp` (256 px)

The copies stay in the repository. So the installers, the portal and the wiki find them where they always did.

The icons are WebP, a fraction of the size of PNG. The apps show WebP through Qt, and the wiki shows it too. Only
the 128 px icon is PNG, because Steam or a desktop may not read WebP. These use the PNG:

- a Steam shortcut
- the Start-menu entry and the Desktop shortcut of a development app

The shortcuts of a released app show the icon inside its program, which the build makes from the WebP icon. In code,
`LOGO_PATH` is the WebP icon, which a notification shows too. `steam.shortcut_icon()` gives the PNG beside it.

To give a category a new icon, drop the new images in `icons/<category>/` and run
`.venv-windows/Scripts/python.exe tools/sync_icons.py`.
An image named `<category>-<size>` (any extension) replaces that size only. An image by any other name replaces
all four. The tool then does these steps:

1. It scales each image to its size.
2. It saves it as WebP under the category's names. The 128 px one is saved as PNG.
3. It removes the dropped file.
4. It writes the copies.

Images must be square. An image elsewhere works too:

```bash
.venv-windows/Scripts/python.exe tools/sync_icons.py --category sustainable --from ~/Pictures/leaf.png              # all four sizes
.venv-windows/Scripts/python.exe tools/sync_icons.py --category sustainable --from ~/Pictures/leaf-small.png --size 128
```

[Nexus Dashboard for Windows](dashboard.md#convert-icons) does the same from a window.
Run `.venv-windows/Scripts/python.exe tools/sync_icons.py --check` to list what is not converted or copied yet.
`tools/tests/test_icons.py` fails when a copy is out of date, or when an app icon has no category.

In the wiki, every page starts with an icon above its heading:

- An app's chapter shows the app's icon (`![Name](../assets/<app>/<app-id>.webp){ .app-logo }`).
- Every other page shows a symbol from Material Design Icons (`<span class="page-icon">:material-<name>:</span>`).
- The Home page starts with its pictures.

`tools/tests/test_mkdocs_hooks.py` fails on a page without one.

## Shared code: bc250_core

`core/bc250_core` holds what more than one app needs:

- the theme
- the widgets
- start-up
- settings
- help
- update checks
- platform helpers

Nothing in it imports an app. Each app passes its constants in as `AppInfo`. The module table is in
[Development](index.md#bc250_core).

Core is **bundled per app**. So each release runs on the core that its tests used. `tools/stage_app.py` copies
`bc250_core/` next to the package of every app that imports it. PyInstaller then builds the app's program from that
folder, so the program carries that core. The apps share no venv. Each program carries its own Python packages, such as
pygame-ce, the controller reader.

A package can import a module `_build_info`. `tools/stage_app.py` then writes that module, with the SHA-256 of each
engine script, such as `board-test.ps1`. Win Board Test checks its engine against it before every run.

Before you write a helper in an app, look in core. If two apps need the same code, move it into core and give it a
test. No app keeps a copy of a core module. `tools/tests/test_no_core_copies.py` fails on one.

## Steam shortcuts and their artwork

Some apps add something to Steam's library for Big Picture mode. They do it through core's `steam` module. The module
writes the shortcut in `shortcuts.vdf`. It writes its four pictures in `grid/`:

- portrait
- wide
- banner
- the logo Steam lays over the banner

`steam_art.draw_icon_art()` is for an app with no pictures of its own. It draws the pictures like this:

- The background is near black in the icon's own color, with a glow of it.
- The portrait and the wide picture show the icon with a title and a line under it.
- The banner shows the title centered.
- The icon file itself is the logo.

A new icon changes the cards by itself.

## Inside an app, and code style

### The technical layout of an app

Each module of a package has one job. So the tests reach the logic without a window, and the window stays small:

| Module | What it holds |
|---|---|
| `__init__.py` | The app's constants, such as `APP_NAME`, `APP_ID`, `__version__`, paths and `INFO`. No Qt. |
| `__main__.py` | Start-up only: arguments, `create_app()`, single instance, the window, `exec_app()`. |
| `main_window.py` | The window: layout, signals, and turning results into text and states. Little logic of its own. |
| Logic modules | Reading the board, parsing, deciding and building command lines, as in `emulator.py`, `games.py`, `userdata.py` and `shadnet.py`. They hold no Qt, so the tests can run them on their own. |
| Core's `processes` and `platform` | The places that start and end programs. Use `processes.start()` to start a program. Use `processes.find()` and `end()` to find and end one. Use `platform.launch_in_terminal()` to run a PowerShell command in a window of its own. Use `platform.launch_hidden()` to run one without a window. |

- **The outside world comes in as parameters.** A window or function takes its folders, its downloads and the
  programs it starts as arguments. The real ones are the defaults:
  `MainWindow(home=None, fetch=emulator.download, game_start=processes.start)`. Tests pass a temp folder and fakes.
  Nothing in a test touches the board.
- **Nothing blocks the window.** Network checks and long jobs run off the GUI thread (core's `UpdateChecker`) or
  as a `QProcess`. They report back with a signal. A job that raises an error emits `UpdateChecker`'s `failed`
  signal instead of `finished`. The error goes to the app's log, and the app keeps running. The window passes the
  error to its own failure path, with core's `failure_text` as the message.
- **State lives in the suite's folders.** Settings go in `%APPDATA%\bc250-windows-suite\`, through `AppInfo` and
  core's settings helpers. Results, data and the log go in `%LOCALAPPDATA%\bc250-windows-suite\<app-id>\`.
  `install.ps1 --uninstall --purge` removes exactly those.
- **Scripts that do the board work** stand on their own, as PowerShell scripts. The window builds their command
  line and shows their output. You can run the script by hand with the same result.

### Code style

- **Read like the code around it.** Use the same comment density, naming and idiom as the file you change.
- **Python:** 3.10 or newer. Use these:
    - `from __future__ import annotations`
    - type hints on functions
    - `dataclass` for results
    - `pathlib` for paths
    - f-strings
    - lines up to about 120 characters
- **Every file** starts with its SPDX line (`# SPDX-License-Identifier: GPL-3.0-or-later`). A module or script
  then starts with a docstring or comment that says what it is for.
- **Comments say why,** not what the next line does. A comment gives the reason for a choice, a board quirk, or a
  finding on the owner's board with its date.
- **Imports go one way.** Core imports no app. Logic modules import no Qt. An app imports core, never another app.
- **Text in the window** is plain, short sentences in English, for the person using the app. The apps are not
  translated. They use no `self.tr()`, and Qt's own dialog buttons stay English too. Errors say what happened and
  what to do next.
- **PowerShell** scripts follow these rules:
    - `$ErrorActionPreference = 'Stop'`
    - `Info`/`Die` helpers
    - the usage text in the header comment, shown by `--help`
    - `-LiteralPath` for paths
- **Shell** scripts, the tools that run in Git Bash, follow these rules:
    - `#!/usr/bin/env bash`
    - `set -euo pipefail`
    - `info`/`die` helpers
    - the usage text in the header comment, shown by `--help`
    - quoted variables
- **Files** use LF line endings. `.sh` scripts are executable. `tools/fix-modes.sh` sets the bit in the index.

## The installer

`install.ps1` sits in the app folder. It runs as your own user and refuses an administrator's window. Nothing goes in
the registry. Every installer takes these options, and `--help` shows them. An app may add its own.

```
powershell -ExecutionPolicy Bypass -File install.ps1                          install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    Start-menu entry only, no Desktop shortcut
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              remove the app; keeps its settings and log
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      also remove its settings and log
```

It installs:

- **The app** under `%LOCALAPPDATA%\bc250-windows-suite\<app-id>\app\`. It is one program, `<App-Name>.exe`, built
  with PyInstaller. It carries the Python, Qt and `bc250_core` that its tests used, so the app needs no venv.
- **A Start-menu entry** in the BC250 Windows Suite folder, and a Desktop shortcut. Both point at the program by
  its full path.

Each app has a second zip, `<tag>-small.zip`. With it, the portal does not download files again that an installed
program already has:

- The small zip leaves out the files that come from Python, Qt and the other packages. Its `shared.json` names them with
  their checksums. A package's `RECORD` stays in the small zip, because it can differ in every build.
- The portal's `Sources` finds the shared files in the installed programs and links them into the release folder.
- The installer then moves the program out of that folder. A copy would store each shared file a second time.

The settings stay in `%APPDATA%\bc250-windows-suite\<app-id>.ini`, and the log in the app's own folder. The
installer tests set `BC250_DESKTOP_DIR` and `BC250_ELEVATED` in place of the Desktop folder and the administrator
check. The tests of `tools/check-release.ps1` set both too.

## Tests

- **`apps/<name>/tests/`:** pytest, offscreen. `conftest.py` does these things:
    - It puts core from the checkout on the path.
    - It provides a `qapp` fixture.
    - It points QSettings, `%LOCALAPPDATA%` and `%APPDATA%` at a temp folder, so tests never touch your settings.
    - It keeps the settings in `.ini` files there, never in the registry.
- **PyQt6 modules first:** `conftest.py` imports every PyQt6 module the folder uses before a widget exists.
  The modules are in its `for module in (...)` line. A PyQt6 module imported for the first time while widgets
  exist can crash Python. `tools/tests/test_qt_imports.py` names each module a `conftest.py` misses.
- **Fakes stand in for the board.** Fake readings of Windows, fake downloads and fake programs take its place. Data
  recorded on a real board makes good fixtures. Tests also cover other setups.
- **Every app has `tests/`** and a `requirements-dev.txt`, which is its `requirements.txt` plus pytest. CI reads
  its pytest matrix from the folders with `tests/` (`tools/ci_matrix.py`). So the app is in it at once.
- **The installer test** of an app is `tools/installer-tests/<name>.ps1`. It installs from a release folder, with
  and without the Desktop shortcut. It tries the refusals, then it uninstalls. It runs on Windows, in a temp
  folder, without an administrator or network. CI's `installers` job runs the `.ps1` tests its plan names, every
  one on a full run. [Nexus Installer Tests](dashboard.md#installer-tests) lists the scripts in that folder by
  itself.
- **A development app's installer test** is `tools/installer-tests/<folder>.ps1` too. It installs the Start-menu
  entry and Desktop shortcut that start the app, tries the refusals and uninstalls.
- **`tools/installer-tests/not-installed.ps1`** runs every installer with `--uninstall` and with
  `--uninstall --purge` when nothing is installed. Each one exits without an error and writes nothing.
- **`tools/installer-tests/release.ps1`** tests the way from a release to an installed app, with Win Password
  Manager. It needs the network for its own venv, unless `-Python` names a Python with PyInstaller. It runs these
  steps:
    - It builds the app's release with `tools/build_release.py` and checks the zip against its `SHA256SUMS`.
    - The portal's `Sources` fetches the release from a local folder, checks it and unpacks it.
    - The portal's `Sources` refuses a copy of the zip with one byte changed.
    - It installs again from the small zip, and checks that Qt is one file with two links.
    - The install and uninstall commands of the app's entry in `portal/apps.toml` run in the unpacked folder.
    - It builds Win Board Test's release too. The built program must know the checksum of its test engine, and must
      block a changed engine.
- **`./test.sh`** runs every test folder in the repository. These are core, tools, `dev/`, the portal and the
  apps.

`tools/tests/test_installer_tests.py` fails when an app, a portal entry or a development app's `install.ps1` has no
installer test. It also fails when CI does not run one.

## Versions, changelogs and releases

- `VERSION` is the single source of an app's version. Copies (`__version__`, shell `VERSION=`, pyproject) must
  match it. `tools/check_versions.py` checks them.
- Every change gets a `CHANGELOG` entry in the folder it changes. That is the app, core or the portal. Suite-wide
  changes go in the root `CHANGELOG`. An entry has three parts:
    - a `Changelog: DD-MM-YYYY HH:MM:SS` line in Europe/Amsterdam time
    - a blank line
    - plain sentences

  The newest entry comes first.
- Versions follow semantic versioning. In an app's, core's or the portal's `CHANGELOG`, each entry starts with its
  kind of change. A release takes the highest kind since its last tag:

  | The entry starts with | What changed                                                     | Release | Example         |
  |-----------------------|------------------------------------------------------------------|---------|-----------------|
  | `Breaking.`           | something removed, or no longer working as before (settings, options, files) | major | 1.2.3 → 2.0.0 |
  | `Added.`              | a new feature, everything that worked still works                | minor   | 1.2.3 → 1.3.0   |
  | `Fixed.`              | a bug or security fix                                            | patch   | 1.2.3 → 1.2.4   |

  An app at 0.x follows the same table. A new feature takes 0.1.4 to 0.2.0, and a breaking change takes it to
  1.0.0. The portal moves at least as far as the largest app release it pins. A new or removed app takes at least a
  minor step. Nexus Release Tool offers that version first.
- Each app has its own release tag, `win-<name>-v<x.y.z>`. The portal pins one release of each app in
  `portal/apps.toml`. The steps are in [Portal](../portal.md#appstoml-and-releases).

## Adding a new app

`tools/new_app.py` writes a new app from this chapter. It also lists the app wherever the suite lists its apps. So
the template cannot drift from the checks. It then runs the checks on the new app:

```bash
.venv-windows/Scripts/python.exe tools/new_app.py fan2 "Win Fan Two" --category sustainable --summary "What it does."
.venv-windows/Scripts/python.exe tools/new_app.py --help     # --id, --package: the app id and the package, when the defaults are not yours
```

It writes these files:

- `apps/<name>/`, with the package with `__main__.py` and a full-screen window, `images/`,
  `tests/`, `install.ps1`, `run.ps1`, the requirements, `VERSION` 0.1.0, `CHANGELOG`, `LICENSE`, `.gitignore` and
  `README.md`
- the installer test `tools/installer-tests/<name>.ps1`
- the chapter `docs/apps/<name>.md`

It adds the app to these places:

- `portal/apps.toml`
- `icons/categories.toml`, with the icon copies
- `mkdocs.yml`
- the apps overview and categories tables
- the home page, as a line at the end of its last card, to work into the cards' text
- the suite README
- the bug report's App dropdown
- the root `requirements-dev.txt`
- Nexus Dependencies' catalog of the suite

`install.ps1` installs the app from a release, as your own user. It refuses an administrator's window and writes
nothing to the registry. `run.ps1` starts the app from the checkout. When nothing of the app is there, its
`install.ps1 --uninstall` says the app is not installed and removes nothing. A category's first app takes the place
of its **Coming soon.** lines, and the category's placeholder page goes. CI needs no edit, because its pytest matrix
and its installer tests come from the folders. Where PowerShell is installed, the checks also parse the three
scripts.

Some apps do not fit the template. Building one by hand is the owner's decision. These are the steps:

1. Copy the folder of the app closest to yours, and rename the package. Set `APP_NAME`, `APP_ID`, `VERSION`
   (0.1.0) and `__version__`. Clear its `CHANGELOG` and start it with one entry.
2. Add the app to `icons/categories.toml` with its category, and run
   `.venv-windows/Scripts/python.exe tools/sync_icons.py`. It writes the icons in `images/` and the portal's tile
   ([Icons](#icons)).
3. Build the window on the full-screen template (`PagedWindow`), as in [The full-screen window](#the-full-screen-window).
4. Write `install.ps1` and `run.ps1` from the copied ones, with the same options.
5. Write `tests/` and `requirements-dev.txt`, and `tools/installer-tests/<name>.ps1`. CI finds both by itself. It
   takes every folder with `tests/` and every script in `installer-tests/`. Add the app's `requirements-dev.txt`
   to the root's, for the development venv.
6. Add the app to `portal/apps.toml`. Give it these keys:
    - name
    - summary
    - `changes_board`
    - `administrator = true`, when one of its buttons asks Windows for an administrator. Its tile then has a shield
    - `category`, which is its icon's category and the portal's tab for it
    - install
    - uninstall
    - detect
    - launch

    An app that changes the board also gets a `board_change`. In a few plain sentences, it says what the app
    touches, what stays after a restart or a power off, what it never touches and how you undo it. The tile's
    popup shows it.

    An app made of small quickfixes lists each one as a `[[apps.<name>.quickfixes]]` table instead. Each table has
    a key, name, summary and launch, and its own `changes_board` and `board_change`. The portal shows a tile per
    quickfix.
7. Add the app to Nexus Dependencies' catalog of the suite (`dev/deps/nexus_deps/catalogs/bc250-windows.toml`). Give it
   these entries:
    - `[app.<name>]` with its launchers
    - its Python packages
    - the programs it runs, each with how to find it: `executables`, `locations` or a `probe`
8. Write its wiki chapter, `docs/apps/<name>.md`, and list it in these places:
    - `mkdocs.yml`
    - a row in the apps overview, `docs/apps/index.md`
    - a link on the home page (`docs/index.md`)
    - an option in the bug report's App dropdown (`.github/ISSUE_TEMPLATE/bug_report.yml`), in the manifest's order

    An app that changes the board opens its chapter with a `!!! warning "Changes the board"` box, right after the
    title. The box holds its `board_change` text word for word. `tools/check_manifest.py` compares the two.
9. Run the checks from [Development](index.md) and every installer test.

The tests in step 9 tell you what you missed:

- an app without an installer test
- a catalog that does not match the requirements files
- a version copy that does not match `VERSION`
- a package in a wrapper folder

After the generator, the app itself is your work:

- its window and tests
- its chapter
- its CHANGELOG entries
- the catalog, for a package or tool beyond PyQt6
- the portal bump the new entry asks for

## The checks at a glance

| Rule | Checked by |
|---|---|
| Packages and `images/` at the app root, no wrapper folder | `tools/tests/test_layout.py` |
| `install.ps1` at the app root, with the standard options, refusing an administrator, no registry | `tools/tests/test_layout.py` |
| Every app has `tests/` and `requirements-dev.txt`, and CI runs them | `tools/tests/test_layout.py` |
| `VERSION` (not in `dev/`), `CHANGELOG`, `LICENSE` and `.gitignore` in every folder, LF line endings and executable scripts that `bash -n` can read | CI's `rules` job |
| Version copies equal `VERSION` | `tools/check_versions.py` |
| Every app and portal entry has an installer test, and CI runs it | `tools/tests/test_installer_tests.py` |
| Windows PowerShell can read every `.ps1` script | `tools/tests/test_installer_tests.py` |
| No app carries a copy of a core module | `tools/tests/test_no_core_copies.py` |
| Every `conftest.py` imports its folder's PyQt6 modules before a widget exists | `tools/tests/test_qt_imports.py` |
| Escape and a controller work every app that opens a window | `tools/tests/test_layout.py` |
| Nexus Dependencies' catalog matches the requirements files, the portal's apps, and the tools the apps, core and the portal use | `dev/deps/tests/test_dependencies.py` |
| Every app, the portal and the development apps start through core and log their start, their errors and their end | `tools/tests/test_app_logs.py` |
| `portal/apps.toml` rules and version bumps | `tools/check_manifest.py` |
| The wiki builds with no broken link | `mkdocs build --strict` |
