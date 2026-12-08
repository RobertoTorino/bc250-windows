<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Flight Recorder for Windows

Nexus Flight Recorder for Windows writes down what this machine does, one line per second. After a crash or a freeze,
the minutes before it are on the disk. A background process of your own does the recording, without a window. The
window starts and stops it and shows the minutes around a time you type. It also lists the faults in Windows' System
log and shows the minutes before one. Each line holds:

- the CPU's load, clock and temperature, and the threads waiting for a CPU
- the GPU's load, temperature and memory, and the chip's power
- the ACPI thermal zone and its limit
- the memory, the committed memory, the page file and the pages read from disk
- how busy the disk is and the name of the busiest program

A value this machine's Windows doesn't report stays empty. Nexus Flight Recorder is a development app. It runs from
the checkout it lives in and has no releases of its own. Start it from [Nexus Dashboard for Windows](../dash), or
with `dev\flight\run.ps1`.

How to use it: [Flight Recorder in the wiki](https://robertotorino.github.io/bc250-windows/development/dashboard/#flight-recorder).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
