<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/bc250-windows/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus TTS

Nexus TTS speaks an English text in a natural voice and saves the speech as a sound file. To use it:

1. Type or paste the text.
2. Choose one of 15 female voices, American or British.
3. Set a speed.
4. Click **Speak**. The first sentence plays while the app makes the next ones.
5. Click **Save as…** to keep the speech as an Ogg Vorbis, MP3, FLAC or WAV file.

The voices run on the machine itself, and nothing of your text leaves it.

Nexus TTS is a development app. It runs from the checkout it lives in and has no releases of its own. Start it from
[Nexus Dashboard for Windows](../dash), or with these commands:

| | Windows |
|---|---|
| Open it | `dev\text\run.ps1` |
| Start-menu entry and Desktop shortcut | `dev\text\install.ps1` (`--no-desktop-shortcut`, `--uninstall`, `--uninstall --purge`) |

The installer does not copy the app. The entry starts the app of the checkout you installed it from.

The first time, click **Set up the speech engine** in the window. It downloads the speech engine and the voice model,
about 350 MB together. They go to `%LOCALAPPDATA%\bc250-windows-suite\nexus-text-to-speech\`. The setup needs one of
these:

- [uv](https://docs.astral.sh/uv/), from `winget install --id astral-sh.uv`
- a Python from 3.10 to 3.13 that the `py` launcher knows

How to use it: [Nexus TTS in the wiki](https://robertotorino.github.io/bc250-windows/development/dashboard/#nexus-tts).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).

The setup downloads the speech engine's packages and the model. They are not part of this repository, and they have
their own licenses:

- [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) is MIT
- Microsoft's Visual C++ runtime comes with its own license
- the [Kokoro model](https://huggingface.co/hexgrad/Kokoro-82M) is Apache-2.0
