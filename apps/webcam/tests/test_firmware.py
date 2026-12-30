# SPDX-License-Identifier: GPL-3.0-or-later
"""The firmware file (firmware.py): the pinned download checked by size and SHA-256, a file of the user's, and what
is refused."""

from __future__ import annotations

import hashlib

import pytest

from webcam import camera, firmware


def test_each_pin_is_a_known_file_of_its_model():
    assert set(firmware.PINS) == set(camera.MODELS) and firmware.PINS[camera.PS5] is firmware.PINNED
    for model, pinned in firmware.PINS.items():
        assert firmware.KNOWN[pinned.sha256].model == model and pinned.url.startswith("https://")


@pytest.mark.parametrize("model, name, short", [(camera.PS5, "cfi-zey1.bin", "21.01"),
                                                (camera.PS4, "ps4-camera.bin", "PS4 1.50")])
def test_download_stores_the_checked_file(tmp_path, monkeypatch, model, name, short):
    pinned = firmware.PINS[model]
    data = b"x" * pinned.size
    digest = hashlib.sha256(data).hexdigest()
    monkeypatch.setitem(firmware.KNOWN, digest, firmware.KNOWN[pinned.sha256])
    monkeypatch.setitem(firmware.PINS, model, firmware.Pinned(pinned.url, digest, len(data), "test"))
    path = firmware.download(model, tmp_path, get=lambda url: data if url == pinned.url else b"")
    assert path == tmp_path / name and firmware.read(model, tmp_path) == data      # a file of its own per model
    assert firmware.short(data) == short


def test_download_refuses_another_file(tmp_path):
    with pytest.raises(firmware.FirmwareError, match="not the expected one"):
        firmware.download(camera.PS5, tmp_path, get=lambda url: b"other")
    assert firmware.read(camera.PS5, tmp_path) is None


def test_download_says_why_it_failed(tmp_path):
    def offline(url):
        raise OSError("no network")
    with pytest.raises(firmware.FirmwareError, match="no network"):
        firmware.download(camera.PS5, tmp_path, get=offline)


def test_an_own_file_is_taken(tmp_path):
    source = tmp_path / "mine.bin"
    source.write_bytes(b"\x01\x02")
    firmware.take(camera.PS5, source, tmp_path / "kept")
    assert firmware.read(camera.PS5, tmp_path / "kept") == b"\x01\x02"
    assert firmware.short(b"\x01\x02") == "Own file" and firmware.describe(b"\x01\x02").startswith("Unknown file")


def test_what_cannot_be_the_firmware_is_refused(tmp_path):
    for data, reason in ((b"", "empty"), (b"x" * (firmware.MAX_SIZE + 1), "too large")):
        source = tmp_path / "f.bin"
        source.write_bytes(data)
        with pytest.raises(firmware.FirmwareError, match=reason):
            firmware.take(camera.PS5, source, tmp_path / "kept")


def test_the_other_cameras_firmware_is_refused(monkeypatch):
    monkeypatch.setitem(firmware.KNOWN, hashlib.sha256(b"ps4").hexdigest(),
                        firmware.Known("ps4-camera", "PS4 system software", "PS4", ""))
    with pytest.raises(firmware.FirmwareError, match="another camera"):
        firmware.check(camera.PS5, b"ps4")
    firmware.check(camera.PS4, b"ps4")


def test_a_missing_file_says_so(tmp_path):
    with pytest.raises(firmware.FirmwareError, match="could not be read"):
        firmware.take(camera.PS5, tmp_path / "gone.bin", tmp_path)


def test_the_folder_is_the_suites(tmp_path):
    assert firmware.path(camera.PS5).parts[-3:] == ("win-webcam", "firmware", "cfi-zey1.bin")
