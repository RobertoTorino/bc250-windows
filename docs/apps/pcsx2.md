<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win PCSX2 Manager](../assets/pcsx2/win-pcsx2.webp){ .app-logo }

# Win PCSX2 Manager

Win PCSX2 Manager plays **PS2 games** on the **AMD BC-250** under Windows with [PCSX2](https://pcsx2.net), an
open-source PS2 emulator. The app does these things for you:

- It installs the PCSX2 nightly build it was made with, and sets it up.
- It takes your PS2 BIOS.
- It finds your games and adds them to Steam.

A game then starts from Steam like any other game. [Win Game Loader](loader.md) lists and starts them too, without Steam.
You do these things in the app:

- the [memory cards](#memory-cards)
- each game's [screen](#screen)

PCSX2's own window holds its settings. **PCSX2 settings** under the games opens it. [**Start game**](#start-game)
starts the chosen game directly, without Steam. [**Start in Steam**](#start-in-steam) starts it through Steam.

PCSX2 decides whether a game runs, and how well. Its [compatibility list](https://pcsx2.net/compat) shows what others
found.

## What you need

- **Your games**, dumped from your own discs. They can be ISO images, or compressed CHD, CSO, ZSO or GZ files. The
  app never downloads games.
- **The PS2's BIOS**, dumped from your own console. [PCSX2's BIOS page](https://pcsx2.net/docs/setup/bios) says how,
  with the biosdrain homebrew. The app cannot ship the BIOS. Put the dump, a `.bin` file, in `Games\PS2\BIOS` in
  your user folder. PCSX2 needs the BIOS to start any game.
- **Steam**, started at least once, to start the games from Steam.
- **Windows 11**. PCSX2 comes as a `.7z` archive, which Windows 11's own `tar` unpacks. The `tar` of Windows 10
  cannot, and **Install** then says so.
- **Microsoft's Visual C++ runtime**. The app says when its files are missing, with the address of Microsoft's
  installer.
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

- **Installed**, an arrow into a tray, shows the app's own state, such as **Not installed** or **No BIOS**
- **Controller**, a gamepad, shows **Controller connected**, or **No controller** when none is, checked again every few seconds
- **Steam**, Steam's logo, is green while Steam runs and is signed in, and orange when it is not
- **Info**, an *i*, shows the app's version and the links to PCSX2's release notes and to this wiki on a click

The window is black with silver text, whatever theme you choose in the portal.

A game started from Steam reads the controller that is connected when it starts. So switch your controller on
first. A game in Steam starts only while Steam is signed in. So start Steam and sign in before you start a game.

Under the header is a second row of four pills.
Each pill shows what it is for on top and what it does under it:

- **Games Uninstall**
- **Available in Steam**, which counts your games in Steam
- **BIOS Uninstall**
- **Play time**, the time spent in all your games together, as PCSX2 counts it. The tooltip shows each game's time.

Your games and your BIOS dump go into the app's own folder. See [Where your games go](#where-your-games-go). You
never choose or browse to a folder.

Below the pills are two columns. The first column has three lines: **PCSX2:**, **BIOS:** and **Game folder:**. Each
line says in short where that part stands, with more in its tooltip. The second column shows the **Installed
version:** of PCSX2. Under it, **Recording** and **Screenshot** name the keys of [Record a game](#record-a-game) and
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

The three state lines say this:

- **PCSX2** says **Not installed. Install it with the Install button.** or **Installed. Uninstall with the Uninstall
  button.**
    - The tooltip says which build is installed, or what Install takes. It also says when a newer build is out.
    - When another build is in use, the tooltip and the log say so. **PCSX2 Install** then puts the app's own build
      back in use.
    - **PCSX2 Install** downloads PCSX2 from its GitHub release, about 30 MB. It is the nightly this version of the
      app was made with. The app checks it against its checksum before it installs it.
    - The app then sets PCSX2 up. See [PCSX2's settings](#pcsx2s-settings).
    - **PCSX2 Uninstall** removes PCSX2 again. PCSX2's own folder stays, with the BIOS, your memory cards, saves and
      settings.
- **BIOS** shows the name of the BIOS dump PCSX2 uses, and nothing else. Without a dump, it says **Not installed.**
    - The **i** beside it says what PCSX2 needs the BIOS for, and where it goes.
    - Put your dump in `Games\PS2\BIOS` in your user folder. Put the files with the same name beside it, such as
      `.NVM` and `.MEC`. Only the `.bin` is needed.
    - The app copies the dump into PCSX2's `bios` folder by itself, when the window opens and on **Refresh**. PCSX2
      then uses it.
    - **BIOS Uninstall** takes a dump out of PCSX2's folder and out of `Games\PS2\BIOS` again, with those files.
      PCSX2 then uses another dump in the folder, when there is one.
    - PCSX2's folder is in the tooltip.
- **Game folder** shows where the app looks for games. These are `Games\PS2` in your user folder and a removable
  drive's `Games\PS2`.
    - The **i** beside them says what goes there.
    - The app also finds games in subfolders, up to five folders deep. So a folder per game is fine.

### Versions

The version box in the header is a pill. A click opens the list of the PCSX2 builds you installed. A check mark shows
the one in use. Pick another build to put it in use. The games in Steam start whichever build is in use. Every build
shares PCSX2's own folder, with the BIOS, memory cards, saves and settings.

**Manage versions…** under the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder.
    - A check mark shows the one in use.
    - The one this version of the app installs is marked **Tested**.
    - **Use** puts the chosen build in use.
    - **Delete** removes it. You cannot delete the one in use.
    - **Add** (**Custom build**) takes a PCSX2 archive of your own, a `.7z` as PCSX2's releases come. The app does
      not check it.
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

- `Games\PS2` in your user folder holds your disc images, also in folders in it. They then show on **Your
  games**.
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

A PS2 disc carries no title of its own. The app takes the title from PCSX2's own catalog of PS2 games, by the serial.
A game PCSX2 does not know gets its file's name, without a serial in it. So `SLUS_215.53.Lumines Plus.iso` is
**Lumines Plus**.

**PCSX2 settings**, under the games, opens PCSX2's own window. Use it for PCSX2's settings, the controllers and its
game list. PCSX2 writes its settings into its own settings file when it closes.

**Exit PCSX2**, the first button under the games, closes PCSX2 from the app. Use it when the line under the tabs asks
you to close PCSX2 first. The button is on only while PCSX2 runs. A click ends PCSX2 at once, with no question. A game
that is running ends without saving.

**Games Uninstall**, the pill above, deletes the chosen game from the disk.

1. A window first lists what would go, a row each with its size. These are the disc image, and its Steam shortcut
   when the game is in Steam.
2. Every row is checked. Uncheck what you want to keep.
3. Press **Delete marked**. **Cancel** deletes nothing.

The memory cards stay. The app will not delete some games, such as one at the top of a drive, or one in a folder that
holds another game. The line under the tabs then says so. Delete such a game by hand.

#### Screen

A PS2 game shows a 4:3 picture, with borders on a wide screen. **Screen setting** sets how a game fills the screen.
You set it per game:

- **Original**: the PS2's picture as it is.
- **Widescreen**: PCSX2's widescreen patch for the game, which draws a wider view without stretching. The app offers
  it only for a game PCSX2 has a patch for.
- **Fill screen**: the picture stretched to fill the screen. Round things look wider.

PCSX2 keeps the choice in the game's own settings. A compressed image has no choice here. The app does not look into
it, so it does not know the game's settings file.

#### Steam

Check the games you want in Steam and press **Update Steam**. The app adds them to Steam as non-Steam games. It takes
out the games you unchecked, and the games it no longer finds. Steam keeps these files in memory. So Steam closes for
the change and starts again.

A PS2 disc gives no pictures of its own. So the app draws the pictures on the tiles from its icon, with the game's
title, on a background in the icon's color. The icon is the logo on the banner.

The info symbol under the list says in short what the boxes, the two start tabs and **Screen setting** do.
**Steam** in its text is a link. It opens Steam's library, and Steam starts when it does not run.

In Steam, each game's name starts with its system, for example **[PS2] Lumines Plus**. So it stands apart in Steam's
menus from the same title on Steam or on another system. A game whose name in Steam differs from its title in the app
is renamed the next time you press **Update Steam**. Until then, **Update Steam** is on for it. Steam sees the renamed
game as a new one. Its play time stays. A controller layout or collection you set for it in Steam has to be set again.

The games are in the library under **Non-Steam**. Each one starts the game alone in PCSX2, full screen, with the mouse
pointer hidden. PCSX2 exits when the game does. **Select + Start** on the controller ends the game too. See
[PCSX2's settings](#pcsx2s-settings).

##### Covers

You can enter a SteamGridDB API key under **Steam artwork…**. One key serves the whole suite. With the key, the app
takes all four pictures from SteamGridDB instead of drawing them:

- the cover
- the wide picture
- the banner
- the logo

A picture SteamGridDB does not have stays drawn. The app looks up a game by its title as the list shows it.
[Covers from SteamGridDB](covers.md) has the key, how the app looks up a game and how to use a picture of your own.

#### A game in Steam more than once

The app checks whether a game has more than one shortcut in Steam. When one has, the line under the tabs names the
game and says how often it is there. The tooltip of its **In Steam** box says the same. **Update Steam** is then on
for it. It leaves one shortcut of each game, with the latest play time, and takes the others out. Its question says
how many double shortcuts go.

#### Start game

The tab beside Your games, **Start game**, is a button. Choose a game in the table and click it. The game starts
directly in PCSX2, without Steam. It starts full screen in the [play mode](#the-play-mode), as its shortcut in Steam
starts it. The game need not be in Steam.

The line under the tabs says **Starting…** until PCSX2 runs. When PCSX2 does not run within 30 seconds, the line says
so. The emulator log under **View logs** then says why. While PCSX2 already runs, the app starts no second game.

#### Start in Steam

The tab beside Start game, **Start in Steam**, is a button. Choose a game in the table and click it. The game starts
through Steam, as its shortcut in Steam starts it.

When Steam does not run, the app starts Steam first and waits until it is signed in. That takes a while. Then the
app starts the game. The line under the tabs says **Starting…** until PCSX2 runs. It says so when Steam did not
start the game. While PCSX2 already runs, the app starts no second game. The tab you were on stays open.

The app does not start a game that is not in Steam yet. The line under the tabs then says to check it and press
**Update Steam** first.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60
frames a second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The
keys work while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys. F8 to F11 without Alt stay PCSX2's own keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Lumines Plus 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the video is saved.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

Start the game from Steam or with **Start game**. A game that PCSX2 opened from its own window cannot be recorded.

#### Take a screenshot

**Alt+F11** saves a picture of the game that runs in your **Pictures** folder, named as a video is. It works with or
without a recording.

### Memory cards

The **Memory cards** tab shows the memory cards in PCSX2's memory card folder. That is `memcards` in PCSX2's own
folder, or the folder set in PCSX2. The tab also shows the saves on the card you choose:

- each save's title
- its folder on the card
- its size
- when it was saved

The card in each of PCSX2's slots is marked **(slot 1)** or **(slot 2)**. **Slot** puts the chosen card in a slot, or
takes it out of one. A game saves to the card in slot 1, and some games use slot 2 too. A card is in one slot at most.
So a card you put in a slot takes the place of the card there. Select a save to see its 3D icon as a still picture,
as the PS2's browser shows it.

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
  file name. Several saves go into a folder you choose. Each file is named after the save's folder, its title and a
  checksum.
- **Copy to…** copies the selected saves onto another card.
- **Delete…** deletes the selected saves.
- **New card…** makes a new, empty card.
    - A name ending in `.ps2` is PCSX2's own kind.
    - A `.mc2` card has no error-correcting code (ECC), as a MemCard PRO2 reads.
    - The PS2's own card is 8 MB. PCSX2 also takes 16, 32 and 64 MB, which not every game works with.
    - **Slot** then puts the new card in a slot.
- **Format…** empties the card. Every save on it goes.
- **Check** checks the card's file system, and every page against its ECC. It says what it found.

Before every change, the app copies the card beside it as `<card>.<date and time>.bak`, for example
`Mcd001.ps2.20261016-093000.bak`. It keeps the newest 10 per card. PCSX2 does not list these as cards. To go back to
one, close PCSX2. Then rename the card and give the backup the card's name.

The app makes a change on a copy of the card. The copy takes the card's place when the change is finished. So a
change that fails leaves the card as it was.

Nothing is written while PCSX2 runs. PCSX2 keeps the card in memory and would write its own copy over the change. The
tab says so. Import, copy, delete, format and the slot wait until PCSX2 is closed. Export and check only read the card.

The tab reads PS2 cards. PCSX2 can also keep a card as a folder. It can also play PS1 games with PS1 cards (`.mcd`,
`.mcr`). The tab lists those cards and says it cannot read them. A PS2 can copy a PS1 save onto a PS2 card. The tab
lists such a save with its title.

### View logs

This tab shows everything the app said and did, with the time. The log holds these things:

- PCSX2 installed or removed
- what the app wrote in PCSX2's settings
- the BIOS taken into PCSX2
- each change to a memory card
- every change to Steam
- every error

The next time the window looks, the app sums up PCSX2's own log of its last run in one line. That line says which
game, how long it was played, until when, and with which controller. PCSX2 writes its log over at every start. So
when you play two games before the window looks, the app sums up only the last run.

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\win-pcsx2.log`. The file turns over at 1 MB.
The app keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs
tab. It also removes the three older files. The log holds what the app did. It holds neither your SteamGridDB key
nor anything personal. Every line writes your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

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
- each controller, or a warning that none is connected
- whether Steam started the game, with what it passed on about controllers
- each monitor with its graphics card and its mode, such as 1920x1080 at 60 Hz
- the memory and page file left

It ends with these lines:

- the exit code, as an error for a crash
- how long the game ran
- the memory and page file left
- from Windows' event logs, a display driver that stopped and recovered, memory that ran low, or a crash of
  PCSX2 while the game ran

A line PCSX2 writes is an ERROR when it starts with error or tells of a crash. A line is a WARNING when it starts
with warning or tells of something that failed. A game can be ended together with the play mode that logs it. The
next start then says so first, with what the event logs have from that start on.

## The play mode

A game's shortcut in Steam does not start PCSX2 itself. It starts the app's own program with `--play`, which starts
PCSX2 with the game, full screen. **Start game** and [Win Game Loader](loader.md) do the same. The play mode shows no
window of the app.

- The shortcuts keep working when another PCSX2 build is put in use. The play mode starts whichever build is in use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  PCSX2 then has ten seconds to close before the app ends it.
- The play mode gives PCSX2 the folder with its BIOS, memory cards, saves and settings.
- The play mode copies PCSX2's log into the emulator log under [View logs](#view-logs).
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New PCSX2 releases

PCSX2 publishes a nightly build for almost every change. Now and then, it publishes a stable release. PCSX2 keeps
its nightlies on GitHub. Each version of the app holds one nightly, the one **PCSX2 Install** puts in.

When the window opens, the app asks GitHub for PCSX2's newest build, a nightly or a stable release. When that one is
newer, the PCSX2 line's tooltip and the log say so, with a link to what is new. The app does not install it by
itself, but the [version manager](#versions) can.

The app turns PCSX2's own update check off. PCSX2 may still be updated in its own window. The PCSX2 line's tooltip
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
counts first. Player 2 is set in PCSX2's own controller settings. The app leaves it as PCSX2 holds it. A mapping you
make in PCSX2's own window stays. The app leaves player 1 alone once a controller is mapped to it.

### PCSX2's settings

The app sets PCSX2 up so that a game started from Steam goes straight into the game. While PCSX2 is installed and
not running, the app keeps these settings in PCSX2's own settings file, `inis\PCSX2.ini` in PCSX2's folder:

- PCSX2's setup wizard is marked done, so it does not open at the first start.
- PCSX2 does not look for updates itself. An update would replace the build the app installed.
- The mouse pointer is hidden over a full-screen game.
- PCSX2 uses the BIOS chosen in the app.
- Player 1 is mapped to the first controller. See [Controllers](#controllers).
- Select + Start together on that controller end the game and close PCSX2 without a question, as Steam's **Exit
  game** does. Other controllers call Select Share, Create or View, and Start Options or Menu.

The app sets Select + Start only while PCSX2's settings file has no line for PCSX2's shutdown hotkey. A key you bind
to it in PCSX2's own hotkey settings stays. Everything else in the file stays as it is. PCSX2's own window writes
into the same file. When PCSX2 has no settings file yet, the app starts from PCSX2's own defaults for Windows. These
are what PCSX2 writes at its first start, with its keyboard keys and hotkeys. PCSX2 reads controllers through SDL,
with its XInput and DirectInput sources off. **Esc** opens PCSX2's pause menu. **F6** changes the picture's shape.
While PCSX2 runs, nothing is written, since PCSX2 writes its settings back when it closes.

### Recording

The play mode holds Alt+F8 to Alt+F11 with Windows' `RegisterHotKey`, which needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds PCSX2's window
by PCSX2's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and `libx264` encodes
it there. So a recording takes no memory of the graphics card. The sound comes from Windows' own loopback of the
default sound output. What ffmpeg says goes to `recording.log` beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

### A game renamed, moved or gone

A game you rename or move after it is in Steam keeps its mark. The app knows each game in Steam by its code. A game
without a code it knows by its file's size. So on **Refresh** the app finds the game again under its new name,
checked. The line under the tabs says so. **Update Steam** then takes the old shortcut out and puts the game in
under its new name.

A shortcut to a game that is no longer there does not start PCSX2. The game may be deleted, or on a drive that is
not in. A window then says which file is missing and what to do. It closes by itself, so Steam sees the game end.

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
| The Steam shortcuts | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The pictures found on SteamGridDB | `%LOCALAPPDATA%\bc250-windows-suite\win-pcsx2\covers` |
| The SteamGridDB key | `%APPDATA%\bc250-windows-suite\steamgriddb-key` |

Nothing goes in the registry. The app only reads Steam's folder and sign-in state there.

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
cards, saves and settings. Your games stay too. The games in Steam then no longer start. So take them out first.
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

GPL-3.0-or-later. PCSX2 is a separate program under its own license (GPL-3.0), downloaded from its own release.
The memory card code is from [mymc++](https://github.com/Adubbz/mymcplusplus) (GPL-3.0-or-later) by Adubbz, based on
mymc+ by Florian Märkl and mymc by Ross Ridge.
