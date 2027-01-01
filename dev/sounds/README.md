<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Sound Lab

Nexus Sound Lab makes short sound effects for the suite's windows and lets you try them. An example is the tick a menu
makes when the controller moves the focus. The window gives you:

- a preset and a waveform to start from
- a slider for each number of the sound
- a drawing of the sound beside the sliders
- the sound itself, played after every change
- a row of buttons to try it while you move between them
- Save as WAV, for the portal's sounds folder

Nexus Sound Lab is a development app. It runs from the checkout it lives in and has no releases of its own. Start it
from [Nexus Dashboard for Windows](../dash), or with these commands:

| | Windows |
|---|---|
| Open it | `dev\sounds\run.ps1` |
| Start-menu entry and Desktop shortcut | `dev\sounds\install.ps1` (`--no-desktop-shortcut`, `--uninstall`, `--uninstall --purge`) |

The installer does not copy the app. The entry starts the app of the checkout you installed it from.

How to use it: [Sound Lab in the wiki](https://robertotorino.github.io/bc250-windows/development/dashboard/#sound-lab).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
