#!/usr/bin/env python3
"""Share cards (1200x630) for /podcast, /projects and /counties, in the same broadsheet look as
the site card (assets/scripts/generate_og.py): near-black page, Instrument Serif headline,
Source Serif 4 body, DM Sans labels, hairline rules.

  /podcast   assets/og-podcast-v1.png   the Hubcast cover art (assets/podcast-cover-v3.jpg) + text
  /projects  assets/og-projects-v1.png  WV with every mapped project, colored by map status
  /counties  assets/og-counties-v1.png  WV with all 55 county lines

No project counts on any card (they go stale; editor's pick, Dec 2, 2026). The projects card
plots data/projects.json as it stands when the script runs, so re-run it if the map changes a lot.
When a card changes, bump its file name (v2, ...) here and in tools/build_pages.py (CARDS):
platforms cache share images by address.

Usage: python3 assets/scripts/generate_page_cards.py
"""

import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent.parent
FONTS = Path(__file__).parent / "fonts"

# "ink" theme values from assets/css/watch.css
BG = (10, 10, 10)
FG = (245, 245, 245)
FG2 = (224, 224, 224)
FG3 = (163, 163, 163)
RULE = (66, 66, 66)
LAND = (22, 22, 22)       # --map-land
COUNTY = (46, 46, 46)     # --map-county
LINK = (108, 192, 238)    # --link
# Map status colors (assets/js/lib.js STATUS tones -> watch.css ink values)
STATUS_C = {
    "construction": (230, 162, 60), "paused": (230, 162, 60),      # --signal
    "certified": (54, 185, 214),                                    # --cyan
    "contested": (184, 150, 232),                                   # --legal
    "proposed": (224, 224, 224), "grid": (224, 224, 224),           # --fg-2
    "rumored": (163, 163, 163), "operating": (163, 163, 163),       # --fg-3
}
HOLLOW = {"proposed", "rumored", "operating"}  # drawn as rings on the site map's legend

W, H = 1200, 630


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def tracked(d, xy, text, fnt, fill, track):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill)
        x += d.textlength(ch, font=fnt) + track


def wrap(d, text, fnt, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def text_column(img, x0, kicker, head, body, url, foot=None):
    """Right-hand column: kicker, serif headline, rule, body, URL (as on the README map graphic)."""
    d = ImageDraw.Draw(img)
    x1 = W - 56
    tracked(d, (x0, 92), kicker, font("DMSans-Medium.ttf", 22), FG3, 4)
    hf = font("InstrumentSerif-Regular.ttf", 66)
    y = 128
    for line in head:
        d.text((x0, y), line, font=hf, fill=FG)
        y += 70
    y += 18
    d.line([(x0, y), (x1, y)], fill=FG, width=2)
    y += 22
    bf = font("SourceSerif4-Regular.ttf", 27)
    for line in wrap(d, body, bf, x1 - x0):
        d.text((x0, y), line, font=bf, fill=FG2)
        y += 38
    if foot:
        d.text((x0, 506), foot, font=font("DMSans-Regular.ttf", 21), fill=FG3)
    d.text((x0, 540), url, font=font("DMSans-Medium.ttf", 32), fill=LINK)


def projector(box):
    """lng/lat -> pixels, fitting WV (from data/geo.json county rings) into box, centered."""
    geo = json.loads((REPO / "data/geo.json").read_text())
    pts = [p for c in geo["counties"] for r in c["rings"] for p in r]
    lngs, lats = [p[0] for p in pts], [p[1] for p in pts]
    k = math.cos(math.radians((min(lats) + max(lats)) / 2))
    w, h = (max(lngs) - min(lngs)) * k, max(lats) - min(lats)
    x0, y0, x1, y1 = box
    s = min((x1 - x0) / w, (y1 - y0) / h)
    ox, oy = x0 + ((x1 - x0) - w * s) / 2, y0 + ((y1 - y0) - h * s) / 2
    return geo, lambda lng, lat: (ox + (lng - min(lngs)) * k * s, oy + (max(lats) - lat) * s)


def wv_map(img, county_line, county_w=1):
    d = ImageDraw.Draw(img)
    geo, p = projector((48, 40, 630, 590))
    for c in geo["counties"]:
        for r in c["rings"]:
            d.polygon([p(*q) for q in r], fill=LAND)
    for c in geo["counties"]:
        for r in c["rings"]:
            xy = [p(*q) for q in r]
            d.line(xy + [xy[0]], fill=county_line, width=county_w)
    for seg in geo["border"]:
        d.line([p(*q) for q in seg], fill=FG, width=3, joint="curve")
    return d, p


def divider(d, x=664):
    d.line([(x, 72), (x, 588)], fill=RULE, width=1)


def counties_card():
    img = Image.new("RGB", (W, H), BG)
    d, _ = wv_map(img, (92, 92, 92), 1)
    divider(d)
    text_column(img, 692, "THE COUNTIES", ["What is proposed", "near you."],
                "A page and a printable field sheet for each of West Virginia's 55 counties: the projects, "
                "the cases and the meetings, plus its own calendar and RSS feed.",
                "wvaihub.com/counties")
    return img


def projects_card():
    img = Image.new("RGB", (W, H), BG)
    d, p = wv_map(img, COUNTY, 1)
    projects = json.loads((REPO / "data/projects.json").read_text())
    order = ["operating", "rumored", "grid", "proposed", "certified", "contested", "paused", "construction"]
    for pr in sorted([x for x in projects if x.get("lat") and x.get("lng")], key=lambda x: order.index(x["status"]) if x["status"] in order else 0):
        x, y = p(pr["lng"], pr["lat"])
        c, r = STATUS_C.get(pr["status"], FG2), 9
        d.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3], fill=BG)  # halo, like the site map
        if pr["status"] in HOLLOW:
            d.ellipse([x - r, y - r, x + r, y + r], outline=c, width=3)
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    divider(d)
    text_column(img, 692, "THE PROJECTS", ["What's being built,", "and who decides."],
                "Data centers, power plants, power lines and bitcoin mines, each with its status, "
                "permits, PSC and DEP cases, and the next date you can show up.",
                "wvaihub.com/projects", "A source on every line.")
    return img


def podcast_card():
    img = Image.new("RGB", (W, H), BG)
    cover = Image.open(REPO / "assets/podcast-cover-v3.jpg").convert("RGB").resize((H, H), Image.LANCZOS)
    img.paste(cover, (0, 0))
    text_column(img, 692, "THE PODCAST", ["WV AI Hubcast"],
                "Rook's Read, read aloud every weekday in about six minutes, with every claim linked on "
                "the episode's page. Rook Calloway is an AI columnist with a synthetic voice.",
                "wvaihub.com/podcast", "Apple Podcasts, Spotify or any podcast app")
    return img


if __name__ == "__main__":
    for name, fn in [("og-podcast-v1.png", podcast_card), ("og-projects-v1.png", projects_card), ("og-counties-v1.png", counties_card)]:
        out = REPO / "assets" / name
        fn().save(out, "PNG", optimize=True)
        print(f"Wrote {out} ({out.stat().st_size // 1024} KB)")
