# SPDX-License-Identifier: GPL-3.0-or-later
"""The Virtual Controller: what a report of the DualSense becomes, when one is plugged in and unplugged, a game's rumble,
and Turn on and Turn off. No test opens the driver or a controller."""

from __future__ import annotations

import queue
import struct
import time
import tomllib
from types import SimpleNamespace

import pytest

from quickfix import ROOT, rescue, vc

USB = SimpleNamespace(node="edge", name="DualSense Edge", connection="USB cable", bus="usb", edge=True, info="usb")


def report(sticks=(128, 128, 128, 128), triggers=(0, 0), buttons=(8, 0, 0), bus="usb", counter=0):
    body = bytes([*sticks, *triggers, counter, *buttons]) + bytes(50)
    return b"\x01" + body if bus == "usb" else b"\x31\x00" + body


def sent(**given):
    return struct.unpack("<HBBhhhh", vc.translate(vc.inputs(report(**given), given.get("bus", "usb"))))


def test_the_buttons_go_to_their_places():
    assert sent(buttons=(8, 0, 0))[0] == 0
    assert sent(buttons=(8 | 0x20, 0, 0))[0] == 0x1000                  # Cross is A
    assert sent(buttons=(8 | 0x40, 0, 0))[0] == 0x2000                  # Circle is B
    assert sent(buttons=(8 | 0x10, 0, 0))[0] == 0x4000                  # Square is X
    assert sent(buttons=(8 | 0x80, 0, 0))[0] == 0x8000                  # Triangle is Y
    assert sent(buttons=(8, 0x01 | 0x02, 0))[0] == 0x0300               # L1 and R1
    assert sent(buttons=(8, 0x10 | 0x20, 0x01))[0] == 0x0430            # Create, Options and PS
    assert sent(buttons=(8, 0x40 | 0x80, 0))[0] == 0x00C0               # L3 and R3
    assert sent(buttons=(1, 0, 0))[0] == 0x0001 | 0x0008                # the d-pad up and right
    assert sent(buttons=(8, 0x04 | 0x08, 0x02 | 0x04))[0] == 0          # L2, R2, the touchpad and Mute have no button


def test_the_sticks_and_triggers_keep_their_whole_range():
    assert sent(sticks=(0, 0, 255, 255), triggers=(255, 7))[1:] == (255, 7, -32768, 32767, 32767, -32768)
    assert all(abs(value) < 200 for value in sent()[3:])                # at rest, far inside any dead zone


def test_bluetooth_has_its_own_layout_and_its_short_report_is_left_out():
    assert sent(buttons=(8 | 0x20, 0, 0), bus="bluetooth")[0] == 0x1000
    assert vc.inputs(report(), "bluetooth") is None
    assert vc.inputs(b"\x01\x80", "usb") is None


class Device:
    """A controller that gives the reports it is told to and keeps what is written to it."""
    written: list[bytes] = []

    def __init__(self, _info):
        self.reports = Device.reports

    def get_feature(self, _report):
        raise OSError("none")

    def read(self, _ms):
        try:
            return self.reports.get(timeout=0.01)
        except queue.Empty:
            return b""

    def write(self, data):
        Device.written.append(data)

    def close(self):
        pass


class Bus:
    def __init__(self):
        self.sent, self.asked, self.closed = [], queue.Queue(), False

    def plug_in(self):
        return 1

    def submit(self, number, data):
        self.sent.append((number, data))

    def rumble(self, _number, stop):
        while not stop.is_set():
            try:
                return self.asked.get(timeout=0.01)
            except queue.Empty:
                pass
        return None

    def close(self):
        self.closed = True


def until(true):
    end = time.monotonic() + 5
    while not true() and time.monotonic() < end:
        time.sleep(0.005)
    assert true()


@pytest.fixture
def one():
    """A Virtual Controller on a driver and a controller of the test's own."""
    Device.reports, Device.written = queue.Queue(), []
    bus, said, marks = Bus(), [], []

    def mark():
        marks.append("plugged")
        return lambda: marks.append("unplugged")
    virtual = vc.VirtualController(USB, said.append, lambda: bus, Device, mark)
    yield SimpleNamespace(virtual=virtual, bus=bus, said=said, marks=marks)
    virtual.close()


def test_only_what_changed_is_passed_on(one):
    for counter in range(5):
        Device.reports.put(report(counter=counter))
    Device.reports.put(report(buttons=(8 | 0x20, 0, 0)))
    until(lambda: len(one.bus.sent) == 2 and Device.reports.empty())
    assert one.bus.sent[1] == (1, vc.translate(vc.inputs(report(buttons=(8 | 0x20, 0, 0)), "usb")))
    one.virtual.close()
    assert one.bus.closed and one.marks == ["plugged", "unplugged"] and not one.virtual.failed


def test_a_games_rumble_comes_back_and_says_when_ps_was_held(one):
    one.bus.asked.put((0, 0))                                           # a stop while nothing runs is not written
    Device.reports.put(report(buttons=(8, 0x10, 0x01)))
    until(lambda: one.virtual.guide)
    one.bus.asked.put((40, 10))
    until(lambda: len(Device.written) == 1)
    assert (Device.written[0][4], Device.written[0][3]) == (40, 10)     # strong is the left motor, weak the right one
    assert "A program asked for a rumble, strong 40 and weak 10, while PS was held." in one.said
    one.virtual.close()
    assert len(Device.written) == 2 and Device.written[1][3:5] == b"\0\0"       # its motors do not run on


def test_without_the_driver_it_says_why():
    def refused():
        raise OSError(0, "ViGEmBus is not installed")
    Device.reports = queue.Queue()
    virtual = vc.VirtualController(USB, print, refused, Device, lambda: lambda: None)
    virtual.thread.join(5)
    assert virtual.failed == "ViGEmBus is not installed"


class Made:
    def __init__(self, found, _log):
        self.found, self.failed, self.closed = found, "", False

    def close(self):
        self.closed = True


def test_one_for_each_controller_while_it_is_turned_on(tmp_path):
    said: list[str] = []
    virtuals = vc.Virtuals(tmp_path, said.append, Made)
    virtuals.look({"edge": USB})
    assert virtuals.open == {}
    (tmp_path / vc.ON).touch()
    virtuals.look({"edge": USB, "two": USB})
    first = virtuals.open["edge"]
    virtuals.look({"edge": USB})
    assert list(virtuals.open) == ["edge"] and virtuals.open["edge"] is first
    first.failed = "ViGEmBus is not installed"
    virtuals.look({"edge": USB})                                        # tried again, and said once
    assert first.closed and virtuals.open["edge"] is not first
    virtuals.open["edge"].failed = "ViGEmBus is not installed"
    virtuals.look({"edge": USB})
    assert said == ["The Virtual Controller stopped: ViGEmBus is not installed"]
    last = virtuals.open["edge"]
    (tmp_path / vc.ON).unlink()
    virtuals.look({"edge": USB})
    assert last.closed and virtuals.open == {}


def test_rescues_service_has_them(tmp_path):
    seen = []

    class Virtuals:
        def __init__(self, where, _log):
            assert where == tmp_path

        def look(self, present):
            seen.append(list(present))

        def gone(self, node):
            seen.append(f"gone {node}")

        def close(self):
            seen.append("closed")

    pad = SimpleNamespace(found=USB, held=lambda: False, close=lambda: None)
    now, listed = [0.0], [[USB]]
    service = rescue.Service(tmp_path, lambda _text: None, paths=lambda: [str(len(listed[0]))], find=lambda: listed[0],
                             open_pad=lambda _found: pad, clock=lambda: now[0], virtuals=Virtuals)
    service.step()
    service.step()                                                      # not at every look at the buttons
    listed[0], now[0] = [], rescue.SCAN
    service.step()
    service.close()
    assert seen == [["edge"], "gone edge", [], "closed"]


def test_turn_on_and_turn_off(tmp_path):
    here = {"now": False}

    def service():
        here["now"] = True
        return True
    assert vc.turn_on(tmp_path, lambda: "", service) == "ViGEmBus is not installed." and not vc.wanted(tmp_path)
    assert vc.turn_on(tmp_path, lambda: "bus", service, lambda: ["edge"], lambda: here["now"]) == ""
    assert vc.wanted(tmp_path)
    here["now"] = False
    assert "rescue.log" in vc.turn_on(tmp_path, lambda: "bus", lambda: True, lambda: ["edge"], lambda: False, 0)
    assert vc.turn_on(tmp_path, lambda: "bus", lambda: True, list, lambda: False, 0) == ""      # it waits for one
    assert "did not start" in vc.turn_on(tmp_path, lambda: "bus", lambda: False)
    assert vc.turn_off(tmp_path, lambda: False, 0) == "" and not vc.wanted(tmp_path)
    assert "still" in vc.turn_off(tmp_path, lambda: True, 0)


def test_the_setup_comes_with_the_app_and_is_checked_before_it_starts():
    script = (ROOT / "install-vigembus.ps1").read_text(encoding="utf-8")
    [setup] = tomllib.loads((ROOT / "binaries.toml").read_text(encoding="utf-8"))["binary"]
    assert f"$Name = '{setup['file']}'" in script and f"$Sha = '{setup['sha256']}'" in script
    assert "Invoke-WebRequest" not in script and "http" not in script
    assert script.index("-ne $Sha") < script.index("Get-AuthenticodeSignature") < script.index("Start-Process")
    assert "Nefarius" in (ROOT / setup["license"]).read_text(encoding="utf-8")
    assert script.isascii()                     # Windows PowerShell 5.1 reads a file without a BOM as ANSI
