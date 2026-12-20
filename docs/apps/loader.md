<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Game Loader](../assets/loader/win-loader.webp){ .app-logo }

# Win Game Loader

Win Game Loader starts a Windows game directly, without Steam, GOG Galaxy or another launcher open. The game then has
more of the board's memory. The list holds the GOG games on this PC and the programs you add.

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

The same click, or **Enter** or **A**, pauses a game that runs and lets it go on.

## Before a game starts

The app looks for programs that the game can do without. It asks when one of these is open:

- a web browser
- Steam, GOG Galaxy, the Epic Games Launcher or another launcher
- Nexus Flight Recorder
- Everything, the file search, as a service
- an updater of Brave, Edge, Google or OneDrive on this PC

The list then also has every other open program with a window that uses 200 MB or more. Such a program starts unchecked,
because it may hold work you did not save.

| Button | What it does |
|---|---|
| Close and play | Closes the checked programs, then starts the game. The app remembers what you checked. |
| Just play | Starts the game and closes nothing |
| Cancel | Starts nothing |

The app closes a program as its own close button does. The program can still ask to save. A launcher that only hides
is ended after 5 seconds. The app waits up to 15 seconds, then the game starts. It never lists the program it was started
from.

Nexus Flight Recorder stops only for the game, and starts again when the game ends. There is no recording of a crash
during that game. A recorder that Windows started before you signed in is left alone.

Everything and the updaters start unchecked. When you check one, Windows asks for an administrator before each game. They
come back when the game ends. The updaters also come back when Windows restarts during a game, so your browsers keep getting
their security updates.

**Ask before a game starts** in the ☰ menu turns the question off. The app then closes nothing.

## The window

The window fills the screen. The line under the title shows the load, the temperatures, the memory and the time.

| Symbol | What it does |
|---|---|
| Play | Starts the chosen game |
| Pause | Holds the chosen game where it is. Choose it again to go on. |
| Stop | Asks, then ends the chosen game at once. What it did not save is lost. |
| Add | Adds a game that is not in the list |
| Remove | Takes an added game off the list. Its files stay. |
| Refresh | Reads the games again |
| Info | Says what the app does |
| Log | Opens the log of the last games |
| Exit | Closes the app. It asks first when a game runs, and ends that game without saving. |
| ☰ | Opens the settings: full screen or a window, the question before a game, and the wiki |
| Minimize | Hides the window |
| Close | Closes the app. A game that runs goes on. |

A symbol that can do nothing now is gray. Use the game's own menu to quit when you can, because **Stop** and **Exit** do
not save.

| Controller | Keyboard | What it does |
|---|---|---|
| D-pad or left stick | Arrow keys | Moves to another game or symbol |
| A | Enter | Starts the game, pauses it or lets it go on |
| Y | | Stops the chosen game, after a question |
| PS and Options, for a second | | Pauses the game or lets it go on, also while you play |
| ☰ | | Opens the settings |
| B | Esc | Closes the app |

The window reads nothing while another window has the focus. It watches only a game that it just started. A small helper
of the app waits for **PS** and **Options** until the game ends.

A paused game looks frozen. Hold **PS** and **Options** again to go on. To end a game that is really frozen, use
[Rescue](quickfix.md#rescue).

## A GOG game

The app reads where GOG installed the game and which program is the game itself. It skips a launcher of the game, such as
the one of Cyberpunk 2077. It changes nothing in GOG's files.

GOG's cloud saves are not synced. Start the game in GOG Galaxy when you want to sync them.

## A game you add

**Add** asks for the game's program and a name. A game that needs Steam or the Epic Games Launcher may open that
launcher, or may not start. **Remove** takes the game off the list. It deletes no files.

## When a game does not start

Choose **Log**. It shows what the game ran on and how it ended. It also has what Windows' event logs say about that time,
such as a display driver that stopped, memory that ran out or a crash of the game. A game that you ended with **Stop** shows
exit code 1.

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-loader\app\` | The program, `Win-Game-Loader.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-loader\emulator.log` | The log of the games |
| `%LOCALAPPDATA%\bc250-windows-suite\win-loader\win-loader.log` | The log of the app |
| `%APPDATA%\bc250-windows-suite\win-loader.ini` | The settings, with the games you added |