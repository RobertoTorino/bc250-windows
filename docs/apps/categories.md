<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-shape-outline:</span>

# App categories

An app's icon tells you what kind of app it is. Every app in the suite belongs to one of five categories. All apps in
a category have the same icon. Each category is for one of these kinds:

- An app that keeps the board running well
- An app for graphics in games
- A system tool
- An app that manages a device, a connection, files or passwords
- An app for playing

## Why categories

- **You see at a glance what an app is for.** You see its icon in the portal, in the Start menu, on the Desktop and
  in Steam. The icon shows the kind of app before you read the name.
- **The suite looks like one suite.** If every app had a style of its own, the suite would look like a pile of
  separate tools. Five icons look like one family.
- **One place to change them.** The suite keeps each category's icon once, in `icons/<category>/`. A new app picks a
  category and gets its icon. A new icon for a category reaches every app in it. You can read how that works in
  [Architecture and consistency](../development/architecture.md#icons).

The [portal](../portal.md) uses the same categories. You find an app's tile there under the name of its category.

## Legend

| Icon | Category | What it stands for |
|---|---|---|
| ![](../assets/categories/sustainable.webp){ .app-icon } | **Sustainable** | The board itself: test it, tune it, unlock it, cool it, and keep it running well for a long time. |
| ![](../assets/categories/graphics.webp){ .app-icon } | **Graphics** | Graphics features for games on the board's GPU. |
| ![](../assets/categories/system.webp){ .app-icon } | **System** | Handy tools for the board, such as the BIOS settings and small quickfixes. |
| ![](../assets/categories/management.webp){ .app-icon } | **Management** | Manage what goes with the board. They include the Turing Smart Screen, the PS5 HD Camera as a webcam and the DualSense's firmware. Others cover file transfer and passwords. |
| ![](../assets/categories/gaming.webp){ .app-icon } | **Gaming** | Apps for playing games. They include the emulators, Remote Play with your console and PlayStation trivia. |

## Apps by category

This table lists every app with its icon and its category.

| App | Category |
|---|---|
| ![](../assets/apps/xenia.webp){ .app-icon } [Win Xenia Manager](xenia.md) | Gaming |
| ![](../assets/apps/shadps4.webp){ .app-icon } [Win shadPS4 Manager](shadps4.md) | Gaming |
| ![](../assets/apps/pcsx2.webp){ .app-icon } [Win PCSX2 Manager](pcsx2.md) | Gaming |
| ![](../assets/apps/ppsspp.webp){ .app-icon } [Win PPSSPP Manager](ppsspp.md) | Gaming |
| ![](../assets/apps/rpcs3.webp){ .app-icon } [Win RPCS3 Manager](rpcs3.md) | Gaming |
| ![](../assets/apps/vita3k.webp){ .app-icon } [Win Vita3K Manager](vita3k.md) | Gaming |
| ![](../assets/apps/quiz.webp){ .app-icon } [Win PlayStation Quiz](quiz.md) | Gaming |
| ![](../assets/apps/datstation.webp){ .app-icon } [Win DatStation](datstation.md) | Gaming |
| ![](../assets/apps/clb.webp){ .app-icon } [Win XB Remote Play](clb.md) | Gaming |
| ![](../assets/apps/consoles.webp){ .app-icon } [Win PS Remote Play](consoles.md) | Gaming |
| ![](../assets/apps/kytyps5.webp){ .app-icon } [Win KytyPS5 Manager](kytyps5.md) | Gaming |
| ![](../assets/apps/loader.webp){ .app-icon } [Win Game Loader](loader.md) | Gaming |
| ![](../assets/apps/check.webp){ .app-icon } [Win Board Test](check.md) | Sustainable |
| ![](../assets/apps/ssd.webp){ .app-icon } [Win SSD Check](ssd.md) | Sustainable |
| ![](../assets/apps/overlay.webp){ .app-icon } [Win System Overlay](overlay.md) | Sustainable |
| ![](../assets/apps/bootloader.webp){ .app-icon } [EFI Bootloader](bootloader.md) | Sustainable |
| ![](../assets/apps/cores.webp){ .app-icon } [Win Core Unlock](cores.md) | Sustainable |
| ![](../assets/apps/compute.webp){ .app-icon } [Win CU Unlock](compute.md) | Sustainable |
| ![](../assets/apps/vram.webp){ .app-icon } [Win Memory Manager](vram.md) | Sustainable |
| ![](../assets/apps/upscaler.webp){ .app-icon } [Win Upscaler Manager](upscaler.md) | Graphics |
| ![](../assets/apps/driver.webp){ .app-icon } [Win GPU Driver](driver.md) | Graphics |
| ![](../assets/apps/benchmark.webp){ .app-icon } [Win Game Benchmark](benchmark.md) | Graphics |
| ![](../assets/apps/bios.webp){ .app-icon } [Win BIOS Reader](bios.md) | System |
| ![](../assets/apps/quickfix.webp){ .app-icon } [Win Quickfix](quickfix.md) | System |
| ![](../assets/apps/settings.webp){ .app-icon } [Win Settings Manager](settings.md) | System |
| ![](../assets/apps/logwatch.webp){ .app-icon } [Logwatch Manager](logwatch.md) | System |
| ![](../assets/apps/garbage.webp){ .app-icon } [Win Garbage Remover](garbage.md) | System |
| ![](../assets/apps/password.webp){ .app-icon } [Win Password Manager](password.md) | Management |
| ![](../assets/apps/sftp.webp){ .app-icon } [Win SFTP Manager](sftp.md) | Management |
| ![](../assets/apps/controller.webp){ .app-icon } [Win Controller Manager](controller.md) | Management |
| ![](../assets/apps/turing.webp){ .app-icon } [Win Screen Manager](turing.md) | Management |
| ![](../assets/apps/webcam.webp){ .app-icon } [Win Webcam Manager](webcam.md) | Management |
| ![](../assets/apps/cec.webp){ .app-icon } [Win CEC Manager](cec.md) | Management |
