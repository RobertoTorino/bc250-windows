<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Website for Windows

Nexus Website for Windows writes an article that presents the portal and every app in it. The article is a web page
to share. It takes the apps from the portal's `apps.toml` and the words from `nexus_website/copy.md`. That way it keeps
up with the suite. The article shows stills of the portal. It links to:

- the latest release
- the wiki
- the Portal Tour
- GitHub

Nexus Website is a development app. It runs from the checkout it lives in and has no releases of its own. Start it from
[Nexus Dashboard for Windows](../dash), or with these commands:

| | Windows |
|---|---|
| Open it | `dev\website\run.ps1` |
| Start-menu entry and Desktop shortcut | `dev\website\install.ps1` |

The installer takes these options:

- `--no-desktop-shortcut` adds only the Start-menu entry
- `--uninstall` removes the entry, the shortcut and their icon
- `--uninstall --purge` also removes the settings, the log and the preview

The installer does not copy the app. The shortcuts start the app from the checkout you installed it from.

How to use it: [Website in the wiki](https://robertotorino.github.io/bc250-windows/development/dashboard/#website).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
