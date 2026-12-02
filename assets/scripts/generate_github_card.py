#!/usr/bin/env python3
"""Generate the GitHub social preview card (1280x640) and the README banner (1200x340).

Same night-grid style as assets/og-image.png (generate_og.py): the real WV outline from
data/wv-outline.json, the site's fonts, and Rook's painted avatar (assets/rook-avatar.webp)
captioned as the AI columnist, so the AI disclosure travels with every shared repo link.

GitHub has no API for the social preview: upload assets/github-social.png by hand under
repo Settings > General > Social preview.

Usage: python3 assets/scripts/generate_github_card.py [--variant a|b] [--out DIR]
"""

import argparse
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = Path(__file__).resolve().parent.parent.parent
FONTS = Path(__file__).parent / "fonts"

BG = (5, 10, 18, 255)
GRID = (0, 212, 255, 18)
CYAN = (0, 212, 255)
AI_BLUE = (140, 196, 255)
WHITE = (255, 255, 255)
TEXT_DIM = (180, 195, 220)
ROOK_SILVER = (201, 206, 214)

RING = [(float(a), float(b)) for a, b in json.loads((REPO / "data" / "wv-outline.json").read_text())["ring"]]


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def base(w, h, step=80):
    img = Image.new("RGBA", (w, h), BG)
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g = ImageDraw.Draw(grid)
    for x in range(0, w, step):
        g.line([(x, 0), (x, h)], fill=GRID, width=1)
    for y in range(0, h, step):
        g.line([(0, y), (w, y)], fill=GRID, width=1)
    return Image.alpha_composite(img, grid)


def draw_map(img, box, line_w=2, glow_r=6):
    """Draw the glowing WV outline fitted into box=(x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    lngs = [c[0] for c in RING]
    lats = [c[1] for c in RING]
    mn_lng, mx_lng, mn_lat, mx_lat = min(lngs), max(lngs), min(lats), max(lats)
    k = math.cos(math.radians((mn_lat + mx_lat) / 2))
    scale = min((x1 - x0) / ((mx_lng - mn_lng) * k), (y1 - y0) / (mx_lat - mn_lat))
    ox = x0 + ((x1 - x0) - (mx_lng - mn_lng) * k * scale) / 2
    oy = y0 + ((y1 - y0) - (mx_lat - mn_lat) * scale) / 2
    pts = [(ox + (lng - mn_lng) * k * scale, oy + (mx_lat - lat) * scale) for lng, lat in RING]
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.polygon(pts, fill=(0, 212, 255, 14))
    gd.line(pts + [pts[0]], fill=(0, 212, 255, 130), width=line_w + 2)
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(radius=glow_r)))
    ImageDraw.Draw(img).line(pts + [pts[0]], fill=(0, 212, 255, 220), width=line_w)
    return img


def glow_text(img, xy, text, fnt, color, radius=12):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(xy, text, font=fnt, fill=color + (170,))
    img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(radius=radius)))
    ImageDraw.Draw(img).text(xy, text, font=fnt, fill=color + (255,))
    return img


def avatar(img, center, d, ring=ROOK_SILVER):
    """Paste Rook's avatar as a circle of diameter d with a thin silver ring."""
    av = Image.open(REPO / "assets" / "rook-avatar.webp").convert("RGBA")
    # Painted portrait on transparent ground: give it the site's panel color behind it.
    s = 4  # supersample the mask for a clean edge
    disc = Image.new("RGBA", av.size, (30, 35, 43, 255))
    disc.alpha_composite(av)
    disc = disc.resize((d * s, d * s), Image.LANCZOS)
    mask = Image.new("L", (d * s, d * s), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, d * s - 1, d * s - 1), fill=255)
    disc.putalpha(mask)
    disc = disc.resize((d, d), Image.LANCZOS)
    cx, cy = center
    img.alpha_composite(disc, (cx - d // 2, cy - d // 2))
    ImageDraw.Draw(img).ellipse((cx - d // 2 - 3, cy - d // 2 - 3, cx + d // 2 + 3, cy + d // 2 + 3),
                                outline=ring + (200,), width=2)
    return img


def wordmark(img, x, y, size, line2_dy):
    serif = font("InstrumentSerif-Regular.ttf", size)
    italic = font("InstrumentSerif-Italic.ttf", size)
    d = ImageDraw.Draw(img)
    d.text((x, y), "WV", font=serif, fill=WHITE)
    wv_w = d.textlength("WV ", font=serif)
    # Only "AI" is blue, as in the site's header logo (WV <b>AI</b> HUB).
    img = glow_text(img, (x + wv_w, y), "AI", italic, AI_BLUE)
    ai_w = ImageDraw.Draw(img).textlength("AI ", font=italic)
    ImageDraw.Draw(img).text((x + wv_w + ai_w, y), "Hub", font=serif, fill=WHITE)
    return img


def github_card(variant):
    W, H = 1280, 640
    img = base(W, H)
    mono_tag = font("JetBrainsMono-Regular.ttf", 14)
    mono_sub = font("JetBrainsMono-Regular.ttf", 18)
    mono_url = font("JetBrainsMono-Regular.ttf", 17)
    tag = font("DMSans-Medium.ttf", 36)
    cap_name = font("DMSans-Medium.ttf", 24)
    cap_role = font("JetBrainsMono-Regular.ttf", 15)

    if variant == "a":
        # Title left, map right, Rook in a circle tucked into the map's southwest corner.
        img = draw_map(img, (640, 50, 1220, 560))
        d = ImageDraw.Draw(img)
        d.text((76, 70), "OPEN  SOURCE  ·  GITHUB.COM/M0NTAN1/WV-AI-HUB", font=mono_tag, fill=(0, 212, 255, 180))
        d.line([(76, 96), (220, 96)], fill=(0, 212, 255, 100), width=1)
        img = wordmark(img, 72, 150, 128, 0)
        d = ImageDraw.Draw(img)
        d.text((78, 318), "WEST  VIRGINIA  CITIZEN  JOURNALISM", font=mono_sub, fill=TEXT_DIM)
        d.text((74, 362), "The tech and power buildout,", font=tag, fill=WHITE)
        d.text((74, 408), "with receipts.", font=tag, fill=CYAN)
        d.line([(76, 560), (136, 560)], fill=(0, 212, 255, 200), width=2)
        d.text((76, 574), "wvaihub.com", font=mono_url, fill=(0, 212, 255, 220))
        # Rook byline, lower right
        img = avatar(img, (870, 520), 112)
        d = ImageDraw.Draw(img)
        d.text((944, 490), "Rook Calloway", font=cap_name, fill=WHITE)
        d.text((945, 524), "AI COLUMNIST", font=cap_role, fill=ROOK_SILVER)
        d.text((945, 546), "edited by Rick Thomas", font=cap_role, fill=TEXT_DIM)
    else:
        # Map as a quiet backdrop; a byline bar along the bottom carries Rook.
        img = draw_map(img, (700, 24, 1240, 470), line_w=2)
        d = ImageDraw.Draw(img)
        d.text((76, 48), "WV  AI  HUB  /  OPEN  SOURCE", font=mono_tag, fill=(0, 212, 255, 180))
        d.line([(76, 74), (220, 74)], fill=(0, 212, 255, 100), width=1)
        img = wordmark(img, 72, 96, 120, 0)
        d = ImageDraw.Draw(img)
        d.text((78, 252), "WEST  VIRGINIA  CITIZEN  JOURNALISM", font=mono_sub, fill=TEXT_DIM)
        d.text((74, 290), "The tech and power buildout,", font=tag, fill=WHITE)
        d.text((74, 334), "with receipts.", font=tag, fill=CYAN)
        # Byline bar, with Rook's avatar standing above it (breaking out of the bar's top edge)
        BAR = 128
        bar = Image.new("RGBA", (W, BAR), (23, 27, 33, 235))
        img.alpha_composite(bar, (0, H - BAR))
        d = ImageDraw.Draw(img)
        d.line([(0, H - BAR), (W, H - BAR)], fill=(58, 64, 74, 255), width=1)
        img = avatar(img, (148, H - BAR - 18), 150)
        d = ImageDraw.Draw(img)
        big = font("DMSans-Medium.ttf", 34)
        sub = font("DMSans-Regular.ttf", 24)
        d.text((252, H - BAR + 20), "Rook's Read, weekdays", font=big, fill=WHITE)
        d.text((253, H - BAR + 70), "By Rook Calloway, AI columnist  ·  Edited by Rick Thomas",
               font=sub, fill=ROOK_SILVER)
        # Big enough to read when the card shows at phone width (about a quarter of full size).
        url = font("DMSans-Medium.ttf", 42)
        url_w = d.textlength("wvaihub.com", font=url)
        d.text((W - 56 - url_w, H - BAR // 2), "wvaihub.com", font=url, fill=CYAN + (255,), anchor="lm")
    return img


def readme_banner():
    W, H = 1200, 340
    img = base(W, H)
    img = draw_map(img, (760, 28, 1160, 312))
    d = ImageDraw.Draw(img)
    d.text((60, 48), "WEST  VIRGINIA  CITIZEN  JOURNALISM", font=font("JetBrainsMono-Regular.ttf", 14),
           fill=(0, 212, 255, 200))
    d.line([(60, 74), (220, 74)], fill=(0, 212, 255, 100), width=1)
    img = wordmark(img, 56, 96, 96, 0)
    d = ImageDraw.Draw(img)
    tag = font("DMSans-Medium.ttf", 28)
    d.text((60, 222), "The tech and power buildout, ", font=tag, fill=WHITE)
    w = d.textlength("The tech and power buildout, ", font=tag)
    d.text((60 + w, 222), "with receipts.", font=tag, fill=CYAN)
    d.text((60, 284), "wvaihub.com", font=font("JetBrainsMono-Regular.ttf", 16), fill=(0, 212, 255, 200))
    return img


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["a", "b"], default="b")
    ap.add_argument("--out", default=str(REPO / "assets"))
    args = ap.parse_args()
    out = Path(args.out)
    card = out / "github-social.png"
    github_card(args.variant).convert("RGB").save(card, "PNG", optimize=True)
    print(f"Wrote {card} ({card.stat().st_size // 1024} KB)")
    banner = out / "readme-banner.png"
    readme_banner().convert("RGB").save(banner, "PNG", optimize=True)
    print(f"Wrote {banner} ({banner.stat().st_size // 1024} KB)")
