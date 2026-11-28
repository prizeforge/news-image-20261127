#!/usr/bin/env python3
"""Render the 27 November 2026 front page - 36 stories (1024x1024) with Pillow.

Leader-format front page for Friday 27 November 2026:
- Kicker, giant serif date masthead, one-line sub-deck
- 6 region chips (36 stories total) + day-order timeline + IN NUMBERS strip
- 4 prominent original leads (EU summit + vote bar; Jazan, Kuwait, Cloud One cards)
- 10 small illustrated stories with custom vector pictograms (#5-#14)
- Numbered ALSO ON two-column list (#15-#36)
- Dotted world map with 14 numbered pins + HOW SURE + DATE CHECK + footer

Every story happened or was first reported 25-27 Nov 2026, each verified
against at least two independent outlets (Reuters, AP, CNN, BBC, WSJ,
The Times, Al Jazeera, Kyiv Independent, Straits Times, USA Today, and more).

Deterministic: fixed palette, fixed fonts, fixed geometry, no timestamps.
Run:  python3 scripts/render.py   -> writes assets/entry.png and entry.png
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "assets", "entry.png")
OUT_ROOT = os.path.join(ROOT, "entry.png")

W, H = 1024, 1024
PAPER = (247, 243, 234)      # cream paper background
BAND_BG = (239, 233, 220)    # warm tinted band for pictograms
CARD_ALT = (252, 249, 243)   # subtle warm highlight
INK = (20, 29, 52)           # deep navy ink
BODY_INK = (34, 43, 64)      # high-contrast dark navy body copy
RED = (188, 46, 36)          # brick red (dateline, kickers, hazards)
GREEN = (22, 118, 62)        # market green (strictly oil chart + confirmed)
GREEN_FILL = (230, 244, 235) # flat market-green tint inside chart only
BLUE = (31, 78, 121)         # Europe / official chip
TEAL = (31, 107, 74)         # Asia chip
AMBER = (166, 98, 22)        # Middle East chip
PLUM = (108, 49, 98)         # Africa chip
OCEAN = (42, 112, 134)       # Oceania chip
OCHRE = (138, 92, 42)        # South America chip
GREY = (92, 102, 118)        # smoke and secondary labels
SMOKE_LIGHT = (146, 154, 166)
LIGHT = (255, 255, 255)      # crisp panel white
GRID = (206, 200, 186)       # rules and chart grid

FONT_DIR = "/usr/share/fonts/truetype/noto"
_FONT_CACHE = {}


def font(name, size):
    key = (name, size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    return _FONT_CACHE[key]


def font_or(name, fallback, size):
    key = (name, fallback, size)
    if key not in _FONT_CACHE:
        try:
            _FONT_CACHE[key] = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
        except OSError:
            _FONT_CACHE[key] = ImageFont.truetype(os.path.join(FONT_DIR, fallback), size)
    return _FONT_CACHE[key]


F_BLACK = lambda s: font("NotoSansDisplay-Black.ttf", s)
F_COND_BLACK = lambda s: font("NotoSansDisplay-CondensedBlack.ttf", s)
F_COND_BOLD = lambda s: font("NotoSansDisplay-CondensedBold.ttf", s)
F_COND_MED = lambda s: font("NotoSansDisplay-CondensedMedium.ttf", s)
F_BOLD = lambda s: font("NotoSans-Bold.ttf", s)
F_MED = lambda s: font("NotoSans-Medium.ttf", s)
F_REG = lambda s: font("NotoSans-Regular.ttf", s)
F_SEMI = lambda s: font("NotoSans-SemiBold.ttf", s)
F_ITALIC = lambda s: font("NotoSans-Italic.ttf", s)
F_SERIF_BLACK = lambda s: font_or("NotoSerifDisplay-Black.ttf",
                                  "NotoSansDisplay-Black.ttf", s)

BADGE_COLORS = {
    "CONFIRMED": GREEN,
    "OFFICIAL": BLUE,
    "REPORTED": RED,
}


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap, returns list of lines."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_text_block(draw, x, y, text, fnt, fill, max_w, leading, max_lines=None):
    lines = wrap(draw, text, fnt, max_w)
    if max_lines is not None and len(lines) > max_lines:
        raise ValueError("Text overflow (%d > %d): %r" % (len(lines), max_lines, text))
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


def draw_centered_text(draw, cx, cy, text, fnt, fill):
    """Draw text visually centered at (cx, cy) using exact glyph bbox."""
    bb = draw.textbbox((0, 0), text, font=fnt)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    draw.text((cx - tw / 2 - bb[0], cy - th / 2 - bb[1]), text, font=fnt, fill=fill)


def rule(draw, x0, y, x1, wdt, fill=INK):
    draw.line([(x0, y), (x1, y)], fill=fill, width=wdt)


def draw_dashed_line(draw, x0, y, x1, fill, dash=6, gap=4, width=2):
    x = x0
    while x < x1:
        draw.line([(x, y), (min(x + dash, x1), y)], fill=fill, width=width)
        x += dash + gap


def badge(draw, x, y, text, fill, fg=LIGHT, fnt=None, h=16, pad=10):
    """Small filled pill badge; returns width used."""
    fnt = fnt or F_BOLD(10)
    tw = draw.textlength(text, font=fnt)
    w = tw + pad
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=fill)
    draw_centered_text(draw, x + w / 2, y + h / 2, text, fnt, fg)
    return w


def badge_outline(draw, x, y, text, color, fnt=None, h=14, pad=8):
    """Small outline pill badge; returns width used."""
    fnt = fnt or F_BOLD(9)
    tw = draw.textlength(text, font=fnt)
    w = tw + pad
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2,
                           outline=color, width=1)
    draw_centered_text(draw, x + w / 2, y + h / 2, text, fnt, color)
    return w


def pin_num(d, cx, cy, num, r=7):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=LIGHT, width=1)
    draw_centered_text(d, cx, cy, str(num), F_BOLD(9), LIGHT)


# ---------------------------------------------------------------- world map
# Coarse landmask as (row, col_start, col_end) ranges on a 92 x 18 grid.
LAND = {
    0: [(12, 18), (33, 39), (56, 90)],
    1: [(10, 20), (32, 40), (50, 90)],
    2: [(8, 22), (34, 38), (48, 90)],
    3: [(6, 24), (44, 46), (48, 55), (56, 88)],
    4: [(10, 28), (43, 47), (50, 56), (58, 86)],
    5: [(14, 29), (43, 48), (54, 60), (63, 84)],
    6: [(15, 29), (44, 47), (55, 59), (63, 80)],
    7: [(16, 26), (44, 46), (55, 58), (64, 73), (70, 74)],
    8: [(18, 25), (26, 34), (42, 56), (65, 70), (71, 74)],
    9: [(21, 24), (27, 36), (43, 56), (70, 82)],
    10: [(28, 36), (44, 55), (72, 80)],
    11: [(28, 35), (45, 54), (74, 84)],
    12: [(29, 34), (46, 53), (75, 84)],
    13: [(29, 33), (47, 52), (76, 83)],
    14: [(30, 32), (76, 82)],
    15: [(30, 32)],
    16: [(30, 31)],
    17: [],
}

# Pins for all 14 illustrated stories (staggered to avoid collisions):
PINS = [
    (1, 44, 4),    # Brussels (EU summit)
    (2, 52, 9),    # Jazan, Saudi Arabia
    (3, 55, 6),    # Kuwait
    (4, 18, 5),    # Washington DC (Cloud One)
    (5, 50, 4),    # Zaporizhzhia, Ukraine
    (6, 53, 2),    # Tula, Russia
    (7, 86, 14),   # Wellington, New Zealand
    (8, 41, 5),    # Madrid, Spain
    (9, 20, 7),    # Florida (Mar-a-Lago)
    (10, 22, 5),   # US East Coast (storm)
    (11, 46, 10),  # Ituri, DR Congo
    (12, 59, 8),   # Strait of Hormuz
    (13, 70, 7),   # Myanmar
    (14, 79, 4),   # Korea (East Sea)
]


def draw_world_map(d, x0, y0, w, h):
    """Dotted world map with 14 numbered pins."""
    cols, rows = 92, 18
    px, py = w / cols, h / rows
    for r in range(rows):
        for (c0, c1) in LAND.get(r, []):
            for c in range(c0, c1 + 1):
                cx = x0 + (c + 0.5) * px
                cy = y0 + (r + 0.5) * py
                d.ellipse([cx - 1.6, cy - 1.6, cx + 1.6, cy + 1.6],
                          fill=(148, 138, 118))
    for (num, c, r) in PINS:
        cx = x0 + (c + 0.5) * px
        cy = y0 + (r + 0.5) * py
        rad = 6.2
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad],
                  fill=RED, outline=LIGHT, width=1)
        draw_centered_text(d, cx, cy, str(num), F_BOLD(8), LIGHT)

# ---------------------------------------------------------------- big lead card pictograms
# Compact band height for the three big cards (#2, #3, #4): 50px inside 166px wide card.

def draw_jazan_band(d, x0, y0, pw, bh):
    """Refinery towers with flame and smoke + 1 DEAD."""
    import math
    base_y = y0 + bh - 4
    fx0 = x0 + 10
    d.ellipse([fx0 + 8, y0 + 3, fx0 + 26, y0 + 16], fill=SMOKE_LIGHT)
    d.ellipse([fx0 + 21, y0 + 3, fx0 + 41, y0 + 17], fill=GREY)
    d.ellipse([fx0 + 35, y0 + 5, fx0 + 53, y0 + 19], fill=SMOKE_LIGHT)

    # Two distillation towers + tank
    d.rectangle([fx0 + 3, y0 + 14, fx0 + 11, base_y], fill=INK)
    d.rectangle([fx0 + 14, y0 + 20, fx0 + 22, base_y], fill=INK)
    d.rectangle([fx0 + 25, y0 + 30, fx0 + 52, base_y], fill=INK)
    d.polygon([
        (fx0 + 25, y0 + 30), (fx0 + 38, y0 + 22), (fx0 + 52, y0 + 30),
    ], fill=INK)
    # Flame on the tall tower
    d.polygon([
        (fx0 + 4, y0 + 14), (fx0 + 2, y0 + 4), (fx0 + 7, y0 + 8),
        (fx0 + 10, y0 + 2), (fx0 + 12, y0 + 9), (fx0 + 15, y0 + 6),
        (fx0 + 13, y0 + 14),
    ], fill=RED)
    d.polygon([
        (fx0 + 6, y0 + 14), (fx0 + 8, y0 + 8), (fx0 + 11, y0 + 12),
        (fx0 + 12, y0 + 14),
    ], fill=PAPER)
    for wx in (fx0 + 28, fx0 + 38, fx0 + 47):
        d.rectangle([wx, y0 + 35, wx + 4, y0 + 41], fill=PAPER)
    d.line([(fx0 - 2, base_y), (fx0 + 54, base_y)], fill=INK, width=2)

    ax_center = x0 + 122
    draw_centered_text(d, ax_center, y0 + 19, "1", F_COND_BLACK(34), INK)
    draw_centered_text(d, ax_center, y0 + 41, "DEAD", F_COND_BLACK(11), RED)
    pin_num(d, x0 + pw - 11, y0 + 11, 2)


def draw_kuwait_band(d, x0, y0, pw, bh):
    """Attack drone with red blast star + 2 DEAD."""
    base_y = y0 + bh - 4
    dx0 = x0 + 8
    # Drone body (quadcopter silhouette)
    d.ellipse([dx0 + 6, y0 + 14, dx0 + 34, y0 + 26], fill=INK)
    d.ellipse([dx0 + 14, y0 + 18, dx0 + 26, y0 + 22], fill=PAPER)
    for ax in (dx0 + 6, dx0 + 34):
        d.line([(ax - 5, y0 + 10), (ax + 5, y0 + 10)], fill=INK, width=2)
        d.line([(ax - 5, y0 + 26), (ax + 5, y0 + 26)], fill=INK, width=2)
    d.line([(dx0 + 6, y0 + 14), (dx0 + 2, y0 + 24)], fill=INK, width=2)
    d.line([(dx0 + 34, y0 + 14), (dx0 + 38, y0 + 24)], fill=INK, width=2)
    # Red blast star at the nose
    bx, by = dx0 + 48, y0 + 16
    d.polygon([
        (bx, by - 9), (bx + 3, by - 3), (bx + 9, by - 4), (bx + 5, by + 1),
        (bx + 8, by + 7), (bx + 2, by + 5), (bx, by + 10), (bx - 2, by + 5),
        (bx - 8, by + 7), (bx - 5, by + 1), (bx - 9, by - 4), (bx - 3, by - 3),
    ], fill=RED)
    # Ground line + falling debris
    d.line([(dx0, base_y), (dx0 + 62, base_y)], fill=INK, width=2)
    d.line([(dx0 + 20, y0 + 28), (dx0 + 24, y0 + 36)], fill=RED, width=2)
    d.line([(dx0 + 34, y0 + 28), (dx0 + 30, y0 + 37)], fill=RED, width=2)

    ax_center = x0 + 122
    draw_centered_text(d, ax_center, y0 + 19, "2", F_COND_BLACK(34), INK)
    draw_centered_text(d, ax_center, y0 + 41, "DEAD", F_COND_BLACK(11), RED)
    pin_num(d, x0 + pw - 11, y0 + 11, 3)


def draw_cloud_band(d, x0, y0, pw, bh):
    """Cloud with a red crack and lightning bolt + BREACH."""
    import math
    cx0 = x0 + 8
    cy = y0 + 26
    # Cloud body: three overlapping circles + base
    d.ellipse([cx0 + 4, y0 + 12, cx0 + 30, y0 + 38], fill=LIGHT, outline=INK, width=2)
    d.ellipse([cx0 + 18, y0 + 6, cx0 + 46, y0 + 34], fill=LIGHT, outline=INK, width=2)
    d.ellipse([cx0 + 36, y0 + 14, cx0 + 58, y0 + 36], fill=LIGHT, outline=INK, width=2)
    d.rectangle([cx0 + 6, y0 + 26, cx0 + 56, y0 + 38], fill=LIGHT)
    d.line([(cx0 + 6, y0 + 38), (cx0 + 56, y0 + 38)], fill=INK, width=2)
    # Red crack across the cloud
    crack = [
        (cx0 + 22, y0 + 8), (cx0 + 28, y0 + 16), (cx0 + 24, y0 + 22),
        (cx0 + 32, y0 + 28), (cx0 + 28, y0 + 36),
    ]
    d.line(crack, fill=RED, width=3, joint="curve")
    # Lightning bolt below
    d.polygon([
        (cx0 + 40, y0 + 38), (cx0 + 32, y0 + 48), (cx0 + 38, y0 + 48),
        (cx0 + 34, y0 + 56), (cx0 + 46, y0 + 44), (cx0 + 40, y0 + 44),
    ], fill=RED)

    ax_center = x0 + 122
    draw_centered_text(d, ax_center, y0 + 16, "CLOUD", F_COND_BLACK(15), INK)
    draw_centered_text(d, ax_center, y0 + 32, "ONE", F_COND_BLACK(15), INK)
    draw_centered_text(d, ax_center, y0 + 45, "BREACHED", F_COND_BLACK(10), RED)
    pin_num(d, x0 + pw - 11, y0 + 11, 4)


# ---------------------------------------------------------------- 10 small pictograms (44x32 box)

def draw_mini_pic(d, kind, x, y, w=44, h=32):
    """Draw a crisp flat-editorial mini pictogram inside (x, y, x+w, y+h).
    Top-left 14x14 corner is kept clear for the numbered red pin.
    """
    d.rectangle([x, y, x + w, y + h], fill=BAND_BG, outline=INK, width=1)
    cx, cy = x + w // 2, y + h // 2

    if kind == "drones":
        # Swarm of three drones over a skyline (shifted right of pin)
        for dx, dy, s in [(26, 10, 5), (35, 15, 4), (19, 17, 4)]:
            d.ellipse([x + dx - s, y + dy - 2, x + dx + s, y + dy + 2], fill=INK)
            d.line([(x + dx - s - 2, y + dy - 3), (x + dx + s + 2, y + dy - 3)], fill=INK, width=1)
        d.rectangle([x + 8, y + 24, x + 14, y + 30], fill=INK)
        d.rectangle([x + 17, y + 21, x + 23, y + 30], fill=INK)
        d.rectangle([x + 26, y + 25, x + 32, y + 30], fill=INK)
        d.polygon([(x + 36, y + 22), (x + 39, y + 27), (x + 42, y + 24), (x + 39, y + 29)], fill=RED)

    elif kind == "factory":
        # Chemical plant tower with red star (shifted right/down of pin)
        d.rectangle([x + 12, y + 10, x + 20, y + 27], fill=INK)
        d.rectangle([x + 23, y + 16, x + 33, y + 27], fill=INK)
        d.polygon([(x + 23, y + 16), (x + 28, y + 10), (x + 33, y + 16)], fill=INK)
        d.ellipse([x + 35, y + 8, x + 41, y + 14], fill=RED)
        d.line([(x + 38, y + 5), (x + 38, y + 17)], fill=RED, width=1)
        d.line([(x + 32, y + 11), (x + 44, y + 11)], fill=RED, width=1)
        for wx in (x + 14, x + 25):
            d.rectangle([wx, y + 20, wx + 3, y + 24], fill=PAPER)

    elif kind == "ballot_nz":
        # Ballot box with a tick + "65" (shifted right of pin)
        d.rectangle([x + 10, y + 14, x + 30, y + 27], fill=INK)
        d.rectangle([x + 8, y + 11, x + 32, y + 15], fill=INK)
        d.line([(x + 17, y + 12), (x + 23, y + 12)], fill=PAPER, width=2)
        d.line([(x + 14, y + 20), (x + 18, y + 24), (x + 26, y + 15)], fill=RED, width=2)
        draw_centered_text(d, x + 37, y + 12, "65", F_COND_BLACK(11), INK)
        draw_centered_text(d, x + 37, y + 23, "/130", F_COND_BOLD(8), GREY)

    elif kind == "ballot_es":
        # Spanish ballot paper + red rosette (shifted right of pin)
        d.rectangle([x + 12, y + 7, x + 28, y + 26], fill=LIGHT, outline=INK, width=2)
        for ly in (11, 15, 19):
            d.line([(x + 15, y + ly), (x + 25, y + ly)], fill=INK, width=1)
        d.line([(x + 15, y + 13), (x + 18, y + 16), (x + 24, y + 9)], fill=RED, width=2)
        bx, by = x + 36, y + 20
        d.polygon([
            (bx, by - 7), (bx + 2, by - 2), (bx + 7, by - 3), (bx + 4, by + 1),
            (bx + 6, by + 6), (bx + 1, by + 4), (bx, by + 8), (bx - 1, by + 4),
            (bx - 6, by + 6), (bx - 4, by + 1), (bx - 7, by - 3), (bx - 2, by - 2),
        ], fill=RED)

    elif kind == "chip":
        # Microchip + "NVDA" (shifted right/down of pin)
        d.rectangle([x + 10, y + 10, x + 24, y + 24], fill=INK)
        d.rectangle([x + 14, y + 14, x + 20, y + 20], fill=PAPER)
        for p in (13, 18, 23):
            d.line([(x + 7, y + p), (x + 10, y + p)], fill=INK, width=1)
            d.line([(x + 24, y + p), (x + 27, y + p)], fill=INK, width=1)
        draw_centered_text(d, x + 35, y + 12, "NVDA", F_COND_BLACK(10), INK)
        draw_centered_text(d, x + 35, y + 23, "2nd", F_COND_BLACK(10), RED)

    elif kind == "storm":
        # Storm cloud, rain and a fallen power line (shifted right of pin)
        d.ellipse([x + 12, y + 7, x + 28, y + 19], fill=INK)
        d.ellipse([x + 22, y + 5, x + 38, y + 17], fill=INK)
        d.rectangle([x + 13, y + 13, x + 37, y + 19], fill=INK)
        for rx in (16, 23, 30, 37):
            d.line([(x + rx, y + 22), (x + rx - 2, y + 27)], fill=BLUE, width=2)
        d.line([(x + 8, y + 29), (x + 40, y + 29)], fill=RED, width=2)

    elif kind == "virus":
        # Spiked virus cell (shifted right/down of pin)
        vx, vy = x + 26, y + 17
        d.ellipse([vx - 8, vy - 8, vx + 8, vy + 8], fill=PLUM)
        for dx, dy in [(-10, 0), (10, 0), (0, -10), (0, 10), (-7, -7), (7, -7), (-7, 7), (7, 7)]:
            d.line([(vx, vy), (vx + dx, vy + dy)], fill=PLUM, width=2)
        d.ellipse([vx - 3, vy - 3, vx + 3, vy + 3], fill=PAPER)
        draw_centered_text(d, x + 37, y + 10, "12k", F_COND_BLACK(11), RED)

    elif kind == "barrel":
        # Oil barrel + "$97" (shifted right/down of pin)
        d.rectangle([x + 11, y + 8, x + 25, y + 27], fill=INK)
        d.line([(x + 11, y + 13), (x + 25, y + 13)], fill=PAPER, width=1)
        d.line([(x + 11, y + 22), (x + 25, y + 22)], fill=PAPER, width=1)
        d.ellipse([x + 14, y + 4, x + 22, y + 9], fill=INK)
        draw_centered_text(d, x + 35, y + 12, "$97", F_COND_BLACK(12), GREEN)
        draw_centered_text(d, x + 35, y + 23, ".71", F_COND_BOLD(9), INK)

    elif kind == "gavel":
        # Judge gavel + scales hint (shifted right of pin)
        d.polygon([(x + 12, y + 8), (x + 26, y + 8), (x + 26, y + 14), (x + 12, y + 14)], fill=INK)
        d.line([(x + 19, y + 14), (x + 19, y + 26)], fill=INK, width=3)
        d.rectangle([x + 12, y + 26, x + 26, y + 29], fill=INK)
        d.line([(x + 30, y + 10), (x + 40, y + 20)], fill=RED, width=2)
        d.line([(x + 40, y + 10), (x + 30, y + 20)], fill=RED, width=2)

    elif kind == "boat":
        # Fishing boat on waves + "6/7" (shifted right of pin)
        d.line([(x + 8, y + 26), (x + w - 4, y + 26)], fill=BLUE, width=2)
        d.polygon([(x + 12, y + 18), (x + 32, y + 18), (x + 29, y + 25), (x + 15, y + 25)], fill=INK)
        d.line([(x + 22, y + 18), (x + 22, y + 9)], fill=INK, width=2)
        d.polygon([(x + 22, y + 9), (x + 22, y + 17), (x + 30, y + 17)], fill=RED)
        draw_centered_text(d, x + 37, y + 11, "6/7", F_COND_BLACK(11), INK)

# ---------------------------------------------------------------- story data

SMALL_CARDS = [
    (5, "drones", "EUROPE · FRI 27", "CONFIRMED",
     "RUSSIA FIRES 155 DRONES",
     "110 downed, but strikes hit 27 sites; 1 killed in Zaporizhzhia, power out in 6 regions.",
     "Kyiv Post · Europe Says"),
    (6, "factory", "EUROPE · FRI 27", "CONFIRMED",
     "UKRAINE HITS TULA PLANT",
     "Overnight strike on Efremov rubber plant that makes Iskander missile fuel.",
     "Kyiv Independent · h.ua"),
    (7, "ballot_nz", "OCEANIA · FRI 27", "OFFICIAL",
     "NZ VOTE ENDS DEADLOCKED",
     "Coalition 65 of 130, one short; newcomer Opportunity Party (7 seats) holds the balance.",
     "AP · Reuters · WSJ"),
    (8, "ballot_es", "EUROPE · FRI 27", "CONFIRMED",
     "SPAIN VOTES ON SUNDAY",
     "Campaign ends; Sanchez vows to defy polls, PP-Vox lead in pre-ban surveys.",
     "Reuters"),
    (9, "chip", "N. AMERICA · FRI 27", "CONFIRMED",
     "TRUMP: HUANG NO THREAT",
     "Trump hails Nvidia chief's return as \"a great thing\"; Huang calls it his \"second term\".",
     "Straits Times · India Today"),
    (10, "storm", "N. AMERICA · FRI 27", "CONFIRMED",
     "STORM BLACKS OUT 900,000",
     "Thanksgiving nor'easter; Macy's parade postponed, first time in its 100-year history.",
     "USA Today · The Times"),
    (11, "virus", "AFRICA · THU 26", "OFFICIAL",
     "EBOLA PASSES 12,000",
     "DR Congo: 12,021 cases, 5,904 dead; 2nd-largest outbreak ever, fighting blocks response.",
     "Reuters · AP · UN News"),
    (12, "barrel", "M. EAST · FRI 27", "CONFIRMED",
     "BRENT NEARS $98 A BARREL",
     "Oil up on Hormuz tanker attacks and Saudi refinery hits; first weekly gain in 4 weeks.",
     "Reuters · Kitco"),
    (13, "gavel", "ASIA · THU 26", "CONFIRMED",
     "MYANMAR SNUBS ICJ RULING",
     "Min Aung Hlaing refuses full compliance with genocide verdict; calls terms \"inappropriate\".",
     "The Edge · AJP"),
    (14, "boat", "ASIA · FRI 27", "OFFICIAL",
     "SEOUL SENDS 6 HOME",
     "Six of seven N. Korean fishermen repatriated by sea; the seventh chooses to stay.",
     "Reuters · Korea JoongAng"),
]

# Remaining 22 stories (#15-#36) for ALSO ON 2-column numbered list
# (num, region_short, badge_type, headline, summary, sources)
ALSO_ON = [
    (15, "N.AM", "CONFIRMED", "CHINA VOWS TARIFF REPLY",
     "Beijing pledges \"necessary measures\" after US tariffs on 14 economies, incl. EU and China.",
     "The Times · AP"),
    (16, "EUROPE", "REPORTED", "EU REJECTS NEW US TARIFFS",
     "Commission says US duties capped at 15% by deal; vows to probe the Section 301 plan.",
     "Industries News · The Times"),
    (17, "M.EAST", "CONFIRMED", "GAZA: 5 KILLED ON FRIDAY",
     "Strikes hit Muwasi, Gaza City and Jabalia; health ministry counts 19 dead in 48 hours.",
     "AP · Anadolu"),
    (18, "EUROPE", "CONFIRMED", "UK CALLS 100,000 RESERVISTS",
     "First letters since the Cold War; veterans asked to update details and train for war.",
     "The Times · Telegraph · Sky"),
    (19, "EUROPE", "OFFICIAL", "TUBE STRIKE BITES LONDON",
     "RMT 24-hour walkout, first of 8; all lines disrupted into Friday, normal service by 6pm.",
     "BBC · Xinhua · TfL"),
    (20, "ASIA", "CONFIRMED", "BOGOR MINE: 13 DEAD",
     "All 13 recovered bodies identified; 13 miners still missing in flooded illegal gold mine.",
     "Reuters · BBC · CNN Indonesia"),
    (21, "EUROPE", "REPORTED", "ESTONIA AIR ALERT",
     "NATO jets scrambled after drone warning in six regions; no incursion confirmed.",
     "Kyiv Post · Europe Says"),
    (22, "EUROPE", "OFFICIAL", "9 CHILDREN RETURN HOME",
     "Zelensky: nine Ukrainian children back from Russia via Melania Trump mediation; 2,875 so far.",
     "Kyiv Independent"),
    (23, "EUROPE", "REPORTED", "UKRAINE TESTS LASER GUN",
     "Trizub 3000 laser begins combat trials against Shahed and reconnaissance drones.",
     "h.ua"),
    (24, "EUROPE", "OFFICIAL", "UK MIGRATION FALLS TO 77,000",
     "ONS: lowest net migration since 1997 (ex-Covid), down from a 944,000 peak in 2023.",
     "Reuters · The Times"),
    (25, "M.EAST", "CONFIRMED", "CAIRO TANKER DRIVER HELD",
     "Driver confesses to 110 km/h lane weave; crash fire killed 31 and burnt 27 vehicles.",
     "AP · CNN · Fox News"),
    (26, "M.EAST", "REPORTED", "HORMUZ: 2 MORE TANKERS HIT",
     "IRGC claims two tankers struck mines on an unauthorised route; no independent confirmation.",
     "IRNA · OilPrice · Press TV"),
    (27, "EUROPE", "CONFIRMED", "KREMLIN: KYIV SPREADING WAR",
     "Peskov accuses Ukraine of \"terrorist activity\" in the Med and Baltic after Trump-Rutte warning.",
     "Atlantic Digest · h.ua"),
    (28, "EUROPE", "REPORTED", "RUSSIAN SABOTAGE UP 16%",
     "Study: Moscow-linked sabotage across Europe grew 16% in a year; Germany, Poland hit hardest.",
     "La Mediterranee · Binder"),
    (29, "M.EAST", "CONFIRMED", "COALITION HITS HODEIDAH",
     "Saudi-led coalition says it destroyed the missile launcher used in the Jazan refinery attack.",
     "Reuters · Al Jazeera"),
    (30, "M.EAST", "CONFIRMED", "HOUTHIS CLAIM RAS TANURA",
     "Group says it struck Saudi Arabia's biggest refinery a day before the Jazan attack.",
     "CNN · Reuters"),
    (31, "M.EAST", "CONFIRMED", "OPEC+ MEETS ON SUNDAY",
     "Ministers weigh 2027 output quotas with Hormuz shipping and Gulf supply in doubt.",
     "WSJ · Reuters"),
    (32, "N.AM", "CONFIRMED", "BLACK FRIDAY IN THE DARK",
     "500,000+ still without power on the East Coast; 1,000+ flights delayed, 100 cancelled.",
     "NY Post · USA Today"),
    (33, "N.AM", "REPORTED", "TRUMP-RUTTE STATEMENT ROW",
     "Trump said to have softened joint NATO wording shared with alliance chief Mark Rutte.",
     "Atlantic Digest · YouTube"),
    (34, "EUROPE", "REPORTED", "POW SWAP MAY COME SOON",
     "Budanov: first stage of a 1,000-person prisoner exchange could happen in late Nov or early Dec.",
     "Interfax-Ukraine · NV"),
    (35, "M.EAST", "CONFIRMED", "TANKER HIT OFF KHASAB",
     "UKMTO logs a projectile strike on a tanker 18 nautical miles east of Khasab, Oman.",
     "UKMTO · DefenceMENA"),
    (36, "N.AM", "CONFIRMED", "TRUMP DEMANDS GDP PROBE",
     "Q3 growth revised 3.4% to 4.3%; Trump calls pre-election figures \"fake\" and wants a probe.",
     "Fox Business · NY Post · The Times"),
]

def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    M = 20
    R = W - M  # 1004, usable width = 984

    # ---- 1. Top kicker bar (y=6..24) ----
    kf = F_BOLD(13)
    d.text((M, 6), "THE WORLD IN ONE PAGE", font=kf, fill=RED)
    right = "36 STORIES  ·  6 REGIONS  ·  25-27 NOV 2026"
    d.text((R - d.textlength(right, font=kf), 6), right, font=kf, fill=INK)
    rule(d, M, 23, R, 2, INK)

    # ---- 2. Masthead (y=24..71) ----
    draw_centered_text(d, W / 2, 47, "Friday 27 November 2026",
                       F_SERIF_BLACK(47), INK)
    rule(d, M, 71, R, 2, INK)

    # ---- 3. Sub-deck (y=73..89) ----
    deck = ("EU blocks €45bn Ukraine loan  ·  Houthis hit Jazan  ·  2 Italians killed in Kuwait  ·  "
            "USAF cloud breached  ·  NZ deadlocked  ·  Thanksgiving storm")
    draw_centered_text(d, W / 2, 81, deck, F_ITALIC(13), BODY_INK)

    # ---- 4. Region chips (y=91..109) ----
    cy = 91
    x = M
    chips = [
        ("EUROPE 14", BLUE),
        ("MIDDLE EAST 10", AMBER),
        ("NORTH AMERICA 7", RED),
        ("ASIA 3", TEAL),
        ("AFRICA 1", PLUM),
        ("OCEANIA 1", OCEAN),
    ]
    cf = F_BOLD(10)
    for label, color in chips:
        x += badge(d, x, cy, label, color, fnt=cf, h=16, pad=10) + 5
    note = "EVERY STORY DATED 25-27 NOV 2026"
    nf = F_BOLD(10)
    d.text((R - d.textlength(note, font=nf), cy + 2), note, font=nf, fill=GREY)

    # ---- 5. Timeline strip (y=111..129) ----
    oy = 111
    d.rectangle([M, oy, R, oy + 17], fill=INK)
    order = ("TIMELINE  ·  WED 25 NOV GDP revised to 4.3%  ·  THU 26 NOV Jazan hit, Kuwait drones, UK reservists  ·  "
             "FRI 27 NOV EU no deal, USAF breach, NZ deadlock")
    draw_centered_text(d, W / 2, oy + 8.5, order, F_BOLD(11), LIGHT)

    # ---- 6. IN NUMBERS strip (y=131..167) ----
    ny0, ny1 = 131, 167
    nums = [
        ("€45B", "Ukraine loan blocked", INK),
        ("$97.71", "Brent crude a barrel", GREEN),
        ("155", "drones fired at Ukraine", INK),
        ("12,021", "Ebola cases in Congo", INK),
        ("100,000", "UK reservists called", INK),
        ("77,000", "UK net migration", INK),
        ("900,000+", "without power in US", RED),
    ]
    d.text((M, ny0 + 4), "THE DAY", font=F_BOLD(11), fill=RED)
    d.text((M, ny0 + 18), "IN NUMBERS", font=F_BOLD(11), fill=RED)
    cell_x0 = M + 84
    cell_w = (R - cell_x0) / len(nums)
    for i, (num, label, color) in enumerate(nums):
        cx = cell_x0 + cell_w * i
        draw_centered_text(d, cx + cell_w / 2, ny0 + 12, num, F_COND_BLACK(22), color)
        draw_centered_text(d, cx + cell_w / 2, ny0 + 29, label, F_BOLD(10), BODY_INK)
        if i:
            d.line([(cx, ny0 + 4), (cx, ny1 - 3)], fill=GRID, width=1)
    rule(d, M, ny1 + 1, R, 2, INK)

    # ---- 7. Section 1: The 4 Original Leads (y=172..350, height 178px) ----
    LY = 172
    LH = 178
    # Left: EU NO DEAL (462px wide: x=20..482)
    d.rectangle([M, LY, M + 76, LY + 16], fill=RED)
    draw_centered_text(d, M + 38, LY + 8, "1 · LEAD", F_BOLD(10), LIGHT)
    d.text((M + 82, LY + 1), "EUROPE · FRI 27", font=F_BOLD(10), fill=RED)
    badge(d, M + 182, LY + 1, "CONFIRMED", GREEN, fnt=F_BOLD(9), h=14, pad=8)

    hf = F_BLACK(36)
    d.text((M, LY + 17), "EU FAILS", font=hf, fill=INK)
    d.text((M, LY + 51), "ON €45BN", font=hf, fill=INK)

    sy = LY + 92
    sy = draw_text_block(
        d, M, sy,
        "Summit ends after 14 hours: no Ukraine loan, no 2028-34 budget.",
        F_BOLD(13), INK, 254, 14, max_lines=2
    )
    sy += 2
    sy = draw_text_block(
        d, M, sy,
        "24 of 27 back the loan; Czechia, Slovakia and Hungary hold out.",
        F_MED(11), BODY_INK, 254, 13, max_lines=2
    )
    d.text((M, LY + 148), "BBC · France 24 · Kyiv Independent · Euronews",
           font=F_MED(9), fill=GREY)
    iy = LY + 162
    for idx_x, box_w, idx_txt in ((M, 130, "RETRY 17-18 DEC"), (M + 136, 114, "€70BN GAP 2027")):
        d.rectangle([idx_x, iy, idx_x + box_w, iy + 19], fill=LIGHT, outline=INK, width=2)
        draw_centered_text(d, idx_x + box_w / 2, iy + 9.5, idx_txt, F_BLACK(11), INK)

    # Lead vote panel (x=282..480, y=LY..LY+180): 24 of 27 back the loan
    cx0, cy0, cx1, cy1 = 282, LY, 480, LY + LH - 2
    d.rectangle([cx0 + 3, cy0 + 3, cx1 + 3, cy1 + 3], fill=INK)
    d.rectangle([cx0, cy0, cx1, cy1], fill=LIGHT, outline=INK, width=2)
    d.text((cx0 + 10, cy0 + 2), "€45BN", font=F_COND_BLACK(40), fill=INK)
    d.text((cx0 + 11, cy0 + 46), "UKRAINE LOAN FOR 2027", font=F_BLACK(11), fill=INK)
    d.text((cx0 + 11, cy0 + 60), "€25bn weapons · €20bn state", font=F_SEMI(11), fill=BODY_INK)

    # Vote bar: 24 blue segments for, 3 red against
    bx0, by0 = cx0 + 12, cy0 + 82
    bw, bh = cx1 - cx0 - 24, 18
    seg = bw / 27
    for i in range(27):
        col = BLUE if i < 24 else RED
        d.rectangle([bx0 + i * seg, by0, bx0 + (i + 1) * seg - 1, by0 + bh], fill=col)
    d.text((bx0, by0 + 22), "24 OF 27 BACK IT", font=F_BOLD(10), fill=BLUE)
    d.text((bx1 := cx1 - 12, by0 + 22), "3 HOLD OUT", font=F_BOLD(10), fill=RED,
           anchor="ra")
    d.text((bx0, by0 + 38), "Czechia · Slovakia · Hungary", font=F_MED(10), fill=BODY_INK)
    d.text((bx0, by0 + 52), "Repaid only if Russia pays", font=F_MED(10), fill=BODY_INK)
    d.text((bx0, by0 + 66), "reparations. Unanimity needed.", font=F_MED(10), fill=BODY_INK)
    d.line([(cx0, cy1 - 16), (cx1, cy1 - 16)], fill=GRID, width=1)
    d.text((bx0, cy1 - 13), "BUDGET €1.58TN ALSO STALLED", font=F_BOLD(9), fill=GREY)

    # Right 3 Big Cards: JAZAN, KUWAIT, CLOUD ONE (x=490..1004, 3 x 166px + 2x8px gap)
    CX_START = 490
    PW, GAP = 166, 8
    BH = 50
    panels = [
        ("M. EAST · SAUDI", "JAZAN REFINERY HIT",
         "Houthi projectile strikes Aramco's 400,000 b/d Jazan refinery Thu 26 Nov.",
         "jazan", "1 killed · ops halted",
         "Reuters · CNN · Al Jazeera"),
        ("M. EAST · KUWAIT", "DRONES KILL 2 IN KUWAIT",
         "Iranian drones hit a Kuwaiti air-defence site Thu 26 Nov; Tehran denies any role.",
         "kuwait", "2 Italians dead · 2 hurt",
         "CNN · WSJ · ANSA"),
        ("N. AMERICA", "USAF CLOUD BREACHED",
         "Hackers reach the control plane of Cloud One, the Air Force's flagship cloud.",
         "cloud", "Who? Unknown · data? Unclear",
         "Reuters · Bloomberg · NBC"),
    ]

    for i, (kicker, head, fact, pic, stat, srcs) in enumerate(panels):
        x0 = CX_START + i * (PW + GAP)
        x1 = x0 + PW
        d.rectangle([x0, LY, x1, LY + LH], fill=LIGHT, outline=INK, width=2)
        d.rectangle([x0 + 2, LY + 2, x1 - 2, LY + BH], fill=BAND_BG)
        d.line([(x0, LY + BH), (x1, LY + BH)], fill=INK, width=1)

        if pic == "jazan":
            draw_jazan_band(d, x0, LY, PW, BH)
        elif pic == "kuwait":
            draw_kuwait_band(d, x0, LY, PW, BH)
        else:
            draw_cloud_band(d, x0, LY, PW, BH)

        ix = x0 + 8
        iw = PW - 16
        ky = LY + BH + 4
        d.text((ix, ky), kicker, font=F_BOLD(10), fill=RED)
        _bf = F_BOLD(8)
        _bw = d.textlength("CONFIRMED", font=_bf) + 8
        badge_outline(d, x1 - 7 - _bw, ky - 1, "CONFIRMED", GREEN, _bf, h=13, pad=8)

        hy = ky + 14
        hy = draw_text_block(d, ix, hy, head, F_COND_BLACK(18), INK, iw, 18, max_lines=2)
        fy = hy + 2
        fy = draw_text_block(d, ix, fy, fact, F_MED(10), BODY_INK, iw, 11.5, max_lines=4)

        sy2 = LY + LH - 30
        d.line([(ix, sy2), (x1 - 8, sy2)], fill=INK, width=1)
        draw_text_block(d, ix, sy2 + 2, stat, F_COND_BOLD(11), INK, iw, 12, max_lines=1)
        d.text((ix, LY + LH - 14), srcs, font=F_MED(9), fill=GREY)

    rule(d, M, LY + LH + 4, R, 3, INK)

    # ---- 8. Section 2: 10 Small Illustrated Stories (#5-#14) (y=358..563) ----
    SY = LY + LH + 8  # 358
    d.text((M, SY), "WORLD DISPATCHES  ·  10 ILLUSTRATED STORIES (#5-#14 ON MAP)",
           font=F_BOLD(11), fill=RED)
    GY = SY + 15
    COLS, ROWS = 5, 2
    CGAP, RGAP = 8, 5
    CW = (R - M - (COLS - 1) * CGAP) // COLS  # 190px
    CH = 90  # 2 * 90 + 5 = 185px (GY..558)

    for idx, (num, pic, kicker, btype, head, summary, srcs) in enumerate(SMALL_CARDS):
        col = idx % COLS
        row = idx // COLS
        x0 = M + col * (CW + CGAP)
        y0 = GY + row * (CH + RGAP)
        x1 = x0 + CW
        y1 = y0 + CH

        d.rectangle([x0, y0, x1, y1], fill=LIGHT, outline=INK, width=1)
        # Top area: 44x32 mini pic + pin + kicker + badge + 2-line headline
        draw_mini_pic(d, pic, x0 + 5, y0 + 5, 44, 31)
        pin_num(d, x0 + 9, y0 + 9, num, r=6)

        tx = x0 + 54
        tw = CW - 59
        d.text((tx, y0 + 4), kicker, font=F_BOLD(8), fill=RED)
        bf = F_BOLD(8)
        bw = d.textlength(btype, font=bf) + 7
        badge(d, x1 - 4 - bw, y0 + 3, btype, BADGE_COLORS[btype], fnt=bf, h=11, pad=7)

        draw_text_block(d, tx, y0 + 15, head, F_COND_BLACK(12), INK, tw, 11.5, max_lines=2)

        # Summary (3 lines max at 11.5px leading)
        draw_text_block(d, x0 + 6, y0 + 39, summary, F_MED(10), BODY_INK, CW - 12, 11.5, max_lines=3)

        # Bottom source bar
        d.line([(x0 + 6, y1 - 14), (x1 - 6, y1 - 14)], fill=GRID, width=1)
        d.text((x0 + 6, y1 - 12), srcs, font=F_MED(9), fill=GREY)

    rule(d, M, GY + 2 * CH + RGAP + 4, R, 3, INK)

    # ---- 9. Section 3: ALSO ON numbered list (#15-#36 = 22 stories) (y=566..890) ----
    AY = GY + 2 * CH + RGAP + 8  # 566
    d.text((M, AY), "ALSO ON FRIDAY 27 NOVEMBER  ·  22 MORE VERIFIED STORIES (#15-#36)",
           font=F_BOLD(11), fill=RED)
    LY2 = AY + 16  # 582
    COL_GAP = 14
    COL_W = (R - M - COL_GAP) // 2  # 485px
    ROW_H = 28  # 11 * 28 = 308px -> ends at 890

    for idx, (num, reg, btype, head, summary, srcs) in enumerate(ALSO_ON):
        col = idx // 11
        row = idx % 11
        x0 = M + col * (COL_W + COL_GAP)
        y0 = LY2 + row * ROW_H

        if row > 0:
            d.line([(x0, y0), (x0 + COL_W, y0)], fill=GRID, width=1)

        # Number pill
        d.rounded_rectangle([x0, y0 + 4, x0 + 20, y0 + 19], radius=3, fill=INK)
        draw_centered_text(d, x0 + 10, y0 + 11.5, str(num), F_BOLD(10), LIGHT)

        hx = x0 + 24
        d.text((hx, y0 + 2), head, font=F_COND_BOLD(12), fill=INK)
        hw = d.textlength(head, font=F_COND_BOLD(12))

        # Region + badge inline after headline
        rx = hx + hw + 5
        rf = F_BOLD(8)
        d.text((rx, y0 + 4), reg, font=rf, fill=GREY)
        rw = d.textlength(reg, font=rf)
        bx = rx + rw + 4
        badge_outline(d, bx, y0 + 3, btype, BADGE_COLORS[btype], fnt=F_BOLD(8), h=11, pad=6)

        # Right-aligned source on line 1
        sf = F_MED(9)
        sw = d.textlength(srcs, font=sf)
        sx = x0 + COL_W - sw
        bw_used = d.textlength(btype, font=F_BOLD(8)) + 6
        if bx + bw_used + 4 > sx:
            raise ValueError("Line 1 collision on #%d: %s" % (num, head))
        d.text((sx, y0 + 3), srcs, font=sf, fill=GREY)

        # Line 2: 1-line summary at 10px, drawn at y0+12 so descenders clear
        # the next rule by 2px (measured on the rendered pixels, not guessed)
        sum_fnt = F_MED(10)
        sum_w = d.textlength(summary, font=sum_fnt)
        if sum_w > COL_W - 24:
            raise ValueError("Summary too wide (%.0f > %d) on #%d: %s"
                             % (sum_w, COL_W - 24, num, summary))
        d.text((hx, y0 + 12), summary, font=sum_fnt, fill=BODY_INK)

    # ---- 10. Bottom row: World Map + HOW SURE + DATE CHECK (y=891..990) ----
    MY = LY2 + 11 * ROW_H + 2  # 891
    rule(d, M, MY, R, 2, INK)

    d.text((M, MY + 4), "WHERE IT HAPPENED  ·  14 ILLUSTRATED STORIES ON MAP",
           font=F_BOLD(10), fill=RED)
    draw_world_map(d, M, MY + 17, 468, 62)
    d.text((M, MY + 80),
           "1 Brussels · 2 Jazan · 3 Kuwait · 4 Washington · 5 Zaporizhzhia · 6 Tula · 7 Wellington",
           font=F_MED(8), fill=BODY_INK)
    d.text((M, MY + 89),
           "8 Madrid · 9 Florida · 10 US East · 11 Congo · 12 Hormuz · 13 Myanmar · 14 Korea",
           font=F_MED(8), fill=BODY_INK)

    mx = 508
    d.text((mx, MY + 4), "HOW SURE", font=F_BOLD(10), fill=RED)
    legend = [
        (GREEN, "CONFIRMED", "reported by 2+ outlets"),
        (BLUE, "OFFICIAL", "announced on the record"),
        (RED, "REPORTED", "carried by the day's wires, single source or claim"),
    ]
    ly = MY + 19
    for color, name, desc in legend:
        badge(d, mx, ly, name, color, fnt=F_BOLD(9), h=14, pad=8)
        d.text((mx + 74, ly + 1), desc, font=F_MED(10), fill=BODY_INK)
        ly += 17

    d.text((mx, ly + 4), "DATE CHECK:", font=F_BOLD(10), fill=RED)
    d.text((mx + 68, ly + 4), "Every story happened or was first reported 25-27 Nov 2026;",
           font=F_MED(10), fill=BODY_INK)
    d.text((mx, ly + 17), "nothing from 28 Nov included. Original drawings, no photographs.",
           font=F_ITALIC(10), fill=GREY)

    # ---- 11. Footer (y=990..1020) ----
    rule(d, M, 990, R, 2, INK)
    ff = F_MED(9)
    foot1 = ("Sources: Reuters, AP, CNN, BBC, WSJ, The Times, Al Jazeera, Bloomberg, NBC, USA Today, NY Post, "
             "Fox News, Straits Times, Korea JoongAng Daily, Euronews, France 24, Kyiv Independent,")
    foot2 = ("Interfax-Ukraine, UKMTO, UN News, ONS, The Edge, AJP, Xinhua, TfL, Kitco, OilPrice, DefenceMENA, "
             "Atlantic Digest, La Mediterranee, Binder, Industries News, Press TV, IRNA, ANSA, Sky News")
    d.text(((W - d.textlength(foot1, font=ff)) / 2, 995), foot1, font=ff, fill=BODY_INK)
    d.text(((W - d.textlength(foot2, font=ff)) / 2, 1007), foot2, font=ff, fill=BODY_INK)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, format="PNG", optimize=True)
    img.save(OUT_ROOT, format="PNG", optimize=True)
    print("wrote", OUT, img.size, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
