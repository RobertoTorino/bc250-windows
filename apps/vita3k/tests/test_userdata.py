# SPDX-License-Identifier: GPL-3.0-or-later
"""Vita3K's own folder (userdata.py): the config.yml build 4464 writes, its storage in the folder whatever pref-path
says, the three parts of the firmware as Vita3K counts them, a game's own settings file and the last line of
Vita3K's log."""

from __future__ import annotations

import os

from conftest import CONFIG_4464, install_firmware, write_vita3k_files

from vita3k_manager import userdata


def test_vita3ks_folder_is_the_apps(tmp_path):
    """The app's Vita3K folder, which every build's portable junction points to."""
    from vita3k_manager import emulator
    assert userdata.config_dir() == tmp_path / "data" / "bc250-windows-suite" / "win-vita3k" / "Vita3K"
    assert userdata.config_dir() == emulator.data_folder()


def test_the_config_yml_of_build_4464():
    config = userdata.read_map(CONFIG_4464)
    assert config["backend-renderer"] == "Vulkan" and config["boot-apps-full-screen"] == "false"
    assert config["pref-path"] == "" and config["user-id"] == ""                  # "": Vita3K's default
    assert "controller-binds" not in config and not any(k.startswith(("-", ".")) for k in config)   # lists left out


def test_the_storage_where_vita3k_keeps_it(tmp_path):
    """In its portable mode Vita3K keeps the storage in fs in its folder, and pref-path does not move it."""
    assert userdata.storage(write_vita3k_files(tmp_path / "a")) == tmp_path / "a" / "fs"
    assert userdata.storage(tmp_path / "none") == tmp_path / "none" / "fs"        # Vita3K never started
    moved = write_vita3k_files(tmp_path / "b", "'D:\\Vita3K\\'")
    assert userdata.read_map(moved / "config.yml")["pref-path"] == "D:\\Vita3K\\"
    assert userdata.storage(moved) == tmp_path / "b" / "fs"


def test_the_firmware_parts(tmp_path):
    vita_fs = tmp_path / "Vita3K"
    none = userdata.firmware(vita_fs)
    assert (none.system, none.fonts, none.preinstalled, none.ready) == (False, False, False, False)
    (vita_fs / "vs0").mkdir(parents=True)
    assert not userdata.firmware(vita_fs).system                                  # an empty folder is not installed
    install_firmware(vita_fs, fonts=False)
    assert userdata.firmware(vita_fs).system and not userdata.firmware(vita_fs).ready
    install_firmware(vita_fs)
    fw = userdata.firmware(vita_fs)
    assert fw.ready and not fw.preinstalled                                        # the preinstalled apps are optional
    install_firmware(vita_fs, preinstalled=True)
    assert userdata.firmware(vita_fs).preinstalled


def test_what_one_install_wrote(tmp_path):
    vita_fs = tmp_path / "Vita3K"
    install_firmware(vita_fs, preinstalled=True)
    for path in vita_fs.rglob("*"):
        os.utime(path, (1000, 1000))                                               # installed long ago
    old = userdata.firmware_written(vita_fs, 2000)
    assert (old.system, old.fonts, old.preinstalled) == (False, False, False)
    (vita_fs / "os0").mkdir()
    (vita_fs / "os0" / "psp2bootconfig.skprx").write_bytes(b"\0")                 # the system software writes os0 too
    (vita_fs / "sa0" / "data" / "font" / "pvf" / "ltn0.pvf").write_bytes(b"\1")
    now = userdata.firmware_written(vita_fs, 2000)
    assert (now.system, now.fonts, now.preinstalled) == (True, True, False)
    assert not userdata.firmware_written(tmp_path / "none", 0).system


def test_the_lines_the_app_owns_are_set_in_place(tmp_path):
    """The welcome window and the update check off (owner, 03-11-2026): the lines set where build 4464 wrote them,
    every other line kept; a second run changes nothing; a missing key goes before the end, a missing file is made."""
    config = write_vita3k_files(tmp_path / "Vita3K")
    path = userdata.config_path(config)
    before = path.read_text(encoding="utf-8").splitlines()
    assert userdata.prepare(config) == ["its welcome window off", "its update check off"]
    after = path.read_text(encoding="utf-8").splitlines()
    assert len(after) == len(before) and after[0] == "---" and after[-1] == "..."
    assert [a for a, b in zip(after, before) if a != b] == ["show-welcome: false", "check-for-updates-mode: 0"]
    assert userdata.read_map(path)["show-welcome"] == "false" and userdata.read_map(path)["user-id"] == ""
    stamp = path.stat().st_mtime_ns
    assert userdata.prepare(config) == [] and path.stat().st_mtime_ns == stamp
    assert userdata.set_values(path, {"new-key": "1"}) == ["new-key"] and after[-2] != "new-key: 1"
    assert path.read_text(encoding="utf-8").splitlines()[-2:] == ["new-key: 1", "..."]
    fresh = tmp_path / "fresh"
    assert userdata.prepare(fresh) == ["its welcome window off", "its update check off"]
    assert userdata.config_path(fresh).read_text() == "---\nshow-welcome: false\ncheck-for-updates-mode: 0\n...\n"


def test_the_last_line_of_vita3ks_log(tmp_path):
    """What a run without Vita3K's window ended with: Vita3K.exe has no console, so its log tells."""
    log = tmp_path / "vita3k.log"
    assert userdata.last_line(log) == ""                                            # no log yet
    log.write_text("[info] Installing firmware file D:\\PSP2UPDAT.PUP\n[error] Failed to open PUP\n\n  \n")
    assert userdata.last_line(log) == "[error] Failed to open PUP"
    log.write_bytes(b"[info] \xff bytes that are no UTF-8\n")
    assert userdata.last_line(log) == "[info] \ufffd bytes that are no UTF-8"


def test_a_games_own_file_vita3k_could_not_read_is_left_alone(tmp_path):
    """Vita3K deletes a file of its own it cannot read; the app changes nothing in it and says so."""
    import pytest
    config = write_vita3k_files(tmp_path / "Vita3K")
    path = userdata.game_config(config, "PCSE00002")
    path.parent.mkdir()
    path.write_text("<config><emulator")
    with pytest.raises(OSError, match="cannot be read"):
        userdata.write_screen(config, "PCSE00002", userdata.FILL)
    assert path.read_text() == "<config><emulator" and userdata.read_screen(config, "PCSE00002") == userdata.FIT
