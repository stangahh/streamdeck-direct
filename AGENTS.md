# Agent notes

A direct USB driver for a 15-key Elgato Stream Deck (MK.2) on Windows. If `AGENTS.local.md` exists, read it too: it holds the
owner's machine-specific notes and preferences and is not committed.

## Architecture
- `pages.yaml` (git-ignored, falls back to `pages.example.yaml`) is the single source of truth: pages, buttons, actions, backgrounds.
  `config.py` picks the file; every script loads the layout through it.
- `deck.py`: the driver (runs on Windows). It draws button faces with `render.py`, plays the Dashboard background from
  `assets/panel-cache-<name>.pkl`, polls live stats, and runs key actions.
- `build_cache.py`: renders each background into a cache of raw 72x72 frames per key. `deck.py` builds missing procedural ones on first use.
- `videoart.py`: turns a video clip into a seamless looping background (crop to the key grid, retime, crossfade the tail into the head, dim).
- `preview.py`: writes `out/preview-*.png` for every page and background, with no deck needed. Look at them before changing the deck.
- `extract_icons.py`: copies app icons from the shortcuts under `paths:` into `assets/icons/` (not committed; they are third-party artwork).
- `setup.ps1` / `run.cmd`: one-step Windows install and launcher. The container question has been settled: not containerised (see README).
- `sysinfo.py` (GPU, ping, uptime helpers), `actions.py` (button to action), `bench.py` (USB frame-rate benchmark; stop `deck.py` first).

## Workflow
1. Edit `pages.yaml`, then `python preview.py` and look at the PNGs.
2. If Dashboard tiles or backgrounds changed: `python build_cache.py [name]`. Tiles are baked into every background, so after changing
   tiles rebuild all of them (no name). Other pages need no rebuild.
3. Restart `deck.py` (kill the running `pythonw`, start it again) and read `deck.log`: `background N: <name>`, `page N`, `focused <app>`,
   `panel 20.0 fps`.
4. The deck screen cannot be seen from a terminal. Say what was and was not verified and ask the user to confirm visuals.
The project can be edited from WSL and run on Windows: the scripts that read the layout (`preview.py`, `build_cache.py`) run on either side,
`deck.py` only on Windows. Under WSL, `render.py` reads fonts from `/mnt/c/Windows/Fonts`.

## Layout schema
Top level: `palette`, `paths` (named launch targets; env vars expanded), `disks`, `brightness`, `start` (page at launch), `deck_index`, `pages`.
Page: `number`, `name`, `buttons`, optional `panel`.
Button: `at: [row,col]`, `label`, `sub`, `icon` (`assets/icons/<name>.png` wins, else a glyph in `render.GLYPHS`), `color` (palette key), and one action:
`goto` | `run` (shell command) | `url` | `launch` (path or `paths` key) | `brightness` | `cycle_bg`.
`focus:` on a launching button (`Name.exe` or `title:<regex>`): the driver waits for that app's window (new, else its topmost existing one)
and foregrounds it. Windows refuses focus changes from background processes, so it sends a synthetic Alt key press before `SetForegroundWindow`.
`hidden: true`: no image, the key still works. Live tile: `value` (+ `value2`) with `$(custom:<stat>)` and
`$(internal:time_hm|time_hms|date_weekday|date_d)`; `sample` is preview-only text.
Stats: cpu, ram, gpu, gpu_temp, cpu_temp, disk_<letter>, net_down, net_up, ping, uptime.
`panel:` makes the first `rows` rows an animated background (`rows`, `direct_fps`, `crossfade`, `backgrounds`). Keys inside it with no
button show the bare scene. Background options: `art: video` + `video`, `speed`, `trim`, `dim`, `card_alpha`, or `direct_frames` for procedural.
The `cycle_bg` key loads the next background (about 1 to 2 s) and stores the choice in `state.json`.

## Gotchas
- **USB budget**: key images are 72x72 JPEG, rotated 180 for the MK.2. The link takes about 560 key updates per second in total
  (15 keys: about 38 fps; 10 keys: about 56 fps; 5 keys: about 111 fps). The Dashboard runs 15 keys at 20 fps, which suits slow scenes.
- Frames are JPEG-encoded once per (key, frame) at `JPEG_Q` and cached; a key's cache resets when its overlay text changes.
- Only one program can hold the deck. Close the Elgato app and any other deck software.
- Read the layout as UTF-8 (`°` turns into `Â°` otherwise).
- Windows Python 3.11: f-strings cannot contain backslashes. `pythonw` has no console, so errors are only in `deck.log`.
- `hidapi.dll` must sit next to `deck.py`. A `#!/usr/bin/env python3` line breaks the Windows `py` launcher, so scripts have no shebang.
- From WSL, Windows `127.0.0.1` services (such as LibreHardwareMonitor) are unreachable; test them through `powershell.exe`.
- CPU temperature needs LibreHardwareMonitor running as administrator with its web server on port 8085. The Windows ACPI thermal-zone counter is
  not the CPU temperature. GPU stats use `nvidia-smi`.
- Each `panel-cache-<name>.pkl` is 27 to 77 MB. They are generated and ignored by git; regenerate rather than commit them.
- Video clips are not in the repo. Respect the licence of any footage you add.
- Supported deck: 15 keys. `deck.py` checks `key_count()` at start and exits with a log message otherwise.
