<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win PPSSPP Manager](../assets/ppsspp/win-ppsspp.webp){ .app-logo }

# Win PPSSPP Manager

Win PPSSPP Manager plays **PSP games** on the **AMD BC-250** under Windows with [PPSSPP](https://www.ppsspp.org), an
open-source PSP emulator. The app does these things for you:

- It installs a pinned PPSSPP release, the one chosen for this version of the app.
- It finds your games.
- It renames your disc images after their own titles.

[**Start game**](#start-game) starts the game you choose. [Win Game Loader](loader.md) lists and starts your games too.
The app puts no games in Steam. See [Old shortcuts in Steam](#old-shortcuts-in-steam).

You can also manage the [saves](#memory-cards) on PPSSPP's memory stick, and set how each game fills the
[screen](#screen-setting).

PPSSPP's own window holds its settings. **PPSSPP settings** under the games opens it.

PPSSPP decides whether a game runs, and how well. Its [compatibility list](https://report.ppsspp.org) shows what
others found.

## What you need

- **Your games**, dumped from your own discs. These are ISO, CSO or CHD images. Homebrew and games bought digitally
  come as a folder with the file `EBOOT.PBP`. The app never downloads games.
- About 40 MB for each PPSSPP build.
- **ffmpeg**, to [record a game](#record-a-game) or [take a screenshot](#take-a-screenshot). Install it with
  `winget install --id Gyan.FFmpeg`. The app uses the `ffmpeg` it finds on the PATH.

You need no firmware. PPSSPP plays the PSP's system software itself.

## Using it

The header has four pills:

- **PPSSPP version**, which opens the list of builds
- **PPSSPP Install**
- **PPSSPP Uninstall**
- **Refresh**, which reads everything again

At the right end of the title row are round symbols. Each one shows a state. A symbol is green when all is
well, and orange when not. Hold the pointer over a symbol to read its state in full.

- **PPSSPP**, an arrow into a tray, shows **Ready**, **No games** or **Not installed**.
- **Controller**, a gamepad, shows **Controller connected** or **No controller**. The app looks again every few
  seconds.
- **Info**, an *i*, opens on a click. It shows the app's version, with links to PPSSPP's release notes and to this
  wiki.

When the window opens without a controller, a Windows notification says so too. It asks you to switch the controller
on or wake it. A click on it brings the window to the front.

The window is black with silver text, whatever theme you choose in the portal.

A game reads the controller that is connected when the game starts. So switch your controller on first.

Under the header is a second row of pills. Each pill shows what it is for on top and what it does under it:

- **Games Rename**
- **Games Uninstall**
- **Play time**, the time you spent in all your games together. PPSSPP counts it. The tooltip shows each game's time.
- **Steam Clean up**, which shows only while Steam has [old shortcuts](#old-shortcuts-in-steam) of this app

Your games go into the app's own folder. See [Where your games go](#where-your-games-go). You never choose or browse
to a folder.

Below the pills are two columns. The first column has two short lines, **PPSSPP:** and **Game folder:**. Their
tooltips say more. The second column shows the **Installed version:** of PPSSPP. Under it, **Recording** and
**Screenshot** name the keys of [Record a game](#record-a-game) and [Take a screenshot](#take-a-screenshot).

A long game folder never makes the window wider. The column cuts it off at its edge, and its tooltip names every
folder.

Then comes a row of five tabs:

- **Your games**
- **Start game**
- **Memory cards**
- **View logs**
- **Clear logs**

**Start game** and **Clear logs** are buttons.

The two state lines say this:

- **PPSSPP** says **Not installed. Install it with the Install button.** or **Installed. Uninstall with the
  Uninstall button.**
    - The tooltip says which release you have, or which release **Install** downloads. It also says when a newer
      PPSSPP is out.
    - When another release is in use, the tooltip and the log say so. **PPSSPP Install** then puts the app's own
      release back in use.
    - **PPSSPP Install** downloads PPSSPP from its GitHub release, about 20 MB. The app checks the file
      against the checksum it holds for that release. Then it installs PPSSPP.
    - **PPSSPP Uninstall** removes every installed build of PPSSPP. PPSSPP's memory stick stays, with your
      saves, settings and memory stick games. While PPSSPP runs, the app asks you to close it first.
- **Game folder** shows where the app looks for games. These are `Games\PSP` in your user folder and a removable
  drive's `Games\PSP`.
    - The **i** beside them says what goes there.
    - The tooltip says how many games are on PPSSPP's memory stick.
    - The app also finds games in subfolders, up to five folders deep. So a folder per game is fine.

### Versions

The version box in the header is a pill. A click opens the list of the PPSSPP builds you installed. A check mark
shows the one in use. Pick another build to put it in use. A game always starts in the build in use. Every
build shares PPSSPP's memory stick, with your saves, settings and memory stick games.

**Manage versions…** under the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder.
    - A check mark shows the one in use.
    - The one this version of the app installs is marked **Tested**.
    - **Use** puts the chosen build in use.
    - **Delete** removes it, but never the one in use.
    - **Add** (**Custom build**) takes a PPSSPP archive of your own. It is a `.zip`, like PPSSPP's own releases.
      The app does not check it.
- **Download** gets other builds from GitHub.
    - **Refresh** asks GitHub which releases have a Windows x64 zip.
    - **Download** fetches the chosen build. It checks the build against the SHA-256 that GitHub publishes for it.
      The build then sits beside the others.
    - **Use** then puts it in use.

To go back to the app's own release, pick it in the version pill's list. You can also press **PPSSPP Install**. When
the build is still there, Install puts it back in use without a download.

Each build has a folder of its own, with PPSSPP's program and its `assets` folder. A small file named `current`
beside the folders names the build in use.

### Where your games go

The app has a folder of its own, which it makes when it opens. You never choose or browse to a folder.

- `Games\PSP` in your user folder holds your disc images and your `EBOOT.PBP` folders, also in folders in it. They
  then show on **Your games**.
- On a USB drive or an SD card, make a folder `Games\PSP`. The app looks there too while the drive is in. It takes
  every drive that Windows names removable.

```
%USERPROFILE%\Games\PSP\
├── ULUS10041 - Lumines.iso   a disc image you put here
└── Cave Story\EBOOT.PBP      a homebrew game in a folder of its own
```

### Your games

The table lists every game the app found. For each game it shows the title and the ID, such as ULUS… or UCES….
Both come from the `PARAM.SFO` inside the image. The table also shows the game's kind, its file and its
[screen setting](#screen-setting). There are two kinds of games:

- **Disc images** in the game folders. The app reads an ISO or CSO for its title, ID and pictures. A **CHD** shows
  its file name, because the app does not look into this MAME archive format. PPSSPP plays it the same.
- **Memory stick games**, which are folders with the file `EBOOT.PBP`. They sit in the game folders and in
  `PSP\GAME` on PPSSPP's memory stick. PPSSPP keeps homebrew and installed games there. A game's update there is not
  a game to start. Its `PARAM.SFO` says category PG. PPSSPP lays the update over the disc game by itself.

**PPSSPP settings**, under the games, opens PPSSPP's own window. Use it for PPSSPP's settings, its controller settings
and its game list.

**Exit PPSSPP**, the first button under the games, closes PPSSPP from the app. Use it when the line under the tabs
asks you to close PPSSPP first. The button is on only while PPSSPP runs. A click ends PPSSPP at once, with no
question. A game that is running ends without saving.

**Games Uninstall**, the pill above, deletes the chosen game from the disk.

1. A window first lists what it will delete. One row is the disc image, or a memory stick game's own folder, with its
   size. Another is the game's old shortcut in Steam, when there is one.
2. Every row starts checked. Uncheck what you want to keep.
3. Press **Delete marked**. **Cancel** deletes nothing.

The saves on the memory stick stay.

The app deletes a memory stick game together with its folder. So it will not delete a memory stick game in these
places:

- at the top of a drive
- loose in the game folder itself
- in a folder that also holds another game

The line under the tabs then says so. Delete such a game by hand.

The **i** under the list says in short what **Start game** and **Screen setting** do.

#### Old shortcuts in Steam

Earlier versions of the app put games in Steam. [Win Game Loader](loader.md) starts your games now, so the app adds nothing
to Steam anymore. The shortcuts it made before keep working until you take them out.

While Steam has such shortcuts, the line under the tabs says how many, and the pill **Steam Clean up** shows. It asks
first. Then it takes out every shortcut this app made, with its pictures. Your games stay, and so do all other shortcuts
in Steam.

Steam keeps these files in memory. So a running Steam closes for the change and then starts again.

#### Screen setting

The **Screen setting** column sets how each game fills the screen:

- **Original** shows the PSP's picture in its own shape. This is PPSSPP's default.
- **Fill screen** stretches the picture to fill the window.

The app keeps the choice in the game's own settings in PPSSPP. That is the file `<ID>_ppsspp.ini` beside
`ppsspp.ini`, for example `ULUS10041_ppsspp.ini`. A game without its own file starts with PPSSPP's own setting.
The column then shows that setting.

PPSSPP's own settings for a game also live in that file. A game's file holds a copy of your controller mapping and
your post-processing shaders. PPSSPP needs that copy, or it uses its own mapping for the game. The app makes the copy
when it makes the file. A later change to these in PPSSPP's main settings does not reach the game's file.

A game without a disc ID has no box to change. That can be a CHD or a homebrew game. The app writes nothing while
PPSSPP runs.

#### Start game

The **Start game** tab, beside **Your games**, is a button. Choose a game in the table and click it. The game starts
directly in PPSSPP. It starts full screen in the [play mode](#the-play-mode), as [Win Game Loader](loader.md) starts it.
PPSSPP's pause menu then has an **Exit** entry.

The line under the tabs says **Starting…** until PPSSPP runs. When PPSSPP does not run within 30 seconds, the line
says so. The emulator log under **View logs** then says why. While PPSSPP already runs, the app starts no second game.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60
frames a second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The
keys work while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Lumines 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the app saves the video.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

Start the game from Win Game Loader or with **Start game**. The keys do not work for a game that you open
from PPSSPP's own window.

#### Take a screenshot

**Alt+F11** saves a picture of the game in your **Pictures** folder. It gets the same kind of name as a video. The key
works with or without a recording.

**Alt+F7** saves ten pictures in a row, three a second. Their names end in 01 to 10. A notice tells you when the app has
saved the last one.

### Memory cards

A PSP game keeps each save as a folder on the memory stick, not on a card file. This tab lists the saves in
`PSP\SAVEDATA` on PPSSPP's memory stick. For each save it shows these things:

- the game
- the save's title
- its folder
- its size
- the date and time of its newest file

Select a save to see its picture and what the game says is in it.

- **Export…** writes the selected saves to one `.zip`, each as its folder. You can keep the file or share it.
- **Import…** puts the saves from a `.zip` on the memory stick. A `.zip` exported here goes back as it is. A `.zip`
  with a save's files at the top goes in under the `.zip`'s own name. The app asks before it replaces a save that
  is there already.
- **Delete…** deletes the selected saves after the app asks. A deleted save is gone. Export it first to keep a copy.

The app imports and deletes nothing while PPSSPP runs. Close PPSSPP first.

### View logs

This tab shows everything the app said and did, with the time. The log holds, among other things:

- PPSSPP installed or removed
- what the app set up in PPSSPP
- files renamed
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

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\win-ppsspp.log`. The file turns over at 1 MB.
The app keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs
tab. It also removes the three older files. The log holds what the app did, and nothing personal. Every line writes
your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

Two buttons sit above the log. **Win PPSSPP Manager** shows the app's own log. **PPSSPP** shows what PPSSPP wrote
while the last games ran. The [play mode](#the-play-mode) writes it to
`%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\emulator.log`. It copies in PPSSPP's own log of each run, line by
line. Every line starts with its time and a level: INFO, WARNING or ERROR. Every line writes your user folders as
`%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`. This file also turns over at 1 MB, and the app keeps the three
older files. With **PPSSPP** chosen, **Clear logs** empties that log and removes its three older files.

Each game's part opens with these lines, written before the game starts:

- how the play mode started PPSSPP
- the PPSSPP build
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
  PPSSPP while the game ran

A line PPSSPP writes is an ERROR when it starts with error or tells of a crash. A line is a WARNING when it starts
with warning or tells of something that failed. A game can be ended together with the play mode that logs it. The
next start then says so first, with what the event logs have from that start on.

## Renaming the files

A dumped disc often gets a meaningless file name. **Games Rename** fixes that. It opens a window with the ISO and CSO
images the app found. For each image it shows the name it would get from its own `PARAM.SFO`. Pick one of eight
naming templates, such as `ULJM05437 - Ever17.iso` or `Ever17 [ULJM05437].iso`. Then press **Rename all**.

The window shows the selected game's pictures. A click cycles ICON0, PIC0 and PIC1. For a title in another language
you can type a **translation**. The new file name then uses it as the title. **Translate** opens the title in Google
Translate. The app never takes over a name that another file already has. It removes characters that are illegal in
file names.

The app never renames a memory stick game, because its file must stay `EBOOT.PBP`. It does not read a CHD. With no
ISO or CSO image found, **Games Rename** is off. An [old shortcut in Steam](#old-shortcuts-in-steam) does not start
a renamed game, because it names the file. Win Game Loader does.

## The play mode

**Start game** and [Win Game Loader](loader.md) do not start PPSSPP itself. They start the app's own program with
`--play`, which starts PPSSPP with the game, full screen. An old shortcut in Steam does the same. The play mode shows no
window of the app.

- The play mode starts whichever PPSSPP build is in use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  PPSSPP then has ten seconds to close before the app ends it.
- The play mode points the build at PPSSPP's memory stick, with your saves and settings.
- The play mode copies PPSSPP's log into the emulator log under [View logs](#view-logs).
- When the game starts without a controller, a notice over the game says so for 8 seconds. It goes when a controller
  connects.
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New PPSSPP releases

Each version of the app holds one PPSSPP release, the one **PPSSPP Install** puts in. When the window opens, the app
asks GitHub for PPSSPP's newest release. That release may be newer than the app's. The tooltip of the **PPSSPP**
line and the log then say so. They give the address of what is new. The app does not install it by itself, but the
[version manager](#versions) can.

A newer PPSSPP comes with a newer version of the app. You get it from the [portal](../portal.md). After you update
the app, the tooltip and the log say so, and **PPSSPP Install** brings it.

## How it works

### PPSSPP's memory stick

PPSSPP on Windows keeps its memory stick in the `memstick` folder beside its program. A file `installed.txt` beside
the program can name another folder. So before PPSSPP starts, the app writes that file in the build in use, as
PPSSPP writes it. Every build then shares `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\PPSSPP`, with your saves,
settings and memory stick games.

### PPSSPP's settings

Once PPSSPP is installed, the app turns off PPSSPP's notice of a newer release. It does so each time the window
opens, while PPSSPP does not run. The setting is in `PSP\SYSTEM\ppsspp.ini` on PPSSPP's memory stick. A newer PPSSPP
comes with the app instead. Everything else in the file stays as PPSSPP wrote it. What changed goes to the log.

### Controllers

You map the controls in PPSSPP's own window. Open **PPSSPP settings**, then **Settings > Controls**.

### PPSSPP's log

The play mode starts PPSSPP with `--log`, PPSSPP's own option for a log file. PPSSPP adds to that file at every
start. So the play mode removes the last game's log first. The file is `ppsspp.log` beside the app's log.

### Recording

The play mode holds Alt+F7 to Alt+F11 with Windows' `RegisterHotKey`. That needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds PPSSPP's window
by PPSSPP's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and `libx264` encodes
it there. So a recording takes no memory of the graphics card.

The sound comes from Windows' own loopback of the default sound output. What ffmpeg says goes to `recording.log`
beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

### A game that is gone

A game may no longer be there. It was deleted, renamed or moved, or its drive is not in. An old shortcut in Steam
then does not start PPSSPP. A window says which file is missing and what to do. The window closes by itself after a
minute, so Steam sees the game end.

## What goes where

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\app` |
| PPSSPP, a folder for each build | `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\emulator` |
| PPSSPP's saves, settings, memory stick games | `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\PPSSPP` (the PSP's memory stick) |
| Each game's screen | `PSP\SYSTEM\<ID>_ppsspp.ini` on PPSSPP's memory stick |
| Your games | `Games\PSP` in your user folder, and `Games\PSP` on a removable drive |
| The app's settings | `%APPDATA%\bc250-windows-suite\win-ppsspp.ini` |
| The app's log | `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\win-ppsspp.log` |
| The emulator log | `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\emulator.log` |
| PPSSPP's own log of its last run | `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\ppsspp.log` |
| What ffmpeg said in the last recording | `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\recording.log` |
| Recordings and screenshots | Your **Videos** and **Pictures** folders |
| The old shortcuts in Steam | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The covers an earlier version kept | `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\covers` |

Nothing goes in the registry. The app only reads these things there:

- Steam's folder
- for the emulator log, the board, its BIOS, the processor and the monitors

## Install and remove

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\ppsspp\run.ps1
```

A release of the app is a folder with its program and `install.ps1`. Run the installer as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app and the PPSSPP it installed
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings, covers and log
```

Removing the app also removes the PPSSPP it installed. PPSSPP's memory stick always stays, with your saves, settings
and memory stick games. Your games stay too. Without `--purge`, the app's settings, the covers and all the logs stay.
`--purge` removes them too.

Without the app, Win Game Loader no longer starts your PSP games. Old shortcuts in Steam no longer start them either. So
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

GPL-3.0-or-later. PPSSPP is a separate program under its own license (GPL-2.0-or-later), downloaded from its own
release.
