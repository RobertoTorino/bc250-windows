<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win shadPS4 Manager](../assets/shadps4/win-shadps4.webp){ .app-logo }

# Win shadPS4 Manager

Win shadPS4 Manager plays **PS4 games** on the **AMD BC-250** under Windows. It uses
[shadPS4](https://github.com/shadps4-emu/shadPS4), an open-source PS4 emulator. The app does these things for you:

- It installs shadPS4's newest nightly build.
- It finds the games in your game folders.
- It adds them to Steam.

A game then starts from Steam like any other. The app also unpacks package files (`.pkg`) into a game folder, with
**Games Install** (Extract PKG).

shadPS4 decides whether a game runs, and how well. Its
[compatibility list](https://github.com/shadps4-emu/shadps4-game-compatibility/issues) shows what others found.

## What you need

- **Your games**, installed from your own PS4. Each game sits in a folder of its own, with its `eboot.bin` and its
  `sce_sys` folder. A game can also be a package file (`.pkg`), which **Extract PKG** unpacks into that layout. The
  app never downloads games.
- **System modules** for some games. These are libraries of the PS4's firmware (`.sprx` files), from your own
  console. Many games run without them. The app cannot ship them, but it shows which ones are there.
- **Steam**, started at least once.
- About 65 MB for shadPS4 itself. Its saves, settings and shader cache go in shadPS4's own folder. See
  [What goes where](#what-goes-where).
- **Microsoft's Visual C++ runtime**. The app says when its files are missing, with the address of Microsoft's
  installer.
- **ffmpeg**, to [record a game](#record-a-game) or [take a screenshot](#take-a-screenshot). Install it with
  `winget install --id Gyan.FFmpeg`. The app uses the `ffmpeg` it finds on the PATH.

## Using it

The header has four pills:

- **shadPS4 version**
- **shadPS4 Install**
- **shadPS4 Uninstall**
- **Refresh**, which reads everything again

At the right end of the title row are round symbols. Each one shows a state. A symbol is green when all is
well, and orange when not. Hold the pointer over a symbol to read its state in full.

- **Installed**, an arrow into a tray, shows the app's own state, such as **Not installed**
- **Controller**, a gamepad, shows **Controller connected**, or **No controller** when none is, checked again every few seconds
- **Steam**, Steam's logo, is green while Steam runs and is signed in, and orange when it is not
- **shadNet**, a globe, shows the state of shadPS4's online service, see [shadNet](#shadnet)
- **Info**, an *i*, shows the app's version and the links to shadPS4's release notes and to this wiki on a click

The window is black with silver text, whatever theme you choose in the portal.

A game started from Steam reads the controller that is connected when it starts. So switch yours on before you
start a game, or wake it. A game in Steam starts only while Steam is signed in. So start Steam and sign in before
you start a game.

Under the header is a second row of five
pills. Each pill shows what it is for on top, and what it does under it:

- **Games Install**
- **Games Uninstall**
- **Available in Steam**, how many of your games are in Steam
- **shadNet Account**
- **Play time**, the time spent in all your games together, as shadPS4 counts it. The tooltip shows each game's
  time.

Your games and the system modules go into the app's own folder. See [Where your games
go](#where-your-games-go). You never choose or browse to a folder for them.

Below the pills are two columns. The first column has four lines: **shadPS4:**, **Sys modules:**, **Game
folders:** and **shadNet:**. Each line says in short where that part stands, with more in its tooltip. The second
column shows the **Installed version:** of shadPS4. Under it, **Recording** and **Screenshot** name the keys of
[Record a game](#record-a-game) and [Take a screenshot](#take-a-screenshot). Long game folders never make the window
wider. They are cut at the column's edge, and the tooltip names every folder.

Then comes a row of six tabs:

- **Your games**
- **Start game**
- **Start in Steam**
- **Memory cards**
- **View logs**
- **Clear logs**

**Start game**, **Start in Steam** and **Clear logs** are buttons.

The four lines say this:

- **shadPS4** says **Not installed.** or **Installed.**, with the button to use under it. The version pill in the
  header shows the version installed. It shows **nightly** for a nightly build. **Install** asks GitHub for
  shadPS4's newest nightly and downloads it (about 32 MB). Before it unpacks shadPS4, it checks the download against
  the SHA-256 GitHub publishes for it. **Install** is on when shadPS4 is not
  installed, or when GitHub's newest nightly is not the build in use. When a newer nightly is out, the tooltip and
  the log say so. **Install** then puts it in. **Uninstall** takes shadPS4 out again. shadPS4's own folder stays, with
  your saves, settings and system modules.
- **Sys modules** says **Ok** in green when every module that shadPS4 cannot do without is in its module folder. It
  says **Missing sys modules** in orange when one is not. The tooltip shows how many there are, which are missing and
  the folder's path. Many games run without them. Put the modules (`.sprx` files) from your own PS4's firmware in
  `Games\PS4\Modules` in your user folder. The app copies them into shadPS4's module folder by itself, when the window opens and on
  **Refresh**. It copies only what is new or changed.
- The **Game folders** line shows where the app looks for games. These are `Games\PS4` in your user folder and a removable
  drive's `Games\PS4`, each game in a folder of its own. The tooltip shows the paths and how many games were found. The
  **i** beside them says what goes there. The app makes them shadPS4's own game folders too, so shadPS4's window
  lists the games. A game may sit up to five folders deep. A package file (`.pkg`) in one of them waits under **Your
  games** to be unpacked. See [Packages](#packages). For a package anywhere else, **Install** opens [Extract
  PKG](#extract-pkg).
- **shadNet** shows the name of the account shadPS4 signs in with. It says **Off** while no account is set up, and
  **—** while shadPS4 has not run yet. The tooltip shows the server. **Account** sets it up, see [shadNet](#shadnet).

### Versions

The version box in the header is a pill. A click opens the list of the shadPS4 builds installed. A check mark marks
the one in use. Pick another to put it in use. The games in Steam start whichever build is in use. Every build shares
shadPS4's own folder, with its saves, settings and system modules. **Manage versions…** under the list opens the
version manager:

- **Installed** lists every build in the app's folder. The one in use has a check mark. The nightly this version of
  the app was made with is marked **Tested**. GitHub deletes it once the next nightly is out. **Use** puts the chosen
  build in use. **Delete** removes it, but not the one in use. **Add** (**Custom build**) takes a `shadPS4.exe` of your
  own, which is not checked.
- **Download**: **Refresh** asks GitHub which builds there are. These are its stable releases and the pre-release, a
  nightly named after its date and commit. **Download** fetches the chosen one and checks it against the SHA-256
  GitHub publishes for it. It then puts the build beside the others. **Use** then puts it in use.

To go back to an earlier build, pick it in the version pill's list. **shadPS4 Install** puts the newest nightly in. It takes no download when that
build is still in the app's folder.

Each build has a folder of its own. A small file named `current` beside the folders names the build in use.

### Where your games go

The app has folders of its own, which it makes when it opens. You never choose or browse to a folder for them.

- `Games\PS4` in your user folder. Put your games there, each in a folder of its own with its `eboot.bin`. They
  then show on **Your games**. On a USB drive or an SD card, make a folder `Games\PS4`. The app looks there too
  while the drive is in. It takes every drive that Windows names removable. The app makes these shadPS4's own game
  folders as well, in its `config.json`. So shadPS4's window lists the games too.
- `Games\PS4\Modules` in your user folder. Put the system modules from your own PS4 there, and the app copies them
  into shadPS4.

### Your games

The table lists every game found. It shows the game's title and **ID** (CUSA…) from the game's own files. It also
shows its version and its **Folder**, the folder's name. The tooltip shows the path. Updates and mods are not listed
as games. See [Game updates and mods](#game-updates-and-mods).

**Screen setting** sets how a game fills the screen:

- **Full screen** takes the screen over, in the screen's own mode.
- **Borderless** fills the screen with a window. It switches faster.
- **Window** shows the game in a window of its own.

A PS4 game draws its picture for a wide screen itself, so there is no 4:3 choice. The app writes the choice into the
game's own settings in shadPS4, `custom_configs/<ID>.json`. Every other setting in that file stays as it is. shadPS4
reads it when the game starts, from Steam and from **Start game** alike. A game without its own settings shows what
shadPS4's settings give it. That is **Borderless**, unless shadPS4's full-screen mode is **Fullscreen**. The app
changes it only while shadPS4 does not run.

**Games Uninstall**, the pill above, deletes the chosen game from the disk. A window first lists what would go, a
row each with its size:

- the game's folder
- its update, patch and mods beside it
- its Steam shortcut, when it is in Steam

Every row is checked. Uncheck what you want to keep, then press **Delete marked**. **Cancel** deletes nothing. The
saves, the play time and the package stay. The app will not delete a game at the top of a drive, or a game in a
folder that holds another game. The line under the tabs then says so. Delete such a game by hand.

#### Game updates and mods

Put a game's update in a folder of its own beside the game. Name it like the game's folder with `-UPDATE` added.
`-patch` works too. shadPS4 finds the update there and uses it when it starts the game. The update's files take the
place of the game's, and the game's own folder stays as it is. Mods go the same way, in a folder ending in `-mods`.

```
shadps4_games/
├── CUSA11624/            the game: eboot.bin, sce_sys, ...
├── CUSA11624-UPDATE/     its update: its own eboot.bin, sce_sys and the files it changes
└── CUSA11624-mods/       mods for it
```

Nothing more is needed, and the table lists the game once. An update found beside its game, with the same ID
(CUSA…), is left out of the table, whatever its folder is called. A game copied from a PS4 that had its update
installed already has the update in it. It does not need a `-UPDATE` folder, and the table lists it with the update's
version.

#### Steam

Check the games you want in Steam and press **Update Steam**. The app adds them to Steam as non-Steam games. Their
pictures are the game's own icon and background. Its icon (`sce_sys/icon0.png`) is the logo on the banner. The app
also takes out the games you unchecked and the games it no longer finds. Steam keeps these files in memory. So Steam
closes for the change and starts again in the background. A game added before the app set the logo gets it the next
time you press **Update Steam**. Until then, **Update Steam** is on for it. The info symbol under the list says in
short what the boxes, **Screen setting**, **Start game** and **Start in Steam** do. **Steam** in its text opens Steam's
library.
In Steam, each game's name starts with its system, for example **[PS4] Lumines**. So it stands apart from the same
title on Steam, or on another system, in Steam's menus. A game added under its title alone is renamed the next time
you press **Update Steam**. Until then, **Update Steam** is on for it. Steam sees the renamed game as a new one. Its
play time stays, but you have to set a controller layout or collection for it in Steam again.

The games are in the library under **Non-Steam**. They start shadPS4 in the [play mode](#the-play-mode), as the
game's **Screen setting** says. [Quit a game](#quit-a-game) says how to close one.

##### Covers

A PS4 game has no cover in the shape Steam's library uses. So the app draws one, with the game's icon and its title
on a dark background. You can enter a SteamGridDB API key under **Steam artwork…**. One key serves the whole suite.
With it, the app takes a cover from SteamGridDB for each game instead. The background and the logo on the game's
page stay the game's own.
[Covers from SteamGridDB](covers.md) has the key, how the app looks up a game and how to use a picture of your own.

**Steam** in the line under the table is a link. It opens Steam's library, and Steam starts when it does not run.
**shadPS4 settings** beside it opens shadPS4's own window (Big Picture) for its settings:

- the picture, such as VSync, FSR and HDR
- the sound, the language and the trophy messages
- the controller's buttons
- a game's own settings
- shadPS4's game list

**Exit shadPS4**, the first button under the games, closes shadPS4 from the app. Use it when the line under the tabs
asks you to close shadPS4 first. The button is on only while shadPS4 runs. A click ends shadPS4 at once, with no
question. A game that is running ends without saving.

#### A game in Steam more than once

The app checks whether a game has more than one shortcut in Steam. When one has, the line under the tabs names the
game and says how often it is there. The tooltip of its **In Steam** box says the same. **Update Steam** is then on
for it. It leaves one shortcut of each game, with the latest play time, and takes the others out. Its question says
how many double shortcuts go.

#### Start game

**Start game**, the tab beside Your games, is a button. Choose a game in the table and click it. The game starts
directly in shadPS4, without Steam. It starts in the [play mode](#the-play-mode), as its shortcut in Steam starts
it. The game need not be in Steam. The line under the tabs says **Starting…** until shadPS4 runs. It also says so
when shadPS4 did not start within 30 seconds. shadPS4's log under **View logs** then says why. While shadPS4 runs
already, no second game is started.

#### Start in Steam

**Start in Steam**, the tab beside Start game, is a button. Choose a game in the table and click it. The game starts
through Steam, as its shortcut in Steam starts it. When Steam does not run, the app starts Steam first and waits until
it is signed in. That takes a while, and then the game starts. The line under the tabs says **Starting…** until shadPS4 runs.
It also says so when Steam did not start the game. While shadPS4 runs already, no second game is started. The tab you
were on stays open. A game that is not in Steam yet is not started. The line under the tabs then says to check it and
press **Update Steam** first.

#### Quit a game

Hold **View**, **LB** and **RB** together for two seconds to close a game. On a DualShock 4 or DualSense these are
Share, L1 and R1. A notice over the game says so. See [The play mode](#the-play-mode).

shadPS4 also has a quit window of its own, which asks whether to quit. **Cross** or **Enter** quits. **Circle** or
**Esc** goes back to the game. Open the quit window with one of these:

- **Share + Options**, pressed together, on a DualShock 4 or DualSense. On other controllers it is Back + Start, and
  on an XBOX controller View + Menu.
- **Ctrl+Shift+End** on the keyboard. The keypad's End works too, which is the 1 key with Num Lock off. That helps on
  a keyboard without an End key of its own.

The app adds these to shadPS4's `input_config/global.ini` when it starts, and says so in the log. The rest of the
file stays as it is.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60 frames a
second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The keys work
while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys. F8 to F11 without Alt stay the game's own keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Bloodborne 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the video is saved.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

#### Take a screenshot

**Alt+F11** saves a picture of the game that runs in your **Pictures** folder, named as a video is. It works with or
without a recording.

### Packages

A package (`.pkg`) is how the PS4 gets a game bought digitally, or its update. Put it in one of the game folders,
`Games\PS4` in your user folder or a drive's `Games\PS4`. It may sit up to five folders deep. Then press **Refresh**. The package is a
row of its own under the games:

- **PKG** for a game to unpack before it plays
- **PKG update** for an update of a game you have

Hover over the row to see where it goes.

- **Unpack all** unpacks every package that waits, one after the other. The games come first, then the updates.
  **Unpack** unpacks only the chosen one. The line under the tabs says which one of how many, and counts its files. A
  large game takes minutes.
- **A game** goes into a folder named by its ID, `CUSA00001`, beside its package.
- **An update** goes beside its game, wherever that is. Its folder is named like the game's with `-UPDATE`. shadPS4
  lays it over the game when it starts, and the game's folder stays as it was. An update newer than the one there
  replaces it. The new one is unpacked first. The old one goes only when every file of the new one was written. An
  update whose game is still a package waits for it. **Unpack** on it says so, and **Unpack all** unpacks both. An
  update without its game is unpacked as a game of its own. Add-on content is not listed. Use Extract PKG for it.
- When the packages are unpacked, a window lists them, each with its size. A package takes as much room as its game,
  and you do not need it to play. Uncheck what you want to keep, then press **Delete marked**. **Cancel** keeps them
  all. A package that was unpacked whole is no longer listed, kept or not. A package with files that could not be
  written stays listed. Its folder then has `extraction_errors.txt`, which names those files.
- **Games Uninstall** on a package row deletes the package itself, after the same window. Some packages cannot be
  unpacked, such as a download cut short, which says **PKG file size is different**. Such a package stays a row until
  you delete or replace it.

The same extractor works in the [Extract PKG](#extract-pkg) window. That window can also do these things:

- preview a package
- salvage a damaged one
- compare two extractions
- rename a package to its content ID

### Memory cards

A PS4 game keeps each save as a folder, not on a card file. This tab lists the saves in shadPS4's own folder, in
`home\1000\savedata`, and those of every other user. For each save, it shows:

- the game
- the save's title
- its folder
- its size
- when it was last written

Select a save to see its picture and what the game says is in it.

- **Export…** writes the selected saves to one `.zip`, to keep or to share. In it, each save is a folder under its
  game's code.
- **Import…** puts the saves from such a `.zip` in the first user's save folder. The app asks before it replaces a
  save that is there already.
- **Delete…** deletes the selected saves after it asks. A deleted save is gone. Export it first to keep a copy.

Nothing is imported or deleted while shadPS4 runs. Close shadPS4 first.

### View logs

The tab shows everything the app said and did, with the time:

- shadPS4 installed or removed
- what the app set up in shadPS4
- the system modules copied
- the game folders added and taken out
- the settings changed
- shadNet saved
- every change to Steam
- every error

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\win-shadps4.log`. The file turns over at 1 MB, and the app
keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs tab. It
also removes the three older files. The log holds what the app did. It never holds your SteamGridDB key, your
shadNet password or anything else personal. Every line writes your user folders as `%USERPROFILE%`, `%APPDATA%`
and `%LOCALAPPDATA%`.

Two buttons sit above the log. **Win shadPS4 Manager** shows the app's own log. **shadPS4** shows what shadPS4
wrote while the last games ran. The [play mode](#the-play-mode) writes it to
`%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\emulator.log`. It copies in shadPS4's own log of each run,
`log\shad_log.txt` in shadPS4's own folder, line by line. Every line starts with its time and a level: INFO,
WARNING or ERROR. Every line writes your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`. This
file also turns over at 1 MB, and the app keeps the three older files. With **shadPS4** chosen, **Clear logs**
empties that log and removes its three older files.

Each game's part opens with these lines, written before the game starts:

- how the play mode started shadPS4
- the shadPS4 build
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
  shadPS4 while the game ran

A line shadPS4 writes is an ERROR when it starts with error or tells of a crash. shadPS4's own `<Error>` and
`<Critical>` count as errors too. A line is a WARNING when it starts with warning or tells of something that failed.
shadPS4's `<Warning>` counts as a warning. A game can be ended together with the play mode that logs it. The next
start then says so first, with what the event logs have from that start on.

shadPS4 can keep a log for each game, a setting in its own window. It then writes `<the game's ID>.log` beside
`shad_log.txt`. The play mode copies in the log that the run writes, whichever it is.

### shadNet

shadNet is shadPS4's online service. It offers online trophies, friends and online play, in the games shadPS4
supports online. shadPS4 signs in by itself when a game starts, once it knows your account. **shadNet Account** opens
a window for it:

- **Server**: the shadNet server. It is `srv.shadps4.net:31313`, shadPS4's own, unless you use another one.
- **shadPS4 user**: which of shadPS4's users signs in. Games play as player 1, the first user.
- **shadNet name** and **Password**: your account. The name has 3 to 16 letters, digits, `-` or `_`. It is
  case-sensitive when you sign in.
- **Email**: needed to create an account.
- **Registration key**: only for a server that asks for one to create an account. The server's owner gives it to
  you.

**Create account** makes a new account on the server, with that name, password and email. **Try sign-in** signs in
once and out again, to check the name and password. **Save** keeps it all in shadPS4's own files. Check **Sign in to
shadNet when a game starts** to use the account, or uncheck it to stop. Close shadPS4 before you save, because it
writes its own settings back when it ends.

In the title row, **shadNet** has a globe that shows its state. Its tooltip says the state in full:

- **shadNet Online** has a green globe. While a game runs, shadPS4 is signed in. Without a game, it means the server
  answers, so shadPS4 can sign in when a game starts. The app asks the server without signing in.
- **shadNet Offline** has an orange globe. The server does not answer, or shadPS4's sign-in was refused or dropped. The
  tooltip says why.
- **shadNet Off** has an orange globe. No account is set up, or **Sign in to shadNet when a game starts** is off.

While shadPS4 runs, the app reads shadPS4's log every few seconds to see whether it signed in.

shadPS4 keeps the password as plain text in its `users.json`. shadNet sends it over the network unencrypted. Use a
password you use nowhere else.

## Extract PKG

Extract PKG is a window that unpacks package files into the folder layout shadPS4 loads. A package file (`.pkg`)
holds a game, a patch or add-on content. **Games Install** opens the window, and so does a `.pkg` dropped on the main
window. The layout is a `TITLE_ID` folder, for example `CUSA41215`, with `sce_sys/` and the game's files. When you
extract a game into one of the game folders, it shows up in the list when the window closes. It is then ready for
Steam. Extract PKG needs no shadPS4 installed.

It can only open a package that shadPS4 can use, which is a fake-signed (re-encrypted) PKG. Retail packages that
still carry their original encryption cannot be opened. The window then says **Failed to find PFSC header**. A game
unpacks to roughly its package size, so the output folder needs that much room.

Drop a `.pkg` on the window, or **Browse** to it. The icon and the SFO preview fill in at once, before anything is
extracted.

You can open several packages at once. Choose more than one in **Browse**, drop them together, or open them together
with the app from Explorer. The window loads the first one as above. The rest wait their turn, listed under the PKG line.
The games come first, then their updates and add-on content. **Extract PKG** then unpacks the loaded package and
every waiting one after it, into the same output folder. The log runs on from one package to the next. When you choose
not to replace an update with a package, that package is skipped. **Preview Only**, the rename and the comparisons
work on the loaded package alone, and leave the others waiting.

- **SFO Preview:** shows five keys from `param.sfo`:
    - CATEGORY, which is `gd` for a game, `gp` for a patch and `ac` for add-on content
    - CONTENT_ID
    - TITLE
    - TITLE_ID
    - VERSION

    When the package has no readable `param.sfo`, CONTENT_ID and TITLE_ID come from the package header.
    Right-click the preview to copy a line, only its value, or everything.
- **icon preview (click):** shows the package's `icon0.png`, or the app's logo when there is none. Click it to see
  the package's `pic0.png` (or `pic1.png`) full screen. A click, Esc or the B button closes it. Right-click the icon,
  or the full screen picture, for **save as wallpaper**. It saves the picture as a PNG, named after the content ID,
  to your Pictures folder or wherever you choose. The icon's menu also has **show full screen**.
- **Rename to CONTENT_ID:** renames the package file to its content ID, `UP9000-CUSA00038_00-ASTRONAUT0000002.pkg`.
  A game or patch gets its APP_VER added without the dot (`...-0100.pkg`). Add-on content (CATEGORY `ac`) keeps the
  content ID alone. The window says so when the file already has that name, or when another file has it.
- **Output:** the folder the `TITLE_ID` folder goes into. It is the one you used last, or else the first of
  shadPS4's game folders. The line below it says whether it is a game folder. A game extracted elsewhere does not
  show up in the list. The window refuses to extract into a `TITLE_ID` folder that already has something in it, and
  lists what it found. Each extraction or preview needs a fresh folder, so nothing is mixed with an earlier run.
- **Updates:** an update (CATEGORY `gp`) for a game in the output folder goes into a folder beside the game. That
  folder is `TITLE_ID-UPDATE`, for example `CUSA41215-UPDATE`. shadPS4 lays it over the game when the game starts.
  So the game's own folder stays as it is, and deleting the `-UPDATE` folder takes the update out. When the folder
  holds an update already, the window asks whether to replace it. The new one is extracted beside it first. It takes
  the old one's place only when every file was written, else the old one stays. An update package extracted without
  its game in the output folder goes into `TITLE_ID`, as a game does. A package with the game and its update in one
  also says `gp`.
- **Extract PKG:** writes `sce_sys/` first, then every file of the package. The progress bar counts the files.
  `sce_sys/` holds the package's metadata files:
    - `param.sfo`
    - icons, pictures and trophies
    - the decrypted `license.dat`, `nptitle.dat` and `npbind.dat`

    When it is done, the output folder opens in Explorer. The log at the bottom shows each step and each
    file. The same lines go to the log file, see [What goes where](#what-goes-where).
- **Preview Only:** writes only `sce_sys/` and `filelist.txt`. That file lists every file the package holds, with
  its inode and the path it would get. Use it to see what is inside, or to check a package, without the full
  extraction.
- **Salvage Mode (skip bad metadata):** a package with damaged metadata normally stops the extraction at the first
  bad entry. So you see that something is wrong. With Salvage Mode on, the window skips bad entries and extracts the
  rest. The log then ends with a recovery summary. The folder gets `salvage_report.txt`, with the skipped entries,
  and `extraction_errors.txt`, with every error. Files that failed are missing or incomplete. shadPS4 may still run
  the game when it does not need them.
- **Compare Extractions** opens a menu with two tools:
    - **Compare two extraction folders…** compares, for example, this window's output with another tool's. It shows
      which files only one of them has, and which differ in size. When you answer **Yes** to the hash question, it
      also shows which differ in content (SHA-256, slower). The summary goes to the log. A JSON report
      (`compare_report_<date>.json`) goes into the first folder. When both folders have a `filelist.txt`, the tool
      compares those too.
    - **Delta between two compare reports…** takes a before and an after report. They can be from before and after
      a change in the extractor, for example. It tells per count what went up or down, and which files were fixed or
      are new. The text goes to the log, and to `<after report>_delta.txt` next to the after report.

While an extraction runs, the buttons are grayed out. The window then stays open until the extraction has finished.
The window may find, when it opens, that an earlier one did not end cleanly. That happens when the app stopped while
the window was open. The window then says so, with the last file it was extracting. The empty-folder check refuses a
partial `TITLE_ID` folder from then, so delete it.

```
<game folder>/CUSA00038/
├── sce_sys/            param.sfo, icon0.png, pic0.png, pic1.png, trophy/, license.dat, ...
├── eboot.bin           the game's files, in the package's own folder tree
├── ...
└── filelist.txt        every entry of the package: index, inode, type, name and path
```

Patches and add-on content extract the same way into their own folders. For an update, rename its folder after the
game's, with `-UPDATE` added. See [Game updates and mods](#game-updates-and-mods).

A small add-on package may carry only metadata, such as an unlock key. It has no files besides `sce_sys/`. The window
then says "no extractable outer PFS entries detected" and extracts what there is. Some such packages name no files at
all. Their one data block is then written as `inode_1.bin`.

When a package does not extract, the window says why:

- **"is not a valid PKG file":** the file does not start with the PKG magic, a mark every package starts with. It is
  not a package, or it is cut short at the start.
- **"Failed to find PFSC header":** the package's file system could not be decrypted. The package keeps its retail
  encryption, or it is damaged. Only fake-signed packages can be extracted.
- **"Guardrail: target output folder is not empty":** choose or make an empty folder. The `TITLE_ID` folder under it
  must not exist yet, or must be empty. An update is the exception, see **Updates** above.
- **"PKG file size is different":** the file is shorter than its header says. It is an incomplete download or copy.
- **Preflight failed for file N:** the package's metadata for that file is inconsistent. Turn on Salvage Mode to get
  the other files.

A package is a table of metadata entries, followed by an encrypted PFS file system image. The window takes these
steps:

1. It reads the table.
2. It derives the keys the way the console does for fake-signed packages. It uses the "derived key 3" RSA block in
   `entry_keys` and the image key in `image_key`. From them comes the EKPFS key. With the seed in the image
   header, that gives the AES-XTS data and tweak keys.
3. It decrypts the PFS and finds the compressed PFSC container in it.
4. It reads the container's inodes and directory entries.
5. It inflates each file, block by block.

The window is a port of the C++ tool [pkgxtractor](https://github.com/RobertoTorino/pkgxtractor)
(`src/core/file_format/pkg.cpp`, `crypto.cpp`, `psf.cpp`). Those files come from shadPS4 themselves. So the two
give the same files, and the same messages when a package is bad.

## From a terminal

The app itself takes packages. `Win-shadPS4-Manager.exe file.pkg` opens the package in Extract PKG. Opening a
package with the app from Explorer does the same. `Win-shadPS4-Manager.exe a.pkg b.pkg` opens the first and queues
the rest. When the app is open already, the packages go to the open window. The program is in
`%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\app`.

From a checkout of the repository, the extractor also runs without a window. Run it in PowerShell from
`apps\shadps4`, with the checkout's Python and `core` on `PYTHONPATH`:

```powershell
$env:PYTHONPATH = "..\..\core"
..\..\.venv-windows\Scripts\python.exe -m shadps4_manager.pkgxtractor.cli <file.pkg> [output folder] [--salvage] [--preview-only] [--no-subfolder]
```

It prints the package's content ID, title and SFO keys. It extracts into `<output>/<TITLE_ID>/`, and writes
`filelist.txt`. The output folder is the package's folder, unless you give another one. `--no-subfolder` extracts
straight into the output folder. `--preview-only` stops after `sce_sys/` and the list. `--salvage` skips bad entries.
The exit code says how it went:

- 0 when every file was written
- 2 when some failed
- 1 when the package could not be opened

The two comparison tools run the same way:

```powershell
..\..\.venv-windows\Scripts\python.exe -m shadps4_manager.pkgxtractor.compare <folder A> <folder B> [--hash] [--json-out report.json]
..\..\.venv-windows\Scripts\python.exe -m shadps4_manager.pkgxtractor.compare_delta <before.json> <after.json> [--out delta.txt]
```

## The play mode

A game's shortcut in Steam does not start shadPS4 itself. It starts the app's own program with `--play`, which
starts shadPS4 with the game, full screen. **Start game** does the same. The play mode shows no window of the app.

- The shortcuts keep working when another shadPS4 build is put in use. The play mode starts whichever build is in
  use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  shadPS4 asks before it quits, and the play mode answers that question with Enter. shadPS4 then has ten seconds to
  close before the app ends it.
- The play mode starts shadPS4 in the folder that holds its own folder. See
  [shadPS4's own folder](#shadps4s-own-folder).
- The play mode copies shadPS4's log into the emulator log under [View logs](#view-logs).
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New shadPS4 releases

shadPS4 keeps only one nightly build on GitHub. It deletes it when the next one comes. So the app cannot pin a
nightly. **Install** puts in the newest nightly there is. When the window opens, the app asks GitHub for shadPS4's
newest nightly. When it is not the build in use, the shadPS4 line's tooltip and the log say so, with a link to what
is new. The app does not install it by itself. **Install** puts it in. The [version manager](#versions) also has
shadPS4's stable releases.

## How it works

### shadPS4's own folder

shadPS4 keeps its settings, saves and system modules in a folder named `user`, in the folder it starts in. Without
one, the Windows build uses `%APPDATA%\shadPS4`. So the app makes
`%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\shadPS4\user` and starts every build in the folder above it. Every build then
shares that folder.

A shadPS4 you installed yourself keeps its own folder. The app does not read it. To use its saves, export them
there and import them under [Memory cards](#memory-cards), or copy the folder's content over.

### Recording

The play mode holds Alt+F8 to Alt+F11 with Windows' `RegisterHotKey`, which needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds shadPS4's
window by shadPS4's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and
`libx264` encodes it there. So a recording takes no memory of the graphics card. The sound comes from Windows' own
loopback of the default sound output. What ffmpeg says goes to `recording.log` beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

### A game renamed, moved or gone

A game renamed or moved after it was put in Steam keeps its mark. The app knows each game in Steam by its code. A
game without a code it knows by its file's size. So on **Refresh**, the app finds the game again under its new name,
checked, and says so under the tabs. **Update Steam** then takes the old shortcut out and puts the game in under its
new name.

A game may be no longer there, because it was deleted or is on a drive that is not in. Its shortcut then does not
start shadPS4. A window says which file is missing and what to do. The window closes by itself, so Steam sees the
game end.

## What goes where

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\app` |
| shadPS4, a folder for each build | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\emulator` |
| shadPS4's saves, settings, system modules | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\shadPS4\user` (shadPS4's own folder) |
| shadPS4's settings | `config.json` in shadPS4's own folder |
| A game's own settings, with its Screen setting | `custom_configs\<ID>.json` in shadPS4's own folder |
| shadPS4's play time per game | `play_time.txt` in shadPS4's own folder |
| shadPS4's log of the last game | `log\shad_log.txt` in shadPS4's own folder |
| Your shadNet account | `users.json` in shadPS4's own folder, the server in its `config.json` |
| The quit hotkeys | `input_config\global.ini` in shadPS4's own folder |
| Your games and the system modules you put there | `Games\PS4` and `Games\PS4\Modules` in your user folder, and `Games\PS4` on a removable drive |
| The app's log | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\win-shadps4.log` |
| The emulator log | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\emulator.log` |
| What ffmpeg said in the last recording | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\recording.log` |
| Recordings and screenshots | Your **Videos** and **Pictures** folders |
| Extract PKG's log, and its crash marker and progress while it is open | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\pkgxtractor.log`, `.state`, `.progress` |
| The app's settings, with Extract PKG's last used folders | `%APPDATA%\bc250-windows-suite\win-shadps4.ini` |
| The Steam shortcuts | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The covers found on SteamGridDB | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\covers` |
| The SteamGridDB key | `%APPDATA%\bc250-windows-suite\steamgriddb-key` |

Nothing goes in the registry. The app only reads Steam's folder and sign-in state there.

## Install and remove

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\shadps4\run.ps1
```

A release of the app is a folder with its program and `install.ps1`. Run the installer as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app and the shadPS4 it installed
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings, covers and log
```

Removing the app also removes the shadPS4 it installed. shadPS4's own folder always stays, with your settings, saves
and system modules. Your games stay too. The games in Steam then no longer start. So take them out first. Uncheck
them and press **Update Steam**.

## Disclaimer

The BC250 Windows Suite is an independent community project, not affiliated with or endorsed by AMD, ASRock, Sony,
Microsoft, NVIDIA, Valve, or the makers of the emulators and the other programs the apps work with. BC-250 is AMD's
product name. FSR and FidelityFX are AMD's too. PlayStation, PS4, PS5, PS3, PS2, PSP, PS Vita, PSN, DualSense and Remote
Play are Sony's; XBOX, XBOX 360, XBOX Cloud Gaming, Game Pass, DirectX and Windows are Microsoft's; NVIDIA and DLSS are
NVIDIA's; Steam, Steam Deck and Big Picture are Valve's; the names of the emulators (shadPS4, KytyPS5, RPCS3,
PPSSPP, PCSX2, Vita3K, Xenia) and of HelixSR, OptiScaler, DirectMesh, Nagi and amdgpu-wddm belong to their owners.
The suite uses them only to say what its apps work with. All other product and company names belong to their owners.

## License

GPL-3.0-or-later. shadPS4 is a separate program under its own license (GPL-2.0), downloaded from its own release.
Extract PKG's PKG/PFS/PSF code is a port of shadPS4's (GPL-2.0-or-later).
