<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-tray-arrow-down:</span>

# Install

Install the portal, not each app on its own. The portal installs, updates and removes the apps for you. Python and Qt
come with the portal's program, so there is nothing else to install.

1. Download `{{ portal_tag }}.zip` and `SHA256SUMS` from the
   [portal's release page](https://github.com/RobertoTorino/bc250-windows/releases/tag/{{ portal_tag }}).
2. Open PowerShell in the folder you downloaded them to.
3. Paste these lines:

```powershell
(Get-FileHash {{ portal_tag }}.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]
Expand-Archive {{ portal_tag }}.zip . -Force
powershell -ExecutionPolicy Bypass -File {{ portal_tag }}\install.ps1
```

The first line prints `True` when the download is intact. On `False`, download both files again. The second line
unpacks the portal. The third line installs it.

Run it as your own user. The installer refuses an administrator's window, because everything goes in your own
folders. Nothing goes in the registry.

The installer puts these in place:

- the portal in `%LOCALAPPDATA%\bc250-windows-suite\portal\app`
- a Start-menu entry in a **BC250 Windows Suite** folder
- a Desktop shortcut to the portal
- Win Board Test and Win Quickfix, which come in the portal's zip, each with its own installer

Install the other apps from the portal. The Releases page also lists other releases. Those are the app downloads the portal
uses, and you do not need them. What goes where: [Portal](portal.md).

## Options

Add an option to the last line, after `install.ps1`:

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Only the Start-menu entry, no Desktop shortcut |
| `--uninstall` | Removes the portal. The apps it installed stay, and the installer names them. Your settings stay |
| `--uninstall --purge` | Also removes the settings. What the portal remembers goes too, when no app it installed is left |

To remove the portal, run the installer of the release you have with `--uninstall`. It is in the folder you unpacked.
After the portal updated itself, it is in `%LOCALAPPDATA%\bc250-windows-suite\portal\portal-update\`. Remove the apps
from the portal first, because the portal's installer does not remove them. Board Test and Quickfix have no Uninstall
in the portal. Their installers are in `%LOCALAPPDATA%\bc250-windows-suite\portal\releases\`.

What each app does: [The apps](apps/index.md).
