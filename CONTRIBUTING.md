<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Contributing

Bug reports, ideas and pull requests are welcome. Report security problems privately, as the
[security policy](docs/SECURITY.md) says. Do not report them in an issue or a pull request.

## Licenses

Each app keeps its own `LICENSE`. What you contribute to a folder is under that folder's license:

- GPL-3.0-or-later: the suite, the portal, `core/`, `tools/` and most apps
- AGPL-3.0-or-later: Win PS Remote Play (`apps/consoles`), whose ported protocol code is AGPL-3.0-only

Icons and sounds are under the license of the folder they are in, the same as the code.

Contribute only what you may license that way. That is your own work, or work under a compatible license. For work
under a compatible license, name its source and license in the pull request. Say so when you made something with
generative AI tools.

## Icons

Every app in a category has the same icon. The file `icons/categories.toml` names each app's category.

To add or change an icon:

1. Put the new icon in `icons/<category>/`.
2. Run `.venv-windows/Scripts/python.exe tools/sync_icons.py`. It writes the copies that the apps, the portal and the
   wiki use.

**Convert icons** in Nexus Dashboard for Windows does the same from a window. The wiki's
[Architecture and consistency](docs/development/architecture.md#icons) page describes the icons. It also says how to
build a new app.

## Before a pull request

- Add a CHANGELOG entry. A change to one app goes in that app's own CHANGELOG. A change to the whole suite goes in
  the root `CHANGELOG`. An entry has these parts:
    1. A `Changelog: DD-MM-YYYY HH:MM:SS` line, in Europe/Amsterdam time
    2. A blank line
    3. Plain sentences that start with `Breaking.`, `Added.` or `Fixed.`
- Leave `VERSION` files and `portal/apps.toml` as they are. Versions and releases are the maintainer's.
- Run the checks CI runs: `tools/ci-local.sh`, or at least `./test.sh`. `tools/ci-local.sh` skips the
  job that builds the wiki, because that job needs Ubuntu.
