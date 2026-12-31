<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Memory Manager](../assets/vram/win-memory-manager.webp){ .app-logo }

# Win Memory Manager

!!! warning "Changes the board"
    The app asks for another VRAM split with one small file, vram.mb, in the folder \EFI\bc250 on the EFI
    partition. EFI Bootloader's program finds the file at the next start, before Windows. It deletes the file,
    writes the split into the board's CMOS and restarts the board once by itself. It writes only the firmware's own
    memory block of 28 bytes, with its checksum. It writes nothing when that block does not look right. The split
    says how much of the 16 GB the GPU keeps for itself. Windows and the games' own RAM get the rest. It stays
    across restarts, power offs and a new install of Windows, until it is changed again or the CMOS is cleared.
    Undo in the app puts the split from before back, after a restart too. Until the restart, Undo takes the request
    away. Removing the app does not change the split. Nothing is written to the BIOS itself.

Win Memory Manager shows how the **AMD BC-250** divides its memory between the GPU and **Windows**, and changes that.

The board has 16 GB for both together. The **VRAM split** is the part the GPU keeps for itself. Windows and the games'
own RAM get the rest. The boxes in the window show how much of each part is in use, so you see which one runs full.

## What you need

[EFI Bootloader](bootloader.md) must be installed, and the board must start through it. Its program writes the split,
because no program can do that while Windows runs. The program `bc250-sbl.efi`, from the bundle of the suite's GPU
driver, does the same. It also works with Secure Boot on. Without one of them the app shows the split, and **Change**
and **Undo** are off.

## Install

Install it from the portal, on the **Sustainable** tab. The portal also updates and removes it.

To install it on its own, download `win-vram-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-vram-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-vram-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-vram-v<x.y.z>\install.ps1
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
| `%LOCALAPPDATA%\bc250-windows-suite\win-memory-manager\app\` | The program, `Win-Memory-Manager.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-memory-manager\win-memory-manager.log` | The log |
| `%APPDATA%\bc250-windows-suite\win-memory-manager.ini` | The settings |

## The window

| Box | What it shows |
|---|---|
| **VRAM split** | What the GPU keeps for itself now |
| **After the next restart** | **No change**, or the split that waits for a restart |
| **GPU memory in use** | How much of the split is in use |
| **RAM in use** | How much of Windows' part is in use |

The GPU's driver keeps a little of the split for itself, and Windows a little of its part. The boxes count the whole
parts. The refresh symbol reads the split again, and the info symbol says what the app does.

## Change the split

1. Save your work.
2. Press **Change** and choose a split. The menu says what the GPU and Windows get.
3. Press **Change** in the question, and allow it when Windows asks. The box **After the next restart** shows the new split.
4. Restart the board yourself. It restarts once more by itself.
5. Open the app. The box **VRAM split** shows the new split.

| For the GPU | For Windows |
|---|---|
| 4 GB | 12 GB |
| 6 GB | 10 GB |
| 8 GB | 8 GB |
| 10 GB | 6 GB |

## Put it back

**Undo** puts the split from before your last change back. That also needs a restart. While a change still waits,
**Undo** takes the request away, and no restart is needed.

When the box says **Not changed**, the board restarted without the new split. Press **Undo** to take the request away.

When the board does not start anymore, clear the CMOS with the jumper or the battery. That brings the
firmware's own split of 512 MB back.
