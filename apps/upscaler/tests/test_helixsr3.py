# SPDX-License-Identifier: GPL-3.0-or-later
"""HelixSR Scaler (owner, 20-11-2026: for games without FSR 3.1): the whole release kept in the payload, installed
and removed with HelixSR's own bridge, its deployments' state, the native Vulkan kernels and the Deploy page's two
ways."""

from __future__ import annotations

import zipfile
from pathlib import Path
from unittest import mock

import pytest

from tests.conftest import HLX, README_3, make_release
from upscaler import backend
from upscaler.backend import HelixError

FOOTER = b"HXSRNET1" + (7).to_bytes(8, "little") * 2 + (1).to_bytes(8, "little")


def scaler_payload(tmp_path: Path, built: bool = True) -> Path:
    """A payload with the release for HelixSR Scaler: the bridge, Scaler's download, HLX DLSS (built or not)."""
    folder = make_release(tmp_path / "HelixSR-3.4.1")
    (folder / "setup").mkdir()
    (folder / backend.BRIDGE).write_text("print('{}')\n")
    (folder / backend.SCALER_PKG / "OptiScaler.dll").write_bytes(b"MZ optiscaler")
    (folder / backend.NGX_DLL).write_bytes(b"MZ helixsr" + (b"weightskernels" + FOOTER if built else b""))
    payload = tmp_path / "payload"
    copied = backend.import_payload(folder, payload)
    assert backend.SCALER_RELEASE + "/" in copied
    return payload


@pytest.fixture
def setup_python(tmp_path, monkeypatch):
    """The embeddable Python the setup fetched, which runs the bridge."""
    python = tmp_path / "HelixSR" / "python" / "python.exe"
    python.parent.mkdir(parents=True)
    python.write_bytes(b"MZ-python")
    monkeypatch.setattr(backend, "HELIX_DATA", tmp_path / "HelixSR")
    return python


class Bridge:
    """subprocess.run for the bridge: records the calls, answers with *answer* (JSON) on stdout."""

    def __init__(self, answer: dict | str, code: int = 0, stderr: str = ""):
        self.answer, self.code, self.stderr, self.calls = answer, code, stderr, []

    def __call__(self, argv, **kwargs):
        import json
        import subprocess
        self.calls.append((argv, kwargs))
        out = self.answer if isinstance(self.answer, str) else json.dumps(self.answer)
        return subprocess.CompletedProcess(argv, self.code, "some line\n" + out + "\n", self.stderr)


def test_the_release_for_helixsr_scaler(tmp_path):
    """Kept whole in the payload (hard links where it can), ready once HLX DLSS carries the network."""
    payload = scaler_payload(tmp_path)
    release = backend.scaler_release(payload)
    assert (release / backend.BRIDGE).is_file() and (release / "HLX-FSR4" / backend.HLX_DLL).is_file()
    assert (release / backend.NGX_DLL).stat().st_nlink == 2              # a link to the extracted release
    status = backend.payload_status(payload)
    assert status.hlx and status.scaler and backend.scaler_ready(payload)
    unbuilt = scaler_payload(tmp_path / "unbuilt", built=False)
    assert backend.scaler_available(unbuilt) and not backend.payload_status(unbuilt).scaler


def test_the_release_from_the_zip(tmp_path):
    archive = tmp_path / "HelixSR-3.4.1.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr(f"HelixSR-3.4.1/HLX-FSR4/{backend.HLX_DLL}", HLX)
        zf.writestr("HelixSR-3.4.1/README.md", README_3)
        zf.writestr(f"HelixSR-3.4.1/{backend.BRIDGE}", "print('{}')\n")
        zf.writestr(f"HelixSR-3.4.1/{backend.SCALER_PKG}/OptiScaler.dll", b"MZ")
        zf.writestr(f"HelixSR-3.4.1/{backend.NGX_DLL}", b"MZ helixsr")     # not built: the zip as downloaded
    payload = tmp_path / "payload"
    backend.import_payload(archive, payload)
    assert backend.scaler_available(payload) and not backend.scaler_ready(payload)
    assert (backend.scaler_release(payload) / "README.md").read_text() == README_3


def test_helixsr_scaler_through_the_bridge(tmp_path, setup_python):
    payload = scaler_payload(tmp_path)
    game = tmp_path / "Game"
    bridge = Bridge({"ok": True, "game": {"exe_folder": str(game / "Bin"), "scaler_dll": "dxgi.dll",
                                          "launch_options": None}, "messages": ["HelixSR Scaler installed as dxgi.dll"]})
    answer = backend.scaler_install(game, payload, runner=bridge)
    assert answer["game"]["scaler_dll"] == "dxgi.dll"
    argv, kwargs = bridge.calls[0]
    release = backend.scaler_release(payload)
    assert argv[0] == str(setup_python)
    assert argv[1:] == ["-I", str(release / backend.BRIDGE), str(release), "install", "--game", str(game),
                        "--way", "scaler", "--scaler", str(release / backend.SCALER_PKG), "--fg", "off"]
    assert kwargs["cwd"] == release and kwargs["timeout"] == backend.BRIDGE_TIMEOUT
    assert kwargs["creationflags"] == backend.NO_WINDOW
    backend.scaler_remove(game, payload, runner=bridge)
    assert bridge.calls[1][0][4:] == ["remove", "--game", str(game)]


def test_the_bridge_needs_the_setups_python(tmp_path, monkeypatch):
    payload = scaler_payload(tmp_path)
    monkeypatch.setattr(backend, "HELIX_DATA", tmp_path / "nothing")
    with pytest.raises(HelixError, match="setup's Python is missing"):
        backend.scaler_install(tmp_path / "Game", payload, runner=Bridge({"ok": True}))


def test_the_bridge_says_no(tmp_path, setup_python):
    payload = scaler_payload(tmp_path)
    with pytest.raises(HelixError, match=r"no game \(\.exe\) found"):
        backend.scaler_install(tmp_path, payload, runner=Bridge({"ok": False, "error": "no game (.exe) found in x"}))
    with pytest.raises(HelixError, match="gave no answer: Traceback"):
        backend.scaler_install(tmp_path, payload, runner=Bridge("not json", 1, "Traceback ..."))
    unbuilt = scaler_payload(tmp_path / "unbuilt", built=False)
    with pytest.raises(HelixError, match="needs HLX DLSS.s network"):
        backend.scaler_install(tmp_path, unbuilt, runner=Bridge({"ok": True}))
    with pytest.raises(HelixError, match="Import it again"):
        backend.scaler_remove(tmp_path, tmp_path / "empty", runner=Bridge({"ok": True}))
    # removed, but the bridge does not find a game outside the stores' libraries afterwards
    lost = Bridge({"ok": False, "error": "no game (.exe) found in x"})
    exe = tmp_path / "Game" / "Bin"
    exe.mkdir(parents=True)
    assert backend.scaler_remove(tmp_path / "Game", payload, runner=lost, exe_folder=exe)["ok"]
    (exe / backend.SCALER_RECORD).write_text("name=dxgi.dll\n")
    with pytest.raises(HelixError, match="no game"):                    # still there: it did not work
        backend.scaler_remove(tmp_path / "Game", payload, runner=lost, exe_folder=exe)


def test_a_helixsr_scaler_deployment(tmp_path, setup_python):
    """Its state from the install record and HLX DLSS in the game; an older build updates through the bridge."""
    payload = scaler_payload(tmp_path)
    game = tmp_path / "Game"
    exe = game / "Bin"
    (exe / "HelixSR").mkdir(parents=True)
    store = backend.DeploymentStore(tmp_path / "deployments.json")
    dep = store.record(game, backend.MODE_SCALER, "Game", "3.4.1")
    dep.target = str(exe)
    store.save()
    assert backend.DeploymentStore(tmp_path / "deployments.json").items[0].target == str(exe)
    assert dep.folder == exe and backend.deployment_state(dep, payload) == ("bad", "Removed")
    (exe / backend.SCALER_RECORD).write_text("name=dxgi.dll\n")
    assert backend.deployment_state(dep, payload) == ("warn", "Network files missing")
    built = backend.scaler_release(payload) / backend.NGX_DLL
    (exe / backend.NGX_DLL).write_bytes(built.read_bytes())
    assert backend.deployment_state(dep, payload) == ("ok", "In place")
    (exe / backend.NGX_DLL).write_bytes(b"MZ older" + FOOTER)
    dep.helixsr_version = "3.3.0"
    assert backend.deployment_state(dep, payload) == ("warn", backend.OLDER) and backend.needs_update(dep, payload)
    bridge = Bridge({"ok": True, "game": {}})
    with mock.patch.object(backend.subprocess, "run", bridge):
        backend.update_deployment(dep, payload)
    assert bridge.calls[0][0][4:6] == ["install", "--game"]


def test_the_deploy_page(qapp):
    """Replace and HelixSR Scaler; Scaler's Deploy needs HLX DLSS's network built and a game folder."""
    from upscaler.pages import DeployPage
    page = DeployPage()
    assert not page.mode_replace.isHidden() and not page.mode_scaler.isHidden()
    assert page.mode() == backend.MODE_REPLACE
    assert "*.original.dll" in page.replace_info.text_ and "Vulkan" in page.scaler_info.text_
    page.set_payload_ready(True, False)
    page.mode_scaler.setChecked(True)
    assert page.mode() == backend.MODE_SCALER
    page.game_path.setText("C:/Games/Some Game")
    assert not page.deploy.isEnabled() and "not built yet" in page.deploy.toolTip()
    page.set_payload_ready(True, True)
    assert page.deploy.isEnabled() and page.remove.isEnabled()
    page.game_path.setText("")
    assert not page.deploy.isEnabled()


def test_the_vulkan_kernels_from_the_build_record(tmp_path):
    """The payload says from the builder's record whether HLX DLSS's Vulkan kernels were built."""
    payload = scaler_payload(tmp_path / "p")
    assert not backend.payload_status(payload).vulkan                  # no record
    record = backend.scaler_release(payload) / backend.BUILD_RECORD
    record.write_text('{"vulkan": false, "shaders": 120}')
    assert not backend.scaler_vulkan(payload)
    record.write_text('{"vulkan": true, "shaders": 120}')
    assert backend.payload_status(payload).vulkan
    unbuilt = scaler_payload(tmp_path / "u", built=False)
    (backend.scaler_release(unbuilt) / backend.BUILD_RECORD).write_text('{"vulkan": true}')
    assert not backend.scaler_vulkan(unbuilt)                           # no network: nothing to run them with


def test_the_vulkan_option_on_the_setup_page(qapp):
    from upscaler.setup_page import SetupPage
    page = SetupPage()
    seen = []
    page.vulkan_changed.connect(seen.append)
    assert not page.vulkan.isChecked()                                 # off by default
    page.set_vulkan(True)
    assert page.vulkan.isChecked() and seen == []                      # restored without a signal
    page.vulkan.setChecked(False)
    assert seen == [False]
