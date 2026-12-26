<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win PPSSPP Manager](../assets/ppsspp/win-ppsspp.webp){ .app-logo }

# Win PPSSPP Manager

Win PPSSPP Manager plays **PSP games** on the **AMD BC-250** under Windows with [PPSSPP](https://www.ppsspp.org), an
open-source PSP emulator. The app does these things for you:

- It installs the PPSSPP release it was made with.
- It finds your games and adds them to Steam.
- It renames your disc images after their own titles.

A game then starts from Steam like any other game. [Win Game Loader](loader.md) lists and starts them too, without Steam.
You do these things in the app:

- the [saves](#memory-cards) on PPSSPP's memory stick
- each game's [screen](#screen-setting)

PPSSPP's own window holds its settings. **PPSSPP settings** under the games opens it. [**Start game**](#start-game)
starts the chosen game directly, without Steam. [**Start in Steam**](#start-in-steam) starts it through Steam.

PPSSPP decides whether a game runs, and how well. Its [compatibility list](https://report.ppsspp.org) shows what
others found.

## What you need

- **Your games**, dumped from your own discs. These are ISO, CSO or CHD images. Homebrew and games bought digitally
  come as a folder with the file `EBOOT.PBP`. The app never downloads games.
- **Steam**, started at least once, to start the games from Steam.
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

- **Installed**, an arrow into a tray, shows the app's own state, such as **Not installed**
- **Controller**, a gamepad, shows **Controller connected**, or **No controller** when none is, checked again every few seconds
- **Steam**, Steam's logo, is green while Steam runs and is signed in, and orange when it is not
- **Info**, an *i*, shows the app's version and the links to PPSSPP's release notes and to this wiki on a click

The window is black with silver text, whatever theme you choose in the portal.

A game started from Steam reads the controller that is connected when it starts. So switch your controller on
first. A game in Steam starts only while Steam is signed in. So start Steam and sign in before you start a game.

Under the header is a second row of four pills.
Each pill shows what it is for on top and what it does under it:

- **Games Rename**
- **Games Uninstall**
- **Available in Steam**, which counts your games in Steam
- **Play time**, the time spent in all your games together, as PPSSPP counts it. The tooltip shows each game's time.

Your games go into the app's own folder. See [Where your games go](#where-your-games-go). You never choose or browse
to a folder.

Below the pills are two columns. The first column has two lines, **PPSSPP:** and **Game folder:**. Each line says in
short where that part stands, with more in its tooltip. The second column shows the **Installed version:** of
PPSSPP. Under it, **Recording** and **Screenshot** name the keys of [Record a game](#record-a-game) and
[Take a screenshot](#take-a-screenshot). A long game folder never makes the window wider. It is cut at the column's
edge, and its tooltip names every folder.

Then comes a row of six tabs:

- **Your games**
- **Start game**
- **Start in Steam**
- **Memory cards**
- **View logs**
- **Clear logs**

**Start game**, **Start in Steam** and **Clear logs** are buttons.

The two state lines say this:

- **PPSSPP** says **Not installed. Install it with the Install button.** or **Installed. Uninstall with the
  Uninstall button.**
    - The tooltip says which release is installed, or what Install takes. It also says when a newer PPSSPP is out.
    - When another release is in use, the tooltip and the log say so. **PPSSPP Install** then puts the app's own
      release back in use.
    - **PPSSPP Install** downloads PPSSPP from its GitHub release, about 19 MB. The app checks it against its
      checksum before it installs it.
    - **PPSSPP Uninstall** removes PPSSPP again. PPSSPP's memory stick stays, with your saves, settings and memory
      stick games.
- **Game folder** shows where the app looks for games. These are `Games\PSP` in your user folder and a removable
  drive's `Games\PSP`.
    - The **i** beside them says what goes there.
    - The tooltip says how many games are on PPSSPP's memory stick.
    - The app also finds games in subfolders, up to five folders deep. So a folder per game is fine.

### Versions

The version box in the header is a pill. A click opens the list of the PPSSPP builds you installed. A check mark
shows the one in use. Pick another build to put it in use. The games in Steam start whichever build is in use. Every
build shares PPSSPP's memory stick, with your saves, settings and memory stick games.

**Manage versions…** under the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder.
    - A check mark shows the one in use.
    - The one this version of the app installs is marked **Tested**.
    - **Use** puts the chosen build in use.
    - **Delete** removes it. You cannot delete the one in use.
    - **Add** (**Custom build**) takes a PPSSPP archive of your own, a `.zip` as PPSSPP's releases come. The app
      does not check it.
- **Download** gets other builds from GitHub.
    - **Refresh** asks GitHub which releases have a Windows x64 zip.
    - **Download** fetches the chosen build. It checks it against the SHA-256 GitHub publishes for it, and puts it
      beside the others.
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

The table lists every game found. For each game it shows the title and the ID, such as ULUS… or UCES…. Both come
from the `PARAM.SFO` inside the image. The table also shows the game's kind, its file and its
[screen setting](#screen-setting). There are two kinds of games:

- **Disc images** in the game folders. The app reads an ISO or CSO for its title, ID and pictures. A **CHD** is
  listed under its file name. The app does not look into this MAME archive format. So Steam gets no pictures from a
  CHD, but PPSSPP plays it the same.
- **Memory stick games**, which are folders with the file `EBOOT.PBP`. They sit in the game folders and in
  `PSP\GAME` on PPSSPP's memory stick. PPSSPP keeps homebrew and installed games there. A game's update there is not
  a game to start. Its `PARAM.SFO` says category PG. PPSSPP lays the update over the disc game by itself.

**PPSSPP settings**, under the games, opens PPSSPP's own window. Use it for PPSSPP's settings, its controller settings
and its game list.

**Exit PPSSPP**, the first button under the games, closes PPSSPP from the app. Use it when the line under the tabs
asks you to close PPSSPP first. The button is on only while PPSSPP runs. A click ends PPSSPP at once, with no
question. A game that is running ends without saving.

**Games Uninstall**, the pill above, deletes the chosen game from the disk.

1. A window first lists what would go, a row each with its size. That is the disc image, or a memory stick game's
   own folder. It is also the game's Steam shortcut when the game is in Steam.
2. Every row is checked. Uncheck what you want to keep.
3. Press **Delete marked**. **Cancel** deletes nothing.

The saves on the memory stick stay. The app will not delete some games, such as one at the top of a drive, or one in
a folder that holds another game. The line under the tabs then says so. Delete such a game by hand.

#### Steam

Check the games you want in Steam and press **Update Steam**. The app adds them to Steam as non-Steam games. Each
game gets its own pictures from inside the image:

- the game's icon and background as its pictures
- its icon (`ICON0.PNG`) as the logo on the banner

The app takes out the games you unchecked and the games it no longer finds. Steam keeps these files in memory. So
Steam closes for the change and starts again.

The info symbol under the list says in short what the boxes, the two start tabs and **Screen setting** do.
**Steam** in its text is a link. It opens Steam's library, and Steam starts when it does not run.

In Steam, each game's name starts with its system, for example **[PSP] Lumines**. So it stands apart in Steam's
menus from the same title on Steam or on another system. A game whose name in Steam differs from its title in the
app is renamed the next time you press **Update Steam**. Until then, **Update Steam** is on for it. Steam sees the
renamed game as a new one. Its play time stays. A controller layout or collection you set for it in Steam has to be
set again.

The games are in the library under **Non-Steam**. Each one starts the game full screen in PPSSPP, in the
[play mode](#the-play-mode). PPSSPP's pause menu then has an **Exit** entry.

##### Covers

A PSP game has no cover in the shape Steam's library uses. So the app draws one, with the game's icon and its title
on a dark background. You can enter a SteamGridDB API key under **Steam artwork…**. One key serves the whole suite.
With the key, the app takes a cover from SteamGridDB for each game instead. The background and the logo on the game's
page stay the game's own. The app looks up a game by its title as the list shows it.
[Covers from SteamGridDB](covers.md) has the key, how the app looks up a game and how to use a picture of your own.

#### A game in Steam more than once

The app checks whether a game has more than one shortcut in Steam. When one has, the line under the tabs names the
game and says how often it is there. The tooltip of its **In Steam** box says the same. **Update Steam** is then on
for it. It leaves one shortcut of each game, with the latest play time, and takes the others out. Its question says
how many double shortcuts go.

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

The tab beside Your games, **Start game**, is a button. Choose a game in the table and click it. The game starts
directly in PPSSPP, without Steam. It starts full screen in the [play mode](#the-play-mode), as its shortcut in Steam
starts it. The game need not be in Steam.

The line under the tabs says **Starting…** until PPSSPP runs. When PPSSPP does not run within 30 seconds, the line
says so. The emulator log under **View logs** then says why. While PPSSPP already runs, the app starts no second game.

#### Start in Steam

The tab beside Start game, **Start in Steam**, is a button. Choose a game in the table and click it. The game starts
through Steam, as its shortcut in Steam starts it.

When Steam does not run, the app starts Steam first and waits until it is signed in. That takes a while. Then the
app starts the game. The line under the tabs says **Starting…** until PPSSPP runs. It says so when Steam did not
start the game. While PPSSPP already runs, the app starts no second game. The tab you were on stays open.

The app does not start a game that is not in Steam yet. The line under the tabs then says to check it and press
**Update Steam** first.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60
frames a second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The
keys work while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Lumines 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the video is saved.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

Start the game from Steam or with **Start game**. A game that PPSSPP opened from its own window cannot be recorded.

#### Take a screenshot

**Alt+F11** saves a picture of the game that runs in your **Pictures** folder, named as a video is. It works with or
without a recording.

### Memory cards

A PSP game keeps each save as a folder on the memory stick, not on a card file. This tab lists the saves in
`PSP\SAVEDATA` on PPSSPP's memory stick. For each save it shows these things:

- the game
- the save's title
- its folder
- its size
- when it was last written

Select a save to see its picture and what the game says is in it.

- **Export…** writes the selected saves to one `.zip`, each as its folder. You can keep the file or share it.
- **Import…** puts the saves from a `.zip` on the memory stick. A `.zip` exported here goes back as it is. A `.zip`
  with a save's files at the top goes in under the `.zip`'s own name. The app asks before it replaces a save that
  is there already.
- **Delete…** deletes the selected saves after the app asks. A deleted save is gone. Export it first to keep a copy.

The app imports and deletes nothing while PPSSPP runs. Close PPSSPP first.

### View logs

This tab shows everything the app said and did, with the time. The log holds these things:

- PPSSPP installed or removed
- what the app set up in PPSSPP
- files renamed
- every change to Steam
- every error

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\win-ppsspp.log`. The file turns over at 1 MB.
The app keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs
tab. It also removes the three older files. The log holds what the app did. It holds neither your SteamGridDB key
nor anything personal. Every line writes your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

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
- each controller, or a warning that none is connected
- whether Steam started the game, with what it passed on about controllers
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
ISO or CSO image found, **Games Rename** is off. A renamed game that is in Steam needs **Update Steam** afterward,
because its shortcut names the file.

## The play mode

A game's shortcut in Steam does not start PPSSPP itself. It starts the app's own program with `--play`, which starts
PPSSPP with the game, full screen. **Start game** and [Win Game Loader](loader.md) do the same. The play mode shows no
window of the app.

- The shortcuts keep working when another PPSSPP build is put in use. The play mode starts whichever build is in use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  PPSSPP then has ten seconds to close before the app ends it.
- The play mode points the build at PPSSPP's memory stick, with your saves and settings.
- The play mode copies PPSSPP's log into the emulator log under [View logs](#view-logs).
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New PPSSPP releases

Each version of the app holds one PPSSPP release, the one **PPSSPP Install** puts in. When the window opens, the app
asks GitHub for PPSSPP's newest release. When that release is newer, the PPSSPP line's tooltip and the log say so,
with a link to what is new. The app does not install it by itself, but the [version manager](#versions) can.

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

The play mode holds Alt+F8 to Alt+F11 with Windows' `RegisterHotKey`, which needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds PPSSPP's window
by PPSSPP's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and `libx264` encodes
it there. So a recording takes no memory of the graphics card. The sound comes from Windows' own loopback of the
default sound output. What ffmpeg says goes to `recording.log` beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

### A game renamed, moved or gone

A game you rename or move after it is in Steam keeps its mark. The app knows each game in Steam by its code. A game
without a code it knows by its file's size. So on **Refresh** the app finds the game again under its new name,
checked. The line under the tabs says so. **Update Steam** then takes the old shortcut out and puts the game in
under its new name.

A shortcut to a game that is no longer there does not start PPSSPP. The game may be deleted, or on a drive that is
not in. A window then says which file is missing and what to do. It closes by itself, so Steam sees the game end.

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
| The Steam shortcuts | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The pictures found on SteamGridDB | `%LOCALAPPDATA%\bc250-windows-suite\win-ppsspp\covers` |
| The SteamGridDB key | `%APPDATA%\bc250-windows-suite\steamgriddb-key` |

Nothing goes in the registry. The app only reads Steam's folder and sign-in state there.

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
and memory stick games. Your games stay too. The games in Steam then no longer start. So take them out first.
Uncheck them and press **Update Steam**.

## Disclaimer

The BC250 Windows Suite is an independent community project, not affiliated with or endorsed by AMD, ASRock, Sony,
Microsoft, NVIDIA, Valve, or the makers of the emulators and the other programs the apps work with. BC-250 is AMD's
product name. FSR and FidelityFX are AMD's too. PlayStation, PS4, PS5, PS3, PS2, PSP, PS Vita, PSN, DualSense and Remote
Play are Sony's; XBOX, XBOX 360, XBOX Cloud Gaming, Game Pass, DirectX and Windows are Microsoft's; NVIDIA and DLSS are
NVIDIA's; Steam, Steam Deck and Big Picture are Valve's; the names of the emulators (shadPS4, KytyPS5, RPCS3,
PPSSPP, PCSX2, Vita3K, Xenia) and of HelixSR, OptiScaler, DirectMesh, Nagi and amdgpu-wddm belong to their owners.
The suite uses them only to say what its apps work with. All other product and company names belong to their owners.

## License

GPL-3.0-or-later. PPSSPP is a separate program under its own license (GPL-2.0-or-later), downloaded from its own
release.
