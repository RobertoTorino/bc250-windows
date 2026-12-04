<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-code-braces:</span>

# Development

This chapter helps you work on the suite. It shows how the repository is laid out, and how to set it up and test
it. It also says how the wiki's pictures and tours are made, and how the versions and releases fit together.

You find the rest here:

- [Architecture and consistency](architecture.md) says how every app is built, and how to add one.
- [Dashboard](dashboard.md) describes the development apps, from Nexus Dashboard for Windows to Nexus Dependencies for Windows.
- [Releases](releases.md) says how a release is made and published. [Portal](../portal.md#appstoml-and-releases)
  gives the steps.
- The [GitHub settings](github-settings.md) page covers the repository's settings on GitHub and Dependabot's pull requests.
- [The development machine](#the-development-machine) lists the tools a Bazzite machine needs to work on the suite.
  It also says how they stay up to date.

## Layout

The repository is the suite. Paths in this wiki start at the root of the repository.

```
portal/                       the portal: app, apps.toml (the pinned app releases), its tests and install.sh
apps/<name>/                  one folder per app, each with its own VERSION, CHANGELOG, LICENSE and .gitignore
core/bc250_core/              the shared Python package the apps bundle at release time (see bc250_core below)
tools/                        release and CI (build_release, stage_app, check_versions, check_manifest, pin_app,
                              tag-release.sh, ci_state, ci_matrix, check-release.sh, ci-local.sh), all_tests, new_app,
                              sync_icons (the category icons), check_upstream, the screenshot and tour scripts,
                              mkdocs/ (the wiki's hooks and design panel), tests/ and installer-tests/
dev/<name>/                   the development apps, run from the checkout and never released: dev/dash/ is Nexus
                              Dashboard (the door to the others), dev/nrt/ Nexus Release Tool,
                              dev/itests/ Nexus Installer Tests, dev/sounds/ Nexus Sound Lab,
                              dev/deps/ Nexus Dependencies for Windows, dev/text/ Nexus TTS, dev/studio/ Nexus Remix Studio,
                              dev/garbage/ Nexus Garbage Remover, dev/flight/ Nexus Flight Recorder,
                              dev/textcheck/ Nexus Text Check for Windows
docs/ mkdocs.yml              this wiki (MkDocs Material)
icons/                        the category icons
DESIGN.md design/colors/      every color of the suite and its samples (tools/make_design.py writes them)
install.sh                    the portal's installer for a checkout
test.sh                       runs every test folder (core, tools, dev/, the portal and the apps)
SYSTEM                        the system the suite is made for: windows
TAG_PREFIX                    the prefix of every release tag: win-
.github/workflows/            ci.yml (every check), release.yml (a release), docs.yml (the wiki on GitHub Pages),
                              upstream.yml (the weekly upstream check)
```

## Set up and test

The tools the machine needs are in [The development machine](#the-development-machine).

```bash
python3 -m venv .venv-linux && .venv-linux/bin/python -m pip install -r requirements-dev.txt

./test.sh                                   # every test folder, offscreen
python3 tools/check_versions.py             # hard-coded versions = VERSION
mkdocs build --strict                       # the wiki
```

You work on the suite and test it on Bazzite.

### CI on your own machine

GitHub runs `ci.yml` on every push and pull request. It runs these checks:

- the versions and the portal's manifest
- the pytest matrix, for core, tools, every `dev/` app, the portal and every app
- the native Rust job for PS Remote Play
- the shell checks, with `bash -n`, shellcheck, line endings, exec bits, the four files of every folder and
  workflows only at the root
- the installer tests
- the Windows job, on GitHub's Windows runner
- the wiki build

The Windows job runs the tests of core, the portal, Nexus Dashboard and Nexus Sound Lab on Windows. It runs the
PowerShell installer tests, `tools/installer-tests/*.ps1`. It builds the portal's zip and installs it with
`portal.ps1`. It runs when a push changes one of those folders or `tools/`. `tools/ci-local.sh` skips it.

A release waits for CI. A commit that CI did not pass gets no release.

A push runs only the jobs for what it changed. The first job, `plan`, runs `tools/ci_matrix.py plan`. It compares
the push with the commit before it, and names the jobs to run:

| What changed | What runs |
|---|---|
| A file of a folder with `tests/`, such as an app, the portal or a `dev/` app | That folder's tests |
| Anything | The tests of `tools`, which hold the repository's rules, the versions and the shell checks |
| `portal/apps.toml` or `icons/categories.toml` | Also, the tests of every folder whose tests read that file |
| An app, a `dev/` app, the portal or a tool | The installer tests that name it, side by side |
| Anything but Python code | Also, the wiki build |
| `core`, a workflow, `tools/ci_matrix.py`, an action or a script the jobs run (`.github/actions/`, `tools/ci-apt.sh`, `tools/ci-qt-libs.sh`, `tools/ci-font.sh`), `requirements-dev.txt` | Every job |
| The local CI (`tools/ci_local.py`, `tools/ci-local.sh`, `tools/ci-local/`) | The same as any tool. No job on GitHub runs it |

Every job also runs in these cases:

- every Monday
- when you click **Run workflow** on the CI workflow's page on GitHub
- when the commit before the push is not known, as on a new branch or after a forced push

CI reads the pytest matrix and the installer tests from the folders. So a new app needs no edit to a workflow. Its
folder, its installer test and its `install.sh` are in CI at once.

The page [All tests](all-tests.md) shows every test, with what it checks and the time it took. It also lists the
installer tests. `tools/all_tests.py` writes that page (`ALL-TESTS.md` at the root) from the tests themselves:

```bash
python3 tools/all_tests.py            # the list as the tests are now; the times stay as they were
python3 tools/all_tests.py --run      # run every test folder first, for each test's cases and time
python3 tools/all_tests.py --check    # is the list what the tests are? (a test of tools asks this in CI)
```

Nexus Release Tool's **Commit** runs the first form before it adds the changes. So the list keeps up with the
tests by itself. When you work by hand, run it after you add, rename or remove a test. Otherwise, CI fails.

`./test.sh` runs every test folder in one venv that holds everything, on whatever Python your system has. GitHub's
CI runs each job on Python 3.12, with only that job's own requirements. So a test can pass here and still fail
there. It may use a Python 3.13 function, or a package only the full venv has. `tools/ci-local.sh` runs the jobs of
`ci.yml` the way GitHub does, in a container. It uses podman, which Bazzite has, or docker:

```bash
tools/ci-local.sh                            # the jobs of what changed since origin/main, under a minute
tools/ci-local.sh --all                      # every job, about two minutes once the image is built
tools/ci-local.sh shell pytest/tools         # some jobs; a matrix job by its value, pytest for all of them
tools/ci-local.sh --list                     # the jobs
```

It reads the jobs from the workflow itself. It runs the plan job as GitHub does, against what differs from
`origin/main`. So it runs the same jobs the push will, and a new app needs no change.
Each job's line shows when the job ends, with the seconds it ran.

The first run builds the image from `tools/ci-local/Containerfile`. The image holds Python 3.12 and the packages
GitHub's runner has. It is kept in `~/.cache/bc250-windows-ci-local`, with the venvs and the logs.

It works on a copy of the checkout with every change staged, as the commit will have it. The copy has the name of
the checkout, as GitHub's copy has the name of the repository.

The installers job gets a copy of its own, made before any job starts. The other jobs write in their copy while they
run, such as pytest's cache in an app's folder. An installer copies an app's folder with tar, which stops when the
folder changes during the copy. On GitHub each job has its own checkout as well.

One run goes at a time on a computer, because two runs would share the venvs and the logs. A second run says that
another run is going, and waits until it ends. That holds for a run from a terminal and for Nexus Release Tool's
Push.

Within a run, several jobs go at a time. Their number is half the cores. It is lower when the free memory is short,
with one job per 1.5 GB. It is never under two. You can set the number yourself with `--workers N`. A job that
compiles, such as `native` with cargo, is the exception. It runs after the others, alone, since its compilers need
the computer's memory for themselves.

The push commands Nexus Release Tool shows run it first (`tools/ci-local.sh && git push`). So nothing is pushed when
a job fails.

Before each run, `tools/clean_caches.py` removes what earlier runs and tests left on the computer:

- a venv unused by any run for a week
- the files pytest kept in `/tmp` from runs a day ago or longer
- an AI assistant's scratch folders in `/tmp` that did not change for six hours
- container images without a name

`/tmp` is kept in memory on Bazzite, so what stays there takes memory from the tests.
`python3 tools/clean_caches.py --dry-run` only says what would go. It reports the system's crash dumps once they pass
1 GB. It also shows the command that removes them, which takes sudo. `./test.sh` keeps no files of a test that
passed.

### Keeping the wiki accurate

Two checks keep the wiki in step with the code. The first fails on a name the wiki gives that is gone. The second
tells you which sections to read again after a change.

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
python3 tools/check_wiki.py --base origin/main                 # what changed since origin/main, with the work tree
python3 tools/check_wiki.py --base <commit> --head <commit>    # between two commits
```

The list never fails a run. Nexus Release Tool's **Commit your changes** step shows it first on the **Commands** tab.

### Line endings and file names

- **Line endings:** `.gitattributes` makes every text file LF in the repository and in the working tree. Scripts,
  units and `.desktop` files reach the board with LF. CI rejects CRLF.
- **Executable bit:** when a script lost its executable bit, run `tools/fix-modes.sh` after `git add`. It marks every
  `.sh` as executable in the index. CI fails when a script is missing the bit.
- **Venv:** one venv in the checkout, `.venv-linux/`, ignored by git.
- **File names:** Linux and GitHub are case-sensitive. Keep links and asset names in exactly the case of the file.

## The development machine

This part says what a Bazzite machine needs to work on the suite, and how it stays up to date. The checks before a
push are in [CI on your own machine](#ci-on-your-own-machine).

### Tools

A tool the work needs more than once is installed for good. It is not run once in a container. The prerequisites
belong on every development machine. The optional tools belong on the machine that does that work.

#### Prerequisites

`./test.sh` and `tools/ci-local.sh` need these:

| Tool | What uses it | How to get it |
|---|---|---|
| Git | everything | comes with Bazzite |
| Python 3.11 or newer | the venv and every tool in `tools/` | comes with Bazzite as `python3`, without PyQt6 |
| The development venv | `./test.sh`, `mkdocs` and the tools, with pytest, PyQt6, MkDocs Material and Pillow | `.venv-linux/`, see [Set up and test](#set-up-and-test) |
| Homebrew | installs the tools below | comes with Bazzite |
| podman | `tools/ci-local.sh` runs CI's jobs in a container, and the text check runs LanguageTool in one | comes with Bazzite |
| shellcheck | the shell checks of CI | `brew install shellcheck` |
| fakeroot | the installer tests in `tools/installer-tests/` | `brew install fakeroot` |
| zip, tar, sha256sum | `tools/build_release.py` | come with Bazzite |

#### Optional

Each one serves one tool or one kind of work. Without it, that tool does not run, or its test skips.

| Tool | What uses it | How to get it |
|---|---|---|
| Vale | the text check, `tools/text_check.py`, for style and readability | `brew install vale` |
| Node.js | the design panel's test, `tools/tests/test_design_panel.py` | `brew install node` |
| GitHub CLI (`gh`) | runs and releases from a terminal, and Nexus Release Tool's sign-in | `brew install gh` |
| actionlint | a changed workflow in `.github/workflows/`, checked before the push with `actionlint` at the root | `brew install actionlint` |
| GNU patch (`patch`) | `tools/check_upstream.py` tries the ACE Queues patch on Mesa's newest release, and its test skips without it | `brew install gpatch` |
| mawk | Board Test's `tests/test_awk.py`, which runs each awk program under gawk and mawk, the awk of Debian and Ubuntu | `brew install mawk` |
| PowerShell (`pwsh`) | checks that the `.ps1` scripts parse before the push. They run on Windows only | `brew install powershell` |
| ffmpeg | the video tours, `tools/record-tour.sh` and `tools/record-app-tour.sh` | comes with Bazzite |
| Nexus TTS's speech engine | the voice of the Portal Tour, `tools/record-tour.sh` | **Set up the speech engine** in [Nexus TTS](dashboard.md#nexus-tts). It needs uv (`brew install uv`) or a Python from 3.10 to 3.13 |
| Rust, maturin, nasm and the libva headers | BC-250 PS Remote Play's native core, for `cargo test` or `maturin build` on the machine itself | rustup from [rustup.rs](https://rustup.rs), `brew install nasm`, and maturin with pip in the venv |
| notify-send | the hourly notifications of Nexus Dependencies and Nexus Garbage Remover | comes with Bazzite |
| setools (`sesearch`, `seinfo`) | reading the SELinux policy on the board, such as which label a file needs | in a distrobox, see below |

The container of `tools/ci-local.sh` has Rust, maturin, nasm and the libva headers, so a CI run needs none of
them on the machine.

`setools-console` is a Fedora package that Homebrew does not have. A distrobox keeps it off the image, without
`rpm-ostree install` or a restart. It puts the two commands in `~/.local/bin`:

```bash
distrobox create --name nexus-tools --image registry.fedoraproject.org/fedora-toolbox:44 --yes
distrobox enter nexus-tools -- sudo dnf -y install setools-console
distrobox enter nexus-tools -- distrobox-export --bin /usr/bin/sesearch --export-path ~/.local/bin
distrobox enter nexus-tools -- distrobox-export --bin /usr/bin/seinfo --export-path ~/.local/bin
```

Inside the distrobox, the board's own files are under `/run/host`, so give the policy by that path:
`sesearch -A -s unconfined_service_t -c system -p module_load /run/host/etc/selinux/targeted/policy/policy.35`.
`distrobox rm nexus-tools` removes it again.

Homebrew installs to `/home/linuxbrew/.linuxbrew/bin`. A shell that is not interactive, such as a timer or an IDE's
terminal, may need it on `PATH`.

### Staying up to date

Bazzite keeps itself current. Its updater, `uupd.timer`, runs every day at 04:00, or at the next boot when the
machine was off. It updates the image, the Flatpaks and Homebrew's packages. `ujust update` runs the same now. A new
image takes effect after a restart. The venv is pip's and the Rust toolchain is rustup's, so nothing updates those
for you.

[Nexus Dependencies](dashboard.md#deps) shows every source with a newer version at once: Bazzite's image, the Flatpaks,
Homebrew's packages, the Rust toolchain, the packages of `.venv-linux` and Prime95's mprime in `~/mprime`.
**Update** on a card installs that source's updates after it shows the command and asks. Its hourly notification
says when something is newer.

Nexus Dependencies upgrades the venv's packages within what `requirements-dev.txt` allows. The venv's `python` links to Bazzite's
`/usr/bin/python3`, so a Bazzite image with a newer Python leaves the venv without its packages. Nexus Dependencies says so,
and **Update** installs `requirements-dev.txt` for the new Python.

### Starting the previous Bazzite version once

A Bazzite update keeps the version before it on the drive. Starting that version once shows whether a problem came
with the update, such as with its kernel. `rpm-ostree status` lists both versions, and a dot marks the running one.

GRUB is the program that starts Bazzite. Its menu shows for one second, with the new version first and the previous
one second. `grub2-reboot` chooses an entry for the next start only. Bazzite's `/boot/grub2/grub.cfg` never reads
that choice, so the command alone changes nothing. It does read `/boot/grub2/custom.cfg`. Write the missing step
there once, when the file does not exist yet:

```bash
sudo tee /boot/grub2/custom.cfg > /dev/null <<'EOF'
# Start the entry that grub2-reboot chose, once.
if [ "${next_entry}" ]; then
  set default="${next_entry}"
  set next_entry=
  save_env next_entry
fi
EOF
sudo grub2-script-check /boot/grub2/custom.cfg
```

Then choose the previous version and restart:

```bash
sudo grub2-reboot 1
systemctl reboot
```

Entry `1` is the previous version and entry `0` is the new one. After the restart, `uname -r` shows the kernel of
the previous version. The start after that one uses the new version again. `custom.cfg` can stay. It does nothing
until `grub2-reboot` runs again.

Each Bazzite version keeps its own `/etc`. A change made there while the previous version runs is missing in the
new version. Make it again after the next start.

### Keeping it clean

[Nexus Garbage Remover](dashboard.md#garbage-remover) shows what can go from the machine. It lists crash dumps, Steam's
crash reports, the Trash and caches that fill up. It deletes what you check, after it asks. Its hourly notification says
when there is 1 GB or more. Our tools' own leftovers go by themselves. `tools/clean_caches.py` removes them before
every local CI run.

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
- the development apps
- the apps' own colors

Each color shows a sample from `design/colors/`. `tools/make_design.py` writes DESIGN.md and the samples from the
listing in the script. To change a color, change the listing and run the script. Never edit DESIGN.md itself.
DESIGN.md also lists every icon of the suite and where it is used. `tools/design_icons.py` reads that part from the
repository.

```bash
python3 tools/make_design.py            # write DESIGN.md and its samples
python3 tools/make_design.py --check    # only say what is out of date (tools/tests runs it)
```

The check also compares the wiki's stylesheet, `docs/stylesheets/suite.css`, with its listing. A color added to the
stylesheet goes into the listing too, with what it is for.

## The wiki's pictures and tours

To preview the wiki locally, run `mkdocs serve` from the repository root with the development venv active,
then open <http://127.0.0.1:8000/bc250-windows/>. Stop the server with Ctrl+C.

`.github/workflows/docs.yml` builds the wiki from `main` on every push. It publishes the wiki on GitHub Pages at
<https://robertotorino.github.io/bc250-windows/>. The Install page links to the portal's release and names its
archive. Both come from the tag of the newest published portal release (`tools/mkdocs/hooks.py`). So publishing a
portal release builds the wiki again. GitHub Pages deploys from `main` only, and a release's run belongs to its tag.
That run starts the workflow on `main` and builds nothing itself. So the Actions list shows two Wiki runs for a
release. To start it by hand, run `gh workflow run docs.yml --ref main`.

The picture of the portal on the home page (`docs/images/home/portal.webp`) is taken from the portal itself.
`tools/portal_screenshot.py` opens the portal's window offscreen and saves it. It uses this checkout's `apps.toml`
and icons, in a home folder of its own. The window shows a fixed demo state, with one update and the Sustainable tab
open. The wiki's workflow runs the script before every build. So the published picture always shows the portal as
it is on main. Run it yourself to see the same picture in `mkdocs serve`:

```bash
python tools/portal_screenshot.py          # from the venv; --out FILE to save it elsewhere
```

The video tours are made the same way, frame by frame from the real windows, offscreen. You make them from a
terminal as below, or from [Nexus Dashboard for Windows](dashboard.md#video-tours).

`tools/record-tour.sh` records the portal's tour, about four minutes long. It opens as the portal does:

1. The title card shows in silence.
2. The intro plays with its own sound.
3. The welcome plays after the intro.
4. The music starts when the welcome has ended and fades out over the last two seconds.

The music is `tools/sounds/the_quiet_engine_remix.ogg`, made with generative AI tools. `--no-music` leaves it out.

A voice reads every caption out. Nexus TTS's speech engine makes it, in its default voice. Set the engine up once in
[Nexus TTS](dashboard.md#nexus-tts) with **Set up the speech engine**. The music plays quietly under the voice. A
caption stays on screen until the voice has spoken it. The tour spells a few words another way for the voice, so it
says them right. The list is `SPOKEN` in `tools/tour_frames.py`. With `--no-voice` the tour has no voice. The music
then plays at full volume. Without the voice, a caption stays until there was time to read it.

`tools/record-tour.sh --wiki` also writes these files:

- the copy on the [Portal Tour](../portal-tour.md) page, `docs/videos/portal-tour.mp4`, at 1280 × 720 and about 12 MB
- its poster
- a fingerprint of the portal it was recorded from, `tools/portal-tour.stamp`

The fingerprint covers the portal's code and pictures and the tour's script. It also covers the names, categories
and marks of the portal's tiles in `portal/apps.toml`. It leaves out their tags and checksums.

The video shows no version number, so a release does not make it out of date. While it is out of date,
[Nexus Release Tool](releases.md) shows an orange banner with **Record new video now**. Its Start new release waits
for the new video. When the portal changed since, the checks fail until you record the tour again with `--wiki`.
From a terminal, `python3 tools/portal_tour.py --check` says so. The option `--stamp` marks the video as current
for a change that does not show in it. A change the wiki describes goes into its [Portal](../portal.md) page in the same change.

The video itself goes to `~/Videos`, outside the repository, at 1920 × 1080. For YouTube, record it at 4K.
`--size 2160p` renders the same tour at 3840 × 2160 into `~/Videos/bc250-portal-tour-v<portal version>-2160p.mp4`.
It draws the window at 240 % instead of 120 %, so the text stays crisp. That takes about four times as long. YouTube shows a 4K upload far sharper than a 1080p one, since it gives it a better codec and
more bits. `--size 1440p` is the step between. The wiki's copy is the same whatever the size.

`tools/record-app-tour.sh` records one app's tour, about 40 seconds long. It uses the same script for every app.
Music plays under it and fades out over the last two seconds. The music is `tools/sounds/the_quiet_engine.mp3`, made
with generative AI tools:

```bash
tools/record-app-tour.sh fan                          # ~/Videos/bc250-fan-tour-v<version>.mp4
tools/record-app-tour.sh cec cec.mp4 --seconds 30     # another file, another length
tools/record-app-tour.sh fan --no-music               # without sound; --music FILE for another track
tools/record-app-tour.sh fan --size 2160p             # at 4K for YouTube: ...-tour-v<version>-2160p.mp4
```

The app starts from the checkout in a home folder of its own. The tour points at the controls of its header, with
their tooltips as captions, and opens its tabs or pages. It presses no buttons, and nothing runs as root. What the
app reads from the board is real, so watch the video before you publish it.

The controller beside the board on the home page changes with every portal release, in the order of
`docs/images/home/controllers/controllers.toml`. To add one, put its picture in that folder. Make it a WebP of
1295 × 1600 with a transparent background, like the others. Then add it at the end of the list with its alt text.

## Where things are installed

- **Root-owned `/opt`:** Board Test (`check`), cores, acpi, mesh and ace. Their scripts run as root, and a
  normal user cannot change code that sudo runs.
- **The suite's own folders:** the portal, and each app's settings, logs and results. The portal's program is in
  `%LOCALAPPDATA%\bc250-windows-suite\portal\app`. What it remembers is beside it, in
  `%LOCALAPPDATA%\bc250-windows-suite\portal`. An app's own data is in `%LOCALAPPDATA%\bc250-windows-suite\<app id>`,
  from core's `app_data()`. Settings are `.ini` files in `%APPDATA%\bc250-windows-suite`. Nothing goes in the
  registry.
- **`bc250_core` per app:** each app's release carries the `bc250_core` it was tested with, next to its own code.
  Apps with different release tags never share a core version they were not tested with.

[Portal](../portal.md#install) has the full table.

## Versions and tags

`core/`, `portal/` and every app have a `VERSION` file. It is the single source of the version. Some versions are
also written in a script or package (`VERSION="…"`, `__version__ = "…"`, pyproject `version`). They must match it,
and CI checks that with `tools/check_versions.py`. Everything started at 0.1.0 with the suite. The development apps
in `dev/` have no version. They are never released. Their header shows the checkout's last commit and its time.

Each app is released on its own tag, `win-<app>-vX.Y.Z`. The release workflow builds
`<tag>.zip` and `SHA256SUMS`. The portal's tag is `win-portal-vX.Y.Z`. The portal pins one release of every app
in `portal/apps.toml`. When that file changed since the last portal release, the portal's version bump must be at
least as large as the largest app bump. The release steps are in [Portal](../portal.md#appstoml-and-releases).

See [The releases on GitHub](releases.md#the-releases-on-github) for how the releases are titled on GitHub. That section also
says why GitHub's **Latest** release is always the newest portal.

### Upstream releases an app pins or follows

`tools/check_upstream.py` compares what the apps pin or follow with their upstreams. Each one is described below.
The tool exits with 0 when every one is in step, 1 when one moved and 2 when one could not be checked. The Upstream
workflow (`.github/workflows/upstream.yml`) runs it every Monday. You can also start the workflow by hand.

What moved goes into the open **Upstream review** issue. When none is open, the workflow opens a new one. Otherwise,
it updates the list in the open issue and adds a comment. That notifies everyone who watches the repository. The
workflow never closes the issue. Close it once every item on it is handled on `main`. If you close it sooner, next Monday's
run opens a new issue for the items left. **Close issues** in [Nexus Dashboard for Windows](dashboard.md#close-issues)
closes it. A command with a gh login does it too:

```bash
gh issue list                                                  # the open issues, with their numbers
gh issue close <number> --comment "The new pin is on main."   # close one, saying how it was handled
```

The run fails only when an upstream could not be checked. A moved pin means a new version of the app is due, with
the new pin tried on the board first.

```bash
python3 tools/check_upstream.py            # all of them
```

An app that pins an upstream gets its check in `CHECKS` in `tools/check_upstream.py`.

## bc250_core

`core/` holds the code the suite's apps share. Nothing in it imports an app. Each app passes its constants to core
as its `AppInfo`.

| Module | What it holds | Merged from |
|---|---|---|
| `appinfo` | `AppInfo`, with the ID, name, version, logo, tag prefix and settings names |
| `theme` | The suite's theme, with `THEMES`, `theme_name()`, `save_theme_name()`, `apply_theme()`, `surface_style()` and `muted()`. It also holds `STATE_COLORS`, the bundled Inter font, `header_font()` and `HOVER_STYLESHEET`. It is self-contained, so an app not on core carries a copy | all six GUIs |
| `text` | `fmt()` (`%1` placeholders), `fill()` (`{name}` placeholders), `plain_tooltip()`, `window_title()` | governor, upscaler |
| `widgets` | `AppHeader` (the window header), `StatusPill`, `StatusText`, `MetricBox`, `Pill`, `same_width()`, `RefreshButton`, `ClickableLogo`, `Terminal`, `TextDialog`, `RoundedToolTip`, `WheelGuard`, `show_tooltip()`, `page_header()`, `hint_label()`, `accent_button()`, `set_button_active()`. `StatusText` is a state beside a title. With a name, it shows the name alone and a green or red dot, with the state in its tooltip. `Pill` is a `MetricBox` that is a button | governor + helixsr's Wayland tooltip + board-test's manual tooltips |
| `app` | `create_app()` / `run_app()` / `exec_app()`, which set the names, Fusion with the theme, the tooltip, the wheel guard, the icon and SIGTERM | the apps' `__main__` |
| `exit_keys` | `install(app)` lets Escape and a controller's B close the app's window. That works after a key the window takes for itself, and through its `closeEvent`. The controller, read with pygame-ce, works the app. The d-pad and the stick move the focus, and the A button presses. LB and RB change the tab. B is Escape for what has the focus. The touchpad moves a uinput mouse at the portal's **Touchpad** speed. The controller works only for the app that has had the focus for a moment. `install(app, controller=False)` gives Escape alone. The class attribute `exit_keys = False` is for a window that keeps every key. SDL's dummy drivers are in the environment only while SDL starts, so a program the app starts never gets them. It is self-contained, so an app not on core carries a copy |
| `card` | `CardWindow`, the template of a small window, with the header's two symbols and rows of five even places |
| `action_tab` | `ActionTab`, the last tab of a `QTabWidget` as a button, such as Start game in the game managers. A click acts, and the open page stays open |
| `log_page` | `LogPage`, the View logs tab of a game manager. Two radio buttons choose the app's log or `emulator.log` beside it, which the manager has the emulator write. Clear logs empties the log shown. `emulator_tail` ends the hint that names the emulator's log. `emulator_log` names the emulator's own log file, where it writes one elsewhere |
| `gamelog.sh` | The emulator log of a game manager's run wrapper. The wrapper sources it and ends with `gamelog_run`. It writes the game's build, board, game, controllers, displays and memory before the start. After the end it writes the exit code, the time the game ran and the system log's crashes. Every line has its time and a level. KytyPS5-Native's error report, from `--- Error ---` to its source line, is ERROR as a whole |
| `settings` | `open_settings(info)` at each app's existing file, geometry helpers, `SettingsStore` (typed defaults) | board-test's `AppSettings` |
| `help` | `HelpView`. The content stays in the app | upscaler |
| `updates` | `latest_release()`, `UpdateStatus` and `UpdateChecker`. `latest_release()` takes a tag prefix for the per-app tags. It follows GitHub's release pages from the newest one, until a page holds the prefix, since other releases can fill the first page. The class `UpdateChecker` runs any job off the GUI thread. A job that raises an error emits `failed`, and `failure_text` gives the line the window shows | upscaler + governor |
| `builds` | Several builds of an emulator side by side, for the game managers' version manager. Each build is in a folder of its own with a `build.json`. The file `current` names the one in use, and `program()` gives its program. The function `install()` checks a build against its SHA-256 and unpacks it. The SHA-256 is GitHub's digest or a pinned one. The function `tar_unpack()` unpacks a `.zip` or `.7z` with Windows' own `tar`. The function `tar_ready()` says why it cannot. The module also holds `use()`, `delete()`, `add_custom()`, `replaced()`, `github_builds()` and `github_latest()`. The last two give a repository's builds with GitHub's SHA-256 |
| `builds_dialog` | `BuildsDialog`, the version manager's window, and `fill_menu()`, the menu of a manager's version pill. The window's Installed column has Use, Delete and Add. Its Download column has Refresh and Download. The tested build is marked Tested. Add takes a program file. A manager passes `custom`, `custom_filter` and `add_custom` for another kind of file |
| `platform` | The XDG folders. Its functions are `xdg_open()`, `launch_in_terminal()`, `show_in_folder()` and `private()`. `launch_in_terminal()` takes an exit file the caller can watch. The function `private()` gives a path or a text with the home folder as `~`, never the user's name. `applog.setup(private=True)` applies it to every line of a log | the bisect GUIs' `terminal.py` |
| `steam` | Steam's folder and users, `installed()`, `with_steam_closed()`, `shortcuts.vdf` and the shortcuts' artwork in `grid/`. `find_steam()` gives the folder Steam's registry key names. `steam_running()` looks for `steam.exe` in Windows' list of processes. The function `shortcut_number()` gives a shortcut's number in Steam's file, and `play_url()` the address that starts it. `play()` starts a game by that address and waits until it runs. The function `signed_in()` says whether Steam runs and is signed in, from its registry key. `steam_environment()` gives the environment Steam starts with, without the SDL values of our controller readers. The registry is only read | consoles |
| `steam_art` | `draw_icon_art()`, which draws a shortcut's four pictures from an app's icon, in the icon's color | consoles |
| `processes` | The function `snapshot()` gives Windows' list of processes. The function `find(match)` gives a program's processes by its name. The function `end(pids)` ends them and every process under them. The game managers use it for Exit Xenia and the like. The function `start(command)` starts a game by itself, so it stays when the app closes. Its `cwd` is the folder the game starts in. It uses the standard library only |
| `play` | A game manager's play mode, which a game's Steam shortcut starts. The function `launcher()` gives the program and arguments of a shortcut. The function `run()` starts the emulator. It closes the game when View, LB and RB are held for two seconds. The function `missing()` says whether the game's file is gone |
| `notice` | `Banner`, a notice over a game in the suite's colors. The play mode shows it while it closes a game |
| `drives` | `removable_drives()` gives the drive letters Windows names removable. `game_folders()` gives an app's own game folders, in the user's folder and on those drives |
| `upstream` | `publish()` / `read_all()`, the updates outside the suite an app can install now, for the portal's tiles. It uses the standard library only. HelixSR carries a copy | new: helixsr, pcsx2, portal |
| `sensors` | `Sensors.read()`, `Reading`, `Fan`, `Rail`. `Sensors.read()` gives the board's live values from `/proc` and `/sys` without root. They are the CPU, GPU, the governor's range, VRAM, RAM, temperatures, network, disk and fans. They also include the CPU and GPU rails of the `bc250_vrm` module | System Overlay. BC-250 Screen Manager uses it too |
| `nexus` | The development apps' design, with the theme `NEXUS`. It also holds their header, `header()`, which shows the checkout's last commit and its time in place of a version |
| `wifi` | The Wi-Fi adapters and whether the running kernel has a driver and firmware for them, `report()`. It uses the standard library only. Run it with `python3 -m bc250_core.wifi` | new: check's test 53 |

Core is **bundled per app**. `tools/stage_app.py` copies `bc250_core/` next to the package of every app that
imports it. So each release runs on the core it was tested with. The development apps import it from the
checkout.

### Tests

```bash
cd core && QT_QPA_PLATFORM=offscreen python -m pytest -q tests
```
