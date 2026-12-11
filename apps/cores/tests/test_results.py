# SPDX-License-Identifier: GPL-3.0-or-later
"""results.py writes the test's results into one JSON file and loads them back: the start's files and the logs stay
out, the window's record of the switch stays with the board, and a file whose sha256 check fails loads nothing. The
share window offers Google Drive, the clipboard and Bluetooth."""

from __future__ import annotations

import json

import pytest

from core_unlock import progress, results, share


def make_results(folder):
    (folder / "logs").mkdir(parents=True)
    (folder / "config").write_text("BASE_CORES=0 1 2 4 5 6\nROUNDS=3\nTIME=600\nPHASE=bisect\nNEW_CORES=3 7\n")
    (folder / "runs.tsv").write_text("2026-12-10 04:35:08\t39\t1\tcontrol\t0-11\tPASS\n")
    (folder / "tools-wizard").write_text("phase=stock\nswitch=on\ninstalled=1\nunlock_boot=39\nwarnings=busy\n")
    (folder / "logs" / "r1-control.log").write_text("passed\n")
    for name in results.BOOT_FILES:
        (folder / name).write_text("boot\n")
    (folder / "prime95").mkdir()
    (folder / "prime95" / "results.txt").write_bytes(b"x")
    return folder


def rewrite(path, change, sha=True):
    """The file again, after change(body) on its JSON. sha=True writes a matching sha256, as a deliberate edit could."""
    body = json.loads(path.read_text())
    change(body)
    if sha:
        body["sha256"] = results._sha256(body["board"], body["files"])
    path.write_text(json.dumps(body))


def test_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(results, "board_name", lambda: "bc250-1")
    folder = make_results(tmp_path / "a")
    (folder / "odd").write_bytes(b"\xff\xfe not utf-8\n")
    path = results.pack(folder, tmp_path / "out")
    assert path.name == "win-core-unlock-results-bc250-1.json"
    body = json.loads(path.read_text())
    assert body["board"] == "bc250-1"
    assert sorted(body["files"]) == ["config", "odd", "runs.tsv", "tools-wizard"]
    assert body["files"]["config"].splitlines()[0] == "BASE_CORES=0 1 2 4 5 6"
    target = tmp_path / "b"
    assert results.unpack(path, target) == 4
    assert (target / "runs.tsv").read_text().endswith("PASS\n")
    assert (target / "odd").read_bytes() == b"\xff\xfe not utf-8\n"
    assert progress.load(target).new_cores == [3, 7]


def test_the_switch_stays_with_the_board(tmp_path):
    """What the window knew of cores.on and its starts belongs to the Windows that ran the test, not to this one."""
    path = results.pack(make_results(tmp_path / "a"), tmp_path / "out")
    target = tmp_path / "b"
    results.unpack(path, target)
    assert progress.read_wizard(target) == {"phase": "stock", "warnings": "busy"}
    assert not progress.unlock_installed(target)


def test_boot_files_and_folders_stay_out(tmp_path):
    names = [name for name, _ in results.shared_files(make_results(tmp_path / "a"))]
    assert not set(names) & results.BOOT_FILES
    assert not [name for name in names if name.startswith("logs")]
    assert "prime95" not in names
    assert not results.has_results(tmp_path / "empty")
    only_wizard = tmp_path / "w"
    only_wizard.mkdir()
    (only_wizard / "tools-wizard").write_text("switch=off\n")
    assert not results.has_results(only_wizard)


@pytest.mark.parametrize("change", [
    lambda body: body["files"].update({"config": "PHASE=control\n"}),                  # a changed result
    lambda body: body["files"].pop("tools-wizard"),                                    # a result missing
    lambda body: body.update(board="bc250-2"),                                         # another board's name
])
def test_changed_file_loads_nothing(tmp_path, change):
    path = results.pack(make_results(tmp_path / "a"), tmp_path / "out")
    rewrite(path, change, sha=False)
    with pytest.raises(ValueError, match="sha256"):
        results.unpack(path, tmp_path / "b")
    assert not (tmp_path / "b").exists()


@pytest.mark.parametrize("name", ["../outside", "C:\\outside", "c:outside", "prime95/results.txt",
                                  "logs\\..\\..\\outside", ".."])
def test_path_outside_the_folder_loads_nothing(tmp_path, name):
    path = results.pack(make_results(tmp_path / "a"), tmp_path / "out")
    rewrite(path, lambda body: body["files"].update({name: "evil\n"}))
    with pytest.raises(ValueError, match="other files"):
        results.unpack(path, tmp_path / "b")
    assert not (tmp_path / "b").exists() and not (tmp_path / "outside").exists()


def test_other_file_is_refused(tmp_path):
    other = tmp_path / "holiday.json"
    other.write_text("{}")
    with pytest.raises(ValueError, match="not a results file"):
        results.unpack(other, tmp_path / "b")
    for text in ("not json", "[]", '{"board": "x"}', '{"board": "x", "files": {"a": 1}, "sha256": ""}'):
        broken = tmp_path / "win-core-unlock-results-x.json"
        broken.write_text(text)
        with pytest.raises(ValueError, match="not a results file"):
            results.unpack(broken, tmp_path / "b")


def test_the_file_is_made_in_the_apps_own_folder(home):
    folder = progress.state_dir()
    folder.mkdir(parents=True)
    (folder / "config").write_text("PHASE=control\n")
    path = results.pack()
    assert path.parent == results.share_dir() and str(path).startswith(str(home))


def test_share_window(qapp, tmp_path, monkeypatch):
    file = tmp_path / "win-core-unlock-results-bc250-1.json"
    file.write_text("{}")
    opened, started = [], []
    monkeypatch.setattr(share.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()) or True)
    monkeypatch.setattr(share.subprocess, "Popen", lambda argv: started.append(argv))
    monkeypatch.setattr(share.QTimer, "singleShot", lambda ms, slot: started.append(("close", ms)))
    dialog = share.ShareDialog(file)
    assert [p.text() for p in (dialog.drive, dialog.copy, dialog.bluetooth)] == ["Google Drive", "Copy", "Bluetooth"]
    dialog.drive.click()
    assert opened == [share.DRIVE_URL] and started[0] == ["explorer", f"/select,{file}"]
    assert dialog.done.text() == share.DRIVE_DONE and ("close", share.CLOSE_MS) in started
    assert not dialog.copy.isEnabled()

    dialog = share.ShareDialog(file)
    dialog.copy.click()
    urls = share.QApplication.clipboard().mimeData().urls()
    assert [u.toLocalFile() for u in urls] == [file.as_posix()] and dialog.done.text() == share.COPIED

    if share.fsquirt().is_file():
        dialog = share.ShareDialog(file)
        started.clear()
        dialog.bluetooth.click()
        assert started[0] == [str(share.fsquirt())] and dialog.done.text() == share.BLUETOOTH
