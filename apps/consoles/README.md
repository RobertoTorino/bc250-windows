<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-f5a524)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: AGPL-3.0-or-later](https://img.shields.io/badge/license-AGPL--3.0--or--later-blue)](LICENSE)
![Platform: BC-250 · Windows](https://img.shields.io/badge/platform-BC--250%20%C2%B7%20Windows-f5a524)

# Win PS Remote Play

Win PS Remote Play connects the **AMD BC-250** on **Windows** to your PS4 or PS5. It finds the consoles on your
network and wakes them from rest mode. It registers the board with them. Then it starts a session and its stream.

How to install and use it: [Win PS Remote Play in the wiki](https://robertotorino.github.io/bc250-windows/apps/consoles/).

The suite's website: [BC250 Windows Suite](https://robertotorino.github.io/bc250-windows-suite/).

## License

AGPL-3.0, see [LICENSE](LICENSE). The protocol code is ported from [chiaki-ng](https://github.com/streetpea/chiaki-ng)
(AGPL-3.0-only with an OpenSSL exception); those files keep that license. They are the files marked
`SPDX-License-Identifier: AGPL-3.0-only`, modified from chiaki-ng's code (ported to Python and Rust, from
12-10-2026 on); the code and tests call chiaki-ng "the reference". The app's own files are AGPL-3.0-or-later. The
native core links [FFmpeg](https://ffmpeg.org) statically, LGPL-2.1-or-later (see
[native/ffmpeg/COPYING.LGPLv2.1](native/ffmpeg/COPYING.LGPLv2.1)), built from its own sources by
`native/ffmpeg/build.sh`. The release carries [SDL](https://libsdl.org) 3 (Zlib), pinned in `binaries.toml`.
