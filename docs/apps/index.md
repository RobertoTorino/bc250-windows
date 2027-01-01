<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-view-grid-outline:</span>

# The apps

The portal installs, opens, updates and removes the suite's apps. This page lists them by category, like the portal's
tabs. To learn what the icons stand for, see [App categories](categories.md).

**Sustainable**: the board itself. Test it, tune it, unlock it, cool it and keep it running well.

| App | What it does |
|---|---|
| ![](../assets/apps/check.webp){ .app-icon } [Win Board Test](check.md) | Checks the board and Windows, and writes a report. Most of its tests only read. Tests 41 to 44 load the board, write a file or use the network, and only run when you start them. Always installed. |
| ![](../assets/apps/ssd.webp){ .app-icon } [Win SSD Check](ssd.md) | Shows the health, power cycles and power-on hours of the NVMe drives. |
| ![](../assets/apps/overlay.webp){ .app-icon } [Win System Overlay](overlay.md) | Shows the live system values in a small window that stays on top. They cover CPU, GPU, memory, temperatures, network and disk. |
| ![](../assets/apps/bootloader.webp){ .app-icon } [EFI Bootloader](bootloader.md) | Gives the CPU its frequency steps and idle states, and keeps a log of the last 16 starts. |
| ![](../assets/apps/cores.webp){ .app-icon } [Win Core Unlock](cores.md) | Tells bad CPU cores apart from an unstable core unlock, before you keep the 8-core unlock. |
| ![](../assets/apps/compute.webp){ .app-icon } [Win CU Unlock](compute.md) | Shows which Compute Units of the GPU are on and which are bad. It knows the bad ones from the results file of BC-250 CU Unlock on Bazzite. |
| ![](../assets/apps/vram.webp){ .app-icon } [Win Memory Manager](vram.md) | Shows how the board divides its memory between the GPU and Windows, and changes that split. |

**Graphics**: graphics features for games.

| App | What it does |
|---|---|
| ![](../assets/apps/upscaler.webp){ .app-icon } [Win Upscaler Manager](upscaler.md) | Puts HelixSR into games. HelixSR is an FSR 3.1 drop-in upscaler with DLSS-style networks. |
| ![](../assets/apps/driver.webp){ .app-icon } [Win GPU Driver](driver.md) | Shows whether the GPU runs the suite's driver. It changes the driver's GPU clock, Compute Units (CUs) and fan, and turns its logs on and off. You can also practice a driver install. |
| ![](../assets/apps/benchmark.webp){ .app-icon } [Win Game Benchmark](benchmark.md) | Runs a game's own benchmark six times on Windows and compares its frame rate with Bazzite's. |

**System**: handy tools around the board.

| App | What it does |
|---|---|
| ![](../assets/apps/bios.webp){ .app-icon } [Win BIOS Reader](bios.md) | Shows the BIOS settings as the setup screen does, hidden menus included. It only reads, and works with a stock or a modded BIOS. |
| ![](../assets/apps/quickfix.webp){ .app-icon } [Win Quickfix](quickfix.md) | Gives you small quickfixes for one job each. They install Board Test's optional tools and give PresentMon its access. They also end a frozen game from the controller, and give games a controller they know. Always installed. |
| ![](../assets/apps/settings.webp){ .app-icon } [Win Settings Manager](settings.md) | Turns off parts of Windows that can slow down a game, and programs that start with Windows. It can also put them back. |
| ![](../assets/apps/logwatch.webp){ .app-icon } [Logwatch Manager](logwatch.md) | Keeps the logs of the GPU driver, Windows, the suite's apps and the games on the disk. It searches them all at once. |
| ![](../assets/apps/garbage.webp){ .app-icon } [Win Garbage Remover](garbage.md) | Finds crash dumps, old temporary files, caches and the Recycle Bin, and deletes what you check. |

**Management**: managing what goes with the board.

| App | What it does |
|---|---|
| ![](../assets/apps/password.webp){ .app-icon } [Win Password Manager](password.md) | Makes a random password of 8 or 15 characters and keeps it nowhere. The password has a capital letter, a small letter, a number and a special character. |
| ![](../assets/apps/sftp.webp){ .app-icon } [Win SFTP Manager](sftp.md) | Moves files between this computer and another one over SFTP, and manages the SSH server of a Linux host. |
| ![](../assets/apps/controller.webp){ .app-icon } [Win Controller Manager](controller.md) | Looks after the DualSense and DualSense Edge. It shows the battery and installs firmware updates from the official server over USB. It also handles the Edge's profiles, with a backup. |
| ![](../assets/apps/turing.webp){ .app-icon } [Win Screen Manager](turing.md) | Shows CPU, GPU, memory and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5"). It also shows the time, the date and the weather. You choose the theme and the colors. |
| ![](../assets/apps/webcam.webp){ .app-icon } [Win Webcam Manager](webcam.md) | Makes the PS5 HD Camera (CFI-ZEY1) a webcam. It gives the camera its driver once per USB port. It also loads the camera's firmware and shows its picture. |
| ![](../assets/apps/cec.webp){ .app-icon } [Win CEC Manager](cec.md) | Turns the TV on and off, switches it to the board and sets its volume, over HDMI-CEC. |

**Gaming**: apps for playing.

| App | What it does |
|---|---|
| ![](../assets/apps/xenia.webp){ .app-icon } [Win Xenia Manager](xenia.md) | Plays XBOX 360 games with Xenia Canary. It installs a pinned build and finds your games. |
| ![](../assets/apps/shadps4.webp){ .app-icon } [Win shadPS4 Manager](shadps4.md) | Plays PS4 games with the shadPS4 emulator. It installs the newest nightly, finds your games and unpacks them from .pkg files. |
| ![](../assets/apps/pcsx2.webp){ .app-icon } [Win PCSX2 Manager](pcsx2.md) | Plays PS2 games with PCSX2. It installs a pinned build, takes your PS2 BIOS and finds your games. |
| ![](../assets/apps/ppsspp.webp){ .app-icon } [Win PPSSPP Manager](ppsspp.md) | Plays PSP games with PPSSPP. It installs a pinned release and finds your games. |
| ![](../assets/apps/rpcs3.webp){ .app-icon } [Win RPCS3 Manager](rpcs3.md) | Plays PS3 games with RPCS3. It installs a pinned build and your PS3 firmware, and finds your games. |
| ![](../assets/apps/vita3k.webp){ .app-icon } [Win Vita3K Manager](vita3k.md) | Plays PS Vita games with Vita3K. It installs a pinned build. It also installs your PS Vita firmware and games through Vita3K. |
| ![](../assets/apps/quiz.webp){ .app-icon } [Win PlayStation Quiz](quiz.md) | Gives you a PlayStation quiz against the clock. It keeps your scores and trophies. |
| ![](../assets/apps/datstation.webp){ .app-icon } [Win DatStation](datstation.md) | Shows PlayStation console history, system versions, region codes, user guides and news. |
| ![](../assets/apps/clb.webp){ .app-icon } [Win XB Remote Play](clb.md) | Streams your XBOX (Remote Play) or games from XBOX Cloud Gaming to the board. You sign in with your Microsoft account. |
| ![](../assets/apps/consoles.webp){ .app-icon } [Win PS Remote Play](consoles.md) | Streams your PS4 or PS5 (Remote Play) to the board over your home network. You play with the board's controllers. |
| ![](../assets/apps/kytyps5.webp){ .app-icon } [Win KytyPS5 Manager](kytyps5.md) | Plays PS5 games with the KytyPS5 emulator. It installs a pinned build and finds your games. |
| ![](../assets/apps/loader.webp){ .app-icon } [Win Game Loader](loader.md) | Starts your games directly, without Steam or GOG Galaxy open. It starts PS5, PS4, PS3, PS2, PSP, PS Vita, XBOX 360 and GOG games, and other Windows games. |

The tools for working on the suite are not tiles in the portal. They run from a checkout of the repository. The portal's
Development tab opens [Nexus Dashboard for Windows](../development/dashboard.md), and the dashboard opens them all.

An app that **changes the board** changes how the BC-250 runs. These changes are software-only, and you can undo them.
The portal asks before it installs or opens such an app. Read an app's chapter before you use it.
