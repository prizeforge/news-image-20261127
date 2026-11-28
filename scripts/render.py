#!/usr/bin/env python3
"""Draw the one-page newspaper for Friday 27 November 2026.

Everything here is drawn from scratch with Pillow: no photos, no
timestamps, no network. The output is deterministic, the same bytes
on every run. Run from the repo root:

    python3 scripts/render.py

It writes assets/entry.png and entry.png (identical files).
"""

import hashlib
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = Path("/usr/share/fonts/truetype/noto")

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 234)
INK = (20, 29, 52)
BODY = (34, 43, 64)
RED = (188, 46, 36)
GREEN = (22, 118, 62)
BLUE = (31, 78, 121)
TEAL = (31, 107, 74)
AMBER = (166, 98, 22)
PLUM = (108, 49, 98)
OCEAN = (42, 112, 134)
GREY = (92, 102, 118)
WHITE = (255, 255, 255)
GRID = (206, 200, 186)
BAND = (239, 233, 220)
DOT = (168, 156, 132)

W, H = 1024, 1024
MARGIN = 20
RIGHT = 1004

# ---------------------------------------------------------------- fonts
_CACHE = {}


def fnt(name, size):
    """Load a Noto face once, then reuse it."""
    key = (name, size)
    if key not in _CACHE:
        path = FONT_DIR / name
        if not path.exists():
            raise FileNotFoundError(f"missing font: {path}")
        _CACHE[key] = ImageFont.truetype(str(path), size)
    return _CACHE[key]


def serif_black(size):
    return fnt("NotoSerif-Black.ttf", size)


def sans_black(size):
    return fnt("NotoSans-Black.ttf", size)


def sans_bold(size):
    return fnt("NotoSans-Bold.ttf", size)


def sans_med(size):
    return fnt("NotoSans-Medium.ttf", size)


def sans_ital(size):
    return fnt("NotoSans-Italic.ttf", size)


def cond_black(size):
    return fnt("NotoSans-CondensedBlack.ttf", size)


def cond_bold(size):
    return fnt("NotoSans-CondensedBold.ttf", size)


# ---------------------------------------------------------------- text utils
def tw(draw, text, font):
    return draw.textlength(text, font=font)


def wrap(draw, text, font, width):
    """Greedy word wrap; returns a list of lines that fit `width`."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = f"{cur} {word}".strip()
        if tw(draw, trial, font) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_lines(draw, text, font, width, max_lines):
    """Wrap and raise if the text needs more than `max_lines` lines."""
    lines = wrap(draw, text, font, width)
    if len(lines) > max_lines:
        raise ValueError(f"text needs {len(lines)} lines, max {max_lines}: {text!r}")
    return lines


def draw_lines(draw, lines, x, y, font, fill, leading):
    for i, line in enumerate(lines):
        draw.text((x, y + i * leading), line, font=font, fill=fill)
    return y + len(lines) * leading


def centred(draw, text, cx, y, font, fill):
    draw.text((cx - tw(draw, text, font) / 2, y), text, font=font, fill=fill)


# ---------------------------------------------------------------- badges
def badge_solid(draw, x, y, label, colour, size=8):
    """Filled pill badge; returns its right edge."""
    font = sans_bold(size)
    w = int(tw(draw, label, font)) + 10
    h = size + 6
    draw.rounded_rectangle([x, y, x + w, y + h], radius=3, fill=colour)
    draw.text((x + 5, y + 3), label, font=font, fill=WHITE)
    return x + w


def badge_hollow(draw, x, y, label, colour, size=8):
    """Outline-only badge; returns its right edge."""
    font = sans_bold(size)
    w = int(tw(draw, label, font)) + 10
    h = size + 6
    draw.rounded_rectangle([x, y, x + w, y + h], radius=3, outline=colour, width=1)
    draw.text((x + 5, y + 3), label, font=font, fill=colour)
    return x + w


def badge_width(draw, label, size=8):
    return int(tw(draw, label, sans_bold(size))) + 10


BADGE_FILL = {"CONFIRMED": GREEN, "OFFICIAL": BLUE, "REPORTED": RED}


def draw_pin(draw, cx, cy, number, r=5):
    """Numbered red dot used on the map and on small pictograms."""
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=WHITE, width=1)
    label = str(number)
    font = sans_bold(7)
    draw.text(
        (cx - tw(draw, label, font) / 2, cy - 4),
        label,
        font=font,
        fill=WHITE,
    )

# ---------------------------------------------------------------- pictograms
# Every picture on the page is a few Pillow shapes. Each helper draws
# inside the box (x, y, w, h) it is given and nothing else.

def pic_refinery(draw, x, y, w, h):
    """Refinery towers with a flame: the Jazan strike."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    bx, by = x + 14, y + h - 16
    draw.rectangle([bx, by - 18, bx + 34, by], fill=INK)
    draw.rectangle([bx + 38, by - 26, bx + 52, by], fill=INK)
    draw.rectangle([bx + 56, by - 12, bx + 70, by], fill=INK)
    draw.polygon([(bx + 40, by - 26), (bx + 44, by - 38), (bx + 48, by - 26)],
                 fill=RED)
    draw.polygon([(bx + 42, by - 26), (bx + 44, by - 33), (bx + 46, by - 26)],
                 fill=(230, 150, 40))
    for cx, cy, r in ((bx + 10, by - 24, 4), (bx + 24, by - 28, 5),
                      (bx + 60, by - 18, 4)):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREY)
    draw.line([x + 6, by + 4, x + w - 6, by + 4], fill=INK, width=2)


def pic_drone_big(draw, x, y, w, h):
    """Quadcopter drone seen from the side: the Kuwait strike."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    cx, cy = x + w // 2, y + h // 2 + 2
    for sx in (-1, 1):
        draw.line([cx, cy, cx + sx * 34, cy - 12], fill=INK, width=3)
        draw.ellipse([cx + sx * 34 - 12, cy - 17, cx + sx * 34 + 12, cy - 9],
                     outline=INK, width=2)
        draw.line([cx + sx * 34 - 12, cy - 13, cx + sx * 34 + 12, cy - 13],
                  fill=INK, width=2)
    draw.ellipse([cx - 18, cy - 8, cx + 18, cy + 8], fill=INK)
    draw.ellipse([cx - 6, cy - 3, cx + 6, cy + 3], fill=RED)
    draw.rectangle([cx - 8, cy + 8, cx + 8, cy + 14], fill=GREY)
    draw.line([cx - 26, cy + 16, cx + 26, cy + 16], fill=GRID, width=1)


def pic_cloud_breach(draw, x, y, w, h):
    """Cloud over a server rack, cut by a lightning bolt."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    cx, cy = x + w // 2, y + 16
    for dx, dy, r in ((-16, 2, 9), (0, -4, 11), (16, 2, 9)):
        draw.ellipse([cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r],
                     fill=INK)
    draw.rectangle([cx - 24, cy, cx + 24, cy + 8], fill=INK)
    rx, ry = x + w - 52, y + h - 18
    draw.rectangle([rx, ry, rx + 26, ry + 14], fill=WHITE, outline=INK, width=1)
    for i in range(3):
        draw.line([rx + 4, ry + 3 + i * 4, rx + 12, ry + 3 + i * 4],
                  fill=INK, width=1)
        draw.ellipse([rx + 18, ry + 2 + i * 4, rx + 21, ry + 5 + i * 4],
                     fill=GREEN)
    draw.polygon([(cx + 26, y + 8), (cx + 16, y + 26), (cx + 22, y + 26),
                  (cx + 14, y + 40), (cx + 28, y + 22), (cx + 22, y + 22),
                  (cx + 32, y + 8)], fill=RED)


def pic_drones(draw, x, y, w, h):
    """Two small drones in formation."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    for cx, cy, s in ((x + 15, y + 12, 7), (x + 30, y + 21, 6)):
        draw.line([cx - s, cy - s, cx + s, cy + s], fill=INK, width=2)
        draw.line([cx - s, cy + s, cx + s, cy - s], fill=INK, width=2)
        draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=RED)
        for dx, dy in ((-s, -s), (s, -s), (-s, s), (s, s)):
            draw.ellipse([cx + dx - 2, cy + dy - 2, cx + dx + 2, cy + dy + 2],
                         outline=INK, width=1)


def pic_factory(draw, x, y, w, h):
    """Factory with a sawtooth roof and chimney."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    bx, by = x + 6, y + h - 6
    draw.polygon([(bx, by), (bx, by - 12), (bx + 10, by - 18), (bx + 20, by - 12),
                  (bx + 30, by - 18), (bx + 32, by - 12), (bx + 32, by)],
                 fill=INK)
    draw.rectangle([bx + 26, by - 24, bx + 31, by - 12], fill=INK)
    draw.ellipse([bx + 24, by - 28, bx + 30, by - 22], fill=GREY)
    draw.ellipse([bx + 28, by - 31, bx + 33, by - 26], fill=GREY)
    for wx in (bx + 4, bx + 14, bx + 23):
        draw.rectangle([wx, by - 7, wx + 5, by - 2], fill=(230, 150, 40))


def pic_ballot(draw, x, y, w, h, accent):
    """Ballot box with a paper slip and a tick."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    bx, by = x + 10, y + h - 7
    draw.rectangle([bx, by - 13, bx + 24, by], fill=accent)
    draw.rectangle([bx + 3, by - 16, bx + 21, by - 13], fill=INK)
    draw.polygon([(bx + 16, by - 26), (bx + 22, by - 26), (bx + 20, by - 15),
                  (bx + 14, by - 15)], fill=WHITE, outline=INK)
    draw.line([bx + 6, by - 8, bx + 10, by - 3], fill=WHITE, width=2)
    draw.line([bx + 10, by - 3, bx + 18, by - 11], fill=WHITE, width=2)


def pic_chip(draw, x, y, w, h):
    """Microchip with pins."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    cx, cy = x + w // 2, y + h // 2
    draw.rectangle([cx - 11, cy - 11, cx + 11, cy + 11], fill=INK)
    draw.rectangle([cx - 5, cy - 5, cx + 5, cy + 5], fill=TEAL)
    for i in (-1, 0, 1):
        draw.line([cx + i * 6, cy - 11, cx + i * 6, cy - 15], fill=INK, width=2)
        draw.line([cx + i * 6, cy + 11, cx + i * 6, cy + 15], fill=INK, width=2)
        draw.line([cx - 11, cy + i * 6, cx - 15, cy + i * 6], fill=INK, width=2)
        draw.line([cx + 11, cy + i * 6, cx + 15, cy + i * 6], fill=INK, width=2)


def pic_storm(draw, x, y, w, h):
    """Storm cloud, rain and a bolt."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    cx, cy = x + 20, y + 11
    for dx, dy, r in ((-8, 2, 7), (0, -3, 9), (9, 2, 7)):
        draw.ellipse([cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r],
                     fill=INK)
    draw.rectangle([cx - 15, cy, cx + 16, cy + 6], fill=INK)
    draw.polygon([(cx + 16, y + 10), (cx + 10, y + 20), (cx + 14, y + 20),
                  (cx + 8, y + 28), (cx + 18, y + 17), (cx + 14, y + 17),
                  (cx + 20, y + 10)], fill=(230, 150, 40))
    for rx in (x + 6, x + 14, x + 36):
        draw.line([rx, y + 22, rx - 2, y + 27], fill=BLUE, width=2)


def pic_virus(draw, x, y, w, h):
    """Spiked virus particle."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    cx, cy = x + w // 2, y + h // 2
    for k in range(10):
        ang = k * 36 * 3.14159 / 180
        x1, y1 = cx + 8 * _cos(ang), cy + 8 * _sin(ang)
        x2, y2 = cx + 14 * _cos(ang), cy + 14 * _sin(ang)
        draw.line([x1, y1, x2, y2], fill=PLUM, width=2)
        draw.ellipse([x2 - 2, y2 - 2, x2 + 2, y2 + 2], fill=PLUM)
    draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=PLUM)
    draw.ellipse([cx - 3, cy - 4, cx + 1, cy, ], fill=WHITE)
    draw.ellipse([cx + 2, cy + 2, cx + 5, cy + 5], fill=WHITE)


def _cos(a):
    import math
    return math.cos(a)


def _sin(a):
    import math
    return math.sin(a)


def pic_barrel(draw, x, y, w, h):
    """Oil barrel with a drip."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    bx, by = x + 13, y + 4
    draw.rounded_rectangle([bx, by, bx + 18, by + 24], radius=3, fill=INK)
    draw.line([bx, by + 7, bx + 18, by + 7], fill=GRID, width=2)
    draw.line([bx, by + 17, bx + 18, by + 17], fill=GRID, width=2)
    draw.ellipse([bx + 22, by + 22, bx + 26, by + 26], fill=AMBER)
    draw.line([bx + 24, by + 14, bx + 24, by + 22], fill=AMBER, width=2)


def pic_gavel(draw, x, y, w, h):
    """Judge's gavel, handle diagonal."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    draw.line([x + 8, y + h - 6, x + 32, y + 8], fill=(120, 72, 32), width=4)
    hx, hy = x + 28, y + 8
    draw.polygon([(hx - 10, hy - 3), (hx + 2, hy - 9), (hx + 10, hy - 1),
                  (hx - 2, hy + 5)], fill=INK)
    draw.rectangle([hx - 12, hy - 2, hx - 8, hy + 6], fill=INK)
    draw.rectangle([hx + 4, hy - 8, hx + 8, hy], fill=INK)
    draw.line([x + 6, y + h - 5, x + w - 6, y + h - 5], fill=INK, width=2)


def pic_boat(draw, x, y, w, h):
    """Small boat with mast, flag and waves."""
    draw.rectangle([x, y, x + w, y + h], fill=BAND)
    draw.polygon([(x + 8, y + 18), (x + 36, y + 18), (x + 30, y + 26),
                  (x + 14, y + 26)], fill=INK)
    draw.line([x + 22, y + 18, x + 22, y + 6], fill=INK, width=2)
    draw.polygon([(x + 22, y + 6), (x + 33, y + 10), (x + 22, y + 12)],
                 fill=RED)
    for i, wx in enumerate((x + 6, x + 16, x + 26, x + 34)):
        draw.arc([wx, y + 26, wx + 8, y + 31], 0, 180, fill=OCEAN, width=2)

# ---------------------------------------------------------------- top of page
def paint_header(draw):
    draw.text((MARGIN, 6), "THE WORLD IN ONE PAGE",
              font=sans_bold(13), fill=RED)
    right = "36 STORIES · 6 REGIONS · 25-27 NOV 2026"
    draw.text((RIGHT - tw(draw, right, sans_bold(12)), 7), right,
              font=sans_bold(12), fill=INK)
    draw.line([MARGIN, 23, RIGHT, 23], fill=INK, width=2)
    # Anchor on the middle of the 24..71 band: Noto Serif Black has
    # tall ascender/descender metrics, so top-anchoring would push
    # the descenders through the rule below. Size 42 keeps the ink
    # inside the band.
    draw.text((512, 47), "Friday 27 November 2026",
              font=serif_black(41), fill=INK, anchor="mm")
    draw.line([MARGIN, 71, RIGHT, 71], fill=INK, width=2)
    deck = ("EU blocks €45bn Ukraine loan · Houthis hit Jazan · "
            "2 Italians killed in Kuwait · USAF cloud breached · "
            "NZ deadlocked · Thanksgiving storm")
    centred(draw, deck, 512, 79, sans_ital(13), BODY)
    # region chips
    chips = [("EUROPE 14", BLUE), ("MIDDLE EAST 10", AMBER),
             ("NORTH AMERICA 7", RED), ("ASIA 3", TEAL),
             ("AFRICA 1", PLUM), ("OCEANIA 1", OCEAN)]
    cx = MARGIN
    for label, colour in chips:
        w = int(tw(draw, label, sans_bold(10))) + 14
        draw.rounded_rectangle([cx, 91, cx + w, 109], radius=4, fill=colour)
        draw.text((cx + 7, 95), label, font=sans_bold(10), fill=WHITE)
        cx += w + 6
    note = "EVERY STORY DATED 25-27 NOV 2026"
    draw.text((RIGHT - tw(draw, note, sans_bold(10)), 95), note,
              font=sans_bold(10), fill=BODY)
    # dark timeline band
    draw.rectangle([MARGIN, 111, RIGHT, 129], fill=INK)
    timeline = ("TIMELINE · WED 25 NOV GDP revised to 4.3% · THU 26 NOV "
                "Jazan hit, Kuwait drones, UK reservists · FRI 27 NOV "
                "EU no deal, USAF breach, NZ deadlock")
    centred(draw, timeline, 512, 115, sans_bold(11), WHITE)


NUMBERS = [
    ("€45B", "Ukraine loan blocked"),
    ("$97.71", "Brent crude a barrel"),
    ("155", "drones fired at Ukraine"),
    ("12,021", "Ebola cases in Congo"),
    ("100,000", "UK reservists called"),
    ("77,000", "UK net migration"),
    ("900,000+", "without power in US"),
]


def paint_numbers(draw):
    label_lines = ["THE DAY IN", "NUMBERS"]
    draw_lines(draw, label_lines, MARGIN, 136, sans_bold(11), RED, 13)
    x0, x1 = 132, RIGHT
    cell_w = (x1 - x0) / len(NUMBERS)
    for i, (big, small) in enumerate(NUMBERS):
        cx = x0 + i * cell_w
        if i:
            draw.line([cx - 4, 134, cx - 4, 164], fill=GRID, width=1)
        draw.text((cx, 132), big, font=cond_black(22), fill=INK)
        small_lines = fit_lines(draw, small, sans_bold(10), cell_w - 8, 2)
        draw_lines(draw, small_lines, cx, 156, sans_bold(10), BODY, 11)


# ---------------------------------------------------------------- lead story
def paint_vote_panel(draw, x, y, w):
    draw.rectangle([x, y, x + w, y + 172], fill=BAND)
    draw.text((x + 10, y + 6), "€45BN", font=cond_black(40), fill=INK)
    draw.text((x + 10, y + 52), "UKRAINE LOAN FOR 2027",
              font=sans_black(11), fill=INK)
    draw.text((x + 10, y + 68), "€25bn weapons · €20bn state",
              font=sans_med(10), fill=BODY)
    # 27-seat vote bar: 24 blue, 3 red
    bx, by, bw = x + 10, y + 86, w - 20
    seg = bw / 27
    for i in range(27):
        colour = BLUE if i < 24 else RED
        draw.rectangle([bx + i * seg, by, bx + (i + 1) * seg - 1, by + 11],
                       fill=colour)
    draw.text((x + 10, y + 102), "24 OF 27 BACK IT",
              font=sans_bold(10), fill=BLUE)
    hold = "3 HOLD OUT"
    draw.text((x + w - 10 - tw(draw, hold, sans_bold(10)), y + 102), hold,
              font=sans_bold(10), fill=RED)
    draw.text((x + 10, y + 118), "Czechia · Slovakia · Hungary",
              font=sans_med(10), fill=BODY)
    note = ("Repaid only if Russia pays reparations. "
            "Unanimity needed.")
    draw_lines(draw, fit_lines(draw, note, sans_med(10), w - 20, 2),
               x + 10, y + 132, sans_med(10), BODY, 12)
    draw.line([x + 10, y + 156, x + w - 10, y + 156], fill=GRID, width=1)
    draw.text((x + 10, y + 160), "BUDGET €1.58TN ALSO STALLED",
              font=sans_bold(10), fill=INK)


def paint_lead_left(draw):
    x, y = MARGIN, 172
    draw.text((x, y + 2), "1 · LEAD", font=sans_bold(11), fill=RED)
    draw.text((x + 62, y + 2), "EUROPE · FRI 27",
              font=sans_bold(11), fill=INK)
    badge_solid(draw, x + 178, y, "CONFIRMED", GREEN, size=8)
    draw.text((x, y + 18), "EU FAILS", font=sans_black(36), fill=INK)
    draw.text((x, y + 54), "ON €45BN", font=sans_black(36), fill=INK)
    summary = ("Summit ends after 14 hours: no Ukraine loan, "
               "no 2028-34 budget.")
    draw_lines(draw, fit_lines(draw, summary, sans_bold(13), 256, 2),
               x, y + 94, sans_bold(13), BODY, 15)
    mid = "24 of 27 back the loan; Czechia, Slovakia and Hungary hold out."
    draw_lines(draw, fit_lines(draw, mid, sans_med(11), 256, 2),
               x, y + 126, sans_med(11), BODY, 13)
    draw.text((x, y + 152), "BBC · France 24 · Kyiv Independent · Euronews",
              font=sans_med(9), fill=GREY)
    for j, tag in enumerate(("RETRY 17-18 DEC", "€70BN GAP 2027")):
        bx = x + j * 128
        draw.rectangle([bx, y + 166, bx + 120, y + 180], outline=INK, width=1)
        centred(draw, tag, bx + 60, y + 169, sans_bold(9), INK)


LEAD_CARDS = [
    ("M. EAST · SAUDI", "JAZAN REFINERY HIT",
     "Houthi projectile strikes Aramco's 400,000 b/d Jazan refinery Thu 26 Nov.",
     "1 killed · ops halted", "Reuters · CNN · Al Jazeera", pic_refinery, 2),
    ("M. EAST · KUWAIT", "DRONES KILL 2 IN KUWAIT",
     "Iranian drones hit a Kuwaiti air-defence site Thu 26 Nov; Tehran denies any role.",
     "2 Italians dead · 2 hurt", "CNN · WSJ · ANSA", pic_drone_big, 3),
    ("N. AMERICA", "USAF CLOUD BREACHED",
     "Hackers reach the control plane of Cloud One, the Air Force's flagship cloud.",
     "Who? Unknown · data? Unclear", "Reuters · Bloomberg · NBC",
     pic_cloud_breach, 4),
]


def paint_lead_cards(draw):
    for i, (kicker, title, fact, stat, source, painter, num) in enumerate(
            LEAD_CARDS):
        x = 490 + i * 174
        w = 166
        draw.rectangle([x, 172, x + w, 350], outline=GRID, width=1)
        painter(draw, x + 1, 173, w - 2, 44)
        draw_pin(draw, x + w - 12, 182, num, r=8)
        draw.text((x + 8, 221), kicker, font=sans_bold(9), fill=RED)
        badge_hollow(draw, x + w - badge_width(draw, "CONFIRMED", 8) - 8,
                     220, "CONFIRMED", GREEN, size=8)
        title_lines = fit_lines(draw, title, cond_black(18), w - 16, 3)
        draw_lines(draw, title_lines, x + 8, 237, cond_black(18), INK, 19)
        fact_y = 237 + len(title_lines) * 19 + 4
        fact_lines = fit_lines(draw, fact, sans_med(10), w - 16, 4)
        draw_lines(draw, fact_lines, x + 8, fact_y, sans_med(10), BODY, 12)
        div_y = fact_y + len(fact_lines) * 12 + 5
        if div_y + 29 > 350:
            raise ValueError(f"lead card {num}: content overflows the card")
        draw.line([x + 8, div_y, x + w - 8, div_y], fill=GRID, width=1)
        draw.text((x + 8, div_y + 4), stat, font=cond_bold(11), fill=INK)
        draw.text((x + 8, div_y + 18), source, font=sans_med(9), fill=GREY)

# ---------------------------------------------------------------- dispatches
DISPATCHES = [
    (5, "drones", "EUROPE · FRI 27", "CONFIRMED", "RUSSIA FIRES 155 DRONES",
     "110 downed, but strikes hit 27 sites; 1 killed in Zaporizhzhia, power out in 6 regions.",
     "Kyiv Post · Europe Says"),
    (6, "factory", "EUROPE · FRI 27", "CONFIRMED", "UKRAINE HITS TULA PLANT",
     "Overnight strike on Efremov rubber plant that makes Iskander missile fuel.",
     "Kyiv Independent · h.ua"),
    (7, "ballot_nz", "OCEANIA · FRI 27", "OFFICIAL", "NZ VOTE ENDS DEADLOCKED",
     "Coalition 65 of 130, one short; newcomer Opportunity Party (7 seats) holds the balance.",
     "AP · Reuters · WSJ"),
    (8, "ballot_es", "EUROPE · FRI 27", "CONFIRMED", "SPAIN VOTES ON SUNDAY",
     "Campaign ends; Sanchez vows to defy polls, PP-Vox lead in pre-ban surveys.",
     "Reuters"),
    (9, "chip", "N. AMERICA · FRI 27", "CONFIRMED", "TRUMP: HUANG NO THREAT",
     "Trump hails Nvidia chief's return as \"a great thing\"; Huang calls it his \"second term\".",
     "Straits Times · India Today"),
    (10, "storm", "N. AMERICA · FRI 27", "CONFIRMED", "STORM BLACKS OUT 900,000",
     "Thanksgiving nor'easter; Macy's parade postponed, first time in its 100-year history.",
     "USA Today · The Times"),
    (11, "virus", "AFRICA · THU 26", "OFFICIAL", "EBOLA PASSES 12,000",
     "DR Congo: 12,021 cases, 5,904 dead; 2nd-largest outbreak ever, fighting blocks response.",
     "Reuters · AP · UN News"),
    (12, "barrel", "M. EAST · FRI 27", "CONFIRMED", "BRENT NEARS $98 A BARREL",
     "Oil up on Hormuz tanker attacks and Saudi refinery hits; first weekly gain in 4 weeks.",
     "Reuters · Kitco"),
    (13, "gavel", "ASIA · THU 26", "CONFIRMED", "MYANMAR SNUBS ICJ RULING",
     "Min Aung Hlaing refuses full compliance with genocide verdict; calls terms \"inappropriate\".",
     "The Edge · AJP"),
    (14, "boat", "ASIA · FRI 27", "OFFICIAL", "SEOUL SENDS 6 HOME",
     "Six of seven N. Korean fishermen repatriated by sea; the seventh chooses to stay.",
     "Reuters · Korea JoongAng"),
]

SMALL_PICS = {
    "drones": pic_drones,
    "factory": pic_factory,
    "ballot_nz": lambda d, x, y, w, h: pic_ballot(d, x, y, w, h, TEAL),
    "ballot_es": lambda d, x, y, w, h: pic_ballot(d, x, y, w, h, RED),
    "chip": pic_chip,
    "storm": pic_storm,
    "virus": pic_virus,
    "barrel": pic_barrel,
    "gavel": pic_gavel,
    "boat": pic_boat,
}


def paint_dispatches(draw):
    draw.text((MARGIN, 358),
              "WORLD DISPATCHES · 10 ILLUSTRATED STORIES (#5-#14 ON MAP)",
              font=sans_bold(11), fill=RED)
    xs = [20, 218, 416, 614, 812]
    ys = [370, 468]
    for idx, (num, kind, kicker, badge, title, summ, source) in enumerate(
            DISPATCHES):
        x = xs[idx % 5]
        y = ys[idx // 5]
        draw.rectangle([x, y, x + 190, y + 94], outline=GRID, width=1)
        SMALL_PICS[kind](draw, x + 6, y + 6, 44, 26)
        draw_pin(draw, x + 48, y + 8, num, r=6)
        kicker_lines = fit_lines(draw, kicker, sans_bold(8), 78, 2)
        draw_lines(draw, kicker_lines, x + 54, y + 7, sans_bold(8), RED, 9)
        badge_hollow(draw, x + 190 - badge_width(draw, badge, 7) - 6,
                     y + 6, badge, BADGE_FILL[badge], size=7)
        title_lines = fit_lines(draw, title, cond_black(12), 178, 2)
        draw_lines(draw, title_lines, x + 6, y + 34, cond_black(12), INK, 13)
        summ_y = y + 34 + len(title_lines) * 13 + 1
        summ_lines = fit_lines(draw, summ, sans_med(10), 178, 3)
        draw_lines(draw, summ_lines, x + 6, summ_y, sans_med(10), BODY, 10)
        div_y = summ_y + len(summ_lines) * 10 + 2
        draw.line([x + 6, div_y, x + 184, div_y], fill=GRID, width=1)
        draw.text((x + 6, div_y + 2), source, font=sans_med(9), fill=GREY)


# ---------------------------------------------------------------- also on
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


def paint_also_on(draw):
    draw.text((MARGIN, 566),
              "ALSO ON FRIDAY 27 NOVEMBER · 22 MORE VERIFIED STORIES (#15-#36)",
              font=sans_bold(11), fill=RED)
    col_x = [MARGIN, 519]
    for idx, (num, region, badge, title, summ, source) in enumerate(ALSO_ON):
        x = col_x[idx % 2]
        y0 = 582 + (idx // 2) * 28
        # number pill
        draw.rectangle([x, y0, x + 19, y0 + 13], fill=INK)
        label = str(num)
        nfont = sans_bold(9)
        draw.text((x + 10 - tw(draw, label, nfont) / 2, y0 + 2), label,
                  font=nfont, fill=WHITE)
        tx = x + 24
        draw.text((tx, y0), title, font=cond_bold(12), fill=INK)
        after = tx + tw(draw, title, cond_bold(12)) + 6
        draw.text((after, y0 + 2), region, font=sans_bold(8), fill=GREY)
        after += tw(draw, region, sans_bold(8)) + 5
        after = badge_hollow(draw, after, y0 + 1, badge, BADGE_FILL[badge],
                             size=7)
        src_w = tw(draw, source, sans_med(9))
        if after + 4 > x + 485 - src_w:
            raise ValueError(f"row {num}: title/region/badge collides "
                             f"with source ({after:.0f} vs "
                             f"{x + 485 - src_w:.0f})")
        draw.text((x + 485 - src_w, y0 + 1), source, font=sans_med(9),
                  fill=GREY)
        # summary on the second line of the row; its descenders must
        # clear the next row's divider by at least 2 px
        if tw(draw, summ, sans_med(10)) > 485 - 24:
            raise ValueError(f"row {num}: summary too wide: {summ!r}")
        draw.text((tx, y0 + 12), summ, font=sans_med(10), fill=BODY)
        if idx // 2 < 10:
            draw.line([x, y0 + 27, x + 485, y0 + 27], fill=GRID, width=1)

# ---------------------------------------------------------------- world map
# Rough continent outlines in (lon, lat). A dot is drawn for every grid
# point that falls inside one of them; the map is deliberately coarse,
# like a newspaper dot map.
LAND = [
    [(-168, 66), (-150, 70), (-135, 69), (-125, 71), (-115, 68), (-105, 68),
     (-95, 69), (-90, 73), (-85, 70), (-80, 73), (-75, 72), (-68, 62),
     (-60, 55), (-55, 52), (-60, 46), (-65, 44), (-70, 42), (-74, 39),
     (-76, 35), (-80, 32), (-81, 26), (-84, 30), (-90, 21), (-95, 19),
     (-97, 26), (-105, 20), (-110, 23), (-115, 29), (-120, 34),
     (-124, 40), (-124, 48), (-130, 55), (-140, 60), (-150, 58),
     (-158, 58), (-165, 60), (-168, 66)],
    [(-80, 9), (-77, 4), (-79, 0), (-81, -5), (-77, -12), (-71, -18),
     (-70, -25), (-66, -32), (-65, -41), (-68, -48), (-69, -54),
     (-65, -55), (-58, -45), (-55, -35), (-50, -30), (-42, -23),
     (-39, -17), (-35, -9), (-38, -4), (-44, -2), (-50, 1), (-54, 5),
     (-59, 8), (-65, 10), (-72, 11), (-77, 10), (-80, 9)],
    [(-10, 36), (-9, 43), (-2, 44), (-2, 48), (-5, 50), (0, 51), (2, 51),
     (4, 53), (7, 54), (8, 57), (10, 59), (13, 56), (18, 56), (19, 55),
     (21, 56), (24, 58), (26, 60), (30, 60), (30, 66), (35, 68), (40, 68),
     (44, 68), (42, 63), (40, 58), (38, 55), (35, 54), (32, 50), (30, 46),
     (28, 44), (24, 41), (23, 40), (20, 42), (19, 42), (16, 44), (13, 45),
     (10, 44), (8, 44), (4, 44), (2, 42), (0, 40), (-1, 37), (-5, 36),
     (-9, 37), (-10, 36)],
    [(-17, 15), (-17, 21), (-14, 27), (-10, 31), (-6, 34), (-2, 35),
     (5, 37), (10, 37), (11, 34), (15, 32), (20, 32), (25, 32), (30, 31),
     (32, 31), (34, 28), (35, 24), (37, 20), (39, 16), (41, 12), (43, 11),
     (48, 11), (51, 11), (49, 7), (46, 3), (42, 0), (40, -5), (40, -10),
     (37, -16), (35, -22), (33, -26), (30, -29), (27, -33), (22, -35),
     (19, -34), (17, -30), (15, -25), (13, -18), (12, -12), (11, -6),
     (9, 3), (5, 4), (0, 5), (-7, 4), (-12, 7), (-16, 11), (-17, 15)],
    [(30, 70), (45, 68), (55, 69), (68, 70), (75, 72), (85, 74), (95, 75),
     (105, 76), (115, 73), (125, 72), (135, 71), (145, 71), (155, 70),
     (165, 70), (175, 67), (178, 65), (170, 63), (165, 60), (160, 55),
     (158, 52), (150, 59), (142, 55), (142, 48), (140, 42), (138, 38),
     (133, 34), (130, 32), (127, 36), (124, 38), (122, 32), (120, 28),
     (118, 24), (112, 21), (109, 15), (106, 10), (103, 8), (100, 6),
     (98, 10), (96, 15), (94, 17), (92, 21), (90, 22), (88, 21), (85, 19),
     (82, 16), (80, 13), (78, 8), (76, 10), (73, 16), (71, 20), (68, 22),
     (66, 25), (62, 25), (58, 26), (55, 27), (52, 28), (50, 29), (48, 30),
     (45, 29), (42, 31), (40, 32), (37, 35), (35, 36), (33, 38), (31, 42),
     (30, 45), (30, 50), (30, 55), (30, 60), (30, 65), (30, 70)],
    [(113, -22), (113, -27), (114, -31), (115, -34), (118, -35),
     (122, -34), (126, -32), (130, -32), (133, -32), (136, -35),
     (139, -37), (142, -39), (146, -39), (149, -37), (151, -35),
     (153, -28), (153, -24), (150, -21), (146, -19), (143, -15),
     (142, -11), (138, -12), (136, -12), (133, -12), (130, -13),
     (127, -14), (124, -15), (121, -17), (118, -20), (113, -22)],
    [(167, -45), (168, -44), (170, -43), (172, -41), (174, -39),
     (176, -38), (178, -38), (177, -40), (175, -41), (173, -42),
     (171, -43), (169, -44), (167, -45)],
]

# (lon, lat) of the 14 illustrated stories, in story order.
PINS = [
    (4.35, 50.85),    # 1 Brussels
    (42.55, 16.9),    # 2 Jazan
    (47.98, 29.4),    # 3 Kuwait
    (-77.04, 38.9),   # 4 Washington
    (35.12, 47.85),   # 5 Zaporizhzhia
    (37.6, 54.2),     # 6 Tula
    (174.78, -41.29),  # 7 Wellington
    (-3.7, 40.42),    # 8 Madrid
    (-82.0, 28.0),    # 9 Florida
    (-70.0, 36.0),    # 10 US East
    (23.6, -2.9),     # 11 Congo
    (56.3, 26.6),     # 12 Hormuz
    (96.0, 21.9),     # 13 Myanmar
    (127.0, 37.5),    # 14 Korea
]

# Small nudges (px) so pins that sit on top of each other stay readable.
NUDGE = {1: (2, -2), 4: (-2, -2), 5: (-3, 4), 6: (3, -3), 8: (-2, 2),
         9: (-3, 2), 10: (2, 1)}

MAP_X, MAP_Y, MAP_W, MAP_H = 20, 906, 468, 62
LAT_TOP, LAT_BOT = 78.0, -58.0


def _inside(lon, lat, poly):
    """Ray-casting point-in-polygon test."""
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > lat) != (y2 > lat):
            xin = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
            if lon < xin:
                inside = not inside
    return inside


def _project(lon, lat):
    px = MAP_X + (lon + 180.0) / 360.0 * MAP_W
    py = MAP_Y + (LAT_TOP - lat) / (LAT_TOP - LAT_BOT) * MAP_H
    return px, py


def paint_map(draw):
    step = 3
    yy = MAP_Y
    while yy < MAP_Y + MAP_H:
        lat = LAT_TOP - (yy - MAP_Y) / MAP_H * (LAT_TOP - LAT_BOT)
        xx = MAP_X
        while xx < MAP_X + MAP_W:
            lon = (xx - MAP_X) / MAP_W * 360.0 - 180.0
            if any(_inside(lon, lat, poly) for poly in LAND):
                draw.ellipse([xx - 1, yy - 1, xx + 1, yy + 1], fill=DOT)
            xx += step
        yy += step
    for i, (lon, lat) in enumerate(PINS, start=1):
        px, py = _project(lon, lat)
        dx, dy = NUDGE.get(i, (0, 0))
        draw_pin(draw, px + dx, py + dy, i, r=5)


def paint_bottom(draw):
    draw.line([MARGIN, 891, RIGHT, 891], fill=INK, width=2)
    draw.text((MARGIN, 895), "WHERE IT HAPPENED · 14 ILLUSTRATED STORIES ON MAP",
              font=sans_bold(10), fill=RED)
    paint_map(draw)
    draw.text((MARGIN, 969),
              "1 Brussels · 2 Jazan · 3 Kuwait · 4 Washington · 5 Zaporizhzhia · 6 Tula · 7 Wellington",
              font=sans_med(8), fill=BODY)
    draw.text((MARGIN, 978),
              "8 Madrid · 9 Florida · 10 US East · 11 Congo · 12 Hormuz · 13 Myanmar · 14 Korea",
              font=sans_med(8), fill=BODY)
    # right column: how sure, then the date check
    rx = 508
    draw.text((rx, 895), "HOW SURE", font=sans_bold(10), fill=RED)
    legend = [("CONFIRMED", GREEN, "reported by 2+ outlets"),
              ("OFFICIAL", BLUE, "announced on the record"),
              ("REPORTED", RED, "carried by the day's wires, single source or claim")]
    for i, (label, colour, desc) in enumerate(legend):
        by = 910 + i * 14
        badge_solid(draw, rx, by, label, colour, size=7)
        draw.text((rx + badge_width(draw, label, 7) + 8, by + 1), desc,
                  font=sans_med(9), fill=BODY)
    draw.text((rx, 956), "DATE CHECK:", font=sans_bold(9), fill=RED)
    first = "Every story happened or was first reported 25-27 Nov 2026;"
    draw.text((rx + tw(draw, "DATE CHECK: ", sans_bold(9)), 956), first,
              font=sans_med(9), fill=BODY)
    draw.text((rx, 968),
              "nothing from 28 Nov included. Original drawings, no photographs.",
              font=sans_ital(9), fill=BODY)


def paint_footer(draw):
    draw.line([MARGIN, 990, RIGHT, 990], fill=INK, width=2)
    line1 = ("Sources: Reuters, AP, CNN, BBC, WSJ, The Times, Al Jazeera, "
             "Bloomberg, NBC, USA Today, NY Post, Fox News, Straits Times, "
             "Korea JoongAng Daily, Euronews, France 24, Kyiv Independent,")
    line2 = ("Interfax-Ukraine, UKMTO, UN News, ONS, The Edge, AJP, Xinhua, "
             "TfL, Kitco, OilPrice, DefenceMENA, Atlantic Digest, "
             "La Mediterranee, Binder, Industries News, Press TV, IRNA, "
             "ANSA, Sky News")
    centred(draw, line1, 512, 995, sans_med(9), BODY)
    centred(draw, line2, 512, 1007, sans_med(9), BODY)


# ---------------------------------------------------------------- build
def build():
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    paint_header(draw)
    paint_numbers(draw)
    paint_lead_left(draw)
    paint_vote_panel(draw, 282, 172, 198)
    paint_lead_cards(draw)
    paint_dispatches(draw)
    paint_also_on(draw)
    paint_bottom(draw)
    paint_footer(draw)
    return img


def main():
    img = build()
    targets = [ROOT / "assets" / "entry.png", ROOT / "entry.png"]
    for path in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path, format="PNG", optimize=True)
    data = (ROOT / "assets" / "entry.png").read_bytes()
    print(f"wrote {targets[0]} ({len(data)} bytes)")
    print(f"sha256 {hashlib.sha256(data).hexdigest()}")
    if (ROOT / "entry.png").read_bytes() != data:
        raise SystemExit("entry.png differs from assets/entry.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
