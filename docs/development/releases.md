<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-tag-outline:</span>

# Releases

The **Nexus Release Tool** makes a release of the suite with one action, **Start new release**. NRT is its short
name. Its window walks you through the release, step by step. The release does these things:

- It writes the versions, the CHANGELOG entries, the pins and the portal bump.
- It commits and pushes them.
- It starts the release on GitHub.
- It runs the device test on a board.

The tool commits and pushes when you press a step's pill. It can also start a release by itself, when CI passes
while its window is open. Step 5 of [the release](#the-release) says how to turn that off.

The tool lives in `dev/nrt/` in the repository, and edits the checkout it lives in. So the portal does not offer it.
The tool is never released and has no version. The header names the checkout's last commit and its time instead.

[apps.toml and releases](../portal.md#appstoml-and-releases) says what a release involves, step by step.

## Start it

Start it from the repository's root in PowerShell, with the checkout's venv (`.venv-windows`).
[Set up and test](index.md#set-up-and-test) says how to make the venv.

```powershell
dev\nrt\run.ps1                             # open it
dev\nrt\run.ps1 --list                      # the same overview in the terminal
powershell -ExecutionPolicy Bypass -File dev\nrt\install.ps1                       # Start-menu entry and Desktop shortcut
powershell -ExecutionPolicy Bypass -File dev\nrt\install.ps1 --uninstall --purge   # remove them and the settings
```

The installer takes the options of every development app's installer. The
[Development Board](dashboard.md#the-other-development-apps) lists them.

NRT needs Git for Windows. Its commands run in Git Bash, which NRT finds through `git --exec-path`. In those
commands, `python3` is NRT's own Python.

## The release

You make a release of the suite on the tool's first tab, the release tab. It takes one action, **Start new
release**. That action writes everything a release needs:

- the versions
- the CHANGELOG entries
- the pins
- the portal's version

So you never apply, pin or bump anything by hand.

The tab **Contents** lists what the release holds:

- each app that ships something new since its last release
- the portal
- core, when it changed since its last version

Some parts changed only in their version and their "Release x.y.z." entry since their last tag. Retract's
"Withdrawn:" entry counts the same way. Such a part ships nothing new and is not in the release.

The version offered first follows the CHANGELOG entries since the last tag:

- `Breaking.` makes a major version.
- `Added.` makes a minor version.
- `Fixed.` makes a patch version.

[Semantic versioning](architecture.md#versions-changelogs-and-releases) has the rules. Type another version to
override the one offered. The portal's version says **auto**. The tool works that version out when it writes the
release. The version is at least what the app releases need. You can type it too.

The release tab holds the release's steps as numbered pills, in rows of five. They are in the order you do them.
No pill has number 13, so the last two are 14 and 15:

- **1.** Git pull
- **2.** Commit
- **3.** Push
- **4.** CI passes
- **5.** Run CI again
- **6.** Start release
- **7.** Stop run
- **8.** Resume run
- **9.** Device test
- **10.** Publish
- **11.** Not OK
- **12.** Finishing
- **14.** Finished
- **15.** Pull

**CI passes**, **Finishing** and **Finished** are boxes with nothing to press:

- The box **CI passes** is lit while the release waits for GitHub's CI.
- The box **Finishing** is lit while the release waits for GitHub's last runs.
- The box **Finished** is gray as long as anything runs on GitHub. The whole box turns green when the release is out
  and nothing runs anymore. After Publish it stays gray for a minute, because GitHub starts its last runs a moment
  later.

The left edge of a pill says where its step stands:

- The step you do now has an orange edge, and its pill is lit.
- A step that is done has a green edge.
- A step that failed has a red edge.
- The step that runs now is blue all over. It can run here or on GitHub. Only one step is blue at a time.
- While GitHub makes the release, **Start release** is the blue one.
- A step that waits for you is not blue. Finished stays gray until it turns green.

Hover over a pill to read its step's line. The line says what there is to do. While a command runs, the line says
what runs. For example, **Push them** first brings in the commits from GitHub, then pushes. The step is done when its
command ends. The command's output is on the Commands tab. Only a lit pill does anything. So you never need a command
or another tab.

The round **i** at the right end of the header explains the release tab. The tabs **Contents**, **Retract app** and
**Remove suite** have their own round **i** in their first row. Click it to read the whole explanation.

The numbered list below follows the release's ten steps. The step **CI passes** is the box of that name. The step
**Finishing** is the box of that name too, and **Finished** follows it.

1. **Get up to date** (**git pull**): you need this step only when this checkout lacks commits that GitHub has.
   They come from a push from the other machine.
2. **Commit your changes** (**Commit**): the pill's caption counts the files that changed. The step stages every
   change and new file. It commits them after the version and manifest checks. Every commit gets the message
   *see changelog*. Before the checks, the **Commands** tab lists the wiki's sections to read again
   (`tools/check_wiki.py`). That list never stops the commit.

    The manifest check needs a portal bump when `apps.toml` changed since the last portal release. An example is an
    app that was added, removed or withdrawn, or a pin that moved. The step then asks first. It offers the higher of
    two versions:

    - the version the release would suggest, where the portal's CHANGELOG entries count and a Breaking entry makes
      it major
    - the least version the check accepts

    Answer Yes, and the step writes the version with its CHANGELOG entry, then commits. Answer No, and it commits
    nothing.
3. **Push them** (**Push**): GitHub can have commits that this checkout lacks, such as the last release's `Pin ...`
   commit. They first come in under your commits (`git pull --rebase --autostash`). Then `git push` runs.

    CI's jobs run on GitHub only, in the next step. To run them on this computer first, run `tools/ci-local.sh`
    yourself before Push.

    Sometimes GitHub's servers fail during the push. Git then shows a line such as
    `! [remote rejected] main -> main (fatal error in commit_refs_rules)`. The step then says the fault is GitHub's.
    [githubstatus.com](https://www.githubstatus.com) may report it only minutes later. Wait a few minutes, then push
    again. When GitHub refuses the push for another reason, the step shows GitHub's reason.
4. **CI passes:** the step waits until GitHub's CI (`ci.yml`) passed on that commit. The box's caption says where
   that CI stands. When CI failed, the step's line says so. When a test failed, fix it, then commit and push again.

    Sometimes the trouble is GitHub's own, such as an error of its servers or a job that never started.
    [githubstatus.com](https://www.githubstatus.com) says when Actions have a problem. Then press **Run CI again**. It
    starts the failed jobs again on the same commit. After that, the pill stays off for those runs until GitHub shows
    them running again. When a run fails again, you can start it again.
5. **Start new release** (**Start release**): check the versions on the Contents tab, then press the pill. An orange
   banner above the pills can ask you to do something else first.

    **Record new video** shows when the wiki's Portal Tour is older than the portal, its window or its tiles. This
    step waits until you have recorded the video. Press **Record** on the banner to run
    `tools/record-tour.sh --wiki-only`. The recording takes a few minutes, and its output is on the Commands tab. It
    writes the wiki's copy and its poster, and nothing in your Videos folder. The tour's voice needs Nexus TTS's
    speech engine. The banner's place stays empty while there is none, so the pills never move.

    **Release the website**, a second orange banner beside it, shows while the suite's website is behind this
    checkout. Hover over it to read why. The release does not wait for it. Publish the website with
    [Nexus Website](dashboard.md#website), then press **Refresh**. The banner counts the files to publish only once
    you chose the website's folder there.

    The release can start by itself, without the pill and its question. It does so when CI passes on the commit while
    the tool's window is open and waits for it. So check the versions on the Contents tab before then. A window opened
    on a commit whose CI passed earlier starts nothing by itself. Then press the pill. To turn starting by itself off,
    set `release/autostart=false` in the tool's settings.

    The step writes the release:

    - the versions and their copies
    - the `Release x.y.z.` entries
    - the new tags in `portal/apps.toml`
    - the portal's version and its entry

    It commits the release, pushes it and starts `.github/workflows/release.yml` on that commit. If the push stops,
    fix what it says. The pill's caption then reads **Push and start**.

    The step fetches GitHub's tags and `main` first, for three reasons:

    - GitHub tags the portal when you publish it.
    - The tool reads the last release of each part from the tags.
    - A release ends with a `Pin ...` commit on `main`.

    Your commits go on top of what came in. Then the tool reads the versions again.

    When that fetch fails, the message gives git's own words. A tag here can point to another commit than GitHub's
    tag. Git then refuses to move it with "would clobber existing tag". The message names the tag and the two
    commands that drop it and fetch again. GitHub's tag is the one the release was published from.

    The question before the step writes shows the version of each app and of core as it will be. Each version comes
    from the part's CHANGELOG entries since its last tag, as on the Contents tab. So you bump nothing by hand. The
    portal shows **auto** there, unless you typed its version. Type another version on the Contents tab only to
    override it.
6. **The release on GitHub:** `release.yml` starts at once on the release commit. That commit only writes the
   release. So the CI that passed on your commit in step 4 counts for it, and CI does not have to run again first
   ([below](#the-releases-on-github)). The run does these things:

    - It builds the new app releases side by side and publishes them.
    - It writes their checksums into `apps.toml` in a commit *Pin ...* on top of yours.
    - It builds the portal from that commit as a **draft**.

    A draft has no tag yet, so no installed portal sees it. The **GitHub build** pill opens the run on GitHub.

    A run that ends badly gives a notification and lights **Resume run**. Resume run skips what is out already and
    makes the draft anew. It also pins the apps that a run before published but did not pin. **Stop run** stops a run
    that must not go on. Stopping is safe until the portal is published.

    Sometimes the code must change for the run to pass, for example when CI failed on the release commit. Never start
    a new release then, because the release is written and pushed already. Fix the code. The steps then light
    **Commit your changes**, **Push them** and **CI passes** for the fix. The caption of **Resume run** then reads
    **Start again on this commit**. It runs the release as it is written, on the fix's commit.
7. **Device test,** on a BC-250: this step tests the draft portal with `tools\check-release.ps1 draft`. It does these
   things:

    - It downloads the draft portal with `gh`, because a draft needs the sign-in.
    - It checks the portal against its `SHA256SUMS`.
    - It installs the portal and starts it.

    Test it as a user would. Work that you push in the meantime does not end the release. An example is a fix for
    something the device test showed. Device test and Publish go off while you have work to commit or push. They light
    again for the draft after the push.
8. **Publish** when it works: the draft becomes a release, which makes its portal tag. It becomes GitHub's
   **Latest** release. The installed portals offer it from then on. The same command fetches the new tag and pulls
   in the release's `Pin ...` commit. So the step is done as soon as the command ends, and you press Publish once.

    A portal looks for a newer release only when it starts. So a portal that was open during the device test does not
    show the release just published. Close it and start it again.

    **Not OK** leaves the draft unpublished. The Device test pill gets a red edge, and its line says what comes next.
    Fix what the test showed. The steps start again from **Commit your changes**, then **Push them**, **CI passes**
    and **Start new release**. Start new release builds the portal anew. A portal that was never published keeps its
    version. The run skips the apps that are out already. **Device test** and **Publish** stay lit until you change a
    file, in case you pressed Not OK by mistake.
9. **Finishing**: there is nothing to press. Publish starts more runs on GitHub, for the wiki and for the portal's
   tag. The step waits until they all finished. Its line names the ones still running, and the box's caption counts
   them. **Finished** turns green after that. **Pull** of the next step stays off until then.
10. **Bring in the pin commit** (**Pull**): this is the last step. The *Pin ...* commit is on main, and Publish
    pulled it in already. So you seldom have to press Pull. It lights only when the commit is still missing here, for
    example after a release published outside the tool. It waits until GitHub runs nothing more. After the pull, its
    line reads *The release is out and pulled in. Ready.* Every pill then has a green edge, and **Finished** is green
    all over.

Three boxes in the header, after its pills, say how long a release takes. They are **Previous release**, **Current
release** and the **Deviation** between the two. A box writes a time short, such as *7m 03s*.

- **Previous release** is the last release that went out before the one you are making. The box shows the time that
  the tool measured for it. For a release the tool did not time, it shows GitHub's own time. That is its CI before
  Start and its release run. The box's tooltip says which time it is.
- **Current release** is the release you are making. Its time starts with the first step you press: Commit, Push
  or Start new release. Until then, the box shows a dash. Recording the portal video does not start the time. The
  time stands still during the device test only, until you press Publish. Every other wait counts, on this computer's
  clock.

    The time ends when the tool sees **Finished**. Then GitHub runs nothing more for the release, and the `Pin ...`
    commit is pulled in. The tool must be open to see the end. Otherwise, the release ends when you open it again.
    When you close the tool during a release and open it again, the time goes on.

    A fix after CI failed, or after **Not OK**, stays part of the release. A push can hold nothing to release, such as
    a change of a development app. Its time ends when GitHub runs nothing more for it. The tool does not compare it.
- **Deviation** compares the current release with the previous one, only when the tool measured both. GitHub's own
  time leaves out this computer and the waiting, so the box shows a dash then. When the current release takes over 2
  minutes longer, an orange banner shows it too. The banner can show while you still make the release. Any other
  deviation shows only in its box, once the release has ended, also at 0 or less. The limit is `DEVIATION_LIMIT` in
  `dev/nrt/nexus_release_tool/flow.py`.

You can start the same run by hand, without the tool. This starts it on the newest pushed commit:

```bash
gh workflow run release.yml --ref main -f commit="$(git rev-parse origin/main)"
```

A run started again skips what is already published.

You can also push a tag by hand with `tools/tag-release.sh` (below). Such a tag is `win-<app>-v<x.y.z>` or
`win-portal-v<x.y.z>`. It releases that one app or portal, and publishes it at once.

The portal tag that Publish makes starts `release.yml` too, as any pushed tag does. That run sees that the release is
published already and ends at once. The tool's steps follow only the run on main, never one on a tag.

## The window

The window has these tabs:

- **Nexus release**, the steps above
- **Contents**, what the release holds
- **Retract app**, a withdrawal ([below](#withdrawing-a-release))
- **Remove suite**, which removes the suite from this board
- **Commands**, a command line with the output of the steps

**Remove suite** opens a PowerShell window that lists what of the suite is installed on the board
(`tools\check-release.ps1 status`). It also says whether a test put it there. Then it removes every app and the
portal, each with its own installer (`tools\check-release.ps1 remove`). It asks for no password. The apps' shared
cache of upstream versions goes too. Settings, history and results stay.

To leave nothing of the suite, check **Also remove settings, history and results** beside the button
(`tools\check-release.ps1 remove --purge`). Then those go too, with the theme, which the apps share.

**Device test** and the other tests of `tools\check-release.ps1` clean up after themselves. What they do depends on
the board:

- On a board without the suite, the test marks what it installs as a test's. It removes that again when the portal
  closes. That covers the portal and the apps installed during the test.
- On a board that had the suite installed, the test first saves the installed portal. It puts that portal back when
  the tested portal closes. It removes the apps installed during the test. It installs the board's Board Test and
  Quickfix again from the releases it saved. An app updated during the test stays updated.

`--keep` keeps what a test installed. When a test was cut short, `tools\check-release.ps1 restore` puts the saved
install back by hand.

**Commands** shows what a step writes. These steps write there:

- the release
- Retract
- Test withdrawal
- Remove suite

Each step's output comes under a line that names the step. The commands' output is on the same tab. A step that writes
its log opens Commands, except Remove suite and **Not OK**. Open the step's tab again to go on. The steps' logs also
go into the day's command log (below).

**The command line** in **Commands** runs a command in the checkout. So you need no separate terminal for the
commands the steps show. Type a command and press Enter. Its output appears above the line as it runs.

- The menu **Commands** lists the commands the last step showed, one per line. Only Retract shows commands. Pick one
  to put it on the line, then check it and press Enter.
- Up and Down bring back earlier commands, also from earlier sessions.
- **Stop** or Ctrl+C interrupts a command, along with anything it started in the background.
- `clear` or **Clear** empties the output.

Each command runs with `bash -lc` in the folder the last `cd` left. Variables you set do not carry over to the next
command. A command cannot read input, so nothing can ask you something:

- git does not prompt for a password.
- git opens no editor, so commit with `-m`.
- git pages nothing.

For a command that must ask, use a terminal. `check-release.ps1` keeps the portal running until you close it. The
command line cannot wait for that. So when you run the script from the line, it opens in a PowerShell window by
itself, and the output says so.

A command can change the checkout, such as a commit, a push or a tag. After it, the window reads the checkout again, as
**Refresh** does.

The tool also keeps every command in a file of the day,
`%LOCALAPPDATA%\bc250-windows-suite\nexus-release-tool\commands\commands-<YYYY-MM-DD>.log`. The file holds the
command, its whole output and its exit code. So you can read again afterward what a step said. You can also send the
file along when a step went wrong. **Commit** deletes these files first, so the log starts with the release you are
making.

An error in the tool itself does not close it, also not in the middle of a release. A box names the error, and the
window stays open. The details go to the tool's own log,
`%LOCALAPPDATA%\bc250-windows-suite\nexus-release-tool\nexus-release-tool.log`.

The **GitHub build** pill in the header shows whether GitHub built your last push. It covers every workflow run on that
commit, such as CI, Release and Wiki, tags included. It reads the newest 30 runs of the repository. A release of many
apps starts many runs. So when all 30 belong to your commit, it reads the rest of that commit's runs too. That way the
older CI runs count. It shows these states:

- **Building** while a run runs
- **Passed** or **Failed** after that
- **Building** right after a push, until GitHub has started the runs of that commit

In that last state, the line under the pills says that it waits for GitHub. The runs GitHub lists then are those of
the commit before.

Hover over the pill to see each run. Click it to open the run that failed, or still runs, on GitHub. GitHub may cancel
a run because a later run of the same workflow on the same commit took its place. That is no failure, and the tooltip
says **replaced by a later run**.

The pill looks at GitHub at these times:

- every 5 seconds while a build runs, so Start new release starts soon after CI passed
- every 10 seconds after a push, until GitHub has started its runs, a few seconds after the push
- every 10 seconds for a minute after Publish
- every 5 minutes otherwise

**Refresh** looks at once. When the window opens, its pill reads *Reading…* until the tool has read the checkout. That
takes a few seconds, and you can press no step before it is done. After a click, the pill reads *Refreshing…* while it
reads the checkout and GitHub's runs. That takes a second or two. Then it reads *Refreshed* with the time.

When a run that the tool saw running finishes, a desktop notification says whether it passed. The pill needs no GitHub
token. Answers that did not change do not count against GitHub's limit of 60 requests an hour.

The **ticker** is the box under the release tab's pills, over the tab's whole width. It says where the runs of
that push stand. So you need not open GitHub to follow a build. It shows these things:

- the commit and its message
- each run on a line of its own, with where it stands
- the time since a run started, while it is still going
- under a run that is going or failed, each of its jobs, with the step it is at
- for a run that passed, that it passed

The dot is blue while something runs. It is red when a run failed and green when all passed. A line wraps when it
is longer than the box is wide, so its end is always visible. When there are more lines than the box is high, they
scroll inside it.

You can copy the text. Select it with the mouse and press Ctrl+C, or right-click it and choose **Copy**. While text
is selected, the box does not refresh. Click in the text to end the selection. The **GitHub build** pill in the
header opens the run that is going or failed.

While a run has failed, **Run again** at the right of the ticker starts that run's failed jobs again on the same commit.
It runs `gh run rerun <id> --failed` in the Commands tab.

The ticker reads the jobs only with a gh login (`gh auth login`). With one, it reads them every 10 seconds while a run
goes. Without one, it shows the runs only. So the 60 requests an hour stay for the **GitHub build** pill.

The **GitHub status** pill in the header says whether GitHub itself works, as
[githubstatus.com](https://www.githubstatus.com/) reports it. The pill's left edge is green while every part of GitHub
is up. It is red while the page reports a problem:

- an open incident
- an incident GitHub is still monitoring after the page says All Systems Operational again
- a part such as Actions or Pages that works badly or is down

A build that waits in *queued* for long is often such a problem. Hover over the pill to see the incident and the parts
affected. Click it to open the status page. It looks every 5 minutes, and **Refresh** looks at once.

The **Claude today** pill says how many tokens Claude Code on this computer used since midnight. It reads them from
Claude Code's own transcripts in `~/.claude`, or in the folder `CLAUDE_CONFIG_DIR` names. Hover over it for these
numbers:

- the last 5 hours
- the input, output and cache tokens
- each model

Click it to open [Claude's usage page](https://claude.ai/settings/usage), which shows your plan's limits. Other
computers and claude.ai do not count. Without Claude Code, the pill does not show. It looks every 5 minutes, and
**Refresh** looks at once.

The notifications come from the Nexus Release Tool icon in the notification area. That icon appears with the first
notification and goes when the window closes. A click on the notification or the icon brings the window to the front.

A red line at the top of the window means that a release tag points at the wrong commit. That commit's `VERSION` is
not the tag's version, because the tag came before the commit with the version bump. `release.yml` cannot build it. To
fix it, follow these steps:

1. Delete the tag. The line shows how.
2. Commit and push the bump.
3. Tag again with `tools/tag-release.sh`.

`tools/tag-release.sh <tag> [...]` tags HEAD and pushes the tags. It refuses in these cases:

- HEAD does not hold each tag's version, because the bump is not committed yet.
- The tag's folder has uncommitted changes.
- HEAD is not pushed to `origin/main`.
- CI did not pass on HEAD.

For CI, it asks GitHub (`tools/ci_state.py`). While CI still runs, it waits, up to an hour.

A portal tag also needs the app releases it pins, because the portal's release needs them. The script refuses the tag
when one is missing. Each one must have its tag on GitHub and its sha256 in `apps.toml`. The sha256 comes from the
release's *Pin ...* commit, or from `tools/pin_app.py`.

A plain `git tag` tags whatever HEAD is at that moment. That can be the commit from before the bump, or one CI failed.
`release.yml` asks for CI too before it builds anything. A tag on a commit CI did not pass gives no release. After the
check, `release.yml` builds and publishes the release without an approval on GitHub. [GitHub
settings](github-settings.md#environments) says more. `tools/tag-release.sh --help` prints its usage.

`dev\nrt\run.ps1 --list` lists every app with its version, its last tag and its pin, without Qt.

## Withdrawing a release

Withdraw a release that nobody must use anymore. The reason can be privacy, security or any other problem. The
release stays on GitHub, which keeps its history. But nothing installs it anymore. These are the steps:

1. In Nexus Release Tool, open the tab **Retract app**. Choose the app's pinned release, write why, and press
   **Retract**. This adds `withdrawn = "<reason>"` to its entry in `portal/apps.toml`. It also adds a CHANGELOG
   entry to the app. **Take back** removes it again.
2. Press **Test withdrawal** on the same tab, on a BC-250 with the app installed. It starts the portal from the
   checkout (`check-release.ps1 local`). The portal must say that the app is not available anymore. It
   must remove the app. Its tile must then show **App not available**.
3. Mark the release on GitHub with the command that the **Commands** tab shows:
   `gh release edit <tag> --prerelease --title "Withdrawn: <tag>" --notes "..."`. Every update check skips a
   pre-release, so no app offers it.
4. Release the portal on the release tab, from **Commit your changes**. The commit asks for the portal bump the
   withdrawal needs, at least a minor version. **Start new release** then releases the portal, and not the
   withdrawn app. The portal's CHANGELOG entry names the withdrawal. A portal that updates to it removes the
   app. The tooltip of its update banner says so beforehand ("withdraws ...").

Board Test and Quickfix are always installed, so they cannot be withdrawn.

## Checking a release

You can build a release's tag yourself and compare it with the release `tools/build_release.py` built. Build it on
Windows, because PyInstaller builds for the system it runs on. Compare the unpacked files, not the checksum of the
`.zip`. Run these lines in Git Bash:

```bash
mkdir -p /tmp/src && git archive <tag> | tar -x -C /tmp/src
SOURCE_DATE_EPOCH=$(git log -1 --format=%ct <tag>) .venv-windows/Scripts/python.exe /tmp/src/tools/build_release.py <tag> /tmp/local
curl -LO https://github.com/RobertoTorino/bc250-windows/releases/download/<tag>/<tag>.zip
mkdir -p /tmp/a /tmp/b && unzip -q <tag>.zip -d /tmp/a && unzip -q /tmp/local/<tag>.zip -d /tmp/b
diff -r /tmp/a /tmp/b
```

A portal tag also needs the releases of Board Test and Quickfix. Download each `<tag>.zip` with its `SHA256SUMS`
into a folder of its own under one folder. Add `--bundle` with that folder to the build line.

An app's release also has `<tag>-small.zip` and its checksum in `small.sha256`. The portal downloads the small zip
for an update. The workflow pins its checksum as `small_sha256`. The build stops when the small zip is over the limit
`SMALL_LIMIT` in `tools/build_release.py`. Then a package's files are in it, and every update would be slow.

The checksum pinned in `apps.toml` is always the one of the published release. That is also why the release tests
pin their own local builds instead of the published ones.

## The releases on GitHub

Each release's title names the suite and the app. It comes from the portal's name and `apps.toml`, and
`tools/build_release.py` writes it. Examples are *BC250 Windows Suite: Portal 12.0.0* and *BC250 Windows Suite:
Win Xenia Manager 0.11.0*. The tags start with the suite's prefix, `win-` (`TAG_PREFIX`). They are
`win-<app>-v<x.y.z>` and `win-portal-v<x.y.z>`.

The release workflow (**Release**, `release.yml`) builds and publishes a release. It starts in one of these ways:

- on a release commit, by **Start new release**
- by `gh workflow run`, above
- by a tag pushed by hand

Every push to a branch and every pull request starts **CI** (`ci.yml`). A tag starts none. On the Actions page, a
push's commit message is the title of its run.

A release builds only a commit that CI passed (`tools/ci_state.py`). The release commit is the exception, which
saves a second CI run on the same code. The exception holds only for a commit that changes nothing but what a release
writes (`tools/release_commit.py`):

- `VERSION` files and their copies
- `Release x.y.z.` and `Version x.y.z.` entries on top of the CHANGELOGs
- the `tag`, `sha256` and `small_sha256` lines of `apps.toml`
- our own crate's version in a `Cargo.lock`, but no dependency's

Then the CI that passed on its parent counts for it (`ci_state.py --release-commit`). The parent is the commit you
pushed before Start new release. Any other change in the release commit makes the release wait for CI on that commit
itself. A line of code or a file added is such a change. The release also waits when CI failed on the parent. The
release commit may fix what failed there, such as a version that CI wanted higher. So its own CI decides. While
the exception holds, CI still runs on the release commit, but nothing waits for it.

The portal's part downloads the checksums of the app releases the run just made. GitHub can miss a release for a
short while after it was made. The run tries six times, 10 seconds apart. After that, it stops and names the
release it did not find.

GitHub's **Latest** release is the newest portal. The workflow publishes the app releases with `--latest=false`, so they
are never Latest. The portal becomes Latest when it goes out. **Publish** does that for a draft, and `release.yml`
does it for a portal tag pushed by hand. The READMEs and this wiki link to `/releases/latest` for the download. So
that link always opens the newest portal. Installed portals and apps do not use it. They find their releases by
their tag prefix (`win-portal-v`, `win-<app>-v`). They read GitHub's release list page by page, with the newest
first, until a page holds the prefix.
