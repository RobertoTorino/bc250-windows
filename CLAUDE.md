<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Claude rules

**The boards.** There are five. Name the board in every statement, and never carry a result from one board to another.

- Bazzite on BC-250: in active development, `bc250-bazzite`
- Bazzite on PS5: in active development, `ps5-bazzite`
- Windows on BC-250: in active development, `bc250-windows`
- Windows on PS5: still to be started
- Windows on ROG XBOX Ally X: paused for the moment

**System settings.** A change to a system's settings is made by our own program, never by hand. It is documented: what it changes, what else stops working, and how to undo it.

1. Play a nice sound when your work is finished or if you have to stop for a question.
2. When something I ask for can't be done as asked, say so and give the other ways to reach what I'm actually after: think past the literal question to the goal behind it.
3. Before a release, check each of these and say in the handover what is done and what is left:
    - the wiki: the app's chapter and every other chapter that names what changed
    - the website: the app's line in Nexus Website's `copy.md`, and the article written into `bc250-suite`
    - the CHANGELOGs: an entry with its kind for each part that changed, the website's included
    - `portal/apps.toml`: the app's entry, and its `board_change` matching the wiki box
    - the READMEs, the home page and the apps lists
    - the Privacy page and the disclaimer: every app that goes over the network, and every name that belongs to someone else
    - the Deps catalog, `DESIGN.md` and `ALL-TESTS.md`
    - the default designs, one for the apps and one for the portal: every color, font and size a change adds
    - the tests of what changed, the installer test and the text check
4. Git write actions are only done by the owner: no commit, tag, push, clone, add, mv or rm. Read-only git commands, such as status, diff and log, are fine. Edit with file tools, finish in the working tree, say what is ready and don't offer to commit.
5. Releases are the owner's. Never bump a `VERSION` (or its copies, or `portal/VERSION`), tag, build or publish release assets, pin a release in `portal/apps.toml` or write release entries in the CHANGELOGs. Claude may change the release tools and their tests.
6. Releases are tagged with `tools/tag-release.sh <prefix><app>-v<x.y.z>`, which tags only a pushed commit that passed CI. Nexus Dependencies says when an upstream an app pins moved past the pin.
7. Only run the tests of what changed. Don't run a full CI test: NRT runs one.
8. Always make sure relevant changes are added to the documentation; the wiki's and the websites for the Website app.
9. When code changes, search the whole wiki for the changed files and the names they define, and correct every mention, not only the app's own chapter. `tools/check_wiki.py` lists the sections that name a changed file, and `tools/tests/test_wiki_names.py` fails on a name the wiki gives that is gone.
10. Every change gets a CHANGELOG entry: the root one for suite-wide changes, otherwise the app's, core's, portal's or dev app's. Format: a `Changelog: DD-MM-YYYY HH:MM:SS` line, a blank line, then plain sentences, newest first. Use Europe/Amsterdam time: `python3 -c "import datetime, zoneinfo; print(datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Amsterdam')).strftime('%d-%m-%Y %H:%M:%S'))"` (on Windows with `.venv-windows/Scripts/python.exe`; never `TZ=Europe/Amsterdam date`). Every CHANGELOG entry starts with its kind: `Breaking.` (major), `Added.` (minor) or `Fixed.` (patch), 0.x apps too.
11. NRT works out versions from the CHANGELOG kinds since the last tag. `dev/` apps are never released.
12. An app's README has a short introduction, then "How to install and use it: [<app name> in the wiki](https://robertotorino.github.io/<project-name>/apps/<key>/).", then its License section (in bc250-bazzite the address is `https://robertotorino.github.io/<project-name>/apps/<key>/`, in bc250-windows `https://robertotorino.github.io/<project-name>/apps/<key>/`). Badges, install blocks and license notices stay.
13. Keep the wiki current: new information, ways of working or logic go into its chapter in the same change as the code, written for the person using it. The handover names the chapters changed. Nexus's tooling is documented on the Nexus page (`nexus/docs/`); the projects document their own copies in their own wikis.
14. A new app's name carries the device prefix: "PS5 <Name>" in bazzite-console, "BC-250 <Name>" in bc250-bazzite, "Win <Name>" in bc250-windows. bc250-windows's tags start with `win-`, and its development apps are named "Nexus <Name> for Windows".
15. A checkout with `core.fileMode=false` records new files as 100644. Run `tools/fix-modes.sh` before committing so every `.sh` is executable; CI fails otherwise.
16. One venv per OS at the repo root, `.venv-linux/` and `.venv-windows/`; `./test.sh` picks it. The system `python3` has no PyQt6. Create one with `python3 -m venv .venv-linux && .venv-linux/bin/python -m pip install -r requirements-dev.txt` (Windows, Git Bash: `py -m venv .venv-windows && .venv-windows/Scripts/python.exe -m pip install -r requirements-dev.txt`).
17. Tests keep settings in a temp folder (conftest fixtures turn them into .ini files) and never write to the Windows registry.
18. Keep path and link case exact: Linux and GitHub are case-sensitive.
19. `./test.sh` runs core, tools and `dev/` everywhere, and only the suites whose `SYSTEM` matches (`NEXUS_SYSTEM=bazzite` or `windows` picks by hand).
20. Install missing tooling right away and go on (`winget install` on Windows, `brew install` on Bazzite, or a distrobox); never ask first and never work around it. A tool needed more than once is installed for good and listed under The development machine in the Development chapter (`docs/development/index.md`) in each suite, and in `nexus/docs/machine.md` in Nexus. Delete scratch files as soon as they are not needed. On Linux, put anything large under `/var/tmp` and remove it when done; never leave large files under `/tmp/claude-<uid>`.
21. Code reads like the code around it: the same comment density, naming and idiom. Docs are plain, short sentences for the person using the tool, as `.claude/writing.md` describes. Run `python3 tools/text_check.py --details FILE` on new text. CHANGELOG entries don't go through the text check.
22. American English in everything written: color, gray, center, canceled, license, catalog, labeled, behavior, authorized, afterward, toward, anymore; **check** and **uncheck** a box; **ID**. Identifiers, settings keys, file names and recorded data keep their spelling.
23. The manual (`docs/`, built with MkDocs) is called "the wiki" in user-facing text. The header link and the Home page's footer say Wiki. The repository's own GitHub wiki stays unused.
24. A rewrite keeps every command, path, number, link, limit, parsed string, settings key and the disclaimer. Headings stay word for word. Button and field labels change only to correct their English, with tests and wiki changing along. A wrong fact is corrected and named in the CHANGELOG.
25. No version or build numbers in new text, except where the text is about that version.
26. Install every app through the portal, so what is installed stays in step. A portal run from a checkout installs the released apps from that checkout.
27. The portal installs as a copy in the home folder, with no `/opt` and no sudo, admin or adminstrator.
28. System-wide packages' updates and security fixes are the system's. Our own code and the Python packages in our apps' environments are ours. An rpm-ostree change is active after a restart, which Nexus Deps advises and never does.
29. GitHub's Latest release is the newest portal. The Windows suite's `release.yml` never makes it, and Nexus's `docs.yml` publishes its wiki.
30. `.claude/text-decisions.md` holds the owner's decisions on the text. The `/rewrite-text` command rewrites text with its workflow.
31. The root `VERSION` is Nexus's own, bumped by NRT (Nexus Release Tool).
32. Before a change to a window's design, show a screenshot of the proposal and wait for the decison of the owner.
33. On Windows, podman is installed inside WSL (Ubuntu), not on Windows' PATH. Never install it again. Run the text check inside WSL: `wsl -e bash -lc "cd /mnt/c/Projects/<repo> && python3 tools/text_check.py --details FILE"`.
34. Work that is not suite work becomes a derived project with its own rules.