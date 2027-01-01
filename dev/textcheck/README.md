<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Text Check for Windows

Nexus Text Check for Windows shows what is wrong with the suite's text. It runs the suite's text check,
`tools/text_check.py`, on the whole suite or on a file or folder you choose. It lists the files with problems, the worst
first, and counts the problems of each check. Select a file to see its problems. Each problem shows its line, and a
suggestion when the check has one.

Nexus Text Check is a development app. It runs from the checkout it lives in. It has no releases of its own.
Start it from [Nexus Dashboard for Windows](../dash), or use these commands:

| | Windows |
|---|---|
| Open it | `dev\textcheck\run.ps1` |
| Start-menu entry and Desktop shortcut | `dev\textcheck\install.ps1` (`--no-desktop-shortcut`, `--uninstall`, `--uninstall --purge`) |

The installer does not copy the app. The entry starts the app of the checkout you installed it from.

How to use it: [Text Check in the wiki](https://robertotorino.github.io/bc250-windows/development/dashboard/#text-check).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
