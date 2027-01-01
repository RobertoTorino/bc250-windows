<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-record-rec:</span>

# Recording and screenshots

The game managers record a video of the game you play, with its sound. They also take screenshots of it. You do this
with five keys, which work while the app's window is closed too. An open app window takes memory that the game needs, so
close it before you play.

The keys are the same for every manager:

- Win shadPS4 Manager
- Win RPCS3 Manager
- Win PCSX2 Manager
- Win PPSSPP Manager
- Win Vita3K Manager
- Win Xenia Manager
- Win KytyPS5 Manager

[Win Game Loader](loader.md) has the same keys for a game that it starts itself, such as a GOG game or a program you
added. For a game of an emulator, the emulator's manager handles the keys.

Each manager names the keys in its window. Look for **Recording** and **Screenshot** under the installed version. In Win
shadPS4 Manager, the info symbol shows them.

## What you need

Recording and screenshots need **ffmpeg**. Install it with `winget install --id Gyan.FFmpeg`. The managers use the
`ffmpeg` they find on the PATH. Without it, a notice says so when you start a recording or take a screenshot.

## Record a game

| Key | What it does |
|---|---|
| **Alt+F8** | Starts a recording at 30 frames a second |
| **Alt+F9** | Starts a recording at 60 frames a second |
| **Alt+F10** | Stops the recording and saves the video |

A notice over the game tells you that the recording started. After **Alt+F10**, another one says where the video is.

The video goes to your **Videos** folder, where Windows keeps it. Its name is the game's title, the date and the
time, such as `Halo 3 01-12-2026 01.41.07.mkv`. Each recording gets a file of its own.

Keep these things in mind:

- The video shows the inside of the game's window, at the window's size.
- The mouse pointer is never in the video.
- The sound is what your default sound output plays. Another program's sound is in the video too.
- The recording stops by itself when the game ends, and the manager saves the video.
- A recording at 60 frames a second takes about twice the processor time.
- The keys cannot record a minimized game window. The notice then says that the window was not found.
- One recording runs at a time. When you press **Alt+F8** again, a notice says where the running one goes.

Start the game with **Start game** in its manager. In Win shadPS4 Manager the button is **Start**.
[Win Game Loader](loader.md) starts PS5, PS4, PS3, PS2, PSP, PS Vita and XBOX 360 games too. A shortcut in Steam that
a manager made earlier also works. Each of these ways uses the manager's **play mode**, the part that runs the game and
holds the keys.

The keys do not work in a game that you open from the emulator's own window. For a GOG game or a program you added, Win
Game Loader holds the keys itself.

## Take a screenshot

**Alt+F11** saves a picture of the game you play. It works with or without a recording. A notice over the game says
where the picture is.

The picture is a PNG file in your **Pictures** folder. Its name is the game's title, the date and the time, such as
`Halo 3 01-12-2026 01.41.07.png`.

The picture shows the inside of the game's window, at the window's size. The mouse pointer is never in it.

### A burst

**Alt+F7** saves ten pictures in a row, three a second. Their names are like a screenshot's, with 01 to 10 at the end.
An example is `Halo 3 01-12-2026 01.41.07 01.png`.

No notice tells you that the burst started, because it would be in the pictures. After the last picture, a notice says
how many the manager saved. One burst runs at a time.

## The keys and other programs

The manager holds the keys only while a game runs. They are free again when the game ends.

F7 to F11 without Alt stay the game's and the emulator's own keys.

When another program already holds a key, that program keeps it. The manager's log then says which key does nothing.
You cannot change the keys.

## How it works

The play mode starts every game of a manager. It does so whether you use the manager, Win Game Loader or an earlier
Steam shortcut. While the game runs, the play mode holds Alt+F7 to Alt+F11 with Windows' `RegisterHotKey`. That needs
no administrator.

The manager finds the emulator's window by the emulator's process, never by a name. It takes the emulator's largest
window, on any screen.

The title comes from the game itself, as the manager shows it in its list of games. A game without a title gets the name
of its file or folder.

A recording must not take the graphics card's memory, which the game needs. So `ffmpeg` runs in this way:

- It reads the picture from the screen with `gdigrab`, at the window's place. That copies the picture with the
  processor.
- It encodes the video on the processor with `libx264`, preset `ultrafast`, with four threads.
- It encodes at quality 18 (`-crf 18`). A lower number gives a sharper and larger video.
- It writes the colors as BT.709 and labels the video with that, so a player shows the game's colors.
- It writes a Matroska file (`.mkv`). You can still play such a file when something cuts the recording off.

The sound comes from Windows' own loopback, a copy of what the default sound output plays. The manager hands it to
`ffmpeg` through a named pipe. When the manager cannot read the sound output, the video has no sound. The notice then
says so.

The recording runs inside the play mode, so it ends with the game. **Alt+F10** asks `ffmpeg` to close the file. When
that takes longer than 10 seconds, the manager ends `ffmpeg`.

A video that ends this way has no length stored in it. The manager then repairs it. It copies the video into a new
file with `ffmpeg`, without encoding it again. The copy has its length and takes the video's place.

Another program or Windows can also end `ffmpeg` during a recording. The notice then says that the recording was cut off
and names the video. The manager repairs that video in the same way.

A screenshot is one frame that `ffmpeg` reads from the same place. For a burst, one `ffmpeg` saves ten frames, three a
second. It runs beside the game, so the game does not wait for it.

Without `gdigrab`, `ffmpeg` cannot record or take a screenshot. The notice then says to install a full build of
`ffmpeg`.

## What goes where

| What | Where |
|---|---|
| Your recordings | Your **Videos** folder, where Windows keeps it |
| Your screenshots | Your **Pictures** folder, where Windows keeps it |
| What `ffmpeg` said during the last recording | `recording.log` beside the manager's log, in `%LOCALAPPDATA%\bc250-windows-suite\<app>` |
| A line for each start, stop and screenshot | The manager's log, in the same folder |
