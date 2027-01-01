<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Logwatch Manager](../assets/logwatch/win-logwatch.webp){ .app-logo }

# Logwatch Manager

!!! warning "Changes the board"
    The app changes nothing until you choose Turn on. Turn on copies the program to the folder
    bc250-windows-suite\Logwatch Service in Program Files. It makes the folder bc250-windows-suite\logwatch in
    ProgramData for the logs. It adds a Windows service, Logwatch Service, with a task that tells you when the service
    failed. The service starts with Windows, runs with all rights and changes nothing it reads. It reads the GPU
    driver's log, Windows' events and crash reports, and the apps' logs. It also reads the start log of EFI
    Bootloader's program and the logs of some other programs. While you are signed in, it also runs a small helper with
    your own rights. The helper sees what happens to the windows, the screen and the devices. Turn off removes the
    service, its helper, the task and the copy. The logs stay. Turn on and Turn off need an administrator's approval.
    Windows asks again at each update of the app, so the service gets the new version too. The service stays after a
    restart or a power off. The app writes nothing to the BIOS, the CMOS or the EFI partition. Removing the app removes
    the service too.

Logwatch Manager keeps a record of what happens on your **AMD BC-250**. After a freeze or a crash, you can still read
what happened just before it. The app keeps these logs on the disk, and searches them all at once:

- the GPU driver's log
- Windows' logs
- the logs of the suite's apps
- the logs of the games

It has two parts:

- **Logwatch Service** records. It runs in the background from the start of Windows.
- **Logwatch Manager** is the window. It searches what the service recorded.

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

While the service is there, Windows asks for an administrator when you remove the app. If you refuse, everything stays.

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-logwatch\app\` | The program, `Logwatch-Manager.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-logwatch\win-logwatch.log` | The app's own log |
| `%LOCALAPPDATA%\bc250-windows-suite\win-logwatch\windows.log` | What the helper saw of the windows, the screen and the devices |
| `%LOCALAPPDATA%\bc250-windows-suite\win-logwatch\screens.json` | The last description each screen gave of itself. The helper compares it with the new one after a restart |
| `%APPDATA%\bc250-windows-suite\win-logwatch.ini` | The settings |
| `%APPDATA%\bc250-windows-suite\win-logwatch-ignored.json` | The lines you ignore |
| `%ProgramFiles%\bc250-windows-suite\Logwatch Service\` | The service's copy of the program |
| `%ProgramData%\bc250-windows-suite\logwatch\days\` | The recorded logs. Each day has its lines (`.jsonl`), their index (`.db`) and the counters (`.csv`) |
| `%ProgramData%\bc250-windows-suite\logwatch\` | How far the service read each log, how often it skipped an ignored line, and its own log. Only you and an administrator can read this folder |

## Turn it on

1. Open the **Service** page.
2. Choose **Turn on**, and allow it when Windows asks.

Recording starts at once, and again at every start of Windows. The app then counts down 3 seconds and closes, because
the service does not need it. It stays open while the dashboard shows.

An update of the app updates the service too. Windows asks for an administrator then. If you refuse, the old service
keeps running, and the first box says **Old version**. Choose **Turn on** to update it later.

The first time, the service also reads what Windows still has of the last weeks. That takes about two minutes.

**Turn off** stops the recording. The logs stay.

## When the service fails

Windows starts the service again when it crashes or ends with an error. It waits 5 seconds the first time, then 30, then
60.

The service also watches itself. When it can record nothing for 5 minutes, it ends itself, so that Windows starts it
again. The first reading after a start may take 30 minutes. Lines that the service cannot write have to wait. It writes
them once the disk works again.

You get a message when the service failed:

- **It failed and was started again.** Lines from that moment can be missing.
- **It does not run.** Nothing is recorded. Open the **Service** page and turn it off and on again.

Over the portal and the suite's own apps, the message stands at the bottom of the screen for 12 seconds. Anywhere else,
it is a message of Windows. It waits while a game or another program is full screen. The same message comes once an hour
at most. You get none when you choose **Turn off**, or when **Notifications: CRITICAL** is off.

A task in Windows' Task Scheduler, BC250 Logwatch Service, starts the app for this message. It uses your own rights. It
starts at two moments only:

- when Windows logs that the service failed
- a minute after you sign in, to see whether the service runs

## What is recorded

| Log | What is in it |
|---|---|
| Driver | Every line of the GPU driver's log. The driver keeps only its last lines, in memory. The service puts them on the disk. While **Record** in [Win GPU Driver](driver.md) is on, you also get what the driver writes about each program that draws. Those lines have the program's name |
| sbl | Each start of the board, with the step it reached. This needs the sbl, a small program that [EFI Bootloader](bootloader.md) installs |
| System | Windows' events and crash reports, what happens to the windows, the screen and the devices, and the drivers Windows installs |
| Apps | The logs of the suite's apps, and the steps of a benchmark series |
| Games | What the emulators print, and 3DMark's log |
| Counters | Numbers that the service writes each second. They cover temperatures, load, clocks, memory, the drive, the network and the busiest program. You see them on the page [Recorder](#recorder) |
| Network | Which program connects to which address |

A line of the suite's own apps starts with tags: `Logwatch | ERROR | Win Game Loader |`. So you can search for a level
or an app's name.

While [Win Game Benchmark](benchmark.md) runs a series of a game, the service takes as little as possible from the
board. It then reads only these:

- the driver's log
- Windows' events
- the crash reports
- what the helper sees of the windows, the screen and the devices

During a driver test, the service records everything, the same in each run. Only the log check waits.

### What you find when something goes wrong

This table has only what Logwatch recorded at least twice on a real board. A name in the last column is a finding on the
**Findings** page. You find the rest on **Search**.

| What goes wrong | Does Logwatch see it | Where you find it |
|---|---|---|
| A game or program crashes | Yes, with the file it crashed in | Crashed in |
| A game or program hangs and is closed | Yes | Stopped responding and was closed |
| The GPU stops answering, or the screen goes black, and Windows makes a report | Yes, with the report's code | GPU timeout, The GPU driver failed, Black screen, each with Windows report 0x |
| The recording ends without a normal stop | Yes, with the time of its last sign | The recording was cut off |
| Another program comes to the front | Yes, which one | System, search for `came to the front` |
| The resolution or the scale of the screen changes | Yes, from what to what | System, search for `The screen changed` |
| The network goes away while the board is on | Yes, with how long it was gone | The network was gone |
| The TV or monitor is disconnected | Yes, with its name | The name, with `is gone` |
| Windows installs the GPU driver | Yes, every step | System, search for `Driver install` |
| One of our own apps fails | Yes, the error | The app's name, with the error |
| The sound drops out for a moment | No, that log is off in Windows | |
| A scheduled task fails | No, that log is off in Windows | |

### What is left out

| Log | Why |
|---|---|
| Windows' Security log | about who signs in and who may do what, not about what goes wrong |
| Other logs of PowerShell | whole scripts, thousands of lines a day. The errors are read from PowerShell's own log |
| Event logs that are off | off in Windows, so nothing is written. The service reads it by itself once it is on |
| Trace logs | a trace for developers, thousands of events a second, and off in Windows |
| Files of traces | a trace in Windows' own form, no lines |
| Memory dumps | a memory dump, no lines |
| `DumpStack.log` | Windows' own note of a memory dump, in the root of the drive |
| Crash reports of programs | a program's crash, which is in the Application log |
| Windows' own log files | Windows' setup, updates and databases. What goes wrong there is in the event logs |
| Microsoft's folders | a part of Windows, its faults are in the event logs |
| Microsoft Store | an app of the Microsoft Store, its own file |
| An old Windows and the Recycle Bin | of a Windows that is gone, or thrown away |
| Browsers | a browser's own database, no log |
| Unpacked folders in Temp | a folder that a program unpacked for itself |
| Steam's browser | of Steam's service and its browser. What fails there is in Steam's own logs |
| 3DMark Demo | of the 3DMark from Steam, which gives no score. The full 3DMark has its own log |
| Google, Git, AMD and Vulkan | an installer or an updater |
| NVIDIA | a library inside a game, which finds no card of NVIDIA here |
| Crash files of our apps | an app that ended by itself writes it into its own log at its next start |
| `service.log` | Logwatch Service's own |
| Copies | a copy that the GPU driver's installer kept, a copy that a script of ours kept, a copy that a test of ours kept |
| A developer's files | the developer's own folders, what a developer's tool printed or brought along, a developer's tool or a file of the user's own |

The service also leaves out the log settings inside the GPU driver's files. They are options for the driver's developer.

### The log check

A new driver, a Windows update or a new program can bring a log that nobody knows about. So the service looks for new
logs itself. It looks at:

- all event logs of Windows, also the ones that are off
- the log settings inside the GPU driver's files
- the log files on the Windows drive that changed in the last 30 days

For each log it finds, the service knows whether it reads the log, or why it leaves it out. A log without such a
decision gets a line that starts with `Log check`. You see that line once for each new log. A new log of Windows or the
driver is also on the Findings page. Another program's log is not, because it is no fault of the board.

The check runs 5 minutes after the service starts, when Windows, the driver or one of the suite's apps changed. It also
runs after a program was installed, and once a week. It reads for about half a minute in the background, and never during
a benchmark series. It changes nothing.

The check cannot see a program that writes no log at all. It also does not look on other drives.

If you are a developer, you find the decisions in `apps/logwatch/logwatch_manager/known_logs.py`. To see every log with
its decision, run `python -m logwatch_manager --check-logs` in the folder `apps/logwatch` of the checkout. Run it as an
administrator.

## Search

The page is empty until you search. Type a word and press Enter. An empty field finds every line. With a controller,
press A on the field to open Windows' touch keyboard.

- With more than one word, you find the lines that have them all.
- Put words between quotation marks to find them as one text: `"restart of"`.
- A part of a word counts too.

The number of lines found stands at the right in the field. The table shows the newest 500.

Many lines come again and again. While **Grouped** is lit, the table shows such a line once. You see how many times it
came and when it came last. Only the date and time may differ. Choose **Grouped** again to see each line apart.

| Filter | What it does |
|---|---|
| **All**, **Driver**, **sbl**, **System**, **Apps**, **Games** | Which logs you see. You can choose more than one |
| **7 days** | Which time: the last hour, 24 hours, 7 days, 4 weeks, or a date and time of your own |
| **CRITICAL**, **ERROR**, **WARNING**, **INFO** | Which levels you see |
| **Grouped** | Shows the same line once, with its number of times. This is on when the app starts |
| **All names** | Shows one app, game, program or part of Windows |
| **Case: Off** | Finds the word in any case. Choose it once for only capitals (**Case: ABC**), and once more for only small letters (**Case: abc**) |
| **Masked** | Hides names, addresses, accounts and serial numbers in the table. This is on when the app starts |

Press A on a line to open a menu:

| Choice | What it does |
|---|---|
| **Lines around it** | Shows every log from one minute before the line to one minute after it |
| **All 12 times** | Shows every time the line came in the period you searched, for a line that came more than once |
| **Ignore: known issue** | Stops recording the line, because you know the problem and cannot fix it |
| **Ignore: false positive** | Stops recording the line, because nothing is wrong |

## Ignored

Ignore a line only when you are sure about it. From then on, Logwatch Service skips it. The line is not in the logs, and
gives no finding and no message. You cannot get the skipped lines back later.

The service skips only a line that is exactly the same. Only the date and time may differ. It still records the same
error with another code. What it recorded before stays until its retention ends.

The **Ignored** page lists these lines. You see why you ignore each line, since when, and how many times the service
skipped it. Press A on a line to record it again. The list holds 200 lines at most.

## Findings

This page lists what went wrong, in plain words. The same finding stands there once, with how many times it came. Press
A on a finding to open the lines around it.

Findings are, among others:

- a program or game that crashed, with the file it crashed in
- a program that stopped responding
- a GPU timeout, and a black screen that Windows made a report of
- an error in one of our own apps

## Recorder

This page shows what the board did in the minutes before a freeze or a crash. It reads the counters, the numbers that
Logwatch Service writes each second.

The three boxes at the top show:

- **From**, the first second
- **Until**, the last second
- **Busiest program**, the program that was the busiest most often

Hold the pointer over the last box to see the next programs.

Below the boxes, each value has three numbers:

- **Last** is the value in the last second.
- **Lowest** and **Highest** are its limits in those minutes.

A dash means that there is no number for that value. The board does not report every value all the time. Lines of an
older version of the service have fewer values.

Choose the clock at the top to set which minutes you see:

| Choice | What you see |
|---|---|
| **The last minutes** | The last 10 minutes. The page keeps up with the recording |
| **Around a time** | 5 minutes before and 5 minutes after a time you choose |
| A fault, with its date and time | The 10 minutes up to the last recorded second before it |

The menu has the 8 newest faults that still have counters. A fault is a finding with the level CRITICAL, or a recording
that stopped without a normal end.

| Value | What it is |
|---|---|
| **Threads waiting** | Work that was ready while every CPU thread was busy |
| **Committed** | Memory that Windows promised to programs, in RAM or in the page file |
| **Page file in use** | How full the page file is |
| **Pages read** | Pieces of memory that Windows read back from the drive, each second. A high number makes everything slow |
| **Its own memory** and **Shared memory** | The GPU's part of the memory, and what it uses of the rest |
| **Whole chip** | The power of the CPU and the GPU together |

The service writes no counters while **Logging: Full** or the log **Counters** is off. It also writes none while
[Win Game Benchmark](benchmark.md) runs a series of a game.

With a controller, press A to open the lists for the day, the hour and the minute.

## The dashboard

The dashboard is a see-through window on top of the others. Choose **Show dashboard** on the **Service** page to open
it. It shows:

- how many CRITICAL, ERROR and WARNING lines there are
- whether the service runs
- the last 25 lines

Drag it where you want it. It does not show over a game that runs in exclusive full screen.

At its top right are three symbols:

- **Minimize** leaves a small bar with the number of CRITICAL, ERROR and WARNING lines. The left symbol in the bar opens
  the dashboard again. The right one closes it.
- **Full screen** makes it as large as the screen. The symbol in the same place then makes it small again.
- **Close** hides it.

## Settings

The menu at the top right has these settings:

| Setting | What it does |
|---|---|
| **Logging: Full** | When on, the service records everything. When off, it records only WARNING, ERROR and CRITICAL, without the counters and the network |
| **Logs** | Turns each of the seven logs on or off |
| **Retention** | How many weeks the logs stay: 1, 2, 3 or 4. When all the logs together pass 2 GB, the oldest days go too |
| **Notifications: CRITICAL** | Gives a message of Windows for a new CRITICAL line, or when the service failed. Over the portal and the suite's apps, it stands at the bottom of the screen. While a game is full screen, the message waits |
| **Purge all logs** | Deletes everything that the service recorded. The apps' own logs stay |

## Privacy

The app and the service send nothing. Everything stays on your own disk, in a folder that only you and an administrator
can read.

The service writes the logs as they came. They can hold private things:

- names and network addresses
- the titles of your games
- the titles of your windows and the words of error messages, such as the name of a folder or a web page you have open
- the name of the busiest program in each second, in the counters

The app has no function to share the logs. While **Masked** is lit, the table hides what is private. That helps when
others look along:

| What | In the table |
|---|---|
| Your username, also in a path, the name of the PC, your accounts | `<user>`, `<pc>`, `<account>` |
| Email, IP and MAC addresses | `<e-mail>`, `<address>`, `<network card>` |
| Serial numbers | `<serial>` |
| Passwords, tokens and license keys | `<key>` |
| The titles of windows and the words of messages | `<left out>` |

The mask knows a key by its form, or by the word in front of it, such as `password=`. It cannot know every private word.
The name of a file or a network, for example, still shows.
