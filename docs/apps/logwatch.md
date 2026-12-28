<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Logwatch Manager](../assets/logwatch/win-logwatch.webp){ .app-logo }

# Logwatch Manager

!!! warning "Changes the board"
    The app changes nothing until you choose Turn on. Turn on copies the program to the folder
    bc250-windows-suite\Logwatch Service in Program Files. It makes the folder bc250-windows-suite\logwatch in
    ProgramData for the logs. It adds a Windows service, Logwatch Service, with a task that tells you when the service
    failed. The service starts with Windows, runs with all rights and changes nothing it reads. It reads the GPU
    driver's log, Windows' events and crash reports, the start log of EFI Bootloader's program and the apps' logs. Turn
    off removes the service, the task and the copy, and keeps the logs. Turn on and Turn off need an administrator's
    approval, and the service stays after a restart or a power off. The app writes nothing to the BIOS, the CMOS or the
    EFI partition. Uninstalling the app removes the service.

Logwatch Manager keeps the logs of the GPU driver, Windows, the suite's apps and the games of the **AMD BC-250** on the
disk, and searches them at once. After a freeze or a crash you can still read what happened just before it.

It has two parts:

- **Logwatch Service** records. It runs in the background from the start of Windows.
- **Logwatch Manager** is the window. It searches what was recorded.

## Install

Install it from the portal, on the **System** tab. The portal also updates and removes it.

To install it on its own, download `win-logwatch-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-logwatch-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-logwatch-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-logwatch-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app and Logwatch Service, and keeps the settings and the logs |
| `--uninstall --purge` | Also removes the settings and the logs |

While the service is there, uninstalling asks for an administrator. When you refuse, everything stays.

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-logwatch\app\` | The program, `Logwatch-Manager.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-logwatch\win-logwatch.log` | The app's own log |
| `%APPDATA%\bc250-windows-suite\win-logwatch.ini` | The settings |
| `%APPDATA%\bc250-windows-suite\win-logwatch-ignored.json` | The lines you ignore |
| `%ProgramFiles%\bc250-windows-suite\Logwatch Service\` | The service's copy of the program |
| `%ProgramData%\bc250-windows-suite\logwatch\days\` | The recorded logs: each day has its lines (`.jsonl`), their index (`.db`) and the counters (`.csv`) |
| `%ProgramData%\bc250-windows-suite\logwatch\` | How far each source was read, how often an ignored line was skipped, and the service's own log. Only you and an administrator can read this folder |

## Turn it on

1. Open the **Service** page.
2. Choose **Turn on**, and allow it when Windows asks.

Recording starts at once, and again at every start of Windows. The app then counts down 3 seconds and closes, because
the service does not need it. It stays open when the dashboard shows. After an update of the app the first box says
**Old version**. Choose **Turn on** again, so the service gets the new version too.

The first time, the service also reads what Windows still has of the last weeks. That takes about two minutes.

**Turn off** stops the recording. The logs stay.

## When the service fails

Windows starts the service again when it crashes or ends with an error. It waits 5 seconds, then 30, then 60. When
nothing could be recorded for 5 minutes, the service ends itself, so Windows starts it again. The first reading after a start
has 30 minutes. Lines that could not be written wait, and are written once it works again.

You get a message when the service failed:

- **It failed and was started again.** Lines from that moment can be missing.
- **It does not run.** Nothing is recorded. Open the **Service** page and turn it off and on again.

On top of the portal and the suite's own apps the message stands at the bottom of the screen for 12 seconds. Otherwise, it is
a message of Windows. It waits while a game or another program is full screen. The same one comes once an hour at most.
**Turn off** gives none. With **Notifications: CRITICAL** off, these messages stay away too.

The task BC250 Logwatch Service in Windows' Task Scheduler starts the app for this message, with your own rights. It starts
only when Windows logs that the service failed, and a minute after you sign in, to see whether the service runs.

## What is recorded

| Log | What is in it |
|---|---|
| Driver | Every line of the GPU driver's log. The driver keeps only its last lines in memory, and the service puts them on the disk |
| sbl | Each start of the board, with the step it reached. This needs [EFI Bootloader](bootloader.md)'s program |
| System | Windows' events, except those of Security and PowerShell, and Windows' crash reports |
| Apps | The logs of the suite's apps |
| Games | What the emulators print |
| Counters | Temperatures, load, clocks and memory, each second |
| Network | Which program connects to which address |

A line of our own apps starts with tags: `Logwatch | ERROR | Win Game Loader |`. So you can search for a level or an
app's name.

While [Win Game Benchmark](benchmark.md) runs a series, the service reads only the driver's log, Windows' events and the
crash reports. That way it takes as little as possible from the series.

## Search

The page is empty until you search. Type a word and press Enter. With a controller, A on the field opens Windows' touch
keyboard. An empty field shows every line.

- Several words find the lines that have them all.
- Words between quotation marks are looked for as one text: `"restart of"`.
- A part of a word counts too.

The number of lines found stands at the right in the field. The table shows the newest 500.

Many lines come again and again. While **Grouped** is lit, a line that is the same but for its date and time stands there
once, with how many times it came and when it came last. Choose **Grouped** again to see each line apart.

| Filter | What it does |
|---|---|
| **All**, **Driver**, **sbl**, **System**, **Apps**, **Games** | Which logs. You can choose several |
| **7 days** | The last hour, 24 hours, 7 days, 4 weeks, or a date and time of your own |
| **CRITICAL**, **ERROR**, **WARNING**, **INFO** | Which levels |
| **Grouped** | The same line once, with its number of times. It is on when the app starts |
| **All names** | One app, game, program or part of Windows |
| **Case** | Off, only capitals (ABC) or only small letters (abc) |
| **Masked** | Hides names, addresses, accounts and serial numbers in the table. It is on when the app starts |

A on a line opens a menu:

| Choice | What it does |
|---|---|
| **Lines around it** | Shows every log from one minute before the line to one minute after it |
| **All 12 times** | Shows every time the line came, for a line that came more than once |
| **Ignore: known issue** | The line is not recorded anymore, because it is known and cannot be fixed |
| **Ignore: false positive** | The line is not recorded anymore, because nothing is wrong |

## Ignored

Ignore a line only when you are sure about it. From then on Logwatch Service skips it. It is not in the logs, gives no
finding and no message, and cannot be brought back later. Only a line that is exactly the same is skipped, but for its date
and time. The same error with another code is still recorded. What was recorded before stays until its retention ends.

The **Ignored** page lists these lines, with why, since when and how many times each was skipped. A on a line records it
again. The list holds 200 lines at most.

## Findings

This page lists what went wrong, in plain words. The same finding stands there once, with how many times it came. A on a
finding opens the lines around it.

Findings are, among others:

- a program or game that crashed, with the file it crashed in
- a program that stopped responding, or a DLL that is missing
- a GPU timeout, a blue screen, and a black screen that Windows made a report of
- a board that stopped without a normal shutdown
- a start that hung, from the sbl's log
- an error in one of our own apps

## Share the logs

**Create .zip file** on the **Service** page puts a zip on your Desktop, with the logs of the period chosen on the **Search** page.
The app first masks these in it:

- your username, the name of the PC and your accounts
- email, IP and MAC addresses
- serial numbers

What the machine is, such as the versions of its driver and BIOS, stays readable. Look through the zip before you share it.

## The dashboard

**Show dashboard** opens a small window on top of the others. It shows how many CRITICAL, ERROR and WARNING lines there are,
whether the service runs, and the last 25 lines. Drag it where you want it, and close it with its cross. It does not show over
a game that runs in exclusive full screen.

## Settings

The menu at the top right has these:

| Setting | What it does |
|---|---|
| **Logging: Full** | On: everything is recorded. Off: only WARNING, ERROR and CRITICAL, without the counters and the network |
| **Logs** | Turns each of the seven logs on or off |
| **Retention** | How many weeks the logs stay: 1, 2, 3 or 4. The oldest days also go when all the logs together pass 2 GB |
| **Notifications: CRITICAL** | A message of Windows for a new CRITICAL line, or when the service failed. Over the portal and the suite's apps it stands at the bottom of the screen. While a game is full screen, it waits |
| **Purge all logs** | Deletes everything that was recorded. The apps' own logs stay |

## Privacy

The app and the service send nothing. The logs can hold names, network addresses and the titles of your games, and they are
written as they came. The window and the zip mask them.
