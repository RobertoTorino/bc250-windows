<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Dependencies for Windows

Nexus Dependencies shows the Python packages and external tools of the suite's apps installed on this machine. It shows
which apps use them, and what is missing or must be updated. It names the known vulnerabilities from OSV.dev. It also
shows the updates of the machine:

- what winget can upgrade
- Rust, when rustup is installed
- the development venv
- the firmware and the emulators the suite's apps work with
- the releases the apps pin

**Fix** installs the missing tools that an app needs, when winget has them. It also installs the updates from winget,
Rust and the development venv. It shows every command first and asks. An hourly check notifies you when something needs
you.

Nexus Dependencies is a development app. It runs from the checkout it lives in and has no releases of its own.
Start it from [Nexus Dashboard for Windows](../dash), or:

| | Windows |
|---|---|
| Open it | `dev\deps\run.ps1`. With `--fix`, it offers Fix as soon as the check is done. With `--hourly`, it runs the hourly check. |
| Start-menu entry, Desktop shortcut and hourly check | `dev\deps\install.ps1` (`--no-desktop-shortcut`, `--uninstall`, `--uninstall --purge`) |

The installer does not copy the app. The entry starts the app of the checkout you installed it from. The app's catalog of
the suite is `nexus_deps/catalogs/bc250-windows.toml`.

How to use it: [Deps in the wiki](https://robertotorino.github.io/bc250-windows/development/dashboard/#deps).

## License

GPL-3.0-or-later, see [LICENSE](LICENSE).
