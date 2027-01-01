# SPDX-License-Identifier: GPL-3.0-or-later
"""The PlayStation history page's content: every console with its lifetime totals and a short note on its legacy.
The text and numbers are the Android app's (Dialogs.kt, HistoryDialog)."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

UPDATED = "2026-08-23"                  # when the totals were last checked against the internet
IMAGE_SEARCH = "https://www.google.com/search?q={query}&tbm=isch"


@dataclass(frozen=True)
class Console:
    name: str                           # with its launch year
    sold: str
    titles: str                         # the title count and, after a line break, a note
    legacy: str

    @property
    def short_name(self) -> str:
        return self.name.rpartition(" (")[0]

    @property
    def year(self) -> str:
        return self.name.rpartition("(")[2].rstrip(")")


CONSOLES = (
    Console("PlayStation (1994)", "102.4M sold", "3,168 titles",
            "The console that started it all. It brought CD-ROM gaming to the mainstream. It also launched iconic "
            "series like Resident Evil, Tekken, and Final Fantasy VII."),
    Console("PlayStation 2 (2000)", "160M sold",
            "3,482 titles,\nNatively backward compatible with more than 99% of the entire physical PS1 disc library.",
            "The best-selling console ever made. It helped popularize DVD playback and built one of the most "
            "influential game libraries in history."),
    Console("Sony PSX (2003)", "160M sold",
            "3,482 titles,\nNatively backward compatible with more than 99% of the entire physical PS1 disc library.",
            "A hybrid consumer electronics device that Sony released in Japan on December 13, 2003. It uniquely "
            "combined a full PlayStation 2 console with a digital video recorder (DVR) and a television tuner. The "
            "PS2's Emotion Engine CPU and Graphics Synthesizer were built into the device. The internal IDE hard "
            "drive held 160GB in the 5000 series and 250GB in the 7000 series. Users could record television "
            "broadcasts and burn them onto writable DVDs. The PSX was the first Sony device with the XrossMediaBar "
            "(XMB) graphical user interface. The XMB later became the standard menu system of the PlayStation "
            "Portable (PSP) and the PlayStation 3 (PS3). The PSX was sold only in Japan. It cost 79,800 to 99,800 "
            "yen at launch. The high prices and hardware reliability issues led to sluggish long-term sales. As a "
            "result, Sony canceled the planned international releases."),
    Console("PlayStation Portable (2004)", "82.5M sold",
            "2,277 titles\nDigital library of PS1 Classics with over 1,300 digital PS1 legacy games.",
            "Sony's first handheld. It delivered console-style experiences on the go and multimedia features. Its "
            "standout titles include God of War: Chains of Olympus and Crisis Core."),
    Console("PlayStation 3 (2006)", "87.4M sold",
            "5,156 titles\nNatively runs almost 100% of physical PlayStation 1 discs. The 20GB and 60GB launch "
            "models with 4 front USB ports run over 99% of the PS2's title catalog.",
            "A major leap into the HD era. It introduced Blu-ray and the PlayStation Network. Its landmark games "
            "include Uncharted, Demon’s Souls, and The Last of Us."),
    Console("PlayStation Vita (2011)", "13.5M sold",
            "1,732 titles\nBackward compatibility with digital PSP games and digital PS1 Classics (PSN).",
            "A powerful handheld with an OLED screen, dual analog sticks, and passionate fans. They especially "
            "loved it for indie games, JRPGs, and remote play."),
    Console("PlayStation 4 (2013)", "117M sold", "11,947 titles",
            "A hugely successful generation. It focused on players, strong first-party exclusives, and a refined "
            "online ecosystem. Its hits include Bloodborne, God of War, and Spider-Man."),
    Console("PlayStation 5 (2020)", "95.1M sold", "4,761 titles,\n12,160 backward compatible titles",
            "The current generation. It stands out for ultra-fast SSD storage, haptic feedback, and adaptive "
            "triggers. Its visually advanced games have ray tracing and high frame rates."),
    Console("PlayStation Portal (2023)", "2M sold (2024)", "Has streaming capabilities for PS5 console games",
            "A handheld remote-play accessory designed only for the PlayStation 5. It streams games directly from "
            "a local PS5 console over Wi-Fi. It does not run games on the device itself. Its 8-inch LCD screen "
            "can show 1080p at 60 frames per second. It needs a stable internet connection and an active PS5 console "
            "to host the game. It does not support Bluetooth audio. Audio needs PlayStation Link wireless or the "
            "3.5mm wired jack."),
)


def search_url(query: str) -> str:
    """Pictures of a console on the web, as the Android app's history opened them."""
    return IMAGE_SEARCH.format(query=quote(query))

