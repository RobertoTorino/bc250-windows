<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Remix Studio

Nexus Remix Studio mixes a voice with a synthesized background and saves the result as a sound file. The window has
three parts:

- **Voice** is a sound file, or a text that [Nexus TTS](../text) speaks.
- **Background** is a sustained sound, a pad or a drone. The app makes it from a preset, a chord and three sliders.
- **Mix** sets how loud each track is. It also sets how the background leads in, trails and fades.

Nexus Remix Studio is a development app. It runs from the checkout it lives in and has no releases of its own. Start it
from [Nexus Dashboard for Windows](../dash), or with these commands:

| | Windows |
|---|---|
| Open it | `dev\studio\run.ps1` |
| Start-menu entry and Desktop shortcut | `dev\studio\install.ps1` (`--no-desktop-shortcut`, `--uninstall`, `--uninstall --purge`) |

The installer does not copy the app. The shortcuts start the app from the checkout you installed it from.

How to use it: [Remix Studio in the wiki](https://robertotorino.github.io/bc250-windows/development/dashboard/#remix-studio).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
