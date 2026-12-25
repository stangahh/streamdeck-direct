# streamdeck-direct

Drive an Elgato Stream Deck MK.2 (15 keys) straight over USB on Windows, with no Elgato app. One YAML file defines the pages:
app launchers, live PC stat tiles, and an animated video-background dashboard.

![Expected layout of the example config: Home, Dashboard, Apps and System pages](docs/preview.png)

The image shows the example layout, one panel per page. Regenerate it with `python preview.py --docs`.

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

## Customise
Everything lives in `pages.yaml` (a copy of `pages.example.yaml`). Edit it, then check the result without touching the deck:
```
python preview.py        # writes out/preview-<page>.png for every page
```
Restart `run.cmd` to apply changes (end `pythonw.exe` in Task Manager first, or restart from a terminal).

**A page** has a `number`, a `name` and a list of `buttons`. `goto: <number>` jumps to a page. The deck is 5 columns by 3 rows,
so `at: [row, col]` runs from `[0,0]` (top left) to `[2,4]` (bottom right).

**A button** shows `label` (and an optional small `sub` line), an `icon`, and an accent `color` from the `palette:` block.
It does one thing when pressed:

| Key | Does |
|---|---|
| `goto: 3` | switch to page 3 |
| `launch: steam` | open the shortcut named `steam` under `paths:` (or any file path) |
| `url: "https://..."` | open a URL, or a URI such as `spotify:` or `steam://...` |
| `run: "cmd"` | run a shell command |
| `brightness: 50` | set the deck brightness (0 to 100) |
| `cycle_bg: true` | next dashboard background |
| `focus: Name.exe` | with `launch`, `url` or `run`: raise that app's window afterwards (`title:<regex>` matches a window title) |
| `hidden: true` | no image, but the key still works (handy for corner keys) |

**Icons**: `icon: discord` uses `assets/icons/discord.png` if it exists (`python extract_icons.py` makes one per `paths:` entry).
Otherwise it uses a built-in glyph of that name (`home`, `lock`, `settings`, `display`, `terminal`, `music`, ... the full list is `GLYPHS` in `render.py`),
and an unknown name shows a generic app glyph. You can also drop any 256 px PNG into `assets/icons/`.

**Live tiles**: give a button a `value` instead of an icon, such as `value: "$(custom:cpu)%"`. Stats are `cpu`, `ram`, `gpu`, `gpu_temp`, `cpu_temp`,
`disk_<letter>`, `net_down`, `net_up`, `ping` and `uptime`. `$(internal:time_hm)`, `time_hms`, `date_weekday` and `date_d` give the clock.
`value2` is a smaller second line, and `sample` / `sample2` are the placeholder text `preview.py` shows.

**Recipes**
- *Add an app*: add its shortcut under `paths:`, add a button with `launch: <name>` and `focus: <Name.exe>`, run `extract_icons.py`.
- *Add a stat tile to the Dashboard*: add a `value:` button in the middle columns, then run `python build_cache.py` (tiles are baked into every background).
- *Change colours*: edit `palette:` and point each button's `color:` at a key.
- *Add a page*: add a page with a new `number`, a button that does `goto: <number>`, and a Home button on it.
- *Bind a drive*: add it under `disks:` and use `$(custom:disk_d)`.

The full list of options is also in the comments at the top of `pages.example.yaml`.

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
