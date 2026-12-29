# SPDX-License-Identifier: GPL-3.0-or-later
"""MkDocs hook: the disclaimer the BC250 Windows Suite's wiki shows.

It sets config.extra.disclaimer, which a template shows with {{ config.extra.disclaimer }} (the footer of each
home page), and puts the text in place of a line that is only MARKER in a page's Markdown."""

from __future__ import annotations

# The words are the owner's, 29-12-2026
DISCLAIMER = "\n\n".join((
    "The BC250 Windows Suite is an independent community project and is not affiliated with, endorsed by, or "
    "sponsored by AMD, ASRock, Sony, Microsoft, NVIDIA, Valve, or the developers of the emulators and other "
    "software supported by its applications.",
    "BC-250, FSR and FidelityFX are trademarks or product names associated with AMD. PlayStation, PS4, PS5, PS3, "
    "PS2, PSP, PS Vita, PSN, DualSense and Remote Play are trademarks or product names of Sony. XBOX, XBOX 360, "
    "XBOX Cloud Gaming, Game Pass, DirectX and Windows are trademarks or product names of Microsoft. NVIDIA and "
    "DLSS are trademarks or product names of NVIDIA. Steam, Steam Deck and Big Picture are trademarks or product "
    "names of Valve.",
    "The names of the emulators (shadPS4, KytyPS5, RPCS3, PPSSPP, PCSX2, Vita3K and Xenia), as well as HelixSR, "
    "OptiScaler, DirectMesh, Nagi and amdgpu-wddm, belong to their respective owners.",
    "These names are used solely to identify the products, platforms and software with which the suite's "
    "applications are compatible. All other product names, trademarks and company names remain the property of "
    "their respective owners.",
))
MARKER = "<!-- disclaimer -->"


def on_config(config):
    config.extra["disclaimer"] = DISCLAIMER
    return config


def on_page_markdown(markdown, page, config, files):
    return "\n".join(DISCLAIMER if line.strip() == MARKER else line for line in markdown.split("\n"))
