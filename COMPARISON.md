<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Comparison tables for Windows

Everything bc250-bazzite holds with its counterpart in bazzite-console, bc250-windows and windows-portable.
Of the 33 apps, 23 are ported to Windows. 9 have an alternative and 1 has none.

The Done column marks each item ported to Windows. 🟢 means the port is finished. It does what the bc250-bazzite item
does, except what cannot be built on Windows. 🔴 means the port is not finished, or not checked yet against
bc250-bazzite.

The rows are in order of priority, the most important first. A row keeps its number when it moves, because
`ACTIONS.md` and the CHANGELOGs name rows by number.

## Yes

Ported to Windows. The order:

1. What every app needs, such as core, installing and updating the portal, the installer tests and the release tools
2. The board's own apps: Board Test, Persistent ACPI, System Overlay, BIOS Reader, SSD Check and Quickfix
3. Games: Remote Play, the controller, the emulator managers, the upscaler and their wiki chapters
4. The other apps
5. The portal's other pages
6. The development apps
7. The video tours last, because they record the finished apps

| # | Done | App | Bazzite | PS5 | Windows | Portable | Description |
|---|---|---|---|---|---|---|---|
| T1-47 | 🟢 | `core` | `bc250_core` | `bazzite_console_core` | `bc250_core` | `bc250_core` | The code every app shares |
| T1-44 | 🟢 | `portal` | BC250 Bazzite Suite | Bazzite Console Suite | BC250 Windows Suite | Windows Portable Suite | Installs, updates and starts the apps |
| T1-20 | 🟢 | `portal` | Portal update | Portal update | Portal update | Portal update | Finds and installs a newer portal |
| T1-53 | 🟢 | `tools` | 50 installer tests | 45 installer tests | 39 installer tests | 20 installer tests | One test for each installer |
| T1-50 | 🟢 | `tools` | 39 other files in `tools/` | The same files | The same files | 24 of them | Checks, releases, icons, design and CI |
| T1-49 | 🟢 | `tools` | `check-release.sh` | `check-release.sh` | `check-release.ps1` | `check-release.ps1` | The portal checks of a release |
| T1-48 | 🟢 | `dev/nrt` | Nexus Release Tool | Nexus Release Tool | Nexus Release Tool | Nexus Release Tool | The release front end |
| T1-54 | 🔴 | `check` | BC-250 Board Test | PS5 Board Test | Win Board Test | Windows Portable Test | Diagnostics, stress test and benchmarks |
| T1-46 | 🔴 | `acpi` | BC-250 Persistent ACPI | - | Win Persistent ACPI | - | CPU C-states and frequency scaling |
| T1-4 | 🔴 | `overlay` | BC-250 System Overlay | PS5 System Overlay | Win System Overlay | - | CPU, GPU, fan and temperatures on top |
| T1-1 | 🔴 | `bios` | BC-250 BIOS Reader | - | Win BIOS Reader | BIOS Reader | The BIOS settings, read-only |
| T1-11 | 🔴 | `ssd` | BC-250 SSD Check | PS5 SSD Check | Win SSD Check | SSD Check | The health of the SSDs |
| T1-56 | 🔴 | `quickfix` | BC-250 Quickfix | PS5 Quickfix | Win Quickfix | - | Small windows for one job each |
| T1-55 | 🔴 | `consoles` | BC-250 PS Remote Play | Remote Play | Win PS Remote Play | Remote Play | PS4 and PS5 Remote Play |
| T1-2 | 🔴 | `clb` | BC-250 XB Remote Play | XBOX Remote Play | Win XB Remote Play | - | XBOX Remote Play and Cloud Gaming |
| T1-42 | 🔴 | `controller` | BC-250 Controller Manager | PS5 Controller Manager | Win Controller Manager | HD Controller | DualSense battery, firmware and profiles |
| T1-6 | 🔴 | `pcsx2` | BC-250 PCSX2 Manager | PS5 PCSX2 Manager | Win PCSX2 Manager | PCSX2 Manager | PS2 games with PCSX2 |
| T1-9 | 🔴 | `rpcs3` | BC-250 RPCS3 Manager | PS5 RPCS3 Manager | Win RPCS3 Manager | RPCS3 Manager | PS3 games with RPCS3 |
| T1-10 | 🔴 | `shadps4` | BC-250 shadPS4 Manager | PS5 shadPS4 Manager | Win shadPS4 Manager | shadPS4 Manager | PS4 games with shadPS4 |
| T1-7 | 🔴 | `ppsspp` | BC-250 PPSSPP Manager | PS5 PPSSPP Manager | Win PPSSPP Manager | PPSSPP Manager | PSP games with PPSSPP |
| T1-14 | 🔴 | `vita3k` | BC-250 Vita3K Manager | PS5 Vita3K Manager | Win Vita3K Manager | Vita3K Manager | PS Vita games with Vita3K |
| T1-15 | 🔴 | `xenia` | BC-250 Xenia Manager | PS5 Xenia Manager | Win Xenia Manager | Xenia Manager | XBOX 360 games with Xenia |
| T1-51 | 🔴 | `kytyps5` | BC-250 KytyPS5 Manager | PS5 KytyPS5 Manager | Win KytyPS5 Manager | - | PS5 games with KytyPS5 |
| T1-13 | 🔴 | `upscaler` | BC-250 Upscaler Manager | PS5 Upscaler Manager | Win Upscaler Manager | Upscale Boost | Puts HelixSR into games |
| T1-41 | 🔴 | `wiki` | Covers from SteamGridDB | The same chapter | The same chapter | Steam artwork | How the game managers get pictures |
| T1-45 | 🔴 | `wiki` | Recording and screenshots | The same chapter | The same chapter | - | Recording a game from a game manager |
| T1-12 | 🔴 | `turing` | BC-250 Screen Manager | PS5 Screen Manager | Win Screen Manager | Smart Screen | System values on a Turzx USB screen |
| T1-52 | 🔴 | `webcam` | BC-250 Webcam Manager | PS5 Webcam Manager | Win Webcam Manager | USB HD Cam | The PS5 HD Camera as a webcam |
| T1-43 | 🔴 | `sftp` | BC-250 SFTP Manager | PS5 SFTP Manager | Win SFTP Manager | sFTP Tools | Moves files over SFTP |
| T1-5 | 🔴 | `password` | BC-250 Password Manager | PS5 Password Manager | Win Password Manager | - | Makes a random password, keeps none |
| T1-3 | 🔴 | `datstation` | Bazzite DatStation | PS5 DatStation | Win DatStation | DatStation | PlayStation history, guides and news |
| T1-8 | 🔴 | `quiz` | BC-250 PlayStation Quiz | PS5 PlayStation Quiz | Win PlayStation Quiz | DatStation, its quiz | A PlayStation quiz against the clock |
| T1-17 | 🔴 | `portal` | Settings | Settings | Settings | The Settings page | Theme, wallpaper, music, weather, clock and controller |
| T1-18 | 🔴 | `portal` | Sys info | Sys info | Sys info | - | What the board reports |
| T1-16 | 🔴 | `portal` | The row of nineteen symbols | The row of nineteen symbols | The row of nineteen symbols | - | Wiki, Portal Tour, Website, Changelog and the shortcuts |
| T1-19 | 🔴 | `portal` | Changelog | Changelog | Changelog | - | The portal's releases |
| T1-21 | 🔴 | `portal` | Development tab | Development tab | Development tab | - | One tile that starts Nexus Dashboard |
| T1-22 | 🔴 | `dev/dash` | Nexus Dashboard for BC-250 | Nexus Dashboard for PS5 | Nexus Dashboard for Windows | Nexus Dashboard | One door to the development apps |
| T1-23 | 🔴 | `dev/dash` | Test local apps | Test local apps | Test local apps | Test local apps | Starts the portal and the apps from the checkout |
| T1-26 | 🔴 | `dev/dash` | Convert icons | Convert icons | Convert icons | Convert icons | Makes a category's icons from images |
| T1-28 | 🔴 | `dev/deps` | Nexus Dependencies for BC-250 | Nexus Dependencies for PS5 | Nexus Dependencies for Windows | Support Checker, `tools/check_upstream.py` | Packages, tools and their updates |
| T1-32 | 🔴 | `dev/itests` | Nexus Installer Tests | Nexus Installer Tests | Nexus Installer Tests | Nexus Installer Tests | Runs the installer tests |
| T1-36 | 🔴 | `dev/textcheck` | Nexus Text Check for BC-250 | Nexus Text Check for PS5 | Nexus Text Check for Windows | `tools/check_prose.py` | Shows what the text check finds |
| T1-37 | 🔴 | `dev/website` | Nexus Website for BC-250 | Nexus Website for PS5 | Nexus Website for Windows | - | Writes the article about the suite |
| T1-31 | 🔴 | `dev/improvements` | Nexus Improvements for BC-250 | Nexus Improvements for PS5 | Nexus Improvements for Windows | - | Keeps the issues of every app in `issues.json` |
| T1-29 | 🔴 | `dev/flight` | Nexus Flight Recorder | Nexus Flight Recorder | Nexus Flight Recorder for Windows | - | Records what the board does per second |
| T1-30 | 🔴 | `dev/garbage` | Nexus Garbage Remover | Nexus Garbage Remover | Nexus Garbage Remover for Windows | - | Finds and deletes garbage on the machine |
| T1-33 | 🔴 | `dev/sounds` | Nexus Sound Lab | Nexus Sound Lab | Nexus Sound Lab | Nexus Sound Lab | Makes short sound effects |
| T1-35 | 🔴 | `dev/text` | Nexus TTS | Nexus TTS | Nexus TTS | - | Speaks a text and saves the speech |
| T1-34 | 🔴 | `dev/studio` | Nexus Remix Studio | Nexus Remix Studio | Nexus Remix Studio | - | Mixes a voice with a background |
| T1-24 | 🔴 | `dev/dash` | Portal video tour | Portal video tour | Portal video tour | Portal video tour | Records the portal's tour |
| T1-25 | 🔴 | `dev/dash` | Apps video tour | Apps video tour | Apps video tour | Apps video tour | Records a short tour of each app |
| T1-38 | 🔴 | `tools` | `app_tour.py`, `record-app-tour.sh` | The same files | The same files | The same files | The video tour of one app |
| T1-39 | 🔴 | `tools` | `portal_tour.py`, `record-tour.sh` | The same files | The same files | The same files | The video tour of the portal |
| T1-40 | 🔴 | `portal` | Portal Tour | Portal Tour | Portal Tour | Portal Tour | The four-minute video of the portal |

## No, but there are alternatives

Cannot be copied, and each has a lead for Windows. The order follows the owner's order of 10 December 2026 in
`ACTIONS.md`. The two unlocks and the VRAM split come first, then the fans and the GPU, then the rest.

| # | Done | App | Bazzite | Console | Windows | Portable | Description | Notes |
|---|---|---|---|---|---|---|---|---|
| T3-5 | 🔴 | `cores` | BC-250 Core Unlock | PS5 Core Unlock | Win Core Unlock | - | Tests the 8-core unlock, a window over two scripts | Uses `setpci` and a systemd service. Windows unlocks with `bc250acpi.efi`. Win Core Unlock is a 1:1 port: the same five steps and the same test of the cores one by one, with stress-ng from Cygwin and Prime95 as the load. Its switch is `cores.on` (row 12) |
| T3-4 | - | `compute` | BC-250 CU Unlock | PS5 CU Unlock | - | - | Tests and applies a GPU CU unlock, a window over two scripts | Writes GPU registers with `umr`, a Linux tool (row 11) |
| T3-9 | - | `vram` | BC-250 Memory Manager | PS5 Memory Manager | - | - | The VRAM split in CMOS, GTT and swap | Windows lets no program reach the CMOS ports. Needs a driver or a step before boot (row 13) |
| T3-6 | - | `fan` | BC-250 Fan Control | PS5 Fan Controller | - | - | The fans and a thermal guard | Reads Linux's hwmon. Leads: the upstream driver's `bc250kmd_cli fan`, and LibreHardwareMonitor, which reads Nuvoton chips on Windows. Not tried (row 8) |
| T3-13 | - | `quickfix` | Sensors Module | - | - | - | Loads the SuperIO chip's driver at boot | A Linux kernel module. Lead: LibreHardwareMonitor, as for T3-6. Not tried (row 8) |
| T3-7 | - | `gpu` | BC-250 GPU Manager | PS5 GPU Manager | - | - | Manages the GPU governor, with a sweep script | The governor is a Linux service. The Windows driver sets the clock itself (row 10) |
| T3-12 | - | `quickfix` | Fix GPU Metrics | - | - | - | The real GPU load in `gpu_metrics` | A setting of the Linux GPU governor. On Windows, the driver's `bc250kmd_cli dpm` gives the GPU's busy share, and Board Test reads it. With tester.39v3 the board also has GPU Engine counters. Win System Overlay reads its GPU load from them. On the board at idle it read 0%, as the driver did (10 December 2026). Not tried under load |
| T3-1 | - | `ace` | BC-250 ACE Queues | - | - | - | Async compute for games, with a patched RADV | Builds a Linux driver. Lead: the RADV of the Windows GPU driver (row 48) |
| T3-8 | - | `mesh` | BC-250 Mesh Shaders | - | - | - | Mesh shaders for games, with a patched RADV | Builds a Linux driver. Lead: the RADV of the Windows GPU driver (row 54) |
| T3-10 | - | `quickfix` | CPU Mitigations Off | - | - | - | `mitigations=off` | `mitigations=off` is Linux's. Windows has registry values for it that Microsoft documents. Known in general, not tried |
| T3-14 | - | `quickfix` | Persistent Journal | Persistent Journal | - | - | Keeps the system journal on the disk | Windows' event log is on the disk already. Microsoft documents a memory dump after a stop error, set in `CrashControl`. The board has `CrashDumpEnabled` 3, a small dump (10 December 2026). A freeze that ends with a reset writes no dump (`bc250-windows-driver`) |
| T3-11 | - | `quickfix` | MangoHud Config | MangoHud Config | - | - | Edits MangoHud's config and its FPS log | MangoHud is a Linux program. On Windows, Board Test reads a game's frame rate with PresentMon, which Win Quickfix installs. Win System Overlay shows the readings on top |
| T3-2 | - | `btpair` | BC-250 Bluetooth Manager | PS5 Bluetooth Manager | - | - | Pairs Bluetooth devices at boot | Made for BlueZ, Plasma and systemd. Windows has its own pairing interface, `Windows.Devices.Enumeration`. Pairing before sign-in is dropped (row 50) |
| T3-15 | - | `quickfix` | Bluetooth ERTM On | Bluetooth ERTM On | - | - | `bluetooth.disable_ertm=0` | An argument of the Linux kernel, for files over Bluetooth. Windows has "Send or receive files via Bluetooth", which Microsoft documents. The board has its program, `fsquirt.exe`. Not tried with a phone |
| T3-3 | - | `cec` | BC-250 CEC Manager | PS5 CEC Manager | - | `tools/cec_probe.py` | Controls the TV over HDMI-CEC | Needs Linux's `/dev/cec0`. Windows has no CEC interface. Leads: libCEC with a USB CEC adapter, and Windows Portable's probe (row 51) |
## No

Cannot be ported, and dropped.

| # | App | Bazzite | Console | Windows | Portable | Description | Notes |
|---|---|---|---|---|---|---|---|
| T4-1 | `led` | BC-250 LED Manager | - | - | - | Sets the Ethernet port's LEDs | Writes the network chip's LED registers through the Linux kernel. No Windows interface for them is known |
| T4-7 | `quickfix` | VRM Sensors | - | - | - | Builds and loads the regulator's module | A Linux kernel module, built with `make` and `gcc` |
| T4-8 | `quickfix` | Game Memory Map | Game Memory Map | - | - | Raises `vm.max_map_count` | Windows has no `vm.max_map_count` |
| T4-10 | `quickfix` | IOMMU Off | - | - | - | `amd_iommu=off` | An argument of the Linux kernel. Windows on the board lists no DMA protection among its available security properties (10 December 2026). Upstream's pre-boot stage has `-DisableIommu`, which the suite does not use |

## Only in Windows Portable

What windows-portable holds that bc250-bazzite has nothing for. An app with another name for the same job is in
the tables above, in the row of that job.

| # | App | Bazzite | Console | Windows | Portable | Description | Notes |
|---|---|---|---|---|---|---|---|
| T5-1 | `portal` | - | - | - | The Performance Mode page | The handheld's performance modes | Only on the ROG XBOX Ally X |
| T5-2 | `portal` | - | - | - | Steam, XBOX, XBOX mode, Armoury Crate, Command Center | Buttons that start the handheld's own programs | The portal here has its row of nineteen symbols |
| T5-3 | `dev/dash` | - | - | - | Dev app versions | The versions of the Nexus apps | With `tools/dev_versions.py` |
| T5-4 | `core` | - | - | - | `chip.py`, `heat.py`, `power.py` | The chip's temperatures, a heat warning in play mode, the battery | Read through AMD's driver library and Windows |
| T5-5 | `core` | - | - | - | `portable.py`, `xbox.py`, `browse.py`, `sound_output.py` | The handheld's design, the XBOX app's library, and more | `play.py` came from here and is in bc250-windows |
| T5-6 | `tools` | - | - | - | `build_windows_exe.py`, `make_icons.py`, `git-setup.sh`, `pre-push.sh`, `hooks` | Building a program, icons and git hooks | Not compared further |

## Only in PS5 Bazzite

What ps5-console holds that bc250-bazzite does not.

| # | App | Bazzite | Console | Windows | Portable | Description | Notes |
|---|---|---|---|---|---|---|---|
| T6-1 | `quickfix` | - | Ethernet First | - | - | Turns Wi-Fi off while a network cable is connected | Not in bc250-bazzite |
| T6-2 | `quickfix` | - | Boot Command Line | - | - | Edits `cmdline.txt` of the PS5 loader | The BC-250 boots with GRUB |
| T6-3 | `wiki` | - | The boot partition | - | - | The chapter `boot-partition.md` | The PS5 loader's files |
