<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-view-grid-outline:</span>

# The apps

The portal installs, opens, updates and removes the suite's apps. They are listed by category, as the portal's tabs
list them. What the icons stand for is in [App categories](categories.md).

**Sustainable**: the board itself: test it, tune it, unlock it, cool it, and keep it running well.

| App | What it does |
|---|---|
| ![](../assets/apps/check.webp){ .app-icon } [Win Board Test](check.md) | Read-only diagnostics of the board. Always installed. |
| ![](../assets/apps/ssd.webp){ .app-icon } [Win SSD Check](ssd.md) | The health, power cycles and power-on hours of the NVMe drives. |
| ![](../assets/apps/overlay.webp){ .app-icon } [Win System Overlay](overlay.md) | A small always-on-top window with the live system values: CPU, GPU, memory, temperatures, network and disk. |
| ![](../assets/apps/bootloader.webp){ .app-icon } [EFI Bootloader](bootloader.md) | Gives the CPU its frequency steps and idle states, and keeps a log of the last 16 starts. |
| ![](../assets/apps/cores.webp){ .app-icon } [Win Core Unlock](cores.md) | Tells bad CPU cores apart from an unstable core unlock, before you keep the 8-core unlock. |
| ![](../assets/apps/compute.webp){ .app-icon } [Win CU Unlock](compute.md) | Shows which Compute Units of the GPU are on and which are bad, from the results of BC-250 CU Unlock. |
| ![](../assets/apps/vram.webp){ .app-icon } [Win Memory Manager](vram.md) | Shows how the board divides its memory between the GPU and Windows, and changes that split. |

**Graphics**: graphics features for games.

| App | What it does |
|---|---|
| ![](../assets/apps/upscaler.webp){ .app-icon } [Win Upscaler Manager](upscaler.md) | Deploy HelixSR (FSR 3.1 drop-in upscaler with DLSS-style networks) into games. |
| ![](../assets/apps/driver.webp){ .app-icon } [Win GPU Driver](driver.md) | Shows whether the GPU runs the suite's driver, changes its GPU clock, CUs and fan, turns its logs on and off, and practices its install. |
| ![](../assets/apps/benchmark.webp){ .app-icon } [Win Game Benchmark](benchmark.md) | Runs a game's own benchmark six times on Windows and compares its frame rate with Bazzite's. |

**System**: handy tools around the board.

| App | What it does |
|---|---|
| ![](../assets/apps/bios.webp){ .app-icon } [Win BIOS Reader](bios.md) | The BIOS settings as the setup screen shows them, hidden menus included. Stock or modded BIOS. Read-only. |
| ![](../assets/apps/quickfix.webp){ .app-icon } [Win Quickfix](quickfix.md) | Small quickfixes for one job each. They install Board Test's optional tools, give PresentMon its access, and end a frozen game from the controller. Always installed. |
| ![](../assets/apps/settings.webp){ .app-icon } [Win Settings Manager](settings.md) | Turns off parts of Windows that a game does not need, and puts them back. |
| ![](../assets/apps/logwatch.webp){ .app-icon } [Logwatch Manager](logwatch.md) | Keeps the logs of the driver, Windows, the apps and the games on the disk, and searches them at once. |
| ![](../assets/apps/garbage.webp){ .app-icon } [Win Garbage Remover](garbage.md) | Finds crash dumps, old temporary files, caches and the Recycle Bin, and deletes what you check. |

**Management**: managing what goes with the board.

| App | What it does |
|---|---|
| ![](../assets/apps/password.webp){ .app-icon } [Win Password Manager](password.md) | Makes a random password of 8 or 15 characters, with a capital letter, a small letter, a number and a special character. It keeps the password nowhere. |
| ![](../assets/apps/sftp.webp){ .app-icon } [Win SFTP Manager](sftp.md) | Moves files between this computer and another one over SFTP, and manages the SSH server of a Linux host. |
| ![](../assets/apps/controller.webp){ .app-icon } [Win Controller Manager](controller.md) | The DualSense and DualSense Edge. It shows the battery and installs firmware updates from the official server over USB. It also handles the Edge's profiles, with a backup. |
| ![](../assets/apps/turing.webp){ .app-icon } [Win Screen Manager](turing.md) | CPU, GPU, memory and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5"), with the time, the date and the weather, in your own theme and colors. |
| ![](../assets/apps/webcam.webp){ .app-icon } [Win Webcam Manager](webcam.md) | The PS5 HD Camera (CFI-ZEY1) as a webcam. It gives the camera its driver once, loads its firmware and shows its picture. |
| ![](../assets/apps/cec.webp){ .app-icon } [Win CEC Manager](cec.md) | Turn the TV on and off, switch it to the board and set its volume, over HDMI-CEC. |

**Gaming**: apps for playing.

| App | What it does |
|---|---|
| ![](../assets/apps/xenia.webp){ .app-icon } [Win Xenia Manager](xenia.md) | Plays XBOX 360 games with Xenia Canary. It installs a pinned build and finds your games. |
| ![](../assets/apps/shadps4.webp){ .app-icon } [Win shadPS4 Manager](shadps4.md) | Plays PS4 games with the shadPS4 emulator. It installs the newest nightly, finds your games and unpacks them from .pkg files. |
| ![](../assets/apps/pcsx2.webp){ .app-icon } [Win PCSX2 Manager](pcsx2.md) | Plays PS2 games with PCSX2. It installs a pinned build, takes your PS2 BIOS and finds your games. |
| ![](../assets/apps/ppsspp.webp){ .app-icon } [Win PPSSPP Manager](ppsspp.md) | Plays PSP games with PPSSPP. It installs a pinned release and finds your games. |
| ![](../assets/apps/rpcs3.webp){ .app-icon } [Win RPCS3 Manager](rpcs3.md) | Plays PS3 games with RPCS3. It installs a pinned build and your PS3 firmware, and finds your games. |
| ![](../assets/apps/vita3k.webp){ .app-icon } [Win Vita3K Manager](vita3k.md) | Plays PS Vita games with Vita3K. It installs a pinned build, and installs your PS Vita firmware and games through it. |
| ![](../assets/apps/quiz.webp){ .app-icon } [Win PlayStation Quiz](quiz.md) | Play a PlayStation quiz against the clock, and keep your scores and trophies. |
| ![](../assets/apps/datstation.webp){ .app-icon } [Win DatStation](datstation.md) | PlayStation console history, system versions, region codes, user guides and news. |
| ![](../assets/apps/clb.webp){ .app-icon } [Win XB Remote Play](clb.md) | Stream your XBOX (Remote Play) or games from XBOX Cloud Gaming to the board, signed in with your Microsoft account. |
| ![](../assets/apps/consoles.webp){ .app-icon } [Win PS Remote Play](consoles.md) | Stream your PS4 or PS5 (Remote Play) to the board over your home network, with the board's controllers. |
| ![](../assets/apps/kytyps5.webp){ .app-icon } [Win KytyPS5 Manager](kytyps5.md) | Plays PS5 games with the KytyPS5 emulator. It installs a pinned build and finds your games. |
| ![](../assets/apps/loader.webp){ .app-icon } [Win Game Loader](loader.md) | Starts your PS5, PS4, PS3, PS2, PSP, PS Vita, XBOX 360 and GOG games and other Windows games directly, without Steam or GOG Galaxy open. |

The tools for working on the suite run from a checkout of the repository and are not portal tiles. The portal's
Development tab opens [Nexus Dashboard for Windows](../development/dashboard.md). The dashboard opens them all.

An app that **changes the board** changes how the BC-250 runs. Such an app is software-only and can be undone. The
portal asks before it installs or opens one. Read an app's chapter before you use it.