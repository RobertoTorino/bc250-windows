<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-code-braces:</span>

# Development

This chapter helps you work on the suite. It shows what is where in the repository, and how to set it up and test
it. It also says how to make the wiki's pictures and tours, and how the versions and releases fit together.

You find the rest here:

- [Architecture and consistency](architecture.md) says how every app is built, and how to add one.
- [Dashboard](dashboard.md) describes the development apps, such as Nexus Dashboard for Windows and Nexus
  Dependencies for Windows.
- [Releases](releases.md) says how to make and publish a release. [Portal](../portal.md#appstoml-and-releases)
  gives the steps.
- The [GitHub settings](github-settings.md) page covers the repository's settings on GitHub and Dependabot's pull
  requests.
- [The development machine](#the-development-machine) lists the tools a Windows machine needs to work on the suite.
  It also says how they stay up to date.

## Layout

The repository is the suite. Paths in this wiki start at the root of the repository.

```
portal/                       the portal: app, apps.toml (the pinned app releases), its tests and install.ps1
apps/<name>/                  one folder per app, each with its own VERSION, CHANGELOG, LICENSE and .gitignore
core/bc250_core/              the shared Python package the apps bundle at release time (see bc250_core below)
tools/                        release and CI (build_release, stage_app, check_versions, check_manifest, pin_app,
                              tag-release.sh, ci_state, ci_matrix, check-release.ps1, ci-local.sh), all_tests, new_app,
                              sync_icons (the category icons), move_pin, move_requirement, the screenshot and tour
                              scripts,
                              mkdocs/ (the wiki's hooks and design panel), tests/ and installer-tests/
dev/<name>/                   the development apps, run from the checkout and never released: dev/dash/ is Nexus
                              Dashboard (the door to the others), dev/nrt/ Nexus Release Tool,
                              dev/itests/ Nexus Installer Tests, dev/sounds/ Nexus Sound Lab,
                              dev/deps/ Nexus Dependencies for Windows, dev/text/ Nexus TTS, dev/studio/ Nexus Remix Studio,
                              dev/textcheck/ Nexus Text Check for Windows,
                              dev/improvements/ Nexus Improvements for Windows,
                              dev/website/ Nexus Website for Windows
docs/ mkdocs.yml              this wiki (MkDocs Material)
icons/                        the category icons
DESIGN.md design/colors/      every color of the suite and its samples (tools/make_design.py writes them)
test.sh                       runs every test folder (core, tools, dev/, the portal and the apps)
SYSTEM                        the system the suite is made for: windows
TAG_PREFIX                    the prefix of every release tag: win-
.github/workflows/            ci.yml (every check), release.yml (a release), docs.yml (the wiki on GitHub Pages),
                              codeql.yml (the search for security bugs)
```

## Set up and test

The tools the machine needs are in [The development machine](#the-development-machine).

In Git Bash, from the repository's root:

```bash
powershell -ExecutionPolicy Bypass -File tools/dev-venv.ps1   # .venv-windows with everything in requirements-dev.txt, when there is none
py -m venv .venv-windows && .venv-windows/Scripts/python.exe -m pip install -r requirements-dev.txt    # the same by hand

./test.sh                                                   # every test folder, offscreen
.venv-windows/Scripts/python.exe tools/check_versions.py    # hard-coded versions = VERSION
.venv-windows/Scripts/mkdocs build --strict                 # the wiki
```

`./test.sh` runs each test folder in a pytest of its own. Run one folder by hand from inside it:
`cd apps/<name> && ../../.venv-windows/Scripts/python.exe -m pytest tests`. Two folders in one pytest run clash.
Their tests import their own `conftest`, and some test files share a name.

You work on the suite and test it on Windows.

### CI on your own machine

GitHub runs `ci.yml` on every push and pull request. The suite is Windows only, so its jobs run on GitHub's Windows
runner, in Git's bash. Only the job that builds the wiki runs on Ubuntu. These are the jobs:

- `versions`: the versions and the portal's manifest
- `plan`: what this push runs
- `pytest`: the tests of core, tools, every `dev/` app, the portal and every app, one folder per job
- `pytest-nrt-flow`: `test_flow.py` of `dev/nrt`, which takes as long as the rest of that folder
- `rules`: `bash -n` on the shell scripts, line endings, exec bits, the files every folder must have and workflows
  only at the root
- `installers`: the PowerShell installer tests, `tools/installer-tests/*.ps1`, side by side
- `portal-zip`: the portal's zip, built as `release.yml` builds it and installed by `portal.ps1`
- `native`: the native core of Win PS Remote Play, built with its FFmpeg and tested with cargo and from Python
- `docs`: the wiki build

The folder of core, of the portal and of each app must have four files: `LICENSE`, `.gitignore`, `VERSION` and
`CHANGELOG`. The folder of a `dev/` app needs the same files without `VERSION`. The repository's root needs `LICENSE`,
`.gitignore`, `CHANGELOG` and `README.md`.

A job starts with a copy of the repository from GitHub. When that download stands still for 30 seconds, the job tries
it again, three times in all.

`portal-zip` runs on every push. `native` runs when a push changes `apps/consoles`.

A release waits for CI. A commit that CI did not pass gets no release. The release commit itself only writes the
versions, the CHANGELOG entries and the pins. Then the CI of the commit before it counts, and CI does not run twice on
the same code. `tools/release_commit.py` checks that. In a `Cargo.lock`, it accepts only our own crate's version.

A push runs only the jobs for what it changed. The first job, `plan`, runs `tools/ci_matrix.py plan`. It compares
the push with the commit before it, and names the jobs to run:

| What changed | What runs |
|---|---|
| A file of a folder with `tests/`, such as an app, the portal or a `dev/` app | That folder's tests |
| Anything | The tests of `tools`, which hold the repository's rules and the versions, and the `portal-zip` job |
| `portal/apps.toml` or `icons/categories.toml` | Also, the tests of every folder whose tests read that file |
| An app, a `dev/` app, the portal or a tool | The installer tests that name it |
| `apps/consoles` | Also, the native job |
| Anything but Python code | Also, the wiki build |
| `core`, a workflow, `tools/ci_matrix.py`, an action or a script the wiki's job runs (`.github/actions/`, `tools/ci-apt.sh`, `tools/ci-qt-libs.sh`, `tools/ci-font.sh`), `requirements-dev.txt` | Every job |
| The local CI (`tools/ci_local.py`, `tools/ci-local.sh`) | The same as any tool. No job on GitHub runs it |

Every job also runs in these cases:

- every Monday
- when you click **Run workflow** on the CI workflow's page on GitHub
- when the commit before the push is not known, as on a new branch or after a forced push

CI reads the pytest matrix and the installer tests from the folders. So a new app needs no edit to a workflow. Its
folder, its installer test and its `install.ps1` are in CI at once.

### The search for security bugs

CodeQL looks for security bugs in the Python, the Rust, the C code and the workflows. GitHub runs it with `codeql.yml`
at these times:

- on every push to `main` that changes code
- on every pull request to `main` that changes code
- every Monday

CodeQL does not read PowerShell, Batch or shell scripts. It also leaves out the tests and the driver in
`cu-unlock-preserved-2026-12-16/`.

What it looks for is in `.github/codeql/codeql-config.yml`. The files in `.github/codeql/extensions/` name what comes
from outside into our programs, such as a download. When a program gets a new way to download, add a line there.

To see the result, open the repository's **Security** page on GitHub and choose **Code scanning**. Only people who can
change the repository see it. A finding stops nothing, and no release waits for it. When a finding is not a bug, choose
**Dismiss alert** and say why.

It costs nothing. The repository is public, and the job runs on a standard runner of GitHub. If you make the repository
private, the job no longer runs. Do not start **AI Scan** or the agentic autofix on GitHub. They use paid AI credits,
also in a public repository.

### The list of tests

The page [All tests](all-tests.md) shows every test, with what it checks and the time it took. It also lists the
installer tests. `tools/all_tests.py` writes that page (`ALL-TESTS.md` at the root) from the tests themselves:

```bash
python tools/all_tests.py            # the list as the tests are now; the times stay as they were
python tools/all_tests.py --run      # run every test folder first, for each test's cases and time
python tools/all_tests.py --check    # is the list what the tests are? (a test of tools asks this in CI)
```

Nexus Release Tool's **Commit** runs the first form before it adds the changes. So the list keeps up with the
tests by itself. When you work by hand, run it after you add, rename or remove a test. Otherwise, CI fails.

`./test.sh` runs every test folder in one venv that holds everything, `.venv-windows`. GitHub's CI runs each job on
Python 3.12, with only that job's own requirements. So a test can pass here and still fail there. It may use a
function of a newer Python, or a package only the full venv has. `tools/ci-local.sh` runs the jobs of `ci.yml` on
this computer the way GitHub does. Run it from Git Bash:

```bash
tools/ci-local.sh                            # the jobs of what changed since origin/main
tools/ci-local.sh --all                      # every job
tools/ci-local.sh rules pytest/tools         # some jobs; a matrix job by its value, pytest for all of them
tools/ci-local.sh --list                     # the jobs
```

It needs the checkout's `.venv-windows` and the Python that CI names, 3.12. Install that Python once:

```powershell
winget install --id Python.Python.3.12 --scope user
```

It reads the jobs from the workflow itself. It runs the plan job as GitHub does, against what differs from
`origin/main`. So it runs the same jobs the push will, and a new app needs no change. Each job's line shows when the job
ends, with the seconds it ran.

Each job runs in a venv made from Python 3.12. It holds only what the job installs. A venv stays while the job's
requirements stay the same. Jobs with the same requirements share one venv, and their pip steps run one at a time. A
step runs in the shell it names, as on GitHub's Windows runner. `bash` is Git's bash, and `powershell` is Windows
PowerShell. The `docs` job is not run here, because it needs Ubuntu. A job gets the module path Windows gives a new
session, as on GitHub. The Microsoft Store's PowerShell 7 puts its own modules in that path. Windows PowerShell would
then load them, and `Get-FileHash` and `Expand-Archive` fail.

It works on a copy of the checkout with every change staged, as the commit will have it. The copy has the checkout's
name, as GitHub's copy has the repository's. The copy, the venvs, pip's downloads and the logs are
in `%LOCALAPPDATA%\bc250-windows-ci-local`.

That folder also keeps the build folder of the native job's cargo, under `kept`. So cargo builds only what changed
since the last run. The copy links to it with a junction. The build folder starts empty again when `Cargo.lock`
changes, as GitHub's cache does. The first run of the native job also builds PS Remote Play's FFmpeg,
into `%LOCALAPPDATA%\bc250-windows-suite\build`. Later runs use that build until the FFmpeg version changes.

The jobs that run installer tests get a copy of their own, made before any job starts. These are `installers` and
`portal-zip`. The other jobs write in their copy while they run, such as pytest's cache in an app's folder. On GitHub
each job has its own checkout as well.

One run goes at a time on a computer, because two runs would share the venvs and the logs. A second run says that
another run is going, and waits until it ends.

Within a run, more than one job goes at a time. Their number is half the cores. When the free memory is short, the
number is lower, with one job per 1.5 GB. It is never under two. You can set the number yourself with
`--workers N`. A job that compiles, such as `native` with cargo, is the exception. It runs after the others, alone,
since its compilers need the computer's memory for themselves.

Microsoft Defender checks every file a run writes, such as the venvs, pip's downloads and the copies of the checkout.
A run goes faster when Defender leaves the local CI's folder and the checkout alone. Run this once in PowerShell as an
administrator, with the path of your own checkout:

```powershell
Add-MpPreference -ExclusionPath "$env:LOCALAPPDATA\bc250-windows-ci-local","C:\Projects\bc250-windows"
```

Nexus Release Tool's Push does not run the local CI. CI's jobs run on GitHub after the push. Run it yourself before Push
when you want to see a failure before GitHub does.

Before each run, `tools/clean_caches.py` removes what earlier runs and tests left on the computer:

- a venv unused by any run for a week
- the files pytest kept in `%TEMP%\pytest-of-<user>` from runs a day ago or longer
- an AI assistant's scratch folders in `%TEMP%\claude\s` that did not change for six hours
- container images without a name, in the podman of WSL where the text check builds its image

`python tools/clean_caches.py --dry-run` only says what would go. It reports the crash dumps Windows keeps of your
programs, in `%LOCALAPPDATA%\CrashDumps`, once they pass 1 GB. It shows the command that removes them, and never
removes them itself. `./test.sh` keeps no files of a test that passed.

### Keeping the wiki accurate

Two checks keep the wiki in step with the code. The first fails on a name in the wiki that no longer exists. The
second tells you which sections to read again after a change.

`tools/tests/test_wiki_names.py` runs with the other tests. It fails when a page names something that is not there:

- a path of the repository, in code style
- a constant or a function, in code style
- an option of one of the suite's scripts
- a window label that an app's chapter tells you to use

Add a name of something outside the suite to `OUTSIDE` in `tools/wiki_names.py`, with the reason.

`tools/check_wiki.py` lists each section that names a changed file but did not change itself. A section names a
file through its path, its file name, its module name or a name the file defines. An app's chapter names its whole
app folder. Read each listed section against the change, and correct what is no longer true:

```bash
.venv-windows/Scripts/python.exe tools/check_wiki.py --base origin/main                 # what changed since origin/main, with the work tree
.venv-windows/Scripts/python.exe tools/check_wiki.py --base <commit> --head <commit>    # between two commits
```

The list never fails a run. Nexus Release Tool's **Commit your changes** step shows it first on the **Commands** tab.

### Line endings and file names

- **Line endings:** `.gitattributes` makes every text file LF in the repository and in the working tree. So
  the scripts reach the board with LF. CI rejects CRLF.
- **Executable bit:** when a script lost its executable bit, run `tools/fix-modes.sh` after `git add`. It marks every
  `.sh` as executable in the index. CI fails when a script is missing the bit.
- **Venv:** one venv in the checkout, `.venv-windows/`, ignored by git.
- **File names:** GitHub is case-sensitive. Keep links and asset names in exactly the case of the file.

## The development machine

This part says what a Windows machine needs to work on the suite, and how it stays up to date. The checks before
a push are in [CI on your own machine](#ci-on-your-own-machine).

### Tools

Install a tool for good when the work needs it more than once. Do not run it once in a container. The prerequisites
belong on every development machine. The optional tools belong on the machine that does that work.

#### Prerequisites

`./test.sh` and `tools/ci-local.sh` need these:

| Tool | What uses it | How to get it |
|---|---|---|
| Git for Windows, with Git Bash | everything, and the `.sh` tools run in Git Bash | `winget install --id Git.Git` |
| Python 3.11 or newer, with the `py` launcher | the venv and every tool in `tools/` | from python.org, or with winget as the next row shows |
| The development venv | `./test.sh`, `mkdocs` and the tools, with pytest, PyQt6, MkDocs Material and Pillow | `.venv-windows\`, see [Set up and test](#set-up-and-test) |
| Python 3.12 | the jobs of `tools/ci-local.sh`, which make their venvs from the Python CI names | `winget install --id Python.Python.3.12 --scope user` |

#### Optional

Each one serves one tool or one kind of work. Without it, that tool does not run, or its test skips.

| Tool | What uses it | How to get it |
|---|---|---|
| WSL with Ubuntu and podman, and Vale | the text check, `tools/text_check.py`, for style and readability | `wsl --install`, then `sudo apt-get install podman` inside Ubuntu. On Windows the text check uses the podman in WSL. Vale on Windows: `winget install --id errata-ai.Vale`. Inside WSL, Vale comes from its GitHub release, into `/usr/local/bin`. |
| WSL with Ubuntu, gcc, GNU binutils, make and gnu-efi | the build of `bc250acpi.efi`, which EFI Bootloader carries | gcc, binutils and make inside Ubuntu. gnu-efi needs no root, as the header of `bc250-acpi-efi/Makefile` shows. |
| WSL with Ubuntu, ACPICA, QEMU, OVMF and mtools | the tests of `bc250acpi.efi`, `make test` and `test/qemu.sh` in `bc250-acpi-efi` | `sudo apt-get install acpica-tools qemu-system-x86 ovmf mtools` inside Ubuntu |
| Node.js | the design panel's test, `tools/tests/test_design_panel.py` | `winget install --id OpenJS.NodeJS.LTS` |
| GitHub CLI (`gh`) | runs and releases from a terminal, and Nexus Release Tool's sign-in | `winget install --id GitHub.cli` |
| ffmpeg | the video tours, `tools/record-tour.sh` and `tools/record-app-tour.sh` | `winget install --id Gyan.FFmpeg` |
| uv | Nexus TTS's speech engine, the voice of the Portal Tour | `winget install --id astral-sh.uv`, then **Set up the speech engine** in [Nexus TTS](dashboard.md#nexus-tts). [Nexus Dependencies](dashboard.md#deps) shows the speech engine as missing until you set it up. |
| Rust, from rustup | the Rust card of Nexus Dependencies, and the native core of Win PS Remote Play | `winget install --id Rustlang.Rustup` |
| Windows Performance Toolkit, from the Windows ADK | reading a trace of a benchmark series. Windows' own `wpr` records the trace on the board. It shows what the game, the driver and Windows do during a freeze. `wpa.exe` shows the trace. `xperf.exe` and `wpaexporter.exe` export it as text | `winget install --id Microsoft.WindowsADK --override "/quiet /norestart /ceip off /features OptionId.WindowsPerformanceToolkit"`. Install it on the machine that reads the traces, not on the board. |
| CMake, and Visual Studio's Build Tools with **Desktop development with C++** | `bc250bench.exe`, the driver test of Win Game Benchmark. GitHub builds it for a release. To build it by hand, use the two commands in the header of `apps/benchmark/native/bc250bench/CMakeLists.txt`. | `winget install --id Kitware.CMake` and `winget install --id Microsoft.VisualStudio.2022.BuildTools`. Do not build it on the board. Use another computer. |
| MSYS2 in `C:\msys64` | the native core of Win PS Remote Play, whose FFmpeg and C code its MINGW64 compiler builds | `winget install --id MSYS2.MSYS2`, then `bash tools/build_native.sh consoles --setup` in Git Bash |

### Staying up to date

Windows Update keeps Windows current. `winget upgrade --all` updates what winget installed. The venv is pip's and the
Rust toolchain is rustup's, so nothing updates those for you.

[Nexus Dependencies](dashboard.md#deps) shows these updates at once:

- the programs the suite uses that have a newer version in winget
- the Rust toolchain
- `.venv-windows`

**Update** on a card installs that source's updates after it shows the command and asks.

Nexus Dependencies upgrades the venv's packages within what `requirements-dev.txt` allows. A venv runs the Python
that made it. After a new Python install, the venv can run a newer Python without its packages. Nexus Dependencies
says so, and **Update** installs `requirements-dev.txt` for the new Python.

### Keeping it clean

Our tools' own leftovers go by themselves. `tools/clean_caches.py` removes them before every local CI run.

### Git identity and signing

Git takes your name and email from its global settings. Without them, it makes some up from the user and host name,
and warns at every commit. GitHub links a commit to an account by its email. So use the account's noreply address,
which GitHub shows under **Settings**, **Emails**. Sign commits with the SSH key the account has as a signing key,
under **Settings**, **SSH and GPG keys**:

```bash
git config --global user.name "Your Name"
git config --global user.email "<id>+<user>@users.noreply.github.com"
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
## so that git log --show-signature can verify your own commits
echo "$(git config --global user.email) $(cat ~/.ssh/id_ed25519.pub)" > ~/.ssh/allowed_signers
git config --global gpg.ssh.allowedSignersFile ~/.ssh/allowed_signers
```

Leave tag signing off. The release tags are plain tags, made by `tools/tag-release.sh`. A signed tag needs a
message, which breaks `git tag <name>` in the tools' tests. These settings are per machine and per user account, so
a new system or a new home folder starts without them. Check them with `git config --global --list`. After a commit,
`git log -3 --format='%an <%ae> %G?'` shows `G` for a good signature.

## Colors

[DESIGN.md](https://github.com/RobertoTorino/bc250-windows/blob/main/DESIGN.md) lists every color of the suite. It
gives the rules that make the suite's design recognizable. It shows every tint of each hue and why it is there. It
also says where each color is used:

- the apps' themes and state colors
- the wiki
- the website, with its rules and font sizes
- the development apps
- the apps' own colors

Each color shows a sample from `design/colors/`. `tools/make_design.py` writes DESIGN.md and the samples from the
listing in the script. To change a color, change the listing and run the script. Never edit DESIGN.md itself.
DESIGN.md also lists every icon of the suite and where it is used. `tools/design_icons.py` reads that part from the
repository. The portal's sizes and fonts come from `portal/bc250_portal/design.py`, read with their comments. To
change a size, change it in that file and run the script. The portal's own colors come from `PORTAL_COLORS` in
`core/bc250_core/theme.py`.

```bash
.venv-windows/Scripts/python.exe tools/make_design.py            # write DESIGN.md and its samples
.venv-windows/Scripts/python.exe tools/make_design.py --check    # only say what is out of date (tools/tests runs it)
```

The check also compares two stylesheets with their listings. They are the wiki's `docs/stylesheets/suite.css` and the
website's `dev/website/nexus_website/article.css`. A color added to the stylesheet goes into the listing too, with what
it is for.

## The wiki's pictures and tours

To preview the wiki locally, run `mkdocs serve` from the repository root with the development venv active,
then open <http://127.0.0.1:8000/bc250-windows/>. Stop the server with Ctrl+C.

`.github/workflows/docs.yml` builds the wiki from `main` on every push. It publishes the wiki on GitHub Pages at
<https://robertotorino.github.io/bc250-windows/>. The Install page links to the portal's release and names its
archive. Both come from the tag of the newest published portal release (`tools/mkdocs/hooks.py`). So publishing a
portal release builds the wiki again. GitHub Pages deploys from `main` only, and a release's run belongs to its tag.
That run starts the workflow on `main` and builds nothing itself. So the Actions list shows two Wiki runs for a
release. To start it by hand, run `gh workflow run docs.yml --ref main`.

The picture of the portal on the home page, `docs/images/home/portal.webp`, shows the portal itself.
`tools/portal_screenshot.py` opens the portal's window offscreen and saves the picture. It uses this checkout's
`apps.toml` and icons, in a home folder of its own. The window shows a fixed demo state, with one update and the
Sustainable tab open. The wiki's workflow runs the script before every build. So the published picture always shows the
portal as it is on main. Run it yourself to see the same picture in `mkdocs serve`:

```bash
python tools/portal_screenshot.py          # from the venv; --out FILE to save it elsewhere
```

The video tours come from the real windows too, frame by frame and offscreen. You make them in Git Bash as below, or
from [Nexus Dashboard for Windows](dashboard.md#video-tours). The scripts use the checkout's `.venv-windows` and need
ffmpeg on the `PATH`. Offscreen, Qt has no fallback font for the portal's signs, such as ☰. The tours take Windows'
Segoe UI Symbol for them, as Qt's Windows platform does.

`tools/record-tour.sh` records the portal's tour, about six minutes long. It opens as the portal does:

1. The title card shows in silence.
2. The intro plays with its own sound.
3. The welcome plays after the intro.
4. The music starts when the welcome has ended and fades out over the last two seconds.

The tour runs the real portal with examples of its own, so nothing of the recording computer shows:

- It starts in Gunmetal with the particles on.
- `INSTALLED` in `tools/portal_tour.py` names the installed apps, and `BEHIND` the one with an update.
- The loads, the clock and the controller's battery have fixed values.
- The weather comes from sample answers of Open-Meteo, not from the network. Its place is Brăila in Romania, which
  `TOWN` and `PLACES` name.
- The forecast is a picture of the page at yr.no, `tools/tour/forecast.webp`. When you change the clock's date or the
  place, replace it with the page of that day and place.
- The website is the one this checkout builds from `dev/website`. The tour takes its picture as the recording starts, so
  there is nothing to update by hand. This needs Brave, Edge or Chrome. The browser shows no window, uses a temporary
  profile and does not use the network.

The waves and the particles move one step per video frame. The themes at the end are the portal's own switch of
theme. The tour stops with an error when a caption names a tile that the video does not show.

The music is `tools/sounds/the_quiet_engine_remix.ogg`, made with generative AI tools. `--no-music` leaves it out.

A voice reads every caption out. Nexus TTS's speech engine makes it, in its default voice. Set the engine up once in
[Nexus TTS](dashboard.md#nexus-tts) with **Set up the speech engine**. The music plays quietly under the voice. A
caption stays on screen until the voice has spoken it. The tour spells a few words another way for the voice, so it
says them right. It says the A button as the letter's name, and "Settings" for ☰. It says CEC letter by
letter, and the II of Particles II as "two". BIOS has a spelling of its own. The list is `SPOKEN` in
`tools/tour_frames.py`.

With `--no-voice` the tour has no voice. The music then plays at full volume, and a caption stays long enough to read.

The picture, the caption and the voice keep together. What the tour does after a caption is that caption's picture.
It shows while the voice speaks the caption. The next caption waits for the end of the voice. A tip or a menu stays
open until then too.

`.venv-windows/Scripts/python.exe tools/portal_tour.py --timeline` records nothing. It prints what the tour does at
which second. It also names each place where the picture, the caption and the voice part, and then ends with exit code 1.
It uses the speech engine's voice. With `--pace 0.4`, it uses a voice of 0.4 seconds a word instead. The tests run it
that way, at a fast and a slow pace. A recording prints the same faults when its voice brings them out.

`tools/tests/test_color_words.py` reads the color words in these texts:

- the tours' scripts
- the portal's code and tiles
- the texts the apps and core show
- the website's copy
- the wiki's pages for the people using the suite

It fails on a color that core's `theme.py` no longer draws. A red that is a fact stays, such as PowerShell's error
text. The test's `FACTS` names each file that has one.

`tools/record-tour.sh --wiki` also writes these files:

- the copy on the [Portal Tour](../portal-tour.md) page, `docs/videos/portal-tour.mp4`, at 1280 × 720 and about 16 MB
- its poster, the title card
- a fingerprint of the portal the video shows, `tools/portal-tour.stamp`

`tools/record-tour.sh --wiki-only` writes the same files, and no video in your Videos folder. Nexus Release Tool uses
it, so a release makes one video.

The fingerprint covers these parts:

- the portal's code and pictures
- core's `theme.py`, `waves.py`, `particles.py` and `drift.py`
- the forecast picture
- the tour's scripts, `portal_tour.py` and `tour_frames.py`
- the names, categories and marks of the portal's tiles in `portal/apps.toml`, without their tags and checksums

The video shows no version number, so a release does not make it out of date. While it is out of date,
[Nexus Release Tool](releases.md) shows an orange banner, **Record new video**, with the button **Record**. Its
Start new release waits for the new video. The checks also fail until you record the tour again with `--wiki` or
`--wiki-only`.

From a terminal, `.venv-windows/Scripts/python.exe tools/portal_tour.py --check` says whether the video is out of
date. The option `--stamp` marks the video as current for a change that does not show in it. When the wiki describes
what you changed, update its [Portal](../portal.md) page in the same change.

The video itself goes to your Videos folder, outside the repository, at 1920 × 1080. That is the Videos folder
Windows knows, also when you moved it.

For YouTube, record the tour at 4K. `--size 2160p` renders the same tour at 3840 × 2160 into
`win-portal-tour-v<portal version>-2160p.mp4`. It draws the window at 240 % instead of 120 %,
so the text stays crisp. That takes about four times as long. YouTube shows a 4K upload far sharper than a 1080p one,
since it gives it a better codec and more bits. `--size 1440p` is the step between. The wiki's copy is always 1280 × 720.

`tools/record-app-tour.sh` records one app's tour, about 40 seconds long. It uses the same script for every app.
Music plays under it and fades out over the last two seconds. The music is `tools/sounds/the_quiet_engine.mp3`, made
with generative AI tools:

```bash
tools/record-app-tour.sh xenia                            # Videos\win-xenia-tour-v<version>.mp4
tools/record-app-tour.sh shadps4 shadps4.mp4 --seconds 30 # another file, another length
tools/record-app-tour.sh xenia --no-music                 # without sound; --music FILE for another track
tools/record-app-tour.sh xenia --size 2160p               # at 4K for YouTube: ...-tour-v<version>-2160p.mp4
```

The app is its key in `portal/apps.toml` or its folder under `apps/`. The app starts from the checkout in a home
folder of its own. Its `%USERPROFILE%`, `%LOCALAPPDATA%`, `%APPDATA%` and `%TEMP%` are folders in that home. Its
settings are `.ini` files there, never the registry. The tour points at the controls of its header, with their
tooltips as captions, and opens its tabs or pages. It presses no buttons. It refuses to run in an administrator's
window, and it refuses the app's requests for an administrator. What the app reads from this computer is real, so
watch the video before you publish it.

The controller beside the board on the home page is the brushed titanium one,
`docs/images/home/controllers/titanium-brushed.webp`. It stays the same at every release. To show another one, name its
picture in `docs/index.md`. Make it a WebP of 1295 × 1600 with a transparent background.

## Where things are installed

- **The apps' programs:** each app's program is in `%LOCALAPPDATA%\bc250-windows-suite\<app id>\app`. Win Logwatch
  Manager also puts a copy of its program in Program Files when you turn its service on. A normal user cannot change
  the code that the service runs.
- **The suite's own folders:** the portal, and each app's settings, logs and results. The portal's program is in
  `%LOCALAPPDATA%\bc250-windows-suite\portal\app`. What it remembers is beside it, in
  `%LOCALAPPDATA%\bc250-windows-suite\portal`. An app's own data is in `%LOCALAPPDATA%\bc250-windows-suite\<app id>`,
  from core's `app_data()`. Settings are `.ini` files in `%APPDATA%\bc250-windows-suite`. Nothing goes in the
  registry.
- **`bc250_core` per app:** each app's release carries its own copy of `bc250_core`, next to its own code. That is the
  core that the app's tests ran with. Apps with different release tags never share a core version that their tests
  did not run with.

[Portal](../portal.md#install) has the full table.

## Versions and tags

`core/`, `portal/` and every app have a `VERSION` file. It is the single source of the version. Some versions are
also written in a script or package (`VERSION="…"`, `__version__ = "…"`, pyproject `version`). They must match it,
and CI checks that with `tools/check_versions.py`. Everything started at 0.1.0 with the suite. The development apps
in `dev/` have no version, because they have no releases. Their header shows the checkout's last commit and its time.

Each app has releases on its own tag, `win-<app>-vX.Y.Z`. The release workflow builds `<tag>.zip` and `SHA256SUMS`. The
portal's tag is `win-portal-vX.Y.Z`. The portal pins one release of every app in `portal/apps.toml`. When that file
changed since the last portal release, the portal's version bump must be at least as large as the largest app bump. The
release steps are in [Portal](../portal.md#appstoml-and-releases).

The section [The releases on GitHub](releases.md#the-releases-on-github) says how the titles of the releases are made. It
also says why GitHub's **Latest** release is always the newest portal.

### Upstream releases an app pins or follows

[Nexus Dependencies for Windows](dashboard.md#deps) compares what the apps pin or follow with their upstreams. It has
a card for each, and its hourly reminder names what moved once. It only reads from the upstreams, and it changes
nothing in the checkout by itself.

A moved pin means a new version of the app is due, with the new pin tried on the board first.

Win Xenia Manager pins one Xenia build. `REPO`, `BUILD`, `ASSET` and `SHA256` in its `emulator.py` name the repository,
the release, the file and the file's SHA-256. Nexus Dependencies checks that the pinned release still has that file,
with that SHA-256. Win PCSX2 Manager pins one PCSX2 nightly in the same way, with `TAG` in place of `BUILD`. Win PPSSPP
Manager pins one PPSSPP release in the same way, with `TAG`. Win RPCS3 Manager pins one RPCS3 build in the same way. Its
`BUILDS` names the repository of RPCS3's Windows builds, and `TAG` the build's release there. Win Vita3K Manager pins
one Vita3K build in the same way. Its `BUILDS` names the repository of Vita3K's builds, and `VERSION` the build's
number, which is its release there. Its `ASSET` has the whole file name, because the short commit in Vita3K's file names
grows over time. Win shadPS4 Manager installs shadPS4's newest nightly. Nexus Dependencies checks that the nightly has
the Windows SDL zip with a SHA-256, or **Install** fails.

Win Webcam Manager pins one firmware file, for the PS5 HD Camera. `PINNED` in its `firmware.py` names the file at one
commit of its repository, with its size and SHA-256. Nexus Dependencies checks that the file at that commit still has
that SHA-256. It also says when the file changed on the repository's default branch.

Win KytyPS5 Manager pins one KytyPS5 build with `TAG`.

Nexus Dependencies also compares three other pins with their newest releases:

- HelixSR, with `KNOWN_VERSION` in `apps/upscaler/upscaler/acquire.py`
- FFmpeg, with `FFMPEG_VERSION` in `build.sh`
- the speedtest CLI, with `$SpeedtestVersion` in `apps/quickfix/install-tools.ps1`

`tools/move_pin.py` moves the pin of an emulator manager to the newest build of its upstream:

```bash
.venv-windows/Scripts/python.exe tools/move_pin.py --dry-run rpcs3 xenia    # say what would change, write nothing
.venv-windows/Scripts/python.exe tools/move_pin.py vita3k                   # one or more of: rpcs3, vita3k, xenia,
                                                                            # pcsx2, ppsspp, shadps4, kytyps5, ffmpeg,
                                                                            # speedtest
```

It asks GitHub for the newest build and writes its version, SHA-256, size and day into the app's `emulator.py`. It
refuses a build that GitHub publishes without a SHA-256. It adds the entry to the app's CHANGELOG and brings
`upstreams.json` of Nexus Dependencies in line. It ends with the lines that still name the old build, such as a comment
or a wiki page. Correct those by hand. Vita3K's `SEMVER` stays as it is, because only `Vita3K --version` gives it. The
tool changes the working tree only. Run the app's tests, then try the build on a board before the release. In Nexus
Dependencies, **Move pin** on an emulator's card runs it for that emulator.

For `speedtest`, the tool writes the release that Ookla's Homebrew formula names into `install-tools.ps1`. It first
checks that Ookla's Windows zip holds `speedtest.exe`. With `--install` it also replaces the one that Win Quickfix
installed on this computer. **Update** on the speedtest card in Nexus Dependencies does both.

Win PS Remote Play builds FFmpeg from one release. `FFMPEG_VERSION` and `FFMPEG_SHA256` in
`apps/consoles/native/ffmpeg/build.sh` name it. `.venv-windows/Scripts/python.exe tools/move_pin.py ffmpeg` moves the
pin to the newest release on the pinned branch. It never moves to a newer branch. FFmpeg publishes no SHA-256, only a
signature. So the tool downloads the release's tarball and its signature from ffmpeg.org. It checks the signature with
`gpg` against FFmpeg's release key, with the fingerprint `FCF986EA15E6E293A5644F10B4322F04D67658D8`. It takes the `gpg`
on the PATH, else the one Git for Windows brings. It uses a keyring of its own and leaves yours alone. It refuses a
tarball without a good signature. Then it writes these:

- `FFMPEG_VERSION` and `FFMPEG_SHA256` in `build.sh`, with the day of the check
- `FFMPEG_VERSION` in `apps/consoles/native/build.rs`
- the entry in the app's CHANGELOG

Then run the app's tests and try the stream on a board before the release.

The portal, core and every app cap the Python packages they need below a version, such as `cryptography>=42,<52`. Only
the portal's `tzdata` has no cap. The requirements are in `portal/requirements.txt`, `core/pyproject.toml` and each
`apps/<key>/requirements.txt`. Nexus Dependencies asks PyPI for the latest release of each package. A pre-release does
not count. It shows a release that an app's cap leaves out as **Update available**, with the apps it leaves out.

`tools/move_requirement.py` raises the caps to take PyPI's latest release:

```bash
.venv-windows/Scripts/python.exe tools/move_requirement.py --dry-run cryptography    # say what would change, write nothing
.venv-windows/Scripts/python.exe tools/move_requirement.py cryptography PyQt6        # one or more packages the apps require
```

The new cap is just above the release, with as many parts as the old one. For 51.0.1, `<51` becomes `<52`. The lower
bound stays as it is. It writes the new specifier into the requirement's file and into the catalog of Nexus
Dependencies. The same requirement written out whole moves with it, in a `requirements-dev.txt` or on a wiki page. It
adds the entry to the CHANGELOG of each folder that changed. It refuses a cap written with `<=`. Change that one by
hand.

Then it runs the tests of what changed, as `./test.sh` does:

- the tests of Nexus Dependencies, which read its catalog
- the tests of each changed app, of core and of the portal
- the tests in `tools/`, after a change to core or the wiki

A failing test fails the tool. Such a test often still names the old specifier. Let it read the specifier from the
catalog or the requirements instead. The tool ends with the lines that still name the old specifier, such as sample data
in a test. Look at those by hand. The tool changes the working tree only. Try the app on a board before the release. In
Nexus Dependencies, **Move cap** on a package's card runs it for that package.

## bc250_core

`core/` holds the code the suite's apps share. Nothing in it imports an app. Each app passes its constants to core
as its `AppInfo`.

| Module | What it holds |
|---|---|
| `appinfo` | `AppInfo`, with the ID, name, version, logo, tag prefix and settings names. Its `private_messages` keeps an app's messages out of its log |
| `theme` | The suite's theme. Its `THEMES` holds the apps' themes. Its `PORTAL_THEMES` holds the portal's. The portal's own colors, the same in each of its themes, are `PORTAL_COLORS`, a `PortalColors`. It has `theme_name()`, `save_theme_name()`, `apply_theme()`, `surface_style()` and `muted()`. It also holds `STATE_COLORS`, `ring()` and `HOVER_STYLESHEET`. The bundled Inter font and `header_font()` are there too. `windows_font()` gives Windows' message font, which the tests' offscreen platform takes. Its `RED` is our orange. `LED_RED` is the red of a real LED. `GRAY_WINDOW` holds the dark themes' former gray window. A theme's `check` is the color of a checkbox's frame. Gunmetal Waves' lines are `WAVES`, a `WaveLook` with their colors, glow, speed and frame rate. Gunmetal's falling particles are `PARTICLES`, a `ParticleLook`. Its drifting ones are `DRIFT`, a `DriftLook`. |
| `text` | `fmt()` (`%1` placeholders), `fill()` (`{name}` placeholders), `plain_tooltip()`, `window_title()` |
| `widgets` | `AppHeader` (the window header), `StatusPill`, `StatusText`, `MetricBox`, `Pill`, `same_width()`, `RoundSymbol`, `InfoButton`, `RefreshButton`, `ShareButton`, `Terminal`, `TextDialog`, `RoundedToolTip`, `WheelGuard`, `show_tooltip()`, `page_header()`, `hint_label()`, `accent_button()`, `set_button_active()`. `StatusText` is a state beside a title. With a name, it shows the name alone and a green or orange dot, with the state in its tooltip. The info symbol of `AppHeader` holds the version. The `RoundSymbol` is CU Unlock's round symbol of 28 px. The info, refresh and share symbols take it. `Pill` is a `MetricBox` that is a button |
| `app` | `create_app()` / `run_app()` / `exec_app()`, which set the names, Fusion with the theme, the tooltip, the wheel guard, the icon and SIGTERM |
| `particles` | `ParticleSurface`, the falling particles of a theme with particles on one widget. The portal's main view has one. It draws each particle once as a picture and moves the pictures each frame. Frames come only while the widget's window has the focus. Otherwise, it keeps its last frame. Its `set_shown()` turns them on and off, as the portal's Particles pill does. |
| `drift` | `DriftSurface`, the drifting particles of a theme with them on one widget, in different sizes. It is a `ParticleSurface`, so its frames come by the same rules. Its `motion` returns the controller's pitch, yaw and roll speed, and the particles follow it. The portal's main view has one, for the Particles II pill. |
| `waves` | `WaveSurface`, the slow wave lines of a theme with waves on one widget. The portal's main view has one. It draws each line's glow once and stamps it along the wave. Frames come only while the widget's window has the focus. Otherwise, it keeps its last frame. Its `set_shown()` hides the lines, as the portal does with a wallpaper. |
| `exit_keys` | `install(app)` lets Escape and a controller's B close the app's window. That works after a key the window takes for itself, and through its `closeEvent`. The controller, read with pygame-ce, works the app. The d-pad and the stick move the focus, and the A button presses. LB and RB change the tab. B is Escape for what has the focus. The touchpad moves the Windows pointer at the portal's **Touchpad** speed. The controller works only for the app that has had the focus for a moment. `install(app, controller=False)` gives Escape alone. The class attribute `exit_keys = False` is for a window that keeps every key. SDL's dummy drivers are in the environment only while SDL starts, so a program the app starts never gets them |
| `full` | The full-screen window in the portal's look, the template of a new app. The module `full.pages` has `PagedWindow`, `Page`, `rows()`, `ValueBox`, `ActionButton`, `StateButton`, `Output` and `Table`. Under it is `FullWindow` of `full.window`. The big symbols, the page buttons and the game boxes are in `full.view`. There, `GameTile` is a game as a square for a long list, and `CheckRow` is a row with a box to check. A button that changes the board or needs an administrator gets `colored=True`. It then has the accent color. `full.glyphs` draws the symbols. The sizes are in `full.design`. The line under the title is in `full.status`. Its `batteries()` reads the connected DualSense controllers, each from its own report, and then every device that Windows has a battery level of, from `batteries`. With `batteries=True`, the window shows them in the title row, with `BatteryMark` of `full.view`. `full.before` asks which programs to close before a game. The menu and the dialogs are in `full.popups`. The controller is in `full.keys` |
| `elevated` | One step as administrator through Windows' prompt. `command()` gives the app's own command for it, and `Runner` starts it and reports its exit code |
| `card` | `CardWindow`, the template of a small window, with the header's two symbols and rows of five even places |
| `action_tab` | `ActionTab`, the last tab of a `QTabWidget` as a button, such as Start game in the game managers. A click acts, and the open page stays open |
| `log_page` | `LogPage`, the View logs tab of a game manager. Two radio buttons choose the app's log or `emulator.log` beside it, which the play mode writes (`gamelog`). Clear logs empties the log shown |
| `presses` | Writes each pressed button and each chosen menu entry in the app's log. `named()` gives a button whose words are somebody's data another name there |
| `settings` | `open_settings(info)` at each app's existing file, geometry helpers, `SettingsStore` (typed defaults) |
| `help` | `HelpView`. The content stays in the app |
| `updates` | `latest_release()`, `UpdateStatus` and `UpdateChecker`. `latest_release()` takes a tag prefix for the per-app tags. It follows GitHub's release pages from the newest one, until a page holds the prefix, since other releases can fill the first page. The class `UpdateChecker` runs any job off the GUI thread. A job that raises an error emits `failed`, and `failure_text` gives the line the window shows |
| `builds` | Several builds of an emulator side by side, for the game managers' version manager. Each build is in a folder of its own with a `build.json`. The file `current` names the one in use, and `program()` gives its program. The function `install()` checks a build against its SHA-256 and unpacks it. The SHA-256 is GitHub's digest or a pinned one. The function `tar_unpack()` unpacks a `.zip` or `.7z` with Windows' own `tar`. The function `tar_ready()` says why it cannot. The module also holds `use()`, `delete()`, `add_custom()`, `replaced()`, `github_builds()` and `github_latest()`. The last two give a repository's builds with GitHub's SHA-256 |
| `builds_dialog` | `BuildsDialog`, the version manager's window, and `fill_menu()`, the menu of a manager's version pill. The window's Installed column has the pills **Use**, **Delete** and **Add**. Its Download column has **Refresh** and **Download**. The tested build has the mark Tested. Add takes a program file. A manager passes `custom`, `custom_filter` and `add_custom` for another kind of file |
| `platform` | The suite's folders under `%LOCALAPPDATA%` and `%APPDATA%`. Its functions open files and folders, start PowerShell and make shortcuts. They include `open_path()`, `launch_in_terminal()`, `launch_hidden()` and `show_in_folder()`. It also has `make_shortcut()`, `screens()` and `private()`. The function `launch_in_terminal()` runs a PowerShell command in a window of its own and takes an exit file the caller can watch. The function `launch_hidden()` runs one without a window and writes what it prints to a file. The function `powershell_env()` gives the environment for a Windows PowerShell that Python starts, without `PSModulePath`. Windows PowerShell then makes its own module path. Every place where Python starts PowerShell passes it. A start through Windows' administrator prompt is the exception, because `ShellExecuteExW` takes no environment. Otherwise, a Python started from the Microsoft Store's PowerShell 7 hands on that PowerShell's modules, and `Get-FileHash` and `Expand-Archive` fail. The function `private()` writes the user's folders in a path or a text as `%LOCALAPPDATA%`, `%APPDATA%` and `%USERPROFILE%`. The user's name never shows. `applog.setup(private=True)` applies it to every line of a log |
| `steam` | Steam's folder and users, `installed()`, `with_steam_closed()`, `shortcuts.vdf` and the shortcuts' artwork in `grid/`. `find_steam()` gives the folder Steam's registry key names. `steam_running()` looks for `steam.exe` in Windows' list of processes. The function `shortcut_number()` gives a shortcut's number in Steam's file, and `play_url()` the address that starts it. `play()` starts a game by that address and waits until it runs. The function `signed_in()` says whether Steam runs and is signed in, from its registry key. `steam_environment()` gives the environment Steam starts with, without the SDL values of our controller readers. The registry is only read |
| `steam_art` | `draw_icon_art()`, which draws a shortcut's four pictures from an app's icon, in the icon's color |
| `pc_games` | The function `gog()` gives the installed GOG games from the registry and from the file GOG puts beside each game. The function `running(games)` gives the processes of each game that runs. The function `pause()` holds a game or lets it go on. In a game with `file`, an emulator plays that file. Only the programs started with it count for that game. Win Game Loader, Win Game Benchmark and Win Quickfix's Rescue use it. |
| `ps5_games` | The function `scan()` gives the PS5 games in folders, with the title, the ID and the version from `param.json`. The suite's folder for the games is `GAMES_HOME`. Win KytyPS5 Manager and Win Game Loader use it. |
| `ps5_screen` | A PS5 game's Screen setting, full screen or a window. The function `chosen()` reads it from the settings of Win KytyPS5 Manager, and `arguments()` gives KytyPS5's arguments for a game. |
| `ps4_games` | The function `scan()` gives the PS4 games in folders, with the title, the ID and the version from `param.sfo`. The function `read_sfo()` reads that file. The suite's folder for the games is `GAMES_HOME`. shadPS4's arguments before a game are `GAME_ARGS`. Win shadPS4 Manager and Win Game Loader use it. |
| `ps2_games` | The function `scan()` gives the PS2 games in folders. It reads the serial and the CRC from an ISO, and lists a compressed image under its file's name. The suite's folder for the games is `GAMES_HOME`. PCSX2's arguments before a game are `GAME_ARGS`. The function `bios_files()` gives the BIOS dumps in a folder. Win PCSX2 Manager and Win Game Loader use it. |
| `pcsx2_catalog` | The function `titles()` gives PCSX2's title for each serial, from the build in use. The function `has_widescreen()` says whether PCSX2 has a widescreen patch for a game. Win PCSX2 Manager and Win Game Loader use it. |
| `ps3_games` | The function `scan()` gives the PS3 games in folders, those installed in RPCS3 and the disc games it knows. The title, the ID and the version come from `PARAM.SFO`. The suite's folder for the games is `GAMES_HOME`. RPCS3's arguments before a game are `GAME_ARGS`. Win RPCS3 Manager and Win Game Loader use it. |
| `rpcs3_folder` | Reads RPCS3's own folder. The function `drive()` says where a virtual PS3 drive is, `known_games()` gives the disc games RPCS3 knows, and `firmware_version()` the installed firmware. Win RPCS3 Manager and Win Game Loader use it. |
| `psp_games` | The function `scan()` gives the PSP games in folders and on PPSSPP's memory stick, with the title, the ID and the version from `PARAM.SFO`. Three other functions, `read_sfo()`, `iso_file()` and `pbp_part()`, read the files in a game. The suite's folder for the games is `GAMES_HOME`. PPSSPP's arguments before a game are `GAME_ARGS`. Win PPSSPP Manager and Win Game Loader use it. |
| `vita_games` | The function `installed()` gives the PS Vita games in Vita3K's storage, with the title, the ID and the version from `param.sfo`. Vita3K's arguments before a game's folder name are `GAME_ARGS`. Win Vita3K Manager and Win Game Loader use it. |
| `xbox360_games` | The function `scan()` gives the XBOX 360 games in folders. It knows disc images, `.xex` and `.zar` files and the console's packages. The suite's folder for the games is `GAMES_HOME`. Xenia's argument before a game is `GAME_ARGS`. Win Xenia Manager and Win Game Loader use it. |
| `programs` | The open programs that hold memory a game could have. The function `programs()` gives the browsers, the launchers and every large program with a window, and `close()` closes the chosen ones. The functions `sizes()` and `services()` list what runs, for a log |
| `pauses` | `Pauses` stops Windows services and the updaters of browsers and OneDrive for a game. The function `stop()` asks for an administrator once, and `back()` puts them back. A task of Windows turns the updaters on again when the board restarted during the game. With `windows_update=True`, Windows Update pauses along with them |
| `sharing` | Copies of logs that you can share. The function `mask()` replaces the user's name and folders, the PC's name, account numbers, addresses, e-mail addresses and serial numbers in a text. The function `pack()` puts masked copies in a zip and leaves the logs as they are |
| `hid` | HID devices through Windows' own driver, without an administrator. The function `devices()` lists them, and `paths()` lists them without opening one. `Device` reads and writes reports beside a game, and its `latest()` gives the newest report only |
| `batteries` | The battery level of every connected device that Windows has one of, such as a mouse or a keyboard. The function `pnp_query()` reads it from Windows' device properties, with the device's name and Windows' category of it. It needs no administrator and starts no process. The portal's header and `full.status` use it |
| `dualsense` | The DualSense and the DualSense Edge. The function `find()` lists them, `parse()` reads an input report, and `rumble_report()` makes a rumble. Win Controller Manager and Win Quickfix's Rescue use it |
| `processes` | The function `snapshot()` gives Windows' list of processes. The function `find(match)` gives a program's processes by its name. The function `end(pids)` ends them and every process under them. The game managers use it for Exit Xenia and the like. The function `start(command)` starts a game by itself, so it stays when the app closes. Its `cwd` is the folder the game starts in. It uses the standard library only. The function `details()` also gives the memory of each process and whether something holds it. The function `hold(pids, on)` holds processes or lets them go on. |
| `play` | A game manager's play mode, which **Start game**, Win Game Loader and an old shortcut in Steam start. The function `launcher()` gives the program and arguments of a shortcut. The function `run()` starts the emulator. It closes the game when you hold View, LB and RB for two seconds. The function `missing()` says whether the game's file no longer exists. `run()` takes the emulator log of the run (`gamelog`) and the recording keys (`recorder`) |
| `notice` | `Banner`, a notice over a game in the suite's colors. The play mode shows it while it closes a game. `NoController` shows one when a game starts without a controller, for the play mode and Win Game Loader |
| `gamelog` | `GameLog`, the emulator log of a game in the play mode, `emulator.log` beside the app's log. It writes what the game ran with before it and how it ended after it. It copies the emulator's own log file in with the time and a level. It reads Windows' event logs for the time the game ran. The line of a screen has its name, its maker and its preferred mode. A controller's line has its USB vendor and product ID |
| `powerplan` | A value of the active power plan, read from Windows itself. The answer of `powercfg` is in the language of Windows. Win Game Benchmark reads the CPU clock limit with it, and Win Settings Manager the power button |
| `recording` | A game's picture and sound recorded to a video with the `ffmpeg` on the PATH, `screenshot()` and `Burst`, ten pictures in a row from one `ffmpeg` beside the game. The picture comes from `gdigrab` at the emulator's window, the sound from WASAPI's loopback through a named pipe |
| `recorder` | `Recorder`, the recording keys Alt+F7 to Alt+F11 of a game. It holds them with `RegisterHotKey` while the game runs. A manager's play mode and Win Game Loader's session use it. `RECORD_KEYS` and `SHOT_KEYS` are the lines a manager's window shows. When something else ends a recording, `Recorder` repairs it, and the notice names the video |
| `portal_link` | The way back from an app to the portal. `program()` is the installed portal's program, and `open()` brings an open portal to the front or starts it. The full-screen window's house symbol uses it |
| `drives` | `removable_drives()` gives the drive letters Windows names removable. `game_folders()` gives an app's own game folders, in the user's folder and on those drives |
| `hourly` | `run()` runs an app's check once an hour in the background, started by a shortcut in the Startup folder (`startup_folder()`, `shortcut()`). A message from the notification area says what needs you, and a click opens the app. `Note` is what a check found |
| `notify` | `notify()`, a desktop notification from an app, as the Bazzite suite's `notify-send`. The window's taskbar button asks for attention, and a message comes from the app's icon in the notification area. A click on it brings the window to the front. `platform.notify()` hands on to it, for code that comes from the Bazzite suite |
| `kmd` | Asks the board's GPU driver directly, without its tool `bc250kmd_cli.exe`. `Driver` opens the BC-250's GPU once and keeps it open. The function `governor()` gives the GPU's clock and its highest clock. It also gives its temperature and load, the two rails' voltage and the power of the chip and its parts. The function `monitor()` gives the CPU's temperature, the board's temperature and each fan that turns. The function `log()` gives the driver's own log from a line on. A read takes 0.02 ms and needs no administrator rights. The layouts are those of the driver's `bc250kmd_escape.h` at the commit that bc250-windows-driver pins. Compare them when the pin moves. Every answer is None on a machine without the board's driver |
| `kmd_settings` | Reads and writes the GPU driver's settings in the driver's own store in the registry. It does not use the driver's tool `bc250kmd_cli.exe`. `read()` gives a `Store`, also to a user without administrator rights. Its `own` is what somebody set. Its `value()` is what the driver takes at its next start. What somebody set comes first. If nobody set the value, the install's own default counts. If there is none, the default in the driver's code counts. Its `record()` is what the driver wrote down. The function `write()` sets settings or takes them away, and needs an administrator. It follows the driver's own steps. It checks the value against the setting's rule and takes the writers' lock. It checks that the store is whole and that no install is moving it. Then it writes the value and has Windows put it on the disk. `SETTINGS` has the rule of each setting the suite uses, from the driver's catalog. |
| `sensors` | `Sensors`, the machine's live values once a second, for a user without administrator rights. They come from Windows' counters, AMD's driver library and the NVMe drives. On the board, the GPU driver adds the GPU's clock and voltage and the fan. It also gives the CPU's temperature and the chip's power there. `DriverReader` asks the driver directly through `kmd`, without the driver's tool. `DriverTool` runs that tool, `bc250kmd_cli.exe`. No app uses `DriverTool` now. The board's own temperature is `board_temp`. The driver gives no value of the VRM, so the rails and the 12 V input of the Bazzite suite have no reading here. A load, a temperature and a power can have a decimal. The function `gpu_watts()` gives the power of the chip's graphics part. The function `vram_sizes()` gives the GPU's own memory and the RAM it may take beside it. The function `gpu_memory()` gives the GPU's own memory and what it takes of the RAM. The function `swap()` gives the page file |
| `upstream` | `publish()` / `read_all()`, the updates outside the suite an app can install now, for the portal's tiles. It uses the standard library only. HelixSR carries a copy |
| `gaming` | The game managers' look. It holds the suite's amber, the style sheet with `apply()`, `action_pill()`, `primary_button()`, `link()`, `caption_link()` and the choice box's arrow, `arrow-down.svg`. Its `THEME` is a black design with silver text. The managers pass it to `create_app()`. `BAD` is orange, in place of red. `state_symbol()` and `about_symbol()` make the round symbols |
| `picture_dialog` | `PictureDialog`, a picture of what a window shows, with Save, Copy and Share, and the Close symbol of `full` where it has no title bar. Share writes it to the app's own folder, `share_folder()`, and shows it in File Explorer |
| `symbols` | The drawn signs of the title row's round symbols. Its `RoundSymbol` is core's with a drawing in place of a letter. `ring()` comes from `theme`. It gives the ring `#333333` in a dark theme. A light theme keeps its edge. `StateSymbol` has the `set_status()` of `StatusText`. Its sign's color shows the state. `StateInfo` is such a symbol too. A click on it opens the state's words, so a header holds no words beside the name. `InfoSymbol` is core's `InfoButton` with its text framed in silver. The drawings are `install`, `gamepad`, `monitor`, `drive`, `clipboard`, `chip`, `board`, `check`, `gear`, `camera`, `globe` and `steam` |
| `nexus` | The development apps' design, with the theme `NEXUS`. It keeps its own red, `RED`, and filled info and refresh symbols. It also holds their header, `header()`, which shows the checkout's last commit and its time in place of a version |

Each app has **its own copy of core**. `tools/stage_app.py` copies `bc250_core/` next to the package of every app that
imports it. So each release runs on the core that its tests ran with. The development apps import it from the
checkout.

### Tests

```bash
cd core && QT_QPA_PLATFORM=offscreen python -m pytest -q tests
```
