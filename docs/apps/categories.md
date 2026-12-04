<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-shape-outline:</span>

# App categories

An app's icon tells you what kind of app it is. Every app in the suite belongs to one of five categories. Every app
in a category has the same icon. The five categories are for these kinds of app:

- An app that keeps the board running well
- An app for graphics in games
- A system tool
- An app that manages a device, a connection, files or passwords
- An app for playing

## Why categories

- **You see at a glance what an app is for.** In the portal, the menu, on the Desktop and in Steam, the icon shows
  its kind before you read the name.
- **The suite looks like one suite.** Every app with a style of its own would look like a pile of separate tools.
  Five icons look like one family.
- **One place to change them.** The suite keeps each category's icon once, in `icons/<category>/`. A new app picks a
  category and gets its icon. A new icon for a category reaches every app in it. How that works is in
  [Architecture and consistency](../development/architecture.md#icons).

The categories are also the [portal's](../portal.md) categories. In the portal, an app's tile is under its category's
name.

## Legend

| Icon | Category | What it stands for |
|---|---|---|
| ![](../assets/categories/sustainable.webp){ .app-icon } | **Sustainable** | The board itself: test it, tune it, unlock it, cool it, and keep it running well for a long time. |
| ![](../assets/categories/graphics.webp){ .app-icon } | **Graphics** | Graphics features for games on the board's GPU. |
| ![](../assets/categories/system.webp){ .app-icon } | **System** | Handy tools around the board. |
| ![](../assets/categories/management.webp){ .app-icon } | **Management** | Manage what goes with the board. |
| ![](../assets/categories/gaming.webp){ .app-icon } | **Gaming** | Apps for playing games. |

## Apps by category

Every app with its icon and its category.

| App | Category |
|---|---|
| ![](../assets/apps/xenia.webp){ .app-icon } [Win Xenia Manager](xenia.md) | Gaming |
| ![](../assets/apps/shadps4.webp){ .app-icon } [Win shadPS4 Manager](shadps4.md) | Gaming |
