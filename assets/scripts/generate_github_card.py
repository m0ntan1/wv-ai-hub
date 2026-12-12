#!/usr/bin/env python3
"""Generate the GitHub social preview card (1280x640) and the README banner (1200x340).

Same broadsheet look as the share card (generate_og.py, which holds the colors and helpers):
near-black page, centered masthead with the light-blue "AI", hairline rules, serif tagline.
The card keeps Rook's painted avatar (assets/rook-avatar.webp) captioned as the AI columnist,
so the AI disclosure travels with every shared repo link.

GitHub has no API for the social preview: upload assets/github-social.png by hand under
repo Settings > General > Social preview.

Usage: python3 assets/scripts/generate_github_card.py [--out DIR]
"""

import argparse
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from generate_og import (REPO, BG, FG, FG2, FG3, RULE, AI_BLUE, KICKER, TAGLINE, URL,  # noqa: E402
                         font, tracked, tracked_width, wv_outline)


def masthead(d, W, y, size):
    mf = font("InstrumentSerif-Regular.ttf", size)
    parts = [("West Virginia's ", FG), ("AI", AI_BLUE), (" Hub", FG)]
    x = (W - sum(d.textlength(t, font=mf) for t, _ in parts)) / 2
    for t, c in parts:
        d.text((x, y), t, font=mf, fill=c)
        x += d.textlength(t, font=mf)


def avatar(img, center, dia):
    """Paste Rook's avatar as a circle with a thin grey ring."""
    av = Image.open(REPO / "assets" / "rook-avatar.webp").convert("RGBA")
    s = 4
    disc = Image.new("RGBA", av.size, (28, 28, 28, 255))
    disc.alpha_composite(av)
    disc = disc.resize((dia * s, dia * s), Image.LANCZOS)
    mask = Image.new("L", (dia * s, dia * s), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, dia * s - 1, dia * s - 1), fill=255)
    disc.putalpha(mask)
    disc = disc.resize((dia, dia), Image.LANCZOS)
    cx, cy = center
    img.paste(disc, (cx - dia // 2, cy - dia // 2), disc)
    ImageDraw.Draw(img).ellipse((cx - dia // 2 - 2, cy - dia // 2 - 2, cx + dia // 2 + 2, cy + dia // 2 + 2),
                                outline=FG3, width=2)


def github_card():
    W, H, M = 1280, 640, 72
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    kf = font("DMSans-Medium.ttf", 26)
    tracked(d, ((W - tracked_width(d, KICKER, kf, 4)) / 2, 46), KICKER, kf, FG3, 4)
    d.line([(M, 96), (W - M, 96)], fill=RULE, width=1)
    masthead(d, W, 116, 128)
    d.line([(M, 280), (W - M, 280)], fill=FG, width=3)
    tf = font("SourceSerif4-Regular.ttf", 44)
    line = " ".join(TAGLINE)
    if d.textlength(line, font=tf) > W - 2 * M:
        y = 300
        for ln in TAGLINE:
            d.text(((W - d.textlength(ln, font=tf)) / 2, y), ln, font=tf, fill=FG2)
            y += 58
    # Byline row: Rook, then the URL
    d.line([(M, 452), (W - M, 452)], fill=RULE, width=1)
    avatar(img, (M + 64, 540), 128)
    d = ImageDraw.Draw(img)
    d.text((M + 152, 492), "Rook's Read, weekdays", font=font("DMSans-Medium.ttf", 36), fill=FG)
    d.text((M + 152, 542), "By Rook Calloway, AI columnist", font=font("DMSans-Regular.ttf", 26), fill=FG3)
    d.text((M + 152, 576), "Edited by Rick Thomas", font=font("DMSans-Regular.ttf", 26), fill=FG3)
    uf = font("DMSans-Medium.ttf", 44)
    d.text((W - M - d.textlength(URL, font=uf), 540), URL, font=uf, fill=FG, anchor="lm")
    return img


def readme_banner():
    W, H, M = 1200, 340, 56
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    kf = font("DMSans-Medium.ttf", 20)
    tracked(d, ((W - tracked_width(d, KICKER, kf, 3)) / 2, 30), KICKER, kf, FG3, 3)
    d.line([(M, 68), (W - M, 68)], fill=RULE, width=1)
    masthead(d, W, 82, 104)
    d.line([(M, 216), (W - M, 216)], fill=FG, width=2)
    tf = font("SourceSerif4-Regular.ttf", 34)
    line = " ".join(TAGLINE)
    d.text(((W - d.textlength(line, font=tf)) / 2, 238), line, font=tf, fill=FG2)
    uf = font("DMSans-Medium.ttf", 24)
    d.text(((W - d.textlength(URL, font=uf)) / 2, 292), URL, font=uf, fill=FG3)
    return img


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "assets"))
    out = Path(ap.parse_args().out)
    card = out / "github-social.png"
    github_card().save(card, "PNG", optimize=True)
    print(f"Wrote {card} ({card.stat().st_size // 1024} KB)")
    banner = out / "readme-banner.png"
    readme_banner().save(banner, "PNG", optimize=True)
    print(f"Wrote {banner} ({banner.stat().st_size // 1024} KB)")
