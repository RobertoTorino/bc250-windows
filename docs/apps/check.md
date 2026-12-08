<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Board Test](../assets/check/win-check.webp){ .app-logo }

# Win Board Test

Read-only diagnostics of the board. Always installed.

## Install

Install it from the portal, on the **Sustainable** tab. The portal also updates and removes it.

To install it on its own, download `win-check-v<x.y.z>.zip` and `SHA256SUMS` from its release. Then run this in
PowerShell, in that folder:

```powershell
(Get-FileHash win-check-v<x.y.z>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]   # True: the download is intact
Expand-Archive win-check-v<x.y.z>.zip . -Force
powershell -ExecutionPolicy Bypass -File win-check-v<x.y.z>\install.ps1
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
| `%LOCALAPPDATA%\bc250-windows-suite\win-check\app\` | The program, `Win-Board-Test.exe` |
| `%LOCALAPPDATA%\bc250-windows-suite\win-check\win-check.log` | The log |
| `%APPDATA%\bc250-windows-suite\win-check.ini` | The settings |

## The window

The header shows the app's state beside its name and a status box under it; **Refresh** reads again.
