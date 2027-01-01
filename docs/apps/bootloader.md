<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![EFI Bootloader](../assets/bootloader/win-efi-bootloader.webp){ .app-logo }

# EFI Bootloader

!!! warning "Changes the board"
    The app copies bc250acpi.efi to the folder \EFI\bc250 on the EFI partition. The firmware starts this program before
    Windows, through a boot entry that the app adds. Test adds an entry that is used for the next start only. Keep
    replaces it with an entry that is first in the boot order, so every start goes through it. Keep also turns on
    Windows' boot option highestmode when it is off. With it the boot programs use the largest picture mode the
    firmware offers. The file, the entry, the boot order and the boot option stay across restarts and power offs. At
    every start the program builds the CPU's ACPI tables in memory. The app writes nothing to the BIOS or the CMOS.
    Before a change it saves the boot configuration to C:\bc250\backup. Remove deletes the entries and the app's own
    files in that EFI folder. It also deletes the switch of the core unlock there, and the files of Win Memory Manager.
    All other files there stay. Remove turns highestmode off again when Keep turned it on. After the next restart the
    board uses the BIOS's own tables again.

EFI Bootloader gives the CPU of the **AMD BC-250** its frequency steps and idle states on **Windows**. The
frequency scales from 800 MHz to 3.2 GHz in 8 steps. The fix is **persistent**, so it stays across restarts. You
don't have to flash the BIOS.

The BIOS has **ACPI tables**, which tell Windows how to manage the CPU's power. On this board they are wrong. With
them, Windows finds no frequency steps and one idle state. The app installs `bc250acpi.efi`, a small program the
firmware starts before Windows. It reads the CPU's own registers and builds corrected tables from them, in memory. Then
it starts Windows.

| | BIOS tables | With the fix |
|---|---|---|
| Frequency steps | none | 8, from 800 MHz to 3.2 GHz |
| Idle states | 1 | 2 |

The fix gives Windows correct CPU power tables and working frequency scaling. On the board used for the
measurement, it did not lower the idle power at the wall.

## Before you start

- A BC-250 with **Windows**, and an account that can approve Windows' administrator prompt.
- **Secure Boot off.** The program is not signed, so the firmware would not start it. The app stops and changes
  nothing while Secure Boot is on.
- **BitLocker suspended.** A changed boot path can make BitLocker ask for the recovery key. The app stops and
  changes nothing while BitLocker protects the system drive.
- **A BIOS without ACPI fixes of its own.** Tables that are there twice fail to load. **Test** warns when the BIOS
  version looks modded, and asks whether to continue.

## Install

Install it from the portal, on the **Sustainable** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\bootloader\run.ps1
```

EFI Bootloader takes the place of Win Persistent ACPI. If you have that app, close it before you install this one.
The installer removes that app's program, Start-menu entry and Desktop shortcut. What that app put on the board stays,
and EFI Bootloader works with it. You don't have to test or keep the fix again.

A release of the app is `win-bootloader-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings
```

Removing the app keeps its log too. `--purge` removes the log as well. It also removes the settings and the log of Win
Persistent ACPI.

The installer adds:

- `%LOCALAPPDATA%\bc250-windows-suite\win-efi-bootloader\app`: the program, `EFI-Bootloader.exe`.
- A Start-menu entry named EFI Bootloader, in the BC250 Windows Suite folder, and a Desktop shortcut.

Installing the app changes nothing on the board, and the installer says so. Removing the app leaves the fix on
the board. Use **Remove** in the window first when you want the fix gone.

## Using it

Open **EFI Bootloader** and go through these steps.

1. **Test.** The app copies the program to the EFI partition as a test file. It adds a boot entry that is used
   for the next start only. The boot order stays as it is.
2. **Restart the board.** Use Restart, not Shut down. If the board hangs, switch it off and on. Windows should
   then start the normal way. If it doesn't, choose Windows Boot Manager in the BIOS boot menu.
3. **Status.** Open the app again and choose **Status**. The line at the bottom says whether the test start worked.
4. **Keep.** The app copies the program to its final place and puts its boot entry first in the boot order. It
   removes the test entry and the test file. Every start now goes through the fix. When Windows' boot option
   `highestmode` is off, Keep turns it on. From the next start the desktop can use the larger picture sizes of
   the screen.

Every action shows Windows' administrator prompt once. Opening the window shows none.

**Keep** is off until **Status** shows that this start went through the test entry. The script behind it checks
three more things, and changes nothing when one fails:

- the test file on the EFI partition is the program this app carries
- the program found a BC-250
- the program reported no error

### The window

The window fills the screen and works with a mouse, the keyboard and a controller. **LB** and **RB** go from page to
page. The line at the bottom names the next step. After an action, it says what the action did. The refresh symbol
checks again whether the fix is active. The **i** shows the version and what the app does.

The page **ACPI fix**:

| Box | What it shows |
|---|---|
| ACPI fix | **Active** or **Not active** at this start. Hover it for the names of the tables. |
| Boot entry | **Kept**, **Test**, **Incomplete** or **None**, after **Status** read it |
| Frequency steps | the number of steps the program published at this start, after **Status** read it. Hover it for the program's status line. |
| Idle states | the number of idle states the program published at this start, after **Status** read it |

| Button | What it does |
|---|---|
| Test | uses the fix for the next start only |
| Keep | keeps the fix for every start |
| Remove | deletes the boot entries and the fix's files on the EFI partition |
| Status | reads the boot entries, the files on the EFI partition, this start's status and the start log. It changes nothing. |

A button in the accent color changes the board or asks for an administrator. The box under
the buttons shows what the last action printed.

The page **Start log** shows the last 16 starts that went through the fix, the newest first, after **Status** read
them. The time comes from the BIOS clock.

| Box or column | What it shows |
|---|---|
| Starts in the log | how many starts the log holds |
| Reached Windows | how many of them started Windows. The frame is orange when a start went no further than a step before it. |
| Hung before the fix | the restarts after which the program started late or not at all. Hover it for their times. |
| Reached | the last step of that start |
| Cores unlocked | whether all 8 cores were on at that start. [Win Core Unlock](cores.md) turns them on. |

## Remove

**Remove** deletes both boot entries and the fix's own files in the folder `\EFI\bc250` on the EFI partition.
It also deletes the start log in the firmware's variables.
After the next restart the board uses the BIOS's own tables again.

Those files include `cores.on`, the switch of [Win Core Unlock](cores.md). They also include the two files of
[Win Memory Manager](vram.md):

- `vram.mb` asks for a new VRAM split at the next start. Without it, that start keeps the split the board has.
- `vram.txt` says how the last request ended.

The GPU driver's installer keeps files in the same folder. **Remove** leaves those alone, and deletes the folder only when it is empty.

When **Keep** turned on the boot option `highestmode`, **Remove** turns it off again. The file `highestmode.set`
in that folder records it. A `highestmode` that was on before **Keep** stays on.

The saved boot configurations in `C:\bc250\backup` and the logs in `C:\bc250\logs` stay.

## What goes where

| Where | What |
|---|---|
| `\EFI\bc250\bc250acpi.efi` on the EFI partition | the program, after **Keep** |
| `\EFI\bc250\bc250acpi-test.efi` on the EFI partition | the program, between **Test** and **Keep** |
| `\EFI\bc250\bc250acpi-previous.efi` on the EFI partition | another version of the program that **Keep** replaced |
| `\EFI\bc250\highestmode.set` on the EFI partition | the record that **Keep** turned on `highestmode` |
| The firmware's boot entries | "BC-250 ACPI fix" and "BC-250 ACPI fix (test)" |
| The firmware's variables | the start log `Bc250StartLog`, with the last 16 starts and the step each one reached |
| Windows' boot configuration | the boot option `highestmode`, after **Keep** |
| `C:\bc250\backup` | the boot configuration, saved before every change |
| `C:\bc250\logs` | a log of every action, with its errors, readable after the restart |
| `%LOCALAPPDATA%\bc250-windows-suite\win-efi-bootloader` | the output of a running action, removed when it ends |
| `%LOCALAPPDATA%\bc250-windows-suite\win-efi-bootloader\win-efi-bootloader.log` | the app's log. It has each action, its result, and why it failed. |

## From a terminal

The window runs the `install.ps1` it carries. In a checkout that is `apps\bootloader\efi_bootloader\board\install.ps1`,
a copy of the script of `bc250-acpi-efi`. To do the same steps by hand, open PowerShell as administrator in that folder:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 status    # changes nothing
powershell -ExecutionPolicy Bypass -File install.ps1 test      # the next start only
powershell -ExecutionPolicy Bypass -File install.ps1 persist   # every start
powershell -ExecutionPolicy Bypass -File install.ps1 remove    # undo
```
