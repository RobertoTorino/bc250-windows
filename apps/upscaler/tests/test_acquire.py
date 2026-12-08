# SPDX-License-Identifier: GPL-3.0-or-later
"""acquire.py with file:// URLs, a fake helixsr-setup.ps1 for the pins and a fake builder: no network."""

from __future__ import annotations

import hashlib
import io
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock

import pytest

from upscaler import acquire, backend
from upscaler.acquire import (
    Pin, ReleaseInfo, SetupRequest, SetupWorker, UpdateStatus, download, extract_zip, find_dlss_dlls, latest_release,
    needed_pins, parse_pins, unpack_dxc, unpack_numpy, unpack_python,
)
from tests.conftest import HLX, README_3

DLSS_BYTES = b"MZ-fake-nvngx-dlss-310.7.0"
DLSS_SHA = hashlib.sha256(DLSS_BYTES).hexdigest()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def local(url: str) -> Path:
    """The file a file:// URL names."""
    return Path(urllib.request.url2pathname(urllib.parse.urlparse(url).path))


def make_zip(path: Path, members: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    path.write_bytes(buf.getvalue())
    return buf.getvalue()


def make_dxc_zip(path: Path) -> bytes:
    """Microsoft's zip, which stores Windows paths."""
    return make_zip(path, {"bin\\x64\\dxc.exe": b"MZ-dxc", "bin\\x64\\dxcompiler.dll": b"MZ-dxcompiler",
                           "inc\\dxcapi.h": b"// header"})


def make_python_zip(path: Path) -> bytes:
    """python.org's embeddable package: python.exe at its top."""
    return make_zip(path, {"python.exe": b"MZ-python", "python314._pth": b"python314.zip\n.\n"})


def make_numpy_wheel(path: Path) -> bytes:
    return make_zip(path, {"numpy/__init__.py": b"", "numpy-2.5.3.dist-info/METADATA": b"Name: numpy\n"})


def setup_ps1(pins: dict[str, tuple[str, str]]) -> str:
    """helixsr-setup.ps1's $Downloads table, as HelixSR writes it."""
    rows = "".join(f"    {key} = @{{ url = '{url}'\n                sha = '{digest}' }}\n"
                   for key, (url, digest) in pins.items() if key != "dlss")
    return "$Data = Join-Path $env:LOCALAPPDATA 'HelixSR'\n$Downloads = @{\n" + rows + "}\n"


def pins_py(pins: dict[str, tuple[str, str]]) -> str:
    return f"DLSS_URL = '{pins['dlss'][0]}'\nDLSS_SHA256 = '{pins['dlss'][1]}'\n"


# The fake builder: records its arguments, appends the network to HLX DLSS's helixsr.dll on success and answers
# --status as the real one does; "no-network" finishes without building it.
BUILDER = """
import shutil
import sys
from pathlib import Path
a = sys.argv[1:]
out = Path(a[0])
dll = out / 'helixsr.dll'
footer = b'HXSRNET1' + (7).to_bytes(8, 'little') * 2 + (1).to_bytes(8, 'little')
if '--status' in a:
    print('network=%d fg=0' % dll.read_bytes().endswith(footer))
    sys.exit(0)
(out.parent / 'args.txt').write_text(' '.join(a))
print('[helixsr-setup] building the network ({0})'.format(BUILD))
if '--dlss' in a:
    shutil.copy(a[a.index('--dlss') + 1], out.parent / 'dlss-used.bin')
if BUILD == 'fail':
    print('[helixsr-setup] boom', file=sys.stderr)
    sys.exit(4)
if BUILD == 'ok':
    with dll.open('ab') as f:
        f.write(b'weightskernels' + footer)
"""


def make_release_zip(folder: Path, pins: dict[str, tuple[str, str]], build: str = "ok", dll: bytes = HLX,
                     ngx: bool = True) -> tuple[Path, bytes]:
    """A HelixSR 3.4.1 release zip whose scripts pin the given (url, sha) per key and whose builder is ours: HLX FSR 4
    built, HLX DLSS's helixsr.dll for the builder (*ngx*), HelixSR Scaler and the bridge."""
    path = folder / "HelixSR-3.4.1.zip"
    members = {
        "HelixSR-3.4.1/helixsr-setup.ps1": setup_ps1(pins).encode(),
        "HelixSR-3.4.1/setup/helixsr_setup.py": (pins_py(pins) + f"BUILD = {build!r}\n" + BUILDER).encode(),
        "HelixSR-3.4.1/setup/helixsr_bridge.py": b"print('{}')\n",
        f"HelixSR-3.4.1/HLX-FSR4/{backend.HLX_DLL}": dll,
        "HelixSR-3.4.1/helixsr-scaler/OptiScaler.dll": b"MZ optiscaler",
        "HelixSR-3.4.1/README.md": README_3.encode(),
    }
    if ngx:
        members["HelixSR-3.4.1/HelixSR/helixsr.dll"] = b"MZ helixsr"
    return path, make_zip(path, members)


# ------------------------------------------------------------------------------------------ releases
def test_latest_release_parses_github_json():
    payload = {"tag_name": "v3.4.1", "html_url": "https://x/rel", "published_at": "2026-11-17T23:04:52Z",
               "assets": [{"name": "HelixSR-3.4.1.zip", "browser_download_url": "https://x/z.zip", "size": 2315352}]}
    with mock.patch.object(acquire, "_get_json", return_value=payload):
        info = latest_release("api", "page")
    assert info == ReleaseInfo("3.4.1", "v3.4.1", "https://x/rel", "2026-11-17", "HelixSR-3.4.1.zip", "https://x/z.zip",
                               2315352)
    with mock.patch.object(acquire, "_get_json", side_effect=OSError("no route")):
        assert "no connection" in latest_release("api", "page").error
    with mock.patch.object(acquire, "_get_json", return_value={"tag_name": "latest"}):
        assert "unexpected tag" in latest_release("api", "page").error


def test_latest_release_takes_helixsrs_own_zip():
    """A release also has HelixSR Scaler's zip, whichever comes first."""
    assets = [{"name": "HelixSR-Scaler-1.0.3.zip", "browser_download_url": "https://x/scaler.zip", "size": 132504212},
              {"name": "HelixSR-Scaler-1.0.3-linux.tar.gz", "browser_download_url": "https://x/s.tgz", "size": 1},
              {"name": "HelixSR-3.4.1.zip", "browser_download_url": "https://x/z.zip", "size": 3803249}]
    with mock.patch.object(acquire, "_get_json", return_value={"tag_name": "v3.4.1", "assets": assets}):
        info = latest_release("api", "page")
    assert (info.asset_name, info.asset_url, info.asset_size) == ("HelixSR-3.4.1.zip", "https://x/z.zip", 3803249)


def test_update_status():
    latest = ReleaseInfo("3.4.1", "v3.4.1", "u", "2026-11-17")
    assert UpdateStatus("x", "3.3.0", latest).update_available and UpdateStatus("x", "3.3.0", latest).kind == "warn"
    assert not UpdateStatus("x", "3.4.1", latest).update_available and UpdateStatus("x", "3.4.1", latest).kind == "ok"
    assert UpdateStatus("x", "", latest).kind == "info"
    assert "unknown" in UpdateStatus("x", "3.0.0", ReleaseInfo(error="GitHub answered 403")).summary
    assert "→ 3.4.1" in UpdateStatus("x", "3.3.0", latest).summary


# ------------------------------------------------------------------------------------------ download
def test_download_verifies_checksum(tmp_path):
    src = tmp_path / "src.bin"
    src.write_bytes(b"x" * 1000)
    seen = []
    out = download(src.as_uri(), tmp_path / "out" / "dst.bin", sha(b"x" * 1000), progress=lambda *a: seen.append(a))
    assert out.read_bytes() == b"x" * 1000 and seen[-1][1] == 1000
    with pytest.raises(backend.HelixError, match="checksum"):
        download(src.as_uri(), tmp_path / "bad.bin", "0" * 64)
    assert not (tmp_path / "bad.bin").exists() and not (tmp_path / "bad.bin.part").exists()
    with pytest.raises(backend.HelixError):
        download((tmp_path / "missing").as_uri(), tmp_path / "x.bin")
    with pytest.raises(acquire.Aborted):
        download(src.as_uri(), tmp_path / "c.bin", cancelled=lambda: True)


def http_error(code):
    return urllib.error.HTTPError("https://h/f.bin", code, "error", {}, None)


def test_download_retries_a_busy_server(tmp_path, monkeypatch):
    monkeypatch.setattr(acquire, "RETRY_PAUSE", 0)
    src = tmp_path / "src.bin"
    src.write_bytes(b"y" * 10)
    real = acquire.urllib.request.urlopen
    answers = [http_error(502), http_error(503)]

    def urlopen(request, timeout):
        if answers:
            raise answers.pop(0)
        return real(src.as_uri(), timeout=timeout)
    with mock.patch.object(acquire.urllib.request, "urlopen", urlopen):
        out = download("https://h/f.bin", tmp_path / "ok.bin", sha(b"y" * 10))
    assert out.read_bytes() == b"y" * 10 and not answers


def test_download_gives_up_after_five_tries(tmp_path, monkeypatch):
    monkeypatch.setattr(acquire, "RETRY_PAUSE", 0)
    calls = []

    def busy(request, timeout):
        calls.append(request)
        raise http_error(502)
    with mock.patch.object(acquire.urllib.request, "urlopen", busy):
        with pytest.raises(backend.HelixError, match=r"^NVIDIA DLSS DLL: Server currently not available\. "
                                                     r"Try again later\.$"):
            download("https://h/f.bin", tmp_path / "f.bin", name="NVIDIA DLSS DLL")
    assert len(calls) == 5 and not (tmp_path / "f.bin.part").exists()

    calls.clear()

    def missing(request, timeout):
        calls.append(request)
        raise http_error(404)
    with mock.patch.object(acquire.urllib.request, "urlopen", missing):
        with pytest.raises(backend.HelixError, match="server answered 404"):
            download("https://h/f.bin", tmp_path / "f.bin")
    assert len(calls) == 1


def test_download_cancel_during_the_pause(tmp_path, monkeypatch):
    monkeypatch.setattr(acquire, "RETRY_PAUSE", 60)
    tries = []

    def busy(request, timeout):
        tries.append(request)
        raise http_error(504)
    with mock.patch.object(acquire.urllib.request, "urlopen", busy):
        with pytest.raises(acquire.Aborted):
            download("https://h/f.bin", tmp_path / "f.bin", cancelled=lambda: bool(tries))
    assert len(tries) == 1


# ------------------------------------------------------------------------------------- pins and tools
PINS = {"dlss": ("https://n/nvngx_dlss.dll", "a" * 64), "python": ("https://p/python-3.14.8-embed-amd64.zip", "c" * 64),
        "numpy": ("https://f/numpy-2.5.3-cp314-cp314-win_amd64.whl", "d" * 64),
        "dxc": ("https://m/dxc_2026_07_29.zip", "b" * 64)}


def test_parse_pins_and_extract(tmp_path):
    archive, _ = make_release_zip(tmp_path, PINS)
    release_dir = extract_zip(archive, tmp_path / "extracted")
    assert release_dir.name == "HelixSR-3.4.1" and (release_dir / "helixsr-setup.ps1").is_file()
    parsed = parse_pins(release_dir)
    assert {k: (p.url, p.sha256) for k, p in parsed.items()} == PINS
    assert parsed["numpy"].filename == "numpy-2.5.3-cp314-cp314-win_amd64.whl"
    assert parse_pins(tmp_path / "nowhere") == {}


def test_the_pins_skip_the_second_compiler(tmp_path):
    """The table also pins dxc2609 for HLX FSR 4, which comes built: dxc is the first one."""
    folder = tmp_path / "HelixSR-3.4.1"
    (folder / "setup").mkdir(parents=True)
    text = setup_ps1(PINS).replace("}\n", "    dxc2609 = @{ url = 'https://m/dxc_2026_09_29.zip'\n"
                                         "                sha = '" + "e" * 64 + "' }\n}\n")
    (folder / "helixsr-setup.ps1").write_text(text, encoding="utf-8")
    (folder / "setup" / "helixsr_setup.py").write_text(pins_py(PINS), encoding="utf-8")
    assert parse_pins(folder)["dxc"].url == "https://m/dxc_2026_07_29.zip"


def test_extract_zip_rejects_traversal(tmp_path):
    make_zip(tmp_path / "evil.zip", {"../evil.ps1": b"x"})
    with pytest.raises(backend.HelixError):
        extract_zip(tmp_path / "evil.zip", tmp_path / "out")


def test_unpack_prerequisites(tmp_path):
    """In helixsr-setup.ps1's layout: dxc\\dxc.exe, python\\python.exe with numpy beside it."""
    data = tmp_path / "HelixSR"
    make_dxc_zip(tmp_path / "dxc.zip")
    unpack_dxc(tmp_path / "dxc.zip", data)
    assert (data / "dxc" / "dxc.exe").read_bytes() == b"MZ-dxc" and (data / "dxc" / "dxcompiler.dll").is_file()
    assert not (data / "dxc" / "inc").exists() and acquire.dxc_present(data)
    make_python_zip(tmp_path / "py.zip")
    unpack_python(tmp_path / "py.zip", data)
    assert acquire.portable_python_present(data) and not acquire.numpy_present(data)
    make_numpy_wheel(tmp_path / "numpy.whl")
    unpack_numpy(tmp_path / "numpy.whl", data)
    assert acquire.numpy_present(data)
    make_zip(tmp_path / "bad.zip", {"lib/dxc.exe": b"MZ"})
    with pytest.raises(backend.HelixError, match="bin/x64"):
        unpack_dxc(tmp_path / "bad.zip", tmp_path / "other")
    make_zip(tmp_path / "evil.zip", {"..\\..\\evil.exe": b"MZ"})
    with pytest.raises(backend.HelixError, match="unsafe path"):
        unpack_python(tmp_path / "evil.zip", tmp_path / "other")


def test_needed_pins(tmp_path):
    pins = {k: Pin(k, f"https://x/{k}", "0" * 64, k) for k in ("dlss", "dxc", "python", "numpy")}
    data = tmp_path / "HelixSR"
    assert [p.key for p in needed_pins(pins, data, None)] == ["dlss", "dxc", "python", "numpy"]
    assert [p.key for p in needed_pins(pins, data, tmp_path / "nvngx_dlss.dll")] == ["dxc", "python", "numpy"]
    make_dxc_zip(tmp_path / "dxc.zip")
    unpack_dxc(tmp_path / "dxc.zip", data)
    make_python_zip(tmp_path / "py.zip")
    unpack_python(tmp_path / "py.zip", data)
    assert [p.key for p in needed_pins(pins, data, None)] == ["dlss", "python", "numpy"]    # numpy is the sign
    make_numpy_wheel(tmp_path / "numpy.whl")
    unpack_numpy(tmp_path / "numpy.whl", data)
    assert needed_pins(pins, data, tmp_path / "d.dll") == []
    assert needed_pins({}, data, None) == []


def test_find_dlss_dlls(tmp_path):
    lib = tmp_path / "steamapps"
    good = lib / "common" / "GameA" / "nvngx_dlss.dll"
    other = lib / "common" / "GameB" / "bin" / "nvngx_dlss.dll"
    for p, data in ((good, DLSS_BYTES), (other, b"older dlss")):
        p.parent.mkdir(parents=True)
        p.write_bytes(data)
    assert find_dlss_dlls([lib], DLSS_SHA) == [good]
    assert find_dlss_dlls([lib], "f" * 64) == []
    assert find_dlss_dlls([tmp_path / "missing"], DLSS_SHA) == []


# ------------------------------------------------------------------------------------- the whole run
def run_worker(qapp, request: SetupRequest):
    from PyQt6.QtCore import QEventLoop, QTimer
    worker = SetupWorker(request)
    log, outcome = [], []
    worker.log.connect(log.append)
    worker.stage.connect(log.append)
    worker.finished_with.connect(outcome.append)
    loop = QEventLoop()
    worker.finished_with.connect(loop.quit)
    QTimer.singleShot(20000, loop.quit)
    worker.start()
    loop.exec()
    worker.wait(5000)
    assert outcome, "worker did not finish"
    return outcome[0], log


def prepared(tmp_path, build="ok", dll: bytes = HLX, ngx: bool = True):
    """A release on a file:// "server" with the four pinned downloads next to it."""
    srv = tmp_path / "srv"
    srv.mkdir()
    dlss = srv / "nvngx_dlss.dll"
    dlss.write_bytes(DLSS_BYTES)
    files = {"dxc": ("dxc.zip", make_dxc_zip), "python": ("python-embed.zip", make_python_zip),
             "numpy": ("numpy-win_amd64.whl", make_numpy_wheel)}
    pins = {"dlss": (dlss.as_uri(), DLSS_SHA)}
    for key, (name, make) in files.items():
        pins[key] = ((srv / name).as_uri(), sha(make(srv / name)))
    archive, data = make_release_zip(srv, pins, build, dll, ngx)
    release = ReleaseInfo("3.4.1", "v3.4.1", "u", "2026-11-17", archive.name, archive.as_uri(), len(data))
    return release, dlss


def request_for(release, tmp_path, **kwargs) -> SetupRequest:
    """The builder runs on this Python: the fake embeddable one is no program."""
    return SetupRequest(release, tmp_path / "work", tmp_path / "data" / "HelixSR", python=Path(sys.executable),
                        **kwargs)


def test_setup_worker_end_to_end(qapp, tmp_path):
    """HLX FSR 4 comes built; the builder builds HLX DLSS's network into HelixSR/helixsr.dll, without frame generation
    and without the game installer of helixsr-setup.ps1. The import then has HLX FSR 4 and HelixSR Scaler ready."""
    release, _ = prepared(tmp_path)
    request = request_for(release, tmp_path)
    outcome, log = run_worker(qapp, request)
    assert outcome.ok and not outcome.warning, outcome.message
    assert outcome.message.startswith("HelixSR 3.4.1 is built in")
    rd = outcome.release_dir
    args = (rd / "args.txt").read_text().split()
    assert args[0] == str(rd / "HelixSR") and args[args.index("--dxc") + 1] == str(request.helix_data / "dxc" / "dxc.exe")
    assert {"--yes", "--no-fg", "--dlss"} <= set(args) and "--vulkan" not in args
    assert (rd / "dlss-used.bin").read_bytes() == DLSS_BYTES          # the downloaded DLL was handed to the builder
    assert not (tmp_path / "work" / "nvngx_dlss.dll").exists()        # and deleted afterward
    assert acquire.dxc_present(request.helix_data) and acquire.numpy_present(request.helix_data)
    assert [p.name for p in (tmp_path / "work").glob("*.zip")] == [release.asset_name]     # the tools' are gone
    assert not list((tmp_path / "work").glob("*.whl"))
    assert any("in parallel" in line for line in log) and "HelixSR: network=1 fg=0" in log
    assert "Building the network" in log
    payload = tmp_path / "payload"
    backend.import_payload(rd, payload)
    status = backend.payload_status(payload)
    assert status.hlx and status.scaler and backend.scaler_ready(payload)
    assert acquire.latest_work_release(tmp_path / "work") == rd


def test_setup_worker_uses_local_dlss_and_cached_tools(qapp, tmp_path):
    release, dlss = prepared(tmp_path)
    local_dll = tmp_path / "GameA" / "nvngx_dlss.dll"
    local_dll.parent.mkdir()
    local_dll.write_bytes(DLSS_BYTES)
    data = tmp_path / "data" / "HelixSR"
    make_dxc_zip(tmp_path / "d.zip")
    unpack_dxc(tmp_path / "d.zip", data)
    make_python_zip(tmp_path / "p.zip")
    unpack_python(tmp_path / "p.zip", data)
    make_numpy_wheel(tmp_path / "n.whl")
    unpack_numpy(tmp_path / "n.whl", data)
    with mock.patch.object(acquire, "download", wraps=acquire.download) as dl:
        outcome, log = run_worker(qapp, request_for(release, tmp_path, dlss_file=local_dll))
    assert outcome.ok and not outcome.warning, outcome.message
    assert dl.call_count == 1                                          # only the release zip
    assert f"--dlss {local_dll}" in (outcome.release_dir / "args.txt").read_text()
    assert local_dll.exists()                                          # the user's file is never deleted


@pytest.mark.parametrize("build, ngx, says", [("fail", True, "exited with code 4"),
                                              ("no-network", True, "does not carry the network"),
                                              ("ok", False, "has no HLX DLSS")])
def test_a_failed_build_keeps_hlx_fsr_4(qapp, tmp_path, build, ngx, says):
    """The build is for HelixSR Scaler: HLX FSR 4 is ready all the same, with the reason in the warning."""
    release, _ = prepared(tmp_path, build, ngx=ngx)
    outcome, log = run_worker(qapp, request_for(release, tmp_path))
    assert outcome.ok and outcome.message.startswith("HelixSR 3.4.1 is downloaded in")
    assert outcome.warning.startswith("HLX FSR 4 is ready. HLX DLSS's network for HelixSR Scaler was not built")
    assert says in outcome.warning
    assert not (tmp_path / "work" / "nvngx_dlss.dll").exists()
    payload = tmp_path / "payload"
    backend.import_payload(outcome.release_dir, payload)
    status = backend.payload_status(payload)
    assert status.hlx and status.ready and not status.scaler
    if build == "fail":
        assert any("boom" in line for line in log)


def test_setup_worker_checksum_failure_keeps_nothing(qapp, tmp_path):
    release, dlss = prepared(tmp_path)
    dlss.write_bytes(b"tampered")
    outcome, _ = run_worker(qapp, request_for(release, tmp_path))
    assert outcome.ok and "checksum" in outcome.warning
    assert not list((tmp_path / "work").glob("*.part")) and not (tmp_path / "work" / "nvngx_dlss.dll").exists()


def test_setup_worker_refuses_a_release_without_hlx(qapp, tmp_path):
    release, _ = prepared(tmp_path, dll=b"MZ not hlx")
    outcome, _ = run_worker(qapp, request_for(release, tmp_path))
    assert not outcome.ok and "has no HLX FSR 4" in outcome.message


def test_setup_worker_release_error(qapp, tmp_path):
    outcome, _ = run_worker(qapp, SetupRequest(ReleaseInfo(error="no connection (x)"), tmp_path / "work",
                                               tmp_path / "data"))
    assert not outcome.ok and "no connection" in outcome.message


def gh_release(version: str, prerelease: bool = False, zip_name: str | None = None) -> dict:
    name = f"HelixSR-{version}.zip" if zip_name is None else zip_name
    return {"tag_name": f"v{version}", "prerelease": prerelease, "draft": False, "published_at": "2026-11-17T08:00:00Z",
            "assets": [{"name": "HelixSR-Scaler-1.1.0.zip", "browser_download_url": "https://x/s.zip", "size": 1},
                       {"name": name, "browser_download_url": f"https://x/{name}", "size": 3,
                        "digest": "sha256:" + "AB" * 32}]}


RELEASES = [gh_release("3.4.1"), gh_release("3.4.0"), gh_release("3.3.0", prerelease=True), gh_release("2.0.0"),
            gh_release("1.9.3")]


def test_update_check_covers_only_helixsr():
    with mock.patch.object(acquire, "_get_json", return_value=RELEASES) as lookup:
        statuses = acquire.check_updates("3.4.0")
    assert list(statuses) == ["helixsr"] and statuses["helixsr"].update_available       # the portal updates this app
    assert lookup.call_args.args[0] == acquire.HELIXSR_API


def test_the_newest_release_of_the_supported_major():
    """The app sets up the latest HelixSR only (owner, 08-12-2026) and says when a later major is out that it does
    not."""
    with mock.patch.object(acquire, "_get_json", return_value=RELEASES):
        latest, unsupported = acquire.supported_release()
    assert (latest.version, latest.asset_name, unsupported) == ("3.4.1", "HelixSR-3.4.1.zip", "")
    assert latest.asset_sha256 == "ab" * 32
    assert UpdateStatus("HelixSR", "3.4.0", latest, unsupported).summary == "3.4.0 → 3.4.1 available (2026-11-17)"
    with mock.patch.object(acquire, "_get_json", return_value=[gh_release("4.0.0"), *RELEASES]):
        latest, unsupported = acquire.supported_release()
    assert (latest.version, unsupported) == ("3.4.1", "4.0.0")
    status = UpdateStatus("HelixSR", "3.4.1", latest, unsupported)
    assert not status.update_available and status.kind == "ok"
    assert status.summary.endswith("; HelixSR 4.0.0 is out, this app does not support it yet")
    with mock.patch.object(acquire, "_get_json", return_value=RELEASES[3:]):
        assert "no HelixSR 3.x release found" in acquire.supported_release()[0].error    # 2.x and 1.x are not set up
    no_zip = [gh_release("4.0.0"), gh_release("3.4.1", zip_name="x.zip")]
    with mock.patch.object(acquire, "_get_json", return_value=no_zip):
        latest, unsupported = acquire.supported_release()
    assert "no HelixSR 3.x release found" in latest.error and unsupported == "4.0.0"
    with mock.patch.object(acquire, "_get_json", side_effect=OSError("no route")):
        assert "no connection" in acquire.supported_release()[0].error
    with mock.patch.object(acquire, "_get_json", return_value={"message": "rate limit"}):
        assert "unexpected answer" in acquire.supported_release()[0].error


@pytest.mark.parametrize("version", ["4.0.0", "2.0.0", "1.8.1"])
def test_setup_worker_refuses_another_major(qapp, tmp_path, version):
    release = ReleaseInfo(version, f"v{version}", "u", "2026-10-19", f"HelixSR-{version}.zip", "file:///nowhere.zip", 1)
    with mock.patch.object(acquire, "download") as dl:
        outcome, _ = run_worker(qapp, SetupRequest(release, tmp_path / "work", tmp_path / "data"))
    assert not outcome.ok and not dl.called
    assert outcome.message == f"HelixSR {version} is not supported. This app sets up HelixSR 3.x."


def test_setup_worker_needs_free_space(qapp, tmp_path):
    release, _ = prepared(tmp_path)
    with mock.patch.object(acquire, "free_mb", return_value=100), mock.patch.object(acquire, "download") as dl:
        outcome, _ = run_worker(qapp, SetupRequest(release, tmp_path / "work", tmp_path / "data"))
    assert not outcome.ok and "Only 100 MB free" in outcome.message and not dl.called
    assert acquire.free_mb(tmp_path / "not" / "there" / "yet") > 0


def test_setup_worker_checks_the_release_zip(qapp, tmp_path):
    release, _ = prepared(tmp_path)
    release.asset_sha256 = "0" * 64
    outcome, _ = run_worker(qapp, request_for(release, tmp_path))
    assert not outcome.ok and "checksum" in outcome.message and not (tmp_path / "work" / release.asset_name).exists()
    release.asset_sha256 = backend.file_digest(local(release.asset_url))
    outcome, _ = run_worker(qapp, request_for(release, tmp_path))
    assert outcome.ok, outcome.message


def test_the_native_vulkan_kernels(qapp, tmp_path):
    """An option, off by default (owner, 20-11-2026): --vulkan to the builder."""
    release, _ = prepared(tmp_path)
    outcome, log = run_worker(qapp, request_for(release, tmp_path, vulkan=True))
    assert outcome.ok and "--vulkan" in (outcome.release_dir / "args.txt").read_text().split()
    assert "Building the network with its Vulkan kernels" in log


def test_the_builders_python(qapp, tmp_path):
    """As helixsr-setup.ps1 runs the builder: the embeddable Python, once numpy is beside it."""
    data = tmp_path / "data"
    worker = SetupWorker(SetupRequest(None, tmp_path / "work", data))
    with pytest.raises(acquire.HelixError, match="Python with numpy is missing"):
        worker._python()
    make_python_zip(tmp_path / "p.zip")
    unpack_python(tmp_path / "p.zip", data)
    with pytest.raises(acquire.HelixError, match="Python with numpy is missing"):
        worker._python()
    make_numpy_wheel(tmp_path / "n.whl")
    unpack_numpy(tmp_path / "n.whl", data)
    assert worker._python() == str(data / "python" / "python.exe")


def test_the_builder_runs_without_a_console(qapp, tmp_path):
    """Its output goes to the log, so no console window opens for it."""
    worker = SetupWorker(SetupRequest(None, tmp_path / "work", tmp_path / "data"))
    with mock.patch.object(acquire.subprocess, "Popen", side_effect=OSError("no")) as popen:
        with pytest.raises(acquire.HelixError, match="Could not start x"):
            worker._stream(["x"], tmp_path, {}, "x")
    assert popen.call_args.kwargs["creationflags"] == acquire.NO_WINDOW and acquire.NO_WINDOW
