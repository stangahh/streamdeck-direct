"""Stream Deck driver. Reads the layout (pages.yaml or pages.example.yaml), animates the Dashboard and runs key actions.

Needs: pip install streamdeck pillow pyyaml psutil, hidapi.dll next to this file,
assets/panel-cache-<name>.pkl (from build_cache.py). Only one program can hold the deck at a time.
"""
import datetime, io, json, logging, os, pickle, re, subprocess, sys, threading, time
from pathlib import Path

here = Path(__file__).parent
os.add_dll_directory(str(here))
os.environ["PATH"] = str(here) + os.pathsep + os.environ["PATH"]

import ctypes, urllib.request
from ctypes import wintypes

import psutil
from PIL import Image
from StreamDeck.DeviceManager import DeviceManager
from StreamDeck.ImageHelpers import PILHelper

import actions, config, render, sysinfo

FPS = 20   # overridden by the layout's panel.direct_fps
JPEG_Q = 65
NOWIN = 0x08000000
logging.basicConfig(filename=str(here / "deck.log"), level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.info


# ---- bring launched apps to the foreground (the OS blocks background processes from stealing focus;
# a synthetic Alt key press makes SetForegroundWindow succeed)
user32 = ctypes.windll.user32
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def windows_matching(match):
    """Visible top-level windows (top of Z-order first) matching 'Name.exe' or 'title:<regex>'."""
    want_title = re.compile(match[6:], re.I) if match.startswith("title:") else None
    want_exe = None if want_title else match.lower()
    found = []

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd) or user32.GetWindow(hwnd, 4):        # skip hidden and owned windows
            return True
        if user32.GetWindowLongW(hwnd, -20) & 0x80:                              # WS_EX_TOOLWINDOW
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if n == 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        if want_title:
            if want_title.search(buf.value):
                found.append(hwnd)
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        try:
            if psutil.Process(pid.value).name().lower() == want_exe:
                found.append(hwnd)
        except Exception:
            pass
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return found


def bring_to_front(hwnd):
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)                      # SW_RESTORE
    user32.keybd_event(0x12, 0, 0, 0)                   # Alt down/up unlocks SetForegroundWindow
    user32.keybd_event(0x12, 0, 2, 0)
    user32.SetForegroundWindow(hwnd)
    user32.BringWindowToTop(hwnd)


def focus_later(match, before, timeout=20.0):
    """Wait for a new window of the app (or, if it was already running, its top window) then focus it."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        wins = windows_matching(match)
        new = [w for w in wins if w not in before]
        target = new[0] if new else (wins[0] if wins and time.time() - t0 > 1.5 else None)
        if target:
            bring_to_front(target)
            log(f"focused {match}")
            return
        time.sleep(0.25)
    log(f"focus: no window for {match}")


class Stats(threading.Thread):
    """Live PC stats polled once a second (slow ones every 5 s)."""
    daemon = True

    def __init__(self, disks=("C:",)):
        super().__init__()
        self.disks = disks
        self.v = {k: "--" for k in ("cpu", "ram", "gpu", "gpu_temp", "cpu_temp", "net_down", "net_up", "ping", "uptime")}
        self.v.update({f"disk_{x[0].lower()}": "--" for x in disks})

    def run(self):
        net, net_t, slow = psutil.net_io_counters(), time.time(), 0.0
        psutil.cpu_percent(None)
        while True:
            try:
                t = time.time()
                now = psutil.net_io_counters()
                dt = max(t - net_t, 0.001)
                self.v["net_down"] = sysinfo.num((now.bytes_recv - net.bytes_recv) / dt / 1e6)
                self.v["net_up"] = sysinfo.num((now.bytes_sent - net.bytes_sent) / dt / 1e6)
                net, net_t = now, t
                self.v["cpu"] = "%.0f" % psutil.cpu_percent(None)
                self.v["ram"] = "%.0f" % psutil.virtual_memory().percent
                for x in self.disks:
                    try:
                        self.v[f"disk_{x[0].lower()}"] = "%.0f" % psutil.disk_usage(x[0] + ":/").percent
                    except OSError:
                        self.v[f"disk_{x[0].lower()}"] = "--"
                self.v["cpu_temp"] = cpu_temp()
                if t >= slow:
                    slow = t + 5
                    self.v["gpu"], self.v["gpu_temp"] = sysinfo.gpu()
                    self.v["ping"], self.v["uptime"] = sysinfo.ping(), sysinfo.uptime()
            except Exception as e:
                log(f"stats error: {e}")
            time.sleep(1)


def cpu_temp():
    """CPU temperature from LibreHardwareMonitor's remote web server (http://127.0.0.1:8085/data.json), else '--'."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:8085/data.json", timeout=0.6) as r:
            tree = json.load(r)
    except Exception:
        return "--"
    want = ("CPU Package", "Core (Tctl/Tdie)", "CPU (Tctl/Tdie)", "Core Max", "Tdie", "Tctl")
    found = {}

    def walk(n):
        txt = n.get("Text", "")
        m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)\s*°?C", str(n.get("Value", "")))
        if m and txt in want:
            found[txt] = float(m.group(1).replace(",", "."))
        for c in n.get("Children", []):
            walk(c)
    walk(tree)
    for k in want:
        if k in found:
            return "%.0f" % found[k]
    return "--"


def expand(text, st):
    n = datetime.datetime.now()
    internal = {"time_hms": n.strftime("%H:%M:%S"), "time_hm": n.strftime("%H:%M"),
                "date_weekday": n.strftime("%A"), "date_d": str(n.day)}
    return re.sub(r"\$\((\w+):(\w+)\)", lambda m: (internal if m[1] == "internal" else st).get(m[2], "--"), text)


class App:
    def __init__(self):
        self.cfg = config.load()
        global FPS
        FPS = next((p["panel"].get("direct_fps", FPS) for p in self.cfg["pages"] if "panel" in p), FPS)
        self.pages = {p["number"]: p for p in self.cfg["pages"]}
        panel = next((p["panel"] for p in self.cfg["pages"] if "panel" in p), {})
        self.bgs = self.usable_backgrounds(panel)
        try:
            self.bg = json.loads((here / "state.json").read_text()).get("bg", 0) % len(self.bgs)
        except Exception:
            self.bg = 0
        self.pending_bg = False
        self.enc = {}        # panel key -> {frame: jpeg bytes}; reset when that key's overlay text changes
        self.load_bg()
        self.stats = Stats(self.cfg.get("disks", ["C:"]))
        self.lock = threading.Lock()
        self.page, self.pending, self.running = None, self.cfg.get("start", 1), True
        self.accent = lambda b: render.hex_rgb(self.cfg["palette"][b.get("color", "info")])
        self.shown = {}      # key -> last text shown on non-panel dynamic keys
        self.overlays = {}   # panel key -> RGBA overlay at 72px
        self.static = {}     # (page, key) -> native bytes

    def usable_backgrounds(self, panel):
        """Backgrounds that can be shown: cached ones, plus procedural ones (built on first use)."""
        bgs = panel.get("backgrounds", [{"name": "default"}])
        names = [b["name"] for b in bgs
                 if (here / f"assets/panel-cache-{b['name']}.pkl").exists() or b.get("art") != "video"]
        if not names:
            log("no backgrounds available: put a video under video/ and run build_cache.py")
            raise SystemExit(1)
        return names

    def load_bg(self):
        """Load the active background's pre-rendered frames (only one is kept in memory)."""
        name = self.bgs[self.bg]
        path = here / f"assets/panel-cache-{name}.pkl"
        if not path.exists():
            log(f"building background {name} (first use)")
            import build_cache   # imported here: it needs the optional imageio-ffmpeg only for video backgrounds
            build_cache.build(self.cfg, only=name)
        cache = pickle.load(path.open("rb"))
        self.F = cache["F"]
        self.base = {pos: [Image.frombytes("RGB", (72, 72), b) for b in fr] for pos, fr in cache["frames"].items()}
        self.enc.clear()
        log(f"background {self.bg}: {name} ({self.F} frames)")

    # ---- deck plumbing
    def native(self, img):
        return PILHelper.to_native_key_format(self.deck, img.convert("RGB").resize((72, 72), Image.LANCZOS))

    def set_key(self, key, data):
        with self.lock:
            self.deck.set_key_image(key, data)

    def buttons(self, n):
        return {b["at"][0] * 5 + b["at"][1]: b for b in self.pages[n]["buttons"]}

    def is_panel(self, n, b):
        return "panel" in self.pages[n] and b["at"][0] < self.pages[n]["panel"]["rows"]

    # ---- pages
    def go(self, n):
        self.page, self.pending = n, None
        self.cur = self.buttons(n)
        self.shown.clear(); self.overlays.clear(); self.enc.clear()
        blank = self.native(Image.new("RGB", (72, 72)))
        for key in range(15):
            b = self.cur.get(key)
            if b is None:
                if not ('panel' in self.pages[n] and key // 5 < self.pages[n]['panel']['rows']):
                    self.set_key(key, blank)
            elif "value" not in b and not self.is_panel(n, b):
                if (n, key) not in self.static:
                    self.static[(n, key)] = self.native(render.face(b, self.accent(b)))
                self.set_key(key, self.static[(n, key)])
        self.refresh()
        log(f"page {n}")

    def refresh(self):
        """Update text for live tiles. Panel keys get an overlay (drawn per frame); others re-render on change."""
        for key, b in self.cur.items():
            if "value" not in b:
                continue
            v = expand(b["value"], self.stats.v)
            v2 = expand(b["value2"], self.stats.v) if b.get("value2") else None
            if self.is_panel(self.page, b):
                if self.shown.get(key) != (v, v2):
                    self.overlays[key] = render.value_overlay(self.accent(b), v, v2)
                    self.enc[key] = {}
            elif self.shown.get(key) != (v, v2):
                self.set_key(key, self.native(render.face(b, self.accent(b), live=(v, v2))))
            self.shown[key] = (v, v2)

    def draw_panel(self, f):
        rows = self.pages[self.page]["panel"]["rows"]
        for pos in self.base:
            if pos[0] >= rows:
                continue
            key = pos[0] * 5 + pos[1]
            cache = self.enc.setdefault(key, {})
            data = cache.get(f)
            if data is None:
                img = self.base[pos][f]
                ov = self.overlays.get(key)
                if ov is not None:
                    img = img.copy()
                    img.paste(ov, (0, 0), ov)
                buf = io.BytesIO()   # MK.2 wants the image flipped both ways (= rotated 180)
                img.transpose(Image.ROTATE_180).save(buf, "JPEG", quality=JPEG_Q)
                data = cache[f] = buf.getvalue()
            self.set_key(key, data)

    # ---- input
    def on_key(self, deck, key, state):
        b = self.cur.get(key) if state else None
        act = actions.resolve(b, self.cfg) if b else None
        if not act:
            return
        kind, arg = act
        if kind == "goto":
            self.pending = arg
        elif kind == "cycle_bg":
            self.pending_bg = True
        elif kind == "brightness":
            with self.lock:
                deck.set_brightness(arg)
        else:
            match = b.get("focus")
            before = set(windows_matching(match)) if match else set()
            subprocess.Popen(arg, shell=True, creationflags=NOWIN)
            if match:
                threading.Thread(target=focus_later, args=(match, before), daemon=True).start()

    # ---- main loop
    def run(self):
        decks = DeviceManager().enumerate()
        if not decks:
            log("no deck found (another program holding it?)"); return 1
        self.deck = decks[self.cfg.get("deck_index", 0)]
        self.deck.open()
        if self.deck.key_count() != 15:
            log(f"unsupported deck: {self.deck.deck_type()} has {self.deck.key_count()} keys, this layout needs 15 (5x3)")
            return 1
        self.deck.reset(); self.deck.set_brightness(self.cfg.get("brightness", 70))
        self.deck.set_key_callback(self.on_key)
        self.stats.start()
        time.sleep(1.5)
        t0, last_f, last_refresh, drawn, rep = time.perf_counter(), -1, 0.0, 0, time.perf_counter()
        try:
            while self.running:
                if self.pending is not None:
                    self.go(self.pending); last_f = -1
                if self.pending_bg:
                    self.pending_bg = False
                    self.bg = (self.bg + 1) % len(self.bgs)
                    self.load_bg(); last_f = -1
                    (here / "state.json").write_text(json.dumps({"bg": self.bg}))
                now = time.perf_counter()
                if now - last_refresh > 0.5:
                    self.refresh(); last_refresh = now
                if "panel" in self.pages[self.page]:
                    f = int((now - t0) * FPS) % self.F
                    if f != last_f:
                        self.draw_panel(f); last_f = f; drawn += 1
                    time.sleep(max(0.0, (int((now - t0) * FPS) + 1) / FPS - (time.perf_counter() - t0)))
                else:
                    time.sleep(0.05)
                if now - rep > 10:
                    if drawn:
                        log(f"panel {drawn / (now - rep):.1f} fps")
                    drawn, rep = 0, now
        finally:
            self.deck.reset(); self.deck.close()


if __name__ == "__main__":
    try:
        sys.exit(App().run())
    except Exception:
        logging.exception("fatal")
        raise
