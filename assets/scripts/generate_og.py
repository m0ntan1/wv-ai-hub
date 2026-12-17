#!/usr/bin/env python3
"""Generate the WV AI Hub share card (assets/og-image-v2.png, 1200x630) in the broadsheet look.

Matches the site since Dec 2026: near-black page, centered Instrument Serif masthead with
the light-blue "AI", hairline rules, Source Serif 4 tagline, DM Sans labels. No project
counts on the card (they go stale; editor's pick, Dec 2, 2026). Text is sized to stay
readable when a feed shrinks the card to phone width (about a third of full size).

When the card changes, bump the file name (og-image-v3.png, ...) here, in index.html, in
tools/build_pages.py and in _redirects: Facebook, LinkedIn, X and iMessage cache share
images by address, so a redrawn card under the old name keeps showing the old one.

Usage: python3 assets/scripts/generate_og.py
"""

import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent.parent
FONTS = Path(__file__).parent / "fonts"

# Same values as the "ink" theme in assets/css/watch.css
BG = (10, 10, 10)        # --bg
FG = (245, 245, 245)     # --fg
FG2 = (224, 224, 224)    # --fg-2
FG3 = (163, 163, 163)    # --fg-3
RULE = (66, 66, 66)      # --rule-2
AI_BLUE = (140, 196, 255)  # logo "AI"

KICKER = "WEST VIRGINIA CITIZEN JOURNALISM"
TAGLINE = ["The tech and power buildout", "in the Mountain State - with receipts."]
URL = "wvaihub.com"


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def tracked(draw, xy, text, fnt, fill, track):
    """Draw text with letter spacing; returns the drawn width."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + track
    return x - xy[0] - track


def tracked_width(draw, text, fnt, track):
    return sum(draw.textlength(c, font=fnt) for c in text) + track * (len(text) - 1)


def wv_outline(box):
    """Project data/wv-outline.json into box (x0, y0, x1, y1), keeping proportions."""
    ring = [(float(a), float(b)) for a, b in json.loads((REPO / "data" / "wv-outline.json").read_text())["ring"]]
    lngs, lats = [p[0] for p in ring], [p[1] for p in ring]
    k = math.cos(math.radians((min(lats) + max(lats)) / 2))
    w, h = (max(lngs) - min(lngs)) * k, max(lats) - min(lats)
    x0, y0, x1, y1 = box
    s = min((x1 - x0) / w, (y1 - y0) / h)
    ox, oy = x1 - w * s, y0 + ((y1 - y0) - h * s) / 2
    return [(ox + (lng - min(lngs)) * k * s, oy + (max(lats) - lat) * s) for lng, lat in ring]


def card(W=1200, H=630):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    M = 72

    # Kicker, centered, over a hairline
    kf = font("DMSans-Medium.ttf", 26)
    kw = tracked_width(d, KICKER, kf, 4)
    tracked(d, ((W - kw) / 2, 58), KICKER, kf, FG3, 4)
    d.line([(M, 110), (W - M, 110)], fill=RULE, width=1)

    # Masthead: West Virginia's AI Hub, "AI" in light blue
    mf = font("InstrumentSerif-Regular.ttf", 128)
    parts = [("West Virginia's ", FG), ("AI", AI_BLUE), (" Hub", FG)]
    total = sum(d.textlength(t, font=mf) for t, _ in parts)
    x = (W - total) / 2
    for t, c in parts:
        d.text((x, 136), t, font=mf, fill=c)
        x += d.textlength(t, font=mf)

    # Heavy rule, like the site's nav rule
    d.line([(M, 300), (W - M, 300)], fill=FG, width=3)

    # Tagline in the reading serif
    tf = font("SourceSerif4-Regular.ttf", 46)
    y = 328
    for line in TAGLINE:
        d.text(((W - d.textlength(line, font=tf)) / 2, y), line, font=tf, fill=FG2)
        y += 62

    # Footer: hairline, URL left, flat WV outline right
    d.line([(M, 488), (W - M, 488)], fill=RULE, width=1)
    uf = font("DMSans-Medium.ttf", 40)
    d.text((M, 520), URL, font=uf, fill=FG)
    pts = wv_outline((W - M - 120, 508, W - M, 588))
    d.line(pts + [pts[0]], fill=FG3, width=2)
    return img


if __name__ == "__main__":
    out = REPO / "assets/og-image-v2.png"
    card().save(out, "PNG", optimize=True)
    print(f"Wrote {out} ({out.stat().st_size // 1024} KB)")
