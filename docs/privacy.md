<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-eye-off-outline:</span>

# Privacy

The BC250 Windows Suite collects nothing about you. It has no accounts, statistics, analytics, crash reports or
advertising. We run no server that anything could go to. What the apps store stays on the board, in your home
folder. The list below names the few things that go over the network, with when and to whom.

Everything about the suite itself is public. The code, the plans and the issues are on
[GitHub](https://github.com/RobertoTorino/bc250-windows). Personal data is the exception. The apps keep it out of
what they show and save where they can.

## What goes over the network

Each request names the app and its version. It says nothing about you. The servers see your IP address, as any
website you open does.

**GitHub** (`github.com`, `api.github.com`, `raw.githubusercontent.com`) serves the releases:

- The [portal](portal.md) downloads the apps you install from the suite's releases. At start, it asks whether a
  newer portal release is out.

**PyPI and OSV.dev**: [Nexus Dependencies](development/dashboard.md#deps) is a development app that you run from a checkout
of the repository. It sends the names and versions of the Python packages in the apps' environments. It learns from
them whether newer versions or known vulnerabilities exist. The rest of its cards work like this:

- Its Bazzite card reads Bazzite's update state on the board itself and sends nothing.
- Its cards of the machine's updates, and its hourly reminder, ask each source's own tool what is newer. These
  tools are rpm-ostree, Flatpak, Homebrew, rustup and pip.
- Those tools talk to their own servers, as they do when you run them yourself.
- Its mprime card reads mersenne.org's download page.

Installing an app downloads its Python packages from PyPI.

**Only when you ask for it:**

- The [portal](portal.md) shows the weather in its status only for a place you choose on its Settings page. The
  name you search for goes to Open-Meteo (`geocoding-api.open-meteo.com`, `api.open-meteo.com`). After that, the
  place's coordinates go there every 30 minutes while the portal is not minimized. Open-Meteo needs no account.
  When you click the weather, Brave Browser opens the place's forecast at `wttr.in`. That sends the place's
  coordinates to wttr.in.

Links you click open in your browser, under that site's own privacy terms. Examples are a release page and the wiki.

## What stays on the board

Each app keeps its settings in `~/.config/<app>`. It keeps its data and logs in `~/.local/share/<app>`. Each chapter
has the exact list. The apps upload none of it. Removing an app with `--purge` removes the settings and logs too.

Some of what the apps store can identify you:

- host names and usernames
- serial numbers
- MAC and IP addresses
- account IDs

An app that shows a path on its screen or writes one in its log writes your home folder as `~`. So your username is
not in it. Before you share a log or a screenshot, for example in an issue, look it over. Remove anything you would
rather keep to yourself.

## This wiki

GitHub Pages serves the wiki. So GitHub's
[privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement)
applies to your visit, as it does on any GitHub page. The wiki itself adds no analytics and no cookies. Its fonts
and scripts come from the wiki, not from other sites. The theme keeps a little state, such as the search, in your
browser's session storage. That state stays in your browser, and your browser clears it when you close it.

## A privacy problem

We withdraw an app release with a privacy problem. The portal stops offering it and removes it from the boards, as
[the portal](portal.md) describes. To report a problem, open an issue on
[GitHub](https://github.com/RobertoTorino/bc250-windows/issues). If it should stay private until we fix it, use
**Security → Report a vulnerability** as the [security policy](SECURITY.md) says. Leave personal data out of the
report.
