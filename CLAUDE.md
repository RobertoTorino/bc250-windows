<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# bc250-windows rules

These rules are bc250-windows's own. The shared rules of `C:\Projects\CLAUDE.md` apply too. Each rule keeps the
number it had there, so code and docs that cite a rule by its number find the same rule. The numbers between are the
shared rules.

2. Before a release, check each of these and say in the handover what is done and what is left:
    - the wiki: the app's chapter and every other chapter that names what changed
    - the website: the app's line in Nexus Website's `copy.md`, and the article written into `bc250-windows-suite`
    - the CHANGELOGs: an entry with its kind for each part that changed, the website's included
    - `CHANGES.md` in the workspace root: what the other suites need to copy
    - `portal/apps.toml`: the app's entry, and its `board_change` matching the wiki box
    - the READMEs, the home page and the apps lists
    - the Privacy page and the disclaimer: every app that goes over the network, and every name that belongs to someone else
    - the Deps catalog, `DESIGN.md` and `ALL-TESTS.md`
    - the default designs, one for the apps and one for the portal: every color, font and size a change adds
    - the tests of what changed, the installer test and the text check
4. Releases are the owner's. Never bump a `VERSION` (or its copies, or `portal/VERSION`), tag, build or publish release assets, pin a release in `portal/apps.toml` or write release entries in the CHANGELOGs. Claude may change the release tools and their tests.
5. Releases are tagged with `tools/tag-release.sh <prefix><app>-v<x.y.z>`, which tags only a pushed commit that passed CI. Nexus Dependencies says when an upstream an app pins moved past the pin.
6. Never record a new or updated Portal Tour. NRT checks that.
7. Only run the tests of what changed. Don't run a full CI test: NRT runs one.
8. If work has to be done on multiple Suites, finish one first so it can get released, then start with the next one. You don't have to wait for the release to finish.
9. Always make sure relevant changes are added to the documentation; the wiki's and the websites for the Website app.
10. When code changes, search the whole wiki for the changed files and the names they define, and correct every mention, not only the app's own chapter. `tools/check_wiki.py` lists the sections that name a changed file, and `tools/tests/test_wiki_names.py` fails on a name the wiki gives that is gone.
18. NRT works out versions from the CHANGELOG kinds since the last tag. `dev/` apps are never released.
19. `VERSION` is the single source of an app's version. Copies in code (`__version__`, shell `VERSION=`, pyproject, Cargo) must match: `tools/check_versions.py`.
21. An app's README has a short introduction, then "How to install and use it: [<app name> in the wiki](https://robertotorino.github.io/bc250-windows/apps/<key>/).", then its License section. Badges, install blocks and license notices stay.
22. Keep the wiki current: new information, ways of working or logic go into its chapter in the same change as the code, written for the person using it. The handover names the chapters changed. Nexus's tooling is documented on the Nexus page (`nexus/docs/`); the Bazzite suites document their own copies in their own wikis.
24. No long text in a window. A hint under a control is a `hint_label` of one or two short lines. A longer explanation goes behind core's `InfoButton`, which opens the text on a click, with a link to the wiki.
25. An app that changes how the board runs is marked `changes_board` and the portal asks first. Frame it as standard caution: the apps are software-only and reversible. Every such app has a `board_change` in `portal/apps.toml`: a few plain sentences, written from the code, on what it touches, what stays after a reboot or power off, what it never touches and how it is undone. The tile tooltip shows it under "Changes the board". The app's wiki chapter opens with the same text, word for word, in a `!!! warning "Changes the board"` box after the title. Rewrite both together; `tools/check_manifest.py` compares them. The portal's question before such an app keeps "Read the app's manual first and know how to undo the change." and "Read their manuals first."
26. The current releases are the baseline, tested on the hardware (two boards). Moving code must not change behavior. A finding in existing code is "a code path to check", not a known failure. Prove "unchanged" with diffs, pixel comparisons and installer tests.
27. Don't limit an app to the owner's setup. Read what the hardware reports, offer every option it supports, and say where an option doesn't apply. Recorded data from the owner's board makes good fixtures, but tests also cover other setups. Don't assume features or paths of another device. Hardware is never found by a name written in code.
28. Every app is built the same way. `apps/<name>/` holds its Python package directly (`<package>/__main__.py`, no wrapper folder), plus `images/`, `tests/`, its installer and the four files. The installer is `install.ps1`. `<package>` is the app's name without the suite's prefix. A renamed app's old key goes in `RENAMED` in the portal's `manifest.py`. `tools/tests/test_layout.py` checks the layout.
29. Shared code comes from core (bundled per app). The installer puts the program in the suite's folder under `%LOCALAPPDATA%`, and writes a Start-menu entry and an optional Desktop shortcut. Every app and every `portal/apps.toml` entry has an installer test, run by CI (`tools/tests/test_installer_tests.py` checks it). It is `tools/installer-tests/<name>.ps1`.
30. An app's icons are copies of its category's icon: `icons/categories.toml` assigns them and `tools/sync_icons.py` writes them.
31. An app window starts with the title and a second line below it. The header has no icon and starts at the left edge, and a round symbol is 28 px. The owner converts it per category, Sustainable and the portal first. Actions are core's `ActionPill`, never small buttons. What is applied already cannot be applied again (Apply is off). A new app copies an existing one's structure; any deviation is the owner's decision.
32. A new app's name carries the device prefix "Win <Name>". The tags start with `win-`, and the development apps are named "Nexus <Name> for Windows".
33. bc250-windows uses Windows Portable's design: near-black with one amber, theme `portable`, and Windows Portable's logo. Never carry another system's design to it. `dev/` apps use Nexus's names and design (teal, theme `NEXUS`, icon from `tools/make_icons.py`).
35. A checkout with `core.fileMode=false` records new files as 100644. Run `tools/fix-modes.sh` before committing so every `.sh` is executable; CI fails otherwise.
36. One venv per OS at the repo root, `.venv-linux/` and `.venv-windows/`; `./test.sh` picks it. The system `python3` has no PyQt6. Create one with `python3 -m venv .venv-linux && .venv-linux/bin/python -m pip install -r requirements-dev.txt` (Windows, Git Bash: `py -m venv .venv-windows && .venv-windows/Scripts/python.exe -m pip install -r requirements-dev.txt`).
37. Tests keep settings in a temp folder (conftest fixtures turn them into .ini files) and never write to the Windows registry.
39. `./test.sh` runs core, tools and `dev/` everywhere, and only the suites whose `SYSTEM` matches (`NEXUS_SYSTEM=bazzite` or `windows` picks by hand).
43. Pictures are WebP wherever WebP is accepted. A PNG stays only where WebP isn't accepted: a favicon, the `-128.png` menu and Desktop icons, the source drawings in `icons/` and `nexus/images/`, and pictures a ported tool brought with it.
49. A dialog asks one question: the question first, then what will happen one fact per line, and last when you'll be asked for your password. The exception is the question before closing while a job runs: "A download ... is still running. Close anyway?"
52. No user name on screen or in a log: show paths through core's `platform.private()` and log with `applog.setup(..., private=True)`.
53. An app never deletes anything of the user's on its own. It shows core's `keep.py` page first: a row each with its size, marked Delete at first, A turns one to Keep, X deletes the rows still marked Delete, B deletes nothing.
54. Install every app through the portal, so what is installed stays in step. A portal run from a checkout installs the released apps from that checkout.
55. The portal installs as a copy in the home folder, with no `/opt` and no sudo.
56. Core is bundled per app at release time. The suite's shared venv holds only PyQt6 and pygame-ce. `dev/` apps carry `.checkout-only`, import core directly and are no portal tiles. The portal never installs them. Its Development tab has one tile that starts Nexus Dashboard through the launcher of its own `install.sh`.
57. Data an app's package reads sits in the package or beside it in the app folder. `docs/development/architecture.md` has the steps for a new app.
58. System-wide packages' updates and security fixes are the system's. Our own code and the Python packages in our apps' environments are ours.
59. GitHub's Latest release is the newest portal. The Windows suite's `release.yml` never makes it, and Nexus's `docs.yml` publishes its wiki.
60. `.claude/text-decisions.md` holds the owner's decisions on the text. The `/rewrite-text` command rewrites text with its workflow.
61. The root `VERSION` is Nexus's own, bumped by the owner.
64. A controller reader gives SDL its dummy drivers only while SDL starts. A program our apps start never inherits them, and core starts Steam without them.
66. bc250-windows releases nothing until the owner says the project can be released. Until then there is no release and no CI run. Never write that CI, NRT or a release will run, test or check something. Report only the tests you ran yourself.
