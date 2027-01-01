<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Garbage Remover](../assets/garbage/win-garbage.webp){ .app-logo }

# Win Garbage Remover

Win Garbage Remover frees space on your disk. It shows the garbage on this machine and deletes what you check. Garbage
is files nobody needs again, which fill up a disk over time. The app finds crash dumps, old temporary files, caches and
the Recycle Bin.

## Install

Install it from the portal, on the **System** tab. The portal also updates and removes it.

To install it on its own, download `win-garbage-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-garbage-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-garbage-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-garbage-v<x.y.z>\install.ps1
```

Run it as your own user, not as administrator. Afterward the installer asks whether to remove the download.

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Adds no Desktop shortcut. You still get the Start-menu entry and the hourly check |
| `--uninstall` | Removes the app and its hourly check, and keeps the settings and the log |
| `--uninstall --purge` | Also removes the settings and the log |

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-garbage\app\` | The program, `Win-Garbage-Remover.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-garbage\win-garbage.log` | The log. It names each place you chose to delete, with its size |
| `%LOCALAPPDATA%\bc250-windows-suite\win-garbage\notified.json` | When the hourly check last told you, and how much there was |
| `%APPDATA%\bc250-windows-suite\win-garbage.ini` | The settings |
| `Win Garbage Remover hourly check.lnk` in your Startup folder | Starts the hourly check when you sign in |

## The window

Three boxes stand at the top:

- **Can be removed** is the size of everything the app found. Its frame is orange from 1 GB on. It is green when there
  is nothing.
- **Checked** is the size of the checked rows.
- **Places** counts the checked rows and all rows.

Below the boxes is a row for each place that holds 1 MB of garbage or more. The largest place comes first. The Recycle
Bin has a row as soon as it holds a file of any size. A row shows the place's name, its folder, the number of files and
the size. Hold the pointer over a row to read what the files are.

The symbols under the title do this:

- the bin empties the checked places, after a question
- the round arrows look for garbage again
- the info symbol tells you about the app

With a controller, the d-pad goes from row to row and **A** checks or unchecks one.

## Delete garbage

1. Uncheck the places you want to keep. Every row is checked each time the app looks for garbage.
2. Choose **Delete**, the bin. It lists the checked places with their sizes.
3. Choose **Delete** again to empty them, or **Cancel** to delete nothing.

What you delete here does not go to the Recycle Bin, so you cannot get it back. Only the content of a folder goes, and
the folder itself stays. Windows itself empties the Recycle Bin, on every drive.

Every place belongs to you, so nothing needs an administrator. A file that a program still uses stays. The line at the
bottom of the window then tells you. For each place it names the first file or folder that stayed and counts the others.

## What it finds

| What | Where | What goes |
|---|---|---|
| **Crash dumps** | `%LOCALAPPDATA%\CrashDumps` | The `.dmp` files in it |
| **Windows' error reports** | `%LOCALAPPDATA%\Microsoft\Windows\WER` | What is in `ReportArchive` and `ReportQueue` |
| **Steam's crash dumps** | `dumps` in Steam's folder | What is in it |
| **Temporary files** | `%TEMP%` | What did not change for a day |
| **pip's download cache** | `%LOCALAPPDATA%\pip\cache` | What is in it |
| **uv's download cache** | `%LOCALAPPDATA%\uv\cache` | What is in it |
| **VS Code's extension downloads** | `%APPDATA%\Code\CachedExtensionVSIXs` | What is in it |
| **The local CI's cache** | Each `%LOCALAPPDATA%\*-ci-local` folder | What is in it |
| **Recycle Bin** | Every drive | What you deleted in Explorer |

A place shows only when it is on this machine. The app finds Steam's folder in Steam's own registry key. It only reads
the key.

An environment variable can name another folder for a cache, and the app then looks in that folder. The variable is
`PIP_CACHE_DIR` for pip and `UV_CACHE_DIR` for uv.

Crash dumps and error reports can help you solve a problem, but they are garbage to this app too. Uncheck them every
time you delete, until you have solved the problem.

### For work on the suite

The app leaves out two folders in `%TEMP%`. `tools/clean_caches.py` looks after them before every local CI run:

- `pytest-of-<your user name>`, the test runs of pytest
- `claude`, the scratch folders of an assistant

The local CI keeps its venvs and downloads between runs, in `bc250-windows-ci-local`. `tools/clean_caches.py` only
removes a venv there that no run used for a week. **The local CI's cache** removes the whole content, and the next run
builds it again. Uncheck the row while a run is going.

Claude Code's conversations are not garbage, so the app never lists them. Claude Code needs them to continue an old
conversation. It deletes old ones itself, after the number of days in its `cleanupPeriodDays` setting.

## The hourly check

The hourly check tells you when garbage piles up. It looks once an hour while you are signed in, even with the window
closed. The first look comes 2 minutes after you sign in. When there is 1 GB of garbage or more, Windows shows a
notification. It names the total and the three largest places. Click it to open the window.

The check tells you once a day, or sooner when the garbage grew by another GB. It deletes nothing.

The installer puts the check's shortcut in your Startup folder. To stop only the check, turn off **Win Garbage Remover
hourly check** in Windows' Settings, under **Apps** and then **Startup**. A check that runs already goes on until you
sign out. Removing the app removes the check too.
