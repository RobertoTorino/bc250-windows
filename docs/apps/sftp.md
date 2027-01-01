<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Win SFTP Manager](../assets/sftp/win-sftp.webp){ .app-logo }

# Win SFTP Manager

Win SFTP Manager moves files between this computer and another one over SSH. It also manages the SSH server
(`sshd`) of a Linux host. The window fills the screen and works with a mouse, a keyboard and a controller. It has four
pages:

- **Files:** Shows the folder of this PC on the left and the server's on the right. You upload, download and delete
  files and whole folders.
- **Transfers:** Shows what waits, what failed and what is done.
- **Connection:** Holds the host, the port, the user, the password and the private key. Your saved profiles are here
  too.
- **Server:** Shows whether `sshd` runs on a Linux host. You start or stop it, and edit `/etc/ssh/sshd_config`. You
  can also start or stop `sshd` on this PC, to make it the host.

The app is a client. Install it on the computer you connect **from**. The host you connect **to** only needs a
reachable `sshd`. It does not need the app.

The app does not change how the board runs. The **Server** page changes the SSH server of the host you connect to.
It asks before it saves. It starts or stops the SSH server of this computer only when you press its button.

## What it needs

- `sshd` runs on the host you connect to, and the firewall there is open for it. [Set up the host](#set-up-the-host)
  has the commands.
- The host's SSH server signs with SHA-2. OpenSSH 7.2 from 2016 and newer can do that, as on every current system.
  The app refuses an older server that only offers SHA-1 (`ssh-rsa`). It also refuses an RSA key that can
  only sign with SHA-1.

## Using it

1. On **Connection**, fill in the host, the port (22) and the user. Add either a password or a private key. Each
   button opens a line to type in. **Private key** first asks whether you choose a file or type its path. A key is the
   better choice. With a key, the password is the key's passphrase.
2. Press **Connect** on the **Files** page. The first time, the app shows the server's fingerprint and asks whether
   you trust it. **Yes** adds the server to `%USERPROFILE%\.ssh\known_hosts`. **No** makes no connection.
3. Open a folder with A, Enter or a double click. You can also type a folder in the line above its list, then press
   Enter. Click the name of a column to sort the list by it.
4. Choose files or folders and press **Upload** or **Download**. Ctrl-click and Shift-click choose more than one. The
   app copies, and never moves. A right click on a file opens a menu with **Upload** or **Download**, and **Delete…**.
5. **Delete** works on the list you used last. The button says which one that is, and it asks first.
6. You can also drag files and folders onto the server's list, from the list of this PC or from File Explorer. They go
   to the server folder that is open.
7. **Transfers** shows how far the running transfer is, and what waits. **Failed** says why a transfer failed. Closing
   the app cancels the transfers that wait or run, so it asks first.

The symbols under the title open the log and show what the app is. **Files** and **Server** have one more symbol, which
reads the page again. The log's symbol lights up after the app logs an error, until you open the log.

**Profiles.** **Save profile** keeps the host, port, user and key path under a name. A, Enter or a double click on a
profile fills in its details. The app never saves passwords or key passphrases. The **Files** page and the **Server**
page use the same details, each with a connection of its own. When the app cannot read the saved profiles, the list is
empty and the line above the keys says so.

Version 0.9.0 and older had a second list for the Server Manager. The app adds those profiles to the one list, once. A
name that was in both lists with other details gets "(server)" behind it.

**Passwords.** A good password has at least 8 characters, one capital, one number and one special character. The dialog
says what is still missing while you type. When you connect without a key and the password misses one of them, the app
advises a better one. It connects all the same. An empty password is fine with a key.

**A dropped connection.** The server can drop the connection, for example when it sleeps or restarts. The **Files** page
notices this when it reads the server's folder or deletes something there, and after a transfer that was cut off. It then
connects again with the same details and opens the same remote folder. Queued transfers wait for the new connection. The
transfer that was cut off is under **Failed** as **Connection lost**.

### The Server page

When you connect, the app asks the host whether `sshd` runs. The box **Host** shows the answer, and **Start** or
**Stop** changes it. **Load** reads `/etc/ssh/sshd_config` into the editor. **Save** asks first, and then does four
things:

1. It checks the text with `sshd -t`.
2. It keeps the old file as `sshd_config.bak`.
3. It installs the new file.
4. It offers to restart `sshd`.

These steps need `sudo` without a password on the host (`sudo -n`). So do **Start** and **Stop**. When the host asks
for a password, the app shows the error and changes nothing.

**This PC as host.** You can make this PC the host that another computer connects to. The box **This PC** shows the
state of `sshd` on the computer the app runs on. That is Windows' own OpenSSH Server. **Start here** or **Stop here**
changes it.

- **Start here** starts the service `sshd` and sets it to start with Windows. It turns on the firewall rule
  `OpenSSH-Server-In-TCP`. When the rule is missing, **Start here** adds it for private networks, on port 22.
- **Stop here** stops `sshd` and sets it back to a start by hand. It leaves the firewall as it is.

The button has the accent color, because it changes the board. Windows asks for an administrator both times. Reading
the state needs none. When OpenSSH Server is not installed, the app says so. Add it under **Optional features** in
Windows' Settings.

## Set up the host

Do this once on a Fedora-based host, in a terminal:

```sh
rpm -q openssh-server                       # if it is missing: sudo rpm-ostree install openssh-server, then reboot
sudo systemctl enable --now sshd
systemctl is-active sshd                    # prints "active"
sudo firewall-cmd --list-services           # ssh must be in the list
sudo firewall-cmd --permanent --add-service=ssh && sudo firewall-cmd --reload   # only when it is not
hostname -I                                 # the address to connect to
```

Use the address of the Ethernet or Wi-Fi connection that is in use, and your account name (`whoami`). Keep both
computers on a network you trust. Do not forward port 22 from your router to the internet.

A recent Fedora-based system can have password logins turned off. To turn them on, create a file for it and
restart `sshd`:

```sh
echo "PasswordAuthentication yes" | sudo tee /etc/ssh/sshd_config.d/10-enable-passwords.conf
sudo systemctl restart sshd
```

### Logging in with a key

Windows has an OpenSSH client with `ssh-keygen`. It lacks `ssh-copy-id`, so copy the key in PowerShell:

```powershell
ssh-keygen -t ed25519
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh yourusername@HOST_ADDRESS "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

Your key is then `~/.ssh/id_ed25519`, where `~` is your user folder. In the app, press **Private key** and choose the
file, or type its path. The path can start with `~` or `%USERPROFILE%`. Without a key in the app, it uses your SSH
agent and the default keys. **No key** takes a key out again.

## Settings

The menu ☰ has **Settings of the app…**, with these settings. The app saves them when you press **Save**.

| Setting | Default | What it does |
|---|---|---|
| **Folder at the start** | home folder | The folder of this PC that the app opens first. |
| **Connection timeout** | 10 s | How long the app waits for a connection (1 to 300). |
| **Keep-alive** | 15 s | How often the app sends a keep-alive on an idle connection (1 to 300). |
| **Tries to reconnect** | 2 | How many times the app tries again after a failed connection (0 to 10). It never does so for a host key you have not trusted. |
| **Time between tries** | 5 s | The pause between two tries (1 to 60). |
| **Show hidden files** | off | Lists names that start with a dot. |
| **If a file exists** | Ask | Whether the app asks, overwrites or skips when the target exists. With more than one file, **Ask** offers to do the same for the others. |
| **Speed limit** | Unlimited | The limit in KB/s per transfer. |
| **File sizes** | Auto | Auto (1024-based), binary (KiB, MiB) or decimal (KB, MB). |
| **Decimals** | 1 | How many decimals a size has (0 to 3). |
| **Separator between thousands** | on | Whether thousands get a separator. |
| **Dates**, **Times** | YYYY-MM-DD, HH:MM:SS | How the app shows modification times. |
| **Beep when a transfer is done** | on | Plays Windows' default sound. |
| **Replace characters that Windows refuses** | on | When you download a folder, the app replaces `< > : " \| ? *` in the names inside it. A file you download by itself keeps its name. |
| **In their place** | `_` | The character that replaces them. |
| **Compress what is sent** | on | Uses zlib compression on the connection. |
| **Take done transfers off the list** | on | Turn it off to see them under **Done**. |
| **Keep the time a file was changed** | on | Downloaded files get the remote modification time. |
| **Log level** | INFO | What the app logs. |
| **Largest log** | 10 MB | The size at which the app starts a new log. It keeps three old logs. |

When the app cannot read a local folder, such as one on an unplugged drive, it keeps showing the last one. When the
folder at the start is gone, the app opens the home folder. It keeps your setting for when the folder is back.

The line above the list of this PC shows your own folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`. This
way your account's name never shows. You can type a folder that way too.

## Files

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\bc250-windows-suite\win-sftp\app` |
| Settings | `%APPDATA%\bc250-windows-suite\win-sftp\settings.json`. Delete the file to go back to the defaults. |
| Profiles | `%APPDATA%\bc250-windows-suite\win-sftp\profiles.json`. An old Server Manager list stays beside it as `server-profiles.json.bak`. |
| The log | `%LOCALAPPDATA%\bc250-windows-suite\win-sftp\win-sftp.log`. It says what you did, without a host, user or file name. A line about a failure can name the file or the host. Every line writes your user folders as `%USERPROFILE%`, `%APPDATA%` and `%LOCALAPPDATA%`. |
| Trusted hosts | `%USERPROFILE%\.ssh\known_hosts`. The app never removes it. |

Nothing goes in the registry.

## Install and remove

Install it from the portal, on the **Management** tab. The portal also updates and removes it.

To start it from a checkout of the repository, run this in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File apps\sftp\run.ps1
```

A release of the app is a folder with its program and `install.ps1`. Run the installer as your own user, not as
administrator.

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1                          # install or update
powershell -ExecutionPolicy Bypass -File install.ps1 --no-desktop-shortcut    # Start-menu entry only
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall              # remove the app; keeps its settings, profiles and log
powershell -ExecutionPolicy Bypass -File install.ps1 --uninstall --purge      # also remove its settings, profiles and log
```

The trusted hosts in `%USERPROFILE%\.ssh\known_hosts` always stay.

## License

GPL-3.0-or-later. The app uses [paramiko](https://www.paramiko.org/) (LGPL-2.1) for SSH and SFTP.
