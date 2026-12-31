<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Garbage Remover](../assets/garbage/win-garbage.webp){ .app-logo }

# Win Garbage Remover

Win Garbage Remover shows the garbage on this machine and deletes what you check. Garbage is files nobody needs again,
which fill up a disk over time. They are crash dumps, old temporary files, caches and the Recycle Bin.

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
| `--no-desktop-shortcut` | Adds the Start-menu entry only |
| `--uninstall` | Removes the app and its hourly check, and keeps the settings and the log |
| `--uninstall --purge` | Also removes the settings and the log |

## Files

| Where | What |
|---|---|
| `%LOCALAPPDATA%\bc250-windows-suite\win-garbage\app\` | The program, `Win-Garbage-Remover.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-garbage\win-garbage.log` | The log. It names each place that was deleted, with its size |
| `%LOCALAPPDATA%\bc250-windows-suite\win-garbage\notified.json` | When the hourly check last told you, and how much there was |
| `%APPDATA%\bc250-windows-suite\win-garbage.ini` | The settings |
| `Win Garbage Remover hourly check.lnk` in your Startup folder | Starts the hourly check when you sign in |

## The window

Three boxes stand at the top:

- **Can be removed** is the size of everything that was found. Its frame is orange from 1 GB on, and green when there is
  nothing.
- **Checked** is the size of the rows that are checked.
- **Places** counts the checked rows and all rows.

Below them is a row for each place that holds 1 MB of garbage or more, the largest first. The Recycle Bin shows whenever
it holds a file, however small. A row has the place's name, its folder, the number of files and the size. Hold the pointer
over a row to read what the files are.

The symbols under the title do this:

- the bin deletes the checked places, after a question
- the round arrows look for garbage again
- the info symbol tells about the app

With a controller, the d-pad goes from row to row and **A** checks or unchecks one.

## Delete garbage

1. Uncheck the places you want to keep. Every row is checked at first.
2. Choose **Delete**, the bin. It lists the checked places with their sizes.
3. Choose **Delete** again to empty them, or **Cancel** to delete nothing.

The folders themselves stay, and only their content goes. The Recycle Bin is emptied through Windows itself, on every
drive. What you delete here does not go to the Recycle Bin, so you cannot get it back.

Every place belongs to you, so nothing needs an administrator. A file that a program still uses stays. The line at the
bottom of the window names what was not deleted.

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

A place shows only when it is on this machine. The app finds Steam's folder in Steam's own registry key. It only reads the
key. uv's cache is the folder `UV_CACHE_DIR` names when that variable is set, and pip's the one of `PIP_CACHE_DIR`.

The crash reports of a problem you still want to solve are garbage to this app too. Uncheck them until it is solved.

### For work on the suite

Two folders in `%TEMP%` are left out. `tools/clean_caches.py` looks after them before every local CI run:

- `pytest-of-<your user name>`, the test runs of pytest
- `claude`, the scratch folders of an assistant

The local CI's cache holds the venvs and the downloads the local CI keeps between runs, in `bc250-windows-ci-local`.
`tools/clean_caches.py` only removes a venv that no run used for a week. This row removes all of it, and the next run
builds it again. Keep the row while a run is going.

Claude Code's conversations are not garbage, so the app never lists them. Without them an old conversation cannot be
continued. Claude Code deletes old ones itself, after the days in its `cleanupPeriodDays` setting.

## The hourly check

The app looks once an hour while you are signed in, even with its window closed. The first look comes 2 minutes after you
sign in. When there is 1 GB of garbage or more, Windows shows a notification. It names the total and the three largest
places. A click opens the window.

It tells you once a day, or sooner when the garbage grew by another GB. It deletes nothing.

The installer puts its shortcut in your Startup folder. To stop only the check, turn off **Win Garbage Remover hourly
check** in Windows' Settings, under **Apps** and then **Startup**. Removing the app removes the check too.
