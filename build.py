"""Build the news-image-20261205 entry (account 1, @arminalyun).

Draws a flat-vector front page, "THE WORLD IN ONE DAY — SATURDAY, 5 DECEMBER
2026", with 33 verified stories of Saturday 5 December 2026:
  3 hero scenes + 5 medium scenes + 5 small scenes = 13 illustrated cards,
  20 more in the ALSO ON list, a world map with 15 pins, a UTC timeline,
  a numbers strip and a date check.

Deterministic: no randomness, no clock, no network. Pillow only.
Run:  python3 build.py            (writes entry.png next to this file)
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from land import LAND  # noqa: E402  (world land polygons, Natural Earth 110m)

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 239, 224)
PAPER_DK = (238, 229, 206)
INK = (26, 26, 26)
NAVY = (27, 42, 74)
NAVY_LT = (46, 64, 104)
RED = (178, 39, 30)
RED_DK = (146, 43, 33)
GOLD = (201, 162, 39)
GOLD_BG = (245, 233, 196)
GREEN = (30, 122, 52)
AMBER = (183, 121, 31)
CARD = (255, 255, 255)
BORDER = (201, 191, 165)
MUTED = (84, 76, 60)
LAND_FILL = (216, 200, 154)
LAND_EDGE = (160, 140, 100)
MAP_OCEAN = (30, 55, 92)          # dark navy map so red pins stand out
MAP_GRAT = (58, 88, 138)

# ---------------------------------------------------------------- fonts
FD = "/usr/share/fonts/truetype/dejavu"
FL = "/usr/share/fonts/truetype/liberation"


def F(path, size):
    return ImageFont.truetype(path, size)


SERIF_B = lambda s: F(f"{FD}/DejaVuSerif-Bold.ttf", s)      # noqa: E731
SERIF = lambda s: F(f"{FD}/DejaVuSerif.ttf", s)             # noqa: E731
SANS = lambda s: F(f"{FL}/LiberationSans-Regular.ttf", s)   # noqa: E731
SANS_B = lambda s: F(f"{FL}/LiberationSans-Bold.ttf", s)    # noqa: E731
SANS_I = lambda s: F(f"{FL}/LiberationSans-Italic.ttf", s)  # noqa: E731


class HiDPI:
    """Draw wrapper: shapes go to the 1024 canvas, TEXT is drawn 2x on a
    transparent overlay and downscaled with LANCZOS, so glyph edges stay
    crisp without changing any layout. textlength() still reports 1x
    metrics, so wrapping is unchanged. Deterministic."""

    def __init__(self, base, overlay_draw, scale=2):
        self._base = base
        self._od = overlay_draw
        self._s = scale
        self._fonts = {}

    def __getattr__(self, name):
        return getattr(self._base, name)

    def text(self, xy, text, font=None, fill=None, **kw):
        f2 = self._big(font)
        self._od.text((xy[0] * self._s, xy[1] * self._s), text,
                      font=f2, fill=fill, **kw)

    def _big(self, font):
        if font is None:
            return None
        key = (font.path, font.size)
        f = self._fonts.get(key)
        if f is None:
            f = ImageFont.truetype(font.path, font.size * self._s)
            self._fonts[key] = f
        return f


# ---------------------------------------------------------------- helpers
def wrap(d, text, font, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_ls(d, cx, y, text, font, fill, spacing=3):
    """Letter-spaced text centred on cx."""
    widths = [d.textlength(ch, font=font) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=font, fill=fill)
        x += w + spacing


def chip(d, x, y, text, font, bg, fg=(255, 255, 255), pad=4, h=13):
    """Small rounded label; returns its right edge."""
    w = int(d.textlength(text, font=font)) + pad * 2
    d.rounded_rectangle([x, y, x + w, y + h], radius=2, fill=bg)
    d.text((x + pad, y + 1), text, font=font, fill=fg)
    return x + w


REGION_COLOR = {
    "E. EUROPE": (108, 52, 131),
    "MIDDLE EAST": (146, 43, 33),
    "SE ASIA": (147, 81, 22),
    "OCEANIA": (17, 120, 100),
    "E. ASIA": (26, 82, 118),
    "N. AMERICA": (46, 64, 83),
    "S. ASIA": (126, 81, 9),
    "W. EUROPE": (93, 109, 126),
    "GLOBAL": (97, 106, 107),
    "AFRICA": (120, 66, 18),
    "S. AMERICA": (20, 90, 50),
}


def footer_row(d, x, y, w, region, status, source, font_size=8):
    """Region chip + CONFIRMED/REPORTED chip + source, right aligned."""
    f = SANS_B(font_size)
    fx = x
    fx = chip(d, fx, y, region, f, REGION_COLOR[region]) + 3
    st_bg = GREEN if status == "CONFIRMED" else AMBER
    fx = chip(d, fx, y, status, f, st_bg) + 3
    sf = SANS(font_size)
    sw = d.textlength(source, font=sf)
    d.text((x + w - sw, y + 1), source, font=sf, fill=MUTED)


def num_badge(d, cx, cy, n, r=12):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=(255, 255, 255), width=2)
    f = SANS_B(13 if r >= 12 else 10)
    tw = d.textlength(str(n), font=f)
    d.text((cx - tw / 2, cy - 7 if r >= 12 else cy - 6), str(n), font=f, fill=(255, 255, 255))


# ---------------------------------------------------------------- scenes
# Each scene draws in a 100 x 60 design space mapped onto (x, y, w, h).
class Sc:
    def __init__(self, d, x, y, w, h):
        self.d = d
        self.x, self.y, self.w, self.h = x, y, w, h
        self.u, self.v = w / 100.0, h / 60.0

    def X(self, fx):
        return self.x + fx * self.u

    def Y(self, fy):
        return self.y + fy * self.v

    def rect(self, x0, y0, x1, y1, **kw):
        self.d.rectangle([self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)], **kw)

    def ell(self, x0, y0, x1, y1, **kw):
        self.d.ellipse([self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)], **kw)

    def poly(self, pts, **kw):
        self.d.polygon([(self.X(a), self.Y(b)) for a, b in pts], **kw)

    def line(self, pts, **kw):
        self.d.line([(self.X(a), self.Y(b)) for a, b in pts], **kw)

    def text(self, fx, fy, s, font, fill):
        self.d.text((self.X(fx), self.Y(fy)), s, font=font, fill=fill)


def scene_ukraine(d, x, y, w, h):
    """H1 — Kyiv at night: skyline, interceptor bursts, Kaniv dam below."""
    s = Sc(d, x, y, w, h)
    # night sky bands + stars + moon
    s.rect(0, 0, 100, 14, fill=(26, 38, 62))
    s.rect(0, 14, 100, 26, fill=(36, 52, 80))
    s.rect(0, 26, 100, 36, fill=(48, 66, 96))
    s.rect(0, 36, 100, 60, fill=(22, 34, 54))         # ground / river bank
    s.ell(84, 3, 94, 13, fill=(240, 232, 200))
    s.ell(87, 2, 95, 12, fill=(26, 38, 62))
    for sx, sy in ((8, 5), (20, 3), (32, 8), (46, 4), (60, 6), (72, 3),
                   (14, 12), (38, 11), (66, 10), (94, 16), (5, 20), (26, 16)):
        s.ell(sx, sy, sx + 1.4, sy + 1.4, fill=(255, 255, 255))
    # missile streaks (white trails, red tips) + interceptor bursts
    s.line([(12, 22), (26, 8)], fill=(255, 255, 255), width=2)
    s.ell(25, 6, 28, 9, fill=(230, 60, 40))
    s.line([(58, 24), (70, 10)], fill=(255, 255, 255), width=2)
    s.ell(69, 8, 72, 11, fill=(230, 60, 40))
    for bx, by in ((34, 12), (76, 16)):
        s.ell(bx - 3, by - 3, bx + 3, by + 3, fill=(255, 200, 90))
        s.ell(bx - 1.5, by - 1.5, bx + 1.5, by + 1.5, fill=(255, 255, 255))
    # Kyiv skyline: towers with lit windows
    for bx, bw, bh in ((2, 11, 18), (14, 8, 26), (23, 13, 14), (37, 7, 22),
                       (62, 9, 20), (72, 11, 16)):
        s.rect(bx, 36 - bh, bx + bw, 36, fill=(18, 26, 44))
        for wy in range(36 - bh + 3, 33, 5):
            for wx in range(int(bx) + 2, int(bx + bw) - 2, 4):
                col = (232, 196, 90) if (wx + wy) % 8 < 5 else (170, 195, 225)
                s.rect(wx, wy, wx + 1.6, wy + 2.6, fill=col)
    # gold-domed church
    s.rect(80, 24, 94, 36, fill=(24, 34, 54))
    s.ell(81, 16, 93, 26, fill=(201, 162, 39))
    s.line([(87, 10), (87, 16)], fill=(201, 162, 39), width=1)
    s.line([(84, 13), (90, 13)], fill=(201, 162, 39), width=1)
    # Kaniv dam: concrete wall + spillway water + warning light
    s.rect(0, 44, 100, 52, fill=(120, 118, 110))
    s.rect(0, 52, 100, 60, fill=(52, 96, 132))
    for gx in (10, 30, 50, 70, 90):
        s.line([(gx, 52), (gx, 60)], fill=(190, 220, 235), width=2)
    s.rect(0, 44, 100, 46, fill=(150, 148, 140))
    s.ell(46, 40, 50, 44, fill=(230, 60, 40))
    # flag at half-mast
    s.line([(56, 24), (56, 44)], fill=(200, 200, 200), width=2)
    s.poly([(56, 28), (66, 29), (66, 32), (56, 31)], fill=(0, 87, 183))
    s.poly([(56, 31), (66, 32), (66, 35), (56, 34)], fill=(255, 215, 0))


def scene_hormuz(d, x, y, w, h):
    """H2 — Strait of Hormuz: five tankers, smoke, one blast, mines."""
    s = Sc(d, x, y, w, h)
    # sky + sun + clouds
    s.rect(0, 0, 100, 14, fill=(150, 195, 220))
    s.rect(0, 14, 100, 30, fill=(126, 178, 205))
    s.ell(80, 3, 93, 16, fill=(255, 214, 90))
    for cx, cy in ((10, 7), (30, 4), (56, 8)):
        s.ell(cx, cy, cx + 13, cy + 5, fill=(240, 246, 250))
        s.ell(cx + 4, cy - 2, cx + 11, cy + 3, fill=(250, 252, 254))
    # sea: layered bands + whitecaps
    s.rect(0, 30, 100, 60, fill=(38, 98, 140))
    s.rect(0, 52, 100, 60, fill=(28, 80, 120))
    for wy in (36, 44, 52):
        s.line([(0, wy), (100, wy)], fill=(120, 180, 210), width=2)
    # five tankers: two near (large), three far (small)
    def tanker(tx, ty, tw, th, cols):
        s.rect(tx, ty, tx + tw, ty + th, fill=(40, 40, 44))
        s.rect(tx, ty + th - 3, tx + tw, ty + th, fill=(24, 24, 28))
        s.rect(tx, ty + th - 5, tx + tw, ty + th - 3, fill=(178, 39, 30))
        for i, cx in enumerate(range(tx + 2, tx + tw - 8, 9)):
            s.rect(cx, ty - 6, cx + 8, ty, fill=cols[i % len(cols)])
        s.rect(tx + tw - 10, ty - 12, tx + tw - 2, ty, fill=(240, 240, 240))
        s.ell(tx - 4, ty + th - 2, tx + 2, ty + th + 3, fill=(220, 235, 245))
    tanker(6, 38, 34, 8, [(178, 39, 30), (26, 82, 118), (30, 122, 52)])
    tanker(48, 40, 30, 7, [(26, 82, 118), (220, 120, 30), (178, 39, 30)])
    tanker(16, 32, 18, 4, [(30, 122, 52), (178, 39, 30)])
    tanker(52, 33, 16, 4, [(220, 120, 30), (26, 82, 118)])
    tanker(76, 32, 16, 4, [(178, 39, 30), (30, 122, 52)])
    # blast on the far-right tanker + smoke columns
    s.poly([(84, 18), (88, 26), (94, 20), (92, 28), (96, 30), (88, 31),
            (86, 36), (82, 31), (76, 33), (80, 27)], fill=(255, 140, 0))
    s.poly([(85, 23), (88, 27), (91, 25), (89, 29), (86, 28)], fill=(255, 210, 60))
    s.ell(88, 12, 97, 20, fill=(120, 120, 120))
    s.ell(92, 6, 99, 14, fill=(150, 150, 150))
    s.ell(30, 20, 38, 27, fill=(140, 140, 140))
    s.ell(33, 15, 40, 22, fill=(165, 165, 165))
    # spiked naval mines + buoy
    for mx, my in ((8, 52), (60, 55), (90, 54)):
        for dx, dy in ((0, -5), (4, -4), (5, 0), (4, 4), (0, 5),
                       (-4, 4), (-5, 0), (-4, -4)):
            s.line([(mx, my), (mx + dx, my + dy)], fill=(20, 20, 20), width=2)
        s.ell(mx - 3, my - 3, mx + 3, my + 3, fill=(30, 30, 30))
    s.ell(94, 46, 98, 50, fill=(220, 120, 30))
    s.rect(95, 42, 96, 46, fill=(60, 60, 60))


def scene_rekodiq(d, x, y, w, h):
    """H3 — Reko Diq desert mine: headframe, convoy, helicopter, dust."""
    s = Sc(d, x, y, w, h)
    # desert sky + sun + dunes
    s.rect(0, 0, 100, 60, fill=(238, 206, 150))
    s.ell(82, 3, 96, 17, fill=(250, 226, 160))
    s.ell(85, 6, 93, 14, fill=(255, 240, 190))
    s.poly([(0, 60), (0, 40), (30, 30), (60, 40), (100, 32), (100, 60)],
           fill=(214, 176, 118))
    s.poly([(0, 60), (0, 48), (36, 40), (70, 48), (100, 44), (100, 60)],
           fill=(190, 148, 92))
    # mine headframe: A-frame tower + wheel + shaft house
    s.line([(14, 48), (20, 16)], fill=(70, 60, 50), width=3)
    s.line([(26, 48), (20, 16)], fill=(70, 60, 50), width=3)
    s.line([(16, 38), (24, 38)], fill=(70, 60, 50), width=2)
    s.ell(16, 12, 24, 20, fill=(50, 44, 38))
    s.ell(18, 14, 22, 18, fill=(230, 200, 140))
    s.rect(28, 38, 44, 48, fill=(120, 96, 66))
    s.rect(30, 41, 34, 45, fill=(255, 220, 120))
    # spoil heaps
    s.poly([(46, 48), (56, 32), (66, 48)], fill=(160, 122, 72))
    s.poly([(64, 48), (72, 36), (80, 48)], fill=(140, 104, 60))
    # evacuation convoy: 3 vehicles on the road
    s.rect(0, 50, 100, 56, fill=(90, 78, 60))
    for vx in (8, 34, 60):
        s.rect(vx, 42, vx + 16, 50, fill=(240, 240, 235))
        s.rect(vx + 11, 44, vx + 15, 48, fill=(120, 170, 210))
        s.ell(vx + 3, 49, vx + 7, 53, fill=(20, 20, 20))
        s.ell(vx + 10, 49, vx + 14, 53, fill=(20, 20, 20))
    # helicopter with searchlight
    s.ell(72, 8, 86, 14, fill=(60, 70, 60))
    s.rect(86, 10, 96, 12, fill=(60, 70, 60))
    s.line([(70, 6), (88, 6)], fill=(40, 40, 40), width=2)
    s.line([(72, 14), (74, 20)], fill=(40, 40, 40), width=1)
    s.poly([(74, 20), (78, 30), (82, 20)], fill=(255, 240, 160))
    # dust clouds behind the convoy
    s.ell(20, 44, 30, 50, fill=(220, 196, 150))
    s.ell(46, 45, 56, 51, fill=(220, 196, 150))
    s.ell(76, 46, 86, 52, fill=(220, 196, 150))
    # red cross flag on a tent
    s.poly([(88, 56), (92, 48), (96, 56)], fill=(245, 245, 240))
    s.line([(92, 48), (92, 42)], fill=(90, 90, 90), width=1)
    s.rect(92, 42, 97, 46, fill=(255, 255, 255))
    s.line([(94, 42), (94, 46)], fill=(200, 30, 30), width=1)
    s.line([(92, 44), (97, 44)], fill=(200, 30, 30), width=1)


def scene_forthood(d, x, y, w, h):
    """M4 — Fort Hood: flag at half-mast, guard of honour, courthouse."""
    s = Sc(d, x, y, w, h)
    # dawn sky + courthouse columns
    s.rect(0, 0, 100, 60, fill=(206, 216, 228))
    s.rect(0, 0, 100, 10, fill=(180, 194, 210))
    s.poly([(30, 26), (50, 12), (70, 26)], fill=(120, 110, 96))
    for cx in (32, 42, 52, 62):
        s.rect(cx, 26, cx + 5, 48, fill=(200, 192, 172))
        s.rect(cx - 1, 24, cx + 6, 26, fill=(170, 160, 140))
    s.rect(28, 48, 72, 51, fill=(170, 160, 140))
    s.rect(24, 51, 76, 54, fill=(150, 140, 120))
    s.rect(20, 54, 80, 57, fill=(130, 120, 100))
    # US flag at half-mast
    s.line([(10, 6), (10, 50)], fill=(90, 90, 90), width=2)
    s.ell(9, 4, 11, 6, fill=(220, 220, 220))
    s.rect(10, 14, 24, 17, fill=(178, 39, 30))
    s.rect(10, 17, 24, 20, fill=(255, 255, 255))
    s.rect(10, 20, 24, 23, fill=(178, 39, 30))
    s.rect(10, 23, 24, 26, fill=(255, 255, 255))
    s.rect(10, 14, 16, 20, fill=(27, 42, 74))
    # guard of honour: three dark silhouettes with rifles
    for gx in (78, 86, 94):
        s.ell(gx, 30, gx + 4, 34, fill=(30, 30, 34))
        s.rect(gx, 34, gx + 4, 48, fill=(30, 30, 34))
        s.rect(gx + 1, 48, gx + 2, 54, fill=(30, 30, 34))
        s.rect(gx + 3, 48, gx + 4, 54, fill=(30, 30, 34))
        s.line([(gx + 4, 36), (gx + 8, 30)], fill=(60, 60, 60), width=2)
    # wreath on the steps
    s.ell(44, 52, 56, 58, fill=(30, 90, 40))
    s.ell(47, 54, 53, 57, fill=(200, 60, 60))
    # sun low on the horizon
    s.ell(84, 8, 94, 18, fill=(255, 214, 120))


def scene_bitcoin(d, x, y, w, h):
    """M5 — Bitcoin flash crash: falling candles, big $41,541, coin."""
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(250, 244, 232))
    for gy in (12, 24, 36, 48):
        s.line([(4, gy), (96, gy)], fill=(225, 214, 190), width=1)
    # descending candlesticks
    candles = [(8, 8, 14, 16), (20, 14, 26, 24), (32, 22, 38, 32),
               (44, 30, 50, 40), (56, 38, 62, 48), (68, 46, 74, 54)]
    for cx0, top, cx1, bot in candles:
        s.line([(cx0 + 3, top - 4), (cx0 + 3, bot + 4)], fill=(178, 39, 30), width=2)
        s.rect(cx0, top, cx1, bot, fill=(178, 39, 30))
    s.line([(6, 6), (92, 54)], fill=(146, 43, 33), width=3)
    s.poly([(92, 54), (84, 50), (86, 56)], fill=(146, 43, 33))
    # bitcoin coin
    s.ell(78, 4, 96, 22, fill=(247, 147, 26))
    s.ell(81, 7, 93, 19, fill=(255, 170, 60))
    s.text(84, 8, "B", SANS_B(max(9, int(12 * s.v))), (255, 255, 255))
    s.text(30, 2, "$41,541", SANS_B(max(11, int(14 * s.v))), (146, 43, 33))
    s.text(36, 48, "-30%", SANS_B(max(9, int(11 * s.v))), (146, 43, 33))


def scene_ebola(d, x, y, w, h):
    """M6 — Ebola: PPE health worker, Africa, case counts."""
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(232, 226, 210))
    # Africa silhouette (simplified) on the right
    s.poly([(62, 8), (76, 6), (88, 12), (92, 24), (84, 38), (78, 50),
            (72, 44), (66, 32), (58, 22), (60, 12)], fill=(216, 200, 154))
    s.poly([(62, 8), (76, 6), (88, 12), (92, 24), (84, 38), (78, 50),
            (72, 44), (66, 32), (58, 22), (60, 12)],
           outline=(160, 140, 100))
    s.ell(70, 22, 76, 28, fill=(178, 39, 30))
    s.ell(72, 24, 74, 26, fill=(255, 255, 255))
    # PPE health worker (white suit, hood, mask, goggles, gloves)
    s.ell(22, 8, 34, 20, fill=(245, 245, 240))          # hood
    s.rect(24, 12, 32, 17, fill=(120, 190, 220))         # goggles
    s.rect(24, 17, 32, 20, fill=(140, 200, 230))         # mask
    s.rect(16, 20, 40, 46, fill=(245, 245, 240))         # suit
    s.line([(16, 30), (40, 30)], fill=(200, 200, 200), width=1)
    s.rect(16, 20, 20, 34, fill=(220, 220, 215))
    s.rect(36, 20, 40, 34, fill=(220, 220, 215))
    s.rect(20, 46, 26, 56, fill=(235, 235, 230))
    s.rect(30, 46, 36, 56, fill=(235, 235, 230))
    # spray bottle in hand
    s.rect(40, 30, 46, 40, fill=(60, 120, 180))
    s.rect(42, 27, 44, 30, fill=(40, 90, 140))
    s.ell(46, 28, 50, 32, fill=(180, 220, 240))
    # red cross sign + counts
    s.rect(8, 44, 16, 52, fill=(255, 255, 255))
    s.line([(12, 45), (12, 51)], fill=(200, 30, 30), width=2)
    s.line([(9, 48), (15, 48)], fill=(200, 30, 30), width=2)
    s.text(56, 46, "12,515", SANS_B(max(9, int(11 * s.v))), (146, 43, 33))


def scene_gambia(d, x, y, w, h):
    """M7 — Gambia votes: ballot box, marbles, flag stripes."""
    s = Sc(d, x, y, w, h)
    # sky + sun + ground
    s.rect(0, 0, 100, 60, fill=(222, 232, 240))
    s.ell(82, 3, 95, 16, fill=(255, 214, 90))
    s.rect(0, 44, 100, 60, fill=(120, 150, 90))
    # Gambian flag stripes on a pole
    s.line([(8, 8), (8, 44)], fill=(90, 90, 90), width=2)
    s.rect(8, 10, 26, 14, fill=(206, 43, 55))
    s.rect(8, 14, 26, 17, fill=(255, 255, 255))
    s.rect(8, 17, 26, 21, fill=(0, 51, 160))
    s.rect(8, 21, 26, 24, fill=(255, 255, 255))
    s.rect(8, 24, 26, 28, fill=(0, 122, 51))
    # ballot box with slot + ballot going in
    s.rect(34, 28, 66, 50, fill=(150, 110, 60))
    s.rect(34, 28, 66, 32, fill=(120, 86, 44))
    s.rect(44, 29, 56, 31, fill=(30, 30, 30))
    s.rect(46, 18, 54, 29, fill=(255, 255, 255))
    s.text(38, 36, "VOTE", SANS_B(max(9, int(11 * s.v))), (255, 255, 255))
    # marbles: coloured glass balls dropping + in a bowl
    for mx, my, col in ((70, 20, (220, 60, 60)), (76, 26, (40, 90, 180)),
                        (82, 18, (30, 140, 60)), (70, 34, (240, 180, 40)),
                        (78, 36, (220, 60, 60)), (86, 32, (40, 90, 180))):
        s.ell(mx, my, mx + 6, my + 6, fill=col)
        s.ell(mx + 1, my + 1, mx + 3, my + 3, fill=(255, 255, 255))
    s.ell(66, 38, 94, 46, fill=(200, 200, 200))
    s.ell(68, 40, 92, 44, fill=(240, 240, 240))
    # voter silhouette
    s.ell(28, 10, 34, 16, fill=(60, 50, 40))
    s.rect(26, 16, 36, 30, fill=(90, 110, 140))
    s.rect(26, 16, 29, 28, fill=(70, 90, 120))
    s.rect(33, 16, 36, 28, fill=(70, 90, 120))


def scene_fujian(d, x, y, w, h):
    """M8 — Fujian tunnel fire: tunnel arch, burning truck, bus behind."""
    s = Sc(d, x, y, w, h)
    # tunnel: dark arch + rock face
    s.rect(0, 0, 100, 60, fill=(90, 88, 84))
    s.ell(6, 4, 94, 60, fill=(40, 40, 44))
    s.ell(12, 10, 88, 60, fill=(24, 24, 28))
    s.rect(0, 48, 100, 60, fill=(60, 58, 54))
    # tunnel lights
    for lx in (16, 38, 60, 82):
        s.ell(lx, 12, lx + 4, 16, fill=(255, 220, 120))
    # burning truck (cab + trailer + flames)
    s.rect(18, 34, 52, 48, fill=(180, 60, 40))
    s.rect(18, 34, 52, 38, fill=(200, 90, 60))
    s.rect(52, 36, 64, 48, fill=(60, 90, 140))
    s.rect(54, 38, 62, 43, fill=(190, 225, 240))
    s.ell(24, 48, 30, 54, fill=(20, 20, 20))
    s.ell(40, 48, 46, 54, fill=(20, 20, 20))
    s.ell(56, 48, 62, 54, fill=(20, 20, 20))
    # flames over the trailer + smoke
    s.poly([(22, 34), (26, 18), (30, 34)], fill=(230, 90, 20))
    s.poly([(32, 34), (37, 14), (42, 34)], fill=(255, 160, 40))
    s.poly([(44, 34), (48, 22), (52, 34)], fill=(255, 200, 60))
    s.ell(28, 8, 38, 16, fill=(120, 120, 120))
    s.ell(36, 4, 46, 12, fill=(150, 150, 150))
    # bus behind with passengers
    s.rect(70, 36, 94, 48, fill=(240, 200, 60))
    s.rect(70, 36, 94, 39, fill=(220, 170, 40))
    for wx in (72, 78, 84, 89):
        s.rect(wx, 40, wx + 4, 44, fill=(120, 170, 210))
    s.ell(74, 48, 80, 54, fill=(20, 20, 20))
    s.ell(86, 48, 92, 54, fill=(20, 20, 20))
    # emergency light glow
    s.ell(66, 24, 72, 30, fill=(255, 60, 40))
    s.ell(68, 26, 70, 28, fill=(255, 255, 255))


def scene_tianwen(d, x, y, w, h):
    """S9 — Tianwen-2: probe + asteroid Kamo'oalewa, deep space."""
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(10, 14, 28))
    for sx, sy in ((6, 6), (18, 3), (30, 10), (44, 4), (58, 8), (72, 3),
                   (84, 10), (94, 6), (12, 20), (26, 26), (90, 22),
                   (40, 18), (66, 16), (96, 30), (4, 34), (20, 44)):
        s.ell(sx, sy, sx + 1.6, sy + 1.6, fill=(255, 255, 255))
    # asteroid: irregular grey rock with craters
    s.poly([(58, 22), (70, 14), (84, 16), (92, 26), (88, 38), (76, 44),
            (64, 40), (56, 30)], fill=(150, 146, 140))
    s.poly([(58, 22), (70, 14), (84, 16), (92, 26), (88, 38), (76, 44),
            (64, 40), (56, 30)], outline=(110, 106, 100))
    s.ell(68, 24, 74, 30, fill=(110, 106, 100))
    s.ell(80, 30, 85, 35, fill=(120, 116, 110))
    s.ell(64, 32, 68, 36, fill=(120, 116, 110))
    # probe: gold body + solar panels + sampling arm + gas puff
    s.rect(18, 24, 34, 38, fill=(201, 162, 39))
    s.rect(18, 24, 34, 28, fill=(230, 190, 80))
    s.rect(6, 26, 18, 36, fill=(30, 90, 160))
    s.rect(34, 26, 46, 36, fill=(30, 90, 160))
    s.line([(8, 28), (16, 28)], fill=(120, 180, 220), width=1)
    s.line([(8, 34), (16, 34)], fill=(120, 180, 220), width=1)
    s.line([(36, 28), (44, 28)], fill=(120, 180, 220), width=1)
    s.line([(36, 34), (44, 34)], fill=(120, 180, 220), width=1)
    s.line([(34, 31), (52, 28)], fill=(220, 220, 220), width=2)
    s.rect(52, 26, 58, 30, fill=(240, 240, 240))
    s.ell(54, 30, 60, 36, fill=(200, 230, 245))
    s.ell(56, 32, 58, 34, fill=(255, 255, 255))
    # dish antenna
    s.line([(26, 24), (26, 16)], fill=(220, 220, 220), width=2)
    s.ell(22, 12, 30, 18, fill=(240, 240, 240))
    # Earth, small, bottom-left
    s.ell(6, 48, 16, 58, fill=(40, 110, 180))
    s.ell(8, 50, 12, 54, fill=(60, 150, 90))
    s.text(64, 48, "03:59 UTC", SANS_B(max(8, int(10 * s.v))), (255, 255, 255))


def scene_machado(d, x, y, w, h):
    """S10 — Machado convoy stoned: cars, flying stones, crowd."""
    s = Sc(d, x, y, w, h)
    # street + sky + buildings
    s.rect(0, 0, 100, 60, fill=(200, 214, 228))
    s.rect(0, 40, 100, 60, fill=(90, 88, 84))
    s.rect(0, 40, 100, 44, fill=(120, 118, 112))
    for bx, bw, bh in ((2, 14, 22), (20, 10, 28), (82, 16, 20)):
        s.rect(bx, 40 - bh, bx + bw, 40, fill=(150, 140, 128))
        for wy in range(40 - bh + 3, 37, 5):
            for wx in range(int(bx) + 2, int(bx + bw) - 2, 4):
                s.rect(wx, wy, wx + 2, wy + 3, fill=(255, 220, 120))
    # convoy: 3 cars
    for vx, col in ((12, (30, 60, 120)), (38, (200, 200, 200)), (64, (60, 60, 66))):
        s.rect(vx, 44, vx + 20, 52, fill=col)
        s.rect(vx + 3, 40, vx + 16, 44, fill=col)
        s.rect(vx + 5, 41, vx + 9, 43, fill=(120, 170, 210))
        s.rect(vx + 11, 41, vx + 14, 43, fill=(120, 170, 210))
        s.ell(vx + 3, 52, vx + 7, 56, fill=(20, 20, 20))
        s.ell(vx + 14, 52, vx + 18, 56, fill=(20, 20, 20))
    # stones flying with motion lines
    for sx, sy in ((30, 30), (48, 26), (58, 32), (72, 28), (84, 34)):
        s.poly([(sx, sy), (sx + 3, sy - 2), (sx + 4, sy + 2), (sx + 1, sy + 3)],
               fill=(90, 88, 84))
        s.line([(sx - 6, sy + 4), (sx - 1, sy + 1)], fill=(120, 118, 112), width=1)
    # crowd silhouettes at the roadside
    for cx in (88, 93, 97):
        s.ell(cx, 32, cx + 3, 35, fill=(50, 44, 40))
        s.rect(cx, 35, cx + 3, 44, fill=(50, 44, 40))
    # Venezuelan flag on the lead car
    s.line([(22, 34), (22, 40)], fill=(90, 90, 90), width=1)
    s.rect(22, 34, 27, 36, fill=(252, 196, 0))
    s.rect(22, 36, 27, 38, fill=(0, 51, 160))
    s.rect(22, 38, 27, 40, fill=(207, 20, 43))


def scene_plateau(d, x, y, w, h):
    """S11 — Plateau State: green hills, village, smoke column."""
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(214, 228, 240))
    s.ell(82, 4, 94, 16, fill=(255, 214, 90))
    s.poly([(0, 60), (0, 34), (30, 20), (60, 34), (100, 26), (100, 60)],
           fill=(110, 160, 100))
    s.poly([(0, 60), (0, 46), (34, 38), (66, 46), (100, 42), (100, 60)],
           fill=(70, 130, 70))
    # village houses with thatch roofs
    for hx in (10, 30, 52, 72):
        s.rect(hx, 46, hx + 12, 54, fill=(190, 160, 110))
        s.poly([(hx - 1, 46), (hx + 6, 39), (hx + 13, 46)], fill=(150, 110, 60))
        s.rect(hx + 4, 49, hx + 6, 52, fill=(60, 40, 20))
    # trees
    for tx, ty in ((4, 44), (46, 44), (88, 46)):
        s.ell(tx, ty - 8, tx + 8, ty, fill=(30, 100, 40))
        s.rect(tx + 3, ty, tx + 5, ty + 4, fill=(90, 60, 30))
    # smoke column from one house + embers
    s.ell(58, 26, 66, 33, fill=(140, 140, 140))
    s.ell(62, 20, 70, 27, fill=(165, 165, 165))
    s.ell(66, 14, 73, 21, fill=(185, 185, 185))
    for ex, ey in ((60, 36), (68, 40)):
        s.ell(ex, ey, ex + 1.6, ey + 1.6, fill=(255, 160, 40))
    # red earth road
    s.poly([(0, 60), (20, 54), (40, 60)], fill=(170, 110, 70))
    s.text(74, 46, "50+", SANS_B(max(11, int(14 * s.v))), (146, 43, 33))


def scene_hadjar(d, x, y, w, h):
    """S12 — Hadjar maiden pole: Red Bull F1 car, chequered flag, time."""
    s = Sc(d, x, y, w, h)
    # track + grandstand + sky
    s.rect(0, 0, 100, 60, fill=(140, 190, 230))
    s.rect(0, 0, 100, 12, fill=(110, 170, 215))
    s.rect(4, 12, 96, 24, fill=(220, 220, 220))
    for gx in range(8, 94, 12):
        s.rect(gx, 14, gx + 6, 22, fill=(120, 140, 170))
    s.rect(0, 44, 100, 60, fill=(60, 60, 64))
    s.rect(0, 44, 100, 46, fill=(240, 240, 240))
    for lx in range(4, 98, 10):
        s.line([(lx, 52), (lx + 5, 52)], fill=(255, 220, 60), width=2)
    # F1 car: nose, cockpit, rear wing, wheels, Red Bull livery
    s.poly([(12, 40), (26, 34), (58, 34), (66, 38), (64, 42), (14, 42)],
           fill=(20, 40, 90))
    s.poly([(12, 40), (26, 34), (58, 34), (66, 38), (64, 42), (14, 42)],
           outline=(255, 210, 0))
    s.poly([(58, 34), (66, 30), (70, 38), (64, 38)], fill=(20, 40, 90))
    s.ell(38, 30, 48, 36, fill=(20, 20, 24))
    s.rect(40, 31, 46, 34, fill=(255, 255, 255))
    s.rect(14, 36, 22, 38, fill=(255, 210, 0))
    s.poly([(66, 34), (72, 26), (74, 34)], fill=(20, 40, 90))
    s.ell(20, 40, 30, 50, fill=(20, 20, 20))
    s.ell(22, 42, 28, 48, fill=(90, 90, 90))
    s.ell(56, 40, 66, 50, fill=(20, 20, 20))
    s.ell(58, 42, 64, 48, fill=(90, 90, 90))
    s.line([(8, 40), (14, 40)], fill=(255, 210, 0), width=2)
    # chequered flag
    s.line([(84, 10), (84, 30)], fill=(90, 90, 90), width=2)
    for r in range(3):
        for c in range(3):
            col = (20, 20, 20) if (r + c) % 2 == 0 else (255, 255, 255)
            s.rect(84 + c * 4, 10 + r * 4, 84 + c * 4 + 4, 10 + r * 4 + 4, fill=col)
    s.text(30, 2, "1:23.956", SANS_B(max(11, int(14 * s.v))), (146, 43, 33))
    s.text(60, 46, "POLE #110", SANS_B(max(7, int(8 * s.v))), (255, 255, 255))


def scene_swim(d, x, y, w, h):
    """S13 — Swimming WRs: pool lanes, swimmer, time board."""
    s = Sc(d, x, y, w, h)
    # pool: water + lane ropes + deck
    s.rect(0, 0, 100, 60, fill=(200, 224, 240))
    s.rect(0, 18, 100, 60, fill=(30, 120, 180))
    s.rect(0, 18, 100, 60, fill=(40, 135, 200))
    for ly in (28, 38, 48):
        for lx in range(4, 98, 8):
            s.ell(lx, ly, lx + 4, ly + 2, fill=(255, 255, 255))
    # starting blocks
    for bx in (8, 34, 60, 86):
        s.rect(bx, 10, bx + 8, 18, fill=(220, 220, 220))
    # swimmer: cap, arm stroke, splash
    s.ell(40, 30, 48, 36, fill=(255, 200, 150))
    s.ell(41, 30, 47, 34, fill=(220, 60, 60))
    s.rect(48, 32, 66, 38, fill=(255, 200, 150))
    s.line([(50, 33), (60, 26)], fill=(255, 200, 150), width=3)
    s.line([(50, 37), (58, 44)], fill=(255, 200, 150), width=3)
    s.rect(66, 33, 76, 37, fill=(20, 60, 120))
    s.line([(76, 35), (84, 32)], fill=(255, 200, 150), width=3)
    s.line([(76, 35), (84, 40)], fill=(255, 200, 150), width=3)
    for sx, sy in ((36, 28), (30, 34), (44, 40), (70, 28), (78, 40)):
        s.ell(sx, sy, sx + 4, sy + 2, fill=(200, 235, 250))
    # time board
    s.rect(72, 2, 98, 14, fill=(20, 20, 24))
    s.text(74, 4, "3:52.23", SANS_B(max(8, int(10 * s.v))), (255, 220, 60))
    s.rect(34, 2, 60, 14, fill=(20, 20, 24))
    s.text(36, 4, "22.65", SANS_B(max(8, int(10 * s.v))), (255, 220, 60))
    s.text(62, 4, "WR", SANS_B(max(8, int(10 * s.v))), (178, 39, 30))


SCENES = {
    1: scene_ukraine, 2: scene_hormuz, 3: scene_rekodiq, 4: scene_forthood,
    5: scene_bitcoin, 6: scene_ebola, 7: scene_gambia, 8: scene_fujian,
    9: scene_tianwen, 10: scene_machado, 11: scene_plateau, 12: scene_hadjar,
    13: scene_swim,
}


# ---------------------------------------------------------------- stories
# (num, region, status, source, title, summary, scene_tag)
HEROES = [
    (1, "E. EUROPE", "CONFIRMED", "Reuters",
     "Russian overnight attack kills 12, Kaniv dam hit",
     "Overnight barrage kills 12; 25 cruise missiles shot down; a missile "
     "hits Kyiv and the Kaniv dam.",
     "WHY IT MATTERS: 2 dead in Kyiv, 4 in Zaporizhzhia, 2 in Balabyne "
     "\u2014 8 of the 12 named.",
     "12 KILLED"),
    (2, "MIDDLE EAST", "REPORTED", "Reuters / IRNA",
     "IRGC claims five tankers hit in Hormuz",
     "IRGC claims five tankers hit in the Strait of Hormuz \u2014 up from "
     "three claimed on Friday.",
     "WHY IT MATTERS: A claim, not verified. The US blockade of Iranian "
     "oil exports frames the claim.",
     "CLAIM \u2014 IRGC"),
    (3, "S. ASIA", "CONFIRMED", "Reuters / AP",
     "Mine siege ends: 8 hostages dead",
     "Siege ends: 8 hostages dead (1 Australian, 2 South African, "
     "5 Pakistani); 7 attackers killed.",
     "WHY IT MATTERS: 1,000+ evacuated; 1 soldier also killed; Barrick "
     "suspends operations.",
     "8 HOSTAGES DEAD"),
]

MEDIUM = [
    (4, "N. AMERICA", "CONFIRMED", "Reuters",
     "Fort Hood shooter executed by firing squad",
     "Nidal Hasan is executed by firing squad \u2014 the first US military "
     "execution in 60+ years."),
    (5, "GLOBAL", "CONFIRMED", "Reuters / Finnhub",
     "Bitcoin flash-crashes to $41,541",
     "Bitcoin plunges to $41,541, lowest since January 2024, after falling "
     "~30% in 45 hours."),
    (6, "AFRICA", "OFFICIAL", "Africa CDC",
     "Ebola outbreak tops 12,500 cases",
     "Africa CDC: 12,515 cases, 6,166 deaths, a 49.3% fatality rate; the "
     "outbreak passes 200 days."),
    (7, "AFRICA", "CONFIRMED", "Reuters / AFP",
     "Gambia votes: 1.1M voters, marble system",
     "1.1M+ Gambians vote with marbles; Barrow seeks re-election; Touray "
     "is the first woman candidate."),
    (8, "E. ASIA", "CONFIRMED", "Xinhua / Reuters",
     "Tunnel truck fire kills 26 in Fujian",
     "A truck fire in the Jikeng Tunnel, Fuding, kills 26 \u2014 22 at the "
     "scene, 4 in hospital."),
]

SMALL = [
    (9, "E. ASIA", "OFFICIAL", "CNSA",
     "Tianwen-2 samples asteroid Kamo\u02bboalewa",
     "Tianwen-2 takes the first samples from asteroid Kamo\u02bboalewa, "
     "03:59 UTC."),
    (10, "S. AMERICA", "CONFIRMED", "Reuters / AFP",
     "Machado convoy stoned in Venezuela",
     "Machado's convoy is stoned in Venezuela; no injuries reported."),
    (11, "AFRICA", "REPORTED", "AFP",
     "Plateau gunmen kill 50+",
     "Gunmen kill 50+ in Plateau State, AFP reports."),
    (12, "MIDDLE EAST", "CONFIRMED", "Formula 1",
     "Hadjar takes maiden F1 pole",
     "Hadjar takes his first F1 pole: 1:23.956, 0.117s ahead of Antonelli."),
    (13, "GLOBAL", "CONFIRMED", "Reuters",
     "Marchand 3:52.23, Douglass 22.65: WRs fall",
     "Marchand 3:52.23 WR; Douglass 22.65 WR \u2014 twice in one day."),
]

ALSO = [
    (14, "F-16 down near Hormuz, pilot rescued"),
    (15, "Saudi coalition hits Houthis; Farasan pier struck"),
    (16, "Guterres: Hormuz can reopen if US accepts 3.75% cap"),
    (17, "Araghchi: Iran ready for war or diplomacy"),
    (18, "Gaza storm floods 12 camps; 103,000 tents hit since Nov"),
    (19, "France to halve Russian tourist visas by 2027"),
    (20, "Belgium PM calls budget talks for Monday"),
    (21, "AfD seeks first state premier in Saxony-Anhalt"),
    (22, "Kremlin: Europeans must clarify position first"),
    (23, "MI6 chief warns of \u201ccatastrophic\u201d AI risks"),
    (24, "Thailand presses Myanmar on joint river tests"),
    (25, "Semeru erupts again, ash 1,000 m"),
    (26, "S. Sudan voter registration closes: 2,862,400"),
    (27, "Warrap drought: 736,000 face food insecurity"),
    (28, "NZ recount confirms Labour in Wairarapa"),
    (29, "Forrester wins 400 m medley, Oceania record 4:22.36"),
    (30, "Inter fight back from 4-1 down to draw 4-4"),
    (31, "Man Utd fans block bus; 95-min delay, United win 3-1"),
    (32, "Sudan drone strike kills 25 at wedding party"),
    (33, "Uganda bus-taxi crash kills 10 in Kassanda"),
]

NUMBERS = [
    ("33", "STORIES"),
    ("11", "REGIONS"),
    ("12", "KILLED IN UKRAINE"),
    ("5", "TANKERS CLAIMED"),
    ("26", "DEAD IN FUJIAN"),
    ("$41,541", "BITCOIN LOW"),
]

TIMELINE = [
    ("03:59", "Tianwen-2 sample"),
    ("04:37", "NZ recount"),
    ("08:08", "AfD premier push"),
    ("09:55", "MI6 warning"),
    ("13:05", "Bitcoin $41,399"),
    ("13:56", "Swimming WRs"),
    ("16:35", "Man Utd kick-off"),
    ("17:00", "Frosinone 4-4"),
]

# (num, lon, lat, badge dx, badge dy) — offsets where pins crowd together
PINS = [
    (1, 30.52, 50.45, 0, 0),
    (2, 56.27, 26.57, 0, -14),
    (3, 62.10, 28.85, 16, 6),
    (4, -97.78, 31.13, 0, 0),
    (6, 38.75, 9.03, 0, -10),
    (7, -16.58, 13.45, 0, 0),
    (8, 120.20, 27.33, 0, 10),
    (10, -66.88, 10.48, 0, 0),
    (11, 8.89, 9.93, 0, 0),
    (12, 54.61, 24.47, -2, 14),
    (13, 116.39, 39.99, 0, -10),
    (18, 34.47, 31.50, 0, 0),
    (19, 2.35, 48.86, 0, 0),
    (26, 31.58, 4.85, 0, 12),
    (28, 175.50, -41.20, 0, 0),
]

REGION_INDEX = [
    ("E. Europe", 2), ("Middle East", 6), ("S. Asia", 1), ("SE Asia", 2),
    ("Oceania", 2), ("N. America", 1), ("W. Europe", 5), ("E. Asia", 2),
    ("Global", 4), ("Africa", 7), ("S. America", 1),
]

DATE_CHECK = ("DATE CHECK \u2014 Left out: Bolton sentenced (4 Dec) \u00b7 Yoon sentence cut "
              "(4 Dec) \u00b7 Nvidia SEC filing (4 Dec) \u00b7 TSMC Arizona fab (4 Dec) \u00b7 EU "
              "\u20ac1.79B Ukraine (4 Dec) \u00b7 Spain election (29 Nov) \u00b7 NZ Hamilton East "
              "recount (6 Dec) \u00b7 Cognition $3B raise (3 Dec). Every story here happened "
              "or was first reported on 5 December 2026.")

FOOTER = ("Every story happened or was first reported on Saturday 5 December 2026.  Sources: Reuters, "
          "AFP, AP, Xinhua, CNSA, Africa CDC, The Guardian, France 24, Formula 1, FIA, ISW, Finnhub, "
          "NEC South Sudan, Electoral Commission NZ, Straits Times.")


# ---------------------------------------------------------------- cards
def draw_card(d, x, y, w, h, num, region, status, source, title, summary,
              scene_h, title_size, sum_size, sum_lines, tag=None, why=None,
              foot_size=8):
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=BORDER, width=1)
    # scene
    SCENES[num](d, x + 1, y + 1, w - 2, scene_h)
    d.line([x + 1, y + 1 + scene_h, x + w - 1, y + 1 + scene_h], fill=BORDER, width=1)
    num_badge(d, x + 16, y + 16, num)
    if tag:
        tf = SANS_B(8)
        tw = int(d.textlength(tag, font=tf)) + 10
        d.rectangle([x + w - tw - 6, y + 6, x + w - 6, y + 20], fill=RED)
        d.text((x + w - tw - 1, y + 9), tag, font=tf, fill=(255, 255, 255))
    # title
    tx, tw = x + 8, w - 16
    ty = y + scene_h + 8
    for line in wrap(d, title, SERIF_B(title_size), tw):
        d.text((tx, ty), line, font=SERIF_B(title_size), fill=INK)
        ty += title_size + 3
    # summary
    ty += 2
    sf = SANS(sum_size)
    for line in wrap(d, summary, sf, tw)[:sum_lines]:
        d.text((tx, ty), line, font=sf, fill=(44, 40, 32))
        ty += sum_size + 4
    # why-it-matters box (heroes only)
    if why:
        by = y + h - 46
        d.rectangle([x + 6, by, x + w - 6, y + h - 20], fill=GOLD_BG,
                    outline=(216, 190, 130), width=1)
        wf = SANS_I(10)
        wty = by + 3
        for line in wrap(d, why, wf, w - 24)[:2]:
            d.text((x + 12, wty), line, font=wf, fill=(80, 58, 8))
            wty += 12
    footer_row(d, x + 8, y + h - 15, w - 16, region, status, source,
               font_size=foot_size)


def draw_map(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=MAP_OCEAN, outline=BORDER, width=1)
    # equirectangular: lon -180..180 -> x..x+w ; lat 90..-55 -> y..y+h
    # (clamp lat so Antarctica polygons cannot spill below the map panel)
    def proj(lon, lat):
        lat = max(lat, -55.0)
        px = x + (lon + 180.0) / 360.0 * w
        py = y + (90.0 - lat) / 145.0 * h
        return px, py
    for poly in LAND:
        pts = [proj(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=LAND_FILL, outline=LAND_EDGE)
    # graticule
    for lon in range(-150, 181, 30):
        px, _ = proj(lon, 0)
        d.line([px, y, px, y + h], fill=MAP_GRAT, width=1)
    for lat in (60, 30, 0, -30):
        _, py = proj(0, lat)
        d.line([x, py, x + w, py], fill=MAP_GRAT, width=1)
    # pins
    for num, lon, lat, dx, dy in PINS:
        px, py = proj(lon, lat)
        bx, by = px + dx, py + dy
        if dx or dy:
            d.line([px, py, bx, by], fill=RED, width=1)
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=RED)
        d.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=RED,
                  outline=(255, 255, 255), width=1)
        f = SANS_B(8)
        tw = d.textlength(str(num), font=f)
        d.text((bx - tw / 2, by - 5), str(num), font=f, fill=(255, 255, 255))


# ---------------------------------------------------------------- build
def build():
    img = Image.new("RGB", (W, H), PAPER)
    base = ImageDraw.Draw(img)
    overlay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    d = HiDPI(base, od)
    MX = 16  # side margin

    # --- masthead
    draw_ls(d, W // 2, 14, "THE WORLD IN ONE DAY", SANS_B(16), NAVY, spacing=4)
    d.text((W // 2 - d.textlength("SATURDAY, 5 DECEMBER 2026", font=SERIF_B(42)) / 2, 34),
           "SATURDAY, 5 DECEMBER 2026", font=SERIF_B(42), fill=INK)
    d.line([MX, 84, W - MX, 84], fill=INK, width=2)
    d.line([MX, 88, W - MX, 88], fill=INK, width=1)

    # --- timeline
    d.text((MX, 96), "THE DAY IN UTC", font=SANS_B(12), fill=NAVY)
    d.text((W - MX - d.textlength("ALL TIMES UTC", font=SANS(11)), 97),
           "ALL TIMES UTC", font=SANS(11), fill=MUTED)
    ty = 118
    d.line([MX, ty, W - MX, ty], fill=(150, 140, 115), width=2)
    seg = (W - 2 * MX) / len(TIMELINE)
    for i, (t, label) in enumerate(TIMELINE):
        cx = MX + seg * (i + 0.5)
        d.ellipse([cx - 4, ty - 4, cx + 4, ty + 4], fill=RED,
                  outline=(255, 255, 255), width=1)
        tf = SANS_B(10)
        tw = d.textlength(t, font=tf)
        d.text((cx - tw / 2, ty + 8), t, font=tf, fill=RED)
        lf = SANS(9)
        for j, line in enumerate(wrap(d, label, lf, seg - 8)):
            lw = d.textlength(line, font=lf)
            d.text((cx - lw / 2, ty + 20 + j * 10), line, font=lf, fill=INK)

    # --- numbers strip
    ny, nh = 152, 48
    d.rectangle([MX, ny, W - MX, ny + nh], fill=NAVY)
    lx = MX + 10
    d.text((lx, ny + 9), "THE DAY IN", font=SANS_B(12), fill=(255, 255, 255))
    d.text((lx, ny + 25), "NUMBERS", font=SANS_B(12), fill=GOLD)
    cell_w = (W - 2 * MX - 150) / 6
    for i, (num, label) in enumerate(NUMBERS):
        cx = MX + 150 + cell_w * i
        if i:
            d.line([cx, ny + 8, cx, ny + nh - 8], fill=(70, 90, 130), width=1)
        nf = SERIF_B(22)
        d.text((cx + 12, ny + 5), num, font=nf, fill=(255, 255, 255))
        lf = SANS_B(9)
        for j, line in enumerate(wrap(d, label, lf, cell_w - 22)):
            d.text((cx + 12, ny + 29 + j * 9), line, font=lf, fill=(190, 200, 220))

    # --- heroes: 3 across
    hy, hh = 206, 216
    hw = 325
    hx = [MX, MX + hw + 8, MX + 2 * (hw + 8)]
    for (num, region, status, source, title, summary, why, tag), x in zip(HEROES, hx):
        draw_card(d, x, hy, hw, hh, num, region, status, source, title, summary,
                  scene_h=92, title_size=16, sum_size=11, sum_lines=3,
                  tag=tag, why=why, foot_size=9)

    # --- medium: 5 across
    my, mh = 428, 158
    mw, mg = 193, 6
    mx = [17 + i * (mw + mg) for i in range(5)]
    for (num, region, status, source, title, summary), x in zip(MEDIUM, mx):
        draw_card(d, x, my, mw, mh, num, region, status, source, title, summary,
                  scene_h=50, title_size=12, sum_size=10, sum_lines=3)

    # --- small: 5 across
    sy, sh = 592, 116
    for (num, region, status, source, title, summary), x in zip(SMALL, mx):
        draw_card(d, x, sy, mw, sh, num, region, status, source, title, summary,
                  scene_h=34, title_size=12, sum_size=9, sum_lines=2)

    # --- bottom: map + also on
    by, bh = 714, 224
    # map panel
    map_w = 340
    d.rectangle([MX, by, MX + map_w, by + bh], fill=CARD, outline=BORDER, width=1)
    mt = "WHERE IT HAPPENED"
    d.text((MX + (map_w - d.textlength(mt, font=SERIF_B(13))) / 2, by + 6),
           mt, font=SERIF_B(13), fill=INK)
    map_x, map_y, map_h = MX + 8, by + 28, 116
    draw_map(d, map_x, map_y, map_w - 16, map_h)
    # region index (11 entries, 2 columns x 6 rows)
    iy = by + 28 + map_h + 6
    d.text((MX + 8, iy), "REGION INDEX", font=SANS_B(9), fill=NAVY)
    iy += 12
    half = (len(REGION_INDEX) + 1) // 2
    for col in range(2):
        cx = MX + 8 + col * 165
        for j, (name, cnt) in enumerate(REGION_INDEX[col * half:(col + 1) * half]):
            d.text((cx, iy + j * 10), f"{name} {cnt}", font=SANS(9), fill=(44, 40, 32))
    # also-on panel
    ax = MX + map_w + 8
    aw = W - MX - ax
    d.rectangle([ax, by, ax + aw, by + bh], fill=CARD, outline=BORDER, width=1)
    at = "ALSO ON 5 DECEMBER"
    d.text((ax + (aw - d.textlength(at, font=SERIF_B(13))) / 2, by + 6),
           at, font=SERIF_B(13), fill=INK)
    d.line([ax + 10, by + 26, ax + aw - 10, by + 26], fill=BORDER, width=1)
    col_w = (aw - 24) / 2
    af = SANS(10)
    left, right = ALSO[:9], ALSO[9:]
    for col, items in enumerate((left, right)):
        cx = ax + 12 + col * (col_w + 4)
        yy = by + 32
        for num, head in items:
            lines = wrap(d, head, af, col_w - 22)
            for j, line in enumerate(lines):
                if j == 0:
                    nf = SANS_B(10)
                    d.text((cx, yy), f"{num}.", font=nf, fill=RED)
                    d.text((cx + 22, yy), line, font=af, fill=INK)
                else:
                    d.text((cx + 22, yy), line, font=af, fill=INK)
                yy += 12
            yy += 6
    # --- date check strip
    dy, dh = 944, 34
    d.rectangle([MX, dy, W - MX, dy + dh], fill=(250, 232, 220),
                outline=(214, 170, 150), width=1)
    df = SANS(10)
    dty = dy + 4
    for line in wrap(d, DATE_CHECK, df, W - 2 * MX - 16):
        d.text((MX + 8, dty), line, font=df, fill=(90, 30, 20))
        dty += 13
    # --- footer
    ff = SANS(9)
    fty = dy + dh + 6
    for line in wrap(d, FOOTER, ff, W - 2 * MX):
        lw = d.textlength(line, font=ff)
        d.text(((W - lw) / 2, fty), line, font=ff, fill=MUTED)
        fty += 12
    d.line([MX, 1012, W - MX, 1012], fill=INK, width=1)
    overlay = overlay.resize((W, H), Image.LANCZOS)
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    return img


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    img = build()
    img.save(out, format="PNG", optimize=True)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
