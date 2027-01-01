<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-f5a524)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](../LICENSE)
![Platform: BC-250 · Windows](https://img.shields.io/badge/platform-BC--250%20%C2%B7%20Windows-f5a524)

# recovery-later.ps1

This script is for a later version of Win GPU Driver. The app does not use it, and a release does not ship it.

Today the app only practices these steps. Its `gpu_driver/recovery.py` shows mock output and changes nothing. This
script holds the real steps:

- check the board before a driver install
- make a restore point, and go back to one
- back up Windows to another drive, and restart to put a backup back
- restart the board, into the BIOS or into Safe Mode

**Without `-Practice`, every action but `check` changes Windows or restarts the board.** Try an action with
`-Practice` first. The script then prints the changes and makes none of them:

```powershell
powershell -ExecutionPolicy Bypass -File apps\driver\later\recovery-later.ps1 check
powershell -ExecutionPolicy Bypass -File apps\driver\later\recovery-later.ps1 point -Practice
```

The script needs a PowerShell window opened as administrator. Its first lines list all the actions.

To use it in the app, rename it to `recovery.ps1`, move it to `apps/driver/` and let `gpu_driver/recovery.py` run it.
Issue 100 of Nexus Improvements has the plan and the list of requested checks.
