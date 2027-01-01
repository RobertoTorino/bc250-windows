<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-f5a524)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platform: BC-250 · Windows](https://img.shields.io/badge/platform-BC--250%20%C2%B7%20Windows-f5a524)

# BC250 Windows Suite

These tools are for the AMD BC-250 running Windows 11. The **[portal](portal)** installs, opens, updates and removes
the suite's apps.

> [!TIP]
> **[Visit the BC250 Windows Suite website](https://robertotorino.github.io/bc250-windows-suite/).** It shows every app,
> the Portal Tour and the download on one page.

**Beta:** The suite is in active development. Features and layout may still change between releases.

## The apps

This list follows the portal's categories.

**Sustainable**: the board itself. Test it, tune it, unlock it, cool it and keep it running well.

- <img src="portal/images/apps/check.webp" width="20" height="20" alt=""/> **[Win Board Test](apps/check)**: Checks the board and Windows, and writes a report. Its tests only read, except four that load the board, write a file or use the network. Always installed.
- <img src="portal/images/apps/ssd.webp" width="20" height="20" alt=""/> **[Win SSD Check](apps/ssd)**: Shows the health, power cycles and power-on hours of the NVMe drives.
- <img src="portal/images/apps/overlay.webp" width="20" height="20" alt=""/> **[Win System Overlay](apps/overlay)**: Shows the live system values in a small window that stays on top. They cover CPU, GPU, memory, temperatures, network and disk.
- <img src="portal/images/apps/bootloader.webp" width="20" height="20" alt=""/> **[EFI Bootloader](apps/bootloader)**: Gives the CPU its frequency steps and idle states, and keeps a log of the last 16 starts.
- <img src="portal/images/apps/cores.webp" width="20" height="20" alt=""/> **[Win Core Unlock](apps/cores)**: Tells bad CPU cores apart from an unstable core unlock, before you keep the 8-core unlock.
- <img src="portal/images/apps/compute.webp" width="20" height="20" alt=""/> **[Win CU Unlock](apps/compute)**: Shows which Compute Units of the GPU are on and which are bad. It knows the bad ones from the results file of BC-250 CU Unlock on Bazzite.
- <img src="portal/images/apps/vram.webp" width="20" height="20" alt=""/> **[Win Memory Manager](apps/vram)**: Shows how the board divides its memory between the GPU and Windows, and changes that split.

**Graphics**: graphics features for games.

- <img src="portal/images/apps/upscaler.webp" width="20" height="20" alt=""/> **[Win Upscaler Manager](apps/upscaler)**: Puts HelixSR into games. HelixSR is an FSR 3.1 drop-in upscaler with DLSS-style networks.
- <img src="portal/images/apps/driver.webp" width="20" height="20" alt=""/> **[Win GPU Driver](apps/driver)**: Shows whether the GPU runs the suite's driver. It changes the driver's GPU clock, Compute Units (CUs) and fan, and turns its logs on and off. You can also practice a driver install.
- <img src="portal/images/apps/benchmark.webp" width="20" height="20" alt=""/> **[Win Game Benchmark](apps/benchmark)**: Runs a game's own benchmark six times on Windows and compares its frame rate with Bazzite's.

**System**: handy tools around the board.

- <img src="portal/images/apps/bios.webp" width="20" height="20" alt=""/> **[Win BIOS Reader](apps/bios)**: Shows the BIOS settings as the setup screen does, hidden menus included. It only reads, and works with a stock or a modded BIOS.
- <img src="portal/images/apps/quickfix.webp" width="20" height="20" alt=""/> **[Win Quickfix](apps/quickfix)**: Small quickfixes for one job each. They install Board Test's optional tools and give PresentMon its access. They also end a frozen game from the controller, and give games a controller they know. Always installed.
- <img src="portal/images/apps/settings.webp" width="20" height="20" alt=""/> **[Win Settings Manager](apps/settings)**: Turns off what can slow down a game, and can put it back. That covers parts of Windows, and programs that start with Windows.
- <img src="portal/images/apps/logwatch.webp" width="20" height="20" alt=""/> **[Logwatch Manager](apps/logwatch)**: Keeps the logs of the GPU driver, Windows, the suite's apps and the games on the disk. It searches them all at once.
- <img src="portal/images/apps/garbage.webp" width="20" height="20" alt=""/> **[Win Garbage Remover](apps/garbage)**: Finds crash dumps, old temporary files, caches and the Recycle Bin, and deletes what you check.

**Management**: managing what goes with the board.

- <img src="portal/images/apps/password.webp" width="20" height="20" alt=""/> **[Win Password Manager](apps/password)**: Makes a random password of 8 or 15 characters and keeps it nowhere. The password has a capital letter, a small letter, a number and a special character.
- <img src="portal/images/apps/sftp.webp" width="20" height="20" alt=""/> **[Win SFTP Manager](apps/sftp)**: Moves files between this computer and another one over SFTP, and manages the SSH server of a Linux host.
- <img src="portal/images/apps/controller.webp" width="20" height="20" alt=""/> **[Win Controller Manager](apps/controller)**: Looks after the DualSense and DualSense Edge. It shows the battery and installs firmware updates from the official server over USB. It also handles the Edge's profiles, with a backup.
- <img src="portal/images/apps/turing.webp" width="20" height="20" alt=""/> **[Win Screen Manager](apps/turing)**: Shows CPU, GPU, memory and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5"). It also shows the time, the date and the weather. You choose the theme and the colors.
- <img src="portal/images/apps/webcam.webp" width="20" height="20" alt=""/> **[Win Webcam Manager](apps/webcam)**: Makes the PS5 HD Camera (CFI-ZEY1) a webcam. It gives the camera its driver once per USB port. It also loads the camera's firmware and shows its picture.
- <img src="portal/images/apps/cec.webp" width="20" height="20" alt=""/> **[Win CEC Manager](apps/cec)**: Turns the TV on and off, switches it to the board and sets its volume, over HDMI-CEC.

**Gaming**: apps for playing.

- <img src="portal/images/apps/xenia.webp" width="20" height="20" alt=""/> **[Win Xenia Manager](apps/xenia)**: Plays XBOX 360 games with Xenia Canary. It installs a pinned build and finds your games.
- <img src="portal/images/apps/shadps4.webp" width="20" height="20" alt=""/> **[Win shadPS4 Manager](apps/shadps4)**: Plays PS4 games with the shadPS4 emulator. It installs the newest nightly, finds your games and unpacks them from .pkg files.
- <img src="portal/images/apps/pcsx2.webp" width="20" height="20" alt=""/> **[Win PCSX2 Manager](apps/pcsx2)**: Plays PS2 games with PCSX2. It installs a pinned build, takes your PS2 BIOS and finds your games.
- <img src="portal/images/apps/ppsspp.webp" width="20" height="20" alt=""/> **[Win PPSSPP Manager](apps/ppsspp)**: Plays PSP games with PPSSPP. It installs a pinned release and finds your games.
- <img src="portal/images/apps/rpcs3.webp" width="20" height="20" alt=""/> **[Win RPCS3 Manager](apps/rpcs3)**: Plays PS3 games with RPCS3. It installs a pinned build and your PS3 firmware, and finds your games.
- <img src="portal/images/apps/vita3k.webp" width="20" height="20" alt=""/> **[Win Vita3K Manager](apps/vita3k)**: Plays PS Vita games with Vita3K. It installs a pinned build. Through Vita3K it installs your PS Vita firmware and games.
- <img src="portal/images/apps/quiz.webp" width="20" height="20" alt=""/> **[Win PlayStation Quiz](apps/quiz)**: A PlayStation quiz against the clock. It keeps your scores and trophies.
- <img src="portal/images/apps/datstation.webp" width="20" height="20" alt=""/> **[Win DatStation](apps/datstation)**: Shows PlayStation console history, system versions, region codes, user guides and news.
- <img src="portal/images/apps/clb.webp" width="20" height="20" alt=""/> **[Win XB Remote Play](apps/clb)**: Streams your XBOX (Remote Play) or games from XBOX Cloud Gaming to the board. You sign in with your Microsoft account.
- <img src="portal/images/apps/consoles.webp" width="20" height="20" alt=""/> **[Win PS Remote Play](apps/consoles)**: Streams your PS4 or PS5 (Remote Play) to the board over your home network. You play with the board's controllers.
- <img src="portal/images/apps/kytyps5.webp" width="20" height="20" alt=""/> **[Win KytyPS5 Manager](apps/kytyps5)**: Plays PS5 games with the KytyPS5 emulator. It installs a pinned build and finds your games.
- <img src="portal/images/apps/loader.webp" width="20" height="20" alt=""/> **[Win Game Loader](apps/loader)**: Starts your games directly, without Steam or GOG Galaxy open. It starts PS5, PS4, PS3, PS2, PSP, PS Vita, XBOX 360 and GOG games, and other Windows games.

## Before Windows starts

**[bc250-acpi-efi](bc250-acpi-efi)** is a small UEFI program that runs before the operating system. It gives the
BC-250's CPU its frequency steps and idle states, without flashing the BIOS.

## Working on the suite

The tools for working on the suite are not portal tiles. They run from a checkout of the repository.
The portal's Development tab opens **[Nexus Dashboard for Windows](dev/dash)**, which opens them all:

- Nexus Release Tool
- Nexus Dependencies for Windows
- Nexus Improvements for Windows
- Nexus Installer Tests
- Nexus Sound Lab
- Nexus TTS
- Nexus Text Check for Windows
- Nexus Website for Windows
- Nexus Remix Studio
- Portal video tour, which records the portal's video tour
- Apps video tour, which records a short video tour of each app you check
- Convert icons, which makes a category's icons from your images

**[The wiki](https://robertotorino.github.io/bc250-windows/)** says how to install and use them.

## License

The suite is licensed under GPL-3.0-or-later ([LICENSE](LICENSE)). Each application retains its own individual license.

AI tools made the icons, which were then refined by hand in Photoshop. AI tools also made the music in the video
tours. The portal's welcome sound comes from Nexus Remix Studio, with a voice from Nexus TTS.

All other sounds were made without AI, such as these:

- the portal's intro sound, which its own code makes from arithmetic alone (`tools/make_portal_sounds.py`)
- the portal's sound on a controller action, made by hand in Audacity
- the music for Win PlayStation Quiz, made by hand in Audacity

All assets are under the license of the folder they are in, like the code beside them.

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

## Suites for other hardware and operating systems

- BC-250 Bazzite: [BC250 Bazzite Suite](https://robertotorino.github.io/bc250-bazzite-suite/)
- PS5 Bazzite: [PS5 Bazzite Suite](https://robertotorino.github.io/ps5-bazzite-suite/)
