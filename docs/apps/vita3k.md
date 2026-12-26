<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Vita3K Manager](../assets/vita3k/win-vita3k.webp){ .app-logo }

# Win Vita3K Manager

Win Vita3K Manager plays **PS Vita games** on the **AMD BC-250** under Windows with [Vita3K](https://vita3k.org), an
open-source PS Vita emulator. The app does these things for you:

- It installs the Vita3K build it was made with.
- It installs the PS Vita's firmware and your games through Vita3K.
- It adds the games to Steam.

A game then starts from Steam like any other game. [Win Game Loader](loader.md) lists and starts them too, without Steam.
[**Start game**](#start-game) starts the chosen game directly,
without Steam. [**Start in Steam**](#start-in-steam) starts it through Steam.

Whether a game runs, and how well, is up to Vita3K. Its [compatibility list](https://vita3k.org/compatibility.html)
shows what others found.

## What you need

- **Your games**, dumped from your own PS Vita. A game comes as a `.vpk` or `.zip`, as a `.pkg` with its zRIF
  license key, or as a dumped game folder. The app never downloads games.
- **The PS Vita's firmware**, the PS Vita's system software. Vita3K needs it and its font package to start most
  games. The app cannot ship them. Each is a file named `PSP2UPDAT.PUP`:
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
- **Steam**, started at least once, to start the games from Steam.
- About 95 MB for each Vita3K build.
- **Windows 11**. Vita3K comes as a `.7z` archive, which Windows 11's own `tar` unpacks. The `tar` of Windows 10
  cannot, and **Install** then says so.
- **Microsoft's Visual C++ runtime**. The app says when its files are missing, with the address of Microsoft's
  installer.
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

- **Installed**, an arrow into a tray, shows the app's own state, such as **Not installed**
- **Controller**, a gamepad, shows **Controller connected**, or **No controller** when none is, checked again every few seconds
- **Steam**, Steam's logo, is green while Steam runs and is signed in, and orange when it is not
- **Info**, an *i*, shows the app's version and the links to Vita3K's release notes and to this wiki on a click

The window is black with silver text, whatever theme you choose in the portal.

A game started from Steam reads the controller that is connected when it starts. So switch your controller on
first. A game in Steam starts only while Steam is signed in. So start Steam and sign in before you start a game.

Under the header is a second row of four pills.
Each pill shows what it is for on top and what it does under it:

- **Games Install**
- **Games Uninstall**
- **Available in Steam**, which counts your games in Steam
- **Play time**, the time spent in all your games together, as Vita3K counts it. The tooltip shows each game's time.

Below the pills are two columns. The first column has three short lines, **Vita3K:**, **Firmware:** and **Game
folder:**. Their tooltips say more. The second column shows the **Installed version:** of Vita3K.
Under it, **Recording** and **Screenshot** name the keys of [Record a game](#record-a-game) and
[Take a screenshot](#take-a-screenshot).

Then comes a row of six tabs:

- **Your games**
- **Start game**
- **Start in Steam**
- **Memory cards**
- **View logs**
- **Clear logs**

**Start game**, **Start in Steam** and **Clear logs** are buttons.

The three state lines say this:

- **Vita3K** says **Not installed. Install it with the Install button.** or **Installed. Uninstall with the
  Uninstall button.**
    - The version box in the header shows the build installed.
    - The tooltip says which build is installed, or what Install takes. It also says when a newer build is out.
    - When another build is in use, the tooltip and the log say so. **Vita3K Install** then puts the app's own build
      back in use.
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
the same. So you may put each one in a folder of its own there.

Once Vita3K is installed, the app gives the files to Vita3K by itself. It does so when the window opens and on
**Refresh**. Vita3K installs them without opening its window. It gets the largest file first, then the others one
after the other. The line under the tabs then says which part each file was.

The app gives each file once, as it is. That holds also for a file Vita3K could not use. A file you replace is given
again. The files stay in the folder.

The pills do this:

- **Vita3K Install** downloads Vita3K from GitHub, about 24 MB. The app checks it against its checksum before it
  installs it.
- **Vita3K Uninstall** removes Vita3K again. The app's Vita3K folder stays, with the firmware, your games, saves and
  settings.
- **Games Install** installs one of your games. Its window opens in the game folder. It offers two ways:
    - **From a file**: the app hands a `.vpk` or `.zip` to Vita3K. Vita3K installs it and then starts it in its own
      window. A `.pkg` asks for the game's zRIF license key. Vita3K then installs it without a window.
    - **From a dumped folder**: Vita3K installs the folder's game and starts it in its own window.

    The list shows the game once it is installed.

Vita3K without its window has 15 minutes for a file. When it fails, the line under the tabs shows the last line of
Vita3K's log.

### Versions

The version box in the header is a pill. A click opens the list of the Vita3K builds you installed. A check mark
shows the one in use. Pick another build to put it in use. The games in Steam start whichever build is in use. Every
build shares the app's Vita3K folder, with the firmware, games, saves and settings.

**Manage versions…** under the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder.
    - A check mark shows the one in use.
    - The one this version of the app installs is marked **Tested**.
    - **Use** puts the chosen build in use.
    - **Delete** removes it. You cannot delete the one in use.
    - **Add** (**Custom build**) takes a Vita3K archive of your own, a `.7z` as Vita3K's Windows builds come. The app
      does not check it.
- **Download** gets another build from GitHub.
    - **Refresh** asks GitHub which builds there are.
    - **Download** fetches the chosen build. It checks it against the SHA-256 GitHub publishes for it, and puts it
      beside the others.
    - **Use** then puts it in use.

To go back to the app's own build, pick it in the version pill's list. You can also press **Vita3K Install**. When
the build is still there, Install puts it back in use without a download.

Each build has a folder of its own, with Vita3K's program and the Qt files it needs. A small file named `current`
beside the folders names the build in use.

### Your games

The table lists every game Vita3K has installed. For each game it shows these things:

- the title and the ID, such as PCSB… or PCSE…, from the game's own files
- its version
- its folder in Vita3K's storage (`ux0\app`)
- its **Screen setting**

**Games Uninstall**, the pill above, deletes the chosen game from the disk.

1. A window first lists what would go, a row each with its size. That is the game in Vita3K's storage, its update and
   extra content when they are there, and its Steam shortcut when the game is in Steam.
2. Every row is checked. Uncheck what you want to keep.
3. Press **Delete marked**. **Cancel** deletes nothing.

The saves stay. The app deletes only a game in Vita3K's storage. For any other game, the line under the tabs says so.
Delete such a game by hand.

**Vita3K settings**, under the games, opens Vita3K's own window. It has Vita3K's settings, its controls and its game
list.

**Exit Vita3K**, the first button under the games, closes Vita3K from the app. Use it when the line under the tabs
asks you to close Vita3K first. The button is on only while Vita3K runs. A click ends Vita3K at once, with no
question. A game that is running ends without saving.

#### Screen setting

**Screen setting** sets how the game fills the screen. You choose it per game:

- **As the PS Vita**: the PS Vita's picture in its own shape, with borders where the screen is wider.
- **Fill screen**: the picture stretched to fill the window, whatever its shape.

Vita3K keeps the choice in the game's own settings. That is the file Vita3K's own window writes for a game's custom
configuration, `config\config_<folder>.xml` in the app's Vita3K folder. The app changes the screen part and leaves
the rest. A game without that file shows the choice of Vita3K's own settings. The app changes nothing while Vita3K
runs.

#### Game updates and extra content

You install an update or extra content (DLC) as a game. Press **Games Install** and choose its `.pkg` with its zRIF
key. Vita3K puts an update in `ux0\patch` and extra content in `ux0\addcont`. It uses them when it starts the game.
The table lists the game once.

#### Steam

Check the games you want in Steam and press **Update Steam**. The app adds them to Steam as non-Steam games. Each
game gets its own pictures:

- the game's icon and its LiveArea picture as its pictures
- its icon (`icon0.png`) as the logo on the banner

The app takes out the games you unchecked and the games no longer installed. Steam keeps these files in memory. So
Steam closes for the change and starts again.

The info symbol under the list says in short what the boxes, **Screen setting** and **Start game** do. **Steam** in
its text is a link. It opens Steam's library, and Steam starts when it does not run.

In Steam each game's name starts with its system, for example **[PS Vita] Gravity Rush**. So it stands apart in
Steam's menus from the same title on Steam or on another system.

The games are in the library under **Non-Steam**. Each one starts the game alone in Vita3K, full screen, in the
[play mode](#the-play-mode). Vita3K quits when the game ends.

##### Covers

A PS Vita game has no cover in the shape Steam's library uses. So the app draws one, with the game's icon and its
title on a dark background. You can enter a SteamGridDB API key under **Steam artwork…**. One key serves the whole
suite. With the key, the app takes a cover from SteamGridDB for each game instead. The background and the logo on the
game's page stay the game's own. The app looks up a game by its title as the list shows it.
[Covers from SteamGridDB](covers.md) has the key, how the app looks up a game and how to use a picture of your own.

#### A game in Steam more than once

The app checks whether a game has more than one shortcut in Steam. When one has, the line under the tabs names the
game and says how often it is there. The tooltip of its **In Steam** box says the same. **Update Steam** is then on
for it. It leaves one shortcut of each game, with the latest play time, and takes the others out. Its question says
how many double shortcuts go.

#### Start game

The tab beside Your games, **Start game**, is a button. Choose a game in the table and click it. The game starts
directly in Vita3K, without Steam. It starts full screen in the [play mode](#the-play-mode), as its shortcut in Steam
starts it. The game need not be in Steam.

The line under the tabs says **Starting…** until Vita3K runs. When Vita3K does not run within 30 seconds, the line
says so. The emulator log under **View logs** then says why. While Vita3K already runs, the app starts no second
game. The tab you were on stays open.

#### Start in Steam

The tab beside Start game, **Start in Steam**, is a button. Choose a game in the table and click it. The game starts
through Steam, as its shortcut in Steam starts it.

When Steam does not run, the app starts Steam first and waits until it is signed in. That takes a while. Then the
app starts the game. The line under the tabs says **Starting…** until Vita3K runs. It says so when Steam did not
start the game. While Vita3K already runs, the app starts no second game. The tab you were on stays open.

The app does not start a game that is not in Steam yet. The line under the tabs then says to check it and press
**Update Steam** first.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60
frames a second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The
keys work while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Gravity Rush 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the video is saved.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

Start the game from Steam or with **Start game**. A game that Vita3K opened from its own window cannot be recorded.

#### Take a screenshot

**Alt+F11** saves a picture of the game that runs in your **Pictures** folder, named as a video is. It works with or
without a recording.

### Memory cards

A PS Vita game keeps its save as a folder, not on a card file. This tab lists the saves on Vita3K's storage. They
are in `ux0\user\00\savedata` and in every other user's save folder. For each save it shows these things:

- the game
- its folder, named after the game's code
- its size
- when it was last written

Three buttons act on the selected saves:

- **Export…** writes the selected saves to one `.zip`, each as its folder. You can keep the file or share it.
- **Import…** puts the saves from such a `.zip` in the first user's save folder. The app asks before it replaces a
  save that is there already.
- **Delete…** deletes the selected saves after the app asks. A deleted save is gone. Export it first to keep a copy.

The app imports and deletes nothing while Vita3K runs. Close Vita3K first. Vita3K's own window (**Vita3K settings**)
takes in and writes the encrypted saves of a real PS Vita. This tab does not.

### View logs

This tab shows everything the app said and did, with the time. The log holds these things:

- Vita3K installed or removed
- what the app set up in Vita3K
- the firmware files given to Vita3K
- the games installed or deleted
- every change to Steam
- every error

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\win-vita3k.log`. The file turns over at 1 MB.
The app keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs
tab. It also removes the three older files. The log holds what the app did. It holds neither your SteamGridDB key
nor anything personal. Every line writes your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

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
- each controller, or a warning that none is connected
- whether Steam started the game, with what it passed on about controllers
- each monitor with its graphics card and its mode, such as 1920x1080 at 60 Hz
- the memory and page file left

It ends with these lines:

- the exit code, as an error for a crash
- how long the game ran
- the memory and page file left
- from Windows' event logs, a display driver that stopped and recovered, memory that ran low, or a crash of
  Vita3K while the game ran

A line Vita3K writes is an ERROR when it starts with error or tells of a crash. A line is a WARNING when it starts
with warning or tells of something that failed. A game can be ended together with the play mode that logs it. The
next start then says so first, with what the event logs have from that start on.

## The play mode

A game's shortcut in Steam does not start Vita3K itself. It starts the app's own program with `--play`, which starts
Vita3K with its plain game window, the game alone, full screen. That is `--frontend sdl -r` with the game's title
ID. **Start game** and [Win Game Loader](loader.md) do the same. The play mode shows no window of the app.

- The shortcuts keep working when another Vita3K build is put in use. The play mode starts whichever build is in
  use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  Vita3K then has ten seconds to close before the app ends it.
- The play mode copies Vita3K's log into the emulator log under [View logs](#view-logs).
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New Vita3K builds

Vita3K has no stable releases. It publishes a new build for almost every change. The builds are numbered over its
whole history, such as 4527. Each version of the app holds one build, the one **Vita3K Install** puts in.

When the window opens, the app asks GitHub for Vita3K's newest build. When that build is newer, the Vita3K line's
tooltip and the log say so, with a link to what is new. The app does not install it by itself, but the
[version manager](#versions) can.

A newer Vita3K comes with a newer version of the app. After you update the app, the tooltip and the log say so, and
**Vita3K Install** brings it.

Vita3K's own window would look for a newer build when it opens. The app turns that check off in Vita3K's settings,
together with Vita3K's welcome window. Should another build be written over the app's own all the same, the Vita3K
line's tooltip says so. **Vita3K Install** then puts the app's own build back.

## How it works

### The app's Vita3K folder

Vita3K on Windows keeps its settings and its log beside its program. A folder named `portable` beside the program
makes Vita3K keep everything there instead, the PS Vita's storage too. So before the app starts Vita3K, it puts a
`portable` link in the build's folder. The link is a directory junction to
`%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\Vita3K`. Every build then shares that folder.

In that folder are these things:

- `config.yml`, Vita3K's settings
- `vita3k.log`, Vita3K's own log, written again at each start
- `fs`, the PS Vita's storage, with the firmware, the installed games and the saves
- `config`, each game's own settings
- `cache`, Vita3K's shader cache

Removing a build removes its junction and leaves the folder as it is.

Once Vita3K is installed, the app sets two lines of `config.yml`. It does so each time the window opens, while
Vita3K does not run. The two lines are these:

- the welcome window off, which would wait for a click before a game
- Vita3K's own update check off, which would offer a build the app does not install

Everything else in the file stays as Vita3K wrote it. What changed goes to the log.

### Controllers

Vita3K reads the controllers itself. You set the buttons in Vita3K's own window. Open **Vita3K settings**, then
**Controls**. The app reads the controllers through pygame-ce, with SDL2, only to show the controller state and to
watch the play mode's **View**, **LB** and **RB**.

### Recording

The play mode holds Alt+F8 to Alt+F11 with Windows' `RegisterHotKey`, which needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds Vita3K's window
by Vita3K's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and `libx264` encodes
it there. So a recording takes no memory of the graphics card. The sound comes from Windows' own loopback of the
default sound output. What ffmpeg says goes to `recording.log` beside the app's log.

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
| The Steam shortcuts | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The pictures found on SteamGridDB | `%LOCALAPPDATA%\bc250-windows-suite\win-vita3k\covers` |
| The SteamGridDB key | `%APPDATA%\bc250-windows-suite\steamgriddb-key` |

Nothing goes in the registry. The app only reads Steam's folder and sign-in state there.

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
games, saves and settings. The games in Steam then no longer start. So take them out first. Uncheck them and press
**Update Steam**.

## Disclaimer

The BC250 Windows Suite is an independent community project, not affiliated with or endorsed by AMD, ASRock, Sony,
Microsoft, NVIDIA, Valve, or the makers of the emulators and the other programs the apps work with. BC-250 is AMD's
product name. FSR and FidelityFX are AMD's too. PlayStation, PS4, PS5, PS3, PS2, PSP, PS Vita, PSN, DualSense and Remote
Play are Sony's; XBOX, XBOX 360, XBOX Cloud Gaming, Game Pass, DirectX and Windows are Microsoft's; NVIDIA and DLSS are
NVIDIA's; Steam, Steam Deck and Big Picture are Valve's; the names of the emulators (shadPS4, KytyPS5, RPCS3,
PPSSPP, PCSX2, Vita3K, Xenia) and of HelixSR, OptiScaler, DirectMesh, Nagi and amdgpu-wddm belong to their owners.
The suite uses them only to say what its apps work with. All other product and company names belong to their owners.

## License

GPL-3.0-or-later. Vita3K is a separate program under its own license (GPL-2.0), downloaded from its own release.
