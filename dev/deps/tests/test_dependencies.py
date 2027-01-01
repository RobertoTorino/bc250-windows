# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import io
import json
import os
import re
import sys
import tomllib
from pathlib import Path

import pytest

from nexus_deps import CATALOG, LOGO_PATH
from nexus_deps.dependencies import (
    PROBES, App, Dependency, DependencyCatalogError, DependencyCheckError, DependencySource, DependencyStatus,
    EnvironmentVersion, ToolStatus, Vulnerability, above_cap, check_dependencies, check_tools, environment_versions,
    CHECKOUT_VAR, expand, find_executable, installed_environments, installed_owners, is_program, known_vulnerabilities,
    latest_pypi_version, load_apps, load_catalog, load_tools, registry_value, satisfies, too_old, tool_need,
    venv_python,
)

SUITE = Path(__file__).resolve().parents[3]                     # the suite of the catalog: the repository
SAMPLE = Path(__file__).with_name("sample_catalog.toml")       # more in it than the suite's own catalog
PREFIX = "nexus_deps.dependencies"


def NO_CVES(_name, _version, _agent):
    return ()


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def _requirements(path: Path, owner: str) -> set[tuple[str, str, str]]:
    requirements = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)(.*)", text)
        assert match, f"unrecognized requirement in {path}: {text}"
        requirements.add((match.group(1), owner, match.group(2)))
    return requirements


def _venv(root: Path, packages: dict[str, str]) -> Path:
    site = root / "Lib" / "site-packages"
    for name, version in packages.items():
        info = site / f"{name.replace('-', '_')}-{version}.dist-info"
        info.mkdir(parents=True)
        (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n",
                                       encoding="utf-8")
    (root / "Scripts").mkdir(parents=True, exist_ok=True)
    return root


def _program(path: Path) -> Path:
    """A program file: on Windows any file is one, there is no executable bit."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"MZ")
    return path


def test_catalog_lists_python_and_external_dependencies():
    dependencies = load_catalog(CATALOG)
    tools = load_tools(CATALOG)

    assert {dependency.name for dependency in dependencies} == {"PyQt6", "aiortc", "cryptography", "paramiko",
                                                               "pygame-ce", "tzdata"}
    pyqt = next(dependency for dependency in dependencies if dependency.name == "PyQt6")
    assert {source.owner for source in pyqt.sources} >= {"portal", "core"}     # and every app in apps/
    assert "package" not in {source.owner for source in pyqt.sources}   # Nexus Dependencies runs in the checkout's venv
    assert {tool.name for tool in tools} >= {"Steam", "PowerShell"}
    assert all(item.description for item in [*dependencies, *tools])
    assert LOGO_PATH.name == "nexus-deps.webp"
    assert LOGO_PATH.is_file()


def test_app_has_the_standard_layout():
    """A Nexus app in dev/deps, its catalog per suite (owner, 07-11-2026: the suite's Dependency Checker moved here)."""
    app = SUITE / "dev" / "deps"
    assert (app / "nexus_deps" / "__main__.py").is_file() and (app / ".checkout-only").is_file()
    assert CATALOG == app / "nexus_deps" / "catalogs" / "bc250-windows.toml"
    assert not (SUITE / "apps" / "package").exists()


def test_catalog_matches_all_runtime_requirement_manifests():
    catalog = load_catalog(CATALOG)
    declared = {
        (dependency.name, source.owner, source.specifier)
        for dependency in catalog
        for source in dependency.sources
    }
    actual = _requirements(SUITE / "portal" / "requirements.txt", "portal")
    core = tomllib.loads((SUITE / "core" / "pyproject.toml").read_text(encoding="utf-8"))   # core: at the root
    for requirement in core["project"]["dependencies"]:
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)(.*)", requirement)
        assert match
        actual.add((match.group(1), "core", match.group(2)))
    apps = SUITE / "apps"
    for app in sorted(apps.iterdir()) if apps.is_dir() else ():
        requirement_file = app / "requirements.txt"
        if requirement_file.is_file():
            actual.update(_requirements(requirement_file, app.name))
    assert declared == actual


def test_catalog_apps_match_the_portal_manifest():
    """Names and launchers come from portal/apps.toml (name, detect), so an installed app is found. An app in apps/
    that the portal does not list yet (owner, 03-12-2026: the game managers, until Board Test is there) is in the
    catalog all the same, with the launcher its installer writes."""
    manifest = tomllib.loads((SUITE / "portal" / "apps.toml").read_text(encoding="utf-8")).get("apps", {})
    apps = load_apps(CATALOG)
    for key, entry in manifest.items():
        assert apps[key].name == entry["name"], key
        assert apps[key].launchers == tuple(entry["detect"]), key
    folder = SUITE / "apps"
    unlisted = {app.name for app in folder.iterdir() if app.is_dir()} - set(manifest) if folder.is_dir() else set()
    assert all(apps[key].launchers for key in unlisted)
    assert set(apps) == set(manifest) | unlisted | {"portal", "core", "tour"}
    assert apps["core"].launchers == ()
    assert "bc250-windows-suite" in apps["portal"].launchers[0]


def test_every_tool_names_its_need_and_root():
    tools = {tool.name: tool for tool in load_tools(SAMPLE)}
    assert {name for name, tool in tools.items() if tool.root} == {"pnputil"}
    vcruntime = tools["Visual C++ Redistributable"]
    assert tool_need(vcruntime, {"xenia"}) == "required"
    assert tool_need(vcruntime, {"shadps4"}) == "optional"
    assert tool_need(vcruntime, {"portal"}) == ""
    # Either build of Xenia will do: one entry with both.
    assert tools["Xenia"].executables == ("xenia_canary.exe", "xenia.exe")


def test_the_sample_has_a_tool_of_every_probe():
    tools = {tool.name: tool for tool in load_tools(SAMPLE)}
    assert {tool.probe for tool in tools.values()} == set(PROBES) == {"", "path", "app-paths", "steam"}
    assert tools["Visual C++ Redistributable"].probe == "path"
    assert tools["Visual C++ Redistributable"].executables == ()
    assert [source.owner for source in tools["Xenia"].sources] == ["xenia"]
    assert tools["Xenia"].sources[0].anchor == "what-you-need"


def test_catalog_tools_are_used_by_the_apps_that_list_them():
    """Each tool is named in the code of each owner: an app's folder, or core's or the portal's at the root, or for
    the Portal Tour its tools/*tour* files. By its program or by its name: an app may reach a tool through core, or
    through Windows (steam:// starts Steam)."""
    apps = load_apps(CATALOG)
    for tool in load_tools(CATALOG):
        for source in tool.sources:
            words = (*tool.executables, tool.name, tool.name.lower())
            if apps[source.owner].in_checkout:
                files = list((SUITE / "tools").glob("*tour*"))
                assert files, f"{tool.name} names {source.owner}, which has no tools/*tour* files"
            else:
                folder = SUITE / source.owner if source.owner in ("core", "portal") else SUITE / "apps" / source.owner
                assert folder.is_dir(), f"{tool.name} names {source.owner}, which has no folder"
                files = list(folder.rglob("*"))
            texts = (p.read_text(encoding="utf-8", errors="replace") for p in files
                     if p.is_file() and p.suffix in ("", ".py", ".sh", ".ps1") and "tests" not in p.parts)
            assert any(re.search(rf"\b{re.escape(word)}\b", text) for text in texts for word in words), \
                f"{tool.name} is not used by {source.owner}"


def test_every_manager_that_checks_for_the_runtime_is_in_the_catalog():
    """A manager whose emulator needs the Visual C++ runtime names its files (RUNTIME_DLLS). Win KytyPS5 Manager was in
    neither place (27-12-2026)."""
    needs = {path.parents[1].name for path in (SUITE / "apps").glob("*/*_manager/emulator.py")
             if "RUNTIME_DLLS" in path.read_text(encoding="utf-8")}
    runtime = next(tool for tool in load_tools(CATALOG) if tool.name == "Visual C++ runtime")
    assert needs == {source.owner for source in runtime.sources if source.need == "required"}


def test_unknown_owner_and_need_are_catalog_errors(tmp_path):
    catalog = tmp_path / "dependencies.toml"
    catalog.write_text('[app.a]\nname = "A"\n\n[[tool]]\nname = "t"\ndescription = "d"\nexecutables = ["t"]\n\n'
                       '[[tool.source]]\nowner = "b"\nusage = "u"\n', encoding="utf-8")
    with pytest.raises(DependencyCatalogError, match="no \\[app.b\\]"):
        load_tools(catalog)
    catalog.write_text(catalog.read_text().replace('owner = "b"', 'owner = "a"\nneed = "maybe"'))
    with pytest.raises(DependencyCatalogError, match="need must be"):
        load_tools(catalog)
    catalog.write_text(catalog.read_text().replace('need = "maybe"', 'need = "optional"')
                       .replace('executables = ["t"]', 'executables = ["t"]\nprobe = "flashrom-internal"'))
    with pytest.raises(DependencyCatalogError, match="unknown probe 'flashrom-internal'"):
        load_tools(catalog)                          # a probe this suite does not have
    catalog.write_text(catalog.read_text().replace('probe = "flashrom-internal"', 'winget = "Vendor.Tool Other"'))
    with pytest.raises(DependencyCatalogError, match="winget must be one package ID"):
        load_tools(catalog)
    catalog.write_text(catalog.read_text().replace('winget = "Vendor.Tool Other"', 'every = true'))
    with pytest.raises(DependencyCatalogError, match="every needs locations and no executables"):
        load_tools(catalog)                          # every asks for all the locations, so a program on PATH won't do
    catalog.write_text(catalog.read_text().replace('every = true', 'every = "yes"'))
    with pytest.raises(DependencyCatalogError, match="every must be true or false"):
        load_tools(catalog)
    catalog.write_text(catalog.read_text().replace('name = "A"', 'name = "A"\nmanual = 3'))
    with pytest.raises(DependencyCatalogError, match="manual must be a page of the wiki"):
        load_apps(catalog)


def test_installed_apps_are_the_ones_whose_launcher_exists():
    """A Windows app is a program that carries its Python packages inside: its environment is its program's folder."""
    apps = load_apps(SAMPLE)                            # launchers in %LOCALAPPDATA%: a temp folder here
    assert installed_environments(apps) == {}
    xenia = _program(expand(apps["xenia"].launchers[0]))
    assert xenia.name == "Win-Xenia-Manager.exe" and xenia.is_relative_to(Path(os.environ["LOCALAPPDATA"]))
    assert installed_environments(apps) == {"xenia": (xenia.parent,)}
    portal = _program(expand(apps["portal"].launchers[0]))
    assert installed_environments(apps) == {"xenia": (xenia.parent,), "portal": (portal.parent,)}
    assert installed_owners(apps, installed_environments(apps)) == {"xenia", "portal", "core"}


def test_any_launcher_of_an_app_will_do(tmp_path):
    second = _program(tmp_path / "Second" / "app.exe")
    apps = {"two": App("two", "Two", (str(tmp_path / "First" / "app.exe"), str(second))),
            "none": App("none", "None", (str(tmp_path / "None" / "app.exe"),)),
            "core": App("core", "Shared core")}
    assert installed_environments(apps) == {"two": (second.parent,)}
    (tmp_path / "Folder.exe").mkdir()                    # a folder is no launcher
    assert installed_environments({"folder": App("folder", "Folder", (str(tmp_path / "Folder.exe"),))}) == {}


def test_core_is_installed_with_any_app():
    """core has no launcher: the tools it runs are needed while any app is installed, and not without one."""
    apps = {"core": App("core", "Shared core"), "xenia": App("xenia", "Xenia", (r"C:\Suite\Xenia.exe",))}
    assert installed_owners(apps, {}) == frozenset()
    assert installed_owners(apps, {"xenia": ()}) == {"xenia", "core"}
    assert installed_owners({"xenia": apps["xenia"]}, {"xenia": ()}) == {"xenia"}


def test_an_owner_in_the_checkout_counts_while_its_file_is_there(tmp_path):
    """The Portal Tour: recording it needs tools, and it is there while the checkout has tools/record-tour.sh. It has
    no program and no packages, and core does not count with it."""
    apps = {"core": App("core", "Shared core"),
            "tour": App("tour", "Portal Tour recording", (f"{CHECKOUT_VAR}/tools/record-tour.sh",)),
            "gone": App("gone", "Gone", (f"{CHECKOUT_VAR}/tools/no-such-tool.sh",))}
    assert apps["tour"].in_checkout and not App("x", "X", (r"C:\Suite\X.exe",)).in_checkout
    assert expand(f"{CHECKOUT_VAR}/tools/record-tour.sh", tmp_path) == tmp_path / "tools" / "record-tour.sh"
    assert expand(f"{CHECKOUT_VAR}/tools/record-tour.sh") == SUITE / "tools" / "record-tour.sh"
    assert installed_environments(apps) == {}
    assert installed_owners(apps, installed_environments(apps)) == {"tour"}


def test_the_catalogs_tour_needs_ffmpeg_and_the_speech_engine():
    tools = {tool.name: tool for tool in load_tools(CATALOG)}
    assert load_apps(CATALOG)["tour"].launchers == (f"{CHECKOUT_VAR}/tools/record-tour.sh",)
    assert {name for name, tool in tools.items() if tool_need(tool, {"tour"})} == {"FFmpeg", "Speech engine"}
    assert all(tool_need(tools[name], {"tour"}) == "required" for name in ("FFmpeg", "Speech engine"))
    assert tool_need(tools["FFmpeg"], {"core"}) == "optional"


def test_the_speech_engine_is_found_only_with_every_part(tmp_path):
    """Its Python, its three packages and the model's two files, as Nexus TTS checks them (engine_setup.installed());
    %LOCALAPPDATA% is a temp folder here."""
    engine = next(tool for tool in load_tools(CATALOG) if tool.name == "Speech engine")
    root = Path(os.environ["LOCALAPPDATA"]) / "bc250-windows-suite" / "nexus-text-to-speech"
    parts = [root / "venv" / "Scripts" / "python.exe", root / "venv" / "Lib" / "site-packages" / "kokoro_onnx",
             root / "venv" / "Lib" / "site-packages" / "soundfile.py",
             root / "venv" / "Lib" / "site-packages" / "msvc_runtime.dist-info", root / "models" / "kokoro-v1.0.fp16.onnx",
             root / "models" / "voices-v1.0.bin"]
    for part in parts:
        assert check_tools([engine])[0].path == ""
        part.parent.mkdir(parents=True, exist_ok=True)
        part.mkdir() if part.suffix in ("", ".dist-info") else part.write_bytes(b"")
    assert check_tools([engine])[0].path == str(parts[0])


def test_the_speech_engine_entry_matches_nexus_tts():
    """The locations are the ones dev/text's engine_setup.installed() checks: a change there changes the catalog."""
    sys.path.insert(0, str(SUITE / "dev" / "text"))
    try:
        from textspeech import APP_ID
        from textspeech.engine import FILES
        from textspeech.engine_setup import PACKAGES, models, python
    finally:
        sys.path.remove(str(SUITE / "dev" / "text"))
    engine = next(tool for tool in load_tools(CATALOG) if tool.name == "Speech engine")
    root = Path("%LOCALAPPDATA%/bc250-windows-suite") / APP_ID
    expected = {python(root).as_posix(), *(models(root).joinpath(name).as_posix() for name in FILES),
                *(f"{(root / 'venv' / 'Lib' / 'site-packages').as_posix()}/{name}*" for name in PACKAGES)}
    assert engine.every and set(engine.locations) == expected


def test_venv_python_is_in_scripts():
    assert venv_python(r"C:\Suite\venv") == Path(r"C:\Suite\venv\Scripts\python.exe")
    assert venv_python(Path("venv")) == Path("venv") / "Scripts" / "python.exe"


# As tools/build_release.py's notices() writes the file: Python, a font and FFmpeg first, with no version of a package
NOTICES = """Win-Xenia-Manager carries the third-party software below. Each part keeps its own license; their texts
follow.
The app's own license is in LICENSE.

==============================================================================
Python 3.15.0
==============================================================================

PSF LICENSE AGREEMENT

==============================================================================
Font: Inter
==============================================================================

SIL Open Font License

==============================================================================
FFmpeg (LGPL-2.1-or-later)
==============================================================================

GNU LESSER GENERAL PUBLIC LICENSE

==============================================================================
pygame-ce 2.5.6 (LGPL v2.1)
==============================================================================

GNU LESSER GENERAL PUBLIC LICENSE

==============================================================================
PyQt6 6.11.0 (GPL v3)
==============================================================================

GNU GENERAL PUBLIC LICENSE
==============================================================================
PyQt6_sip 13.10.2 (BSD-2-Clause)
==============================================================================

Copyright (c) 2025 Phil Thompson
"""


def test_an_installed_program_has_the_versions_its_notices_name(tmp_path):
    """A Windows app carries its packages; the notices beside its program name each package with its version."""
    folder = tmp_path / "win-xenia" / "app"
    folder.mkdir(parents=True)
    assert not is_program(folder) and environment_versions(folder) == {}
    (folder / "THIRD-PARTY-NOTICES.txt").write_text(NOTICES, encoding="utf-8")
    assert is_program(folder)
    assert environment_versions(folder) == {"pygame-ce": "2.5.6", "pyqt6": "6.11.0", "pyqt6-sip": "13.10.2"}
    (folder / "THIRD-PARTY-NOTICES.txt").write_bytes(NOTICES.replace("\n", "\r\n").encode("utf-8"))
    assert environment_versions(folder)["pyqt6"] == "6.11.0"


def test_the_release_builds_notices_head_is_the_one_read(tmp_path):
    """tools/build_release.py writes the head this reader takes: name, version, license in parentheses."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("bc250_build_release", SUITE / "tools" / "build_release.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    stage, program = tmp_path / "stage", tmp_path / "program"
    (stage / "bc250_core" / "fonts").mkdir(parents=True)
    program.mkdir()
    (stage / "requirements.txt").write_text("PyQt6\n", encoding="utf-8")
    (program.parent / "THIRD-PARTY-NOTICES.txt").write_text(build.notices(stage, "Win-Test", program, "app"),
                                                            encoding="utf-8")
    from importlib import metadata
    assert environment_versions(program.parent)["pyqt6"] == metadata.version("PyQt6")


def test_environment_versions_read_site_packages(tmp_path):
    venv = _venv(tmp_path / "venv", {"PyQt6": "6.11.0", "cryptography": "46.0.0"})
    assert environment_versions(venv) == {"pyqt6": "6.11.0", "cryptography": "46.0.0"}
    assert environment_versions(tmp_path / "nothing") == {}


def test_packages_are_checked_in_each_app_environment(tmp_path):
    """A package of an app with its own venv is found there, not reported missing from the shared one."""
    dependencies = {dependency.name: dependency for dependency in load_catalog(SAMPLE)}
    shared = _venv(tmp_path / "shared", {"PyQt6": "6.11.0", "tzdata": "2025.2"})
    own = _venv(tmp_path / "own", {"PyQt6": "6.11.0", "cryptography": "46.0.0"})
    environments = {"portal": (shared,), "xenia": (shared,), "shadps4": (own,)}

    results = {result.dependency.name: result for result in check_dependencies(
        list(dependencies.values()), "test-agent", environments, get_latest=lambda name, _agent: {
            "PyQt6": "6.12.0", "pygame-ce": "2.5.8", "cryptography": "46.0.0", "tzdata": "2025.2"}[name],
        get_vulnerabilities=NO_CVES)}

    pyqt = results["PyQt6"]
    assert [(Path(env.environment), env.owners, env.version) for env in pyqt.environments] == [
        (shared, ("portal", "xenia"), "6.11.0"), (own, ("shadps4",), "6.11.0")]
    assert pyqt.update_available and not pyqt.missing
    assert results["tzdata"].needed and not results["tzdata"].update_available
    assert results["cryptography"].environments[0].version == "46.0.0" and not results["cryptography"].missing
    assert [env.owners for env in results["pygame-ce"].missing] == [("portal", "xenia"), ("shadps4",)]


def test_packages_of_apps_that_are_not_installed_are_not_needed():
    dependency = next(dependency for dependency in load_catalog(SAMPLE) if dependency.name == "cryptography")
    result = check_dependencies([dependency], "agent", {"xenia": (Path(r"C:\x"),)},
                                get_versions=lambda _venv: {}, get_latest=lambda *_args: "46.0.0",
                                get_vulnerabilities=NO_CVES)[0]
    assert not result.needed and not result.missing and not result.update_available


def test_package_version_that_misses_the_requirement_is_reported(tmp_path):
    dependency = next(dependency for dependency in load_catalog(SAMPLE) if dependency.name == "PyQt6")
    old = _venv(tmp_path / "old", {"PyQt6": "6.9.1"})
    result = check_dependencies([dependency], "agent", {"shadps4": (old,), "xenia": (old,)},
                                get_latest=lambda *_args: "6.11.0", get_vulnerabilities=NO_CVES)[0]
    # shadps4 accepts >=6.5, xenia wants >=6.11.
    assert result.unmet == (EnvironmentVersion(str(old), ("xenia", "shadps4"), "6.9.1", ("xenia",), (),
                                               ("xenia",)),)                  # older than wanted: outdated
    assert result.needs_update == result.unmet


def test_package_checks_preserve_independent_results(tmp_path):
    dependencies = load_catalog(SAMPLE)
    venv = _venv(tmp_path / "venv", {"PyQt6": "1.0.0"})

    def latest(name, _user_agent):
        if name == "PyQt6":
            return "9.9.9"
        raise DependencyCheckError("offline")

    results = check_dependencies(dependencies, "test-agent", {"portal": (venv,)}, get_latest=latest,
                                 get_vulnerabilities=NO_CVES)

    assert len(results) == 4
    assert results[0].update_available
    assert isinstance(results[0], DependencyStatus)
    assert all(result.error == "offline" for result in results[1:])


@pytest.mark.parametrize(("version", "specifier", "expected"), [
    ("6.11.0", ">=6.11,<7", True), ("6.10.2", ">=6.11,<7", False), ("7.0", ">=6.11,<7", False),
    ("6.5", ">=6.5,<7", True), ("1.8.0", "~=1.8", True), ("2.0", "~=1.8", False), ("0.2.3", "==0.2.3", True),
    ("0.2.4", "!=0.2.4", False), ("6.11.0", ">=6.*", True), ("", ">=1", True),
])
def test_satisfies(version, specifier, expected):
    assert satisfies(version, specifier) is expected


def test_tool_check_reports_path(monkeypatch):
    tool = next(tool for tool in load_tools(SAMPLE) if tool.name == "PowerShell")
    found = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    monkeypatch.setattr(f"{PREFIX}.shutil.which", lambda name, path=None: found if name == "powershell.exe" else None)

    results = check_tools([tool])

    assert results == [ToolStatus(tool, found)]


def test_a_program_is_found_on_path(tmp_path, monkeypatch):
    """find_executable is Windows' own search of PATH; nothing else is searched."""
    program = _program(tmp_path / "Programs" / "xenia.exe")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert find_executable("xenia.exe") == ""
    monkeypatch.setenv("PATH", str(program.parent))
    assert find_executable("xenia.exe") == str(program)


def test_a_program_is_found_where_its_download_is_unpacked(tmp_path, monkeypatch):
    """Xenia's download is unpacked into the manager's folder, on no PATH: found at the catalog's location. Any file
    is a program there: Windows has no executable bit."""
    xenia = next(tool for tool in load_tools(SAMPLE) if tool.name == "Xenia")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert check_tools([xenia])[0] == ToolStatus(xenia)
    program = _program(Path(os.environ["LOCALAPPDATA"]) / "bc250-windows-suite" / "win-xenia" / "xenia" /
                       "xenia_canary.exe")
    assert check_tools([xenia])[0].path == str(program)


def test_a_library_is_found_by_its_file(tmp_path, monkeypatch):
    """The "path" probe: a file that is not a program, found at its location with %SystemRoot% filled in."""
    vcruntime = next(tool for tool in load_tools(SAMPLE) if tool.name == "Visual C++ Redistributable")
    monkeypatch.setenv("SystemRoot", str(tmp_path / "Windows"))
    assert check_tools([vcruntime])[0].path == ""
    library = _program(tmp_path / "Windows" / "System32" / "vcruntime140.dll")
    assert check_tools([vcruntime])[0].path == str(library)


def test_the_suites_catalog_lists_windows_programs():
    """The suite's own catalog names what the portal and core run on Windows."""
    tools = {tool.name: tool for tool in load_tools(CATALOG)}
    assert set(tools) == {"Steam", "Brave Browser", "PowerShell", "Explorer", "Touch keyboard", "Snipping Tool",
                          "Visual C++ runtime", "tar", "FFmpeg", "bcdedit", "mountvol", "stress-ng", "Prime95",
                          "Speech engine", "memtest_vulkan", "vkpeak", "vkcube", "PresentMon", "Ookla speedtest",
                          "ViGEmBus", "vulkaninfo", "bc250kmd_cli"}
    assert tool_need(tools["stress-ng"], {"cores"}) == tool_need(tools["Prime95"], {"cores"}) == "optional"
    assert tool_need(tools["Visual C++ runtime"], {"shadps4"}) == "required"
    assert tool_need(tools["bcdedit"], {"bootloader"}) == tool_need(tools["mountvol"], {"bootloader"}) == "required"
    assert tool_need(tools["tar"], {"xenia"}) == "required" and tool_need(tools["FFmpeg"], {"xenia"}) == ""
    assert tools["Steam"].probe == "steam" and tools["Brave Browser"].probe == "app-paths"
    assert tool_need(tools["PowerShell"], {"portal"}) == "required"
    assert not any(tool.root for tool in tools.values())
    raw = tomllib.loads(CATALOG.read_text(encoding="utf-8"))["tool"]
    assert not any({"brew", "rpm"} & set(tool) for tool in raw)          # Fix installs no tool on Windows


def test_a_program_is_found_by_its_app_paths_entry(tmp_path, monkeypatch):
    """Brave Browser is on no PATH: Windows finds it by the App Paths entry of brave.exe, and so does the check."""
    brave = tmp_path / "Brave" / "brave.exe"
    brave.parent.mkdir()
    brave.write_text("", encoding="utf-8")
    asked = []

    def registry(key, name, machine=True):
        asked.append((key, name))
        return f'"{brave}"' if key.endswith("brave.exe") else ""

    monkeypatch.setattr(f"{PREFIX}.registry_value", registry)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    tool = next(tool for tool in load_tools(CATALOG) if tool.name == "Brave Browser")
    assert check_tools([tool])[0].path == str(brave)
    assert asked == [(r"Software\Microsoft\Windows\CurrentVersion\App Paths\brave.exe", "")]
    brave.unlink()                                   # an entry that names a file that is gone: not found
    assert check_tools([tool])[0].path == ""


def test_steam_is_found_in_the_folder_its_key_names(tmp_path, monkeypatch):
    """Steam's folder comes from its own registry key, the user's only, as core finds it; else from the location."""
    folder = tmp_path / "Steam"
    folder.mkdir()
    _program(folder / "steam.exe")
    monkeypatch.setattr(f"{PREFIX}.registry_value",
                        lambda key, name, machine=True: str(folder) if (name, machine) == ("SteamPath", False) else "")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    monkeypatch.setenv("ProgramFiles(x86)", str(tmp_path / "Program Files (x86)"))     # not this machine's Steam
    tool = next(tool for tool in load_tools(CATALOG) if tool.name == "Steam")
    assert Path(check_tools([tool])[0].path) == folder / "steam.exe"       # Windows may give a path in another case
    monkeypatch.setattr(f"{PREFIX}.registry_value", lambda key, name, machine=True: "")
    assert check_tools([tool])[0].path == ""
    installed = _program(tmp_path / "Program Files (x86)" / "Steam" / "steam.exe")   # the location, without a key
    assert check_tools([tool])[0].path == str(installed)


class _Registry:
    """winreg with the keys of *values* ({(root, key): {name: value}}), for registry_value: the real registry is
    never read in a test."""
    HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE = "HKCU", "HKLM"

    def __init__(self, values):
        self.values = values
        self.opened = []

    def OpenKey(self, root, key):
        self.opened.append((root, key))
        if (root, key) not in self.values:
            raise FileNotFoundError(key)
        values = self.values[root, key]

        class Key:
            def __enter__(self):
                return values

            def __exit__(self, *args):
                return False

        return Key()

    @staticmethod
    def QueryValueEx(opened, name):
        if name not in opened:
            raise FileNotFoundError(name)
        return opened[name], 1


def test_the_registry_is_read_for_the_user_first_then_the_machine(monkeypatch):
    key = r"Software\Microsoft\Windows\CurrentVersion\App Paths\brave.exe"
    registry = _Registry({("HKCU", key): {"": r"C:\User\brave.exe"}, ("HKLM", key): {"": r"C:\Machine\brave.exe"}})
    monkeypatch.setitem(sys.modules, "winreg", registry)
    assert registry_value(key, "") == r"C:\User\brave.exe"
    registry.values.pop(("HKCU", key))
    assert registry_value(key, "") == r"C:\Machine\brave.exe"
    assert registry_value(key, "", machine=False) == ""                 # Steam's key: the user's only
    assert registry_value(key, "Path") == ""                            # no such value
    assert registry.opened[-2:] == [("HKCU", key), ("HKLM", key)]


def test_either_build_will_do(tmp_path, monkeypatch):
    folder = tmp_path / "Programs"
    _program(folder / "xenia.exe")
    monkeypatch.setenv("PATH", str(folder))
    tool = next(tool for tool in load_tools(SAMPLE) if tool.name == "Xenia")
    assert check_tools([tool])[0].path == str(folder / "xenia.exe")


def test_latest_pypi_version_uses_project_json(monkeypatch):
    requests = []

    def open_url(request, timeout):
        requests.append((request, timeout))
        return Response(json.dumps({"info": {"version": "6.12.0"}}).encode())

    monkeypatch.setattr(f"{PREFIX}.urllib.request.urlopen", open_url)
    assert latest_pypi_version("PyQt6-Charts", "bc250-test") == "6.12.0"
    request, timeout = requests[0]
    assert request.full_url == "https://pypi.org/pypi/PyQt6-Charts/json"
    assert request.get_header("User-agent") == "bc250-test"
    assert timeout == 15


def test_bad_pypi_response_is_an_explicit_check_error(monkeypatch):
    monkeypatch.setattr(
        f"{PREFIX}.urllib.request.urlopen",
        lambda *_args, **_kwargs: Response(b'{"info": {}}'),
    )
    with pytest.raises(DependencyCheckError, match="latest version"):
        latest_pypi_version("PyQt6", "test-agent")


def _osv(vulns, token=""):
    data = {"vulns": vulns}
    if token:
        data["next_page_token"] = token
    return Response(json.dumps(data).encode())


def test_known_vulnerabilities_merge_aliases_and_link_the_cve(monkeypatch):
    """OSV.dev has a GHSA and a PYSEC entry for one CVE: shown once, under the CVE ID, linked to Snyk."""
    pages = [
        _osv([{"id": "GHSA-j8r2-6x86-q33q", "aliases": ["CVE-2023-32681", "PYSEC-2023-74"],
               "summary": "Unintended leak of Proxy-Authorization header",
               "affected": [{"ranges": [{"type": "ECOSYSTEM", "events": [{"introduced": "2.3.0"},
                                                                          {"fixed": "2.31.0"}]}]}]}], token="next"),
        _osv([{"id": "PYSEC-2023-74", "aliases": ["CVE-2023-32681", "GHSA-j8r2-6x86-q33q"],
               "affected": [{"ranges": [{"type": "GIT", "events": [{"fixed": "74ea7cf"}]}]}]},
              {"id": "GHSA-aaaa-bbbb-cccc", "aliases": ["PYSEC-2024-1"], "summary": "No CVE yet"}]),
    ]
    bodies = []

    def open_url(request, timeout):
        bodies.append(json.loads(request.data))
        assert request.full_url == "https://api.osv.dev/v1/query" and timeout == 15
        return pages.pop(0)

    monkeypatch.setattr(f"{PREFIX}.urllib.request.urlopen", open_url)
    found = known_vulnerabilities("requests", "2.25.0", "agent")
    assert found == (
        Vulnerability("CVE-2023-32681", "Unintended leak of Proxy-Authorization header", "2.31.0",
                      "https://security.snyk.io/vuln/?search=CVE-2023-32681"),
        Vulnerability("GHSA-aaaa-bbbb-cccc", "No CVE yet", "", "https://osv.dev/vulnerability/GHSA-aaaa-bbbb-cccc"),
    )
    assert bodies[0] == {"package": {"name": "requests", "ecosystem": "PyPI"}, "version": "2.25.0"}
    assert bodies[1]["page_token"] == "next"


def test_no_known_vulnerabilities(monkeypatch):
    monkeypatch.setattr(f"{PREFIX}.urllib.request.urlopen", lambda *_args, **_kwargs: Response(b"{}"))
    assert known_vulnerabilities("PyQt6", "6.11.0", "agent") == ()


def test_vulnerabilities_are_checked_once_per_installed_version(tmp_path):
    dependency = next(dependency for dependency in load_catalog(SAMPLE) if dependency.name == "PyQt6")
    shared = _venv(tmp_path / "shared", {"PyQt6": "6.10.0"})
    own = _venv(tmp_path / "own", {"PyQt6": "6.10.0"})
    asked = []
    cve = Vulnerability("CVE-2099-1", "x", "6.11.0", "u")

    def vulns(name, version, _agent):
        asked.append((name, version))
        return (cve,)

    result = check_dependencies([dependency], "agent", {"portal": (shared,), "shadps4": (own,)},
                                get_latest=lambda *_args: "6.11.0", get_vulnerabilities=vulns)[0]
    assert result.vulnerabilities == (("6.10.0", cve),)
    assert result.cve_checked
    assert asked == [("PyQt6", "6.10.0")]


def test_a_failed_vulnerability_check_is_not_reported_as_clean(tmp_path):
    dependency = next(dependency for dependency in load_catalog(SAMPLE) if dependency.name == "PyQt6")
    venv = _venv(tmp_path / "venv", {"PyQt6": "6.11.0"})

    def offline(*_args):
        raise DependencyCheckError("offline")

    result = check_dependencies([dependency], "agent", {"portal": (venv,)}, get_latest=lambda *_args: "6.11.0",
                                get_vulnerabilities=offline)[0]
    assert result.cve_error == "offline" and not result.cve_checked and not result.vulnerabilities


@pytest.mark.parametrize(("version", "specifier", "expected"), [
    ("41.0.0", ">=42,<51", True), ("51.0.0", ">=42,<51", False), ("46.0.0", ">=42,<51", False),
    ("1.2", "~=1.3", True), ("1.3", ">1.3", True), ("1.4", "==1.5", True), ("1.6", "==1.5", False),
    ("", ">=1", False),
])
def test_too_old_only_when_a_newer_version_would_do(version, specifier, expected):
    assert too_old(version, specifier) is expected


def test_environment_needs_update():
    fixed = Vulnerability("CVE-1", fixed="3.4.1")
    assert EnvironmentVersion("v", ("a",), "3.4.0", (), (fixed,)).needs_update
    assert not EnvironmentVersion("v", ("a",), "3.4.1", (), (fixed,)).needs_update    # the fix is installed
    assert not EnvironmentVersion("v", ("a",), "3.4.0", (), (Vulnerability("CVE-2"),)).needs_update
    assert EnvironmentVersion("v", ("a",), "1.0", ("a",), (), ("a",)).needs_update
    assert not EnvironmentVersion("v", ("a",), "", ("a",), (), ("a",)).needs_update   # missing, not outdated


@pytest.mark.parametrize(("version", "specifier", "expected"), [
    ("51.0.1", ">=42,<51", True), ("51", ">=42,<51", True), ("50.0.2", ">=42,<51", False),
    ("41.0.0", ">=42,<51", False), ("6.12.0", "<=6.12", False), ("6.12.1", "<=6.12", True), ("99", ">=1", False),
    ("", "<51", False),
])
def test_above_cap_only_when_the_upper_bound_leaves_it_out(version, specifier, expected):
    assert above_cap(version, specifier) is expected


def test_capped_names_the_apps_whose_cap_leaves_the_latest_out():
    crypto = Dependency("cryptography", (DependencySource("xenia", ">=44,<51"), DependencySource("shadps4", ">=42,<52"),
                                         DependencySource("portal", ">=42")))
    assert DependencyStatus(crypto, (), "51.0.1").capped == ("xenia",)
    assert DependencyStatus(crypto, (), "52.0").capped == ("xenia", "shadps4")
    assert DependencyStatus(crypto, (), "50.0.2").capped == DependencyStatus(crypto, (), "").capped == ()
