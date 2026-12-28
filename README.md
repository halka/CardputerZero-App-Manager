# CardputerZero App Manager

[English | 英語版](README.md) / [日本語](README.ja.md) / [CardputerZero official site (M5Stack)](https://docs.m5stack.com/en/CardputerZero)

![CardputerZero App Manager: install, update and remove store apps over SSH](docs/images/ogp.png)

Install, list, update and remove apps from the [CardputerZero Store](https://cardputer.cc/#/apps) over SSH from your computer, in a web browser or in a terminal.

## Requirements

- Your computer: Mac, Linux or Windows (WSL)
  - Python 3, `ssh`, `scp` and `curl` (no extra Python packages)
  - OpenSSH 8.4 or later for the web page
  - Only Mac has been tested. Linux and WSL are untested. Windows without WSL is not expected to work
  - If WSL cannot connect to a `.local` name, use the IP address
- CardputerZero: SSH enabled, on the same network. Your user needs `sudo` rights

If you have never connected to the device, connect once in a terminal first to confirm its host key.

```bash
ssh user@host
```

## Web browser

[![Play the demo video (about 48 s)](docs/images/demo-thumbnail.png)](https://youtu.be/vq94tq5fFhw)

Click the image to open the demo video (about 48 s). Waiting time is sped up, and the host and user names are replaced.

### Start

```bash
./cz-install.py web --port 8080
```

Open `http://127.0.0.1:8080/`, enter host, user and password, and press **Connect**. Press Ctrl-C to stop the server.

| Tab | What it does |
| --- | --- |
| List | Installed apps and available updates |
| Install | Search all store apps and install the checked ones |
| Update | Update selected apps, or all of them |
| Remove | Remove selected apps (asks first) |

The search box above the List, Install, Update and Remove tables filters by name, code, version, status and package name, and by the store's description, categories, author, and localized names and summaries. With several words, only rows containing all of them are shown. Checked rows stay checked when you change the search, and hidden checked apps are still included (their number is shown).

Install, update and remove show a count such as `Install 3/33` at the top, with Finished, Failed and Skipped, and, in the same box, a list with each app's name, version and progress. A message is shown while URLs are analyzed. Removed apps disappear from the list right away. `No updates.` is shown when there is nothing to update.

| Status | Meaning | Counted as |
| --- | --- | --- |
| Done | Installed, updated or removed | Finished |
| Skip | The same version is already installed (for remove: not installed). Nothing is downloaded | Skipped |
| Failed | It did not work. See Terminal output for the reason | Failed |
| Not found / Invalid | The code is not in the store, or the URL is malformed | Failed |

While connected, the page shows the link status (Online / Offline, response time) and the device status (battery, CPU temperature, free disk, memory, Wi-Fi, uptime) every 5 seconds.

Open **Terminal output** to see the raw output.

## Terminal

```bash
export CZ_HOST=user@host
```

| Command | What it does |
| --- | --- |
| `./cz-install.py urls.txt` | Install the apps listed in a file |
| `./cz-install.py list` | Show installed apps |
| `./cz-install.py update` | Update all outdated apps |
| `./cz-install.py update MTHF` | Update the given apps |
| `./cz-install.py remove MTHF` | Remove (`--yes` skips the question) |
| `./cz-install.py status --watch 5` | Show link and device status every 5 seconds (once without `--watch`) |

Add `--dry-run` to see what would happen without changing anything.

A list file has one URL (`https://cardputer.cc/#/apps/MTHF`) or share code (`MTHF`) per line. Lines starting with `#` are ignored.

## Appearance

Use Theme at the top right to choose Auto (follows the OS), Light or Dark. "Copy all" under Terminal output copies the whole output.

## Wi-Fi workaround

Wi-Fi power save can make the connection hang, so it is turned off with `iw` during install, update and remove, and restored afterwards. No permanent setting on the device is changed.

## Low memory workaround

The CardputerZero has little memory, so during install and update a 1 GB swap file (`/var/cz-swap-tmp`) is created on the SD card and removed afterwards. It is not created when less than 2 GB is free. If a power cut leaves the file behind, the next install or update cleans it up.

To make swap or the Wi-Fi power save setting permanent, see [DEVICE_SETUP.md](DEVICE_SETUP.md).

## Lost connections

If the connection drops during a task, the tool reconnects automatically (up to 5 times). It resumes with the apps that are not finished.

Before every install or removal it runs `dpkg --configure -a` to finish any interrupted install. If the first connection fails, it does not retry.

## Troubleshooting

| Message or symptom | What to do |
| --- | --- |
| `Run \`ssh user@host\` once in Terminal to trust this host.` | Connect once with `ssh` in a terminal and confirm the host key |
| `Cannot use port 8080` | Another program uses the port. Pick another with `--port` |
| `Cannot reach the local server` | Check that the server is still running in the terminal where you started `web` |
| `apt-get was killed, most likely out of memory on the device` | Restart the device and try again. If it keeps happening, consider the swap in [DEVICE_SETUP.md](DEVICE_SETUP.md) |
| The connection often hangs | Turn Wi-Fi power save off as described in [DEVICE_SETUP.md](DEVICE_SETUP.md) |

## Security

- The web page can only be opened from the computer that runs the tool.
- The password is never written to a file. The browser remembers only the host and user.
- Downloads are checked against the SHA-256 in the store catalog. This proves the file matches the catalog, not that the app is safe. Apps are installed with administrator rights.
- An app is not removed if removing it would also remove other packages. Config files are kept.

## Files

| File | Role |
| --- | --- |
| `cz-install.py` | Launcher script |
| `cz/cli.py` | Command line handling |
| `cz/web.py` | Web server |
| `cz/catalog.py` | Store catalog and target parsing |
| `cz/inventory.py` | What is installed on the device |
| `cz/installer.py` | Install and update |
| `cz/remover.py` | Remove |
| `cz/tasks.py` | Reconnect and result summary |
| `cz/progress.py`, `cz/report.py` | Progress and list output |
| `cz/device.py` | Link and device status |
| `cz/ssh.py` | SSH connection and reconnect |
| `cz/scripts.py`, `cz/snippets.py` | Scripts that run on the device |
| `cz/static/` | Web page (HTML, CSS, `js/` split by role) and the password helper |
| `docs/` | Images and the documentation build script |
| `DEVICE_SETUP.md` | Optional steps to make device settings permanent |

## Development

All code (Python, JavaScript, HTML, CSS and shell), comments included, is written in English, and documented with Python docstrings and JSDoc comments. These commands turn them into HTML (in `docs/api/`).

```bash
python3 docs/build.py
```

```bash
npx jsdoc -r cz/static/js -d docs/api/js
```

The second one needs Node.js and downloads JSDoc the first time.

## Contributing

Contributions are very welcome: bug reports, ideas and pull requests. Results from Linux or WSL are especially helpful. When you change the code, please update the docstrings, JSDoc, and both the English and Japanese READMEs.

## Author

halka

## License

[MIT License](LICENSE)
