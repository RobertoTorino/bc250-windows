# SPDX-License-Identifier: GPL-3.0-or-later
"""Base and Extended System Score: a stock BC-250 on BIOS 5.00, set up as recommended, scores 100.

Hardware items lose points below their default and only add to the Extended score above it, so the Base score never
exceeds 100. Configuration items (IOMMU, mitigations, ACPI fix, page file) are either right or not. Everything is
read on demand: what Windows gives any user (hardware.py, the network link), and for the rest each test's newest
report lines (read_sections()).

The VRAM split of the Bazzite score is left out: its 6 GB default answers framebuffer pin failures on Linux, and
whether the Windows driver has them is not tested. It stays out for now (owner, 09-12-2026). The score is a share of
the weights that are here, so a stock board still scores 100."""

from __future__ import annotations

import ctypes
import math
import re
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from bc250_core.full import popups
from bc250_core.text import plain_tooltip, window_title
from bc250_core.theme import ACCENT, SILVER_TEXT, THEME, YELLOW, muted

from . import APP_NAME, hardware
from .logstore import RECENT, list_logs
from .runner import ERROR, SUCCESS, WARNING
from .scores import score_color
from .sysoverview import _gb, bios_rating
from .widgets import LINE_COLORS

DEFAULT_CUS, DEFAULT_CORES, DEFAULT_THREADS = 24, 6, 12
SHADER_ARRAYS = 4                 # 2 shader engines x 2 arrays; CUs come in WGPs of 2
CU_STEP = SHADER_ARRAYS * 2       # an evenly distributed CU count is a multiple of 8: 24, 32, 40
DEFAULT_NVME_READ_MBPS = 850      # PCIe 2.0 slot, ~1000 MB/s raw ceiling; a good drive reads ~85% of it
DEFAULT_NVME_BYTES = 500e9        # the "512 GB class": 480/500/512 GB drives all count as the default
MIN_FULL_NVME_BYTES = 480e9
DEFAULT_LINK_MBPS = 1000
LOG_BONUS = 0.25                  # Extended: +25% of the weight per doubling above the default
TEXT_GREEN, TEXT_ORANGE = LINE_COLORS[SUCCESS], LINE_COLORS[WARNING]
TEXT_RED = LINE_COLORS[ERROR]     # no red: our orange takes its place (owner, 05-12-2026)
HARDWARE, CONFIGURATION = "Hardware", "Configuration"


# --- The report lines ---------------------------------------------------------------------------------------------

_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) - (.*)$")
_HEADER = re.compile(r"^\[TEST (\d{2})\]")
_END = re.compile(r"^\[SUMMARY\]|^All tests completed")


@dataclass
class Section:
    test_id: str
    when: str               # when the test started, as 2026-12-09 17:28:52
    lines: list[str]        # its lines without the time


def sections_of(lines: Iterable[str]) -> list[Section]:
    """The tests of one report, each with its lines."""
    found: list[Section] = []
    current: Section | None = None
    for raw in lines:
        m = _LINE.match(raw.rstrip("\r").lstrip("\ufeff"))
        if not m:
            continue
        when, body = m.groups()
        if h := _HEADER.match(body):
            current = Section(h.group(1), when, [])
            found.append(current)
        elif _END.match(body):
            current = None
        elif current is not None:
            current.lines.append(body)
    return found


def read_sections(paths: Iterable[Path] | None = None) -> dict[str, list[Section]]:
    """Each test's sections in the reports, newest first. *paths*: the reports to read, by default the recent ones
    of logstore.list_logs()."""
    found: dict[str, list[Section]] = {}
    for path in (list_logs()[:RECENT] if paths is None else paths):
        try:
            lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError:
            continue
        for section in sections_of(lines):
            found.setdefault(section.test_id, []).append(section)
    for sections in found.values():
        sections.sort(key=lambda s: s.when, reverse=True)
    return found


def _newest(sections: dict[str, list[Section]], test_ids: tuple[str, ...], read: Callable[[Section], object]):
    """(value, section) of the newest section of *test_ids* that *read* finds a value in; (None, None) when none
    does. At the same time the first test id wins."""
    candidates = [s for test_id in test_ids for s in sections.get(test_id, [])]
    candidates.sort(key=lambda s: s.when, reverse=True)                     # stable: the order of test_ids stays
    for section in candidates:
        value = read(section)
        if value is not None:
            return value, section
    return None, None


def _match(section: Section, pattern: str) -> re.Match | None:
    regex = re.compile(pattern)
    return next((m for line in section.lines if (m := regex.search(line))), None)


def _bench(section: Section) -> dict[str, str]:
    """The key=value pairs of test 42's BENCH: line."""
    m = _match(section, r"^BENCH: (.*)$")
    return dict(re.findall(r"(\w+)=(\S*)", m.group(1))) if m else {}


def cu_count(section: Section) -> tuple[int, list[int]] | None:
    """(CUs, CUs per shader array or []) from test 21, or the CUs of test 42's BENCH: line."""
    if section.test_id == "42":
        cus = _bench(section).get("cus", "")
        return (int(cus), []) if cus.isdigit() and int(cus) > 0 else None
    m = _match(section, r"Active Compute Units: (\d+) of 40")
    if not m:
        return None
    arrays = _match(section, r"CUs per shader array \(WGP masks\): ([\d, ]+)$")
    per_array = [int(n) for n in arrays.group(1).split(",") if n.strip().isdigit()] if arrays else []
    return int(m.group(1)), per_array


def cpu_topology(section: Section) -> tuple[int, int] | None:
    """(cores, threads) from test 25, or from test 42's BENCH: line."""
    if section.test_id == "42":
        kv = _bench(section)
        c, t = kv.get("cores", ""), kv.get("threads", "")
        return (int(c), int(t)) if c.isdigit() and t.isdigit() else None
    m = _match(section, r"^INFO: .*: (\d+) cores, (\d+) threads$")
    return (int(m.group(1)), int(m.group(2))) if m else None


def bios_version(section: Section) -> str | None:
    """The firmware's version string from test 00."""
    m = _match(section, r"^INFO: BIOS: .* version '([^']*)'")
    return m.group(1) if m and m.group(1) else None


def read_speed(section: Section) -> int | None:
    """MB/s of test 43's sequential read."""
    m = _match(section, r"^SUCCESS: Sequential read: (\d+) MB/s")
    return int(m.group(1)) if m else None


def acpi_fix(section: Section) -> bool | None:
    """Whether this start went through bc250acpi.efi and it installed its tables (test 70). Test 26 counts only when
    the processor both changed its frequency and used C2, which needs the tables."""
    lines = section.lines
    if section.test_id == "26":
        return True if {"SUCCESS: The processor changes its frequency.",
                        "SUCCESS: The processor uses the idle state C2."} <= set(lines) else None
    if "SUCCESS: The processor power tables of bc250acpi.efi are installed for this start." in lines:
        return True
    missing = ("WARNING: This start did not go through bc250acpi.efi", "WARNING: bc250acpi.efi did not take this",
               "ERROR: bc250acpi.efi reported an error", "WARNING: bc250acpi.efi ran but did not install")
    return False if any(line.startswith(missing) for line in lines) else None


def mitigations_off(section: Section) -> bool | None:
    """Whether test 24's registry values turn off the CPU mitigations: bits 1 and 2 in the override and the mask."""
    m = _match(section, r"^INFO: FeatureSettingsOverride: ([^,]+), FeatureSettingsOverrideMask: (.+)$")
    if not m:
        return None
    o, k = (int(v) if v.strip().isdigit() else None for v in m.groups())
    return o is not None and k is not None and o & 3 == 3 and k & 3 == 3


def iommu_off(section: Section) -> bool | None:
    """Test 23: the IOMMU is off when Windows reports no DMA protection."""
    if any(line.startswith("SUCCESS: IOMMU is not active") for line in section.lines):
        return True
    if any(line.startswith("ERROR: IOMMU is ENABLED") for line in section.lines):
        return False
    return None


def page_file(section: Section) -> bool | None:
    """Test 14: whether a page file is active."""
    if any(line.startswith("INFO: Page file ") for line in section.lines):
        return True
    if "WARNING: No page file is active at all." in section.lines:
        return False
    return None


# --- What Windows reads now ---------------------------------------------------------------------------------------

class _Guid(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]


class _IfRow(ctypes.Structure):
    """MIB_IF_ROW2 (netioapi.h), 1352 bytes."""
    _fields_ = [("luid", ctypes.c_uint64), ("index", ctypes.c_uint32), ("guid", _Guid),
                ("alias", ctypes.c_wchar * 257), ("description", ctypes.c_wchar * 257),
                ("address_length", ctypes.c_uint32), ("address", ctypes.c_ubyte * 32),
                ("permanent_address", ctypes.c_ubyte * 32), ("mtu", ctypes.c_uint32), ("type", ctypes.c_uint32),
                ("tunnel_type", ctypes.c_uint32), ("media_type", ctypes.c_uint32), ("physical_medium", ctypes.c_uint32),
                ("access_type", ctypes.c_uint32), ("direction_type", ctypes.c_uint32), ("flags", ctypes.c_ubyte),
                ("oper_status", ctypes.c_uint32), ("admin_status", ctypes.c_uint32), ("connect_state", ctypes.c_uint32),
                ("network_guid", _Guid), ("connection_type", ctypes.c_uint32), ("transmit_speed", ctypes.c_uint64),
                ("receive_speed", ctypes.c_uint64), ("counters", ctypes.c_uint64 * 18)]


class _IfTable(ctypes.Structure):
    _fields_ = [("count", ctypes.c_uint32), ("rows", _IfRow * 1)]


_HARDWARE_INTERFACE, _FILTER_INTERFACE = 0x01, 0x02
_MEDIUM_802_3 = 14                # NdisPhysicalMedium802_3: wired Ethernet, as test 44 tells it from Wi-Fi
_UP = 1                           # IfOperStatusUp


def link_speed() -> tuple[str, int] | None:
    """(adapter, Mbit/s) of the fastest wired link that is up: a network card's own interface, not a virtual
    switch or a filter on top of it."""
    if sys.platform != "win32":
        return None
    iphlpapi = ctypes.WinDLL("iphlpapi")
    table = ctypes.POINTER(_IfTable)()
    if iphlpapi.GetIfTable2(ctypes.byref(table)) != 0:
        return None
    best: tuple[str, int] | None = None
    try:
        rows = ctypes.cast(ctypes.byref(table.contents.rows), ctypes.POINTER(_IfRow * table.contents.count)).contents
        for row in rows:
            if (row.flags & _HARDWARE_INTERFACE and not row.flags & _FILTER_INTERFACE
                    and row.physical_medium == _MEDIUM_802_3 and row.oper_status == _UP and row.receive_speed > 0):
                mbps = row.receive_speed // 1_000_000
                if best is None or mbps > best[1]:
                    best = (row.alias, mbps)
    finally:
        iphlpapi.FreeMibTable(table)
    return best


# --- The score ----------------------------------------------------------------------------------------------------

@dataclass
class Factor:
    label: str
    weight: int
    value: str          # "—" when not measured yet
    default: str
    base: float         # points toward the Base score, at most the weight
    extended: float     # points toward the Extended score, may exceed the weight
    note: str
    group: str = HARDWARE
    warning: str = ""

    @property
    def measured(self) -> bool:
        return self.value != "—"


@dataclass
class SystemScore:
    factors: list[Factor]

    @property
    def weight(self) -> int:
        return sum(f.weight for f in self.factors)

    def _share(self, points: float) -> int:
        # Rounded down: 99.6 is not a fully set up stock board.
        return math.floor(100 * points / self.weight + 1e-6) if self.weight else 0

    @property
    def base(self) -> int:
        return min(100, self._share(sum(f.base for f in self.factors)))

    @property
    def extended(self) -> int:
        return max(self.base, self._share(sum(f.extended for f in self.factors)))

    @property
    def missing(self) -> list[Factor]:
        return [f for f in self.factors if not f.measured]

    @property
    def warnings(self) -> list[str]:
        return [f.warning for f in self.factors if f.warning]


def _factor(label: str, weight: int, value: str, default: str, ratio: float | None, above: str,
            note: str, group: str = HARDWARE, warning: str = "") -> Factor:
    """above: 'linear' (compute), 'log' (diminishing returns) or 'none' (no bonus above the default)."""
    if ratio is None:
        return Factor(label, weight, "—", default, 0.0, 0.0, note, group)
    ratio = max(0.0, ratio)
    if ratio <= 1 or above == "none":
        pts = weight * min(ratio, 1.0)
        return Factor(label, weight, value, default, pts, pts, note, group, warning)
    ext = weight * (ratio if above == "linear" else 1 + LOG_BONUS * math.log2(ratio))
    return Factor(label, weight, value, default, float(weight), ext, note, group, warning)


def _capacity_ratio(n_bytes: float) -> float:
    """Below the 512 GB class in proportion; from there on whole size classes only (512 GB, 1 TB, 2 TB, ...),
    so a 512 GB or a 1.024 TB drive scores exactly like a 500 GB or a 1 TB one."""
    if n_bytes < MIN_FULL_NVME_BYTES:
        return n_bytes / MIN_FULL_NVME_BYTES
    return 2.0 ** max(0, round(math.log2(n_bytes / DEFAULT_NVME_BYTES)))


def balanced_cus(total: int, per_array: list[int] | None) -> int:
    """The CU count the score uses. Work is spread over all four shader arrays, so the array with the fewest
    CUs sets the pace: an uneven unlock counts as the evenly distributed configuration below it."""
    if per_array and len(per_array) == SHADER_ARRAYS and sum(per_array) == total:
        return SHADER_ARRAYS * min(per_array)
    return total - total % CU_STEP


def _when(section: Section) -> str:
    return section.when[:16]


def _cu_factor(sections: dict[str, list[Section]]) -> Factor:
    found, section = _newest(sections, ("21", "42"), cu_count)
    if found is None:
        return _factor("GPU compute units", 20, "", f"{DEFAULT_CUS} CUs", None, "linear",
                       "Run test 21 (GPU) or 42 (benchmark).")
    total, per_array = found
    if len(per_array) != SHADER_ARRAYS or sum(per_array) != total:
        per_array = []
    counted = balanced_cus(total, per_array)
    note = f"From the run of {_when(section)}."
    warning = ""
    if counted != total:
        spread = f" Per shader array {', '.join(map(str, per_array))}." if per_array else ""
        warning = (f"The {total} CUs are not spread evenly over the shader arrays.{spread} They count as {counted} "
                   "CUs. Redo the CU unlock.")
        note += f" Counted as {counted}, the even configuration below {total}."
    value = f"{total} CUs" + (f" → {counted}" if counted != total else "")
    return _factor("GPU compute units", 20, value, f"{DEFAULT_CUS} CUs", counted / DEFAULT_CUS, "linear",
                   note, warning=warning)


def system_disk(drives: list[hardware.Drive]) -> tuple[str, int] | None:
    """(model, size in bytes) of the first NVMe drive."""
    return next(((d.model or f"disk {d.number}", d.size) for d in drives if d.nvme and d.size > 0), None)


def compute(sections: dict[str, list[Section]], health: int | None, firmware: hardware.Smbios | None = None,
            topology: tuple[int, int] | None | bool = False, drives: list[hardware.Drive] | None = None,
            link: tuple[str, int] | None | bool = False) -> SystemScore:
    """The score from each test's newest sections (read_sections()) and *health*, the health score of the newest
    results (scores.Stats.score). The firmware, the cores and threads, the drives and the link are read from Windows
    unless the tests give them; the report lines stand in where Windows has no answer."""
    firmware = hardware.smbios() if firmware is None else firmware
    topo = hardware.cpu_topology() if topology is False else topology
    if not topo:
        topo, _ = _newest(sections, ("25", "42"), cpu_topology)
    version = firmware.bios_version or _newest(sections, ("00",), bios_version)[0]
    rating = bios_rating(version) if version else None
    read, read_at = _newest(sections, ("43",), read_speed)
    acpi, acpi_at = _newest(sections, ("70", "26"), acpi_fix)
    mitig, _ = _newest(sections, ("24",), mitigations_off)
    iommu, _ = _newest(sections, ("23",), iommu_off)
    paging, _ = _newest(sections, ("14",), page_file)
    disk = system_disk(hardware.drives() if drives is None else drives)
    link = link_speed() if link is False else link
    return SystemScore([
        _cu_factor(sections),
        _factor("CPU cores / threads", 15, f"{topo[0]}C/{topo[1]}T" if topo else "",
                f"{DEFAULT_CORES}C/{DEFAULT_THREADS}T",
                0.75 * topo[0] / DEFAULT_CORES + 0.25 * topo[1] / DEFAULT_THREADS if topo else None, "linear",
                "Cores count 75%, SMT threads 25%." if topo else "Windows gives no processor count."),
        _factor("NVMe read speed", 10, f"{read} MB/s" if read else "", f"{DEFAULT_NVME_READ_MBPS} MB/s",
                read / DEFAULT_NVME_READ_MBPS if read else None, "log",
                f"Sequential read of test 43, {_when(read_at)}." if read else "Run the disk speed test (test 43)."),
        _factor("NVMe capacity", 5, _gb(disk[1]) if disk else "", "512 GB",
                _capacity_ratio(disk[1]) if disk else None, "log",
                f"Size of {disk[0]}." if disk else "No NVMe drive found."),
        _factor("Network link", 5, f"{link[1]} Mbit/s" if link else "", "1000 Mbit/s",
                link[1] / DEFAULT_LINK_MBPS if link else None, "log",
                f"Wired link of {link[0]}." if link else "No wired Ethernet link is up."),
        _factor("BIOS", 5, version or "", "5.00", rating[0] if rating else None, "none",
                rating[1][0].upper() + rating[1][1:] + "." if rating else "Windows gives no BIOS version.",
                CONFIGURATION),
        _factor("ACPI fix", 10, ("applied" if acpi else "missing") if acpi is not None else "", "applied",
                None if acpi is None else float(acpi), "none",
                ("bc250acpi.efi installed its processor power tables (test 70)." if acpi_at.test_id == "70" else
                 "The processor changes its frequency and uses C2 (test 26).") if acpi else
                "Without it the BC-250 has no frequency steps or idle states. See test 70." if acpi is not None else
                "Run test 70 (pre-boot program).", CONFIGURATION),
        _factor("CPU mitigations", 5, ("off" if mitig else "on") if mitig is not None else "", "off",
                None if mitig is None else float(mitig), "none",
                "The registry values that turn them off are set (test 24)." if mitig else
                "The registry values that turn them off are not set. See test 24." if mitig is not None else
                "Run test 24 (CPU mitigations).", CONFIGURATION),
        _factor("IOMMU", 5, ("disabled" if iommu else "enabled") if iommu is not None else "", "disabled",
                None if iommu is None else float(iommu), "none",
                "Windows reports no DMA protection, which needs the IOMMU (test 23)." if iommu else
                "The IOMMU is broken on the BC-250. Turn it off in the BIOS (test 23)." if iommu is not None else
                "Run test 23 (IOMMU).", CONFIGURATION),
        _factor("Page file", 5, ("active" if paging else "none") if paging is not None else "", "active",
                None if paging is None else float(paging), "none",
                "A page file is active (test 14)." if paging else
                "There is no page file. Let Windows manage its size (test 14)." if paging is not None else
                "Run test 14 (memory).", CONFIGURATION),
        _factor("Health score", 5, f"{health}%" if health is not None else "", "100%",
                health / 100 if health is not None else None, "none",
                "The health score of the newest results." if health is not None else "Run all tests.",
                CONFIGURATION),
    ])


# --- The dialog ---------------------------------------------------------------------------------------------------

def _tone(f: Factor) -> str:
    if not f.measured:
        return muted()
    share = f.base / f.weight
    return TEXT_GREEN if share >= 0.999 else TEXT_ORANGE if share >= 0.5 else TEXT_RED


class ScoreRing(QWidget):
    """The score as a ring: the first lap up to 100, a second lap in the accent for what goes beyond."""

    def __init__(self, score: int, color: str, caption: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.score, self.color, self.caption = score, color, caption
        self.setFixedSize(190, 190)

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(12, 12, self.width() - 24, self.height() - 24)
        for color, share in ((THEME.alt, 1.0), (self.color, min(self.score, 100) / 100),
                             (ACCENT, max(0, self.score - 100) / 100)):
            if share > 0:
                pen = QPen(QColor(color))
                pen.setWidth(14)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.drawArc(rect, 90 * 16, -round(360 * 16 * min(share, 1.0)))
        font = QFont(self.font())
        font.setPointSize(40)
        font.setWeight(QFont.Weight.ExtraBold)
        p.setFont(font)
        p.setPen(QColor(_dialog_text()))
        p.drawText(rect.adjusted(0, -14, 0, -14), Qt.AlignmentFlag.AlignCenter, str(self.score))
        font.setPointSize(10)
        font.setWeight(QFont.Weight.DemiBold)
        p.setFont(font)
        p.setPen(QColor(muted()))
        p.drawText(rect.adjusted(0, 56, 0, 0), Qt.AlignmentFlag.AlignCenter, self.caption)
        p.end()


class _Bar(QWidget):
    def __init__(self, share: float, extra: float, color: str, scale: float):
        super().__init__()
        self.share, self.extra, self.color, self.scale = share, extra, color, scale
        self.setFixedSize(popups.px(260), popups.px(12))

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        w, h = self.width(), self.height()
        p.setBrush(QColor(THEME.alt))
        p.drawRoundedRect(QRectF(0, 0, w, h), 4, 4)
        base_w = w * min(self.share, 1.0) / self.scale
        if base_w > 0:
            p.setBrush(QColor(self.color))
            p.drawRoundedRect(QRectF(0, 0, base_w, h), 4, 4)
        if self.extra > 0:
            p.setBrush(QColor(ACCENT))
            p.drawRoundedRect(QRectF(base_w, 0, min(w - base_w, w * self.extra / self.scale), h), 4, 4)
        p.end()


def _dialog_text() -> str:
    """The dialog is dark in every theme: the theme's own text in a dark one, silver on Silver."""
    return THEME.text if THEME.dark else SILVER_TEXT


ROW_FONT = 22


class SystemScoreDialog(QDialog):
    def __init__(self, result: SystemScore, extended: bool, parent: QWidget | None = None):
        super().__init__(parent)
        name = "Extended System Score" if extended else "Base System Score"
        self.setWindowTitle(window_title(name, APP_NAME))
        self.setObjectName("scoreDialog")
        # The dark themes' black window; a fixed black one on Silver, under its light text
        background = THEME.window if THEME.dark else "#000000"
        self.setStyleSheet(f"#scoreDialog {{ background:{background}; }} "
                           f"QLabel {{ color:{_dialog_text()}; background:transparent; }}")
        base = result.base
        score = result.extended if extended else base
        whole, area, body = QVBoxLayout(self), QScrollArea(), QWidget()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setWidget(body)
        whole.addWidget(area, 1)
        col = QVBoxLayout(body)
        col.setSpacing(16)

        head = QHBoxLayout()
        head.setSpacing(22)
        caption = f"base {base} + {score - base}" if extended else "out of 100"
        head.addWidget(ScoreRing(score, score_color(min(score, 100)), caption))
        text = QVBoxLayout()
        sub = QLabel("The Base score plus what upgrades add.\nA stock board scores its Base score here." if extended
                     else "A stock BC-250 on BIOS 5.00, set up as recommended, scores 100.\n"
                          "Upgrades count in the Extended score.")
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color:{muted()}; font-size:{popups.px(24)}px;")
        text.addStretch(1)
        text.addWidget(sub)
        text.addStretch(1)
        head.addLayout(text, 1)
        col.addLayout(head)

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(8)
        for c, h in enumerate(("Item", "Your board", "Default", "Points", "")):
            lbl = QLabel(h)
            lbl.setStyleSheet(f"color:{muted()}; font-size:{popups.px(20)}px; font-weight:600;")
            grid.addWidget(lbl, 0, c)
        r = 0
        for group in (HARDWARE, CONFIGURATION):
            factors = [f for f in result.factors if f.group == group]
            r += 1
            got = sum(f.extended if extended else f.base for f in factors)
            section = QLabel(f"{group}  ·  {got:.1f} / {sum(f.weight for f in factors)}")
            section.setStyleSheet(f"color:{ACCENT}; font-size:{popups.px(22)}px; font-weight:800; padding-top:6px;")
            grid.addWidget(section, r, 0, 1, 5)
            for f in factors:
                r += 1
                self._add_row(grid, r, f, extended)
        col.addLayout(grid)

        if result.warnings:
            warn = QLabel("⚠\ufe0e " + "\n⚠\ufe0e ".join(result.warnings))
            warn.setWordWrap(True)
            warn.setStyleSheet(f"color:{TEXT_ORANGE}; font-weight:700; font-size:{popups.px(22)}px;")
            col.addWidget(warn)

        if result.missing:
            miss = QLabel("Not measured yet, 0 points each:<br>" + "<br>".join(
                f"<b>{f.label}</b>&nbsp;&nbsp;{f.note}" for f in result.missing))
            miss.setWordWrap(True)
            miss.setStyleSheet(f"color:{muted()}; font-size:{popups.px(20)}px;")
            col.addWidget(miss)

        row = QHBoxLayout()
        row.addStretch(1)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        row.addWidget(close)
        whole.addLayout(row)

    @staticmethod
    def _add_row(grid: QGridLayout, r: int, f: Factor, extended: bool) -> None:
        tone = _tone(f)
        bonus = f.extended - f.weight if extended else 0.0
        if extended:
            pts = f"{f.extended:.1f}" + (f"  (+{bonus:.1f})" if bonus > 0.05 else "")
        else:
            pts = f"{f.base:.1f} / {f.weight}"
        # U+FE0E keeps the sign a text glyph, so it takes the color instead of rendering as an emoji.
        name_lbl = QLabel(f.label + (f" <span style='color:{YELLOW};'>⚠\ufe0e</span>" if f.warning else ""))
        name_lbl.setStyleSheet(f"font-weight:700; font-size:{popups.px(ROW_FONT)}px;")
        name_lbl.setToolTip(plain_tooltip("\n".join(filter(None, (f.note, f.warning)))))
        value_lbl = QLabel(f.value)
        value_lbl.setStyleSheet(f"color:{TEXT_ORANGE if f.warning else tone}; font-size:{popups.px(ROW_FONT)}px;")
        value_lbl.setToolTip(plain_tooltip(f.note))
        pts_lbl = QLabel(pts)
        pts_lbl.setStyleSheet(f"color:{ACCENT if bonus > 0.05 else tone}; font-weight:700; font-size:{popups.px(ROW_FONT)}px;")
        bar = _Bar(f.base / f.weight, max(0.0, bonus) / f.weight, tone, 2.0 if extended else 1.0)
        default_lbl = QLabel(f.default)
        default_lbl.setStyleSheet(f"font-size:{popups.px(ROW_FONT)}px;")
        for c, w in enumerate((name_lbl, value_lbl, default_lbl, pts_lbl, bar)):
            grid.addWidget(w, r, c, Qt.AlignmentFlag.AlignVCenter)
