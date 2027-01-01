<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Game Loader](../assets/loader/win-loader.webp){ .app-logo }

# Win Game Loader

Win Game Loader starts a Windows game directly, without Steam, GOG Galaxy or another launcher open. The game then has
more of the board's memory. The list holds:

- the GOG games on this PC
- your PS5, PS4, PS3, PS2, PSP, PS Vita and XBOX 360 games
- the programs you add

## Install

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To install it on its own, download `win-loader-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-loader-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-loader-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-loader-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app and keeps the settings and the log |
| `--uninstall --purge` | Also removes the settings and the log |

## Start a game

1. Choose a game with the mouse, the arrow keys or a controller.
2. Click it, or press **Enter** or **A**. The window minimizes and the game starts.
3. Quit the game in its own menu. The window comes back.

To pause a game that runs, click it again, or press **Enter** or **A** again. Do the same once more to let it go on.
Right-click a game to stop it. The app asks first. One game runs at a time.

## Before a game starts

The app looks for programs that the game can do without. It asks when it finds one of these:

- an open web browser
- Steam, GOG Galaxy, the Epic Games Launcher or another launcher that is open
- Everything, the file search, when it runs as a service
- an updater of Brave, Edge, Google or OneDrive on this PC

The list then also has every other open program that has a window and uses 200 MB or more. Such a program starts
unchecked, because it may hold work you did not save.

| Button | What it does |
|---|---|
| Close and play | Closes the checked programs, then starts the game. The app remembers what you checked. It has the accent color while a checked row needs an administrator. |
| Just play | Starts the game and closes nothing |
| Cancel | Starts nothing |

The app closes a program as the program's own close button does. The program can still ask to save. Some launchers only
hide. The app ends such a launcher after 5 seconds. It waits up to 15 seconds for the programs to close, then the game
starts. The list never has the program that started Win Game Loader.

Everything and the updaters start unchecked. When you check one, Windows asks for an administrator before each game. They
come back when the game ends. The updaters also come back when Windows restarts during a game. Your browsers then keep
getting their security updates.

**Ask before a game starts** in the ☰ menu turns the question off. The app then closes nothing.

## The window

The window fills the screen. The line under the title shows the load, the temperatures, the memory and the time.

The top right shows a battery for each connected device that has one, such as a DualSense controller, a mouse, a
keyboard or a headset. The level is under the battery. Point at a battery to see the device's name.

Each game is a square with its picture. Eight squares fill a row, and a wide window fits more. A game without a
picture shows its title. The line under the games names the chosen game and where it comes from. It also says when the
game runs or is paused, or why it cannot start.

| Symbol | What it does |
|---|---|
| Play | Starts the chosen game |
| Pause | Holds the chosen game where it is. Choose **Pause** again to go on. |
| Stop | Asks, then ends the chosen game at once. You lose what the game did not save. |
| Add | Adds a game that is not in the list |
| Remove | Takes an added game off the list. Its files stay. |
| Refresh | Reads the games again |
| Info | Says what the app does |
| Log | Opens the log of the last games. For a PS5, PS4, PS3, PS2, PSP, PS Vita or XBOX 360 game, it opens the emulator log of the game's manager. |
| Exit | Closes the app. When a game runs, it asks first. It then ends that game without saving. |
| Portal | Brings the portal to the front, or starts it. Win Game Loader stays open. The symbol shows only when the portal is installed. |
| ☰ | Opens the settings: full screen or a window, the question before a game, and the wiki |
| Minimize | Hides the window |
| Close | Closes the app. A game that runs goes on. |

A symbol that can do nothing now is gray. Quit in the game's own menu when you can, because **Stop** and **Exit** do not
save.

| Controller | Keyboard | What it does |
|---|---|---|
| D-pad or left stick | Arrow keys | Moves to another game or symbol |
| A | Enter | Starts the game, pauses it or lets it go on |
| Y | | Stops the chosen game, after a question |
| PS and Options, held for a second | | Pauses the game or lets it go on, also while you play |
| ☰ | | Opens the settings |
| B | Esc | Closes the app |

The window reads nothing while another window has the focus. It watches only a game that it just started. A small helper
of the app waits for **PS** and **Options** until the game ends.

The game itself sees the two buttons too. A paused game keeps its memory. An online game can lose its connection during
a pause.

When a game starts without a controller, a notice over the game says so for 8 seconds. It goes away sooner when a
controller connects.

A paused game looks frozen. Hold **PS** and **Options** again to go on. To end a game that is really frozen, use
[Rescue](quickfix.md#rescue).

## Record a game and take screenshots

Five keys record the game and take screenshots. They work while a game runs that Win Game Loader started itself, such as
a GOG game or a program you added. They also work while the app's window is closed.

| Key | What it does |
|---|---|
| Alt+F8 | Records the game to a video, with its sound, at 30 frames a second |
| Alt+F9 | Records at 60 frames a second, which takes about twice the processor time |
| Alt+F10 | Stops the recording and saves the video |
| Alt+F11 | Saves a screenshot |
| Alt+F7 | Saves ten screenshots in a row, three a second |

A video goes to your **Videos** folder and a screenshot to your **Pictures** folder. A notice over the game says what
the app saved, or what went wrong. The keys need **ffmpeg**. Install it with `winget install --id Gyan.FFmpeg`.

A game of an emulator has the same keys from its manager. [Recording and screenshots](recording.md) has the details.

## A GOG game

The app reads where GOG installed the game and which program is the game itself. Some games have a launcher of their
own, such as Cyberpunk 2077. The app skips that launcher. The app changes nothing in GOG's files.

The app does not sync GOG's cloud saves. Start the game in GOG Galaxy when you want to sync them.

## A PS5 game

The app lists the PS5 games in `Games\PS5` in your user folder, and in `Games\PS5` on a USB drive or an SD card. Each game
has a folder of its own there. Choose **Refresh** after you add one.

[Win KytyPS5 Manager](kytyps5.md) plays the game, without its window. Install the manager first, and then KytyPS5 in the
manager. When one of the two is missing, the line under the games says so. The manager also keeps the saves and the
**Screen setting** of each game. That setting is full screen or a window. A game starts here with that setting too.

KytyPS5 is early work, so not every game starts.

In the game, hold **View**, **LB** and **RB** for 2 seconds to quit.

## A PS4 game

The app lists the PS4 games in `Games\PS4` in your user folder, and in `Games\PS4` on a USB drive or an SD card. Each game
has a folder of its own there. Choose **Refresh** after you add one.

[Win shadPS4 Manager](shadps4.md) plays the game, without its window. Install the manager first, and then shadPS4 in the
manager. When one of the two is missing, the line under the games says so. The manager also unpacks packages, and keeps the
saves and the settings.

In the game, hold **View**, **LB** and **RB** for 2 seconds to quit.

## A PS3 game

The app lists the disc games in `Games\PS3` in your user folder, and in `Games\PS3` on a USB drive or an SD card. It also
lists the games that you installed in RPCS3 from a package, and the disc games that RPCS3 knows. The square shows the
game's title, because the game's own picture is small and wide. Choose **Refresh** after you add a game.

[Win RPCS3 Manager](rpcs3.md) plays the game, without its window. Install the manager first, and then RPCS3 in the manager.
RPCS3 also needs the firmware of the PS3. Put it in `Games\PS3\Firmware` and open the manager once. When one of the three
is missing, the line under the games says so. It also says when a disc game has no good `PS3_DISC.SFB`, because RPCS3
does not start it then. The manager also installs packages, and keeps the saves and the settings.

In the game, hold **View**, **LB** and **RB** for 2 seconds to quit.

## A PS2 game

The app lists the PS2 games in `Games\PS2` in your user folder, and in `Games\PS2` on a USB drive or an SD card. A game is
an ISO image, or a compressed CHD, CSO, ZSO or GZ file. The square shows the game's title. Choose **Refresh** after you
add a game.

[Win PCSX2 Manager](pcsx2.md) plays the game, without its window. Install the manager first, and then PCSX2 in the manager.
PCSX2 also needs the BIOS of your own PS2. Put it in `Games\PS2\BIOS` and open the manager once. When one of the three is
missing, the line under the games says so. The manager also keeps the memory cards and the settings.

In the game, hold **View**, **LB** and **RB** for 2 seconds to quit.

## A PSP game

The app lists the PSP games in `Games\PSP` in your user folder, and in `Games\PSP` on a USB drive or an SD card. It also
lists the games on PPSSPP's own memory stick. A game is an ISO, CSO or CHD image, or a folder with the file `EBOOT.PBP`.
The square shows the game's title, because the game's own picture is small and wide. Choose **Refresh** after you add a
game.

[Win PPSSPP Manager](ppsspp.md) plays the game, without its window. Install the manager first, and then PPSSPP in the
manager. When one of the two is missing, the line under the games says so. The manager also keeps the saves and the
settings.

In the game, hold **View**, **LB** and **RB** for 2 seconds to quit.

## A PS Vita game

The app lists the PS Vita games that you installed in Vita3K, with their own picture. Vita3K starts no other games.
First install the game with [Win Vita3K Manager](vita3k.md). Then choose **Refresh** here.

The manager also plays the game, without its window. When the manager or Vita3K is missing, the line under the games says
so. Most games need the firmware of the PS Vita as well. The app does not check that. The manager shows whether the
firmware is installed. The manager also keeps the saves and the settings.

In the game, hold **View**, **LB** and **RB** for 2 seconds to quit.

## An XBOX 360 game

The app lists the XBOX 360 games in `Games\XBOX360` in your user folder, and in `Games\XBOX360` on a USB drive or an SD
card. [Win Xenia Manager](xenia.md#what-you-need) lists the kinds of games. The square shows the game's title. Choose
**Refresh** after you add a game.

[Win Xenia Manager](xenia.md) plays the game, without its window. Install the manager first, and then Xenia in the manager.
When one of the two is missing, the line under the games says so. The manager also keeps the saves and the settings.

In the game, hold **View**, **LB** and **RB** for 2 seconds to quit.

## A game you add

**Add** asks for the game's program and a name. A game that needs Steam or the Epic Games Launcher may open that
launcher, or may not start. **Remove** takes the game off the list. It deletes no files.

## When a game does not start

Choose **Log**. It shows what the game ran on and how it ended. A game that you ended with **Stop** shows exit code 1.
The log also has what Windows' event logs say about that time, such as:

- a display driver that stopped
- memory that ran out
- a crash of the game

The app's own log says when you played, paused, stopped, added or removed a game. It also says how each game ended, or why
it did not start. [Logwatch Manager](logwatch.md) reads both logs.

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-loader\app\` | The program, `Win-Game-Loader.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-loader\emulator.log` | The log of the games |
| `%LOCALAPPDATA%\bc250-windows-suite\win-loader\win-loader.log` | The log of the app |
| `%LOCALAPPDATA%\bc250-windows-suite\win-loader\recording.log` | What `ffmpeg` said during the last recording |
| `%APPDATA%\bc250-windows-suite\win-loader.ini` | The settings, with the games you added |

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

GPL-3.0-or-later. The emulators are separate programs under their own licenses:

- KytyPS5: GPL-2.0
- shadPS4: GPL-2.0
- RPCS3: GPL-2.0
- PCSX2: GPL-3.0
- PPSSPP: GPL-2.0-or-later
- Vita3K: GPL-2.0
- Xenia: BSD-3-Clause
