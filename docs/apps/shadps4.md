<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win shadPS4 Manager](../assets/shadps4/win-shadps4.webp){ .app-logo }

# Win shadPS4 Manager

Win shadPS4 Manager plays **PS4 games** on the **AMD BC-250** under Windows. It uses
[shadPS4](https://github.com/shadps4-emu/shadPS4), an open-source PS4 emulator. The app does these things for you:

- It installs shadPS4's newest nightly build.
- It finds the games in your game folders.
- It unpacks package files (`.pkg`) into a game folder. See [Packages](#packages).

You start a game in [Win Game Loader](loader.md), beside your other games, or in the app itself. The app no longer puts
games in Steam. See [Old shortcuts in Steam](#old-shortcuts-in-steam).

shadPS4 decides whether a game runs, and how well. Its
[compatibility list](https://github.com/shadps4-emu/shadps4-game-compatibility/issues) shows what others found.

## What you need

- **Your games**, installed from your own PS4. Each game sits in a folder of its own, with its `eboot.bin` and its
  `sce_sys` folder. A game can also be a package file (`.pkg`). The app unpacks it into that layout. It never
  downloads games.
- **System modules** for some games. These are libraries of the PS4's firmware (`.sprx` files), from your own
  console. Many games run without them. The app cannot ship them, but it shows which ones are there.
- About 65 MB for shadPS4 itself. Its saves, settings and shader cache go in shadPS4's own folder. See
  [What goes where](#what-goes-where).
- **Microsoft's Visual C++ runtime**. The app tells you when its files are missing. It then gives the address of
  Microsoft's installer.
- **ffmpeg**, to [record a game](#record-a-game) or [take a screenshot](#take-a-screenshot). Install it with
  `winget install --id Gyan.FFmpeg`. The app uses the `ffmpeg` it finds on the PATH.

## Using it

The window fills the screen. It works with a controller, a keyboard and a mouse:

| Controller | Keyboard | What it does |
|---|---|---|
| D-pad or left stick | Arrow keys | Moves to another button or row |
| **A** | **Enter** | Chooses |
| **LB** and **RB** | | Go to the page before or after |
| **≡** | | Opens the menu, with **Full screen** and the wiki |
| **B** | **Esc** | Closes the window |

The window has five pages:

- [Games](#your-games) starts your games.
- [Packages](#packages) unpacks package files.
- [Saves](#saves) exports, imports and deletes your saves.
- [shadPS4](#the-shadps4-page) installs the emulator and sets it up. The window opens on this page until you install
  shadPS4.
- [Logs](#logs) shows what the app and shadPS4 did.

Every page has these three symbols:

- **Refresh**, two arrows, reads everything again and looks for games.
- **Folder** opens a menu with your game folders, the folder for the system modules, shadPS4's own folder and the logs.
- **Info**, an *i*, shows the app's version, the keys to record a game and what the screen modes do. It has links to
  shadPS4's release notes and to this wiki.

The line at the bottom says what the page is for. It also says what the app does or did. While a job runs, such as a
download, the line shows it on every page.

A game reads the controller that is connected when the game starts. So switch your controller on, or wake it, before
you start a game. On the Games page, the line at the bottom says when no controller is connected.

When the window opens without a controller, a Windows notification says so too. It asks you to switch the controller
on or wake it. A click on it brings the window to the front.

The app looks at the controller and shadPS4 every few seconds, and only while its window is in front. When you start a
game from the app, the window goes out of the way. The app then only checks whether shadPS4 still runs. The window comes
back when you close the game.

### The shadPS4 page

Four boxes show how things are. An orange frame marks what needs your attention:

- **shadPS4** shows the build in use. A nightly build shows its date.
- **Newest nightly** shows the date of the newest nightly on GitHub. Its frame is orange when you use an older one.
- **System modules** counts the modules you have, out of those that shadPS4 needs. Many games run without them. See
  [Where your games go](#where-your-games-go) for where to put them.
- **shadNet** shows the state of shadPS4's online service. See [shadNet](#shadnet).

The buttons under them:

- **Install** downloads shadPS4's newest nightly from GitHub, about 32 MB. The app checks it against the SHA-256 GitHub
  publishes, and then unpacks it. You can press **Install** when shadPS4 is not installed, or when a newer nightly is
  out.
- **Versions** puts another build in use. See [Versions](#versions).
- **Settings** opens shadPS4's own window (Big Picture). It has these settings:
    - the picture, such as VSync, FSR and HDR
    - the sound
    - the language
    - the trophy messages
    - the controller's buttons
    - a game's own settings
- **Uninstall** asks first, and then removes every build of shadPS4. shadPS4's own folder stays, with your saves,
  settings and system modules. While shadPS4 runs, the app asks you to close it first.
- **Account** sets up your [shadNet](#shadnet) account.
- **Clean up Steam** takes the shortcuts that this app made out of Steam. The button shows only while Steam has some.
  See [Old shortcuts in Steam](#old-shortcuts-in-steam).

The text under the buttons says what there is to do, such as which system modules are missing.

### Versions

**Versions** on the shadPS4 page opens the list of the shadPS4 builds you installed. A check mark shows the one in use.
Pick another build to put it in use. A game always starts in the build in use. Every build shares shadPS4's own folder,
with its saves, settings and system modules.

**Manage versions…** under the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder. The one in use has a check mark. The nightly this
  version of the app was made with is marked **Tested**. GitHub deletes it once the next nightly is out. **Use** puts
  the chosen build in use. **Delete** removes it, but never the one in use. **Add** (**Custom build**) takes a
  `shadPS4.exe` of your own. The app does not check it.
- **Download** lists shadPS4's stable releases and its pre-release. The pre-release is a nightly, named after its
  date and commit. **Refresh** asks GitHub which builds there are. **Download** fetches the chosen build and checks it
  against the SHA-256 that GitHub publishes for it. The build then sits beside the others. **Use** puts it in use.

To go back to an earlier build, pick it in the list. **Install** puts the newest nightly in use. It downloads
nothing when that build is still in the app's folder.

Each build has a folder of its own. A small file named `current` beside the folders names the build in use.

### Where your games go

The app has folders of its own, which it makes when it opens. You never choose or browse to a folder for them.

- `Games\PS4` in your user folder. Put your games there, each in a folder of its own with its `eboot.bin`. They
  then show on the **Games** page.
- `Games\PS4` on a USB drive or an SD card. Make that folder yourself. The app looks there too while the drive is in.
  It takes every drive that Windows names removable.
- `Games\PS4\Modules` in your user folder. Put the system modules from your own PS4 there. The app copies them into
  shadPS4's module folder when the window opens and on **Refresh**. It copies only what is new or changed.

A game may sit up to five folders deep in a game folder. The app also makes these game folders shadPS4's own, in its
`config.json`. So shadPS4's window lists the games too.

### Your games

The **Games** page lists every game the app found, with:

- its title, its **ID** (CUSA…) and its version, from the game's own files
- **Play time**, as shadPS4 counts it. The line at the bottom adds up all your games.
- **Screen**, how the game fills the screen

Hold the pointer over a game to see its folder and when you last played it. The list leaves out updates and mods.
See [Game updates and mods](#game-updates-and-mods).

Press **A** or **Enter** on a game in the list to start it, or double-click it. The buttons above the list work on the
chosen game:

- **Start** starts it. See [Start game](#start-game).
- The second button shows how the game fills the screen, such as **Borderless**. Press it to choose another way.
- **Exit shadPS4** closes shadPS4 from the app. You can press it only while shadPS4 runs. It ends shadPS4 at once, with
  no question. A game that is running ends without saving.
- **Delete** takes the game off the disk.

#### How a game fills the screen

- **Full screen** takes the screen over, in the screen's own mode.
- **Borderless** fills the screen with a window. It switches faster.
- **Window** shows the game in a window of its own.

A PS4 game draws its picture for a wide screen itself, so there is no 4:3 choice. The app writes the choice into the
game's own settings in shadPS4, `custom_configs/<ID>.json`. Every other setting in that file stays as it is. shadPS4
reads the file when the game starts, from Win Game Loader and from the app alike. The app changes it only while shadPS4
does not run.

A game without its own settings shows what shadPS4's settings give it. That is **Borderless**, unless shadPS4's
full-screen mode is **Fullscreen**.

#### Delete a game

**Delete** first opens a window that lists what it will delete. Each part has a row, and a folder's row shows its size:

- the game's folder
- its update, patch and mods beside it
- its old shortcut in Steam, when there is one

Every row starts checked. Uncheck what you want to keep, then press **Delete marked**. **Cancel** deletes nothing. The
saves, the play time and the package stay.

The app will not delete these games:

- a game at the top of a drive
- a game that sits loose in `Games\PS4`, without a folder of its own
- a game in a folder that holds another game

The line at the bottom then says so. Delete such a game by hand.

#### Game updates and mods

Put a game's update in a folder of its own beside the game. Name it like the game's folder, with `-UPDATE` added.
`-patch` works too. shadPS4 finds the update there and uses it when it starts the game. The update's files take the
place of the game's, and the game's own folder stays as it is. Mods go the same way, in a folder ending in `-mods`.

```
shadps4_games/
├── CUSA11624/            the game: eboot.bin, sce_sys, ...
├── CUSA11624-UPDATE/     its update: its own eboot.bin, sce_sys and the files it changes
└── CUSA11624-mods/       mods for it
```

That is all. The table lists the game once. It leaves out an update with the same ID (CUSA…) as a game the app found,
whatever the update's folder is called.

A game copied from a PS4 that had its update installed already has the update in it. It does not need a `-UPDATE`
folder, and the table lists it with the update's version.

#### Old shortcuts in Steam

Earlier versions of the app put games in Steam. [Win Game Loader](loader.md) starts your games now, so the app adds nothing
to Steam anymore. The shortcuts it made before keep working until you take them out.

While Steam has such shortcuts, the shadPS4 page says how many, and **Clean up Steam** shows. It asks first. Then it
takes out every shortcut this app made, with its pictures. Your games stay, and so do all other shortcuts in Steam.

Steam keeps these files in memory. So a running Steam closes for the change and then starts again.

#### Start game

**Start** starts the chosen game in shadPS4, in the [play mode](#the-play-mode). When shadPS4 does not run within 30
seconds, the window comes back and says so. shadPS4's log on the [Logs](#logs) page then says why.

While shadPS4 runs, the app does not start a second game.

#### Quit a game

Hold **View**, **LB** and **RB** together for two seconds to close a game. On a DualShock 4 or DualSense these are
Share, L1 and R1. A notice over the game says so. See [The play mode](#the-play-mode).

shadPS4 also has a quit window of its own, which asks whether to quit. **Cross** or **Enter** quits. **Circle** or
**Esc** goes back to the game. Open the quit window with one of these:

- **Share + Options**, pressed together, on a DualShock 4 or DualSense. On other controllers it is Back + Start, and
  on an XBOX controller View + Menu.
- **Ctrl+Shift+End** on the keyboard. The keypad's End works too, which is the 1 key with Num Lock off. That helps on
  a keyboard without an End key of its own.

The app adds these to shadPS4's `input_config/global.ini` when it opens, and says so in the log. The rest of the
file stays as it is.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60 frames a
second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The keys work
while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys. F7 to F11 without Alt stay the game's own keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Bloodborne 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the app saves the video.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

#### Take a screenshot

**Alt+F11** saves a picture of the game in your **Pictures** folder. It gets the same kind of name as a video. The key
works with or without a recording.

**Alt+F7** saves ten pictures in a row, three a second. Their names end in 01 to 10. A notice tells you when the
app has saved the last one.

### Packages

A package (`.pkg`) is how the PS4 gets a game bought digitally, or its update. Put it in one of the game folders,
`Games\PS4` in your user folder or a drive's `Games\PS4`. It may sit up to five folders deep. Then press **Refresh**. The
**Packages** page lists every package there, with:

- **Holds**, a game or an update with its version
- **Size**
- **State**, which says **Waits**, **Unpacking** or **Unpacked**

Hold the pointer over a package to see where it is. For a package that waits, you also see where it goes.

- **Unpack all** unpacks every package that waits, one after the other. The games come first, then the updates.
  **Unpack** unpacks only the chosen one. The line at the bottom says which package the app unpacks, and counts its
  files. A large game takes minutes.
- **Cancel** takes the place of **Unpack** while the app unpacks. It stops after the file the app is writing. The app
  then removes what it unpacked of that package. The package itself stays, and the packages after it wait.
- **A game** goes into a folder named by its ID, `CUSA00001`, beside its package.
- **An update** goes beside its game, wherever that is. Its folder is named like the game's with `-UPDATE`. shadPS4
  lays it over the game when it starts, and the game's folder stays as it was. When the
  update there has another version, the new one replaces it. The app unpacks the new one first. The old one goes only
  when the app wrote every file of the new one.
- **An update whose game is still a package** waits for that game. **Unpack** on it says so, and **Unpack all** unpacks
  both. The app unpacks an update without its game as a game of its own.
- **Add-on content** is not in the list. Use Extract PKG for it.
- When the app has unpacked the packages, a window lists them, each with its size. A package takes as much room as its
  game, and you do not need it to play. Uncheck what you want to keep, then press **Delete marked**. **Cancel** keeps
  them all. A package you keep shows as **Unpacked**.
- When the app could not write some files of a package, that window leaves the package out. The line at the bottom says
  so. The folder the package went into has `extraction_errors.txt`, which names those files. The package still waits, so
  you can unpack it again. When every file comes out, the new folder replaces the one that misses files. Otherwise the
  old folder stays.
- **Delete** deletes the chosen package itself, after the same window. The game stays. The app cannot unpack some
  packages, such as a download that was cut short. For that one, the line at the bottom says **PKG file size is
  different**. Such a package waits until you delete or replace it.

**Another package** opens the [Extract PKG](#extract-pkg) window, for a package in any folder. That window can also do
these things:

- preview a package
- salvage a damaged package
- compare two extractions
- rename a package to its content ID

### Saves

A PS4 game keeps each save as a folder, not on a card file. The **Saves** page lists the saves in shadPS4's own folder,
in `home\1000\savedata`, and those of every other user. For each save, it shows:

- the game
- the save's title
- its size
- when the game last wrote it

Hold the pointer over a save to see its folder. Beside the list are the chosen save's picture and what the game says
about it.

- **Export** writes the chosen saves to one `.zip`, to keep or to share. In that file, each save is a
  folder under its game's code.
- **Import** puts the saves from such a `.zip` in the first user's save folder. The app asks before it replaces a
  save that is already there.
- **Delete** asks first, and then deletes the chosen saves. You cannot get a deleted save back. Export it first to keep
  a copy.

The app imports and deletes nothing while shadPS4 runs. Close shadPS4 first.

### Logs

The **Logs** page has two logs. **This app** shows everything the app said and did, with the time. The log holds, among
other things:

- shadPS4 installed or removed
- what the app set up in shadPS4
- the system modules copied
- each game the play mode starts
- the game folders added and taken out
- the settings changed
- shadNet saved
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

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\win-shadps4.log`. The file turns over at 1 MB.
The app keeps the three older files. **Clear** empties the log on the page and removes its three older files. The log
holds what the app did. It never holds your shadNet password or anything else personal. Every line writes your user
folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

**shadPS4** shows what shadPS4 wrote while the last games ran. The [play mode](#the-play-mode) writes it to
`%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\emulator.log`. It copies in shadPS4's own log of each run,
`log\shad_log.txt` in shadPS4's own folder, line by line. Every line starts with its time and a level: INFO,
WARNING or ERROR. Every line writes your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`. This
file also turns over at 1 MB, and the app keeps the three older files.

Each game's part opens with these lines, written before the game starts:

- how the play mode started shadPS4
- the shadPS4 build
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
- what Windows' event logs say about the time the game ran:
    - a display driver that stopped and recovered
    - memory that ran low
    - a crash of shadPS4

A line shadPS4 writes is an ERROR when it starts with error or tells of a crash. shadPS4's own `<Error>` and
`<Critical>` count as errors too. A line is a WARNING when it starts with warning or tells of something that failed.
shadPS4's `<Warning>` counts as a warning. Sometimes a game and the play mode that logs it end
together, without an end line. The next start then says so first. It adds what the event logs have from the earlier
start on.

shadPS4 can keep a log for each game. That is a setting in its own window. It then writes `<the game's ID>.log` beside
`shad_log.txt`. The play mode copies in the log that the run writes, whichever it is.

### shadNet

shadNet is shadPS4's online service. It offers online trophies, friends and online play, in the games shadPS4
supports online. shadPS4 signs in by itself when a game starts, once it knows your account. **Account** on the shadPS4
page opens a window with these fields:

- **Server** is the address of the shadNet server. It is `srv.shadps4.net:31313`, shadPS4's own, unless you use another
  one.
- **shadPS4 user** is the one of shadPS4's users that signs in. Games play as player 1, the first user.
- **shadNet name** and **Password** are your account. The name has 3 to 16 letters, digits, `-` or `_`. It is
  case-sensitive when you sign in.
- **Email** is needed to create an account.
- **Registration key** is only for a server that asks for one to create an account. The server's owner gives it to
  you.

**Create account** makes a new account on the server, with that name, password and email. **Try sign-in** signs in
once and out again, to check the name and password. **Save** writes these settings to shadPS4's own files. Check **Sign
in to shadNet when a game starts** to use the account, or uncheck it to stop. Close shadPS4 before you save. It writes
its own settings back when it ends.

The **shadNet** box on the shadPS4 page shows the state. The text under the buttons says it in full:

- **Off**: you have not set up an account, or **Sign in to shadNet when a game starts** is off.
- **Online**: the server answers, so shadPS4 can sign in when a game starts. The app asks the server without signing in.
- **Asking**: the app asks the server now.
- **Waits**: shadPS4 runs and has not signed in yet.
- **Signed in**: shadPS4 runs and has signed in.
- **Offline**: the server does not answer, or it refused or dropped shadPS4's sign-in. The box has an orange frame.

While shadPS4 runs, the app reads shadPS4's log to see whether it signed in.

shadPS4 keeps the password as plain text in its `users.json`. shadNet sends it over the network unencrypted. Use a
password you use nowhere else.

## Extract PKG

Extract PKG is a window that unpacks package files into the folder layout shadPS4 loads. A package file (`.pkg`)
holds a game, a patch or add-on content. **Another package** on the [Packages](#packages) page opens the window. A
`.pkg` you drop on the main window opens it too. The layout is a `TITLE_ID` folder, for example `CUSA41215`,
with `sce_sys/` and the game's files. Extract a game into one of the game folders to see it in the list when the window
closes. The game is then ready to start. Extract PKG works without shadPS4 installed.

It can only open a package that shadPS4 can use, which is a fake-signed (re-encrypted) PKG. It cannot open a retail
package that still has its original encryption. The window then says **Failed to find PFSC header**. A game unpacks to
roughly its package size, so the output folder needs that much room.

Drop a `.pkg` on the window, or **Browse** to it. The icon and the SFO preview fill in at once, before you
extract anything.

You can open more than one package at once. Choose them in **Browse**, drop them together, or open them together with the
app from Explorer. The window loads the first one as above. The rest wait their turn, in a list under the PKG line. The
games come first, then their updates and add-on content. **Extract PKG** then unpacks the loaded package and
every waiting one after it, into the same output folder. The log runs on from one package to the next. When you choose
not to replace an update with a package, the window skips that package. **Preview Only**, the rename and the comparisons
work on the loaded package alone, and leave the others waiting.

- **SFO Preview** shows five keys from `param.sfo`:
    - CATEGORY, which is `gd` for a game, `gp` for a patch and `ac` for add-on content
    - CONTENT_ID
    - TITLE
    - TITLE_ID
    - VERSION

    When the package has no readable `param.sfo`, CONTENT_ID and TITLE_ID come from the package header.
    Right-click the preview to copy a line, only its value, or everything.
- **icon preview (click)** shows the package's `icon0.png`, or the app's logo when there is none. Click it to see
  the package's `pic0.png` (or `pic1.png`) full screen. A click, Esc or the B button closes it. Right-click the icon,
  or the full screen picture, for **save as wallpaper**. You choose where it goes, and whether it is
  a PNG or a JPEG. The window suggests a PNG in your Pictures folder, named after the content ID. The icon's menu also
  has **show full screen**.
- **Rename to CONTENT_ID** renames the package file to its content ID, `UP9000-CUSA00038_00-ASTRONAUT0000002.pkg`.
  A game or patch gets its APP_VER added without the dot (`...-0100.pkg`). Add-on content (CATEGORY `ac`) keeps the
  content ID alone. The window says so when the file already has that name, or when another file has it.
- **Output** is the folder the `TITLE_ID` folder goes into. The window starts with the one you used last, or else with
  the first of the game folders. The line below it says whether it is a game folder. A game you extract elsewhere does
  not show up in the list. The window refuses to extract into a `TITLE_ID` folder that already has something in it. It
  then names one thing that is in there. Each extraction or preview needs a fresh folder, so an earlier run never mixes
  with it.
- **Updates** have a place of their own. An update (CATEGORY `gp`) for a game in the output folder goes into a folder
  beside the game. That folder is `TITLE_ID-UPDATE`, for example `CUSA41215-UPDATE`. shadPS4 lays it over the game when
  the game starts.
  So the game's own folder stays as it is, and deleting the `-UPDATE` folder takes the update out. When the folder
  holds an update already, the window asks whether to replace it. The window extracts the new one beside it
  first. The new one takes the old one's place only when the window wrote every file. Otherwise, the old one stays. An
  update without its game in the output folder goes into `TITLE_ID`, as a game does. A package with the game and its
  update in one also says `gp`.
- **Extract PKG** writes `sce_sys/` first, then every file of the package. The progress bar counts the files.
  `sce_sys/` holds the package's metadata files:
    - `param.sfo`
    - icons, pictures and trophies
    - the decrypted `license.dat`, `nptitle.dat` and `npbind.dat`

    When every file came out, the folder of the package opens in Explorer. The log at the bottom shows each step and
    each file. The same lines go to the log file. See [What goes where](#what-goes-where).
- **Preview Only** writes just `sce_sys/` and `filelist.txt`. That file lists every file the package holds, with
  its inode and the path it would get. Use it to see what is inside, or to check a package, without the full
  extraction.
- **Salvage Mode (skip bad metadata)** is for a damaged package. Normally the extraction stops at the first entry with
  bad metadata. So you see that something is wrong. With Salvage Mode on, the window skips bad entries and extracts the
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

While an extraction runs, the buttons that start something are grayed out. You cannot close the window until it has
finished.

Sometimes the app stops while this window is open. The window says so the next time it opens. When it was extracting, it
also shows the number of the last file. An extraction that stopped halfway leaves a partial `TITLE_ID` folder. Delete
that folder, because the window only extracts into an empty one.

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
all. The window then writes their one data block as `inode_1.bin`.

When a package does not extract, the window says why:

- **"is not a valid PKG file":** the file does not start with the PKG magic, a mark every package starts with. It is
  not a package, or it is cut short at the start.
- **"Failed to find PFSC header":** the window could not decrypt the package's file system. The package has its retail
  encryption, or it is damaged. The window can only extract fake-signed packages.
- **"Guardrail: target output folder is not empty":** choose or make an empty folder. The `TITLE_ID` folder under it
  must not exist yet, or must be empty. An update is the exception. See **Updates** above.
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
- 1 when it could not open or read the package, or stopped at a bad entry without `--salvage`

The two comparison tools run the same way:

```powershell
..\..\.venv-windows\Scripts\python.exe -m shadps4_manager.pkgxtractor.compare <folder A> <folder B> [--hash] [--json-out report.json]
..\..\.venv-windows\Scripts\python.exe -m shadps4_manager.pkgxtractor.compare_delta <before.json> <after.json> [--out delta.txt]
```

## The play mode

**Start** and Win Game Loader do not start shadPS4 itself. They start the app's own program with `--play`, which
starts shadPS4 with the game, full screen. An old shortcut in Steam does the same. The play mode shows no window of the
app.

- The play mode starts whichever shadPS4 build is in use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  shadPS4 asks before it quits, and the play mode answers that question with Enter. When shadPS4 still runs ten seconds
  later, the play mode ends it.
- The play mode starts shadPS4 in the folder that holds its own folder. See
  [shadPS4's own folder](#shadps4s-own-folder).
- The play mode copies shadPS4's log into the emulator log on the [Logs](#logs) page.
- When the game starts without a controller, a notice over the game says so for 8 seconds. It goes when a controller
  connects.
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New shadPS4 releases

shadPS4 keeps only one nightly build on GitHub. It deletes that build when the next one comes. So the app cannot hold on
to one nightly.

When the window opens, the app asks GitHub for shadPS4's newest nightly. When you use another build, the shadPS4 page and
the log say so. The app does not install the nightly by itself. **Install** does. The [version manager](#versions) also
has shadPS4's stable releases.

## How it works

### shadPS4's own folder

shadPS4 keeps its settings, saves and system modules in a folder named `user`, in the folder it starts in. Without
one, the Windows build uses `%APPDATA%\shadPS4`. So the app makes
`%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\shadPS4\user` and starts every build in the folder above it. Every build then
shares that folder.

A shadPS4 you installed yourself keeps its own folder. The app does not read it. To use its saves, export them
there and import them on the [Saves](#saves) page, or copy the folder's content over.

### Recording

The play mode holds Alt+F7 to Alt+F11 with Windows' `RegisterHotKey`. That needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds shadPS4's
window by shadPS4's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and
`libx264` encodes it there. So a recording takes no memory of the graphics card. The sound comes from Windows' own
loopback of the default sound output. What ffmpeg says goes to `recording.log` beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

### A game that is gone

A game may no longer be there. It was deleted, renamed or moved, or its drive is not in. An old shortcut in Steam then
does not start shadPS4. A window says which file is missing and what to do. The window closes by itself after a minute,
so Steam sees the game end.

## What goes where

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\app` |
| shadPS4, a folder for each build | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\emulator` |
| shadPS4's saves, settings, system modules | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\shadPS4\user` (shadPS4's own folder) |
| shadPS4's settings | `config.json` in shadPS4's own folder |
| A game's own settings, with how it fills the screen | `custom_configs\<ID>.json` in shadPS4's own folder |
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
| The old shortcuts in Steam | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The covers an earlier version kept | `%LOCALAPPDATA%\bc250-windows-suite\win-shadps4\covers` |

Nothing goes in the registry. The app only reads these things there:

- Steam's folder
- for the emulator log, the board, its BIOS, the processor and the monitors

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
and system modules. Your games stay too. Without `--purge`, the app's settings, the covers and all the logs stay.
`--purge` removes them too.

Without the app, Win Game Loader no longer starts your PS4 games. Old shortcuts in Steam no longer start them either. So
press **Clean up Steam** first when it is there.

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

GPL-3.0-or-later. shadPS4 is a separate program under its own license (GPL-2.0), downloaded from its own release.
Extract PKG's PKG/PFS/PSF code is a port of shadPS4's (GPL-2.0-or-later).
