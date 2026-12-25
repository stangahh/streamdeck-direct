# streamdeck-direct

Drive an Elgato Stream Deck MK.2 (15 keys) straight over USB on Windows, with no Elgato app. One YAML file defines the pages:
app launchers, live PC stat tiles, and an animated video-background dashboard.

- **Launcher pages**: open apps, URLs and shell commands, and bring the app to the front.
- **Live tiles**: CPU, RAM, GPU, disk usage, temperatures, network speed, ping, clock.
- **Animated dashboard**: a looping background drawn across all keys, with stats on top. A hidden corner key cycles backgrounds.
- **Plain-text config**: `pages.yaml`, easy to edit by hand or with an AI assistant.

## Requirements
- Windows 10/11 and Python 3.11+ (the `py` launcher)
- A Stream Deck MK.2 or any 15-key (5x3, 72x72 px) deck. Other sizes are not supported yet.
- Close the Elgato Stream Deck app, because only one program can use the deck at a time.
- Optional: [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) for the CPU temperature tile.
- Optional: an NVIDIA GPU for the GPU tiles (read through `nvidia-smi`).

## Install and run
```
git clone <this repo> && cd streamdeck-direct
powershell -ExecutionPolicy Bypass -File setup.ps1
run.cmd
```
`setup.ps1` creates a virtual environment, installs the dependencies, downloads `hidapi.dll` (checksum verified) and copies
`pages.example.yaml` to `pages.yaml`. `run.cmd` starts the driver with no console window and logs to `deck.log`.
On first run it renders the dashboard background, which takes about a minute. To start at login, put a shortcut to `run.cmd`
in the Startup folder.

Why no Docker image: the driver launches Windows apps, raises their windows, locks the PC and reads Windows CPU, disk and network stats,
and the deck's USB device is attached to Windows. A Linux container can do none of that, so it runs on the host.

## Configure
Edit `pages.yaml`; the comments at the top of `pages.example.yaml` describe every option.
- **Actions**: `goto`, `run`, `url`, `launch`, `brightness`, `cycle_bg`. Add `focus:` to raise a launched app's window.
- **App logos**: `python extract_icons.py` copies the icon of each shortcut under `paths:` into `assets/icons/`.
  Without them the buttons use built-in glyphs.
- **Drives**: list them under `disks:` and use `$(custom:disk_d)` for drive D:.
- **Preview**: `python preview.py` writes PNGs of every page to `out/` without touching the deck.

### Backgrounds
Backgrounds are listed under `panel.backgrounds`. Procedural ones render automatically. For video, put a clip under `video/`
and add an entry (see the commented example), then run `python build_cache.py [name]`. Only use footage you have the right to use.
The dashboard animates at 20 fps; the USB link handles roughly 560 key updates per second in total.

### CPU temperature
Windows cannot read the CPU temperature without a kernel driver. Install LibreHardwareMonitor, enable its remote web server
(Options > Remote Web Server, port 8085), and run it as administrator. The tile reads `http://127.0.0.1:8085/data.json`.
If the tile shows `--`, check the sensor name in that JSON against the list in `cpu_temp()` in `deck.py`.

## Troubleshooting
- **No deck found**: close the Elgato app, and make sure `hidapi.dll` sits next to `deck.py`.
- **`--` on a tile**: that stat is unavailable (see above), or its drive letter is missing from `disks:`.
- **Odd characters such as `Â°`**: save `pages.yaml` as UTF-8.

## Development
See [AGENTS.md](AGENTS.md) for the architecture, internals and gotchas. Editing from WSL and running on Windows works too.

## Licence
Code: MIT. Application names and logos belong to their owners and are used only to identify the apps.
