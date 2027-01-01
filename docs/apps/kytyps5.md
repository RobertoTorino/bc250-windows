<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win KytyPS5 Manager](../assets/kytyps5/win-kytyps5.webp){ .app-logo }

# Win KytyPS5 Manager

Win KytyPS5 Manager lets you play **PS5 games** on the **AMD BC-250** under Windows. It uses
[KytyPS5](https://github.com/KytyPS5/KytyPS5), a PS5 emulator. The app installs a pinned build, the one
chosen for this version of the app. It also finds your games.

[**Start game**](#start-game) starts the game you choose. [Win Game Loader](loader.md) lists and starts your games too.
The app puts no games in Steam. See [Old shortcuts in Steam](#old-shortcuts-in-steam).

KytyPS5 is early work, so not every game starts. Whether a game runs, and how well, is up to KytyPS5.

## What you need

- **Your games**, from your own console. A game is a folder with its `eboot.bin` and its `sce_sys` folder. The app
  never downloads games.
- **What KytyPS5 asks**. Its README names Windows 10 version 1803 or later and a graphics driver with Vulkan 1.3.
- **Microsoft's Visual C++ runtime**. The app tells you when its files are missing. It then gives the address of
  Microsoft's installer.
- No firmware. The app installs none.
- **ffmpeg**, to [record a game](#record-a-game) or [take a screenshot](#take-a-screenshot). Install it with
  `winget install --id Gyan.FFmpeg`. The app uses the `ffmpeg` it finds on the PATH.

## Using it

The header has four pills:

- **KytyPS5 version**, which opens the list of builds
- **KytyPS5 Install**
- **KytyPS5 Uninstall**
- **Refresh**, which reads everything again

At the right end of the title row are round symbols. Each one shows a state. A symbol is green when all is
well, and orange when not. Hold the pointer over a symbol to read its state in full.

- **KytyPS5**, an arrow into a tray, shows **Ready**, **No games** or **Not installed**.
- **Controller**, a gamepad, shows **Controller connected** or **No controller**. The app looks again every few
  seconds.
- **Info**, an *i*, opens on a click. It shows the app's version, with links to KytyPS5's release notes and to this
  wiki.

The window is black with silver text, whatever theme you choose in the portal.

A game reads the controller that is connected when the game starts. So switch your controller on first.

When the window opens without a controller, a Windows notification says so too. It asks you to switch the controller
on or wake it. A click on it brings the window to the front.

Under the header is a second row of pills. Each pill shows what it is for on top and what it does under it:

- **Games Uninstall**
- **Steam Clean up**, which shows only while Steam has [old shortcuts](#old-shortcuts-in-steam) of this app

Below the pills are two columns. The first column has two short lines, **KytyPS5:** and **Game folder:**. Their tooltips
say more. The second column shows the **Installed version:** of KytyPS5. Under it, **Recording** and **Screenshot**
name the keys of [Record a game](#record-a-game) and [Take a screenshot](#take-a-screenshot).

A long game folder never makes the window wider. The column cuts it off at its edge, and its tooltip names every
folder.

Then comes a row of five tabs:

- **Your games**
- **Start game**
- **Memory cards**
- **View logs**
- **Clear logs**

**Start game**, **Memory cards** and **Clear logs** are buttons.

The two state lines say this:

- **KytyPS5** says **Not installed. Install it with the Install button.** or **Installed. Uninstall with the
  Uninstall button.** The tooltip says which build you have, or which build **Install** downloads. It also says
  when a newer build is out.
- **Game folder** shows where the app looks for games. These are `Games\PS5` in your user folder and a
  removable drive's `Games\PS5`. [Where your games go](#where-your-games-go) says more. You never choose or
  browse to a folder. The **i** beside the folders says what goes there. A game may sit up to five folders deep.

The pills do this:

- **Install** downloads KytyPS5, about 26 MB. Before it installs KytyPS5, it checks the file against the checksum
  the app holds for its build. When another build is in use, the tooltip and the log say so. **Install** then puts
  the app's own build back in use.
- **Uninstall** removes every installed build of KytyPS5. Its saves stay.

### Versions

The version box in the header is a pill. It shows the date of the build in use, and its tooltip has the whole name.
A click opens the list of the KytyPS5 builds you installed. A check mark shows the one in use. Pick another build to
put it in use. A game always starts in the build in use. Every build shares one folder for the saves.

**Manage versions…** under the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder. The one in use has a check mark. The one this version of the
  app installs is marked **Tested**. **Use** puts the chosen build in use. **Delete** removes it, but never
  the one in use. **Add** (**Custom build**) takes a KytyPS5 archive of your own. It is a `.zip`, like KytyPS5's own
  releases. The app does not check it.
- **Download** lists the newest KytyPS5 releases on GitHub. **Refresh** asks GitHub which builds there are.
  **Download** fetches the chosen build and checks it against the SHA-256 that GitHub publishes for it. The build
  then sits beside the others. **Use** puts it in use.

To go back to the app's own build, pick it in the version pill's list. You can also press **KytyPS5 Install**. When
the build is still there, Install puts it back in use without a download.

Each build has a folder of its own. A small file named `current` beside the folders names the build in use.

### Where your games go

The app has a folder of its own, `Games\PS5` in your user folder. It makes the folder when it opens. You never
choose or browse to a folder. Put your games there, each in a folder of its own, and they show in the table.

On a USB drive or an SD card, make a folder `Games\PS5`. The app looks there too while the drive is in. It
takes every drive that Windows names removable.

### Your games

The table lists every game the app found. A game is a folder with its `eboot.bin`. The app reads the game's title, its
ID and its version from `sce_sys\param.json` in that folder. A game without that file shows its folder's name.

The **Title ID** column shows the game's ID, such as PPSA21567. The **Folder** column shows the name of the game's
folder. Its tooltip has the whole path.

The **Screen setting** column sets how each game fills the screen:

- **Full screen** fills the screen. The app uses this until you choose otherwise.
- **Window 1280x720** shows the game in a window of that size.

The app keeps the choice in its own settings. It puts the choice on the line that starts the game. **Start game**
and [Win Game Loader](loader.md) use it at once.

**Games Uninstall**, the pill above, deletes the chosen game from the disk. A window first lists what it will
delete. Each part has a row, and a folder's row shows its size:

- the game's folder
- its old shortcut in Steam, when there is one

Every row starts checked. Uncheck what you want to keep, then press **Delete marked**. **Cancel** deletes nothing.
The saves stay.

The app will not delete some games. One is a game at the top of a drive. Another is a game that sits loose in
`Games\PS5` itself. A third is a game in a folder that holds another game. For such a game, the line under the tabs
says so. Delete it by hand.

[**Start game**](#start-game) starts the chosen game directly.

**Exit KytyPS5**, the button under the games, closes KytyPS5 from the app. You can click it only while KytyPS5 runs.
A click ends KytyPS5 at once, with no question. A game that is running ends without saving.

While KytyPS5 runs, the app does not remove it or a game. The list of the version pill does not change the build
either. The line under the tabs then asks you to close KytyPS5 first. **Use** in the
[version manager](#versions) does work then. The chosen build starts the next time.

The app does not open KytyPS5's own window, `kyty_launcher.exe`. That window starts a game from the build's own
folder, so its saves would go there.

The **i** under the list says in short what **Start game** and **Screen setting** do.

#### Old shortcuts in Steam

Earlier versions of the app put games in Steam. [Win Game Loader](loader.md) starts your games now, so the app adds nothing
to Steam anymore. The shortcuts it made before keep working until you take them out.

While Steam has such shortcuts, the line under the tabs says how many, and the pill **Steam Clean up** shows. It asks
first. Then it takes out every shortcut this app made, with its pictures. Your games stay, and so do all other shortcuts
in Steam.

Steam keeps these files in memory. So a running Steam closes for the change and then starts again.

#### Start game

The **Start game** tab, beside **Your games**, is a button. Choose a game in the table and click it. The game starts
directly in KytyPS5. It starts in the [play mode](#the-play-mode), as [Win Game Loader](loader.md) starts it.

The line under the tabs says **Starting…** until KytyPS5 runs. When KytyPS5 does not run within 30 seconds, the line
says so. KytyPS5's log under **View logs** then says why. While KytyPS5 already runs, the app starts no second game.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60 frames a
second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The keys work
while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys. F7 to F11 without Alt stay the game's own keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `ASTRO BOT 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the app saves the video.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

#### Take a screenshot

**Alt+F11** saves a picture of the game in your **Pictures** folder. It gets the same kind of name as a video. The key
works with or without a recording.

**Alt+F7** saves ten pictures in a row, three a second. Their names end in 01 to 10. A notice tells you when the app has
saved the last one.

### Memory cards

The **Memory cards** tab is a button. It opens the folder with KytyPS5's saves in Explorer. The folder is
`_SaveData` in KytyPS5's own folder. It holds a folder for each game, named after the game's ID. Before the first
save, the line under the tabs says that there are no saves yet.

### View logs

This tab shows everything the app said and did, with the time. The log holds, among other things:

- KytyPS5 installed or removed
- each game the play mode starts
- the games deleted
- every change to Steam
- every error

Every line has the same parts, in this order:

- the time
- `Logwatch`
- the level
- the app
- the kind of line
- the text

These are the kinds:

- START, when the app starts
- ACTION, what you pressed
- CHANGE, a setting
- RESULT, what came of it
- END, when the app closes

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\win-kytyps5.log`. The file turns over at 1 MB.
The app keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs
tab. It also removes the three older files. The log holds what the app did, and nothing personal. Every line writes
your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

Two buttons sit above the log. **Win KytyPS5 Manager** shows the app's own log. **KytyPS5** shows what KytyPS5 wrote
while the last games ran. The [play mode](#the-play-mode) writes it to
`%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\emulator.log`. It copies in KytyPS5's own log of each run, line by
line. Every line starts with its time and a level: INFO, WARNING or ERROR. This file also turns over at 1 MB, and
the app keeps the three older files. With **KytyPS5** chosen, **Clear logs** empties that log and removes its three
older files.

Each game's part opens with these lines, written before the game starts:

- how the play mode started KytyPS5
- the KytyPS5 build
- the computer's name, its board and its BIOS
- the processor, its threads and the version of Windows
- the game and where it is
- each controller, or a warning that there is none
- whether Steam started the game, and what Steam passed on about controllers
- each monitor with its graphics card and its mode, such as 1920x1080 at 60 Hz
- the memory and page file left

It ends with these lines:

- the exit code, as an error for a crash
- how long the game ran
- the memory and page file left
- from Windows' event logs, a display driver that stopped and recovered, memory that ran low, or a crash of
  KytyPS5 while the game ran

## The play mode

**Start game** and [Win Game Loader](loader.md) do not start KytyPS5 itself. They start the app's own program with
`--play`, which starts KytyPS5 with the game. An old shortcut in Steam does the same. The play mode shows no window of
the app.

- The play mode starts whichever KytyPS5 build is in use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  KytyPS5 then has ten seconds to close before the app ends it.
- The play mode starts KytyPS5 in the folder with its saves, and gives it the file for its log.
- The play mode copies KytyPS5's log into the emulator log under [View logs](#view-logs).
- When the game starts without a controller, a notice over the game says so for 8 seconds. It goes when a controller
  connects.
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New KytyPS5 builds

KytyPS5 names each release after its date and its change, such as `KytyPS5-2026-12-04-d3e3251`. Each version of the
app holds one build, the one **Install** puts in.

When the window opens, the app asks GitHub for the newest release. That release may be newer than the app's build. The
tooltip of the **KytyPS5** line and the log then say so. They give the address of what is new. The app does not install it
by itself, but the [version manager](#versions) can.

## How it works

### KytyPS5's own folder

KytyPS5 keeps its saves and its caches in the folder where it starts. If each build started beside its own program,
each would have its own saves. So the play mode starts every build in one folder,
`%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\KytyPS5`. KytyPS5 still finds its own files beside its program.

### The line that starts a game

The play mode starts `kyty_emulator.exe` with these options:

- `--game` and the game's folder
- `--fullscreen`, or `--screen-width 1280 --screen-height 720`, as the game's **Screen setting** says
- `--printf-direction File --printf-output-file` and the file for KytyPS5's log

### Recording

The play mode holds Alt+F7 to Alt+F11 with Windows' `RegisterHotKey`. That needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds KytyPS5's
window by KytyPS5's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and `libx264`
encodes it there. So a recording takes no memory of the graphics card.

The sound comes from Windows' own loopback of the default sound output. What ffmpeg says goes to `recording.log`
beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

### A game that is gone

A game may no longer be there. It was deleted, renamed or moved, or its drive is not in. An old shortcut in Steam then
does not start KytyPS5. A window says which folder is missing. The window closes by itself after a minute, so Steam sees
the game end.

## What goes where

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\app` |
| KytyPS5, a folder for each build | `%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\emulator` |
| KytyPS5's saves and caches | `%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\KytyPS5` |
| Your games | `Games\PS5` in your user folder, and `Games\PS5` on a removable drive |
| The app's settings | `%APPDATA%\bc250-windows-suite\win-kytyps5.ini` |
| The app's log | `%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\win-kytyps5.log` |
| The emulator log | `%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\emulator.log` |
| KytyPS5's own log of its last run | `%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\kyty.log` |
| What ffmpeg said in the last recording | `%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\recording.log` |
| Recordings and screenshots | Your **Videos** and **Pictures** folders |
| The old shortcuts in Steam | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The covers an earlier version kept | `%LOCALAPPDATA%\bc250-windows-suite\win-kytyps5\covers` |

Nothing goes in the registry. The app only reads these things there:

- Steam's folder
- for the emulator log, the board, its BIOS, the processor and the monitors

## Install and remove

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\kytyps5\run.ps1
```

A release of the app is a folder with its program and `install.ps1`. Run the installer as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app and the KytyPS5 it installed
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings, covers and log
```

Removing the app also removes the KytyPS5 it installed. KytyPS5's own folder always stays, with your saves. Your
games stay too. Without `--purge`, the app's settings, the covers and all the logs stay. `--purge` removes them
too.

Without the app, Win Game Loader no longer starts your PS5 games. Old shortcuts in Steam no longer start them either. So
press **Steam Clean up** first when it is there.

## Disclaimer

The BC250 Windows Suite is an independent community project and is not affiliated with, endorsed by, or sponsored by
AMD, ASRock, Sony, Microsoft, NVIDIA, Valve, or the developers of the emulators and other software supported by its
applications.

BC-250, FSR and FidelityFX are trademarks or product names associated with AMD. PlayStation, PS4, PS5, PS3, PS2, PSP,
PS Vita, PSN, DualSense and Remote Play are trademarks or product names of Sony. XBOX, XBOX 360, XBOX Cloud Gaming,
Game Pass, DirectX and Windows are trademarks or product names of Microsoft. NVIDIA and DLSS are trademarks or product
names of NVIDIA. Steam, Steam Deck and Big Picture are trademarks or product names of Valve.

The names of the emulators (shadPS4, KytyPS5, RPCS3, PPSSPP, PCSX2, Vita3K and Xenia), as well as HelixSR, OptiScaler,
DirectMesh, Nagi and amdgpu-wddm, belong to their respective owners.

These names are used solely to identify the products, platforms and software with which the suite's applications are
compatible. All other product names, trademarks and company names remain the property of their respective owners.

## License

GPL-3.0-or-later. KytyPS5 is a separate program under its own license (GPL-2.0). The app downloads it from
KytyPS5's own releases.
