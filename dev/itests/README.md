<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Installer Tests

Nexus Installer Tests runs the suite's installer tests, `tools/installer-tests/*.ps1`, one at a time. Its window
shows their live output and the result of each test.

This development app has no releases of its own. It runs from the checkout it lives in. Start it from
[Nexus Dashboard for Windows](../dash), or use these commands:

| | Windows |
|---|---|
| Open it | `dev\itests\run.ps1` |
| Start-menu entry and Desktop shortcut | `dev\itests\install.ps1` (`--no-desktop-shortcut`, `--uninstall`, `--uninstall --purge`) |

The installer does not copy the app. The entry starts the app of the checkout you installed it from.

How to use it: [Installer tests in the wiki](https://robertotorino.github.io/bc250-windows/development/dashboard/#installer-tests).

## License

GPL-3.0-or-later, see [LICENSE](LICENSE).
