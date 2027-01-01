# SPDX-License-Identifier: GPL-3.0-or-later
"""System overview, from the window's menu: the board's configuration and latest measurements as boxes, as Bazzite's.

Everything is read when it is opened, never in the background, and only from what Windows gives any user
(hardware.py), and the test history: the firmware's BIOS version, the CUs of the newest run that counted them, the
cores and threads Windows runs on, the newest speed test, the drive Windows runs from and its free space, and the
programs test 45 counted. Bazzite's NVMe box is the drive Windows runs from here, NVMe or not."""

from __future__ import annotations

import csv
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QVBoxLayout, QWidget

from bc250_core.full import design, popups
from bc250_core.text import plain_tooltip
from bc250_core.theme import GREY, ORANGE

from . import hardware
from .runner import reports_dir
from .widgets import ValueButton

if TYPE_CHECKING:
    from .history import History

# The BC-250's Cyan Skillfish die: 40 CUs (24 enabled from the factory), 8 Zen 2 cores with SMT (6 enabled).
MAX_CUS, MAX_CORES, MAX_THREADS = 40, 8, 16
SPEEDTEST_HISTORY_NAME = "bc250-speedtest-history.csv"     # the engine's test 44, beside its reports


@dataclass
class Item:
    value: str
    color: str
    tip: str


def _gb(n_bytes: float) -> str:
    return f"{n_bytes / 1e12:.2f} TB" if n_bytes >= 1e12 else f"{n_bytes / 1e9:.0f} GB"


LATEST_STOCK_BIOS = 5
_STOCK_BIOS = re.compile(r"^[LP]?([1-5])\.00$")
_MODDED_BIOS = re.compile(r"meimei|mod|unlock", re.IGNORECASE)


def bios_rating(version: str) -> tuple[float, str]:
    """(share of the stock 5.00 BIOS, description), with the same rules as test 00 of the engine.
    A modded BIOS counts as current: its unlocks show up in the CU and core counts."""
    if _MODDED_BIOS.search(version):
        return 1.0, "modded BIOS"
    if m := _STOCK_BIOS.match(version.strip()):
        n = int(m.group(1))
        return n / LATEST_STOCK_BIOS, ("latest stock BIOS" if n == LATEST_STOCK_BIOS
                                       else f"older stock BIOS, the latest is {LATEST_STOCK_BIOS}.00")
    return 0.5, "a version test 00 does not know"


def latest_speedtest(folder: Path) -> dict[str, str] | None:
    """The newest row of the engine's speed test history."""
    try:
        with (folder / SPEEDTEST_HISTORY_NAME).open(newline="", encoding="utf-8-sig", errors="replace") as fh:
            rows = list(csv.DictReader(fh))
    except OSError:
        return None
    return rows[-1] if rows else None


def _vs_stock(value: int, stock: int) -> str:
    return "unlocked" if value > stock else "stock" if value == stock else "below stock"


BIOS_BOX_CHARS = 10


def collect(history: History | None, home: Path = Path.home(), reports: Path | None = None,
            firmware: hardware.Smbios | None = None,
            topology: tuple[int, int] | None | bool = False, drives: list[hardware.Drive] | None = None,
            system: int | None | bool = False) -> dict[str, Item]:
    """Everything shown on the page, as (value, color, tooltip) per box. The tests give what Windows would."""
    items: dict[str, Item] = {}
    firmware = hardware.smbios() if firmware is None else firmware
    if firmware.bios_version:
        version = firmware.bios_version
        shown = version if len(version) <= BIOS_BOX_CHARS else version[:BIOS_BOX_CHARS - 1] + "…"
        share, rating = bios_rating(version)
        items["bios"] = Item(shown, GREY if share >= 1 else ORANGE,
                             f"BIOS {version}, {rating}.\nVendor: {firmware.bios_vendor or 'unknown'}, "
                             f"date: {firmware.bios_date or 'unknown'}. Read from the firmware's SMBIOS tables.")
    else:
        items["bios"] = Item("—", GREY, "Windows gives no BIOS version on this system.")

    cus = history.latest_config("cus") if history else None
    items["cus"] = (Item(f"{cus[0]}/{MAX_CUS}", GREY, f"Compute units routed, out of the {MAX_CUS} on the die. "
                         f"Stock is 24, so this is {_vs_stock(cus[0], 24)}.\nFrom test 21 or 42, run {cus[1]}.")
                    if cus else Item("—", GREY, "Run test 21 in the category GPU and graphics, or the benchmark, to see "
                                     "the CU count."))

    live = hardware.cpu_topology() if topology is False else topology
    if live:
        cores, threads = live
        source = "Windows runs on them now."
    else:
        c = history.latest_config("cores") if history else None
        t = history.latest_config("threads") if history else None
        cores, threads = (c[0] if c else None), (t[0] if t else None)
        source = f"From the test history, run {c[1]}." if c else ""
    for key, value, top, stock, what in (("cores", cores, MAX_CORES, 6, "Physical CPU cores"),
                                         ("threads", threads, MAX_THREADS, 12, "CPU threads")):
        if value is None:
            items[key] = Item("—", GREY, "Run test 25 in the category CPU and firmware to see this.")
        else:
            items[key] = Item(f"{value}/{top}", GREY, f"{what} active, out of the {top} on the die. Stock is "
                              f"{stock}, so this is {_vs_stock(value, stock)}. {source}".strip())

    row = latest_speedtest(reports or reports_dir())
    for key, metric, column, label in (("down", "net.down_mbps", "down_mbps", "Download"),
                                       ("up", "net.up_mbps", "up_mbps", "Upload")):
        found = history.latest_metric(metric) if history else None
        if found is None and row and row.get(column):
            try:
                found = (float(row[column]), row.get("date", "?"))
            except ValueError:
                found = None
        items[key] = (Item(f"{found[0]:.0f} Mbps", GREY, f"{label} speed of the latest internet speed test "
                           f"(test 44), {found[1]}.") if found
                      else Item("—", GREY, "Run the internet speed test, test 44 in the category Network."))

    number = hardware.system_drive_number(hardware.windows_root()) if system is False else system
    found = [d for d in (hardware.drives() if drives is None else drives) if d.number == number and d.size]
    if found:
        drive = found[0]
        kind = "NVMe" if drive.nvme else "Not an NVMe drive"
        items["disk"] = Item(_gb(drive.size), GREY, f"Capacity of the drive Windows runs from, {drive.model}.\n"
                             f"{kind}.")
    else:
        items["disk"] = Item("—", GREY, "Windows gives no size for the drive it runs from.")
    try:
        usage = shutil.disk_usage(home)
    except OSError:
        usage = None
    if usage and usage.total:
        free = usage.free / usage.total
        items["free"] = Item(f"{_gb(usage.free)}/{_gb(usage.total)}", GREY if free >= 0.1 else ORANGE,
                             f"Free space on the drive of your user folder, {free:.0%} free. "
                             "The box is marked below 10% free.")
    else:
        items["free"] = Item("—", GREY, "Could not read the free space.")

    total = history.latest_metric("pkg.total") if history else None
    if total:
        tip = f"Installed programs and apps, from test 45 run {total[1]}."
        sources = history.latest_run_metrics("pkg.total").get("pkg.sources") if history else None
        if sources is not None:
            tip += f"\nSources: {sources:.0f}"
        items["pkgs"] = Item(f"{total[0]:.0f}", GREY, tip)
    else:
        items["pkgs"] = Item("—", GREY, "Run test 45 in the category Updates to count the installed programs.")
    return items


BOXES = [("bios", "BIOS version"), ("cus", "Unlocked CUs"), ("cores", "CPU cores"), ("threads", "CPU threads"),
         ("down", "Speedtest DL"), ("up", "Speedtest UL"), ("disk", "System drive"), ("free", "Free space"),
         ("pkgs", "Package count")]


class SystemOverviewPage(QWidget):
    def __init__(self, history_provider=lambda: None, reports: Path | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self._history = history_provider
        self.reports = reports
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(popups.px(design.ROW_GAP))
        self.facts = QLabel("Choose a box for its details.")
        self.facts.setWordWrap(True)
        grid = QGridLayout()
        grid.setSpacing(popups.px(design.ROW_GAP))
        self.boxes: dict[str, ValueButton] = {}
        for i, (key, label) in enumerate(BOXES):
            box = ValueButton(label)
            box.set_scale(popups.px(1000) / 1000)
            box.setMinimumWidth(popups.px(400))
            box.clicked.connect(lambda _checked=False, key=key: self.facts.setText(self.tips.get(key, "")))
            self.boxes[key] = box
            grid.addWidget(box, i // 3, i % 3)
        layout.addLayout(grid)
        self.facts.ensurePolished()
        self.facts.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.facts.setMinimumHeight(popups.px(4 * design.POPUP_FONT * 7 // 5))      # room for the longest details
        layout.addWidget(self.facts)
        self.tips: dict[str, str] = {}

    def refresh(self) -> None:
        for key, item in collect(self._history(), reports=self.reports).items():
            box = self.boxes[key]
            self.tips[key] = item.tip
            box.set_value(item.value, plain_tooltip(item.tip), None if item.color == GREY else item.color)
