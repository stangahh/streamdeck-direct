"""Render PNG previews of the pages (no deck needed) -> out/preview-*.png.
  preview.py            static pages + one frame of every Dashboard background (needs build_cache.py output)
Live values use each tile's `sample:` text."""
import pickle
from pathlib import Path

from PIL import Image

import config, render

HERE = Path(__file__).parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
cfg = config.load()
acc = lambda b: render.hex_rgb(cfg["palette"][b.get("color", "info")])
CELL = 150


def sheet(tiles, w=5, h=3):
    s = Image.new("RGB", (w * CELL + 10, h * CELL + 10), (24, 24, 27))
    for (r, c), im in tiles.items():
        s.paste(im.resize((CELL - 6, CELL - 6)), (10 + c * CELL - 5, 10 + r * CELL - 5))
    return s


for p in cfg["pages"]:
    if "panel" in p:
        for bg in p["panel"].get("backgrounds", [{"name": "default"}]):
            f = HERE / f"assets/panel-cache-{bg['name']}.pkl"
            if not f.exists():
                continue
            cache = pickle.load(f.open("rb"))
            tiles = {pos: Image.frombytes("RGB", (72, 72), fr[min(80, cache["F"] - 1)]) for pos, fr in cache["frames"].items()}
            for b in p["buttons"]:
                if "value" in b:
                    ov = render.value_overlay(acc(b), str(b.get("sample", b["value"])), b.get("sample2"))
                    t = tiles[tuple(b["at"])]
                    t.paste(ov, (0, 0), ov)
            sheet(tiles).save(OUT / f"preview-{p['name'].lower()}-{bg['name']}.png")
    else:
        sheet({tuple(b["at"]): render.face(b, acc(b), preview=True) for b in p["buttons"]}).save(OUT / f"preview-{p['name'].lower()}.png")
print("wrote", *sorted(x.name for x in OUT.glob("preview-*.png")), sep="\n  ")
