<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win GPU Driver](../assets/driver/win-gpu-driver.webp){ .app-logo }

# Win GPU Driver

Win GPU Driver shows whether the GPU of the **AMD BC-250** runs the suite's driver on **Windows**. It turns the
driver's logs on and off. It also lets you practice a driver install and the way back, with restore points, backups and
restarts.

**Powered by**<br>
[![Nagi](../assets/driver/nagi-lockup-dark.svg){ width="210" }](https://github.com/D-Ogi/amdgpu-wddm)

!!! note "The install is practice"
    No button on the **Practice** page changes anything on the board. The app installs no driver, makes no restore point
    or backup, and never restarts the board. Only the **Driver** page is real.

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

The window fills the screen. **☰** has the switch between full screen and a window. The line under the title shows what
the board does now. The app reads that only while its window has the focus.

The buttons **Driver** and **Practice** at the right open the two pages. LB and RB on a controller do the same.

## The Driver page

| Box | What it shows |
|---|---|
| GPU driver | **Installed**, **Other**, **None** or **No BC-250** |
| Version | The version of the driver. Hover it for the full name. |
| Driver logs | **Off**, or **On** with the minutes that are left |
| Log files | How many logs there are |

| GPU driver | What it means |
|---|---|
| Installed | The GPU runs the suite's driver, a build this app knows |
| Other | The GPU runs another build of the BC-250 driver |
| None | The GPU runs on another driver, such as Microsoft Basic Display Adapter |
| No BC-250 | This PC has no BC-250 GPU |

The app reads this from Windows' registry. It compares the checksum of the installed driver's INF file with those
of the suite's builds. It needs no administrator.

### The driver's logs

A log says what the driver did in a game. The driver's developer can use it to find a problem or a slow part. These are
the driver's own logs. The results of a benchmark are in [Win Game Benchmark](benchmark.md).

| Symbol | What it does |
|---|---|
| Record | Turns the logs on for 60, 30, 20 or 10 minutes. Choose a time that fits the whole benchmark. |
| Stop | Turns the logs off. The logs you have stay. |
| Folder | Opens the folder with the logs |
| Refresh | Reads the driver again |

1. Press **Record** and choose a time.
2. Windows asks for your permission. The app needs it for this one setting.
3. Start the game. Every game you start in that time writes a log.

The logs go off by themselves when the time is over, also in the middle of a game. A restart of Windows does not turn
them off earlier. One log is 64 MB at most.

The app deletes no log, and it sends none. To share one, open the folder and send the file yourself. Read it first. A
log can hold the paths of your games, and a path can hold your user name.

The app has a log of its own too. It says which driver the GPU runs, when the driver's logs went on or off, and why that
failed. A step on the Practice page is in it as practice. [Logwatch Manager](logwatch.md) reads the app's log
and the driver's logs.

## The Practice page

| Button | What it practices |
|---|---|
| Install | Putting the driver on the board |
| Restart | The restart after which the GPU takes the driver |
| Finish | The last step, after the restart |
| Repair | Installing again in three parts, with a restart between them |
| Remove | Taking the driver off the board |

An install button is on only when its step is next.

| Button | What it practices |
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

Each button asks first, except Check. The box under the buttons shows what the step prints. A line that starts with
**later** shows the command that the real step will run. The refresh symbol starts the practice again.

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-gpu-driver\app\` | The program, `Win-GPU-Driver.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-gpu-driver\win-gpu-driver.log` | The app's own log |
| `%ProgramData%\amdgpu-wddm\logs\games` | The driver's logs. The app makes this folder at the first Record, with access rules for it |
| `GameLogUntil` in `HKLM\SOFTWARE\amdgpu-wddm\Diagnostics` | The time until which the driver writes logs. Only Record and Stop change it |
