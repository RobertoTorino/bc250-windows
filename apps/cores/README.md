<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-f5a524)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platform: BC-250 · Windows](https://img.shields.io/badge/platform-BC--250%20%C2%B7%20Windows-f5a524)

# Win Core Unlock

Win Core Unlock tests the 2 switched-off CPU cores of the **AMD BC-250** on **Windows**, and then keeps them on. The
BIOS turns on 6 of the CPU's 8 cores. The app first runs a load on those stock cores. Then it unlocks all 8 and tests
each new core on its own. A map shows each core's verdict. After a good test, Install keeps all 8 cores on at every
start.

How to install and use it: [Win Core Unlock in the wiki](https://robertotorino.github.io/bc250-windows/apps/cores/).

The suite's website: [BC250 Windows Suite](https://robertotorino.github.io/bc250-windows-suite/).

## License

GPL-3.0-or-later, see [LICENSE](LICENSE).
