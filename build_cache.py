"""Pre-render the animated Dashboard backgrounds -> assets/panel-cache-<name>.pkl
(raw 72x72 RGB bytes per key per frame). Usage: build_cache.py [background-name]"""
import pickle, sys
from pathlib import Path

import config, render, videoart

HERE = Path(__file__).parent


def usable(bg):
    """A video background needs its clip on disk; procedural ones always work."""
    return bg.get("art") != "video" or (HERE / bg["video"]).exists()


def build(cfg, only=None, progress=None):
    """Render the Dashboard backgrounds (all, or the one named `only`). Returns the names written."""
    (HERE / "assets").mkdir(exist_ok=True)
    done = []
    for p in cfg["pages"]:
        if "panel" not in p:
            continue
        pc, rows = p["panel"], p["panel"]["rows"]
        fps = pc.get("direct_fps", 20)
        cards = {tuple(b["at"]): (b["label"], render.hex_rgb(cfg["palette"][b.get("color", "info")]),
                                  {"icon": b.get("icon"), "sub": b.get("sub", ""), "dynamic": "value" in b})
                 for b in p["buttons"] if b["at"][0] < rows and not b.get("hidden")}
        for r in range(rows):
            for c in range(5):
                cards.setdefault((r, c), ("", (0, 0, 0), {"bare": True}))
        for bg in pc.get("backgrounds", [{"name": "default"}]):
            name = bg["name"]
            if only and name != only:
                continue
            if not usable(bg):
                print(f"skipping {name}: {bg['video']} not found")
                continue
            o = {**pc, **bg}
            if o.get("art") == "video":
                art = videoart.VideoArt(HERE / o["video"], 5, rows, fps, o.get("speed", 0.7), o.get("crossfade", 1.5),
                                        o.get("dim", 0.85), trim=o.get("trim"))
                F = art.n
            else:
                art, F = None, o.get("direct_frames", 120)
            frames = {}
            for t in range(F):
                for pos, im in render.panel_frame(t, F, 5, rows, cards, art,
                                                  card_alpha=o.get("card_alpha", 125 if art else 78)).items():
                    frames.setdefault(pos, []).append(im.resize((72, 72)).tobytes())
                print(f"{name}: frame {t + 1}/{F}", end="\r", flush=True)
            out = HERE / f"assets/panel-cache-{name}.pkl"
            pickle.dump({"F": F, "frames": frames}, out.open("wb"))
            print(f"\nwrote {out.name} ({out.stat().st_size // 1024} KB, {F} frames = {F / fps:.1f}s loop)")
            done.append(name)
    return done


if __name__ == "__main__":
    build(config.load(), sys.argv[1] if len(sys.argv) > 1 else None)
