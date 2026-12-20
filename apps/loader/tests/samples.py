# SPDX-License-Identifier: GPL-3.0-or-later
"""GOG's registry values and its own file beside a game, as GOG Galaxy wrote them on a BC-250 for Cyberpunk 2077."""

from __future__ import annotations

import json
from pathlib import Path

from bc250_core.processes import Detail

NUMBER = "1423049311"


def put(path: Path, data: object = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def cyberpunk(home: Path) -> list[dict[str, str]]:
    folder = home / "GOG Galaxy/Games/Cyberpunk 2077"
    put(folder / "bin/x64/Cyberpunk2077.exe")
    put(folder / "REDprelauncher.exe")
    put(folder / f"goggame-{NUMBER}.info", {"gameId": NUMBER, "buildId": "60276269017283646", "name": "Cyberpunk 2077",
        "playTasks": [
            {"category": "launcher", "isPrimary": True, "path": "REDprelauncher.exe", "type": "FileTask"},
            {"category": "game", "isHidden": True, "path": "bin\\x64\\Cyberpunk2077.exe", "type": "FileTask"}]})
    return [{"gameid": NUMBER, "gamename": "Cyberpunk 2077", "path": str(folder), "exe": str(folder / "REDprelauncher.exe"),
             "dependson": ""},
            {"gameid": "1256837418", "gamename": "Cyberpunk 2077: Phantom Liberty", "path": str(folder), "exe": "",
             "dependson": NUMBER}]


def process(pid: int, name: str, parent: int = 1, megabytes: int = 0, held: bool = False, created: int = 0) -> Detail:
    return Detail(pid, parent, name, created or pid, megabytes << 20, held)
