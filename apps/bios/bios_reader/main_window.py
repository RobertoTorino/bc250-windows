# SPDX-License-Identifier: GPL-3.0-or-later
"""The main window: the setup screen, whose own row holds the About page, the BIOS page (the stock/modded verdict and
where the values come from) and the actions (this board, open a dump, read the values, show hidden items)."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from pathlib import Path

from PyQt6.QtGui import QCloseEvent, QKeySequence, QShortcut
from PyQt6.QtWidgets import QFileDialog, QMainWindow, QMessageBox, QVBoxLayout, QWidget

from bc250_core import applog, window_title
from bc250_core import __version__ as CORE_VERSION
from bc250_core.platform import app_data
from bc250_core.settings import SettingsStore

from . import APP_ID, APP_NAME, INFO, __version__
from . import bios as biosmod
from . import device, table
from .screen import BiosScreen, Line

Reader = Callable[[Iterable[biosmod.Key], Path], tuple[dict[biosmod.Key, bytes], list[biosmod.Key]]]


class ReaderSettings(SettingsStore):
    DEFAULTS = {"show_hidden": False, "last_dir": ""}


class MainWindow(QMainWindow):
    def __init__(self, identity: Callable[[], biosmod.Dmi] = device.identity, tables_dir: Path = table.TABLES_DIR,
                 reader: Reader = device.read_values):
        super().__init__()
        self.resize(1100, 720)
        self.identity = identity                # Windows' record of the BIOS
        self.reader = reader                    # the values through the administrator prompt
        self.tables_dir = tables_dir
        self.values: dict[biosmod.Key, bytes] | None = None     # None until Read values
        self.missing: list[biosmod.Key] = []
        self.settings = ReaderSettings(INFO, self)
        self.bios: biosmod.Bios | None = None

        self.verdict: biosmod.Verdict | None = None
        self.screen = BiosScreen()
        self.screen.board_requested.connect(self.load_board)
        self.screen.open_requested.connect(self.open_dump)
        self.screen.read_requested.connect(self.read_values)

        central = QWidget()
        lay = QVBoxLayout(central)
        lay.addWidget(self.screen, 1)
        self.setCentralWidget(central)
        QShortcut(QKeySequence("H"), self, activated=lambda: self.screen.set_show_hidden(not self.screen.show_hidden))

        geometry = self.settings.window_state("geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        self.screen.set_show_hidden(self.settings.get("show_hidden"))
        self.screen.show_hidden_changed.connect(self._hidden_changed)

    # --- Loading ----------------------------------------------------------------------------------------------

    def load_board(self) -> None:
        self.set_bios(biosmod.load_running(self.identity(), self.values, self.tables_dir, self.missing))

    def load_dump_file(self, path: Path) -> bool:
        try:
            loaded = biosmod.load_dump(path, self.identity())
        except (OSError, ValueError) as exc:
            why = getattr(exc, "strerror", None) or exc     # an OSError's own text has the path, with the user's name
            applog.result(f"Could not read {path.name}: {why}", logging.ERROR)     # Qt's own message has no line
            QMessageBox.warning(self, window_title("Open dump"), f"Could not read {path.name}:\n{why}")
            return False
        self.set_bios(loaded)
        return True

    def set_bios(self, loaded: biosmod.Bios) -> None:
        self.bios = loaded
        self.screen.set_bios(loaded)
        self.verdict = biosmod.verdict(loaded, self._stock_screens(loaded))
        applog.result(f"Shown: {'a dump' if loaded.source == 'dump' else 'this board'}, {self.verdict.title}")
        self.screen.set_pages(self.about_lines(), self.bios_lines())
        self.screen.set_board_enabled(loaded.source == "dump")

    def _stock_screens(self, loaded: biosmod.Bios) -> biosmod.Screens | None:
        """The stock release's screens with this BIOS's values, to name the menus a modded BIOS opens."""
        if loaded.source != "dump" or not loaded.version:
            return None
        path = table.table_path(loaded.version, self.tables_dir)
        if not path.is_file():
            return None
        version, date, formsets, defaults = table.load_table(path)
        return biosmod.Screens(biosmod.Bios(formsets, loaded.values, defaults, "table", version, date))

    def about_lines(self) -> list[Line]:
        lines: list[Line] = [(APP_NAME, None), ("Version", __version__), ("Core", CORE_VERSION), ("", None),
                             ("Reads only, changes nothing", None)]
        if self.bios is not None and self.bios.note:
            lines += [("", None), (self.bios.note, None)]
        return lines

    def bios_lines(self) -> list[Line]:
        """What is shown (the board or a dump), the verdict and what it rests on."""
        loaded, verdict = self.bios, self.verdict
        if loaded is None or verdict is None:
            return [("BIOS", None)]
        hidden = len(list(self.screen.screens.hidden_forms())) if self.screen.screens else 0
        if loaded.source == "dump":
            lines: list[Line] = [("BIOS", None), ("Version", loaded.version or "?"), ("Date", loaded.date),
                                 ("Verdict", verdict.title), ("Shown", f"Dump {Path(loaded.dump_path).name}"),
                                 ("SHA-256", f"{loaded.dump_sha256[:12]}…")]
        else:
            lines = [("BIOS", None), ("Installed version", loaded.dmi.version or "?"), ("Date", loaded.dmi.date),
                     ("Verdict", verdict.title), ("Shown", "This board"),
                     ("Values", "Not read yet" if self.values is None else "From the UEFI variables Windows can read")]
        lines.append(("Menus hidden in the BIOS", str(hidden)))
        reasons = list(verdict.reasons)
        if not verdict.certain and loaded.source == "running":
            reasons.append("From the version string only. Open a dump of the BIOS chip for proof.")
        if reasons:
            lines.append(("", None))
            lines += [(reason, None) for reason in reasons]
        return lines

    # --- Actions ----------------------------------------------------------------------------------------------

    def _hidden_changed(self, on: bool) -> None:
        self.settings.set("show_hidden", on)
        applog.change(f"Show hidden items: {'on' if on else 'off'}")

    def open_dump(self) -> None:
        start = self.settings.get("last_dir") or str(Path.home())
        path, _ = QFileDialog.getOpenFileName(self, window_title("Open dump"), start,
                                              "BIOS images (*.bin *.rom *.img *.cap);;All files (*)")
        if path:
            self.settings.set("last_dir", str(Path(path).parent))
            applog.action(f"Open dump: {Path(path).name}")
            self.load_dump_file(Path(path))

    def read_values(self) -> None:
        """The board's values through Windows' administrator prompt, then the board with them."""
        dmi = self.identity()
        board = biosmod.load_running(dmi, None, self.tables_dir)
        keys = biosmod.stores(board)
        if not board.formsets:
            applog.result(f"Read values: {board.note}", logging.WARNING)
            QMessageBox.information(self, window_title("Read values"), board.note)
            return
        answer = QMessageBox.question(
            self, window_title("Read values"),
            "Read the values of the BIOS settings from this board?\n\n"
            "The app only reads the UEFI variables of the setup screens.\n"
            "It changes nothing on the board or in the BIOS.\n"
            "It skips every variable that may hold personal data.\n\n"
            "Windows will ask for an administrator's approval.")
        applog.answered("Read values?", "Yes" if answer == QMessageBox.StandardButton.Yes else "No")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            values, missing = self.reader(keys, app_data(APP_ID))
        except device.DeviceError as error:
            applog.result(str(error), logging.WARNING if "declined" in str(error) else logging.ERROR)
            QMessageBox.warning(self, window_title("Read values"), str(error))
            return
        applog.result(f"Values read: {len(values)}. The BIOS keeps {len(missing)} to itself.")
        self.values, self.missing = values, missing
        self.load_board()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.settings.set_window_state("geometry", self.saveGeometry())
        self.settings.sync()
        super().closeEvent(event)
