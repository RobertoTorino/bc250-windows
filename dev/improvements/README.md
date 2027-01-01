<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Improvements for Windows

Nexus Improvements for Windows keeps the issues of the suite's apps in three lists:

- the open issues
- the done issues
- what another suite still needs from this one

The issues are in `issues.json` in this folder.

Nexus Improvements is a development app. It runs from the checkout it lives in. It has no releases of its own.
Start it from [Nexus Dashboard for Windows](../dash), or use these commands:

| | Windows |
|---|---|
| Open it | `dev\improvements\run.ps1` |
| Start-menu entry and Desktop shortcut | `dev\improvements\install.ps1` (`--no-desktop-shortcut`, `--uninstall`, `--uninstall --purge`) |

The installer does not copy the app. The entry starts the app of the checkout you installed it from.

How to use it: [Improvements in the wiki](https://robertotorino.github.io/bc250-windows/development/dashboard/#improvements).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
