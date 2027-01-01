<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Memory Manager](../assets/vram/win-memory-manager.webp){ .app-logo }

# Win Memory Manager

!!! warning "Changes the board"
    The app changes the VRAM split. The split says how much of the 16 GB the GPU keeps for itself. Windows and the
    games' own RAM get the rest. To ask for another split, the app writes one small file, vram.mb, in the folder
    \EFI\bc250 on the EFI partition. EFI Bootloader's program finds the file at the next start, before Windows. It
    deletes the file, writes the split into the board's CMOS and restarts the board once by itself. It writes only the
    firmware's own memory block of 28 bytes, with its checksum. It writes nothing when that block does not look right.
    The split stays across restarts, power offs and a new install of Windows. It stays until you change it again or
    clear the CMOS. Undo puts back the split from before your last change. That needs a restart too. While a change
    still waits for the restart, Undo takes the request away. Removing the app does not change the split. Nothing is
    written to the BIOS itself.

Win Memory Manager shows how the **AMD BC-250** divides its memory between the GPU and **Windows**. You can also
change how much each of them gets.

The board has 16 GB for both together. The **VRAM split** is the part the GPU keeps for itself. Windows and the games'
own RAM get the rest. The window shows how much of each part is in use, so you see which one runs full.

## What you need

You need [EFI Bootloader](bootloader.md), and the board must start through it. No program can write the split while
Windows runs. EFI Bootloader's program runs before Windows, and writes it then.

The program `bc250-sbl.efi` does the same. It comes in the bundle of the suite's GPU driver, and also works with
Secure Boot on.

When the board starts without either program, the app shows the split but can't change it. **Change** and **Undo**
are then off.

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

The GPU's driver keeps a little of the split for itself. Windows also keeps a little of its part. The boxes count the
whole parts.

The refresh symbol reads the split again. The info symbol says what the app does.

## Change the split

1. Save your work.
2. Press **Change** and choose a split. The menu says what the GPU and Windows get.
3. Press **Change** in the question, and allow it when Windows asks for an administrator's approval. The box **After
   the next restart** shows the new split.
4. Restart the board yourself. It restarts once more by itself.
5. Open the app. The box **VRAM split** shows the new split.

| For the GPU | For Windows |
|---|---|
| 4 GB | 12 GB |
| 6 GB | 10 GB |
| 8 GB | 8 GB |
| 10 GB | 6 GB |

## Put it back

**Undo** puts back the split from before your last change. That also needs a restart. While a change still waits for
the restart, **Undo** takes the request away. You don't have to restart for that.

When the box says **Not changed**, the board restarted without the new split. Press **Undo** to take the request away.

If the board no longer starts, clear the CMOS with the jumper or the battery. That brings back the firmware's own
split of 512 MB.
