<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-shield-lock-outline:</span>

# Security

## Reporting a vulnerability

Please don't open a public issue for a security problem. Use **Security → Report a vulnerability** in this
repository instead. That way we can fix the problem before it's public. You'll get an answer within a week.

## Verifying a download

Every release comes with a `SHA256SUMS` file, with the checksum of its zip. Check the download before you install
it. In PowerShell, in the folder with both files, give the zip's name:

```powershell
(Get-FileHash <tag>.zip).Hash -eq (-split (Get-Content SHA256SUMS))[0]
```

It prints `True` when the download is intact. On `False`, download both files again.

## Dependencies and known vulnerabilities

The suite answers for its own code and for the Python packages its apps carry. Windows updates and patches its own
parts.

[Nexus Dependencies](development/dashboard.md#deps) shows where the suite's dependencies stand on a board. It is a
development app that you run from a checkout of the repository. It shows these:

- **Python packages.** Each app's program carries its own Python packages. `THIRD-PARTY-NOTICES.txt` beside the
  program names each one with its version, and Nexus Dependencies reads them there. A card shows the version in
  each installed app and the latest version on PyPI. It also shows whether the version meets what the app needs.
- **Known vulnerabilities.** Nexus Dependencies looks up each installed version in [OSV.dev](https://osv.dev). OSV.dev is
  the open database that collects the GitHub, PyPA and NVD advisories. A green **✓ CVE** means no known
  vulnerability. A red **✗ CVE** lists each one by its CVE ID, with the release that fixes it. Each ID links to
  [Snyk's vulnerability database](https://security.snyk.io/). The card says which version to update to and for
  which apps. **CVE ?** means the check could not run, for example without a network. It never counts as clean.
- **External tools.** Nexus Dependencies checks only whether they are available. For each tool it shows these:
    - whether it is installed
    - which apps need it
    - whether it needs an administrator

    It doesn't look up their versions. They come with the system or from their makers, and OSV.dev has no reliable
    record of those builds.

Its check changes nothing. It sends the names and versions of the Python packages to PyPI and OSV.dev, and
nothing else. Its **Fix** changes only what it lists and what you confirm. It can change these:

- the Python packages in the checkout's development venv
- a missing tool an installed app needs, installed with winget

Fix never changes the packages an app's program carries. When one of them has a known vulnerability, the card names
the version with the fix. The fix reaches the app through an app release that carries that version, installed from
the portal. If no release does yet, report it as described above.

## Administrators and passwords

- The apps run as your own user. Their installers refuse an administrator's window, and they never ask for a
  password.
- The installers write only to your own folders, `%LOCALAPPDATA%\bc250-windows-suite` and
  `%APPDATA%\bc250-windows-suite`, and to your Start menu and Desktop. Nothing goes in the registry.
- A step that needs an administrator asks through Windows' own prompt, for that step only.
- [Nexus Dependencies](development/dashboard.md#deps) marks the tools that only work with an administrator's rights
  with **Needs an administrator.**
- The portal asks before it installs or opens an app that changes how the board runs. Each of these apps is
  software-only, and you can undo what it does.
