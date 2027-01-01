# SPDX-License-Identifier: GPL-3.0-or-later
"""The steps of the driver's install, as a mock. It keeps a made-up board in memory and gives the text a step would
print. It starts no program, opens no file and touches nothing of Windows: tests/test_mock.py checks that this module
imports nothing that could. The order is the real script's: install, restart, finish, with a restart after remove and
between the three parts of a repair."""

from __future__ import annotations

from .driver import VERSION

INSTALL, RESTART, FINISH, REPAIR, REMOVE = "install", "restart", "finish", "repair", "remove"
ACTIONS = (INSTALL, RESTART, FINISH, REPAIR, REMOVE)
ABSENT, STAGED, STARTED, INSTALLED, REMOVED = "absent", "staged", "started", "installed", "removed"

_INSTALL = ("== Checks before any change", "  the driver files are complete", "== The driver package",
            f"  {VERSION} is ready. The GPU takes it at the next restart.")
_FINISH = ("== Checks", "  the GPU runs the driver", "== Settings", "  the driver's settings are complete")
_REMOVE = ("== The driver package", "  removed", "== What is left", "  nothing of the driver is left on the board")


class MockBoard:
    """A made-up board. It starts without a driver."""

    def __init__(self) -> None:
        self.phase = ABSENT
        self.repairing = False

    def possible(self) -> frozenset[str]:
        """The steps that are on now."""
        if self.phase in (STAGED, REMOVED):
            return frozenset({RESTART})
        if self.phase == INSTALLED:
            return frozenset({REPAIR, REMOVE})
        if self.repairing:
            return frozenset({REPAIR})
        return frozenset({INSTALL if self.phase == ABSENT else FINISH})

    def do(self, action: str) -> str:
        """Takes one step and gives what it prints. ValueError for a step that is not on."""
        if action not in self.possible():
            raise ValueError(action)
        if action == RESTART:
            self.phase = STARTED if self.phase == STAGED else ABSENT
            lines = ("== The mock board restarted",)
        elif action == REPAIR and self.phase == INSTALLED:
            self.phase, self.repairing = REMOVED, True
            lines = ("Repair, part 1 of 3. This part removes the driver.", *_REMOVE)
        elif action == REPAIR and self.phase == ABSENT:
            self.phase = STAGED
            lines = ("Repair, part 2 of 3. This part installs the driver.", *_INSTALL)
        elif action == REPAIR:
            self.phase, self.repairing = INSTALLED, False
            lines = ("Repair, part 3 of 3. This part takes the last step.", *_FINISH)
        elif action == INSTALL:
            self.phase, lines = STAGED, _INSTALL
        elif action == FINISH:
            self.phase, lines = INSTALLED, _FINISH
        else:
            self.phase, lines = REMOVED, _REMOVE
        return "\n".join(("Mock. Nothing on the board changes.", *lines))
