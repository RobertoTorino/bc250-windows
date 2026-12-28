<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-f5a524)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platform: BC-250 · Windows](https://img.shields.io/badge/platform-BC--250%20%C2%B7%20Windows-f5a524)

# BC250 Windows Suite

These tools are for the AMD BC-250 running Windows 11. The **[portal](portal)** installs, opens, updates and removes
the suite's apps.

**Beta:** The suite is in active development. Features and layout may still change between releases.

## The apps

This list follows the portal's categories.

**Sustainable**: the board itself. Test it, tune it, unlock it, cool it and keep it running well.

- <img src="portal/images/apps/check.webp" width="20" height="20" alt=""/> **[Win Board Test](apps/check)**: Read-only diagnostics of the board. Always installed.
- <img src="portal/images/apps/ssd.webp" width="20" height="20" alt=""/> **[Win SSD Check](apps/ssd)**: The health, power cycles and power-on hours of the NVMe drives.
- <img src="portal/images/apps/overlay.webp" width="20" height="20" alt=""/> **[Win System Overlay](apps/overlay)**: A small always-on-top window with the live system values: CPU, GPU, memory, temperatures, network and disk.
- <img src="portal/images/apps/bootloader.webp" width="20" height="20" alt=""/> **[EFI Bootloader](apps/bootloader)**: Gives the CPU its frequency steps and idle states, and keeps a log of the last 16 starts.
- <img src="portal/images/apps/cores.webp" width="20" height="20" alt=""/> **[Win Core Unlock](apps/cores)**: Tells bad CPU cores apart from an unstable core unlock, before you keep the 8-core unlock.

**Graphics**: graphics features for games.

- <img src="portal/images/apps/upscaler.webp" width="20" height="20" alt=""/> **[Win Upscaler Manager](apps/upscaler)**: Deploy HelixSR into games. HelixSR is an FSR 3.1 drop-in upscaler with DLSS-style networks.
- <img src="portal/images/apps/driver.webp" width="20" height="20" alt=""/> **[Win GPU Driver](apps/driver)**: Shows whether the GPU runs the suite's driver, and practices its install, restore points, backups and restarts.
- <img src="portal/images/apps/benchmark.webp" width="20" height="20" alt=""/> **[Win Game Benchmark](apps/benchmark)**: Runs a game's own benchmark five times on Windows and compares its frame rate with Bazzite's.

**System**: handy tools around the board.

- <img src="portal/images/apps/bios.webp" width="20" height="20" alt=""/> **[Win BIOS Reader](apps/bios)**: The BIOS settings as the setup screen shows them, hidden menus included. Stock or modded BIOS. Read-only.
- <img src="portal/images/apps/quickfix.webp" width="20" height="20" alt=""/> **[Win Quickfix](apps/quickfix)**: Small quickfixes for one job each. They install Board Test's optional tools, give PresentMon its access, and end a frozen game from the controller. Always installed.
- <img src="portal/images/apps/settings.webp" width="20" height="20" alt=""/> **[Win Settings Manager](apps/settings)**: Turns off parts of Windows that a game does not need, and puts them back.
- <img src="portal/images/apps/logwatch.webp" width="20" height="20" alt=""/> **[Logwatch Manager](apps/logwatch)**: Keeps the logs of the driver, Windows, the apps and the games on the disk, and searches them at once.

**Management**: managing what goes with the board.

- <img src="portal/images/apps/password.webp" width="20" height="20" alt=""/> **[Win Password Manager](apps/password)**: Makes a random password of 8 or 15 characters, with a capital letter, a small letter, a number and a special character. It keeps the password nowhere.
- <img src="portal/images/apps/sftp.webp" width="20" height="20" alt=""/> **[Win SFTP Manager](apps/sftp)**: Moves files between this computer and another one over SFTP, and manages the SSH server of a Linux host.
- <img src="portal/images/apps/controller.webp" width="20" height="20" alt=""/> **[Win Controller Manager](apps/controller)**: The DualSense and DualSense Edge. It shows the battery and installs firmware updates from the official server over USB. It also handles the Edge's profiles, with a backup.
- <img src="portal/images/apps/turing.webp" width="20" height="20" alt=""/> **[Win Screen Manager](apps/turing)**: CPU, GPU, memory and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5"), with the time, the date and the weather, in your own theme and colors.
- <img src="portal/images/apps/webcam.webp" width="20" height="20" alt=""/> **[Win Webcam Manager](apps/webcam)**: The PS5 HD Camera (CFI-ZEY1) as a webcam. It gives the camera its driver once, loads its firmware and shows its picture.

**Gaming**: apps for playing.

- <img src="portal/images/apps/xenia.webp" width="20" height="20" alt=""/> **[Win Xenia Manager](apps/xenia)**: Plays XBOX 360 games with Xenia Canary. It installs a pinned build and finds your games.
- <img src="portal/images/apps/shadps4.webp" width="20" height="20" alt=""/> **[Win shadPS4 Manager](apps/shadps4)**: Plays PS4 games with the shadPS4 emulator. It installs the newest nightly, finds your games and unpacks them from .pkg files.
- <img src="portal/images/apps/pcsx2.webp" width="20" height="20" alt=""/> **[Win PCSX2 Manager](apps/pcsx2)**: Plays PS2 games with PCSX2. It installs a pinned build, takes your PS2 BIOS and finds your games.
- <img src="portal/images/apps/ppsspp.webp" width="20" height="20" alt=""/> **[Win PPSSPP Manager](apps/ppsspp)**: Plays PSP games with PPSSPP. It installs a pinned release and finds your games.
- <img src="portal/images/apps/rpcs3.webp" width="20" height="20" alt=""/> **[Win RPCS3 Manager](apps/rpcs3)**: Plays PS3 games with RPCS3. It installs a pinned build and your PS3 firmware, and finds your games.
- <img src="portal/images/apps/vita3k.webp" width="20" height="20" alt=""/> **[Win Vita3K Manager](apps/vita3k)**: Plays PS Vita games with Vita3K. It installs a pinned build, and installs your PS Vita firmware and games through it.
- <img src="portal/images/apps/quiz.webp" width="20" height="20" alt=""/> **[Win PlayStation Quiz](apps/quiz)**: Play a PlayStation quiz against the clock, and keep your scores and trophies.
- <img src="portal/images/apps/datstation.webp" width="20" height="20" alt=""/> **[Win DatStation](apps/datstation)**: PlayStation console history, system versions, region codes, user guides and news.
- <img src="portal/images/apps/clb.webp" width="20" height="20" alt=""/> **[Win XB Remote Play](apps/clb)**: Stream your XBOX (Remote Play) or games from XBOX Cloud Gaming to the board, signed in with your Microsoft account.
- <img src="portal/images/apps/consoles.webp" width="20" height="20" alt=""/> **[Win PS Remote Play](apps/consoles)**: Stream your PS4 or PS5 (Remote Play) to the board over your home network, with the board's controllers.
- <img src="portal/images/apps/kytyps5.webp" width="20" height="20" alt=""/> **[Win KytyPS5 Manager](apps/kytyps5)**: Plays PS5 games with the KytyPS5 emulator. It installs a pinned build and finds your games.
- <img src="portal/images/apps/loader.webp" width="20" height="20" alt=""/> **[Win Game Loader](apps/loader)**: Starts your PS5, PS4, PS3, PS2, PSP, PS Vita, XBOX 360 and GOG games and other Windows games directly, without Steam or GOG Galaxy open.

## Before Windows starts

**[bc250-acpi-efi](bc250-acpi-efi)** is a small UEFI program that runs before the operating system. It gives the
BC-250's CPU its frequency steps and idle states, without flashing the BIOS.

## Working on the suite

The tools for working on the suite are not portal tiles. They run from a checkout of the repository.
The portal's Development tab opens **[Nexus Dashboard for Windows](dev/dash)**, which opens them all:

- Nexus Release Tool
- Nexus Dependencies for Windows
- Nexus Garbage Remover for Windows
- Nexus Improvements for Windows
- Nexus Installer Tests
- Nexus Sound Lab
- Nexus TTS
- Nexus Text Check for Windows
- Nexus Website for Windows
- Nexus Remix Studio
- the icons

**[The wiki](https://robertotorino.github.io/bc250-windows/)** says how to install and use them.

## License

The suite is under GPL-3.0-or-later ([LICENSE](LICENSE)). Each app keeps its own `LICENSE`.

The icons were made with generative AI tools and then edited by hand in Photoshop. The music of the video tours was
made with generative AI tools too. The portal's welcome sound was made in Nexus Remix Studio, with a voice generated by
Nexus TTS. The other sounds were made without AI. The portal's intro sound comes from its own code, from arithmetic
alone (`tools/make_portal_sounds.py`). The portal's sound on a controller action and Win PlayStation Quiz's
music were made by hand in Audacity.

All are under the license of the folder they are in, like the code beside them.

## Disclaimer

The BC250 Windows Suite is an independent community project, not affiliated with or endorsed by AMD, ASRock, Sony,
Microsoft, NVIDIA, Valve, or the makers of the emulators and the other programs the apps work with. BC-250 is AMD's
product name. FSR and FidelityFX are AMD's too. PlayStation, PS4, PS5, PS3, PS2, PSP, PS Vita, PSN, DualSense and Remote
Play are Sony's; XBOX, XBOX 360, XBOX Cloud Gaming, Game Pass, DirectX and Windows are Microsoft's; NVIDIA and DLSS are
NVIDIA's; Steam, Steam Deck and Big Picture are Valve's; the names of the emulators (shadPS4, KytyPS5, RPCS3,
PPSSPP, PCSX2, Vita3K, Xenia) and of HelixSR, OptiScaler, DirectMesh, Nagi and amdgpu-wddm belong to their owners.
The suite uses them only to say what its apps work with. All other product and company names belong to their owners.