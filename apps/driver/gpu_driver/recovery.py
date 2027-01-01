# SPDX-License-Identifier: GPL-3.0-or-later
"""The way back around a driver install, as a mock: restore points, a backup on another drive, the 24 hour limit on
restore points, checks and restarts. It keeps made-up values in memory and gives the text a step would print, with
the PowerShell command the real step will run. It runs none of them: tests/test_mock.py checks that this module
imports nothing that could."""

from __future__ import annotations

POINT, GO_BACK, BACKUP, RESTORE, CHECK = "point", "go back", "backup", "restore", "check"
REBOOT, BIOS, SAFE_MODE, LIMIT = "reboot", "bios", "safe mode", "limit"
ACTIONS = (POINT, GO_BACK, BACKUP, RESTORE, CHECK, REBOOT, BIOS, SAFE_MODE, LIMIT)
DRIVE = "E:"                                # the made-up drive for a backup

_LIMIT_KEY = r"'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore'"
_LIMIT_VALUE = "SystemRestorePointCreationFrequency"


class MockRecovery:
    """Made-up restore points and backups. It starts with neither, and with Windows' limit on."""

    def __init__(self) -> None:
        self.points: list[str] = []         # the newest last
        self.backups: list[str] = []
        self.limit = True                   # Windows makes one restore point in 24 hours at most

    def possible(self) -> frozenset[str]:
        """The steps that are on now: going back needs a restore point, restoring needs a backup."""
        off = {GO_BACK} if not self.points else set()
        return frozenset(set(ACTIONS) - off - ({RESTORE} if not self.backups else set()))

    def do(self, action: str, choice: str = "") -> str:
        """Takes one step and gives what it prints. *choice*: the restore point to go back to. ValueError for a step
        that is not on."""
        if action not in self.possible() or (action == GO_BACK and choice not in self.points):
            raise ValueError(action)
        return "\n".join(("Mock. Nothing on the board changes.", *self._step(action, choice)))

    def _step(self, action: str, choice: str) -> tuple[str, ...]:
        if action == POINT:
            if self.limit and self.points:
                return ("== Restore point", "  not made, because Windows makes one in 24 hours at most",
                        "  Turn the 24 h limit off to make more.")
            self.points.append(f"Restore point {len(self.points) + 1}")
            return ("== Restore point", f"  made: {self.points[-1]}",
                    _later("Checkpoint-Computer -Description 'Win GPU Driver'"))
        if action == GO_BACK:
            return (f"== Go back to {choice}", "  Windows would restart by itself.",
                    _later(f"Restore-Computer -RestorePoint {self.points.index(choice) + 1}"))
        if action == BACKUP:
            self.backups.append(f"Backup {len(self.backups) + 1}")
            return ("== Backup", f"  drive {DRIVE} is connected and has enough space", f"  made: {self.backups[-1]}",
                    _later(f"wbadmin start backup -backupTarget:{DRIVE} -allCritical -quiet"))
        if action == RESTORE:
            return ("== Restore a backup", f"  {self.backups[-1]} is on drive {DRIVE}",
                    "  The board would restart into the recovery environment.", _later("shutdown /r /o /t 5"))
        if action == LIMIT:
            self.limit = not self.limit
            return ("== The 24 hour limit on restore points", f"  {'on' if self.limit else 'off'}",
                    _later(f"{'Remove' if self.limit else 'Set'}-ItemProperty {_LIMIT_KEY}"),
                    f"    {_LIMIT_VALUE}{'' if self.limit else ' 0 -Type DWord'}")
        if action == CHECK:
            return ("== Checks before a driver install", "  ok    the BIOS is the stock P5.00",
                    "  ok    Secure Boot is off", "  ok    test signing is on", "  ok    BitLocker is off on C:",
                    "  ok    Windows waits for no restart", "  ok    C: has enough space", "== The way back",
                    "  ok    System Protection is on for C:", "  ok    the recovery environment is on",
                    f"  ok    drive {DRIVE} is connected for a backup",
                    f"  {'ok  ' if self.points else 'look'}  restore points: {len(self.points)}",
                    f"  {'ok  ' if self.backups else 'look'}  backups: {len(self.backups)}")
        where, command = {
            REBOOT: ("== Restart the board", "shutdown /r /t 5"),
            BIOS: ("== Restart into the BIOS", "shutdown /r /fw /t 5"),
            SAFE_MODE: ("== Restart into Safe Mode, for one start", "bcdedit /bootsequence <a Safe Mode entry>"),
        }[action]
        return (where, "  The board would restart now.", _later(command))


def _later(command: str) -> str:
    return f"  later: {command}"
