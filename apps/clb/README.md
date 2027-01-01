<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-f5a524)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platform: BC-250 · Windows](https://img.shields.io/badge/platform-BC--250%20%C2%B7%20Windows-f5a524)

# Win XB Remote Play

Win XB Remote Play streams XBOX games to the **AMD BC-250** on **Windows**. Sign in with your Microsoft account,
wake your XBOX and play it on the board. Microsoft calls that Remote Play. You can also play games from XBOX Cloud
Gaming.

How to install and use it: [Win XB Remote Play in the wiki](https://robertotorino.github.io/bc250-windows/apps/clb/).

The suite's website: [BC250 Windows Suite](https://robertotorino.github.io/bc250-windows-suite/).

## License

GPL-3.0-or-later, see [LICENSE](LICENSE). The protocol code comes from
[Greenlight](https://github.com/unknownskl/greenlight) and [xal-node](https://github.com/unknownskl/xal-node). Both are
MIT, Copyright (c) 2019 and 2023 UnknownSKL (Jim Kroon). The files ported from them say so in their header and keep
the MIT notice below. The stream uses [aiortc](https://github.com/aiortc/aiortc) (BSD-3-Clause) and
[PyAV](https://github.com/PyAV-Org/PyAV) (BSD-3-Clause), from PyPI. PyAV's wheels bring FFmpeg
(LGPL-2.1-or-later).

```
The MIT License (MIT)

Copyright (c) 2019 UnknownSKL (Jim Kroon) (Greenlight)
Copyright (c) 2023 UnknownSKL (Jim Kroon) (xal-node)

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
