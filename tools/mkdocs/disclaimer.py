# SPDX-License-Identifier: GPL-3.0-or-later
"""MkDocs hook: the disclaimer the BC250 Windows Suite's wiki shows.

It sets config.extra.disclaimer, which a template shows with {{ config.extra.disclaimer }} (the footer of each
home page), and puts the text in place of a line that is only MARKER in a page's Markdown."""

from __future__ import annotations

DISCLAIMER = (
    "The BC250 Windows Suite is an independent community project, not affiliated with or endorsed by AMD, ASRock, "
    "Sony, Microsoft, NVIDIA, Valve, or the makers of the emulators and the other programs the apps work with. BC-250 "
    "is AMD's product name. FSR and FidelityFX are AMD's too. PlayStation, PS4, PS5, PS3, PS2, PSP, PS Vita, PSN, "
    "DualSense and Remote Play are Sony's; XBOX, XBOX 360, XBOX Cloud Gaming, Game Pass, DirectX and Windows are "
    "Microsoft's; NVIDIA and DLSS are NVIDIA's; Steam, Steam Deck and Big Picture are Valve's; the names of the "
    "emulators (shadPS4, KytyPS5, RPCS3, PPSSPP, PCSX2, Vita3K, Xenia) and of HelixSR, OptiScaler, "
    "DirectMesh, Nagi and amdgpu-wddm belong to their owners. The suite uses them only to say what its apps work with. "
    "All other product and company names belong to their owners."
)
MARKER = "<!-- disclaimer -->"


def on_config(config):
    config.extra["disclaimer"] = DISCLAIMER
    return config


def on_page_markdown(markdown, page, config, files):
    return "\n".join(DISCLAIMER if line.strip() == MARKER else line for line in markdown.split("\n"))
