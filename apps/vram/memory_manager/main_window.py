# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, core's full-screen template (full/pages.py), with one page: the VRAM split, what waits for the next restart,
and how much of both parts is in use. Change and Undo ask Windows for an administrator, and request.py's elevated copy of the
app writes the request. The user restarts the board."""

from __future__ import annotations

import logging
import time

from bc250_core import applog, elevated
from bc250_core.appinfo import SUITE_MANUAL_URL
from bc250_core.full import glyphs, popups
from bc250_core.full.pages import ActionButton, Page, PagedWindow, ValueBox, rows
from bc250_core.full.view import InfoSymbol, SymbolButton
from bc250_core.settings import SettingsStore
from bc250_core.theme import STATE_COLORS

from . import INFO, ROOT, __version__, board, request

WIKI_URL = f"{SUITE_MANUAL_URL}apps/vram/"
CHOICES = (4096, 6144, 8192, 10240)         # MB for the GPU
HINT = "A change counts after the next restart. The board then restarts once more by itself."
NO_PROGRAM = "To change the split, install EFI Bootloader and restart through it."
ABOUT = ("The board has 16 GB of memory for the GPU and Windows together. The VRAM split is the part the GPU keeps for itself. "
         "Windows and the games' own RAM get the rest.<br><br><b>Change</b> asks for another split. <b>Undo</b> puts back the "
         "split from before your last change. EFI Bootloader's program writes the split into the board's CMOS before Windows "
         "starts."
         f'<br><br><a href="{WIKI_URL}">More in the wiki</a>.<br><br>Version {__version__}. License: GPL-3.0-or-later.')


def gb(mb: int) -> str:
    return f"{mb / 1024:g} GB"


def parts(mb: int) -> str:
    return f"{gb(mb)} for the GPU, {gb(board.WHOLE - mb)} for Windows"


class Kept(SettingsStore):
    """The last change, for Undo and for what waits: the split before it, the one asked for and when. 0 for none."""

    DEFAULTS = {"split/before": 0, "split/asked": 0, "split/when": 0.0}

    @property
    def change(self) -> tuple[int, int]:
        return self.get("split/before"), self.get("split/asked")

    def keep(self, before: int, asked: int) -> None:
        self.set("split/before", before)
        self.set("split/asked", asked)
        self.set("split/when", time.time() if asked else 0.0)


class MainWindow(PagedWindow):
    def __init__(self, read=board.read, use=None, launch=elevated.ElevatedProcess) -> None:
        super().__init__(INFO, WIKI_URL)
        self.read, self.use, self.kept = read, use or board.Use(), Kept(INFO, self)
        self.board, self.wish = board.Board(), (0, 0)
        self.admin = elevated.Runner(self, launch)
        self.admin.ended.connect(self.asked)
        self.admin.declined.connect(lambda: self.not_asked("Windows asked for permission and got a no.", logging.WARNING))
        self.admin.failed.connect(self.not_asked)
        self.split_box, self.after_box = ValueBox("VRAM split"), ValueBox("After the next restart")
        self.gpu_box, self.ram_box = ValueBox("GPU memory in use"), ValueBox("RAM in use")
        self.change_button = ActionButton("Change", "VRAM split", "", colored=True)
        self.undo_button = ActionButton("Undo", "Last change", "", colored=True)
        self.refresh_button = SymbolButton(glyphs.refresh, "Read the split again")
        self.change_button.clicked.connect(lambda _checked=False: self.choose())
        self.undo_button.clicked.connect(lambda _checked=False: self.undo())
        self.refresh_button.clicked.connect(lambda _checked=False: self.refresh())
        self.set_pages(Page("Memory", (self.refresh_button, InfoSymbol(ABOUT)),
                            rows([self.split_box, self.after_box], [self.change_button, self.undo_button],
                                 [self.gpu_box, self.ram_box]), HINT))
        self.refresh()

    # --- What the window shows ----------------------------------------------------------------------------------

    def refresh(self) -> None:
        """Reads the split: at the start, after a change and on the refresh symbol."""
        self.board = self.read()
        split, (_before, asked) = self.board.split, self.kept.change
        self.split_box.set_value(gb(split) if split else "—", parts(split) + "." if split else
                                 "The GPU's driver does not say.")
        applog.result(f"The VRAM split is {gb(split)}." if split else "The GPU's driver does not say what the split is.",
                      logging.INFO if split else logging.WARNING)
        trouble = ""
        if self.waits() and self.restarted():
            self.after_box.set_value("Not changed", f"The board did not take {gb(asked)}.", STATE_COLORS["warn"])
            trouble = f"The board restarted without the split of {gb(asked)}. Undo takes the request away."
        elif self.waits():
            self.after_box.set_value(gb(asked), parts(asked) + ".", STATE_COLORS["warn"])
        else:
            self.after_box.set_value("No change" if split else "—", "Nothing waits for a restart.")
        self.hint = HINT if self.board.program else NO_PROGRAM
        self.say(trouble, logging.WARNING if trouble else logging.INFO)
        self.show_buttons()
        self.look()

    def waits(self) -> bool:
        """A split was asked for that the board does not have."""
        _before, asked = self.kept.change
        return bool(asked) and self.board.split is not None and asked != self.board.split

    def restarted(self) -> bool:
        return self.board.started > self.kept.get("split/when")

    def show_buttons(self) -> None:
        able, before = self.board.program and bool(self.board.split) and not self.admin.busy, self.kept.change[0]
        self.change_button.setEnabled(able)
        self.change_button.setToolTip("Choose how much memory the GPU keeps for itself" if self.board.program else NO_PROGRAM)
        self.undo_button.setEnabled(able and bool(before))
        self.undo_button.setToolTip(f"Put back {gb(before)}" if before else "Nothing to put back")

    def look(self) -> None:
        """The memory in use, at every tick while the window has the focus."""
        split = self.board.split
        for box, used, whole in zip((self.gpu_box, self.ram_box), self.use.read(),
                                    (split, board.WHOLE - split if split else None), strict=True):
            box.set_value("—" if used is None or not whole else f"{used / (1024 * board.MB):.1f} of {gb(whole)}")

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().closeEvent(event)
        self.use.close()

    # --- The change ---------------------------------------------------------------------------------------------

    def choose(self) -> None:
        menu, asked = popups.Menu(self, symbols=False), self.kept.change[1]
        chosen = asked if self.waits() and not self.restarted() else self.board.split
        for split in CHOICES:
            menu.add(None, parts(split), lambda split=split: self.change(split), split == chosen)
        menu.open_under(self.change_button)

    def change(self, split: int) -> None:
        now, waits = self.board.split, self.waits()
        if self.admin.busy or not now:
            return
        if split == now:
            if waits:
                self.undo()
            return
        if waits and split == self.kept.change[1] and not self.restarted():
            return
        if popups.confirm(self, f"Change the VRAM split to {gb(split)}?",
                          f"The GPU gets {gb(split)} and Windows gets {gb(board.WHOLE - split)}. The GPU has {gb(now)} now.\n"
                          "Restart the board yourself when it suits you.\n"
                          "The new split is then written into the board's CMOS.\n"
                          "After that, the board restarts once more by itself.\n"
                          f"The new split stays until you change it. Undo puts {gb(now)} back.\n"
                          "Windows will ask for an administrator's approval.", "Change"):
            self.start(now, split)

    def undo(self) -> None:
        before = self.kept.change[0]
        if self.admin.busy or not before:
            return
        if self.waits():
            if popups.confirm(self, f"Keep the VRAM split at {gb(self.board.split)}?",
                              "This takes the request for another split away.\nYou don't have to restart.\n"
                              "Windows will ask for an administrator's approval.", "Keep"):
                self.start(0, 0)
        elif popups.confirm(self, f"Put the VRAM split back to {gb(before)}?",
                            f"{HINT}\nWindows will ask for an administrator's approval.", "Undo"):
            self.start(self.board.split, before)

    def start(self, before: int, split: int) -> None:
        """Windows asks for an administrator, and a second copy of the app writes the request. *split* 0 takes it away."""
        self.wish = (before, split)
        self.say("Windows asks for your permission.")
        self.admin.start(elevated.command("memory_manager", ROOT, "--split", str(split) if split else request.CANCEL))
        self.show_buttons()

    def asked(self, code: int) -> None:
        if code != request.DONE:
            self.not_asked(request.WORDS.get(code, f"The app's helper ended with code {code}."))
            return
        self.kept.keep(*self.wish)
        split = self.wish[1]
        applog.change(f"The VRAM split becomes {gb(split)} at the next restart" if split else
                      "The request for another VRAM split is gone")
        self.refresh()

    def not_asked(self, why: str, level: int = logging.ERROR) -> None:
        self.refresh()
        self.say(f"Nothing changed. {why}", level)
