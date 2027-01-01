<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win PlayStation Quiz](../assets/quiz/win-playstation-quiz.webp){ .app-logo }

# Win PlayStation Quiz

Win PlayStation Quiz is a PlayStation quiz on **Windows**. You play rounds of PlayStation questions against the
clock, in a category you choose. The app keeps your scores and the trophies of perfect rounds.

The app does not change how the board runs. It needs no administrator rights and writes nothing to the registry.

## What it needs

- Nothing else to install. The released program includes its own Python and Qt. Qt Multimedia, for the quiz music, is
  in it too.
- No network connection. The questions ship with the app.
- Steam, only if you want to start the app from Big Picture Mode. The app adds itself there as a non-Steam game.

## Install

Install it from the portal, on the **Gaming** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\quiz\run.ps1
```

A release of the app is `win-quiz-v<version>.zip`. Unpack it and run its `install.ps1` as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings and scores
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings and scores
```

`--uninstall` also keeps the app's log. `--purge` removes the log too.

It installs:

- `%LOCALAPPDATA%\bc250-windows-suite\win-playstation-quiz\app`: the program, `Win-PlayStation-Quiz.exe`.
- A Start-menu entry named Win PlayStation Quiz, in the BC250 Windows Suite folder, and a Desktop shortcut.

Install it again to update.

**Steam Big Picture Mode:** in the app, open the settings with ☰ and choose **Add to Steam**. It adds the app as a
non-Steam game for every Steam user on this computer, with artwork drawn from the app's icon. The app asks first. When
Steam runs, it closes while its shortcut file changes and starts again afterward. Once the app is in Steam, the
settings have **Remove from Steam** in its place. That takes it out again, artwork included. Add to Steam needs the
installed program. From a checkout, it works only when the app is installed too.

## Using it

The app opens full screen, on the **Quiz** page. The other page is **Scores**. LB and RB on a controller go from one to
the other.

The D-pad or the arrow keys move through the window. A or Enter chooses. ☰ opens the settings, with full screen, the
music, Steam and this page. The line above the keys says what counts at that moment.

B or Escape goes one step back:

- In a round, it goes back to the categories. You lose the round.
- On the Scores page, it goes back to the round that waits for you.
- Without a round, it closes the window.

### Quiz

Choose a category or **Quick quiz**. The categories are All, True or false, PS1 to PS5, PS Vita, PSP, Controller,
General, Dialogue and Apps. Each one shows how many questions it has. The quick quiz asks 6 questions and saves nothing.

A round starts with 42 seconds on the clock. A right answer adds 5 seconds and the question's points. A wrong answer
or **Skip** takes 5 seconds. The time turns orange when you have less than 10 seconds left. You can also answer with
the keys 1 to 4 on a keyboard.

After you answer, the right answer gets a green frame. If you chose a wrong one, yours gets an orange frame. The app
then also names the right answer, with an explanation if the question has one. The clock stops while the app shows
this.

The app never asks a question twice in one game.

**Pause** stops the clock and hides the question, until **Resume**. Opening the Scores page pauses the round too.
**Stop** goes back to the categories, and you lose the round.

The round ends when one of these happens:

- you have answered or skipped all its questions
- the clock runs out
- the category has no new questions left

The results show these:

- the score
- the right and wrong answers, with the share of right answers in percent
- the time left
- a short review of a complete round

From 50 % right, the review comes with a star:

- bronze from 50 %
- silver from 75 %
- gold from 95 %

The quick quiz gets no review. It gets a gold star when every answer is right.

A round with every answer right is a **Perfect round**. **Next round** then asks five questions more. You keep your
score and your time. Otherwise, **Retry** starts the category again from zero. The quick quiz always has **Retry**.
**Categories** lets you choose another category.

Every finished round adds a score to the Scores page. A perfect round adds a Perfect trophy. The quick quiz adds
nothing.

**Music** in the settings turns the music off and on, and the app keeps the choice. The music plays during a round
and while you see its results. It stops in a pause and on the Scores page.

### Scores

The page shows your best score, how many rounds you played and your trophies. The left list has the ten best rounds,
with their score, category, round and date. The right list has the trophies. The waste bin removes all scores and
trophies. It asks first.

## From a terminal

```powershell
& "$env:LOCALAPPDATA\bc250-windows-suite\win-playstation-quiz\app\Win-PlayStation-Quiz.exe"              # the window
& "$env:LOCALAPPDATA\bc250-windows-suite\win-playstation-quiz\app\Win-PlayStation-Quiz.exe" --version    # the app's and core's version
```

Only one copy of the app runs at a time. A second launch brings the open window to the front. The Start-menu entry, the
Desktop shortcut and the Steam shortcut all do this.

## Files

- `%LOCALAPPDATA%\bc250-windows-suite\win-playstation-quiz\scores.json`: the quiz scores and trophies.
- `%LOCALAPPDATA%\bc250-windows-suite\win-playstation-quiz\win-playstation-quiz.log`: the app's log.
- `%APPDATA%\bc250-windows-suite\win-playstation-quiz.ini`: full screen or not, and the music setting.
- Steam's `userdata\<user>\config\shortcuts.vdf` and `grid\` folder hold the non-Steam game and its artwork.
  They change only when you choose **Add to Steam** or **Remove from Steam**.

## Privacy

The app collects no personal data and sends none. It has no accounts, no analytics and no crash reporting. It
makes no network requests of its own. The wiki opens in your browser when you choose it in the settings or click its
link behind the info symbol. Your scores, trophies and settings stay in the files above. `--uninstall --purge` removes
them, and the log.

## When something does not work

- **No music:** the music needs an audio output. Make sure that **Music** has its check mark in the settings. The
  quiz plays the same without music.
- **"The program ... does not exist" from Add to Steam:** the app runs from a checkout and is not installed.
  Install it with `install.ps1` first, so Steam has a program to start.
- **"Steam did not close":** the app asked Steam to close for the change, and Steam did not close within 30
  seconds. Nothing changed. Close Steam yourself and try again.

## Development

The app follows the suite's [architecture](../development/architecture.md). These are its parts:

- the package `playstation_quiz/` at the app root, with the questions in `data/` and the music in `sounds/`
- `images/` with the icon, and `tests/`
- `install.ps1`, `run.ps1`, `VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore`

It runs on `bc250_core` for the full-screen window, the settings, the Steam shortcuts and the one-instance check. The
two pages are in `quiz_page.py` and `scores_page.py`, and the quiz's own parts of the window in `parts.py`. The quiz
engine (`quiz.py`) has no Qt in it, so its tests run without a display. The tests of the pages run offscreen.

```powershell
.venv-windows\Scripts\python.exe -m pytest apps\quiz\tests     # this app's tests only
```

**How the data got here.** This app is a port of an Android quiz, and the questions come from there. The Android app's
`questions.dat` was decrypted once and ships as plain JSON, in `data/questions.json`. The key was in the Android
repository, so the encryption protected nothing. Some true/false answers had an explanation after a colon. That
explanation now has its own field, `explanation`. The music is the Android app's `sea_breeze.ogg`.

**Security around the build.**

- The app runs as your own user. `install.ps1` refuses an administrator's window and installs only into your own
  folders.
- The app needs PyQt6 (`PyQt6>=6.11,<7`). To read a controller, it needs pygame-ce (`pygame-ce>=2.5,<3`). Each stays
  within one major version. The released program includes both, and the `bc250_core` it was tested with.
  [Nexus Dependencies](../development/dashboard.md#deps) lists the versions and their known vulnerabilities, from a
  checkout.
- The app writes Steam's shortcut file atomically, as a temporary file and then a rename, with Steam closed. It
  adds or removes only its own entry. The other shortcuts stay as they are.
- A release comes with `SHA256SUMS`. Check the download before you install it, as the suite's
  [security page](../SECURITY.md) describes.

## License

GPL-3.0-or-later. `bc250_core`'s bundled Inter font is under the SIL Open Font License.
