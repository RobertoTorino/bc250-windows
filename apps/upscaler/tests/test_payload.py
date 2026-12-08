# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import io
import zipfile

import pytest

from upscaler import backend
from upscaler.backend import HelixError
from tests.conftest import HLX, README_3, make_release


def test_status_of_empty_folder(tmp_path):
    status = backend.payload_status(tmp_path / "payload")
    assert not status.ready and not status.hlx and not status.scaler and status.version == ""


def test_hlx_is_recognized(tmp_path):
    (tmp_path / "hlx.dll").write_bytes(HLX)
    (tmp_path / "footer.dll").write_bytes(b"MZ" + b"\0" * 100 + b"HLXFSR4D" + b"\0" * 16)
    (tmp_path / "game.dll").write_bytes(b"MZ-game")
    assert backend.is_hlx(tmp_path / "hlx.dll") and backend.is_hlx(tmp_path / "footer.dll")
    assert not backend.is_hlx(tmp_path / "game.dll") and not backend.is_hlx(tmp_path / "missing.dll")


def zip_release(path, dll: bytes = HLX) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("HelixSR-3.4.1/README.md", README_3)
        zf.writestr("HelixSR-3.4.1/LICENSE", "license")
        zf.writestr(f"HelixSR-3.4.1/helixsr-scaler/OptiScaler/{backend.HLX_DLL}", dll)
        zf.writestr(f"HelixSR-3.4.1/HLX-FSR4/{backend.HLX_DLL}", dll)
        zf.writestr("HelixSR-3.4.1/HelixSR/helixsr.dll", b"MZ helixsr")
        zf.writestr("HelixSR-3.4.1/helixsr-setup.ps1", "# setup\n")
    path.write_bytes(buf.getvalue())


@pytest.mark.parametrize("kind", ["folder", "nested", "zip"])
def test_import_a_release(tmp_path, release, kind):
    """HLX FSR 4 and the notices come in, from the extracted folder, a folder around it or the zip."""
    source = release
    if kind == "nested":
        source = tmp_path / "Downloads"
        source.mkdir()
        release.rename(source / "extracted")
    elif kind == "zip":
        source = tmp_path / "HelixSR-3.4.1.zip"
        zip_release(source)
    payload = tmp_path / "payload"
    copied = backend.import_payload(source, payload)
    assert sorted(copied) == sorted([backend.HLX_DLL, "README.md", "LICENSE"])
    assert not (payload / "helixsr-setup.ps1").exists()
    status = backend.payload_status(payload)
    assert status.hlx and status.ready and status.version == "3.4.1"
    assert backend.payload_dll(payload) == payload / backend.HLX_DLL


def test_import_refuses_a_release_without_hlx(tmp_path):
    folder = make_release(tmp_path / "HelixSR-3.4.1", dll=b"MZ not hlx")
    with pytest.raises(HelixError, match=r"No HLX-FSR4\\amd_fidelityfx_upscaler_dx12.dll found"):
        backend.import_payload(folder, tmp_path / "payload")


def test_import_refuses_what_is_no_release(tmp_path):
    (tmp_path / "junk").mkdir()
    (tmp_path / "junk" / "readme.txt").write_text("x")
    with pytest.raises(HelixError, match="takes HelixSR 3"):
        backend.import_payload(tmp_path / "junk", tmp_path / "payload")
    with pytest.raises(HelixError, match="does not exist"):
        backend.import_payload(tmp_path / "missing", tmp_path / "payload")
    (tmp_path / "notzip.zip").write_bytes(b"nope")
    with pytest.raises(HelixError, match="not a zip archive"):
        backend.import_payload(tmp_path / "notzip.zip", tmp_path / "payload")
