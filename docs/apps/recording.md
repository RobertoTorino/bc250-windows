<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-record-rec:</span>

# Recording and screenshots

The game managers record the game that runs to a video, with its sound. They also save a screenshot of it. Five keys
do it, also while the app's window is closed. An open app window takes memory that the game needs. Close it before
you play.

The keys are the same for every manager:

- Win shadPS4 Manager
- Win RPCS3 Manager
- Win PCSX2 Manager
- Win PPSSPP Manager
- Win Vita3K Manager
- Win Xenia Manager
- Win KytyPS5 Manager

[Win Game Loader](loader.md) holds the same keys for a game that it starts itself, such as a GOG game or a program you
added.

A key goes to the app that started the game. **Recording** and **Screenshot** under the installed version in each
manager name the keys.

## What you need

Recording and screenshots need **ffmpeg**. Install it with `winget install --id Gyan.FFmpeg`. The managers use the
`ffmpeg` they find on the PATH. Without it, the keys say so.

## Record a game

| Key | What it does |
|---|---|
| **Alt+F8** | Starts a recording at 30 frames a second |
| **Alt+F9** | Starts a recording at 60 frames a second |
| **Alt+F10** | Stops the recording and saves the video |

A notice over the game says that the recording started, and where the video was saved.

The video goes to your **Videos** folder, where Windows keeps it. Its name is the game's title, the date and the
time, such as `Halo 3 01-12-2026 01.41.07.mkv`. Each recording gets a file of its own.

Keep these things in mind:

- The video shows the inside of the game's window, at the window's size.
- The mouse pointer is never in the video.
- The sound is what your default sound output plays, so another program's sound is in the video too.
- The recording stops by itself when the game ends, and the video is saved.
- A recording at 60 frames a second takes about twice the processor time.
- A minimized game window cannot be recorded. The notice says that the window was not found.
- One recording runs at a time. A second Alt+F8 says where the running one goes.

Start the game from Steam or with **Start game** in its manager. [Win Game Loader](loader.md)
starts PS5, PS4, PS3, PS2, PSP, PS Vita and XBOX 360 games too. In Win shadPS4 Manager the button is **Start**. All of these use the manager's
play mode, which holds the keys. A game that the emulator opened from its own window cannot be recorded. For a GOG
game or a program you added, Win Game Loader holds the keys itself.

## Take a screenshot

**Alt+F11** saves a picture of the game that runs. It works with or without a recording. A notice over the game says
where the picture was saved.

The picture goes to your **Pictures** folder as a PNG file. Its name is the game's title, the date and the time,
such as `Halo 3 01-12-2026 01.41.07.png`.

The picture shows the inside of the game's window, at the window's size. The mouse pointer is never in it.

### A burst

**Alt+F7** saves ten pictures in a row, three a second. Their names are a screenshot's with 01 to 10 after it, such as
`Halo 3 01-12-2026 01.41.07 01.png`. Nothing is shown over the game while the burst runs, so no notice is in the
pictures. A notice says how many pictures were saved when the last one is there. One burst runs at a time.

## The keys and other programs

The keys are held only while a game runs. They are free again when the game ends.

F7 to F11 without Alt stay the game's and the emulator's own keys.

A key that another program holds already stays with that program. The manager's log then says which key does
nothing. The keys cannot be changed.

## How it works

The play mode starts every game of a manager, from its Steam shortcut and from the manager itself. While the game runs,
it holds Alt+F7 to Alt+F11 with Windows' `RegisterHotKey`. That needs no administrator.

The manager finds the emulator's window by the emulator's process, never by a name. It takes the largest window of
the emulator, on any monitor.

The title comes from the game itself, as the manager shows it under **Your games**. Without one, it is the name of
the game's file or folder.

A recording must not take the graphics card's memory, which the game needs. So `ffmpeg` runs in this way:

- It reads the picture from the screen with `gdigrab`, at the window's place. That copies the picture with the
  processor.
- It encodes the video on the processor with `libx264`, preset `ultrafast`, with four threads.
- It encodes at quality 18 (`-crf 18`). A lower number gives a sharper and larger video.
- It writes the colors as BT.709 and labels the video with that, so a player shows the game's colors.
- It writes a Matroska file (`.mkv`), which stays playable when the recording is cut off.

The sound comes from Windows' own loopback of the default sound output. The manager hands it to `ffmpeg` through a
named pipe. When the sound output cannot be read, the video has no sound, and the notice says so.

The recording runs inside the play mode, so it ends with the game. **Alt+F10** asks `ffmpeg` to close the file. When
that takes longer than 10 seconds, the manager ends `ffmpeg`. A video that was cut off so has no length in it. The
manager then copies it into a new file with `ffmpeg`, without encoding it again. The copy has its length and takes
the video's place.

Another program or Windows can also end `ffmpeg` during a recording. The notice then says that the recording was cut off
and names the video. The manager repairs that video in the same way.

A screenshot is one frame that `ffmpeg` reads from the same place, saved as a PNG file. A burst is one `ffmpeg` that
saves ten frames, three a second. It runs beside the game, so the game does not wait for it.

Without `gdigrab`, `ffmpeg` cannot record. The notice then says to install a full build of `ffmpeg`.

## What goes where

| What | Where |
|---|---|
| Your recordings | Your **Videos** folder, where Windows keeps it |
| Your screenshots | Your **Pictures** folder, where Windows keeps it |
| What `ffmpeg` said during the last recording | `recording.log` beside the manager's log, in `%LOCALAPPDATA%\bc250-windows-suite\<app>` |
| A line for each start, stop and screenshot | The manager's log, in the same folder |
