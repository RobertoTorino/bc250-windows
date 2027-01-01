<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-tray-arrow-down:</span>

# Install

You install only the portal. The portal then installs, updates and removes the apps for you. Python and Qt come with the
portal's program, so there is nothing else to install.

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
unpacks the portal. The third line installs it. The installer, `install.ps1`, then removes the downloaded zip and
`SHA256SUMS`. The unpacked folder stays.

Run the lines as your own user. The installer refuses to run in an administrator's window, because everything goes in
your own folders. Nothing goes in the registry.

The installer puts these in place:

- the portal in `%LOCALAPPDATA%\bc250-windows-suite\portal\app`
- a Start-menu entry in a **BC250 Windows Suite** folder
- a Desktop shortcut to the portal
- Win Board Test and Win Quickfix, which come in the portal's zip, each with its own installer

Install the other apps from the portal. The Releases page also lists other releases. Those are the app downloads the
portal uses, and you do not need them. [Portal](portal.md) has a list of what goes where.

## Options

Add an option to the last line, after `install.ps1`:

| Option | What it does |
|---|---|
| `--no-desktop-shortcut` | Only the Start-menu entry, no Desktop shortcut |
| `--uninstall` | Removes the portal, Board Test and Quickfix. First it asks about each other app you installed. Your settings stay |
| `--uninstall --purge` | Also removes what the portal remembers, and the settings and logs of the portal, Board Test and Quickfix |
| `--uninstall --all` | Removes the whole suite after one question. With `--purge`, the apps' settings go too |

To remove the portal:

1. Close the portal.
2. Find the installer of the release you have. It is in the folder you unpacked. If the portal has updated itself, look
   in the release's folder in `%LOCALAPPDATA%\bc250-windows-suite\portal\portal-update\`.
3. Run that `install.ps1` with `--uninstall`.

The installer first asks about each other app you installed. Then it removes the portal, Board Test and Quickfix.
[Portal](portal.md#install) has the details.

To see what each app does, open [The apps](apps/index.md).
