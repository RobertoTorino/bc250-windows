# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import time

from conftest import FIRMWARE_REPORT, find, plug, unplug
from controller import idle, inputs

ADDRESS = "A0B1C2D3E4F5"


CAME = "DualSense Edge on Bluetooth came and is watched."


class FakeReports:
    problem = error = ""

    def __init__(self, info):
        self.info, self.used, self.closed = info, [], False

    def in_use(self):
        if self.error:
            raise OSError(self.error)
        return self.used.pop(0) if self.used else False

    def summary(self):
        return "It sent 12 reports, the last 0.1 s ago."

    def close(self):
        self.closed = True


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def watcher(tmp_path, minutes=10, disconnect=None, address=ADDRESS):
    opened, asked, logged, clock = [], [], [], Clock()
    notified = []

    def open_reports(info):
        opened.append(FakeReports(info))
        return opened[-1]

    def fake_disconnect(address):
        asked.append(address)
        return disconnect(address) if disconnect else ""
    w = idle.Watcher(lambda: minutes, find=find(tmp_path / "sys"), open_reports=open_reports,
                     address=lambda node: address, disconnect=fake_disconnect, clock=clock, log=logged.append,
                     notify=lambda *text: notified.append(text) or True, game=lambda: False)
    w.notified = notified
    return w, opened, asked, logged, clock


def test_what_counts_as_use():
    assert not idle.active(inputs.Reading())
    assert not idle.active(inputs.Reading(sticks=(0.1, -0.2, 0.05, 0.0), triggers=(0.05, 0.0)))    # drift
    assert idle.active(inputs.Reading(frozenset({"cross"})))
    assert idle.active(inputs.Reading(sticks=(0.0, 0.0, 0.0, -0.6)))
    assert idle.active(inputs.Reading(triggers=(0.0, 0.3)))


def test_a_controller_on_bluetooth_is_switched_off_after_the_minutes_unused(tmp_path):
    node = plug(tmp_path / "sys", bus="bluetooth")
    w, opened, asked, logged, clock = watcher(tmp_path)
    w.step()
    [reports] = opened
    assert reports.info.instance == node
    clock.now += 9 * 60
    reports.used.append(True)                       # used at 9 minutes: the wait starts again
    w.step()
    clock.now += 9 * 60
    w.step()
    assert asked == []
    clock.now += 60
    w.step()
    assert asked == [ADDRESS]
    assert logged == [CAME, "DualSense Edge on Bluetooth was not used for 10 minutes. It is switched off."]
    assert w.notified == [("DualSense Edge switched off",
                           "Not used for 10 minutes. Press the PS button to switch it on again.")]


def test_on_the_cable_it_is_left_alone(tmp_path):
    plug(tmp_path / "sys")
    w, opened, asked, _logged, clock = watcher(tmp_path)
    w.step()
    clock.now += 3600
    w.step()
    assert opened == [] and asked == []


def test_off_reads_nothing_and_closes_what_it_read(tmp_path):
    plug(tmp_path / "sys", bus="bluetooth")
    minutes = [10]
    w, opened, asked, _logged, clock = watcher(tmp_path)
    w.minutes = lambda: minutes[0]
    w.step()
    minutes[0] = 0
    clock.now += 3600
    w.step()
    assert opened[0].closed and asked == [] and w.watched == {}


def test_a_failed_switch_off_is_logged_and_tried_again_after_another_wait(tmp_path):
    plug(tmp_path / "sys", bus="bluetooth")
    w, _opened, asked, logged, clock = watcher(tmp_path, minutes=30,
                                               disconnect=lambda a: "Bluetooth did not let go of the controller.")
    w.step()
    clock.now += 30 * 60
    w.step()
    clock.now += 60
    w.step()
    assert len(asked) == 1 and "could not be switched off. Bluetooth did not let go" in logged[1]
    [(summary, body)] = w.notified
    assert summary == "DualSense Edge not switched off" and "Hold the PS button for 10 seconds" in body
    clock.now += 30 * 60
    w.step()
    assert len(asked) == 2


def test_without_its_address_nothing_is_asked_of_bluetooth(tmp_path):
    plug(tmp_path / "sys", bus="bluetooth")
    w, _opened, asked, logged, clock = watcher(tmp_path, address="")
    w.step()
    clock.now += 10 * 60
    w.step()
    assert asked == [] and "Windows did not give its Bluetooth address." in logged[1]


def test_a_controller_that_leaves_is_let_go(tmp_path):
    plug(tmp_path / "sys", bus="bluetooth")
    w, opened, _asked, logged, clock = watcher(tmp_path)
    w.step()
    unplug(tmp_path / "sys")
    clock.now += idle.LOOK
    w.step()
    assert opened[0].closed and w.watched == {}
    assert logged == [CAME, "DualSense Edge on Bluetooth left. It sent 12 reports, the last 0.1 s ago."]


def test_the_log_says_what_the_watch_does_with_a_controller(tmp_path):
    """Each controller that came, whether it answered the question for its full reports, and one that stopped
    answering while Windows still lists it: the watch opens it again. One that cannot be opened is said once."""
    plug(tmp_path / "sys", bus="bluetooth")
    w, opened, _asked, logged, clock = watcher(tmp_path)
    w.step()
    opened[0].error = "The controller did not answer"
    w.step()
    assert opened[0].closed and logged == [CAME, "DualSense Edge on Bluetooth stopped answering: The controller did "
                                                 "not answer. It sent 12 reports, the last 0.1 s ago."]
    opening = w.open_reports

    def silent(info):
        reports = opening(info)
        reports.problem = "OSError: no answer"
        return reports

    def refused(info):
        raise OSError("Windows did not open the controller")
    w.open_reports = refused
    w.step()
    clock.now += idle.LOOK
    w.step()
    assert logged[2:] == ["DualSense Edge on Bluetooth came, but it could not be opened: Windows did not open the "
                          "controller"]                           # said once, tried at every step
    w.open_reports = silent
    w.step()
    assert logged[3:] == [CAME + " It did not answer the question for its full reports: OSError: no answer"]


def test_off_is_said_once_in_the_log(tmp_path):
    plug(tmp_path / "sys", bus="bluetooth")
    w, _opened, _asked, logged, _clock = watcher(tmp_path)
    w.step()
    w.minutes = lambda: 0
    w.step()
    w.step()
    assert logged == [CAME, "Off when unused is set to Never. The app watches no controller."]


class SlowDevice:
    """An open controller whose read waits a little when nothing came, as Windows' does."""

    def __init__(self):
        self.inputs: list[bytes] = []
        self.asked: list[int] = []
        self.gone = False
        self.closed = False

    def get_feature(self, report_id):
        self.asked.append(report_id)
        return FIRMWARE_REPORT

    def read(self, _timeout_ms=100):
        if self.gone:
            raise OSError("gone")
        if self.inputs:
            return self.inputs.pop(0)
        time.sleep(0.005)
        return b""

    def close(self):
        self.closed = True


def wait_for(done) -> None:
    end = time.monotonic() + 5
    while not done() and time.monotonic() < end:
        time.sleep(0.005)


def test_reports_tell_use_from_rest(tmp_path):
    node = plug(tmp_path / "sys", bus="bluetooth")
    device = SlowDevice()
    info = find(tmp_path / "sys")()[0].info
    reports = idle.Reports(info, open_device=lambda info: device)
    assert info.instance == node and device.asked == [0x20]        # the full input reports turned on first
    at_rest = bytes([0x31, 0x00, 128, 128, 128, 128, 0, 0, 0, 0x08, 0, 0]) + bytes(52)
    pressed = bytes([0x31, 0x00, 128, 128, 128, 128, 0, 0, 0, 0x28, 0, 0]) + bytes(52)    # Cross
    device.inputs.append(at_rest)
    wait_for(lambda: not device.inputs)
    assert not reports.in_use()
    device.inputs += [at_rest, pressed, at_rest]
    wait_for(lambda: reports.used)
    assert reports.in_use() and not reports.in_use()       # nothing new came
    wait_for(lambda: reports.count == 4)
    assert reports.problem == "" and reports.summary().startswith("It sent 4 reports, the last 0.")
    device.gone = True
    wait_for(lambda: reports.failed)
    try:
        reports.in_use()
    except OSError:
        pass
    else:
        raise AssertionError("a controller that left is not reported")
    assert reports.error == "gone"
    reports.close()
    assert device.closed


def test_several_controllers_each_have_their_own_wait(tmp_path):
    plug(tmp_path / "sys", bus="bluetooth")
    plug(tmp_path / "sys", product=0x0CE6, bus="bluetooth", instance=5)
    w, opened, asked, logged, clock = watcher(tmp_path)
    w.step()
    used = next(reports for reports in opened if reports.info.product == 0x0DF2)
    clock.now += 9 * 60
    used.used.append(True)                          # the Edge is in use, the DualSense is not
    w.step()
    clock.now += 60
    w.step()
    assert [summary for summary, _body in w.notified] == ["DualSense switched off"]
    assert len(asked) == 1


def test_the_last_used_times_go_to_the_state_file_for_the_window(tmp_path):
    node = plug(tmp_path / "sys", bus="bluetooth")
    state = tmp_path / "data" / "idle.json"             # its folder is made when it is not there
    w, opened, _asked, _logged, clock = watcher(tmp_path)
    w.state = state
    w.step()
    assert idle.read_state(state) == {idle.key(node): 1000.0}      # a controller came: written at once
    assert node not in state.read_text()                            # its device ID holds its Bluetooth address
    clock.now += 2
    opened[0].used.append(True)
    w.step()
    assert idle.read_state(state) == {idle.key(node): 1000.0}      # used, but within SAVE of the last write
    clock.now += idle.SAVE
    w.step()
    assert idle.read_state(state) == {idle.key(node): 1002.0}
    w.minutes = lambda: 0                                           # Never: nothing is watched
    w.step()
    assert idle.read_state(state) == {}


def test_while_steam_runs_a_game_the_controllers_stay_on(tmp_path):
    """A game Steam runs keeps every controller on, used or not; the wait starts over when it ends. Looked for only
    while a controller is there, once per LOOK."""
    plug(tmp_path / "sys", bus="bluetooth")
    game = [False]
    looks = []
    w, opened, asked, logged, clock = watcher(tmp_path)
    w.game = lambda: looks.append(clock.now) or game[0]
    w.step()
    clock.now += 9 * 60
    game[0] = True
    w.step()
    assert logged == [CAME, "Steam runs a game. The controllers stay on."]
    clock.now += 60 * 60
    w.step()
    assert asked == []                                                      # an hour unused in the game: on
    game[0] = False
    clock.now += idle.LOOK
    w.step()
    assert logged[-1] == "The game ended. The wait of each controller starts over."
    clock.now += 9 * 60
    w.step()
    assert asked == []                                                      # the wait started over
    clock.now += 60
    w.step()
    assert asked == [ADDRESS]
    assert len(looks) == 6 and len(set(looks)) == 6                        # once per step here: each a LOOK apart


def test_a_game_is_known_by_the_number_steam_names():
    assert not idle.game_running(lambda: 0)
    assert idle.game_running(lambda: 1245620)


def test_read_state_without_the_watch(tmp_path):
    assert idle.read_state(tmp_path / "none.json") == {}
    (tmp_path / "bad.json").write_text("not json")
    assert idle.read_state(tmp_path / "bad.json") == {}


def test_the_watch_runs_once_and_the_window_sees_it(qapp, tmp_path, monkeypatch):
    """With a lock of its own: an installed app's watch may run on this computer."""
    from bc250_core import instance
    monkeypatch.setattr(instance, "lock_path", lambda name: str(tmp_path / name))
    assert not idle.running()
    lock = idle.hold()
    assert lock is not None and idle.running() and idle.hold() is None
    lock.unlock()
    assert not idle.running()


def test_a_step_that_fails_is_logged_and_tried_again(tmp_path, monkeypatch):
    """On Bazzite systemd starts the service again; on Windows the watch goes on by itself."""
    told = []
    monkeypatch.setattr(idle.applog, "once", told.append)
    w, _opened, _asked, _logged, _clock = watcher(tmp_path)
    look = w.find

    def broken():
        raise RuntimeError("no answer")
    w.find = broken
    assert idle.next_step(w) == idle.RETRY
    assert told == ["The idle watch could not look at the controllers. RuntimeError: no answer"]
    w.find = look
    assert idle.next_step(w) == idle.LOOK                           # nobody there yet
    plug(tmp_path / "sys", bus="bluetooth")
    w.looked = float("-inf")
    assert idle.next_step(w) == idle.PERIOD
