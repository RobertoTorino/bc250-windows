<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win GPU Driver](../assets/driver/win-gpu-driver.webp){ .app-logo }

# Win GPU Driver

Win GPU Driver shows whether the GPU of the **AMD BC-250** runs the suite's driver on **Windows**. It also lets you
practice a driver install and the way back, with restore points, backups and restarts.

!!! note "The steps are a mock"
    No button changes anything on the board. The app installs no driver, makes no restore point or backup, and never
    restarts the board. This version of the app cannot do that. Only the driver it shows is real.

The project [bc250-windows-driver](https://github.com/RobertoTorino/bc250-windows-driver) builds the driver. The app
does not contain it and downloads nothing.

## Install

Install it from the portal, on the **Graphics** tab. The portal also updates and removes it.

To install it on its own, download `win-driver-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-driver-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-driver-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-driver-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app and keeps the settings and the log |
| `--uninstall --purge` | Also removes the settings and the log |

## The window

The chip symbol at the right end of the title's line is green when the GPU runs the suite's driver, and orange
otherwise. Click it to read the state. The refresh symbol beside it reads the driver again. The **i** shows the
version and what the app does.

| Box | What it shows |
|---|---|
| GPU driver | **Installed**, **Other**, **None** or **No BC-250**. This is real. |
| Version | The version of the driver. Hover it for the full name. This is real. |
| Mock install | How far the practice is: **None**, **Ready**, **Restarted**, **Installed**, **Removed**, or the part of a repair |
| Mock restore point | How many restore points you made in the practice |
| Mock backup | How many backups you made in the practice |

| GPU driver | What it means |
|---|---|
| Installed | The GPU runs the suite's driver, the build this app knows |
| Other | The GPU runs another build of the BC-250 driver |
| None | The GPU runs on another driver, such as Microsoft Basic Display Adapter |
| No BC-250 | This PC has no BC-250 GPU |

The app reads this from Windows' registry. It compares the checksum of the installed driver's INF file with the one
of the suite's build. It needs no administrator.

| Pill | What it practices |
|---|---|
| Install | Putting the driver on the board |
| Restart | The restart after which the GPU takes the driver |
| Finish | The last step, after the restart |
| Repair | Installing again in three parts, with a restart between them |
| Remove | Taking the driver off the board |

An install pill is on only when its step is next.

| Pill | What it practices |
|---|---|
| Create, Restore point | Making a restore point |
| Go back, Restore point | Going back to a restore point. You choose it from a list. Create one first. |
| Create, Backup | A backup of Windows to another drive |
| Restore, Backup | Putting the newest backup back. Create one first. |
| Check, Board | The checks before a driver install, such as Secure Boot, test signing and the drive for a backup |
| Reboot, Board | A restart of the board |
| BIOS, Reboot | A restart into the BIOS |
| Safe Mode, Reboot | A restart into Safe Mode, for one start |
| On or Off, 24 h limit | Windows makes one restore point in 24 hours at most. This turns that limit off or on. |

Each pill asks first, except Check. The box under the pills shows what the step prints. A line that starts with
**later** shows the command that the real step will run. The practice starts again when you open the app.

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-gpu-driver\app\` | The program, `Win-GPU-Driver.exe` |
