<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Vita3K Manager](../assets/vita3k/win-vita3k.webp){ .app-logo }

# Win Vita3K Manager

Win Vita3K Manager plays **PS Vita games** on the **AMD BC-250** under Windows with [Vita3K](https://vita3k.org), an
open-source PS Vita emulator. The app does these things for you:

- It installs a pinned build of Vita3K, the one chosen for this version of the app.
- It installs the PS Vita's firmware and your games through Vita3K.
- It finds the games Vita3K has installed.

[**Start game**](#start-game) starts the game you choose. [Win Game Loader](loader.md) lists and starts your games
too. The app puts no games in Steam. See [Old shortcuts in Steam](#old-shortcuts-in-steam).

Whether a game runs, and how well, is up to Vita3K. Its [compatibility list](https://vita3k.org/compatibility.html)
shows what others found.

## What you need

- **Your games**, dumped from your own PS Vita. A game comes as a `.vpk` or `.zip`, as a `.pkg` with its zRIF
  license key, or as a dumped game folder. The app never downloads games.
- **The PS Vita's firmware**, its system software. Vita3K needs the firmware and its font package to start most games.
  The app cannot ship them. Each is a file named `PSP2UPDAT.PUP`:
    - the firmware, which you download [here](https://www.playstation.com/en-us/support/hardware/psvita/system-software/)
      (official page)
    - the font package, which you download
      [here](http://dus01.psp2.update.playstation.net/update/psp2/image/2019_0924/sd_8b5f60b56c3da8365b973dba570c53a5/PSP2UPDAT.PUP?dest=us)
      (Sony's file)
    - optionally the preinstalled apps, which you download
      [here](http://dus01.psp2.update.playstation.net/update/psp2/image/2022_0209/pre_efd1ef6c1cc2fe92e72e9e783e421237/PSP2UPDAT.PUP?dest=us)
      (Sony's file)

    Then put the files in `Games\Vita\Firmware` in your user folder. The app gives them to Vita3K by itself, as
    [Using it](#using-it) explains.
- About 95 MB for each Vita3K build.
- **Windows 11**. Vita3K comes as a `.7z` archive, which Windows 11's own `tar` unpacks. The `tar` of Windows 10
  cannot, and **Install** then says so.
- **Microsoft's Visual C++ runtime**. The app tells you when its files are missing. It then gives the address of
  Microsoft's installer.
- **ffmpeg**, to [record a game](#record-a-game) or [take a screenshot](#take-a-screenshot). Install it with
  `winget install --id Gyan.FFmpeg`. The app uses the `ffmpeg` it finds on the PATH.

## Using it

The header has four pills:

- **Vita3K version**, which opens the list of builds
- **Vita3K Install**
- **Vita3K Uninstall**
- **Refresh**, which reads everything again

At the right end of the title row are round symbols. Each one shows a state. A symbol is green when all is
well, and orange when not. Hold the pointer over a symbol to read its state in full.

- **Vita3K**, an arrow into a tray, shows **Ready**, **No games**, **No firmware** or **Not installed**.
- **Controller**, a gamepad, shows **Controller connected** or **No controller**. The app looks again every few
  seconds.
- **Info**, an *i*, opens on a click. It shows the app's version, with links to Vita3K's release notes and to this
  wiki.

When the window opens without a controller, a Windows notification says so too. It asks you to switch the controller
on or wake it. A click on it brings the window to the front.

The window is black with silver text, whatever theme you choose in the portal.

A game reads the controller that is connected when the game starts. So switch your controller on first.

Under the header is a second row of pills. Each pill shows what it is for on top and what it does under it:

- **Games Install**
- **Games Uninstall**
- **Play time**, the time you spent in all your games together. Vita3K counts it. The tooltip shows each game's time.
- **Steam Clean up**, which shows only while Steam has [old shortcuts](#old-shortcuts-in-steam) of this app

Below the pills are two columns. The first column has three short lines:

- **Vita3K:**
- **Firmware:**
- **Game folder:**

Their tooltips say more.

The second column shows the **Installed version:** of Vita3K. Under it, **Recording** and **Screenshot** name the keys
of [Record a game](#record-a-game) and [Take a screenshot](#take-a-screenshot).

Then comes a row of five tabs:

- **Your games**
- **Start game**
- **Memory cards**
- **View logs**
- **Clear logs**

**Start game** and **Clear logs** are buttons.

The three state lines say this:

- **Vita3K** says **Not installed. Install it with the Install button.** or **Installed. Uninstall with the
  Uninstall button.**
    - The version box in the header shows the build in use.
    - The tooltip says which build you have, or which build **Install** downloads. It also says when a newer build is
      out.
    - When a build other than the app's own is in use, the tooltip and the log say so. **Vita3K Install** then puts
      the app's own build back in use.
- **Firmware** says **Installed.** once Vita3K has the system software and the font package. It says **Partly
  installed.** with one of the two, and **Not installed.** with neither.
    - The tooltip names each part. The parts are the system software, the font package and the preinstalled apps
      (optional).
    - The **i** beside the line says where the files go. It links to where you download each file.
- **Game folder** shows the app's own folder, `Games\Vita` in your user folder, and a removable drive's
  `Games\Vita`.
    - The **i** beside the folders says what goes there.
    - The tooltip says how many games Vita3K has installed.

Put the `PSP2UPDAT.PUP` files you downloaded in `Games\Vita\Firmware` in your user folder. Sony names all three files
the same. So you can put each one in a folder of its own there.

Once Vita3K is installed, the app gives the files to Vita3K by itself. It does so when the window opens and on
**Refresh**. Vita3K installs them without opening its window. It gets the largest file first, then the others, one
after the other. The line under the tabs then says which part each file was.

The app gives Vita3K each file once, also a file that Vita3K could not use. When you replace a file, the app gives it
again. The files stay in the folder.

The pills do this:

- **Vita3K Install** downloads Vita3K from GitHub, about 24 MB. The app checks the file against the checksum it
  holds for that build. Then it installs Vita3K.
- **Vita3K Uninstall** removes every installed build of Vita3K. The app's Vita3K folder stays, with the firmware,
  your games, saves and settings. While Vita3K runs, the app asks you to close it first.
- **Games Install** installs one of your games. Its window opens in the game folder. It offers two ways:
    - **From a file**. The app hands a `.vpk` or `.zip` to Vita3K. Vita3K installs the game and then starts it in its
      own window. For a `.pkg`, the app asks you for the game's zRIF license key. Vita3K then installs it without a
      window.
    - **From a dumped folder**. Vita3K installs the folder's game and then starts it in its own window.

    The list shows the game once Vita3K has installed it.

Vita3K gets 15 minutes to install a file without its window. When Vita3K stops with an error, the line under the
tabs shows the last line of Vita3K's log.

### Versions

The version box in the header is a pill. A click opens the list of the Vita3K builds you installed. A check mark
shows the one in use. Pick another build to put it in use. A game always starts in the build in use. Every
build shares the app's Vita3K folder, with the firmware, games, saves and settings.

**Manage versions…** under the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder.
    - A check mark shows the one in use.
    - The list marks the build that this version of the app installs as **Tested**.
    - **Use** puts the chosen build in use.
    - **Delete** removes it, but never the one in use.
    - **Add** (**Custom build**) takes a Vita3K archive of your own. It is a `.7z`, like Vita3K's own Windows builds.
      The app does not check it.
- **Download** gets another build from GitHub.
    - **Refresh** asks GitHub which builds there are.
    - **Download** fetches the chosen build and checks it against the SHA-256 that GitHub publishes for it. The build
      then sits beside the others.
    - **Use** then puts it in use.

To go back to the app's own build, pick it in the version pill's list. You can also press **Vita3K Install**. When
that build is still there, Install puts it back in use without a download.

Each build has a folder of its own, with Vita3K's program and the Qt files it needs. A small file named `current`
beside the folders names the build in use.

### Your games

The table lists every game Vita3K has installed. For each game it shows these things:

- the title and the ID, such as PCSB… or PCSE…, from the game's own files
- its version
- its folder in Vita3K's storage (`ux0\app`)
- its **Screen setting**

**Games Uninstall**, the pill above, deletes the chosen game from the disk.

1. A window first lists what it will delete. Each part has a row, and a folder's row shows its size. These are the
   parts:
    - the game in Vita3K's storage
    - its update and its extra content, when they are there
    - its old shortcut in Steam, when there is one
2. Every row starts checked. Uncheck what you want to keep.
3. Press **Delete marked**. **Cancel** deletes nothing.

The saves stay. The app deletes only a game in Vita3K's storage. For any other game, the line under the tabs says so.
Delete such a game by hand.

**Vita3K settings**, under the games, opens Vita3K's own window. It has Vita3K's settings, its controls and its game
list.

**Exit Vita3K**, the first button under the games, closes Vita3K from the app. Use it when the line under the tabs
asks you to close Vita3K first. You can click it only while Vita3K runs. A click ends Vita3K at once, with no
question. A game that is running ends without saving.

The **i** under the list says in short what **Start game** and **Screen setting** do.

#### Old shortcuts in Steam

Earlier versions of the app put games in Steam. [Win Game Loader](loader.md) starts your games now, so the app adds nothing
to Steam anymore. The shortcuts it made before keep working until you take them out.

While Steam has such shortcuts, the line under the tabs says how many, and the pill **Steam Clean up** shows. It asks
first. Then it takes out every shortcut this app made, with its pictures. Your games stay, and so do all other shortcuts
in Steam.

Steam keeps these files in memory. So a running Steam closes for the change and then starts again.

#### Screen setting

**Screen setting** sets how the game fills the screen. You choose it per game:

- **As the PS Vita** keeps the shape of the PS Vita's picture, with borders where the screen is wider.
- **Fill screen** stretches the picture to fill the window, whatever its shape.

Vita3K keeps the choice in the game's own settings. They are in `config\config_<folder>.xml` in the app's Vita3K
folder. Vita3K's own window writes that same file for a game's custom configuration. The app changes the screen part
and leaves the rest. A game without that file shows the choice of Vita3K's own settings. The app changes nothing while
Vita3K runs.

#### Game updates and extra content

You install an update or extra content (DLC) as a game. Press **Games Install** and choose its `.pkg` with its zRIF
key. Vita3K puts an update in `ux0\patch` and extra content in `ux0\addcont`. It uses them when it starts the game.
The table lists the game once.

#### Start game

The **Start game** tab, beside **Your games**, is a button. Choose a game in the table and click it. The game starts
directly in Vita3K. It starts full screen in the [play mode](#the-play-mode), as [Win Game Loader](loader.md) starts it.
Vita3K quits when the game ends.

The line under the tabs says **Starting…** until Vita3K runs. When Vita3K does not run within 30 seconds, the line
says so. The emulator log under **View logs** then says why. While Vita3K already runs, the app starts no second
game. The tab you were on stays open.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60
frames a second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The
keys work while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Gravity Rush 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the app saves the video.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

Start the game from Win Game Loader or with **Start game**. The keys cannot record a game that you start from
Vita3K's own window.

#### Take a screenshot

**Alt+F11** saves a picture of the game in your **Pictures** folder. It gets the same kind of name as a video. The key
works with or without a recording.

**Alt+F7** saves ten pictures in a row, three a second. Their names end in 01 to 10. A notice tells you when the app
has saved the last one.

### Memory cards

A PS Vita game keeps its save as a folder, not on a card file. This tab lists the saves on Vita3K's storage. They
are in `ux0\user\00\savedata`, and in the same folder of every other user. For each save it shows these things:

- the game
- its folder, named after the game's code
- its size
- the date and time of its newest file

Three buttons act on the selected saves:

- **Export…** writes the selected saves to one `.zip`. Each save keeps its own folder in it. You can keep the file or
  share it.
- **Import…** puts the saves from such a `.zip` in the save folder of the first user. The app asks before it replaces a
  save that is there already.
- **Delete…** deletes the selected saves after the app asks. A deleted save is gone. Export it first to keep a copy.

The app imports and deletes nothing while Vita3K runs. Close Vita3K first. Vita3K's own window can import and export
the encrypted saves of a real PS Vita. This tab cannot. **Vita3K settings** opens that window.

### View logs

This tab shows everything the app said and did, with the time. The log holds, among other things:

- Vita3K installed or removed
- what the app set up in Vita3K
- the firmware files given to Vita3K
- the games installed or deleted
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

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\win-vita3k.log`. The file turns over at 1 MB.
The app keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs
tab. It also removes the three older files. The log holds what the app did, and nothing personal.
Every line writes your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

Two buttons sit above the log. **Win Vita3K Manager** shows the app's own log. **Vita3K** shows what Vita3K wrote
while the last games ran. The [play mode](#the-play-mode) writes it to
`%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\emulator.log`. It copies in Vita3K's own log of each run, line by
line. Every line starts with its time and a level: INFO, WARNING or ERROR. Every line writes your user folders as
`%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`. This file also turns over at 1 MB, and the app keeps the three
older files. With **Vita3K** chosen, **Clear logs** empties that log and removes its three older files.

Each game's part opens with these lines, written before the game starts:

- how the play mode started Vita3K
- the Vita3K build
- the computer's name, its board and its BIOS
- the processor, its threads and the version of Windows
- the game's title
- each controller, or a warning that there is none
- whether Steam started the game, and what Steam passed on about controllers
- each monitor with its graphics card and its mode, such as 1920x1080 at 60 Hz
- the memory and page file left

It ends with these lines:

- the exit code, as an error for a crash
- how long the game ran
- the memory and page file left
- from Windows' event logs, a display driver that stopped and recovered, memory that ran low, or a crash of
  Vita3K while the game ran

A line Vita3K writes is an ERROR when it starts with error or tells of a crash. A line is a WARNING when it starts
with warning or tells of something that failed.

A game can be ended together with the play mode that logs it. The next start then says so first, with what the event
logs have from the time that game started.

## The play mode

**Start game** and [Win Game Loader](loader.md) do not start Vita3K itself. They start the app's own program with
`--play`. That program starts Vita3K with its plain game window, which shows the game alone, full screen. The arguments
for Vita3K are `--frontend sdl -r` and the game's title ID. An old shortcut in Steam does the same. The play mode shows
no window of the app.

- The play mode starts the Vita3K build in use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  Vita3K then has ten seconds to close before the app ends it.
- The play mode copies Vita3K's log into the emulator log under [View logs](#view-logs).
- When the game starts without a controller, a notice over the game says so for 8 seconds. It goes when a controller
  connects.
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New Vita3K builds

Vita3K has no stable releases. It publishes a new build for almost every change. The builds are numbered over its
whole history, such as 4527. Each version of the app holds one build, the one **Vita3K Install** puts in.

When the window opens, the app asks GitHub for Vita3K's newest build. When that build is newer, the Vita3K line's
tooltip and the log say so. They give the address of what is new. The app does not install it by itself, but the
[version manager](#versions) can.

A newer Vita3K comes with a newer version of the app. After you update the app, the tooltip and the log say so, and
**Vita3K Install** brings it.

Vita3K's own window would look for a newer build when it opens. The app turns that check off in Vita3K's settings,
together with Vita3K's welcome window. If another build is written over the app's own all the same, the Vita3K line's
tooltip says so. **Vita3K Install** then puts the app's own build back.

## How it works

### The app's Vita3K folder

Vita3K on Windows keeps its settings and its log beside its program. A folder named `portable` beside the program
makes Vita3K keep everything there instead, also the PS Vita's storage. So before the app starts Vita3K, it puts a
`portable` link in the build's folder. The link is a directory junction to
`%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\Vita3K`. Every build then shares that folder.

In that folder are these things:

- `config.yml`, Vita3K's settings
- `vita3k.log`, Vita3K's own log, written again at each start
- `fs`, the PS Vita's storage, with the firmware, the installed games and the saves
- `config`, each game's own settings
- `cache`, Vita3K's shader cache

Removing a build removes its junction and leaves the folder as it is.

Once Vita3K is installed, the app sets two lines of `config.yml`. It does so each time the window reads its state,
such as when it opens or on **Refresh**, but only while Vita3K is closed. The two lines turn these off:

- the welcome window, which would wait for a click before a game
- Vita3K's own update check, which would offer a build the app does not install

Everything else in the file stays as Vita3K wrote it. The log says what changed.

### Controllers

Vita3K reads the controllers itself. You set the buttons in Vita3K's own window. Open **Vita3K settings**, then
**Controls**. The app reads the controllers through pygame-ce, with SDL2. It does so only to show the controller
state and to watch for the play mode's **View**, **LB** and **RB**.

### Recording

The play mode holds Alt+F7 to Alt+F11 with Windows' `RegisterHotKey`. That needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds Vita3K's window by
Vita3K's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and `libx264` encodes it
there. So a recording takes no memory of the graphics card.

The sound comes from Windows' own loopback of the default sound output. What ffmpeg says goes to `recording.log`
beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

## What goes where

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\app` |
| Vita3K, a folder for each build | `%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\emulator` |
| The app's Vita3K folder, with Vita3K's settings, its log and the PS Vita's storage | `%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\Vita3K` |
| The firmware, the installed games and the saves | `fs` in the app's Vita3K folder |
| Each game's screen setting | `config\config_<folder>.xml` in the app's Vita3K folder, Vita3K's own |
| The firmware files you put there, and your games to install | `Games\Vita\Firmware` and `Games\Vita` in your user folder |
| The app's settings | `%APPDATA%\bc250-windows-suite\win-vita3k.ini` |
| The app's log | `%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\win-vita3k.log` |
| The emulator log | `%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\emulator.log` |
| What ffmpeg said in the last recording | `%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\recording.log` |
| Recordings and screenshots | Your **Videos** and **Pictures** folders |
| The old shortcuts in Steam | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The covers an earlier version kept | `%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\covers` |

Nothing goes in the registry. The app only reads these things there:

- Steam's folder
- for the emulator log, the board, its BIOS, the processor and the monitors

## Install and remove

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\vita3k\run.ps1
```

A release of the app is a folder with its program and `install.ps1`. Run the installer as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app and the Vita3K it installed
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings, covers and log
```

Removing the app also removes the Vita3K it installed. The app's Vita3K folder always stays, with the firmware, your
games, saves and settings. Without `--purge`, the app's settings, the covers and all the logs stay. `--purge` removes
them too.

Without the app, Win Game Loader no longer starts your PS Vita games. Old shortcuts in Steam no longer start them
either. So press **Steam Clean up** first when it is there.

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

GPL-3.0-or-later. Vita3K is a separate program under its own license (GPL-2.0). The app downloads it from Vita3K's own
releases.
