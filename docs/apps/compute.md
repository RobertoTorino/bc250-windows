<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win CU Unlock](../assets/compute/win-cu-unlock.webp){ .app-logo }

# Win CU Unlock

Win CU Unlock shows which Compute Units (CUs) of the **AMD BC-250**'s GPU are on under **Windows**, and which ones are bad.
It only shows them. It tests nothing, switches nothing on and changes nothing on the board.

An unlocked board shows its CUs at once. Which ones are bad comes from the results file of [BC-250 CU Unlock](https://robertotorino.github.io/bc250-bazzite/apps/compute/),
the app that tests the CUs on Bazzite. A board without an unlock is stock. It shows its 24 CUs, and needs that file for it too.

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
| `--uninstall` | Removes the app and keeps the settings and the log |
| `--uninstall --purge` | Also removes the settings and the log |

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-cu-unlock\app\` | The program, `Win-CU-Unlock.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-cu-unlock\win-cu-unlock.log` | The log |
| `%LOCALAPPDATA%\bc250-windows-suite\win-cu-unlock\results.json` | The app's copy of your results file. It goes with `--uninstall --purge` |
| `%APPDATA%\bc250-windows-suite\win-cu-unlock.ini` | The settings |

## The window

| Symbol | What it does |
|---|---|
| Folder | Chooses this board's results file |
| Refresh | Reads the CUs again |
| Info | Says what the app does |

The map has 4 rows of 5 blocks. A block is a WGP, which is two CUs. At the right of each row is its mask, the same in
numbers. The bits under it read WGP4 first and WGP0 last.

| Block | What it means |
|---|---|
| **On**, green | The GPU uses this WGP |
| **Off**, gray | The GPU does not use this WGP |
| **bad**, orange | It failed every test |
| **random**, orange | It failed some of its tests |
| **—** | The app does not know whether this WGP is on |

Hover a block to see how many tests it passed. The line under the map says how many CUs are on.

The GPU's driver says whether the board is stock or unlocked. The app needs no administrator for that.

- **Unlocked:** the driver says which CUs are on. The results file adds which ones are bad.
- **Stock:** the 24 CUs differ per board, and only the results file says which ones they are. Without the file, the line
  gives the number and every block shows **—**.
- **Another unlock than in the file:** the app says so and does not use the file.

The number of CUs is set on the Settings page of [Win GPU Driver](driver.md#the-settings-page).

## Get the results file with Bazzite

Every BC-250 has other bad CUs. The suite has no test for them on Windows. Our suggestion is to do that test on Bazzite.
A bad CU can freeze the board during the test, so save your work first.

1. Start Bazzite on the same board and run the whole test in BC-250 CU Unlock.
2. Press the share symbol there. It makes one file, `bc250-cu-unlock-results-<computer name>.json`.
3. Bring the file to Windows, for example with Google Drive.
4. Open Win CU Unlock, press the folder symbol and choose the file.
5. The app says which board the file is of. Press **Use** when that is this board.

The app checks the file's checksum and keeps a copy. It does not use a damaged or changed file. To replace the results,
choose another file.

Never use the file of another board. Its bad CUs are not yours.
