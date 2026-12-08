<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win DatStation](../assets/datstation/win-datstation.webp){ .app-logo }

# Win DatStation

Win DatStation is the PlayStation knowledge part of the DatStation Android app, on **Windows**. A front page of
tiles opens these:

- the history of every PlayStation console
- every system software release
- the region codes explained
- Sony's user guides
- the latest PlayStation news

The quiz is an app of its own, [Win PlayStation Quiz](quiz.md).

The app does not change how the board runs. It needs no administrator, and nothing goes in the registry.

## What it needs

- Nothing else to install. The release's program carries its own Python and Qt.
- A network connection for PS News and for the links to PlayStation's pages. Everything else works offline. The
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

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-datstation\app`: the program, `Win-DatStation.exe`.
- A Start-menu entry named Win DatStation, in the BC250 Windows Suite folder, and a Desktop shortcut.

Install it again to update.

**Steam Big Picture Mode:** in the app, open the **Menu** beside the title and choose **Add to Steam (Big
Picture)**. It adds the app as a non-Steam game for every Steam user on this computer, with artwork drawn from the
app's icon. The Steam symbol beside the title then turns green. Hover it to see **In Steam**. The app asks first. When Steam runs, it closes while its
shortcut file changes and starts again afterward. **Remove from Steam** takes it out again, artwork included. Add
to Steam needs the installed program, so it does not work from a checkout.

## Using it

The first line shows the name and version, whether the app is in Steam, and the **Menu**. The Menu holds Add to
Steam, Remove from Steam, the project page and About. Under it is the front page, four rows of four tiles with one
per feature. The other tiles say Coming Soon and are grayed out. A tile opens its page. **Back** or Escape returns
to the tiles. The arrow keys move between the tiles.

### PlayStation History

Every console since 1994 with its launch year, what it sold and how many titles it had. These are the PlayStation,
PlayStation 2, Sony PSX, PlayStation Portable, PlayStation 3, PlayStation Vita, PlayStation 4, PlayStation 5 and the
PlayStation Portal. Under the totals is a brief overview of each console's legacy. Click a console's name, in
either list, for pictures of it on the web, in your browser.

### System Version History

The systems are on the left, and the versions of the chosen one on the right. Every system software release has
its release date and its notes. Where the data has them, it also has its region, model, color, size and hardware
facts. The PlayStation 6 entry is a placeholder until there is one.

### Region Codes Explained

A table per PlayStation says what the prefix of a title ID says about the market and the publisher. Examples are
PPSA, ELJM, BCES and SLUS. For the PS1 and PS2, it also says what the last digit of the model number says about
the region.

### PlayStation User Guides

Opens Sony's online manuals for every PlayStation product (`manuals.playstation.net`) in your browser.

### PS News

The latest announcements from the PlayStation.Blog feed, with the newest first and their date. A click opens the
post in your browser. **Upcoming Games** and **New Releases** open PlayStation's pages. **Refresh** loads the feed
again.
The app opens only links to PlayStation's own sites:

- `playstation.com`
- `blog.playstation.com`
- `store.playstation.com`

It blocks anything else in the feed, and the status line says so.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-datstation\app\Win-DatStation.exe"                # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-datstation\app\Win-DatStation.exe" --version      # the app's and core's version
& "$env:LOCALAPPDATA\bc250-windows-suite\win-datstation\app\Win-DatStation.exe" --page news    # the window on the PS News page
```

The window opens once. A second launch brings the open window to the front. That goes for the Start-menu entry, the
Desktop shortcut and the Steam shortcut. A second launch with `--page` also opens that page.

`--page` takes a tile's name: `history`, `versions`, `regions`, `guides` or `news`.

## Files

- `%APPDATA%\bc250-windows-suite\win-datstation.ini`: the window size.
- Steam's `userdata\<user>\config\shortcuts.vdf` and `grid\` folder hold the non-Steam game and its artwork.
  They change only when you choose Add to Steam, and Remove from Steam takes them out again.

## Privacy

The app collects no personal data and sends none. It has no accounts, no analytics and no crash reporting. It
makes only the network requests you ask for:

- PS News loads the PlayStation.Blog feed, a plain HTTPS request to `blog.playstation.com`. The request names the
  app as `win-datstation/<version>`.
- A click on a link opens a PlayStation page or a picture search in your browser.

Your settings stay in the file above. `--uninstall --purge` removes them.

## When something does not work

- **"Could not load announcements":** the computer has no network, or the feed did not answer. The page says why.
  **Refresh** tries again.
- **"Blocked unexpected link":** a link in the feed points outside PlayStation's sites, which the app does not
  open.
- **"The program ... does not exist" from Add to Steam:** the app runs from a checkout. Install it with
  `install.ps1` first, so Steam has a program to start.
- **"Steam did not close":** the app asked Steam to close for the change, and Steam did not close within 30
  seconds. Nothing changed. Close Steam yourself and try again.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `datstation/` at the app root, with its data in `data/`
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

It runs on `bc250_core` for the header, the settings, the Steam shortcuts and the one-instance check. The feed
reader (`news.py`) has no Qt in it, so its tests run without a display. The pages are tested offscreen.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\datstation\tests     # this app's tests only
```

**How the data got here.** The system software versions are the Android app's JSON files, unchanged. The questions
and the music are in [Win PlayStation Quiz](quiz.md#development).

**Security around the build.**

- The app runs as your own user. `install.ps1` refuses an administrator's window and installs only into your own
  folders.
- The only dependency is PyQt6, pinned to a major version (`PyQt6>=6.11,<7`). The release's program carries the
  PyQt6 and the `bc250_core` it was tested with. [Nexus Dependencies](../development/dashboard.md#deps) lists the
  version and its known vulnerabilities, from a checkout.
- The app reads the feed with Python's standard library over HTTPS and parses it with `xml.etree`. It resolves no
  external entities, and it shows titles as plain text only.
- The app opens a link only when it is HTTPS on a PlayStation host. Windows opens it in your default browser.
- The app writes Steam's shortcut file atomically, as a temporary file and then a rename, with Steam closed. It
  adds or removes only its own entry. The other shortcuts stay as they are.
- A release comes with `SHA256SUMS`. Check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes.

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License.
