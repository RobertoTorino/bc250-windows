<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-f5a524)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platform: BC-250 · Windows](https://img.shields.io/badge/platform-BC--250%20%C2%B7%20Windows-f5a524)

# Win Controller Manager

Win Controller Manager looks after the **DualSense** and **DualSense Edge** on **Windows**. It shows the connection, the
battery and the firmware. It gets new firmware from the official server and sends it over a USB cable. It shows the
Edge's four profiles. You can make and edit them, and save a backup. You do not need administrator rights.

How to install and use it: [Win Controller Manager in the wiki](https://robertotorino.github.io/bc250-windows/apps/controller/).

The suite's website: [BC250 Windows Suite](https://robertotorino.github.io/bc250-windows-suite/).

## License

GPL-3.0-or-later, see [LICENSE](LICENSE). The update protocol is ported from
[dualsense-updater-rs](https://github.com/nchie/dualsense-updater-rs), MIT, Copyright 2026 nchie. The layout and
writing of the Edge's profiles are ported from
[dualsense-edge-profile-web-application](https://github.com/steffalon/dualsense-edge-profile-web-application), MIT,
Copyright (c) 2023 steffalon. The files ported from them say so in their header and keep the MIT notice below. The
controllers' firmware is Sony's and is not part of this app.

```
MIT License

Copyright 2026 nchie (dualsense-updater-rs)
Copyright (c) 2023 steffalon (dualsense-edge-profile-web-application)

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```
