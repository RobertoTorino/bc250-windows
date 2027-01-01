<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win Password Manager](../assets/password/win-password.webp){ .app-logo }

# Win Password Manager

Win Password Manager makes a random password of **8 or 15 characters**. Each password has at least one capital
letter, one small letter, one number and one special character. The rules meet the minimum of NIST SP 800-63B and
OWASP. NIST accepts 8 characters only for an account that also has a second sign-in step. It asks for 15 characters
where the password is the only step.

The app keeps the password **nowhere**. It is not in a file, a setting or a log. It stays in the app's window until you
make a new one or close the app. Then it is gone for good. The app uses no network and needs no administrator.

## Install

Install it from the portal, on the **Management** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\password\run.ps1
```

A release of the app is a folder with its program and `install.ps1`. Run the installer as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings
```

`--uninstall` keeps the settings and the log. Adding `--purge` removes both.

Where the files are:

- **Program:** `%LOCALAPPDATA%\bc250-windows-suite\win-password\app`
- **Settings:** `%APPDATA%\bc250-windows-suite\win-password.ini`. This file never holds a password.
- **Log:** `%LOCALAPPDATA%\bc250-windows-suite\win-password\win-password.log`. It says that you made or copied a
  password. It never has the password or its length.

Nothing goes in the registry.

## Using it

The window fills the screen and works with a mouse, a keyboard and a controller. It opens with a password of 8
characters, in large type under the buttons:

| Button | What it does |
|---|---|
| 8 characters | Makes a new password of 8 characters. It suits an account that also has a second sign-in step. |
| 15 characters | Makes a new password of 15 characters. It suits an account where the password is the only step. |
| New | Makes another password of the same length. |
| Copy | Puts the password on the clipboard for 60 seconds, so you can paste it where you keep your passwords. The button counts the seconds down. |

The length in use has an amber frame. A new password replaces the old one for good. The app takes the old one off the
clipboard too. The info symbol says what the app does and which standards the rules follow.

You can also select the password in the window with the mouse.

**Store the password yourself**, in a password manager or on paper, before you make a new one or close the app.
Nothing can bring it back.

## The clipboard

**Copy** is for pasting the password soon. The clipboard is not a place to keep it.

- After 60 seconds the app takes the password off the clipboard. It does the same when you make a new password and
  when you close the app.
- The app only clears its own password. What you copied somewhere else in the meantime stays on the clipboard.
- The app marks the password with Windows' formats for a secret. The clipboard history (Windows key + V) does not
  keep it, and the cloud clipboard does not send it to your other devices. Another clipboard tool may not know the
  mark. Check its history after you paste.

## The rules of a password

| Rule | Value |
|---|---|
| Length | 8 or 15 characters, as the button you press says |
| Capital letters | at least one of `A` to `Z` |
| Small letters | at least one of `a` to `z` |
| Numbers | at least one of `0` to `9` |
| Special characters | at least one of <code>!"#$%&'()*+,-./:;<=>?@[&#92;]^_`{&#124;}~</code> |

- Every character is printable ASCII without the space. You can type the password on any keyboard layout. Every
  site takes the characters as they are. The special characters are the list of the
  [OWASP](https://owasp.org/www-community/password-special-characters) project.
- Most sites and company policies ask for capital letters, small letters, numbers and special characters together.
  The small letter is part of that rule, so the app adds it.
- The characters come from the system's cryptographic random source. Every password that meets the rules is as
  likely as any other.
- About 2.8 million billion passwords of 8 characters meet the rules (51 bits). For 15 characters, about
  316 billion billion billion passwords do (98 bits).
- The app never shows the same password twice while it runs.

!!! note "8 or 15 characters"
    The rules meet the minimum of [NIST SP 800-63B](https://pages.nist.gov/800-63-4/sp800-63b.html) and the OWASP
    Application Security Verification Standard. NIST accepts 8 characters only for an account that also has a second
    sign-in step. For example, the second step is a code from an app or a security key. NIST asks for 15 characters
    where the password is the only step. Choose **15 characters** when you are not sure. Turn on the second step where
    the site has one.
