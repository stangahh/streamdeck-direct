"""Render Stream Deck button faces (static art) with Pillow."""
import base64, io, os
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
FONTS = Path("C:/Windows/Fonts") if os.name == "nt" else Path("/mnt/c/Windows/Fonts")
S = 288          # working size; downscaled to OUT for the deck
OUT = 144
BASE = (11, 15, 23)

GLYPHS = {  # Segoe MDL2 Assets
    "home": 0xE80F, "dashboard": 0xE9D2, "games": 0xE7FC, "apps": 0xE71D, "media": 0xE8D6, "system": 0xE713,
    "lock": 0xE72E, "sleep": 0xE708, "power": 0xE7E8, "restart": 0xE777, "cancel": 0xE711, "snip": 0xE8C6,
    "calc": 0xE8EF, "folder": 0xE8B7, "download": 0xE896, "notes": 0xE70F, "terminal": 0xE756,
    "display": 0xE7F4, "laptop": 0xE770, "bin": 0xE74D, "volume": 0xE767, "mute": 0xE74F, "voldown": 0xE992,
    "volup": 0xE995, "play": 0xE768, "next": 0xE893, "prev": 0xE892, "mic": 0xE720, "globe": 0xE774,
    "mixer": 0xE9E9, "taskmgr": 0xE9D9, "book": 0xE82D, "box": 0xE7B8, "claude": 0xE99A, "music": 0xE8D6,
    "settings": 0xE713, "chart": 0xE9D2, "back": 0xE72B,
}


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def mix(c, d, t):
    return tuple(int(c[i] * t + d[i] * (1 - t)) for i in range(3))


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def gradient(size, top, bottom):
    mask = Image.linear_gradient("L").resize(size)
    return Image.composite(Image.new("RGB", size, bottom), Image.new("RGB", size, top), mask)


def tile(accent, dim=False):
    """Dark rounded tile with a faint accent glow at the top and an accent hairline."""
    img = Image.new("RGB", (S, S), BASE)
    m, r = 10, 38
    inner = (S - 2 * m, S - 2 * m)
    top = mix(accent, BASE, 0.20 if not dim else 0.12)
    face = gradient(inner, top, mix(accent, BASE, 0.04))
    mask = Image.new("L", inner, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, inner[0] - 1, inner[1] - 1), r, fill=255)
    img.paste(face, (m, m), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((m, m, S - m - 1, S - m - 1), r, outline=mix(accent, BASE, 0.38), width=2)
    # accent hairline under the top edge
    d.line((m + r, m + 9, S - m - r, m + 9), fill=mix(accent, (255, 255, 255), 0.85), width=4)
    return img


def paste_shadowed(img, icon, center):
    x, y = center[0] - icon.width // 2, center[1] - icon.height // 2
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    a = icon.getchannel("A").point(lambda v: int(v * 0.55))
    sh.paste((0, 0, 0, 255), (x, y + 7), a)
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    img.paste(sh, (0, 0), sh)
    img.paste(icon, (x, y), icon)


def glyph_img(code, size, color):
    f = font("segmdl2.ttf", size)
    im = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((size, size), chr(code), font=f, fill=color + (255,), anchor="mm")
    return im.crop(im.getbbox())


def app_icon(name, size):
    p = HERE / "assets/icons" / f"{name}.png"
    if not p.exists():
        return None
    im = Image.open(p).convert("RGBA")
    bb = im.getbbox()
    im = im.crop(bb)
    im.thumbnail((size, size), Image.LANCZOS)
    return im


def fit(text, fname, size, maxw):
    while size > 14:
        f = font(fname, size)
        if f.getlength(text) <= maxw:
            return f
        size -= 2
    return font(fname, 14)


def draw_values(d, accent, v, v2=None):
    stroke = dict(stroke_width=5, stroke_fill=(5, 8, 16, 255))
    d.text((S // 2, 158 if v2 else 170), v, font=fit(v, "segoeuib.ttf", 92, 220), fill="white", anchor="mm", **stroke)
    if v2:
        d.text((S // 2, 232), v2, font=fit(v2, "seguisb.ttf", 30, 220), fill=mix(accent, (200, 205, 215), 0.4), anchor="mm", **stroke)


def value_overlay(accent, v, v2=None, size=72):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw_values(ImageDraw.Draw(im), accent, v, v2)
    return im.resize((size, size), Image.LANCZOS)


def face(b, accent, preview=False, live=None):
    """Return the static PNG face for button spec b."""
    img = tile(accent)
    d = ImageDraw.Draw(img)
    main = b.get("label", "").upper()
    sub = b.get("sub", "")
    icon = b.get("icon")
    dynamic = "value" in b

    if dynamic:                                 # label on top, value (text layer) below
        d.text((S // 2, 62), main, font=fit(main, "seguisb.ttf", 34, 220), fill=mix(accent, (255, 255, 255), 0.75), anchor="mm")
        if preview or live:
            v, v2 = live if live else (str(b.get("sample", b["value"])), str(b.get("sample2", b["value2"])) if b.get("value2") else None)
            draw_values(d, accent, v, v2)
    else:
        art = None
        ai = app_icon(icon, 150) if icon else None
        if ai:
            art = ai
        elif icon in GLYPHS or icon:    # unknown icon names (no PNG yet) show a generic app glyph
            art = glyph_img(GLYPHS.get(icon, GLYPHS["apps"]), 104, mix(accent, (255, 255, 255), 0.35))
        cy = 106 if (main or sub) else 144
        if art:
            paste_shadowed(img, art, (S // 2, cy))
        if main:
            ly = 218 if not sub else 208
            d.text((S // 2, ly), main, font=fit(main, "seguisb.ttf", 38, 232), fill=(236, 240, 246), anchor="mm")
        if sub:
            d.text((S // 2, 246), sub, font=fit(sub, "segoeui.ttf", 26, 220), fill=mix(accent, (200, 205, 215), 0.35), anchor="mm")
        if preview and "preview_value" in b:
            pass
    return img.resize((OUT, OUT), Image.LANCZOS)


def png_b64(img):
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


# ---------------------------------------------------------------- animated spanning panel
import math


def _ribbon(layer, W, H, color, y0, amp, k, t, F, dir_, width):
    pts = []
    for x in range(0, W + 8, 8):
        p = x / W
        y = (y0 + amp * math.sin(2 * math.pi * (k * p + dir_ * t / F))
             + amp * 0.45 * math.sin(2 * math.pi * (2 * k * p - 2 * dir_ * t / F)))
        pts.append((x, y))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).line(pts, fill=color + (230,), width=width * 3, joint="curve")
    layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(width * 2.2)))
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(core).line(pts, fill=color + (255,), width=max(3, width // 2), joint="curve")
    layer.alpha_composite(core.filter(ImageFilter.GaussianBlur(1.2)))


def panel_frame(t, F, cols, rows, cards, art=None, card_alpha=78):
    """One frame of the spanning artwork as {(r,c): 144px image}.
    cards: {(r,c): (label, accent_rgb[, extra])}; extra = {"icon", "sub", "dynamic"} for icon cards.
    art: optional object with .art(t, F) -> RGB image (any size) used instead of the ribbon wave."""
    W, H = cols * S, rows * S
    if art is not None:
        bg = art.art(t, F).resize((W, H), Image.BICUBIC).convert("RGBA")
    else:
        bg = gradient((W, H), (7, 10, 22), (16, 9, 36)).convert("RGBA")
        for color, yf, af, k, d, _ in [((34, 211, 238), 0.30, 0.20, 1.0, 1, 1), ((139, 92, 246), 0.55, 0.18, 1.5, -1, 1),
                                       ((236, 72, 153), 0.78, 0.15, 1.0, 1, 2)]:
            _ribbon(bg, W, H, color, H * yf * (rows / 2), H * af * (rows / 2), k, t, F, d, 16)
        sweep = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sweep)
        for off in (-W, 0):
            x0 = (t / F) * W + off
            sd.rectangle((x0 - 90, 0, x0 + 90, H), fill=(180, 220, 255, 38))
        bg.alpha_composite(sweep.filter(ImageFilter.GaussianBlur(70)))
    m, r = 12, 40
    cardl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cardl)
    boxes = {}
    for (rr, cc), card in cards.items():
        label, accent = card[0], card[1]
        extra = card[2] if len(card) > 2 else {}
        if extra.get("bare"):
            continue
        box = boxes[(rr, cc)] = (cc * S + m, rr * S + m, (cc + 1) * S - m - 1, (rr + 1) * S - m - 1)
        cd.rounded_rectangle(box, r, fill=(6, 9, 18, card_alpha), outline=mix(accent, BASE, 0.55) + (255,), width=2)
        cd.line((box[0] + r, box[1] + 9, box[2] - r, box[1] + 9), fill=mix(accent, (255, 255, 255), 0.85) + (255,), width=4)
        cx = (box[0] + box[2]) // 2
        if extra.get("dynamic", True):
            cd.text((cx, box[1] + 52), label, font=fit(label, "seguisb.ttf", 34, 220),
                    fill=mix(accent, (255, 255, 255), 0.75) + (255,), anchor="mm")
    bg.alpha_composite(cardl)
    for (rr, cc), card in cards.items():     # icon cards (static buttons) get their art over the glass
        extra = card[2] if len(card) > 2 else {}
        if extra.get("dynamic", True) or extra.get("bare"):
            continue
        label, accent = card[0].upper(), card[1]
        icon, sub = extra.get("icon"), extra.get("sub", "")
        cx, y0 = cc * S + S // 2, rr * S
        ai = app_icon(icon, 150) if icon else None
        art_img = ai or (glyph_img(GLYPHS.get(icon, GLYPHS["apps"]), 104, mix(accent, (255, 255, 255), 0.35)) if icon else None)
        if art_img:
            paste_shadowed(bg, art_img, (cx, y0 + 106))
        d = ImageDraw.Draw(bg)
        d.text((cx, y0 + (208 if sub else 218)), label, font=fit(label, "seguisb.ttf", 38, 232), fill=(236, 240, 246, 255), anchor="mm")
        if sub:
            d.text((cx, y0 + 246), sub, font=fit(sub, "segoeui.ttf", 26, 220), fill=mix(accent, (200, 205, 215), 0.35) + (255,), anchor="mm")
    return {pos: bg.crop((pos[1] * S, pos[0] * S, (pos[1] + 1) * S, (pos[0] + 1) * S)).convert("RGB").resize((OUT, OUT), Image.LANCZOS)
            for pos in cards}
