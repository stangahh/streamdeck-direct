"""Measure how many frames per second the deck accepts over USB.
Stop deck.py first, since only one program can hold the device. Needs streamdeck, pillow and hidapi.dll next to this file.
"""
import os, sys, time
from pathlib import Path

here = Path(__file__).parent
os.add_dll_directory(str(here))
os.environ["PATH"] = str(here) + os.pathsep + os.environ["PATH"]

from PIL import Image, ImageDraw
from StreamDeck.DeviceManager import DeviceManager
from StreamDeck.ImageHelpers import PILHelper

N = 24  # distinct frames per key


def make_frames(deck, key):
    out = []
    for i in range(N):
        im = Image.new("RGB", deck.key_image_format()["size"])
        d = ImageDraw.Draw(im)
        w, h = im.size
        for x in range(w):
            c = int(127 + 127 * ((x / w + i / N + key * 0.07) % 1.0))
            d.line((x, 0, x, h), fill=(c, 40 + key * 10 % 200, 255 - c))
        d.ellipse((10 + (i * 3) % 40, 20, 30 + (i * 3) % 40, 50), outline="white", width=3)
        out.append(PILHelper.to_native_key_format(deck, im))
    return out


def main():
    decks = DeviceManager().enumerate()
    if not decks:
        print("no deck found (is deck.py still running?)"); return 1
    deck = decks[0]
    deck.open(); deck.reset()
    print(deck.deck_type(), "keys:", deck.key_count(), "image:", deck.key_image_format(), flush=True)
    frames = [make_frames(deck, k) for k in range(deck.key_count())]
    for keys in (1, 5, 10, 15):
        ticks, t0 = 0, time.perf_counter()
        while time.perf_counter() - t0 < 5:
            for k in range(keys):
                deck.set_key_image(k, frames[k][ticks % N])
            ticks += 1
        dt = time.perf_counter() - t0
        print(f"{keys:2d} keys: {ticks / dt:5.1f} frames/s  ({ticks * keys / dt:6.1f} key-updates/s)", flush=True)
    deck.reset(); deck.close()


if __name__ == "__main__":
    sys.exit(main())
