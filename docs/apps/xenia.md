<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Xenia Manager](../assets/xenia/win-xenia.webp){ .app-logo }

# Win Xenia Manager

Win Xenia Manager lets you play **XBOX 360 games** on the **AMD BC-250** under Windows. It uses
[Xenia](https://xenia.jp), an XBOX 360 emulator, in its [Xenia Canary](https://github.com/xenia-canary/xenia-canary)
builds. The app installs a pinned build. It finds your games and adds them to Steam. They then start from Steam like
any other game. [Win Game Loader](loader.md) lists and starts them too, without Steam.

Every Xenia Canary build is marked experimental. Not every game starts. Whether a game runs, and how well, is up to
Xenia. Its [compatibility list](https://github.com/xenia-canary/game-compatibility/issues) shows what is known.

## What you need

- **Your games**, from your own discs and console. The app takes these kinds:
    - disc images (`.iso`)
    - discs unpacked to a folder with a `default.xex`
    - Xenia's `.zar` archives
    - Games on Demand and Arcade packages, as the console keeps them

    The app never downloads games.
- **Steam**, started at least once, to start the games from Steam.
- **Windows 11**. Xenia comes as a `.7z` archive, which Windows 11's own `tar` unpacks. The `tar` of Windows 10
  cannot, and **Install** then says so.
- **Microsoft's Visual C++ runtime**. The app says when its files are missing, with the address of Microsoft's
  installer.
- No BIOS or firmware. Xenia does not need the console's.
- **ffmpeg**, to [record a game](#record-a-game) or [take a screenshot](#take-a-screenshot). Install it with
  `winget install --id Gyan.FFmpeg`. The app uses the `ffmpeg` it finds on the PATH.

## Using it

The header has four pills:

- **Xenia version**, which opens the list of builds
- **Xenia Install**
- **Xenia Uninstall**
- **Refresh**, which reads everything again

At the right end of the title row are round symbols. Each one shows a state. A symbol is green when all is
well, and orange when not. Hold the pointer over a symbol to read its state in full.

- **Installed**, an arrow into a tray, shows the app's own state, such as **Not installed**
- **Controller**, a gamepad, shows **Controller connected**, or **No controller** when none is, checked again every few seconds
- **Steam**, Steam's logo, is green while Steam runs and is signed in, and orange when it is not
- **Info**, an *i*, shows the app's version and the links to Xenia's release notes and to this wiki on a click

The window is black with silver text, whatever theme you choose in the portal.

A game started from Steam reads the controller that is connected when it starts. So switch your controller on
first. A game in Steam starts only while Steam is signed in. So start Steam and sign in before you start a game.

Under the header is a second row of two pills.
Each pill shows what it is for on top and what it does under it:

- **Games Uninstall**
- **Available in Steam**, which counts your games in Steam

Below the pills are two columns. The first column has two short lines, **Xenia:** and **Game folder:**. Their
tooltips say more. The second column shows the **Installed version:** of Xenia. Under it, **Recording** and
**Screenshot** name the keys of [Record a game](#record-a-game) and [Take a screenshot](#take-a-screenshot).
A long game folder never makes the window wider. It is cut at the column's edge, and its tooltip names every folder.

Then comes a row of six tabs:

- **Your games**
- **Start game**
- **Start in Steam**
- **Memory cards**
- **View logs**
- **Clear logs**

**Start game**, **Start in Steam** and **Clear logs** are buttons.

The two state lines say this:

- **Xenia** says **Not installed. Install it with the Install button.** or **Installed. Uninstall with the
  Uninstall button.** The tooltip says which build is installed, or what Install takes. It also says when a newer
  build is out.
- **Game folder** shows where the app looks for games. These are `Games\XBOX360` in your user folder and a
  removable drive's `Games\XBOX360`. [Where your games go](#where-your-games-go) says more. You never choose or
  browse to a folder. The **i** beside the folders says what goes there. A game may sit up to six folders deep.

The pills do this:

- **Install** downloads Xenia, about 4 MB. Before it installs Xenia, it checks the file against the checksum the
  app holds for its build. When another build is in use, the tooltip and the log say so. **Install** then puts the
  app's own build back in use.
- **Uninstall** removes Xenia again. Xenia's own folder stays, with its settings, saves and installed content.

### Versions

The version box in the header is a pill. A click opens the list of the Xenia builds you installed. A check mark
shows the one in use. Pick another build to put it in use. The games in Steam start whichever build is in use.
Every build shares Xenia's own folder, with the settings, saves and installed content. **Manage versions…** under
the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder. The one in use has a check mark. The one this version of the
  app installs is marked **Tested**. **Use** puts the chosen build in use. **Delete** removes it, but not the
  one in use. **Add** (**Custom build**) takes a `xenia_canary.exe` of your own. The app does not check that file.
- **Download** lists the newest Canary builds on GitHub. **Refresh** asks GitHub which builds there are.
  **Download** fetches the chosen build and checks it against the SHA-256 that GitHub publishes for it. The build
  then sits beside the others. **Use** puts it in use.

To go back to the app's own build, pick it in the version pill's list. You can also press **Xenia Install**. When
the build is still there, Install puts it back in use without a download.

Each build has a folder of its own. A small file named `current` beside the folders names the build in use.

### Where your games go

The app has a folder of its own, `Games\XBOX360` in your user folder. It makes the folder when it opens. You never
choose or browse to a folder. Put your games there, or in folders in it, and they show in the table.

On a USB drive or an SD card, make a folder `Games\XBOX360`. The app looks there too while the drive is in. It
takes every drive that Windows names removable.

### Your games

The table lists every game found:

- A **disc image** is a game when it is an XBOX 360 disc. The app looks for the disc's mark where Xenia looks for
  it. The table lists the disc under its file's name.
- An **unpacked disc** is its `default.xex`, listed under its folder's name. The other `.xex` files in that folder
  are its parts. Any other `.xex` is listed under its own name.
- A **.zar** archive is listed under its file's name. The app does not look into it.
- A **Games on Demand** or **Arcade** package is listed under the name in its header. Keep it in the folders the
  console made, `<title ID>\00007000\` or `<title ID>\000D0000\`. Saves, downloadable content and title updates
  are not games. The app leaves them out.

The **Title ID** column shows the game's ID, such as 4D5307E6. The app reads it from the `.xex` or the package,
where it can.

The **Screen setting** column sets how each game fills the screen:

- **Keep the shape** keeps the game's picture shape. Bars fill the rest where the screen's shape differs.
- **Fill screen** stretches the picture to fill the screen.

The app writes the choice into the game's own settings file in Xenia. That file is `config\<title ID>.config.toml`
in Xenia's folder. Xenia reads it when the game starts. A game without that file shows **Keep the picture's shape**
from [**More settings**](#more-settings). The box is off for a game whose title ID the app cannot read, such as a
disc image. The app changes nothing while Xenia runs.

**Games Uninstall**, the pill above, deletes the chosen game from the disk. A window first lists what would go, a
row each with its size:

- the game's file or folder
- for a Games on Demand or Arcade title in the console's layout, a row for each part of its title ID folder
- its Steam shortcut, when the game is in Steam

A title ID folder's parts are the game, its title updates and its add-ons. So you can keep the add-ons.

Every row is checked. Uncheck what you want to keep, then press **Delete marked**. **Cancel** deletes nothing.
Xenia's content folder stays, with the saves.

The app will not delete some games. One is a game at the top of a drive. Another is a game in a folder that holds
another game. For such a game, the line under the tabs says so. Delete it by hand.

**Xenia settings**, under the games, opens Xenia's own window. It has Xenia's settings, its profiles and its
installed content. [**More settings**](#more-settings) beside it has the settings Xenia's own window lacks.
[**Start game**](#start-game) starts the chosen game directly. [**Start in Steam**](#start-in-steam) starts it through
Steam.

**Exit Xenia**, the first button under the games, closes Xenia from the app. Use it when the line under the tabs asks
you to close Xenia first. The button is on only while Xenia runs. A click ends Xenia at once, with no question. A game
that is running ends without saving.

#### Steam

Check the games you want in Steam and press **Update Steam**. The app adds them to Steam as non-Steam games. It
takes out the games you unchecked and the games it no longer finds. Steam keeps these files in memory. So Steam
closes for the change and starts again.

The app draws the pictures on the tiles from its icon. Each picture has the game's title, on a background in the
icon's color. The icon is the logo on the banner.

The info symbol under the list says in short what the boxes, the two start tabs and **Screen setting** do.
**Steam** in its text is a link. It opens Steam's library, and Steam starts when it does not run.

In Steam each game's name starts with its system, for example **[X360] Halo 3**. So it stands apart in Steam's
menus from the same title on Steam or on another system.

The games are in the library under **Non-Steam**. They start the game alone in Xenia, full screen.

##### Covers

You can enter a SteamGridDB API key under **Steam artwork…**. One key serves the whole suite. With the key, the app
takes all four pictures from SteamGridDB instead of drawing them:

- the cover
- the wide picture
- the banner
- the logo

A picture SteamGridDB does not have stays drawn.
[Covers from SteamGridDB](covers.md) has the key, how the app looks up a game and how to use a picture of your own.

#### A game in Steam more than once

The app checks whether a game has more than one shortcut in Steam. When one has, the line under the tabs names the
game and says how often it is there. The tooltip of its **In Steam** box says the same. **Update Steam** is then on
for it. It leaves one shortcut of each game, with the latest play time, and takes the others out. Its question says
how many double shortcuts go.

#### Start game

The tab beside Your games, **Start game**, is a button. Choose a game in the table and click it. The game starts
directly in Xenia, without Steam. It starts full screen in the [play mode](#the-play-mode), as its shortcut in
Steam starts it. The game need not be in Steam.

The line under the tabs says **Starting…** until Xenia runs. When Xenia does not run within 30 seconds, the line says
so. Xenia's log under **View logs** then says why. While Xenia already runs, the app starts no second game.

#### Start in Steam

The tab beside Start game, **Start in Steam**, is a button. Choose a game in the table and click it. The game starts
through Steam, as its shortcut in Steam starts it.

When Steam does not run, the app starts Steam first and waits until it is signed in. That takes a while. Then the
app starts the game. The line under the tabs says **Starting…** until Xenia runs. It says so when Steam did not
start the game. While Xenia already runs, the app starts no second game. The tab you were on stays open.

The app does not start a game that is not in Steam yet. The line under the tabs then says to check it and press
**Update Steam** first.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60 frames a
second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The keys work
while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys. F8 to F11 without Alt stay the game's own keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Halo 3 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the video is saved.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

#### Take a screenshot

**Alt+F11** saves a picture of the game that runs in your **Pictures** folder, named as a video is. It works with or
without a recording.

### More settings

**More settings**, under the games, opens a window with the settings Xenia's own window does not have. The app writes
each one into Xenia's own settings file the moment you change it. That file is `xenia-canary.config.toml` in Xenia's
folder. Xenia reads it when it starts. A game's own settings file in Xenia comes before these. Everything else is in
Xenia's own window, under **Xenia settings** below the games. Xenia sets anti-aliasing and scaling in its
**Post-processing settings** window. Press **F6** in a game to open it.

- **Picture** holds these settings:
    - **Graphics**: Automatic picks Direct3D 12. Vulkan is the other way, for a game that shows errors.
    - **Resolution scale**: a multiple of the game's own picture, mostly 1280 × 720. A higher one asks much more of
      the GPU, and breaks some games.
    - **Keep the picture's shape**: bars where the screen's shape differs. Off, Xenia stretches the picture. A game's
      own **Screen setting** comes first.
    - **VSync**
- **Speed** holds two settings:
    - **Frame limit**: with VSync on, **As the game** means 60.
    - **Readback resolve**: for a game that shows wrong or missing effects. Fast reads them a frame late. Full reads
      them exactly and slowly.
- **Sound** holds two settings:
    - **Sound output**: Automatic picks XAudio2, which is Windows' own. SDL is the other.
    - **Mute**
- **Console** holds three settings:
    - **Arcade license**: for an XBOX Live Arcade game. Full version unlocks the whole game where its package licenses
      only the trial. All licenses also unlocks its other content.
    - **Achievement messages**
    - **Guide button to the game**: the controller's guide button reaches the game. Off, Steam keeps it.

Each setting shows what Xenia's settings file holds. While there is no file or no line for a setting, you see
Xenia's own default. A value set in Xenia that the app does not offer is shown as it is. The app writes nothing
while Xenia runs.

### Memory cards

An XBOX 360 game keeps each saved game as a folder, not on a card file. This tab lists the saved games in Xenia's
content folder, for every profile. They are in `content\<profile>\<game's code>\00000001` in Xenia's folder. For
each saved game it shows these things:

- the game
- the save's name
- its folder
- its size
- when it was last written

Three buttons act on the selected saved games:

- **Export…** writes the selected saved games to one `.zip`, each under its game's code. Beside each it puts what
  Xenia notes of it. You can keep the file or share it.
- **Import…** puts the saved games from such a `.zip` under the first profile. Xenia needs a profile for that. Start
  Xenia once with **Xenia settings** and make one. The app asks before it replaces a saved game that is there
  already.
- **Delete…** deletes the selected saved games after the app asks. A deleted one is gone. Export it first to keep a
  copy.

The app imports and deletes nothing while Xenia runs. Close Xenia first.

### View logs

This tab shows everything the app said and did, with the time. The log holds these things:

- Xenia installed or removed
- the games deleted
- every change to Steam
- every error

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\win-xenia.log`. The file turns over at 1 MB.
The app keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs
tab. It also removes the three older files. The log holds what the app did. It holds neither your SteamGridDB key
nor anything personal. Every line writes your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

Two buttons sit above the log. **Win Xenia Manager** shows the app's own log. **Xenia** shows what Xenia wrote
while the last games ran. The [play mode](#the-play-mode) writes it to
`%LOCALAPPDATA%\bc250-windows-suite\win-xenia\emulator.log`. It copies in Xenia's own log of each run, line by
line. Every line starts with its time and a level: INFO, WARNING or ERROR. Every line writes your user folders as
`%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`. This file also turns over at 1 MB, and the app keeps the three
older files. With **Xenia** chosen, **Clear logs** empties that log and removes its three older files.

Each game's part opens with these lines, written before the game starts:

- how the play mode started Xenia
- the Xenia build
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
  Xenia while the game ran

A line Xenia writes is an ERROR when it starts with error or tells of a crash. Xenia's own `!>` mark counts as an
error too. A line is a WARNING when it starts with warning or tells of something that failed. Xenia's `w>` mark
counts as a warning. A game can be ended together with the play mode that logs it. The next start then says so
first, with what the event logs have from that start on.

## The play mode

A game's shortcut in Steam does not start Xenia itself. It starts the app's own program with `--play`, which starts
Xenia with the game, full screen. **Start game** and [Win Game Loader](loader.md) do the same. The play mode shows no window of the app.

- The shortcuts keep working when another Xenia build is put in use. The play mode starts whichever build is in use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  Xenia then has ten seconds to close before the app ends it.
- The play mode gives Xenia the folder with its settings and saves, and the file for its log.
- The play mode copies Xenia's log into the emulator log under [View logs](#view-logs).
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New Xenia builds

Xenia has no stable releases. Xenia Canary publishes a build for almost every change. Each build is named after its
change, such as `078898c`. Each version of the app holds one build, the one **Install** puts in.

When the window opens, the app asks GitHub for the newest build. When that build came out after the app's build,
the Xenia line's tooltip and the log say so. They link to what is new. The app does not install it by itself, but
the [version manager](#versions) can.

## How it works

### Xenia's own folder

Xenia on Windows keeps its settings, saves and installed content beside its program. Each build would then have its
own. So the app starts Xenia with `--storage_root`, Xenia's own option for that folder. Every build then shares
`%LOCALAPPDATA%\bc250-windows-suite\win-xenia\Xenia`.

### Recording

The play mode holds Alt+F8 to Alt+F11 with Windows' `RegisterHotKey`, which needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds Xenia's window
by Xenia's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and `libx264` encodes
it there. So a recording takes no memory of the graphics card. The sound comes from Windows' own loopback of the
default sound output. What ffmpeg says goes to `recording.log` beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

### A game renamed, moved or gone

A game you rename or move after it is in Steam keeps its mark. The app knows each game in Steam by its code. A game
without a code it knows by its file's size. So on **Refresh** the app finds the game again under its new name,
checked. The line under the tabs says so. **Update Steam** then takes the old shortcut out and puts the game in
under its new name.

A shortcut to a game that is no longer there does not start Xenia. The game may be deleted, or on a drive that is
not in. A window then says which file is missing and what to do. It closes by itself, so Steam sees the game end.

## What goes where

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\app` |
| Xenia, a folder for each build | `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\emulator` |
| Xenia's settings, saves and installed content | `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\Xenia` |
| Your games | `Games\XBOX360` in your user folder, and `Games\XBOX360` on a removable drive |
| The app's settings | `%APPDATA%\bc250-windows-suite\win-xenia.ini` |
| The app's log | `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\win-xenia.log` |
| The emulator log | `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\emulator.log` |
| Xenia's own log of its last run | `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\xenia.log` |
| What ffmpeg said in the last recording | `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\recording.log` |
| Recordings and screenshots | Your **Videos** and **Pictures** folders |
| The Steam shortcuts | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The pictures found on SteamGridDB | `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\covers` |
| The SteamGridDB key | `%APPDATA%\bc250-windows-suite\steamgriddb-key` |

Nothing goes in the registry. The app only reads Steam's folder and sign-in state there.

## Install and remove

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\xenia\run.ps1
```

A release of the app is a folder with its program and `install.ps1`. Run the installer as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app and the Xenia it installed
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings, covers and log
```

Removing the app also removes the Xenia it installed. Xenia's own folder always stays, with your settings, saves and
installed content. Your games stay too. The games in Steam then no longer start. So take them out first. Uncheck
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

GPL-3.0-or-later. Xenia is a separate program under its own license (BSD-3-Clause). The app downloads it from
Xenia's own releases.
