# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/new_app.py writes a new app of the suite as the architecture chapter describes it, and lists it wherever the
suite lists its apps, on a small repository laid out as this one is."""

from __future__ import annotations

import tomllib
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ICONS = ROOT / "icons" / "system"

spec = importlib.util.spec_from_file_location("new_app", ROOT / "tools" / "new_app.py")
na = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = na
spec.loader.exec_module(na)

MANIFEST = '''# the pins

[apps.alpha]
name = "Alpha"
summary = "s"
tag = "alpha-v0.1.0"
sha256 = ""
required = true
changes_board = false
category = "sustainable"
install = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1"]
uninstall = ["powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]
detect = ["%LOCALAPPDATA%/bc250-windows-suite/win-alpha/app/win-alpha.exe"]
'''

INDEX = '''# The apps

**Sustainable**: the board itself.

| App | What it does |
|---|---|
| ![](../assets/apps/alpha.webp){ .app-icon } [Alpha](alpha.md) | s |

**System**: handy tools around the board.

| App | What it does |
|---|---|
| ![](../assets/apps/beta.webp){ .app-icon } [Beta](beta.md) | t |

Apps that **change the board** ask first.
'''

CATEGORIES_MD = '''# App categories

| App | Category |
|---|---|
| ![](../assets/apps/alpha.webp){ .app-icon } [Alpha](alpha.md) | Sustainable |
| ![](../assets/apps/beta.webp){ .app-icon } [Beta](beta.md) | System |
| ![](../assets/apps/mtool.webp){ .app-icon } [Media Tool](../other-tools/media-tool.md) | Development |
'''

README = '''# BC250 Windows Suite

**Sustainable**: the board itself.

- <img src="portal/images/apps/alpha.webp" width="20" height="20" alt=""/> **[Alpha](apps/alpha)**: s

**System**: handy tools around the board.

- <img src="portal/images/apps/beta.webp" width="20" height="20" alt=""/> **[Beta](apps/beta)**: t

How to install and use them: the wiki.
'''

MKDOCS = '''site_name: BC250 Windows Suite
site_url: https://example.invalid/nexus/bc250-windows-suite/
nav:
  - Home: index.md
  - Apps:
      - apps/index.md
      - Alpha: apps/alpha.md
  - Development:
      - development/index.md
'''

HOME = '''# The suite

<div class="home-grid" markdown>
<div class="home-card" markdown>
#### Diagnostics

[Alpha](apps/alpha.md) checks the board.
</div>
<div class="home-card" markdown>
#### Living room

[Beta](apps/beta.md) helps.
</div>
</div>

[All the apps](apps/index.md){ .md-button }
'''

BUG_REPORT = '''name: Bug report
body:
  - type: dropdown
    id: app
    attributes:
      label: App
      options:
        - portal
        - alpha
    validations:
      required: true
  - type: dropdown
    id: system
    attributes:
      options:
        - Windows
    validations:
      required: true
'''

REQUIREMENTS_DEV = '''# The development venv.
-r core/requirements-dev.txt
-r portal/requirements-dev.txt
-r apps/alpha/requirements-dev.txt
-r apps/zeta/requirements-dev.txt       # a comment stays
-r dev/deps/requirements-dev.txt
'''

CATALOG = '''# Runtime dependencies. [[tool]] a tool; [[dependency]] a Python package.

[app.portal]
name = "Portal"
launchers = ["%LOCALAPPDATA%/bc250-windows-suite/portal/app/Windows-Suite.exe"]

[app.alpha]
name = "Alpha"
launchers = ["%LOCALAPPDATA%/bc250-windows-suite/win-alpha/app/win-alpha.exe"]

[[tool]]
name = "pkexec"
description = "Runs a command as root."
executables = ["pkexec"]

[[dependency]]
name = "PyQt6"
description = "Qt 6."

[[dependency.source]]
owner = "portal"
specifier = ">=6.11,<7"

[[dependency.source]]
owner = "alpha"
specifier = ">=6.11,<7"

[[dependency]]
name = "pillow"
description = "Pictures."

[[dependency]]
name = "pygame-ce"
description = "Reads a controller."

[[dependency.source]]
owner = "portal"
specifier = ">=2.5,<4"

[[dependency.source]]
owner = "alpha"
specifier = ">=10"
'''

CI = '''jobs:
  pytest:
    strategy:
      matrix:
        dir: [portal,
              apps/alpha]   # every folder with tests/
  shell:
    steps:
      - name: shellcheck (warnings)
        run: |
          shellcheck -S warning apps/alpha/install.sh
          shellcheck -S warning tools/check-release.sh

      # The repository's rules: ci-nexus.yml.
      - name: Every former repo has its LICENSE, .gitignore, VERSION and CHANGELOG
        run: ls
  installers:
    steps:
      - name: alpha installer
        run: bash tools/installer-tests/alpha.sh
      - name: releases, end to end
        run: bash tools/installer-tests/release.sh
'''


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def checkout(tmp_path) -> Path:
    """A repository laid out as this one is: the suite at the root with core and the files the generator lists an
    app in, and one category's icons (tools/sync_icons.py, the real one, writes the copies)."""
    root = tmp_path / "bc250-windows"
    suite = root
    write(suite / "TAG_PREFIX", "win-\n")
    write(root / "core" / "bc250_core" / "__init__.py", "")
    write(root / "core" / "pyproject.toml", '[project]\ndependencies = ["PyQt6>=6.11,<8"]\n')   # not the real one
    write(suite / "portal" / "apps.toml", MANIFEST)
    write(suite / "portal" / "bc250_portal" / "__init__.py", 'APP_NAME = "BC250 Windows Suite"\nAPP_ID = "bc250-windows-suite"\n')
    write(suite / "portal" / "LICENSE", "GPL-3.0-or-later\n")
    write(suite / "portal" / "requirements.txt", "PyQt6>=6.11,<8\npygame-ce>=2.5,<4\n")                      # not the real one
    write(suite / "mkdocs.yml", MKDOCS)
    write(suite / "docs" / "apps" / "index.md", INDEX)
    write(suite / "docs" / "apps" / "categories.md", CATEGORIES_MD)
    write(suite / "README.md", README)
    write(suite / "docs" / "index.md", HOME)
    write(suite / "requirements-dev.txt", REQUIREMENTS_DEV)
    write(root / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml", BUG_REPORT)
    write(suite / "icons" / "categories.toml", "# the apps' icons\n")
    (suite / "icons" / "system").mkdir(parents=True)
    for size, kind in ((1024, "webp"), (512, "webp"), (256, "webp"), (128, "png")):   # real pictures: sync_icons reads them
        shutil.copy(ICONS / f"system-{size}.{kind}", suite / "icons" / "system" / f"system-{size}.{kind}")
    (suite / "tools" / "installer-tests").mkdir(parents=True)
    write(root / "dev" / "deps" / "nexus_deps" / "catalogs" / f"{suite.name}.toml", CATALOG)
    write(root / ".github" / "workflows" / "ci.yml", CI)
    return root


def test_defaults():
    assert na.default_package("Win Fan Control") == "fan_control"
    assert na.default_package("Turing Screen 3.5") == "turing_screen_3_5"
    assert na.default_package("3D Thing") == "app_3d_thing"
    suite = na.read_suite(ROOT)
    assert (suite.name, suite.app_id, suite.prefix, suite.core) == ("BC250 Windows Suite", "bc250-windows-suite",
                                                                   "win", "bc250_core")
    assert suite.wiki == "https://robertotorino.github.io/bc250-windows/"
    assert "PyQt6" + suite.pyqt in (ROOT / "core" / "pyproject.toml").read_text()      # core's, never a copy
    assert suite.categories == ("sustainable", "graphics", "system", "management", "gaming")      # no Development tab
    assert suite.tag_prefix == "win-"


def test_writes_the_app_and_lists_it_everywhere(checkout, capsys):
    assert na.main(["fan2", "Win Fan Two", "--summary", "A second fan.", "--no-check", "--root",
                    str(checkout)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("Win Fan Two (apps/fan2, package fan_two, id win-fan2, system):")
    suite = checkout
    app = suite / "apps" / "fan2"
    for name in ("fan_two/__init__.py", "fan_two/__main__.py", "fan_two/main_window.py", "tests/conftest.py",
                 "tests/test_main_window.py", "install.ps1", "run.ps1", "requirements.txt", "requirements-dev.txt", "VERSION",
                 "CHANGELOG", "LICENSE", ".gitignore", "README.md", "images/win-fan2.webp",
                 "images/win-fan2-128.png"):
        assert (app / name).is_file(), name
    assert (app / "VERSION").read_text() == "0.1.0\n" and (app / "LICENSE").read_text() == "GPL-3.0-or-later\n"
    # The requirements ask core's PyQt6 and the portal's pygame-ce, never the template's word for them: without pygame-ce a
    # controller does not work the app (Logwatch Manager, 29-12-2026). Every file opens with its license.
    assert (app / "requirements.txt").read_text().splitlines()[1:] == ["PyQt6>=6.11,<8", "pygame-ce>=2.5,<4"]
    assert (app / ".gitignore").read_text().startswith("# SPDX-License-Identifier: GPL-3.0-or-later\n")
    assert (app / "CHANGELOG").read_text().startswith("Changelog: ") and "\n\nAdded. Win Fan Two" in (app / "CHANGELOG").read_text()
    init = (app / "fan_two" / "__init__.py").read_text()
    assert 'APP_NAME = "Win Fan Two"' in init and 'APP_ID = "win-fan2"' in init and '__version__ = "0.1.0"' in init
    assert 'tag_prefix="win-fan2-v"' in init and "from bc250_core import AppInfo" in init
    for name in ("fan_two/__init__.py", "fan_two/__main__.py", "fan_two/main_window.py", "tests/conftest.py",
                 "tests/test_main_window.py"):
        compile((app / name).read_text(), name, "exec")                   # valid Python
    window = (app / "fan_two" / "main_window.py").read_text()
    assert "class MainWindow(PagedWindow):" in window and "A second fan." in window
    assert 'SUITE_MANUAL_URL}apps/fan2/"' in window and "window.open()" in (app / "fan_two" / "__main__.py").read_text()
    assert 'EXE_NAME = "Win-Fan-Two"' in init and 'SUITE = "bc250-windows-suite"' in init and "settings_org=SUITE" in init
    # The installer: the standard options, the refusal of an administrator, the suite's own folders only.
    installer = (app / "install.ps1").read_text()
    for option in ("'--no-desktop-shortcut'", "'--uninstall'", "'--purge'", "'--help'"):
        assert option in installer
    assert "only goes with --uninstall" in installer and "not as administrator" in installer
    assert "$AppId = 'win-fan2'" in installer and "$Exe = 'Win-Fan-Two.exe'" in installer
    assert "$Suite = 'bc250-windows-suite'" in installer and "BC250_ELEVATED" in installer
    assert "HKCU" not in installer and "HKLM" not in installer and "Registry" not in installer
    assert "-m fan_two" in (app / "run.ps1").read_text() and "'..\\..'" in (app / "run.ps1").read_text()
    test = suite / "tools" / "installer-tests" / "fan2.ps1"
    assert "apps\\fan2\\install.ps1" in test.read_text() and "win-fan2-v0.0.0" in test.read_text()
    assert not (app / "install.sh").exists() and not (suite / "tools" / "installer-tests" / "fan2.sh").exists()
    # The icons: copies of the category's, written by sync_icons.py; the tile too.
    assert (app / "images" / "win-fan2.webp").read_bytes() == (ICONS / "system-512.webp").read_bytes()
    assert (app / "images" / "win-fan2-128.png").read_bytes() == (ICONS / "system-128.png").read_bytes()
    assert (suite / "portal" / "images" / "apps" / "fan2.webp").read_bytes() == (ICONS / "system-256.webp").read_bytes()
    categories = (suite / "icons" / "categories.toml").read_text()
    assert '[fan2]\ncategory = "system"\nicons = ["apps/fan2/images/win-fan2"]\ntile = "portal/images/apps/fan2.webp"' in categories
    # The portal's manifest, at its end, and the root's copy with it.
    manifest = (suite / "portal" / "apps.toml").read_text()
    entry = manifest.index("[apps.fan2]")
    assert manifest.index("[apps.alpha]") < entry
    assert 'tag = "win-fan2-v0.1.0"\nsha256 = ""' in manifest and 'detect = ["%LOCALAPPDATA%\\\\bc250-windows-suite\\\\win-fan2\\\\app\\\\Win-Fan-Two.exe"]' in manifest
    assert tomllib.loads(manifest)["apps"]["fan2"]["launch"] == [
        ["Open", "%LOCALAPPDATA%\\bc250-windows-suite\\win-fan2\\app\\Win-Fan-Two.exe"]]
    assert tomllib.loads(manifest)["apps"]["fan2"]["uninstall"] == [
        "powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 --uninstall"]
    assert "\n\n[apps.fan2]" in manifest and manifest.endswith("]]\n")
    assert (checkout / "portal" / "apps.toml").read_text() == manifest
    # The wiki: the chapter with its icon, the nav before Development, the rows in the category's table.
    chapter = (suite / "docs" / "apps" / "fan2.md").read_text()
    assert "![Win Fan Two](../assets/fan2/win-fan2.webp){ .app-logo }\n\n# Win Fan Two" in chapter
    nav = (suite / "mkdocs.yml").read_text()
    assert "      - Alpha: apps/alpha.md\n      - Win Fan Two: apps/fan2.md\n  - Development:" in nav
    index = (suite / "docs" / "apps" / "index.md").read_text()
    assert ("[Beta](beta.md) | t |\n| ![](../assets/apps/fan2.webp){ .app-icon } [Win Fan Two](fan2.md) | "
            "A second fan. |\n\nApps that") in index
    table = (suite / "docs" / "apps" / "categories.md").read_text()
    assert ("[Beta](beta.md) | System |\n| ![](../assets/apps/fan2.webp){ .app-icon } [Win Fan Two](fan2.md) "
            "| System |\n| ![](../assets/apps/mtool.webp)") in table
    readme = (suite / "README.md").read_text()
    assert ("**[Beta](apps/beta)**: t\n- <img src=\"portal/images/apps/fan2.webp\" width=\"20\" height=\"20\" alt=\"\"/> "
            "**[Win Fan Two](apps/fan2)**: A second fan.\n\nHow to install") in readme
    # The home page (a line at the end of the last card), the bug report's dropdown, the development venv.
    assert "[Beta](apps/beta.md) helps.\n\n[Win Fan Two](apps/fan2.md): A second fan.\n</div>\n</div>" in \
        (suite / "docs" / "index.md").read_text()
    assert (checkout / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml").read_text() == BUG_REPORT.replace(
        "        - alpha\n", "        - alpha\n        - fan2\n")
    assert (suite / "requirements-dev.txt").read_text() == REQUIREMENTS_DEV.replace(
        "-r apps/zeta", "-r apps/fan2/requirements-dev.txt\n-r apps/zeta")
    # The installer says when there is nothing to remove.
    assert 'Info "$AppName is not installed. There is nothing to remove."' in installer
    # PowerShell reads the three scripts.
    if na.PARSER:
        scripts = [app / "install.ps1", app / "run.ps1", test]
        assert subprocess.run(na.parse_command(scripts), capture_output=True, text=True).returncode == 0
        broken = app / "broken.ps1"
        broken.write_text("if ($x {\n")
        result = subprocess.run(na.parse_command([broken]), capture_output=True, text=True)
        assert result.returncode == 1 and "broken.ps1" in result.stdout
        broken.unlink()
    # Nexus Dependencies' catalog of the suite: the app before the tools, PyQt6 with the app as a source.
    catalog = (checkout / "dev" / "deps" / "nexus_deps" / "catalogs" / f"{suite.name}.toml").read_text()
    assert ('launchers = ["%LOCALAPPDATA%/bc250-windows-suite/win-alpha/app/win-alpha.exe"]\n\n'
            '[app.fan2]\nname = "Win Fan Two"\n'
            'launchers = ["%LOCALAPPDATA%\\\\bc250-windows-suite\\\\win-fan2\\\\app\\\\Win-Fan-Two.exe"]\n\n[[tool]]') in catalog
    assert ('owner = "alpha"\nspecifier = ">=6.11,<7"\n\n[[dependency.source]]\nowner = "fan2"\n'
            'specifier = ">=6.11,<8"\n\n[[dependency]]\nname = "pillow"') in catalog          # core's, read
    assert tomllib.loads(catalog)["app"]["fan2"]["name"] == "Win Fan Two"
    [reader] = [one for one in tomllib.loads(catalog)["dependency"] if one["name"] == "pygame-ce"]
    assert reader["source"][-1] == {"owner": "fan2", "specifier": ">=2.5,<4"}
    assert tomllib.loads(manifest)["apps"]["fan2"]["category"] == "system"
    # CI needs no edit (stage 2, 04-11-2026): its matrix, installer tests and shellcheck come from the folders.
    assert (checkout / ".github" / "workflows" / "ci.yml").read_text() == CI


def test_the_new_apps_own_tests_pass_with_core(checkout):
    """The template compiled but its window did not open, after core's card lost its icon: run the app's tests."""
    pytest.importorskip("PyQt6.QtWidgets", reason="the window's PyQt6 is not installed here")   # as in CI's tools job
    assert na.main(["fan2", "Win Fan Two", "--summary", "A second fan.", "--no-check", "--root",
                    str(checkout)]) == 0
    shutil.rmtree(checkout / "core")
    shutil.copytree(ROOT / "core", checkout / "core", ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    app = checkout / "apps" / "fan2"
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], cwd=app, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (app / ".gitignore").read_text().startswith("# SPDX-License-Identifier: GPL-3.0-or-later\n")


def test_names_are_the_owners(checkout):
    assert na.main(["cam", "USB Cam Thing", "--id", "win-usb-cam", "--package", "usb_cam", "--category",
                    "system", "--no-check", "--root", str(checkout)]) == 0
    init = (checkout / "apps" / "cam" / "usb_cam" / "__init__.py").read_text()
    assert 'APP_ID = "win-usb-cam"' in init
    assert (checkout / "apps" / "cam" / "run.ps1").read_text().count("-m usb_cam") == 1
    assert "$Exe = 'USB-Cam-Thing.exe'" in (checkout / "apps" / "cam" / "install.ps1").read_text()


@pytest.mark.parametrize("argv, message", [
    (["Bad Name", "X"], "not a name"),
    (["x", "X", "--category", "games"], "not a category"),
    (["x", "X", "--package", "Not-Valid"], "not a package name"),
    (["x", "X", "--id", "Bad_Id"], "not an app id"),
    (["alpha", "Alpha again"], "exists already"),
])
def test_refusals(checkout, argv, message):
    (checkout / "apps" / "alpha").mkdir(parents=True, exist_ok=True)
    with pytest.raises(SystemExit, match=message):
        na.main([*argv, "--no-check", "--root", str(checkout)])
    assert not (checkout / "apps" / "x").exists()


def test_a_folder_without_a_portal_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="no portal/apps.toml"):
        na.main(["x", "X", "--no-check", "--root", str(tmp_path)])


def test_the_help_names_the_steps():
    result = subprocess.run([sys.executable, str(ROOT / "tools" / "new_app.py"), "--help"], capture_output=True,
                            text=True)
    assert result.returncode == 0 and "--category" in result.stdout and "architecture chapter" in result.stdout


def test_a_nav_by_category_gets_the_app_under_its_category_by_name():
    """The BC250 wiki lists the apps by category, by name in each: a new app's line goes where its name belongs."""
    nav = ("nav:\n  - Apps:\n      - apps/index.md\n      - Gaming:\n          - Alpha: apps/alpha.md\n"
           "      - System:\n          - Beta: apps/beta.md\n          - \"SSD: Check\": apps/ssd.md\n"
           "  - Development:\n      - development/index.md\n")
    added = na.insert_nav(nav, "System", "Fan Two", "fan2", "mkdocs.yml")
    assert ("          - Beta: apps/beta.md\n          - Fan Two: apps/fan2.md\n          - \"SSD: Check\": apps/ssd.md\n"
            in added)
    assert na.insert_nav(nav, "System", "Zeta", "zeta", "mkdocs.yml").count(
        "apps/ssd.md\n          - Zeta: apps/zeta.md\n  - Development:") == 1
    assert "      - Gaming:\n          - Aaa: apps/aaa.md\n          - Alpha:" in na.insert_nav(
        nav, "Gaming", "Aaa", "aaa", "mkdocs.yml")
    # A category without a header in the nav: as before, the last of the Apps.
    assert "apps/ssd.md\n      - Mesh: apps/mesh.md\n  - Development:" in na.insert_nav(
        nav, "Graphics", "Mesh", "mesh", "mkdocs.yml")


def test_a_quote_mark_in_the_summary_is_escaped_between_quotes():
    """A summary with a quote mark (3.5") left apps.toml unreadable; in the wiki's text it stays as written."""
    app = na.NewApp("screen2", "Win Screen Two", "win-screen2", "screen2", "system",
                    'A 3.5" screen, and a back\\slash.')
    suite = na.read_suite(ROOT)
    entry = tomllib.loads(na.fill(na.MANIFEST_ENTRY, app, suite))
    assert entry["apps"]["screen2"]["summary"] == 'A 3.5" screen, and a back\\slash.'
    compile(na.fill(na.WINDOW_PY, app, suite), "main_window.py", "exec")
    compile(na.fill(na.INIT_PY, app, suite), "__init__.py", "exec")
    assert 'A 3.5" screen' in na.fill(na.CHAPTER_MD, app, suite)


def test_a_categorys_first_app_takes_the_place_of_coming_soon():
    """A category without apps says "Coming soon." under its heading, in the nav and on a page of its own: the first
    app takes the line's place, with the table's head where the page has a table."""
    index = "**System**: handy tools.\n\nComing soon.\n\n**Gaming**: apps for playing.\n\nComing soon.\n"
    assert na.first_of_category(index, "**System**", na.INDEX_HEAD + "| row |\n") == (
        "**System**: handy tools.\n\n| App | What it does |\n|---|---|\n| row |\n\n"
        "**Gaming**: apps for playing.\n\nComing soon.\n")
    assert na.first_of_category("**System**: tools.\n\n| App | What it does |\n", "**System**", "x") is None
    assert na.first_of_category("no such heading\n\nComing soon.\n", "**System**", "x") is None
    nav = ('nav:\n  - Apps:\n      - System:\n          - "Coming soon.": apps/system.md\n      - Gaming:\n'
           '          - "Coming soon.": apps/gaming.md\n  - Development:\n')
    assert na.insert_nav(nav, "System", "Win Fan", "fan", "mkdocs.yml") == nav.replace(
        '          - "Coming soon.": apps/system.md\n', "          - Win Fan: apps/fan.md\n")


def test_the_suites_first_app(checkout):
    """The suite's own pages while it has no app: the first one gets the tables with it, and its category's
    placeholder page goes."""
    suite = checkout
    index = suite / "docs" / "apps" / "index.md"
    index.write_text("# The apps\n\n**System**: handy tools.\n\nComing soon.\n\nThe tools.\n")
    categories = suite / "docs" / "apps" / "categories.md"
    categories.write_text("# App categories\n\n## Legend\n\n| Icon | Category | What it stands for |\n|---|---|---|\n"
                          "| x | **System** | Handy tools around the board. |\n")
    readme = suite / "README.md"
    readme.write_text("# Suite\n\n**System**: handy tools.\n\nComing soon.\n\nHow to install it.\n")
    config = suite / "mkdocs.yml"
    config.write_text('nav:\n  - Apps:\n      - apps/index.md\n      - System:\n'
                      '          - "Coming soon.": apps/system.md\n  - Development:\n      - development/index.md\n')
    placeholder = suite / "docs" / "apps" / "system.md"
    placeholder.write_text("# System\n\nComing soon.\n")
    assert na.main(["fan2", "Win Fan Two", "--summary", "A second fan.", "--no-check", "--root", str(checkout)]) == 0
    assert ("**System**: handy tools.\n\n| App | What it does |\n|---|---|\n"
            "| ![](../assets/apps/fan2.webp){ .app-icon } [Win Fan Two](fan2.md) | A second fan. |\n\nThe tools.") \
        in index.read_text()
    assert categories.read_text().endswith(
        "| x | **System** | Handy tools around the board. |\n\n## Apps by category\n\n"
        "Every app with its icon and its category.\n\n| App | Category |\n|---|---|\n"
        "| ![](../assets/apps/fan2.webp){ .app-icon } [Win Fan Two](fan2.md) | System |\n")
    assert "**System**: handy tools.\n\n- <img src=" in readme.read_text() and "Coming soon." not in readme.read_text()
    assert "      - System:\n          - Win Fan Two: apps/fan2.md\n  - Development:" in config.read_text()
    assert not placeholder.exists()


def test_the_first_apps_requirements_go_after_the_tools():
    text = "# The venv\n-r core/requirements-dev.txt\n-r tools/requirements-dev.txt\n-r dev/dash/requirements-dev.txt\n"
    assert na.insert_requirement(text, "fan", "requirements-dev.txt") == text.replace(
        "-r dev/dash", "-r apps/fan/requirements-dev.txt\n-r dev/dash")
    with pytest.raises(SystemExit, match="to put the app after"):
        na.insert_requirement("mkdocs\n", "fan", "requirements-dev.txt")
