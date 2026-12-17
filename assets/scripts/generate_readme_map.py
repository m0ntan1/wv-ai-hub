#!/usr/bin/env python3
"""Generate the West Virginia state graphic for the README, in both site themes.

  assets/readme-wv.png        dark ("ink") version, 1200x560
  assets/readme-wv-light.png  light version, for GitHub's light mode (the README picks one with <picture>)

The state is drawn from the same files as everything else: the border from data/wv-outline.json
(the ring the share card uses) and the 55 county lines from data/geo.json (the site map's
U.S. Census boundaries). No project counts or markers on purpose: they would go stale in the
README, while the live map at wvaihub.com/map stays current.

Usage: python3 assets/scripts/generate_readme_map.py [--out DIR]
"""

import argparse
import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from generate_og import REPO, AI_BLUE, font, tracked  # noqa: E402

# Theme values from assets/css/watch.css ("ink" dark and the light theme)
THEMES = {
    "dark": dict(bg=(10, 10, 10), fill=(18, 18, 18), county=(66, 66, 66), border=(245, 245, 245),
                 fg=(245, 245, 245), fg2=(224, 224, 224), fg3=(163, 163, 163), rule=(66, 66, 66), ai=AI_BLUE),
    "light": dict(bg=(255, 255, 255), fill=(245, 245, 245), county=(199, 199, 199), border=(10, 10, 10),
                  fg=(10, 10, 10), fg2=(43, 43, 43), fg3=(107, 107, 107), rule=(199, 199, 199), ai=(29, 102, 196)),
}

W, H, M = 1200, 560, 56
SS = 3  # draw the map at 3x and scale down for smooth lines


def load():
    ring = [(float(a), float(b)) for a, b in json.loads((REPO / "data" / "wv-outline.json").read_text())["ring"]]
    counties = json.loads((REPO / "data" / "geo.json").read_text())["counties"]
    return ring, counties


def projector(ring, box):
    """Equirectangular projection at WV's mid-latitude, fitted into box (x0, y0, x1, y1)."""
    lngs, lats = [p[0] for p in ring], [p[1] for p in ring]
    k = math.cos(math.radians((min(lats) + max(lats)) / 2))
    w, h = (max(lngs) - min(lngs)) * k, max(lats) - min(lats)
    x0, y0, x1, y1 = box
    s = min((x1 - x0) / w, (y1 - y0) / h)
    ox, oy = x0 + ((x1 - x0) - w * s) / 2, y0 + ((y1 - y0) - h * s) / 2
    return lambda lng, lat: (ox + (lng - min(lngs)) * k * s, oy + (max(lats) - lat) * s)


def state_layer(t, box):
    ring, counties = load()
    bw, bh = box[2] - box[0], box[3] - box[1]
    big = Image.new("RGB", (bw * SS, bh * SS), t["bg"])
    d = ImageDraw.Draw(big)
    P = projector(ring, (6 * SS, 6 * SS, bw * SS - 6 * SS, bh * SS - 6 * SS))
    outline = [P(*p) for p in ring]
    # County lines on their own layer, clipped to the state so the two sources' small
    # differences in detail never poke outside the border
    lines = Image.new("RGB", big.size, t["fill"])
    ld = ImageDraw.Draw(lines)
    for c in counties:
        for r in c["rings"]:
            pts = [P(*p) for p in r]
            ld.line(pts + [pts[0]], fill=t["county"], width=SS, joint="curve")
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    big.paste(lines, (0, 0), mask)
    d.line(outline + [outline[0]], fill=t["border"], width=3 * SS, joint="curve")
    return big.resize((bw, bh), Image.LANCZOS)


BODY = ("Data centers, power plants and power lines, the PSC and DEP cases, "
        "and the meetings where you can show up. A source on every line.")


def wrap(d, text, fnt, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]


def graphic(t):
    img = Image.new("RGB", (W, H), t["bg"])
    map_box = (M, 40, 640, H - 40)
    img.paste(state_layer(t, map_box), map_box[:2])
    d = ImageDraw.Draw(img)

    x = 690
    d.line([(x - 26, 70), (x - 26, H - 70)], fill=t["rule"], width=1)
    tracked(d, (x, 96), "THE MAP", font("DMSans-Medium.ttf", 20), t["fg3"], 4)
    hf = font("InstrumentSerif-Regular.ttf", 62)
    d.text((x, 130), "Every county.", font=hf, fill=t["fg"])
    d.text((x, 196), "One public record.", font=hf, fill=t["fg"])
    d.line([(x, 284), (W - M, 284)], fill=t["fg"], width=2)
    bf = font("SourceSerif4-Regular.ttf", 27)
    y = 306
    for ln in wrap(d, BODY, bf, W - M - x):
        d.text((x, y), ln, font=bf, fill=t["fg2"])
        y += 38
    uf = font("DMSans-Medium.ttf", 28)
    d.text((x, y + 30), "wvaihub.com/map", font=uf, fill=t["ai"])
    return img


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "assets"))
    out = Path(ap.parse_args().out)
    for name, theme in (("readme-wv.png", "dark"), ("readme-wv-light.png", "light")):
        p = out / name
        graphic(THEMES[theme]).save(p, "PNG", optimize=True)
        print(f"Wrote {p} ({p.stat().st_size // 1024} KB)")
