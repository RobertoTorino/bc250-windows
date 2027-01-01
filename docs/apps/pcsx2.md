<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win PCSX2 Manager](../assets/pcsx2/win-pcsx2.webp){ .app-logo }

# Win PCSX2 Manager

Win PCSX2 Manager plays **PS2 games** on the **AMD BC-250** under Windows with [PCSX2](https://pcsx2.net), an
open-source PS2 emulator. The app does these things for you:

- It installs the PCSX2 nightly build chosen for this version of the app, and sets it up.
- It takes your PS2 BIOS.
- It finds your games.

[**Start game**](#start-game) starts the game you choose. [Win Game Loader](loader.md) lists and starts your games too.
The app puts no games in Steam. See [Old shortcuts in Steam](#old-shortcuts-in-steam).

You do these things in the app:

- the [memory cards](#memory-cards)
- each game's [screen](#screen)

PCSX2's own window holds its settings. **PCSX2 settings** under the games opens it.

PCSX2 decides whether a game runs, and how well. Its [compatibility list](https://pcsx2.net/compat) shows what others
found.

## What you need

- **Your games**, dumped from your own discs. They can be ISO images, or compressed CHD, CSO, ZSO or GZ files. The
  app never downloads games.
- **The PS2's BIOS**, dumped from your own console. [PCSX2's BIOS page](https://pcsx2.net/docs/setup/bios) says how,
  with the biosdrain homebrew. The app cannot ship the BIOS. Put the dump, a `.bin` file, in `Games\PS2\BIOS` in
  your user folder. PCSX2 needs the BIOS to start any game.
- **Windows 11**. PCSX2 comes as a `.7z` archive, which Windows 11's own `tar` unpacks. The `tar` of Windows 10
  cannot, and **Install** then says so.
- **Microsoft's Visual C++ runtime**. The app tells you when its files are missing. It then gives the address of
  Microsoft's installer.
- **ffmpeg**, to [record a game](#record-a-game) or [take a screenshot](#take-a-screenshot). Install it with
  `winget install --id Gyan.FFmpeg`. The app uses the `ffmpeg` it finds on the PATH.

## Using it

The header has four pills:

- **PCSX2 version**, which opens the list of builds
- **PCSX2 Install**
- **PCSX2 Uninstall**
- **Refresh**, which reads everything again

At the right end of the title row are round symbols. Each one shows a state. A symbol is green when all is
well, and orange when not. Hold the pointer over a symbol to read its state in full.

- **PCSX2**, an arrow into a tray, shows **Ready**, **No games**, **No BIOS** or **Not installed**.
- **Controller**, a gamepad, shows **Controller connected** or **No controller**. The app looks again every few
  seconds.
- **Info**, an *i*, opens on a click. It shows the app's version, with links to PCSX2's release notes and to this
  wiki.

When the window opens without a controller, a Windows notification says so too. It asks you to switch the controller
on or wake it. A click on it brings the window to the front.

The window is black with silver text, whatever theme you choose in the portal.

A game reads the controller that is connected when the game starts. So switch your controller on first.

Under the header is a second row of pills. Each pill shows what it is for on top and what it does under it:

- **Games Uninstall**
- **BIOS Uninstall**
- **Play time**, the time spent in all your games together, as PCSX2 counts it. The tooltip shows each game's time.
- **Steam Clean up**, which shows only while Steam has [old shortcuts](#old-shortcuts-in-steam) of this app

Your games and your BIOS dump go into the app's own folder. See [Where your games go](#where-your-games-go). You
never choose or browse to a folder.

Below the pills are two columns. The first column has three short lines, **PCSX2:**, **BIOS:** and **Game folder:**.
Their tooltips say more. The second column shows the **Installed version:** of PCSX2. Under it, **Recording** and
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

The three state lines say this:

- **PCSX2** says **Not installed. Install it with the Install button.** or **Installed. Uninstall with the Uninstall
  button.**
    - The tooltip says which build you have, or which build **Install** downloads. It also says when a newer build is
      out.
    - When another build is in use, the tooltip and the log say so. **PCSX2 Install** then puts the app's own build
      back in use.
    - **PCSX2 Install** downloads PCSX2 from its GitHub release, about 30 MB. This is the nightly chosen
      for this version of the app. The app checks the file against its checksum before it installs it.
    - The app then sets PCSX2 up. See [PCSX2's settings](#pcsx2s-settings).
    - **PCSX2 Uninstall** removes every installed build of PCSX2. PCSX2's own folder stays, with the BIOS, your
      memory cards, saves and settings. While PCSX2 runs, the app asks you to close it first.
- **BIOS** shows the name of the BIOS dump PCSX2 uses, and nothing else. Without a dump, it says **Not installed.**
    - The **i** beside it says what PCSX2 needs the BIOS for, and where it goes.
    - Put your dump in `Games\PS2\BIOS` in your user folder. Put the files with the same name beside it, such as
      `.NVM` and `.MEC`. PCSX2 needs only the `.bin`.
    - The app copies the dump into PCSX2's `bios` folder by itself, when the window opens and on **Refresh**. PCSX2
      then uses it.
    - **BIOS Uninstall** takes a dump out of PCSX2's folder and out of `Games\PS2\BIOS` again, with those files.
      PCSX2 then uses another dump in the folder, when there is one.
    - PCSX2's folder is in the tooltip.
- **Game folder** shows where the app looks for games. These are `Games\PS2` in your user folder and a removable
  drive's `Games\PS2`.
    - The **i** beside the folders says what goes there.
    - The app also finds games in subfolders, up to five folders deep. So a folder per game is fine.

### Versions

The version box in the header is a pill. A click opens the list of the PCSX2 builds you installed. A check mark shows
the one in use. Pick another build to put it in use. A game always starts in the build in use. Every build
shares PCSX2's own folder, with the BIOS, memory cards, saves and settings.

**Manage versions…** under the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder.
    - A check mark shows the one in use.
    - The one this version of the app installs is marked **Tested**.
    - **Use** puts the chosen build in use.
    - **Delete** removes it, but never the one in use.
    - **Add** (**Custom build**) takes a PCSX2 archive of your own. It is a `.7z`, like PCSX2's own releases. The
      app does not check it.
- **Download** gets other builds from GitHub.
    - **Refresh** asks GitHub which builds there are. These are the newest nightlies and the newest stable release.
    - **Download** fetches the chosen build. It checks it against the SHA-256 GitHub publishes for it, and puts it
      beside the others.
    - **Use** then puts it in use.

To go back to the app's own build, pick it in the version pill's list. You can also press **PCSX2 Install**. When the
build is still there, Install puts it back in use without a download.

Each build has a folder of its own, with PCSX2's catalog of games in its `resources` folder. A small file named
`current` beside the folders names the build in use.

### Where your games go

The app has folders of its own, which it makes when it opens. You never choose or browse to a folder.

- `Games\PS2` in your user folder holds your disc images. You can use folders in it too. The games
  then show on **Your games**.
- On a USB drive or an SD card, make a folder `Games\PS2`. The app looks there too while the drive is in. It takes
  every drive that Windows names removable.
- `Games\PS2\BIOS` in your user folder holds your console's BIOS dump. The app copies it into PCSX2.

```
%USERPROFILE%\Games\PS2\
├── BIOS\                     the BIOS dump you put here: SCPH-70012.bin, SCPH-70012.nvm, ...
├── SLUS_215.53.Lumines.iso   a game you put here
└── Puzzle\Tetris.chd         a game in a folder of its own
```

### Your games

The table lists every game the app found:

- The app reads an **ISO** for its `SYSTEM.CNF`. That file names the program the console boots. That name is the
  game's **ID** (SLUS-12345), shown beside the title.
- A **CHD, CSO, ZSO or GZ** holds the same disc, compressed. The **Type** column shows which. The app does not look
  into those formats, so the row has no ID. PCSX2 plays them the same.
- **File name** is the image's name. Its folder is in the tooltip.

A PS2 disc carries no title of its own. The app looks up the ID in PCSX2's own catalog of PS2 games, and takes the
title from there. A game PCSX2 does not know gets its file's name, without the ID in it. So
`SLUS_215.53.Lumines Plus.iso` is **Lumines Plus**.

**PCSX2 settings**, under the games, opens PCSX2's own window. Use it for PCSX2's settings, the controllers and its
game list. PCSX2 writes its settings into its own settings file when it closes.

**Exit PCSX2**, the first button under the games, closes PCSX2 from the app. Use it when the line under the tabs asks
you to close PCSX2 first. You can click it only while PCSX2 runs. A click ends PCSX2 at once, with no question. A game
that is running ends without saving.

**Games Uninstall**, the pill above, deletes the chosen game from the disk.

1. A window first lists what it will delete. The disc image has a row with its size. The game's old shortcut in
   Steam has a row too, when there is one.
2. Every row starts checked. Uncheck what you want to keep.
3. Press **Delete marked**. **Cancel** deletes nothing.

The memory cards stay. So do the game's folder and the other files in it.

#### Screen

A PS2 game shows a 4:3 picture, with borders on a wide screen. **Screen setting** sets how a game fills the screen.
You set it per game:

- **Original** shows the PS2's picture as it is.
- **Widescreen** uses PCSX2's widescreen patch for the game. The patch draws a wider view without stretching. The app
  offers it only for a game PCSX2 has a patch for.
- **Fill screen** stretches the picture to fill the screen. Round things look wider.

PCSX2 keeps the choice in the game's own settings. A compressed image has no choice here. The app does not look into
it, so it does not know the game's settings file.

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
directly in PCSX2. It starts full screen in the [play mode](#the-play-mode), with the mouse pointer hidden, as
[Win Game Loader](loader.md) starts it. PCSX2 exits when the game does. **Select + Start** on the controller ends the
game too. See [PCSX2's settings](#pcsx2s-settings).

The line under the tabs says **Starting…** until PCSX2 runs. When PCSX2 does not run within 30 seconds, the line says
so. The emulator log under **View logs** then says why. While PCSX2 already runs, the app starts no second game.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60
frames a second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The
keys work while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys. F7 to F11 without Alt stay PCSX2's own keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Lumines Plus 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the app saves the video.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

Start the game from Win Game Loader or with **Start game**. The app cannot record a game that
you opened in PCSX2's own window.

#### Take a screenshot

**Alt+F11** saves a picture of the game in your **Pictures** folder. It gets the same kind of name as a video. The key
works with or without a recording.

**Alt+F7** saves ten pictures in a row, three a second. Their names end in 01 to 10. A notice tells you when the app has
saved the last one.

### Memory cards

The **Memory cards** tab shows the memory cards in PCSX2's memory card folder. That is `memcards` in PCSX2's own
folder, or the folder set in PCSX2. The tab also shows the saves on the card you choose:

- each save's title
- its folder on the card
- its size
- when it was saved

The list marks the card in each of PCSX2's slots with **(slot 1)** or **(slot 2)**. **Slot** puts the chosen card in
a slot, or takes it out of one. A game saves to the card in slot 1, and some games use slot 2 too. A card is in one
slot at most. A card you put in a slot takes the place of the card there.

Select a save to see its 3D icon as a still picture, as the PS2's browser shows it.

- **Import…** puts save files on the card. It takes these kinds:
    - MAX Drive (`.max`)
    - EMS (`.psu`)
    - SharkPort (`.sps`)
    - X-Port (`.xps`)
    - Code Breaker (`.cbs`)
    - PSV (`.psv`, from a PS3)

    A save that is already on the card stays as it is. Delete it first to replace it. When the card has too little
    space for all of them, the app puts none on it.
- **Export…** saves the selected saves as `.psu` or `.max` files, to keep or to share. For one save, it asks for a
  file name. With more saves, you choose a folder for them. Each file is named after the save's folder, its title and a
  checksum.
- **Copy to…** copies the selected saves onto another card.
- **Delete…** deletes the selected saves.
- **New card…** makes a new, empty card.
    - A name ending in `.ps2` is PCSX2's own kind.
    - A `.mc2` card has no error-correcting code (ECC). A MemCard PRO2 reads this kind.
    - The PS2's own card is 8 MB. PCSX2 also takes 16, 32 and 64 MB, which not every game works with.
    - **Slot** then puts the new card in a slot.
- **Format…** empties the card. Every save on it goes.
- **Check** checks the card's file system. It also checks every page against its ECC, when the card has one. It says
  what it found.

Before every change, the app copies the card beside it as `<card>.<date and time>.bak`, for example
`Mcd001.ps2.20261016-093000.bak`. It keeps the newest 10 per card. PCSX2 does not list these as cards. To go back to
one, close PCSX2. Then rename the card and give the backup the card's name.

The app makes a change on a copy of the card. The copy takes the card's place when the change is complete. So a
change that fails leaves the card as it was.

You cannot change a card while PCSX2 runs. PCSX2 keeps the card in memory and would write its own copy over the change.
The tab says so. Import, copy, delete, format and the slot wait until you close PCSX2. Export and check work, because
they only read the card. You can also make a new card.

The tab reads PS2 cards. PCSX2 can also keep a card as a folder. It can also play PS1 games with PS1 cards (`.mcd`,
`.mcr`). The tab lists those cards and says it cannot read them. A PS2 can copy a PS1 save onto a PS2 card. The tab
lists such a save with its title.

### View logs

This tab shows everything the app said and did, with the time. The log holds, among other things:

- PCSX2 installed or removed
- what the app wrote in PCSX2's settings
- the BIOS taken into PCSX2
- each change to a memory card
- every change to Steam
- every error

A game that starts in the [play mode](#the-play-mode) is in the log by its file's name.

PCSX2 keeps a log of its own last run. When the window opens, and on **Refresh**, the app sums that run up in one line:

- the game
- how long you played it, and until when
- the controller

PCSX2 writes its log over at every start. So when you play two games before the app looks, it sums up only the last
run.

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

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\win-pcsx2.log`. The file turns over at 1 MB.
The app keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs
tab. It also removes the three older files. The log holds what the app did, and nothing
personal. Every line writes your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

Two buttons sit above the log. **Win PCSX2 Manager** shows the app's own log. **PCSX2** shows what PCSX2 wrote
while the last games ran. The [play mode](#the-play-mode) writes it to
`%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\emulator.log`. It copies in PCSX2's own log of each run, line by
line. Every line starts with its time and a level: INFO, WARNING or ERROR. Every line writes your user folders as
`%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`. This file also turns over at 1 MB, and the app keeps the three
older files. With **PCSX2** chosen, **Clear logs** empties that log and removes its three older files.

Each game's part opens with these lines, written before the game starts:

- how the play mode started PCSX2
- the PCSX2 build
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
  PCSX2 while the game ran

A line PCSX2 writes is an ERROR when it starts with error or tells of a crash. A line is a WARNING when it starts
with warning or tells of something that failed.

Sometimes a game and the play mode that logs it end together, so the log has no end for that game. The next start then
says so first, with what the event logs have from that earlier start on.

## The play mode

**Start game** and [Win Game Loader](loader.md) do not start PCSX2 itself. They start the app's own program with
`--play`, which starts PCSX2 with the game, full screen. An old shortcut in Steam does the same. The play mode shows no
window of the app.

- The play mode starts whichever PCSX2 build is in use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  PCSX2 then has ten seconds to close before the app ends it.
- The play mode gives PCSX2 the folder with its BIOS, memory cards, saves and settings.
- The play mode copies PCSX2's log into the emulator log under [View logs](#view-logs).
- When the game starts without a controller, a notice over the game says so for 8 seconds. It goes when a controller
  connects.
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New PCSX2 releases

PCSX2 publishes a nightly build for almost every change. Now and then, it publishes a stable release. PCSX2 keeps
its nightlies on GitHub. Each version of the app holds one nightly, the one **PCSX2 Install** puts in.

When the window opens, the app asks GitHub for PCSX2's newest build, a nightly or a stable release. That build may be
newer than the app's own. The tooltip of the **PCSX2** line and the log then say so. They give the address of what is
new. The app does not install it by itself, but the [version manager](#versions) can.

The app turns PCSX2's own update check off. You can still update PCSX2 in its own window. The PCSX2 line's tooltip
then says that PCSX2 updated itself. **PCSX2 Install** puts the app's own build back.

## How it works

### PCSX2's own folder

PCSX2 on Windows keeps its settings in `PCSX2` in your Documents folder. So the app starts PCSX2 with `-datapath`,
PCSX2's own option for that folder. Every build then shares
`%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\PCSX2`, with the BIOS, memory cards, saves and settings.

### Controllers

PCSX2 itself maps the keyboard to player 1, and no controller. The app maps player 1 to the first controller
connected, whatever its kind. It maps the buttons by their places. The bottom face button is Cross, the right one is
Circle, and so on. This works over USB and Bluetooth alike. With two controllers connected, the first is the one SDL
counts first. You set player 2 in PCSX2's own controller settings, and the app leaves it alone. A mapping you
make in PCSX2's own window stays. The app leaves player 1 alone once a controller is mapped to it.

### PCSX2's settings

The app sets PCSX2 up so that it goes straight into the game. While PCSX2 is installed and not running, the app keeps
these settings in PCSX2's own settings file, `inis\PCSX2.ini` in PCSX2's folder:

- PCSX2's setup wizard counts as done, so it does not open at the first start.
- PCSX2 does not look for updates itself. An update would replace the build the app installed.
- PCSX2 hides the mouse pointer over a full-screen game.
- PCSX2 uses a BIOS dump from its `bios` folder. When its settings name none that is there, the app picks the first.
- Player 1 uses the first controller. See [Controllers](#controllers).
- Select + Start together on that controller end the game and close PCSX2 without a question, as Steam's **Exit
  game** does. Other controllers call Select Share, Create or View, and Start Options or Menu.

The app sets Select + Start only while PCSX2's settings file has no line for PCSX2's shutdown hotkey. A key you bind
to it in PCSX2's own hotkey settings stays. Everything else in the file stays as it is. PCSX2's own window writes
into the same file. When PCSX2 has no settings file yet, the app starts from PCSX2's own defaults for Windows. These
are what PCSX2 writes at its first start, with its keyboard keys and hotkeys. PCSX2 reads controllers through SDL,
with its XInput and DirectInput sources off. **Esc** opens PCSX2's pause menu. **F6** changes the picture's shape.
While PCSX2 runs, the app writes nothing here, because PCSX2 writes its settings back when it closes.

### Recording

The play mode holds Alt+F7 to Alt+F11 with Windows' `RegisterHotKey`. That needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds PCSX2's window
by PCSX2's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and `libx264` encodes
it there. So a recording takes no memory of the graphics card.

The sound comes from Windows' own loopback of the default sound output. What ffmpeg says goes to `recording.log`
beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

### A game that is gone

A game may no longer be there. It was deleted, renamed or moved, or its drive is not in. An old shortcut in Steam then
does not start PCSX2. A window says which file is missing and what to do. The window closes by itself after a minute, so
Steam sees the game end.

## What goes where

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\app` |
| PCSX2, a folder for each build | `%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\emulator` |
| PCSX2's catalog (titles, patches) | `resources` in each build's folder |
| PCSX2's BIOS, memory cards, saves and settings | `%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\PCSX2` |
| Each game's screen | `gamesettings\<serial>_<CRC>.ini` in PCSX2's folder, PCSX2's own settings per game |
| The memory cards' backups | Beside each card, in PCSX2's memory card folder |
| Your games and your BIOS dump | `Games\PS2` and `Games\PS2\BIOS` in your user folder, and `Games\PS2` on a removable drive |
| The app's settings | `%APPDATA%\bc250-windows-suite\win-pcsx2.ini` |
| The app's log | `%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\win-pcsx2.log` |
| The emulator log | `%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\emulator.log` |
| PCSX2's own log of its last run | `logs\emulog.txt` in PCSX2's folder |
| What ffmpeg said in the last recording | `%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\recording.log` |
| Recordings and screenshots | Your **Videos** and **Pictures** folders |
| The old shortcuts in Steam | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The covers an earlier version kept | `%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\covers` |

Nothing goes in the registry. The app only reads these things there:

- Steam's folder
- for the emulator log, the board, its BIOS, the processor and the monitors

## Install and remove

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\pcsx2\run.ps1
```

A release of the app is a folder with its program and `install.ps1`. Run the installer as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app and the PCSX2 it installed
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings, covers and log
```

Removing the app also removes the PCSX2 it installed. PCSX2's own folder always stays, with the BIOS, your memory
cards, saves and settings. Your games stay too. Without `--purge`, the app's settings, the covers and all the logs stay.
`--purge` removes them too.

Without the app, Win Game Loader no longer starts your PS2 games. Old shortcuts in Steam no longer start them either. So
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

GPL-3.0-or-later. PCSX2 is a separate program under its own license (GPL-3.0), downloaded from its own release.
The memory card code is from [mymc++](https://github.com/Adubbz/mymcplusplus) (GPL-3.0-or-later) by Adubbz, based on
mymc+ by Florian Märkl and mymc by Ross Ridge.
