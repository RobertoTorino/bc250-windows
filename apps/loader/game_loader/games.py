# SPDX-License-Identifier: GPL-3.0-or-later
"""The games the app can start: the installed GOG games, as core's pc_games.py reads them, the PS5 games in Games/PS5, the
PS4 games in Games/PS4, the PS3 games in Games/PS3, the PS2 games in Games/PS2, the PSP games in Games/PSP, the PS Vita
games installed in Vita3K, the XBOX 360 games in Games/XBOX360 and the programs the user added.

An emulator is called only when its game starts (owner, 26-12-2026). Its manager's own program does that in its play
mode, without its window: it starts the emulator, records and closes the game as it always does."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from bc250_core import (builds, pc_games, pcsx2_catalog, play, ps2_games, ps3_games, ps4_games, ps5_games, ps5_screen,
                        psp_games, rpcs3_folder, vita_games, xbox360_games)
from bc250_core.appinfo import AppInfo
from bc250_core.drives import removable_drives
from bc250_core.pc_games import Game
from bc250_core.platform import app_data
from bc250_core.settings import open_settings

from . import SUITE


@dataclass(frozen=True)
class Emulator:
    name: str                           # as the user knows it
    app: str                            # its manager's folder, with the manager's program and the emulator's builds
    manager: str                        # the manager's name
    program: str                        # the emulator's own program

    @property
    def root(self) -> Path:
        return app_data(self.app)

    @property
    def starts(self) -> Path:
        return self.root / "app" / f"{self.manager.replace(' ', '-')}.exe"

    @property
    def built(self) -> Path | None:
        """The emulator's program, of the build in use."""
        return builds.program(self.root / "emulator", self.program)

    @property
    def needs(self) -> str:
        """What to do before a game can start; "" when nothing."""
        if not self.starts.is_file():
            return f"Install {self.manager} first"
        return "" if self.built else f"Install {self.name} in {self.manager} first"


KYTYPS5 = Emulator("KytyPS5", "win-kytyps5", "Win KytyPS5 Manager", "kyty_emulator.exe")
SHADPS4 = Emulator("shadPS4", "win-shadps4", "Win shadPS4 Manager", "shadPS4.exe")
RPCS3 = Emulator("RPCS3", "win-rpcs3", "Win RPCS3 Manager", "rpcs3.exe")
PCSX2 = Emulator("PCSX2", "win-pcsx2", "Win PCSX2 Manager", "pcsx2-qt.exe")
PPSSPP = Emulator("PPSSPP", "win-ppsspp", "Win PPSSPP Manager", "PPSSPPWindows64.exe")
VITA3K = Emulator("Vita3K", "win-vita3k", "Win Vita3K Manager", "Vita3K.exe")
XENIA = Emulator("Xenia", "win-xenia", "Win Xenia Manager", "xenia_canary.exe")


def added(entries: list[dict]) -> list[Game]:
    """The programs the user added, as the settings keep them: a title and a program."""
    return [Game(key=f"added:{entry['program']}", title=str(entry["title"]), source="Added",
                 program=Path(str(entry["program"])))
            for entry in entries if entry.get("title") and entry.get("program")]


def _folders(games_home: Path, home: Path | None, drives: Callable[[], list[Path]]) -> list[Path]:
    """The folder of a console's games in the user's folder and on each removable drive. No folder is made."""
    return [place / games_home for place in (home or Path.home(), *drives())]


def ps5(home: Path | None = None, drives: Callable[[], list[Path]] = removable_drives) -> list[Game]:
    """KytyPS5 takes a game's folder, and full screen or a window on its command line: Win KytyPS5 Manager keeps that
    choice, a game at a time."""
    needs = KYTYPS5.needs
    settings = open_settings(AppInfo(KYTYPS5.app, KYTYPS5.manager, "", settings_org=SUITE, settings_ini=True))
    return [Game(key=f"ps5:{game.eboot}", title=game.title, source="PS5", program=KYTYPS5.starts,
                 arguments=[play.FLAG, *ps5_screen.arguments(game, ps5_screen.chosen(settings, game))],
                 root=KYTYPS5.root, icon=game.picture("icon0.png"), file=game.folder, needs=needs)
            for game in ps5_games.scan(_folders(ps5_games.GAMES_HOME, home, drives))]


def ps4(home: Path | None = None, drives: Callable[[], list[Path]] = removable_drives) -> list[Game]:
    needs = SHADPS4.needs
    return [Game(key=f"ps4:{game.eboot}", title=game.title, source="PS4", program=SHADPS4.starts,
                 arguments=[play.FLAG, *ps4_games.GAME_ARGS, str(game.eboot)], root=SHADPS4.root,
                 icon=game.picture("icon0.png"), file=game.eboot, needs=needs)
            for game in ps4_games.scan(_folders(ps4_games.GAMES_HOME, home, drives))]


def ps3(home: Path | None = None, drives: Callable[[], list[Path]] = removable_drives) -> list[Game]:
    """With the games installed in RPCS3 and the disc games it knows. Their pictures are small and wide, no good for a
    square, so each shows its title. Without the firmware of a PS3, RPCS3 starts none of them."""
    own, needs = RPCS3.root / "RPCS3", RPCS3.needs
    places = rpcs3_folder.read_map(own / rpcs3_folder.VFS)
    if not needs and not rpcs3_folder.firmware_version(rpcs3_folder.drive(own, places, "/dev_flash/")):
        needs = f"Install the firmware of a PS3 in {RPCS3.manager} first"
    found = ps3_games.scan(_folders(ps3_games.GAMES_HOME, home, drives),
                           rpcs3_folder.drive(own, places, "/dev_hdd0/") / "game",
                           list(rpcs3_folder.known_games(own).values()))
    return [Game(key=f"ps3:{game.eboot}", title=game.title, source="PS3", program=RPCS3.starts,
                 arguments=[play.FLAG, *ps3_games.GAME_ARGS, str(game.eboot)], root=RPCS3.root, file=game.eboot,
                 needs=needs or ("" if game.startable else "Its PS3_DISC.SFB is missing or damaged"))
            for game in found]


def ps2(home: Path | None = None, drives: Callable[[], list[Path]] = removable_drives) -> list[Game]:
    """A disc has no title and no picture, so PCSX2's own catalog names them and each shows its title. Without the
    BIOS of a PS2, PCSX2 starts none of them."""
    built, needs = PCSX2.built, PCSX2.needs
    titles = pcsx2_catalog.titles(pcsx2_catalog.resources(built.parent)) if built else {}
    if not needs and not ps2_games.bios_files(PCSX2.root / "PCSX2" / "bios"):
        needs = f"Add the BIOS of a PS2 in {PCSX2.manager} first"
    return [Game(key=f"ps2:{game.file}", title=game.title, source="PS2", program=PCSX2.starts,
                 arguments=[play.FLAG, *ps2_games.GAME_ARGS, str(game.file)], root=PCSX2.root,
                 file=game.file, needs=needs)
            for game in ps2_games.scan(_folders(ps2_games.GAMES_HOME, home, drives), titles)]


def psp(home: Path | None = None, drives: Callable[[], list[Path]] = removable_drives) -> list[Game]:
    """With the games on PPSSPP's own memory stick. Their pictures are small and wide, no good for a square, so each
    shows its title."""
    needs, stick = PPSSPP.needs, psp_games.memstick_game(PPSSPP.root / "PPSSPP")
    return [Game(key=f"psp:{game.file}", title=game.title, source="PSP", program=PPSSPP.starts,
                 arguments=[play.FLAG, *psp_games.GAME_ARGS, str(game.file)], root=PPSSPP.root,
                 file=game.file, needs=needs)
            for game in psp_games.scan(_folders(psp_games.GAMES_HOME, home, drives), stick)]


def vita() -> list[Game]:
    """Vita3K starts only a game it has installed, by the name of its folder. Its firmware is not asked for: most games
    need it, but not all."""
    needs = VITA3K.needs
    return [Game(key=f"vita:{game.name}", title=game.title, source="PS Vita", program=VITA3K.starts,
                 arguments=[play.FLAG, *vita_games.GAME_ARGS, game.name], root=VITA3K.root,
                 icon=game.picture("icon0.png"), file=Path(game.name), needs=needs)
            for game in vita_games.installed(VITA3K.root / "Vita3K" / "fs")]


def xbox360(home: Path | None = None, drives: Callable[[], list[Path]] = removable_drives) -> list[Game]:
    """They bring no picture that the app reads, so each shows its title."""
    needs = XENIA.needs
    return [Game(key=f"xbox360:{game.file}", title=game.title, source="XBOX 360", program=XENIA.starts,
                 arguments=[play.FLAG, *xbox360_games.GAME_ARGS, str(game.file)], root=XENIA.root,
                 file=game.file, needs=needs)
            for game in xbox360_games.scan(_folders(xbox360_games.GAMES_HOME, home, drives))]


def find(entries: list[dict]) -> list[Game]:
    return sorted(pc_games.gog() + ps5() + ps4() + ps3() + ps2() + psp() + vita() + xbox360() + added(entries),
                  key=lambda game: game.title.lower())
