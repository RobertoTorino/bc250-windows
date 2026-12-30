<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Garbage Remover for Windows

Nexus Garbage Remover for Windows finds the garbage on this machine and shows each place with its size:

- crash dumps and Windows' error reports
- Steam's crash dumps
- old temporary files
- the download caches of pip, uv and VS Code
- the local CI's cache
- the Recycle Bin

**Delete** lists the places first, each marked to go. You uncheck what you keep, and only the rest is deleted.
Nexus Garbage Remover is a development app. It runs from the checkout it lives in and has no releases of its own.
Start it from [Nexus Dashboard for Windows](../dash), or with `dev\garbage\run.ps1` in PowerShell.

How to use it: [Garbage Remover in the wiki](https://robertotorino.github.io/bc250-windows/development/dashboard/#garbage-remover).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
