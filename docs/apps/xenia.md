<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Xenia Manager](../assets/xenia/win-xenia.webp){ .app-logo }

# Win Xenia Manager

Win Xenia Manager lets you play **XBOX 360 games** on the **AMD BC-250** under Windows. It uses
[Xenia](https://xenia.jp), an XBOX 360 emulator, in its [Xenia Canary](https://github.com/xenia-canary/xenia-canary)
builds. The app installs a pinned build, the one chosen for this version of the app. It also finds your games.

[**Start game**](#start-game) starts the game you choose. [Win Game Loader](loader.md) lists and starts your games too.
The app puts no games in Steam. See [Old shortcuts in Steam](#old-shortcuts-in-steam).

Xenia Canary marks every build as experimental, and not every game starts. Whether a game runs, and how well, is up to
Xenia. Its [compatibility list](https://github.com/xenia-canary/game-compatibility/issues) shows what others found.

## What you need

- **Your games**, from your own discs and console. The app takes these kinds:
    - disc images (`.iso`)
    - discs unpacked to a folder with a `default.xex`
    - Xenia's `.zar` archives
    - Games on Demand and Arcade packages, as the console keeps them

    The app never downloads games.
- **Windows 11**. Xenia comes as a `.7z` archive, which Windows 11's own `tar` unpacks. The `tar` of Windows 10
  cannot, and **Install** then says so.
- **Microsoft's Visual C++ runtime**. The app tells you when its files are missing. It then gives the address of
  Microsoft's installer.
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

- **Xenia**, an arrow into a tray, shows **Ready**, **No games** or **Not installed**.
- **Controller**, a gamepad, shows **Controller connected** or **No controller**. The app looks again every few
  seconds.
- **Info**, an *i*, opens on a click. It shows the app's version, with links to Xenia's release notes and to this
  wiki.

The window is black with silver text, whatever theme you choose in the portal.

A game reads the controller that is connected when the game starts. So switch your controller on first.

When the window opens without a controller, a Windows notification says so too. It asks you to switch the controller
on or wake it. A click on it brings the window to the front.

Under the header is a second row of pills. Each pill shows what it is for on top and what it does under it:

- **Games Uninstall**
- **Steam Clean up**, which shows only while Steam has [old shortcuts](#old-shortcuts-in-steam) of this app

Below the pills are two columns. The first column has two short lines, **Xenia:** and **Game folder:**. Their
tooltips say more. The second column shows the **Installed version:** of Xenia. Under it, **Recording** and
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

- **Xenia** says **Not installed. Install it with the Install button.** or **Installed. Uninstall with the
  Uninstall button.** The tooltip says which build you have, or which build **Install** downloads. It also
  says when a newer build is out.
- **Game folder** shows where the app looks for games. These are `Games\XBOX360` in your user folder and a
  removable drive's `Games\XBOX360`. [Where your games go](#where-your-games-go) says more. You never choose or
  browse to a folder. The **i** beside the folders says what goes there. A game may sit up to six folders deep.

The pills do this:

- **Install** downloads Xenia, about 4 MB. The app checks the file against the checksum it holds for that build. Then
  it installs Xenia. When another build is in use, the tooltip and the log say so. **Install** then puts the
  app's own build back in use.
- **Uninstall** removes every installed build of Xenia. Xenia's own folder stays, with its settings,
  saves and installed content. While Xenia runs, the app asks you to close it first.

### Versions

The version box in the header is a pill. A click opens the list of the Xenia builds you installed. A check mark
shows the one in use. Pick another build to put it in use. A game always starts in the build in use.
Every build shares Xenia's own folder, with the settings, saves and installed content.

**Manage versions…** under the list opens the version manager. It has two parts:

- **Installed** lists every build in the app's folder.
    - A check mark shows the one in use.
    - **Tested** marks the build that this version of the app installs.
    - **Use** puts the chosen build in use.
    - **Delete** removes it, but never the one in use.
    - **Add** (**Custom build**) takes a `xenia_canary.exe` of your own. The app does not check that file.
- **Download** lists the newest Canary builds on GitHub.
    - **Refresh** asks GitHub which builds there are.
    - **Download** fetches the chosen build and checks it against the SHA-256 that GitHub publishes for it. The build
      then sits beside the others.
    - **Use** then puts it in use.

To go back to the app's own build, pick it in the version pill's list. You can also press **Xenia Install**. When
the build is still there, Install puts it back in use without a download.

Each build has a folder of its own. A small file named `current` beside the folders names the build in use.

### Where your games go

The app has a folder of its own, `Games\XBOX360` in your user folder. It makes the folder when it opens. You never
choose or browse to a folder. Put your games there, or in folders in it, and they show in the table.

On a USB drive or an SD card, make a folder `Games\XBOX360`. The app looks there too while the drive is in. It
takes every drive that Windows names removable.

### Your games

The table lists every game the app found:

- A **disc image** is a game when it is an XBOX 360 disc. The app looks for the disc's mark where Xenia looks for
  it. The table lists the disc under its file's name.
- An **unpacked disc** is its `default.xex`. The table lists it under its folder's name. The other `.xex` files in
  that folder are its parts. Any other `.xex` is listed under its own name.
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
disc image. The app does not change this setting while Xenia runs.

**Games Uninstall**, the pill above, deletes the chosen game from the disk. A window first lists what it will delete.
Each part has a row, and the row of a file or folder shows its size:

- the game's file or folder
- for a Games on Demand or Arcade title in the console's layout, a row for each part of its title ID folder
- its old shortcut in Steam, when there is one

A title ID folder's parts are the game, its title updates and its add-ons. So you can keep the add-ons.

Every row starts checked. Uncheck what you want to keep, then press **Delete marked**. **Cancel** deletes nothing.
Xenia's content folder stays, with the saves.

The app deletes an unpacked disc, or a package in the console's layout, together with its folder. So it will not
delete such a game in these places:

- at the top of a drive
- loose in the game folder itself
- in a folder that also holds another game

The line under the tabs then says so. Delete such a game by hand.

**Xenia settings**, under the games, opens Xenia's own window. It has Xenia's settings, its profiles and its
installed content. [**More settings**](#more-settings) beside it has the settings Xenia's own window lacks.
[**Start game**](#start-game) starts the chosen game directly.

The **i** under the list says in short what **Start game** and **Screen setting** do.

**Exit Xenia**, the first button under the games, closes Xenia from the app. Use it when the line under the tabs asks
you to close Xenia first. You can click it only while Xenia runs. A click ends Xenia at once, with no question. A game
that is running ends without saving.

#### Old shortcuts in Steam

Earlier versions of the app put games in Steam. [Win Game Loader](loader.md) starts your games now, so the app adds nothing
to Steam anymore. The shortcuts it made before keep working until you take them out.

While Steam has such shortcuts, the line under the tabs says how many, and the pill **Steam Clean up** shows. It asks
first. Then it takes out every shortcut this app made, with its pictures. Your games stay, and so do all other shortcuts
in Steam.

Steam keeps these files in memory. So a running Steam closes for the change and then starts again.

#### Start game

The **Start game** tab, beside **Your games**, is a button. Choose a game in the table and click it. The game starts
directly in Xenia. It starts full screen in the [play mode](#the-play-mode), as [Win Game Loader](loader.md) starts it.

The line under the tabs says **Starting…** until Xenia runs. When Xenia does not run within 30 seconds, the line says
so. Xenia's log under **View logs** then says why. While Xenia already runs, the app starts no second game.

#### Record a game

**Alt+F8** records the game that runs to a video, with its sound, at 30 frames a second. **Alt+F9** records at 60 frames a
second, which takes about twice the processor time. **Alt+F10** stops the recording and saves the video. The keys work
while a game runs in the [play mode](#the-play-mode), also while the app's window is closed. The other game
managers have the same keys. F7 to F11 without Alt stay the game's own keys.

- The video goes to your **Videos** folder, where Windows keeps it.
- Its name is the game's title with the date and the time, such as `Halo 3 07-12-2026 21.14.05.mkv`.
- The sound is what your default sound output plays. Other programs' sound is in the video too.
- The recording stops by itself when the game ends, and the app saves the video.

A notice over the game says when a recording starts or is saved, and what went wrong. The app's log has the same
lines. A recording needs [ffmpeg](#what-you-need). Without it, Alt+F8 says so.

#### Take a screenshot

**Alt+F11** saves a picture of the game in your **Pictures** folder. It gets the same kind of name as a video. The key
works with or without a recording.

**Alt+F7** saves ten pictures in a row, three a second. Their names end in 01 to 10. A notice tells you when the app
has saved the last one.

### More settings

**More settings**, under the games, opens a window with the settings Xenia's own window does not have. The app writes
each one into Xenia's own settings file the moment you change it. That file is `xenia-canary.config.toml` in Xenia's
folder. Xenia reads it when it starts. A game's own settings file in Xenia comes before these.

Everything else is in Xenia's own window, under **Xenia settings** below the games. Xenia sets antialiasing and
scaling in its **Post-processing settings** window. Press **F6** in a game to open it.

- **Picture** holds these settings:
    - **Graphics**: Automatic picks Direct3D 12. Vulkan is the other choice, for a game that shows errors.
    - **Resolution scale**: a multiple of the size of the game's own picture. That size is usually 1280 × 720.
      A higher scale asks much more of the GPU, and breaks some games.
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
Xenia's own default. A value set in Xenia that the app does not offer shows as it is. The app writes nothing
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

- **Export…** writes the selected saved games to one `.zip`. In it, each one is under its game's code. Xenia's own
  notes on a saved game go along with it. You can keep the file or share it.
- **Import…** puts the saved games from such a `.zip` under the first profile. Xenia needs a profile for that. Start
  Xenia once with **Xenia settings** and make one. The app asks before it replaces a saved game that is there
  already.
- **Delete…** deletes the selected saved games after the app asks. A deleted saved game is gone. Export it
  first to keep a copy.

The app imports and deletes nothing while Xenia runs. Close Xenia first.

### View logs

This tab shows everything the app said and did, with the time. The log holds, among other things:

- Xenia installed or removed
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

The same lines are in `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\win-xenia.log`. The file turns over at 1 MB.
The app keeps the three older files. **Clear logs**, the tab beside View logs, empties the file and the View logs
tab. It also removes the three older files. The log holds what the app did, and nothing personal. Every line writes
your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`.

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
- each controller, or a warning that there is none
- whether Steam started the game, and what Steam passed on about controllers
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
counts as a warning.

A game can be ended together with the play mode that logs it. The next start then says so first, with what the event
logs have from the time that game started.

## The play mode

**Start game** and [Win Game Loader](loader.md) do not start Xenia itself. They start the app's own program with
`--play`, which starts Xenia with the game, full screen. An old shortcut in Steam does the same. The play mode shows no
window of the app.

- The play mode starts the Xenia build in use.
- Hold **View**, **LB** and **RB** together for two seconds to close the game. A notice over the game says so.
  Xenia then has ten seconds to close before the app ends it.
- The play mode gives Xenia the folder with its settings and saves, and the file for its log.
- The play mode copies Xenia's log into the emulator log under [View logs](#view-logs).
- When the game starts without a controller, a notice over the game says so for 8 seconds. It goes when a controller
  connects.
- While the game runs, the play mode holds the keys to [record a game](#record-a-game) and
  [take a screenshot](#take-a-screenshot). It lets go of them when the game ends.

## New Xenia builds

Xenia has no stable releases. Xenia Canary publishes a build for almost every change. A build takes its name from
that change, such as `078898c`. Each version of the app holds one build, the one **Install** puts in.

When the window opens, the app asks GitHub for the newest build. When that build came out after the app's build, the
Xenia line's tooltip and the log say so. They give the address of what is new. The app does not install it by itself,
but the [version manager](#versions) can.

## How it works

### Xenia's own folder

Xenia on Windows keeps its settings, saves and installed content beside its program. Each build would then have its
own. So the app starts Xenia with `--storage_root`, Xenia's own option for that folder. Every build then shares
`%LOCALAPPDATA%\bc250-windows-suite\win-xenia\Xenia`.

### Recording

The play mode holds Alt+F7 to Alt+F11 with Windows' `RegisterHotKey`. That needs no administrator. A key that another
program holds stays with that program. The app's log then says which key does nothing. The app finds Xenia's window
by Xenia's process, on any monitor. ffmpeg's `gdigrab` copies its picture with the processor, and `libx264` encodes
it there. So a recording takes no memory of the graphics card.

The sound comes from Windows' own loopback of the default sound output. What ffmpeg says goes to `recording.log`
beside the app's log.

[Recording and screenshots](recording.md) has the keys, what the video holds and how it works, for every game
manager.

### A game that is gone

A game may no longer be there. It was deleted, renamed or moved, or its drive is not in. An old shortcut in Steam then
does not start Xenia. A window says which file is missing and what to do. The window closes by itself after a minute,
so Steam sees the game end.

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
| The old shortcuts in Steam | Steam's `shortcuts.vdf` and `grid` folder, per Steam user |
| The covers an earlier version kept | `%LOCALAPPDATA%\bc250-windows-suite\win-xenia\covers` |

Nothing goes in the registry. The app only reads these things there:

- Steam's folder
- for the emulator log, the board, its BIOS, the processor and the monitors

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
installed content. Your games stay too. Without `--purge`, the app's settings, the covers and all the logs stay.
`--purge` removes them too.

Without the app, Win Game Loader no longer starts your XBOX 360 games. Old shortcuts in Steam no longer start them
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

GPL-3.0-or-later. Xenia is a separate program under its own license (BSD-3-Clause). The app downloads it from
Xenia's own releases.
