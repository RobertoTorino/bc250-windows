<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win CU Unlock](../assets/compute/win-cu-unlock.webp){ .app-logo }

# Win CU Unlock

Win CU Unlock shows which Compute Units (CUs) of the **AMD BC-250**'s GPU are on under **Windows**.
It also shows which ones are bad. It tests nothing, turns nothing on and changes nothing on the board.

[BC-250 CU Unlock](https://robertotorino.github.io/bc250-bazzite/apps/compute/) is the app that tests the CUs on
Bazzite. Its results file tells Win CU Unlock which ones are bad.

An unlocked board shows its CUs at once, without the file. A board that is not unlocked is stock. It has 24 CUs on.
Win CU Unlock needs the file to show which ones.

## Install

Install it from the portal, on the **Sustainable** tab. The portal also updates and removes it.

To install it on its own, download `win-compute-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-compute-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-compute-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-compute-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app. Keeps the settings, the log and the copy of your results file |
| `--uninstall --purge` | Also removes the settings, the log and the copy of your results file |

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-cu-unlock\app\` | The program, `Win-CU-Unlock.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-cu-unlock\win-cu-unlock.log` | The log |
| `%LOCALAPPDATA%\bc250-windows-suite\win-cu-unlock\results.json` | The app's copy of your results file. `--uninstall --purge` removes it |
| `%APPDATA%\bc250-windows-suite\win-cu-unlock.ini` | The settings |

## The window

| Symbol | What it does |
|---|---|
| Folder | Chooses this board's results file |
| Refresh | Reads the CUs again |
| Info | Says what the app does |

The map has 4 rows of 5 blocks. A block is a WGP, which is two CUs. At the right of each row is its mask, which says
the same in numbers. The bits under the mask read WGP4 first and WGP0 last.

| Block | What it means |
|---|---|
| **On**, green | The GPU uses this WGP |
| **Off**, gray | The GPU does not use this WGP |
| **bad**, orange | This WGP failed every test |
| **random**, orange | This WGP failed some of its tests |
| **—** | The app does not know whether this WGP is on |

Hover a block to see how many tests it passed. The line under the map says how many CUs are on.

The GPU's driver says whether the board is stock or unlocked. The app needs no administrator to read that.

- **Unlocked:** the driver says which CUs are on. The results file adds which ones are bad.
- **Stock:** the 24 CUs differ per board. Only the results file says which ones they are. Without the file, the line
  gives the number and every block shows **—**.
- **The file does not match the unlock:** the app says so and does not use the file.

To change the number of CUs, use the Settings page of [Win GPU Driver](driver.md#the-settings-page).

## Get the results file with Bazzite

The bad CUs differ per BC-250. The suite has no test for them on Windows. We suggest that you run the test on Bazzite.

A bad CU can freeze the board during the test, so save your work first.

1. Start Bazzite on the same board and run the whole test in BC-250 CU Unlock.
2. Press the share symbol there. It makes one file, `bc250-cu-unlock-results-<computer name>.json`.
3. Bring the file to Windows, for example with Google Drive.
4. Open Win CU Unlock, press the folder symbol and choose the file.
5. The app says which board the file comes from. Press **Use** when that is this board.

The app checks the file's checksum and keeps a copy of the file. It does not use a damaged or changed file. To replace
the results, choose another file.

Never use the file of another board. Its bad CUs are not yours.
