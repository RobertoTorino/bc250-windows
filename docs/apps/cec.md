<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win CEC Manager](../assets/cec/win-cec-manager.webp){ .app-logo }

# Win CEC Manager

Win CEC Manager controls the TV from **Windows** on the **AMD BC-250**. It turns the TV on or puts it in
standby. It also switches the TV to the board and sets the volume.

It uses **HDMI-CEC**, which sends messages over the HDMI cable. TVs have a brand name for it:

- Anynet+ (Samsung)
- SimpLink (LG)
- Bravia Sync (Sony)
- HDMI control or HDMI CEC (others)

## What you need

- The suite's GPU driver, 39v10 or newer. See [Win GPU Driver](driver.md).
- A DP-to-HDMI cable that passes HDMI-CEC on.
- HDMI-CEC on in the TV's settings.

## Install

Install it from the portal, on the **Management** tab. The portal also updates and removes it.

To install it on its own, download `win-cec-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-cec-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-cec-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-cec-v<x.y.z>\install.ps1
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
| `%LOCALAPPDATA%\bc250-windows-suite\win-cec-manager\app\` | The program, `Win-CEC-Manager.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-cec-manager\win-cec-manager.log` | The log |
| `%APPDATA%\bc250-windows-suite\win-cec-manager.ini` | The settings |

## The window

| Box | What it shows |
|---|---|
| **TV power** | Whether the TV is on, in standby, turning on or turning off |
| **Name of the TV** | The name the TV gives of itself |
| **Input of this board** | The TV's HDMI input the board is on |

| Button | What it does |
|---|---|
| **Turn on** | Wakes the TV and switches it to the board |
| **Standby** | Puts the TV in standby. The board stays on |
| **Switch** | Shows the board on the TV when it shows something else |
| **Down**, **Mute**, **Up** | The TV's volume. **Mute** also turns the sound on again |

The refresh symbol asks the TV again whether it is on. After **Turn on** and **Standby** the app asks by itself, after 3
and 9 seconds.

## The permission

The GPU driver lets only an administrator send to the TV. So Windows asks for your permission once, when the app opens. A
second copy of the app then talks to the TV. It sends the messages for the buttons and for **TV power**, and takes no
other requests from the window. It also answers when the TV asks for something, such as the board's name. The copy ends
when you close the app. Nothing keeps running.

If you say no, the window still shows the name of the TV and the input. Press a button, and Windows asks you again.

## When the TV does not answer

- Check whether HDMI-CEC is on in the TV's settings.
- Check whether the TV has power.
- Use a DP-to-HDMI cable that passes HDMI-CEC on. Not every cable does.
