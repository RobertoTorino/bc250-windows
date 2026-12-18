<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Game Benchmark](../assets/benchmark/win-game-benchmark.webp){ .app-logo }

# Win Game Benchmark

Runs a game's own benchmark five times on Windows and compares its frame rate with Bazzite's.

## Install

Install it from the portal, on the **Graphics** tab. The portal also updates and removes it.

To install it on its own, download `win-benchmark-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-benchmark-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-benchmark-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-benchmark-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app and keeps the settings and the log |
| `--uninstall --purge` | Also removes the settings and the log |

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark\app\` | The program, `Win-Game-Benchmark.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark\win-game-benchmark.log` | The log |
| `%APPDATA%\bc250-windows-suite\win-game-benchmark.ini` | The settings |

## The window

Three tabs sit under the title: Compare, Logs and Run. The Game pill chooses the game of all three tabs.

### Run

Run plays a game's own benchmark five times, with nobody at the keys. The first run warms the game up and does not
count. The other four count.

Run knows two games: Shadow of the Tomb Raider and Cyberpunk 2077. Before the series, the app writes the agreed
settings. Shadow of the Tomb Raider's go into the game's key in the registry. Cyberpunk 2077's go into its settings
file. They are the same values as BC-250 Game Benchmark writes on Bazzite. Steam starts the game, and the app presses
the keys to the benchmark.

- **Start** starts the series. Steam must be running, and you must have started the game once.
- **Stop** ends the series after the run that is going on.

A series that stops ends there. The next Start begins a new one, with its warm-up.

The app writes every step of a series to `steps.log`, with its time. The file is in the folder
`%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark-runs`. It holds each key the app sends and each wait. It also
holds each run the game begins and ends, and why a series stopped. Before each round of keys, it says whether the
game's window was minimized and gives the window's size.

The Board table shows what the series runs on:

| Row | What it shows |
|---|---|
| Cores | The processor's cores and threads |
| CUs | A dash: Windows does not show them |
| GPU clock limit | A dash: Windows does not show it |
| Memory split | The memory the GPU driver reports |
| CPU clock limit | The processor's limit in the power plan, its clock and the plan's name |
| Windows | The version and build |
| GPU driver | The driver's version |
| Update waiting | Whether an update waits for a restart |

The app checks the board before every run. A series stops when a row changes. It does not start while an update waits
for a restart.

PresentMon records the game's frames during every run, as MangoHud does on Bazzite. So both boards run a recorder beside
the game. Win Quickfix's tools install PresentMon. Win Quickfix's quickfix **Performance Log Users** gives PresentMon the right
to record without an administrator.

At the game's main menu, PresentMon records for 3 seconds first. A series stops before the first run in these cases:

- PresentMon is not installed.
- PresentMon may not record. Turn on **Performance Log Users** in Win Quickfix, then sign out and in again.
- PresentMon recorded no frames of the game.

After the warm-up, a series stops when PresentMon recorded fewer than 100 frames of it. No run counts then.

A run counts only with the agreed settings. The app reads them from the game's results file.

The GPU's power, clock and temperature of each run come from the board's GPU driver tool, `bc250kmd_cli.exe`. The app
asks it once a second during a run. The power is the graphics part, as MangoHud shows it on Bazzite. The whole chip's
power is not used. The temperature is the graphics temperature, which Bazzite shows as the edge sensor. After the warm-up, a series stops when the tool gave no power, clock or temperature.

### Compare

Compare shows the runs of both systems side by side. The Windows runs are the series' own. **Add** copies the Bazzite
runs from a folder, such as a USB stick with BC-250 Game Benchmark's runs. **Save** writes the comparison as one web
page.

### Logs

Logs lists every run of both systems. Uncheck a run to leave it out of Compare.

- **View** shows a run's frame times, and sets the part that counts. The file stays unchanged.
- **Edit** opens the file.
- **Delete** asks which runs to keep first.
- **Folder** opens the folder with the runs.

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark-runs\` | The runs of the series |
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark-bazzite-logs\` | The Bazzite runs that Add copied |
| `%LOCALAPPDATA%\bc250-windows-suite\win-game-benchmark-presentmon\` | PresentMon's logs, one of the main menu and one per run, and the GPU's readings of each run |

The folders stay when you remove the app.
