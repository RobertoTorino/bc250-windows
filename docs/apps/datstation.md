<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win DatStation](../assets/datstation/win-datstation.webp){ .app-logo }

# Win DatStation

Win DatStation is the PlayStation knowledge part of the DatStation Android app, on **Windows**. It has these:

- the history of every PlayStation console
- every system software release
- the region codes explained
- Sony's user guides
- the latest PlayStation news

The quiz is an app of its own, [Win PlayStation Quiz](quiz.md).

The window fills the screen and works with a controller, a keyboard and a mouse. The app does not change how the board
runs. It needs no administrator, and nothing goes in the registry.

## What it needs

- Nothing else to install. The release's program carries its own Python and Qt.
- A network connection for News and for the links to PlayStation's pages. Everything else works offline. The
  history, the system versions and the region codes ship with the app.
- For Big Picture Mode: Steam, for the non-Steam game the app adds.

## Install

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\datstation\run.ps1
```

A release of the app is `win-datstation-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not
as administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings
```

`--uninstall` also keeps the app's log. `--purge` removes the log too.

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-datstation\app`: the program, `Win-DatStation.exe`.
- A Start-menu entry named Win DatStation, in the BC250 Windows Suite folder, and a Desktop shortcut.

Install it again to update.

**Steam Big Picture Mode:** in the app, open the settings with ☰ and choose **Add to Steam**. It adds the app as a
non-Steam game for every Steam user on this computer, with artwork drawn from the app's icon. The app asks first. When
Steam runs, it closes while its shortcut file changes and starts again afterward. Once the app is in Steam, the settings
have **Remove from Steam** in its place. That takes it out again, artwork included. Without Steam, neither is there. Add
to Steam needs the installed program. From a checkout, it works only when the app is installed too.

## Using it

The window has four pages: **History**, **Versions**, **Regions** and **News**. LB and RB go from one to the next. The
D-pad or the arrow keys move through the window. A or Enter chooses. B or Escape closes the window. ☰ opens the
settings. The line above the keys says what the app does and how it ended. The info symbol shows the
version and what the app is. It also has a link to this chapter.

What you choose in a list shows in the box beside it. When a text is too long for its box, go to the box and scroll with
up and down.

### History

Every console since 1994 with its launch year and what it sold. These are the PlayStation, PlayStation 2, Sony PSX,
PlayStation Portable, PlayStation 3, PlayStation Vita, PlayStation 4, PlayStation 5 and the PlayStation Portal. The box
tells the story of the chosen console and says how many titles it has. For the PlayStation Portal, the box
says instead that the device streams PS5 games. A, Enter or a double click on a console opens pictures of it on the web,
in your browser.

### Versions

The systems are on the left, and the versions of the chosen one are beside them. The box shows the release date and the
notes of the chosen version. Where the data has them, it also shows the region, model, color, size and hardware facts.
The PlayStation 6 entry is a placeholder until there is one.

### Regions

Choose a PlayStation. The box says what the prefix of a title ID says about the market and the publisher. Examples are
PPSA, ELJM, BCES and SLUS. Under PlayStation 1, it also says what the last digit of a model number says about the
region.

### News

The latest announcements from the PlayStation.Blog feed, with the newest first and their date. A, Enter or a double
click opens the post in your browser. The symbol with the arrows loads the feed again. Three buttons open pages in your
browser:

- **Upcoming games** and **New releases:** PlayStation's pages.
- **User guides:** Sony's online manuals for every PlayStation product (`manuals.playstation.net`).

The app opens a link from the feed only when it goes to one of PlayStation's own sites:

- `playstation.com`
- `blog.playstation.com`
- `store.playstation.com`

It blocks any other link in the feed. The line above the keys then says so.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-datstation\app\Win-DatStation.exe"                # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-datstation\app\Win-DatStation.exe" --version      # the app's and core's version
& "$env:LOCALAPPDATA\bc250-windows-suite\win-datstation\app\Win-DatStation.exe" --page news    # the window on the News page
```

The window opens once. A second launch brings the open window to the front. That goes for the Start-menu entry, the
Desktop shortcut and the Steam shortcut. A second launch with `--page` also opens that page.

`--page` takes `history`, `versions`, `regions`, `guides` or `news`. With `guides`, Sony's manuals open in the browser.

## Files

- `%APPDATA%\bc250-windows-suite\win-datstation.ini`: whether the window is full screen.
- `%LOCALAPPDATA%\bc250-windows-suite\win-datstation\win-datstation.log`: the app's log.
- Steam's `userdata\<user>\config\shortcuts.vdf` and `grid\` folder hold the non-Steam game and its artwork.
  They change only when you choose Add to Steam, and Remove from Steam takes them out again.

## Privacy

The app collects no personal data and sends none. It has no accounts, no analytics and no crash reporting. It
makes only the network requests you ask for:

- News loads the PlayStation.Blog feed, a plain HTTPS request to `blog.playstation.com`. The request names the
  app as `win-datstation/<version>`.
- A click on a link opens a PlayStation page or a picture search in your browser.

Your settings stay in the file above. `--uninstall --purge` removes them, and the log.

## When something does not work

- **"Could not load announcements":** the computer has no network, or the feed did not answer. The line above
  the keys says why. The symbol with the arrows tries again.
- **"Blocked unexpected link":** a link in the feed points outside PlayStation's sites, which the app does not
  open.
- **"The program ... does not exist" from Add to Steam:** the app runs from a checkout and is not installed.
  Install it with `install.ps1` first, so Steam has a program to start.
- **"Steam did not close":** the app asked Steam to close for the change, and Steam did not close within 30
  seconds. Nothing changed. Close Steam yourself and try again.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `datstation/` at the app root, with its data in `data/`
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

It runs on `bc250_core` for the window, the settings, the Steam shortcuts and the one-instance check. The feed
reader (`news.py`) has no Qt in it, so its tests run without a display. The tests of the pages run offscreen.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\datstation\tests     # this app's tests only
```

**How the data got here.** The system software versions are the Android app's JSON files, unchanged. The questions
and the music are in [Win PlayStation Quiz](quiz.md#development).

**Security around the build.**

- The app runs as your own user. `install.ps1` refuses an administrator's window and installs only into your own
  folders.
- The app needs PyQt6 (`PyQt6>=6.11,<7`), and pygame-ce (`pygame-ce>=2.5,<3`) to read a controller. Each is pinned to
  a major version. The release's program carries both, and the `bc250_core` it was tested with.
  [Nexus Dependencies](../development/dashboard.md#deps) lists the versions and their known vulnerabilities, from a
  checkout.
- The app reads the feed with Python's standard library over HTTPS and parses it with `xml.etree`. It resolves no
  external entities, and it shows titles as plain text only.
- The app opens a link from the feed only when it is HTTPS on a PlayStation host. Windows opens it in your default
  browser.
- The app writes Steam's shortcut file atomically, as a temporary file and then a rename, with Steam closed. It
  adds or removes only its own entry. The other shortcuts stay as they are.
- A release comes with `SHA256SUMS`. Check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes.

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License.
