#!/usr/bin/env python3
"""Generate the MØNTAN1 badge for the README. The README banner now comes from generate_github_card.py."""

import re
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = Path(__file__).resolve().parent.parent.parent
FONTS = Path(__file__).parent / "fonts"
ASSETS = REPO / "assets"
ASSETS.mkdir(exist_ok=True)

# --- Brand
BG = (5, 10, 18, 255)
GRID = (0, 212, 255, 18)
CYAN = (0, 212, 255)
CYAN_SOFT = (56, 189, 248)
WHITE = (255, 255, 255)
TEXT_DIM = (180, 195, 220)
RED_SLASH = (220, 38, 38)

# Extract WV polygon
import json
pairs = json.loads((REPO / "data" / "wv-outline.json").read_text())["ring"]
WV_COORDS = [(float(a), float(b)) for a, b in pairs]

# ============================================================
# 2. MØNTAN1.com BADGE (480x110, transparent bg)
# ============================================================
BW, BH = 480, 110
badge = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
bdraw = ImageDraw.Draw(badge)

font = ImageFont.truetype(str(FONTS / "InstrumentSerif-Regular.ttf"), 72)
text = "M0NTAN1.com"
TEXT_COLOR = (8, 18, 35, 255)  # dark, readable on white README

# Measure full text
bbox = bdraw.textbbox((0, 0), text, font=font)
text_w = bbox[2] - bbox[0]
text_h = bbox[3] - bbox[1]
text_top = bbox[1]
x0 = (BW - text_w) // 2
y0 = (BH - text_h) // 2 - text_top

bdraw.text((x0, y0), text, font=font, fill=TEXT_COLOR)

# Slash through "0" - it's the 2nd char (index 1)
w_M = font.getlength("M")
w_0 = font.getlength("0")
slash_x_start = x0 + w_M + w_0 * 0.08
slash_x_end   = x0 + w_M + w_0 * 0.92
# Slash goes from lower-left to upper-right (Scandinavian Ø style)
glyph_top = y0 + text_top + text_h * 0.10
glyph_bot = y0 + text_top + text_h * 0.85
bdraw.line(
    [(slash_x_start, glyph_bot), (slash_x_end, glyph_top)],
    fill=RED_SLASH + (255,), width=5,
)

badge.save(ASSETS / "montani-badge.png", "PNG", optimize=True)
print(f"Wrote {ASSETS / 'montani-badge.png'}")

# Also produce a dark-bg version for visibility on dark themes (GitHub dark mode)
badge_dark = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
bdraw2 = ImageDraw.Draw(badge_dark)
bdraw2.text((x0, y0), text, font=font, fill=(232, 237, 245, 255))  # light text
bdraw2.line(
    [(slash_x_start, glyph_bot), (slash_x_end, glyph_top)],
    fill=RED_SLASH + (255,), width=5,
)
badge_dark.save(ASSETS / "montani-badge-dark.png", "PNG", optimize=True)
print(f"Wrote {ASSETS / 'montani-badge-dark.png'}")
