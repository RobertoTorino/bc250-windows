<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Release Tool

Nexus Release Tool is the suite's release front end. It writes the versions, CHANGELOG entries, pins and portal
bump of a release. It also runs the board checks of a portal release. It commits, pushes, tags and starts the
release workflow only when you press the pills of its steps, with one exception. The release starts by itself when CI
passes while the window is open. The tool edits the checkout it lives in, so it is not part of a portal's releases and
has none of its own.

## Start it

From the repository's root, with the checkout's venv ([Set up and test](https://robertotorino.github.io/bc250-windows/development/#set-up-and-test)):

| | Command |
|---|---|
| Open it | `dev\nrt\run.ps1` |
| The overview in the terminal | `dev\nrt\run.ps1 --list` |
| Start-menu entry and Desktop shortcut | `dev\nrt\install.ps1` |

The installer takes these options:

- `--no-desktop-shortcut` adds the Start-menu entry only
- `--uninstall` removes the entry, the shortcut and their icon
- `--uninstall --purge` also removes the settings and the logs

The installer does not copy the app. The entry starts the app of the checkout you installed it from. The tool is never
released and has no version. So the window's header names the checkout's last commit and its time.

How to use it: [Releases in the wiki](https://robertotorino.github.io/bc250-windows/development/releases/).

## License

GPL-3.0-or-later, see [LICENSE](LICENSE).
