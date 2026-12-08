<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-image-multiple-outline:</span>

# Covers from SteamGridDB

The game managers put your games in Steam, so they start from there, also from Steam's Big Picture Mode. Steam shows
every game with four pictures:

| Picture | Where Steam shows it |
|---|---|
| Cover (600 × 900) | the tiles in the library, and in Recent Games all but the first |
| Wide picture (920 × 430) | the first tile in Recent Games, the game you played last |
| Banner | across the top of the game's page |
| Logo | on the banner |

A game rarely brings these itself, so the managers draw them. With a SteamGridDB API key they take them from
[SteamGridDB](https://www.steamgriddb.com) instead. That is a site where players share artwork for Steam.

| Managers | What comes from SteamGridDB |
|---|---|
| shadPS4, KytyPS5, RPCS3, Vita3K, PPSSPP | The cover. The banner, the wide picture and the logo stay the game's own pictures. |
| PCSX2, Xenia | All four. Their games bring no pictures, so the app draws them from its own icon and the game's title. |

## The key

The key is free. To get one:

1. Sign in on [SteamGridDB](https://www.steamgriddb.com) and open **Preferences** in your account.
2. Click the **API** tab at the top.
3. On the API page, click **Generate API Key**.
4. Copy the key.

When you are signed in, the API page is also at
[steamgriddb.com/profile/preferences/api](https://www.steamgriddb.com/profile/preferences/api).

In any of these managers, press **Steam artwork…** and paste the key. One key serves the whole suite, so the other
managers use it too. The app keeps it in `%APPDATA%\bc250-windows-suite\steamgriddb-key`, in your own profile. The
key goes only to SteamGridDB. Leave the field empty to look nothing up.

## How a game is looked up

The next **Update Steam** looks up each checked game by its title. It leaves out tags from a file name, such as
`(USA)` or `[!]`. It takes the game with exactly that name. Without one, it takes the first game SteamGridDB finds.
Of each picture it takes the one with the highest score. It leaves out pictures marked as adult, humor or epilepsy.
A picture SteamGridDB does not have stays drawn.

SteamGridDB's pictures are made by its users. Many redraw the game's art in Steam's style. Few look like the box of
the console version, and a smaller game may have none. A game may get another game's pictures. That happens when its
title is not its name, or when it shares its name with another game.

## Your own pictures

The app looks up a game once and keeps what it found in its `covers` folder. That folder is
`%LOCALAPPDATA%\bc250-windows-suite\<app>\covers`, where `<app>` is the manager's ID, such as `win-shadps4`. A later
change to Steam takes the same pictures, also offline.

The files are named like Steam's own. The name starts with the game's ID, which is its title ID or serial as the
app's list shows it. The ending says which picture it is:

| Picture | Ending | Example |
|---|---|---|
| Cover | `p` | `CUSA01234p.png` |
| Wide picture | none | `CUSA01234.png` |
| Banner | `_hero` | `CUSA01234_hero.png` |
| Logo | `_logo` | `CUSA01234_logo.png` |

To use a picture of your own, such as a box scan, put it there under that name, in place of the one there. The next
change to Steam takes it. A game without an ID is kept under a name made from its title.

A picture you choose in Steam's own settings is replaced by the next **Update Steam**. Those settings are on the
game's page, under the gear, **Properties**, **Customization**.

To look a game up again, delete its `<ID>.done` file in the `covers` folder.
