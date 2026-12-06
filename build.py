"""Build entry.png for news-image-20261205 (acct1, Arminalyun).

Fresh rewrite, written in this session from RESEARCH.md + the acct1
winning formula. Flat-vector newspaper front page, 1024x1024, deterministic:
same bytes on every run. Stdlib + Pillow only, no network.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "entry.png"

W, H = 1024, 1024
MARGIN = 14

# --- palette: newspaper cream, navy, brick red ---------------------------
PAPER = (247, 241, 227)
PAPER_DARK = (236, 229, 208)
INK = (24, 24, 30)
NAVY = (18, 38, 66)
NAVY_LIGHT = (32, 62, 96)
RED = (178, 34, 28)
RED_DARK = (140, 24, 20)
CREAM = (255, 248, 232)
GOLD = (176, 124, 24)
GREY = (110, 108, 100)
LINE = (120, 112, 92)
SKY = (140, 178, 205)
SEA = (58, 110, 150)
SAND = (214, 186, 130)

# --- region colours -------------------------------------------------------
REGION_COLORS = {
    "N. AMERICA": (46, 125, 60),
    "S. AMERICA": (214, 110, 30),
    "W. EUROPE": (48, 92, 178),
    "E. EUROPE": (84, 72, 160),
    "MIDDLE EAST": (128, 66, 150),
    "AFRICA": (18, 128, 118),
    "S. ASIA": (178, 34, 60),
    "E. ASIA": (150, 108, 20),
    "SE ASIA": (198, 64, 110),
    "OCEANIA": (122, 84, 52),
    "GLOBAL": (96, 96, 100),
}
STATUS_COLORS = {
    "CONFIRMED": (46, 125, 60),
    "CLAIM": (178, 34, 28),
    "REPORTED": (176, 124, 24),
    "OFFICIAL": (48, 92, 178),
}

def _pick_font(*candidates):
    """First existing font file wins; DejaVu is the fallback."""
    import os
    for cand in candidates:
        if os.path.exists(cand):
            return cand
    return candidates[-1]


NOTO = "/usr/share/fonts/truetype/noto"
DEJAVU = "/usr/share/fonts/truetype/dejavu"
SERIF = _pick_font(f"{NOTO}/NotoSerif-Regular.ttf", f"{DEJAVU}/DejaVuSerif.ttf")
SERIF_B = _pick_font(f"{NOTO}/NotoSerif-Bold.ttf", f"{DEJAVU}/DejaVuSerif-Bold.ttf")
SANS = _pick_font(f"{NOTO}/NotoSans-Regular.ttf", f"{DEJAVU}/DejaVuSans.ttf")
SANS_B = _pick_font(f"{NOTO}/NotoSans-Bold.ttf", f"{DEJAVU}/DejaVuSans-Bold.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def shrink_to_fit(draw, text, path, size, max_w, min_size=7):
    """Largest font size <= size whose text fits max_w."""
    s = size
    while s > min_size:
        fnt = font(path, s)
        if draw.textlength(text, font=fnt) <= max_w:
            return fnt
        s -= 1
    return font(path, min_size)


def draw_tracked(draw, text, path, size, max_w, cx, top, bottom, fill, tracking=4):
    """Draw text glyph-by-glyph with explicit letter tracking.

    Masthead fix: the old single d.text() call at 46pt placed the glyph
    box (ascender top at y) down across the rules at y=70, and Noto Serif
    Bold's tight default spacing let neighbouring serifs touch. Drawing
    each glyph with `tracking` px of air between them, anchored on the
    baseline and shrunk until the ink box fits top..bottom, keeps every
    letter separate and clear of the rules.
    """
    s = size
    while s > 7:
        fnt = font(path, s)
        widths = [draw.textlength(ch, font=fnt) + tracking for ch in text]
        total = sum(widths) - tracking
        bbox = draw.textbbox((0, 0), text, font=fnt, anchor="ls")
        if total <= max_w and (bbox[3] - bbox[1]) <= (bottom - top):
            break
        s -= 1
    baseline = top - bbox[1]
    x = cx - total / 2
    for ch, wdt in zip(text, widths):
        draw.text((x, baseline), ch, font=fnt, fill=fill, anchor="ls")
        x += wdt
    return fnt


def wrap_text(draw, text, fnt, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def headline_lines(draw, text, path, size, max_w, max_lines=2):
    """Headline wrap that avoids a lone word on the last line: retry 1pt smaller,
    else rebalance (pull the previous line's last word down)."""
    fnt = shrink_to_fit(draw, text, path, size, max_w)
    full = wrap_text(draw, text, fnt, max_w)
    lines = full[:max_lines]
    if len(lines) == 2 and len(lines[1].split()) == 1 and len(lines[1]) <= 5 and fnt.size > 8:
        fnt2 = font(path, fnt.size - 1)
        lines2 = wrap_text(draw, text, fnt2, max_w)[:max_lines]
        if len(lines2) <= 2:
            return fnt2, lines2
    if len(full) == 2 and len(lines[1].split()) == 1 and len(lines[0].split()) >= 2:
        # shrink already bottomed out (7pt): rebalancing is the only fix left
        prev = lines[0].split()
        new_last = prev[-1] + " " + lines[1]
        if draw.textlength(new_last, font=fnt) <= max_w:
            return fnt, [" ".join(prev[:-1]), new_last]
    return fnt, lines


def draw_wrapped(draw, x, y, text, fnt, fill, max_w, leading=None):
    """Draw wrapped text; returns y just below the last line."""
    if leading is None:
        leading = fnt.size + 3
    for line in wrap_text(draw, text, fnt, max_w):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


def clipped_panel(base, x, y, w, h):
    """A fresh transparent layer the size of a panel; paste it back clipped."""
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return layer, ImageDraw.Draw(layer), (x, y)


def paste_layer(base, layer, pos):
    base.paste(layer, pos, layer)


def tag_chip(draw, x, y, label, bg, fg=(255, 255, 255), size=10):
    """Small rounded label; returns width used."""
    fnt = font(SANS_B, size)
    tw = draw.textlength(label, font=fnt)
    w = int(tw) + 10
    h = size + 7
    draw.rounded_rectangle([x, y, x + w, y + h], radius=3, fill=bg)
    draw.text((x + 5, y + 3), label, font=fnt, fill=fg)
    return w


def number_badge(draw, cx, cy, num, r=11, bg=RED, fg=(255, 255, 255)):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg, outline=(255, 255, 255), width=2)
    fnt = font(SANS_B, 12 if r >= 11 else 10)
    tw = draw.textlength(str(num), font=fnt)
    draw.text((cx - tw / 2, cy - 7), str(num), font=fnt, fill=fg)


# --- scene painters: flat-vector, layered, drawn inside their own box -----
# Each painter receives (d, w, h) where d draws on a transparent layer of
# size w x h. Nothing may assume coordinates outside that box.


def paint_kyiv(d, w, h):
    """Night Kyiv: dark sky, skyline, intercepts, dam below."""
    d.rectangle([0, 0, w, h], fill=(16, 22, 48))
    for sx, sy in [(18, 12), (52, 26), (96, 9), (150, 22), (210, 10), (260, 28), (300, 14)]:
        if sx < w:
            d.ellipse([sx, sy, sx + 3, sy + 3], fill=(255, 240, 180))
    # moon
    d.ellipse([w - 42, 8, w - 18, 32], fill=(240, 228, 180))
    # skyline silhouettes
    base = h - 26
    for bx, bw, bh in [(0, 34, 30), (30, 26, 44), (54, 30, 36), (82, 24, 52), (104, 34, 40),
                       (136, 28, 58), (162, 30, 34), (190, 26, 46), (214, 32, 38), (244, 28, 50),
                       (270, 30, 32), (296, 24, 42)]:
        if bx < w:
            d.rectangle([bx, base - bh, min(bx + bw, w), base], fill=(8, 12, 30))
            for wy in range(base - bh + 6, base - 4, 10):
                for wx in range(bx + 5, min(bx + bw - 4, w), 9):
                    d.rectangle([wx, wy, wx + 3, wy + 4], fill=(255, 205, 90))
    # golden church dome (Kyiv) rising above the skyline
    dx0 = 118
    d.rectangle([dx0, base - 66, dx0 + 16, base], fill=(8, 12, 30))
    d.ellipse([dx0 - 2, base - 80, dx0 + 18, base - 62], fill=(240, 190, 60))
    d.rectangle([dx0 + 7, base - 86, dx0 + 9, base - 80], fill=(240, 190, 60))
    # searchlight beams sweeping the sky
    for bx, ang in [(40, -28), (260, 24)]:
        d.line([bx, base, bx + ang, 4], fill=(255, 240, 180), width=2)
    # intercept bursts in the sky
    for cx, cy in [(70, 22), (180, 16), (250, 30)]:
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(255, 170, 40))
        d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(255, 240, 180))
        d.line([cx - 14, cy + 10, cx, cy + 4], fill=(255, 200, 90), width=2)
    # dam: wall + water at the bottom
    d.rectangle([0, base, w, h], fill=(52, 84, 120))
    d.rectangle([0, base, w, base + 6], fill=(70, 70, 78))
    for gx in range(8, w, 26):
        d.rectangle([gx, base + 2, gx + 8, base + 5], fill=(200, 205, 210))
    # dam gates + spillway streams
    for gx in range(20, w - 10, 52):
        d.rectangle([gx, base, gx + 14, base + 6], fill=(30, 44, 60))
        d.line([gx + 3, base + 6, gx + 3, h - 9], fill=(200, 225, 240), width=2)
        d.line([gx + 11, base + 6, gx + 11, h - 9], fill=(200, 225, 240), width=2)
    d.line([0, h - 8, w, h - 8], fill=(180, 215, 235), width=2)


def paint_hormuz(d, w, h):
    """Strait of Hormuz: sea, five tankers, smoke, sun."""
    d.rectangle([0, 0, w, h], fill=(214, 226, 232))
    d.ellipse([w - 58, 6, w - 16, 48], fill=(240, 190, 90))
    # distant cliffs
    d.polygon([(0, 52), (60, 26), (120, 52)], fill=(150, 140, 118))
    d.polygon([(w - 130, 52), (w - 70, 30), (w, 52)], fill=(150, 140, 118))
    # sea
    d.rectangle([0, 52, w, h], fill=SEA)
    for wy in (62, 76, 92):
        for wx in range(6, w, 34):
            d.line([wx, wy, wx + 18, wy], fill=(150, 200, 225), width=2)
    # five tankers, staggered
    hulls = [(8, 66, 64), (76, 78, 56), (140, 64, 68), (212, 80, 54), (270, 68, 48)]
    for hx, hy, hw in hulls:
        if hx + hw > w:
            hw = w - hx - 2
        # wake trailing behind the hull
        d.line([hx - 8, hy + 13, hx - 2, hy + 13], fill=(200, 225, 240), width=2)
        d.line([hx - 6, hy + 16, hx, hy + 16], fill=(180, 215, 235), width=1)
        d.rectangle([hx, hy, hx + hw, hy + 12], fill=(150, 40, 34))
        d.rectangle([hx, hy + 9, hx + hw, hy + 12], fill=(110, 28, 24))
        d.rectangle([hx, hy - 8, hx + hw - 14, hy], fill=(210, 205, 195))
        # bridge tower with lit windows
        d.rectangle([hx + hw - 16, hy - 18, hx + hw - 8, hy - 8], fill=(240, 240, 235))
        d.rectangle([hx + hw - 15, hy - 16, hx + hw - 9, hy - 13], fill=(40, 90, 140))
        d.rectangle([hx + 6, hy - 6, hx + 14, hy], fill=(240, 200, 60))
        # deck containers
        for cx in range(hx + 18, hx + hw - 20, 12):
            d.rectangle([cx, hy - 6, cx + 9, hy - 1], fill=(90, 140, 90))
    # oil platform silhouette on the horizon
    px0, py0 = 182, 52
    d.rectangle([px0, py0 - 22, px0 + 26, py0], fill=(90, 84, 74))
    d.line([px0 + 4, py0 - 22, px0 + 22, py0 - 22], fill=(90, 84, 74), width=2)
    d.line([px0 + 13, py0 - 22, px0 + 13, py0 - 32], fill=(90, 84, 74), width=2)
    # smoke plumes from two tankers
    for sx, sy in [(100, 60), (232, 62)]:
        d.ellipse([sx, sy - 16, sx + 16, sy], fill=(90, 90, 90))
        d.ellipse([sx + 6, sy - 26, sx + 20, sy - 10], fill=(120, 120, 120))
        d.ellipse([sx + 12, sy - 34, sx + 24, sy - 20], fill=(150, 150, 150))


def paint_reko(d, w, h):
    """Desert mine: dunes, headframe tower, trucks, helicopter."""
    d.rectangle([0, 0, w, h], fill=(238, 214, 160))
    d.ellipse([30, 8, 66, 44], fill=(245, 205, 110))
    d.polygon([(0, 62), (90, 34), (190, 62)], fill=(206, 172, 112))
    d.polygon([(150, 62), (250, 38), (w, 62)], fill=(206, 172, 112))
    d.rectangle([0, 62, w, h], fill=SAND)
    # mine headframe tower
    tx, ty = 56, 62
    d.line([tx, ty, tx + 14, ty - 44], fill=(70, 60, 50), width=3)
    d.line([tx + 28, ty, tx + 14, ty - 44], fill=(70, 60, 50), width=3)
    d.line([tx + 2, ty - 14, tx + 26, ty - 14], fill=(70, 60, 50), width=2)
    d.line([tx + 5, ty - 30, tx + 23, ty - 30], fill=(70, 60, 50), width=2)
    d.rectangle([tx + 8, ty - 52, tx + 20, ty - 44], fill=(90, 80, 66))
    # conveyor + trucks
    d.line([90, 58, 210, 40], fill=(90, 80, 66), width=4)
    for bx in range(100, 205, 18):
        d.rectangle([bx, 46, bx + 8, 52], fill=(120, 104, 80))
    # ore piles beside the road
    for ox, oy, ow in [(96, 84, 34), (140, 86, 26)]:
        d.polygon([(ox, oy), (ox + ow // 2, oy - 12), (ox + ow, oy)], fill=(150, 118, 70))
    for cx in (150, 190, 230):
        d.rectangle([cx, 66, cx + 26, 78], fill=(178, 60, 40))
        d.rectangle([cx + 26, 70, cx + 34, 78], fill=(200, 190, 170))
        d.rectangle([cx + 28, 71, cx + 32, 75], fill=(140, 190, 220))
        d.ellipse([cx + 4, 78, cx + 10, 84], fill=INK)
        d.ellipse([cx + 20, 78, cx + 26, 84], fill=INK)
    # birds in the sky
    for bx, by in [(120, 14), (140, 20), (210, 10)]:
        d.line([bx, by, bx + 5, by - 3, bx + 10, by], fill=(90, 80, 66), width=2)
    # helicopter
    d.ellipse([252, 16, 292, 28], fill=(60, 90, 70))
    d.line([244, 20, 300, 20], fill=INK, width=2)
    d.line([292, 22, 306, 30], fill=(60, 90, 70), width=3)
    # dust puffs
    for px, py in [(120, 88), (170, 92), (230, 90)]:
        d.ellipse([px, py, px + 14, py + 7], fill=(226, 204, 158))


def paint_forthood(d, w, h):
    """Courthouse columns + flag, restrained, no gore. Scales to any h."""
    d.rectangle([0, 0, w, h], fill=(226, 222, 205))
    ground = h - 6
    d.rectangle([0, ground, w, h], fill=(150, 140, 118))
    # flag pole + US flag (simplified)
    d.rectangle([w - 34, 4, w - 32, ground], fill=(90, 90, 90))
    d.ellipse([w - 36, 1, w - 30, 6], fill=(240, 200, 60))
    d.rectangle([w - 34, 4, w - 6, 18], fill=(178, 34, 28))
    d.rectangle([w - 34, 8, w - 6, 10], fill=(255, 255, 255))
    d.rectangle([w - 34, 13, w - 6, 15], fill=(255, 255, 255))
    d.rectangle([w - 34, 4, w - 22, 11], fill=NAVY)
    for sx in range(w - 32, w - 23, 4):
        for sy in (5, 8):
            d.ellipse([sx, sy, sx + 1, sy + 1], fill=(255, 255, 255))
    # courthouse: pediment + columns
    apex = 4
    ped = 4 + max(8, (h - 24) // 3)
    d.polygon([(20, ped), (w - 60, ped), (w // 2 - 20, apex)], fill=(200, 192, 168))
    d.rectangle([20, ped, w - 60, ped + 4], fill=(180, 172, 146))
    col_top = ped + 4
    for cx in range(30, w - 66, 26):
        d.rectangle([cx, col_top, cx + 10, ground], fill=(240, 234, 214))
        d.rectangle([cx - 2, col_top, cx + 12, col_top + 3], fill=(220, 212, 188))
        d.rectangle([cx - 2, ground - 3, cx + 12, ground], fill=(220, 212, 188))
    d.rectangle([20, ground - 3, w - 60, ground], fill=(180, 172, 146))
    # entrance door between the middle columns + steps
    door_x = 70
    d.rectangle([door_x, ground - 16, door_x + 12, ground - 3], fill=(90, 70, 50))
    d.rectangle([door_x + 5, ground - 16, door_x + 7, ground - 3], fill=(200, 190, 170))
    d.rectangle([16, ground, w - 56, ground + 2], fill=(200, 192, 168))
    d.rectangle([12, ground + 2, w - 52, ground + 4], fill=(180, 172, 146))


def paint_bitcoin(d, w, h):
    """Falling chart, big red arrow, -30% label. Scales to any h."""
    d.rectangle([0, 0, w, h], fill=(250, 244, 228))
    # grid
    for gy in range(10, h - 6, max(10, (h - 16) // 3)):
        d.line([8, gy, w - 8, gy], fill=(225, 218, 200), width=1)
    # falling line: high left, crash right
    xs = [0.05, 0.21, 0.36, 0.52, 0.68, 0.81, 0.89, 0.95]
    ys = [0.20, 0.25, 0.22, 0.38, 0.32, 0.58, 0.76, 0.80]
    pts = [(int(w * fx), int(h * fy)) for fx, fy in zip(xs, ys)]
    d.line(pts, fill=RED, width=3, joint="curve")
    for px, py in pts[::2]:
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=RED)
    # price axis label, clear of the line start
    lf = font(SANS_B, 8)
    d.text((8, 18), "$58k", font=lf, fill=GREY)
    # volume bars along the bottom, clear of the arrowhead
    for vx, vh in [(70, 5), (98, 8), (126, 6), (154, 10)]:
        if vx + 12 < w - 8:
            d.rectangle([vx, h - 6 - vh, vx + 12, h - 6], fill=(200, 170, 170))
    # red arrow head at the end
    ex, ey = pts[-1]
    d.polygon([(ex, ey + 2), (ex - 12, ey - 4), (ex - 4, ey + 10)], fill=RED)
    # coin
    d.ellipse([w - 44, 4, w - 12, 36], fill=(240, 180, 40), outline=(176, 124, 24), width=2)
    fnt = font(SANS_B, 18)
    d.text((w - 34, 9), "B", font=fnt, fill=(140, 96, 10))
    # -30% tag
    fnt2 = font(SANS_B, 13)
    d.rounded_rectangle([8, h - 22, 62, h - 5], radius=3, fill=RED)
    d.text((13, h - 19), "-30%", font=fnt2, fill=(255, 255, 255))


def paint_ebola(d, w, h):
    """Health worker + big case counts, Africa-centred palette."""
    d.rectangle([0, 0, w, h], fill=(222, 232, 224))
    # big soft circle backdrop
    d.ellipse([w // 2 - 52, -18, w // 2 + 52, 86], fill=(190, 214, 196))
    # PPE figure: hood + goggles + gown (kept above the bottom number strip)
    cx = w // 2 - 34
    d.ellipse([cx - 14, 12, cx + 14, 36], fill=(255, 255, 255), outline=(150, 160, 150), width=2)
    d.rectangle([cx - 8, 24, cx + 8, 30], fill=(120, 170, 200))
    # goggles across the hood
    d.rectangle([cx - 11, 20, cx + 11, 28], fill=(40, 90, 140), outline=(255, 255, 255), width=1)
    d.line([cx - 11, 24, cx + 11, 24], fill=(255, 255, 255), width=1)
    d.polygon([(cx - 20, 38), (cx + 20, 38), (cx + 28, h - 6), (cx - 28, h - 6)], fill=(240, 240, 235))
    d.rectangle([cx - 20, 38, cx + 20, 44], fill=(200, 200, 190))
    # gloved hand holding a clipboard beside the figure
    d.rectangle([cx + 18, 20, cx + 32, 32], fill=(200, 190, 160), outline=(120, 110, 90))
    d.ellipse([cx + 14, 20, cx + 22, 28], fill=(120, 170, 200))
    for lx in range(cx + 21, cx + 30, 3):
        d.line([lx, 24, lx + 2, 24], fill=(120, 110, 90), width=1)
    # medical cross badge
    d.rectangle([w - 34, 12, w - 22, 36], fill=RED)
    d.rectangle([w - 40, 18, w - 16, 30], fill=RED)
    # virus dots
    for vx, vy, vr in [(18, 14, 5), (w - 52, 52, 4), (24, 62, 4), (w - 18, 74, 5)]:
        d.ellipse([vx - vr, vy - vr, vx + vr, vy + vr], fill=(150, 60, 60))
        for dx, dy in [(-vr, 0), (vr, 0), (0, -vr), (0, vr)]:
            d.line([vx, vy, vx + dx * 2, vy + dy * 2], fill=(150, 60, 60), width=1)
    # big number strip at bottom
    d.rectangle([0, h - 22, w, h], fill=NAVY)
    fnt = font(SANS_B, 12)
    d.text((8, h - 19), "12,515 CASES", font=fnt, fill=(255, 255, 255))
    d.text((w - 78, h - 19), "CFR 49.3%", font=fnt, fill=(255, 210, 90))


def paint_gambia(d, w, h):
    """Ballot box + marbles, Gambia flag bands. Scales to any h."""
    d.rectangle([0, 0, w, h], fill=(238, 232, 214))
    # flag bands top
    band = max(4, int(h * 0.10))
    d.rectangle([0, 0, w, band], fill=(206, 34, 44))
    d.rectangle([0, band, w, band + 2], fill=(255, 255, 255))
    d.rectangle([0, band + 2, w, band * 2 + 2], fill=(24, 60, 150))
    d.rectangle([0, band * 2 + 2, w, band * 2 + 4], fill=(255, 255, 255))
    d.rectangle([0, band * 2 + 4, w, band * 3 + 4], fill=(24, 120, 60))
    # ballot box
    top = band * 3 + 6
    bx, by = w // 2 - 42, top
    bh = max(12, h - by - 6)
    d.rectangle([bx, by, bx + 84, by + bh], fill=(150, 110, 70))
    d.rectangle([bx - 6, by - 5, bx + 90, by + 1], fill=(120, 86, 52))
    d.rectangle([bx + 30, by - 3, bx + 54, by], fill=(40, 40, 40))
    fnt = font(SANS_B, 13)
    d.text((bx + 27, by + bh // 2 - 7), "VOTE", font=fnt, fill=(255, 248, 232))
    # marbles resting on the ground beside the box
    gy = h - 14
    for mx, mc in [(bx - 16, (206, 34, 44)), (bx + 88, (24, 60, 150)), (bx + 104, (24, 120, 60))]:
        if 0 <= mx and mx + 12 <= w:
            d.ellipse([mx, gy, mx + 12, gy + 12], fill=mc, outline=(255, 255, 255), width=1)


def paint_fujian(d, w, h):
    """Tunnel arch, burning truck, bus behind. Scales to any h."""
    d.rectangle([0, 0, w, h], fill=(210, 200, 180))
    # mountain + tunnel mouth
    d.polygon([(0, h), (0, h // 3), (w // 2, 4), (w, h // 3), (w, h)], fill=(120, 108, 88))
    arch_w = min(62, w // 3)
    ax0, ax1 = w // 2 - arch_w, w // 2 + arch_w
    d.pieslice([ax0, 10, ax1, 10 + arch_w], 180, 360, fill=(40, 40, 44))
    d.rectangle([ax0, 10 + arch_w // 2, ax1, h], fill=(40, 40, 44))
    # road
    d.polygon([(ax0 + 8, h), (ax1 - 8, h), (ax1 + 14, h - 3), (ax0 - 14, h - 3)], fill=(70, 70, 74))
    # truck inside the tunnel mouth
    tw, th = 44, 13
    tx0, ty0 = w // 2 - tw // 2 - 4, h - th - 6
    d.rectangle([tx0, ty0, tx0 + tw - 12, ty0 + th], fill=(178, 60, 40))
    d.rectangle([tx0 + tw - 12, ty0 + 4, tx0 + tw, ty0 + th], fill=(200, 190, 170))
    d.ellipse([tx0 + 4, ty0 + th, tx0 + 10, ty0 + th + 5], fill=INK)
    d.ellipse([tx0 + tw - 10, ty0 + th, tx0 + tw - 4, ty0 + th + 5], fill=INK)
    # small car waiting left of the truck inside the tunnel
    cx0, cy0 = ax0 + 6, ty0 + 1
    if cx0 + 26 < tx0 - 2:
        d.rectangle([cx0, cy0, cx0 + 26, cy0 + 10], fill=(200, 190, 170))
        d.polygon([(cx0 + 5, cy0), (cx0 + 9, cy0 - 5), (cx0 + 19, cy0 - 5), (cx0 + 22, cy0)],
                  fill=(200, 190, 170))
        d.rectangle([cx0 + 8, cy0 - 4, cx0 + 19, cy0], fill=(140, 190, 220))
        d.ellipse([cx0 + 3, cy0 + 10, cx0 + 8, cy0 + 14], fill=INK)
        d.ellipse([cx0 + 18, cy0 + 10, cx0 + 23, cy0 + 14], fill=INK)
        d.ellipse([cx0 + 22, cy0 + 3, cx0 + 26, cy0 + 7], fill=(255, 240, 180))
    # tunnel ceiling lights
    for lx in range(ax0 + 10, ax1 - 8, 22):
        d.ellipse([lx, 14, lx + 5, 18], fill=(255, 220, 120))
    # flames above the truck
    for fx, fs in [(tx0 + 2, 10), (tx0 + 14, 14), (tx0 + 28, 9)]:
        fy = ty0
        d.polygon([(fx, fy), (fx + fs // 2, fy - fs), (fx + fs, fy)], fill=(255, 140, 30))
        d.polygon([(fx + 3, fy), (fx + fs // 2, fy - fs // 2), (fx + fs - 3, fy)], fill=(255, 210, 60))
    # smoke wisp
    sy = max(2, ty0 - 22)
    d.ellipse([tx0 + 6, sy, tx0 + 20, sy + 8], fill=(120, 120, 120))


def paint_tianwen(d, w, h):
    """Deep space: stars, grey asteroid, probe with panels. Scales to any h."""
    d.rectangle([0, 0, w, h], fill=(12, 16, 40))
    for sx, sy in [(10, 8), (34, 18), (70, 6), (110, 14), (150, 8), (180, 20), (30, 34), (120, 30)]:
        if sx < w - 4 and sy < h - 4:
            d.ellipse([sx, sy, sx + 2, sy + 2], fill=(255, 255, 255))
    # asteroid: lumpy grey rock
    ax, ay = w // 2 - 30, int(h * 0.52)
    ah = int(h * 0.42)
    d.ellipse([ax, ay, ax + 60, ay + ah], fill=(150, 146, 138))
    d.ellipse([ax + 10, ay + 4, ax + 26, ay + ah // 2], fill=(120, 116, 108))
    d.ellipse([ax + 34, ay + ah // 2, ax + 48, ay + ah - 4], fill=(120, 116, 108))
    # craters on the rock
    for cx, cy, cr in [(ax + 16, ay + 8, 4), (ax + 40, ay + 6, 3), (ax + 28, ay + ah - 8, 5)]:
        d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(110, 106, 98),
                  outline=(170, 166, 158))
    # small Earth in the corner
    ex, ey = w - 26, h - 22
    d.ellipse([ex, ey, ex + 16, ey + 16], fill=(60, 120, 200))
    d.ellipse([ex + 3, ey + 4, ex + 9, ey + 9], fill=(90, 160, 90))
    d.ellipse([ex + 9, ey + 10, ex + 13, ey + 14], fill=(90, 160, 90))
    # probe above the rock: body + two panels + arm
    px, py = w // 2 - 8, max(2, ay - 20)
    d.rectangle([px, py, px + 16, py + 10], fill=(210, 205, 190), outline=(120, 120, 120))
    d.rectangle([px - 22, py + 2, px, py + 8], fill=(40, 90, 160))
    d.rectangle([px + 16, py + 2, px + 38, py + 8], fill=(40, 90, 160))
    d.line([px + 8, py + 10, px + 8, ay + 2], fill=(200, 200, 200), width=2)
    d.ellipse([px + 4, ay - 1, px + 12, ay + 5], fill=(240, 200, 60))


def paint_machado(d, w, h):
    """Convoy on a road, stones flying, no injuries. Scales to any h."""
    d.rectangle([0, 0, w, h], fill=(232, 226, 208))
    road = h - 14
    d.rectangle([0, road, w, h], fill=(90, 88, 84))
    d.line([0, road, w, road], fill=(240, 200, 60), width=2)
    for lx in range(10, w, 30):
        d.line([lx, h - 7, lx + 14, h - 7], fill=(255, 255, 255), width=2)
    # two cars
    car_h = 16
    base = road - 2
    for cx, col in [(16, (30, 90, 160)), (86, (150, 40, 34))]:
        d.rectangle([cx, base - car_h, cx + 58, base], fill=col)
        d.polygon([(cx + 12, base - car_h), (cx + 22, base - car_h - 8),
                   (cx + 42, base - car_h - 8), (cx + 50, base - car_h)], fill=col)
        d.rectangle([cx + 16, base - car_h - 6, cx + 44, base - car_h], fill=(180, 210, 230))
        d.ellipse([cx + 8, base - 6, cx + 18, base + 2], fill=INK)
        d.ellipse([cx + 40, base - 6, cx + 50, base + 2], fill=INK)
    # stones in the air (only where they fit above the cars)
    for sx, sy in [(70, 8), (96, 4), (120, 10), (140, 5)]:
        if sy + 8 < base - car_h - 8:
            d.polygon([(sx, sy), (sx + 7, sy + 3), (sx + 3, sy + 8)], fill=(110, 104, 92))
    # motorcycle escort ahead of the convoy
    mx0 = 156
    if mx0 + 22 < w:
        d.line([mx0, base - 2, mx0 + 22, base - 2], fill=INK, width=2)
        d.ellipse([mx0 + 1, base - 7, mx0 + 7, base - 1], fill=INK)
        d.ellipse([mx0 + 16, base - 7, mx0 + 22, base - 1], fill=INK)
        d.line([mx0 + 6, base - 7, mx0 + 12, base - 14], fill=INK, width=2)
        d.ellipse([mx0 + 10, base - 18, mx0 + 15, base - 13], fill=(240, 200, 140))
    # dust kicked up behind the cars
    for dx, dy in [(4, base - 10), (12, base - 14), (20, base - 8)]:
        d.ellipse([dx, dy, dx + 10, dy + 5], fill=(210, 204, 186))
    # motion lines
    for my in (6, 12):
        d.line([w - 40, my, w - 8, my], fill=(160, 155, 140), width=2)


def paint_plateau(d, w, h):
    """Village huts, hills, hot sun. Scales to any h."""
    d.rectangle([0, 0, w, h], fill=(244, 226, 180))
    d.ellipse([w - 40, 4, w - 8, 36], fill=(240, 170, 60))
    ground = int(h * 0.52)
    d.polygon([(0, ground), (70, ground - 14), (150, ground)], fill=(170, 140, 90))
    d.polygon([(110, ground), (190, ground - 12), (w, ground)], fill=(170, 140, 90))
    d.rectangle([0, ground, w, h], fill=(206, 172, 112))
    # huts: cone roofs + round walls
    hut_h = max(14, h - ground - 6)
    for hx, hs in [(16, 30), (62, 26), (108, 32), (152, 24)]:
        hy = ground + 4
        wall_bot = min(hy + hut_h // 2 + 6, h - 2)
        d.polygon([(hx, hy), (hx + hs // 2, hy - hut_h // 2), (hx + hs, hy)], fill=(150, 96, 52))
        d.rectangle([hx + 3, hy, hx + hs - 3, wall_bot], fill=(220, 200, 160))
        d.rectangle([hx + hs // 2 - 3, hy + 4, hx + hs // 2 + 3, wall_bot], fill=(90, 60, 40))
    # acacia tree
    d.rectangle([w - 26, ground - 12, w - 22, ground + 2], fill=(110, 80, 50))
    d.ellipse([w - 44, ground - 22, w - 4, ground - 8], fill=(90, 130, 60))
    # cooking fire with smoke between the huts
    fx, fy = 96, h - 8
    d.polygon([(fx - 5, fy), (fx, fy - 8), (fx + 5, fy)], fill=(255, 140, 30))
    d.polygon([(fx - 2, fy), (fx, fy - 4), (fx + 2, fy)], fill=(255, 210, 60))
    d.ellipse([fx - 4, fy - 16, fx + 6, fy - 10], fill=(200, 200, 200))
    d.ellipse([fx - 2, fy - 22, fx + 8, fy - 16], fill=(220, 220, 220))
    # fence posts along the foreground
    for px in range(8, w - 8, 24):
        d.rectangle([px, h - 10, px + 3, h - 2], fill=(110, 80, 50))
    d.line([8, h - 6, w - 8, h - 6], fill=(110, 80, 50), width=1)
    # birds in the sky
    for bx, by in [(40, 8), (60, 14), (150, 6)]:
        d.line([bx, by, bx + 5, by - 3, bx + 10, by], fill=(90, 80, 66), width=2)


def paint_hadjar(d, w, h):
    """F1 car side profile, checkered flag, pole time. Scales to any h."""
    d.rectangle([0, 0, w, h], fill=(232, 236, 240))
    # track
    track = h - 12
    d.rectangle([0, track, w, h], fill=(70, 70, 74))
    d.line([0, track, w, track], fill=(240, 200, 60), width=2)
    # checkered flag top right
    fx, fy = w - 44, 4
    d.rectangle([fx, fy, fx + 34, fy + 18], fill=(255, 255, 255), outline=INK)
    for r in range(3):
        for c in range(5):
            if (r + c) % 2 == 0:
                d.rectangle([fx + c * 7, fy + r * 6, fx + c * 7 + 7, fy + r * 6 + 6], fill=INK)
    d.line([fx, fy, fx, fy + 24], fill=INK, width=2)
    # F1 car: low long body, nose, wing, halo, wheels
    cy = track - 8
    d.polygon([(14, cy), (30, cy - 6), (120, cy - 6), (150, cy - 2), (168, cy), (168, cy + 5), (14, cy + 5)], fill=(178, 34, 28))
    d.rectangle([150, cy - 12, 172, cy - 2], fill=(140, 24, 20))  # rear wing
    d.rectangle([8, cy - 3, 22, cy + 2], fill=(140, 24, 20))  # front wing
    d.polygon([(70, cy - 6), (80, cy - 14), (96, cy - 14), (104, cy - 6)], fill=(30, 30, 34))  # halo/cockpit
    d.ellipse([92, cy - 13, 100, cy - 6], fill=(240, 200, 60))  # helmet
    for wx in (36, 132):
        d.ellipse([wx, cy - 1, wx + 20, cy + 12], fill=INK)
        d.ellipse([wx + 6, cy + 4, wx + 14, cy + 10], fill=(120, 120, 125))
    # speed lines
    for sy in (cy - 20, cy - 25):
        if sy > 2:
            d.line([10, sy, 56, sy], fill=(160, 165, 175), width=2)
    # timing board top left
    d.rectangle([6, 4, 96, 20], fill=NAVY)
    tf = font(SANS_B, 11)
    d.text((10, 6), "POLE 1:23.956", font=tf, fill=(255, 210, 90))
    # grandstand silhouette in the clear strip above the car
    gx0 = 100
    d.polygon([(gx0, 14), (gx0 + 50, 14), (gx0 + 54, 4), (gx0 + 4, 4)], fill=(150, 155, 165))
    for gx in range(gx0 + 8, gx0 + 50, 10):
        d.ellipse([gx, 7, gx + 5, 12], fill=(90, 95, 105))


def paint_swim(d, w, h):
    """Pool lanes, swimmer, stopwatch, world-record times."""
    d.rectangle([0, 0, w, h], fill=(178, 214, 232))
    # pool lanes
    for ly in range(14, h - 8, 16):
        d.line([8, ly, w - 8, ly], fill=(255, 255, 255), width=2)
        for lx in range(12, w - 8, 24):
            d.line([lx, ly, lx + 10, ly], fill=(240, 120, 90), width=2)
    # swimmer: cap + body + arm
    sx, sy = 34, h // 2 - 6
    d.ellipse([sx, sy, sx + 14, sy + 12], fill=(240, 200, 140))  # head
    d.arc([sx - 2, sy - 2, sx + 16, sy + 10], 180, 360, fill=(30, 90, 160), width=4)  # cap
    d.ellipse([sx + 14, sy + 2, sx + 52, sy + 12], fill=(240, 200, 140))  # body
    d.line([sx + 48, sy + 6, sx + 66, sy - 6], fill=(240, 200, 140), width=4)  # arm
    d.line([sx + 52, sy + 8, sx + 68, sy + 14], fill=(240, 200, 140), width=4)  # leg kick
    # second swimmer trailing in the lane below
    sx2, sy2 = 96, h - 20
    d.ellipse([sx2, sy2, sx2 + 12, sy2 + 10], fill=(200, 160, 120))
    d.arc([sx2 - 2, sy2 - 2, sx2 + 14, sy2 + 8], 180, 360, fill=(178, 34, 28), width=4)
    d.ellipse([sx2 + 12, sy2 + 2, sx2 + 42, sy2 + 10], fill=(200, 160, 120))
    d.line([sx2 + 40, sy2 + 5, sx2 + 54, sy2 - 4], fill=(200, 160, 120), width=4)
    # starting blocks on the pool edge
    for bx in (8, 76, 144):
        if bx + 16 < w - 8:
            d.rectangle([bx, 2, bx + 16, 8], fill=(240, 240, 235), outline=(120, 120, 120))
    # WR pennant
    d.line([w - 8, 36, w - 8, 52], fill=INK, width=2)
    d.polygon([(w - 8, 36), (w - 26, 40), (w - 8, 44)], fill=RED)
    # splash
    for px, py in [(70, sy - 12), (78, sy + 16), (60, sy + 18)]:
        d.ellipse([px, py, px + 6, py + 4], fill=(255, 255, 255))
    # stopwatch
    wx, wy = w - 40, 8
    d.ellipse([wx, wy, wx + 28, wy + 28], fill=(255, 255, 255), outline=INK, width=2)
    d.line([wx + 14, wy + 14, wx + 14, wy + 5], fill=INK, width=2)
    d.line([wx + 14, wy + 14, wx + 22, wy + 18], fill=RED, width=2)
    d.rectangle([wx + 10, wy - 4, wx + 18, wy], fill=INK)


# --- story data (from RESEARCH.md, 33 stories) -----------------------------
# Keys: num, head, deck, why, region, status, source, painter.

SCENES = [
    {"num": 1, "head": "Russian overnight attack kills 12, Kaniv dam hit",
     "deck": "Overnight barrage kills 12; 25 cruise missiles shot down; a missile hits Kyiv and the Kaniv dam.",
     "why": "2 dead in Kyiv, 4 in Zaporizhzhia, 2 in Balabyne — 8 of the 12 named.",
     "region": "E. EUROPE", "status": "CONFIRMED", "source": "Reuters", "paint": paint_kyiv},
    {"num": 2, "head": "IRGC claims five tankers hit in Hormuz",
     "deck": "IRGC claims five tankers hit in the Strait of Hormuz — up from three claimed Friday.",
     "why": "A claim, not verified. The US blockade of Iranian oil exports frames the claim.",
     "region": "MIDDLE EAST", "status": "CLAIM", "source": "Reuters / IRNA", "paint": paint_hormuz,
     "ribbon": "CLAIM — IRGC"},
    {"num": 3, "head": "Mine siege ends: 8 hostages dead",
     "deck": "Siege ends: 8 hostages dead (1 Australian, 2 South African, 5 Pakistani); 7 attackers killed.",
     "why": "1,000+ evacuated; 1 soldier also killed; Barrick suspends operations.",
     "region": "S. ASIA", "status": "CONFIRMED", "source": "Reuters / AP", "paint": paint_reko},
    {"num": 4, "head": "Fort Hood shooter executed by firing squad",
     "deck": "Nidal Hasan is executed by firing squad — the first US military execution in 60+ years.",
     "why": "", "region": "N. AMERICA", "status": "CONFIRMED", "source": "Reuters", "paint": paint_forthood},
    {"num": 5, "head": "Bitcoin flash-crashes to $41,541",
     "deck": "Bitcoin plunges to $41,541, lowest since January 2024, after falling ~30% in 45 hours.",
     "why": "", "region": "GLOBAL", "status": "CONFIRMED", "source": "Reuters", "paint": paint_bitcoin},
    {"num": 6, "head": "Ebola outbreak tops 12,500 cases",
     "deck": "Africa CDC: 12,515 cases, 6,166 deaths, a 49.3% fatality rate; the outbreak passes 200 days.",
     "why": "", "region": "AFRICA", "status": "OFFICIAL", "source": "Africa CDC", "paint": paint_ebola},
    {"num": 7, "head": "Gambia votes: 1.1M voters, marble system",
     "deck": "1.1M+ Gambians vote with marbles; Barrow seeks re-election; Touray is the first woman candidate.",
     "why": "", "region": "AFRICA", "status": "CONFIRMED", "source": "Reuters", "paint": paint_gambia},
    {"num": 8, "head": "Tunnel truck fire kills 26 in Fujian",
     "deck": "A fire in the Jikeng Tunnel, Fuding, kills 26 — 22 at the scene, 4 in hospital.",
     "why": "", "region": "E. ASIA", "status": "CONFIRMED", "source": "Xinhua", "paint": paint_fujian},
    {"num": 9, "head": "Tianwen-2 samples asteroid Kamoʻoalewa",
     "deck": "Tianwen-2 takes its first samples from asteroid Kamoʻoalewa, 03:59 UTC.",
     "why": "", "region": "E. ASIA", "status": "OFFICIAL", "source": "CNSA", "paint": paint_tianwen},
    {"num": 10, "head": "Machado convoy stoned in Venezuela",
     "deck": "Machado's convoy is stoned in Venezuela; no injuries reported.",
     "why": "", "region": "S. AMERICA", "status": "CONFIRMED", "source": "Reuters", "paint": paint_machado},
    {"num": 11, "head": "Plateau gunmen kill 50+",
     "deck": "Gunmen kill 50+ in Plateau State, AFP reports.",
     "why": "", "region": "AFRICA", "status": "REPORTED", "source": "AFP", "paint": paint_plateau},
    {"num": 12, "head": "Hadjar takes maiden F1 pole",
     "deck": "Hadjar takes his first F1 pole: 1:23.956, 0.117s ahead of Antonelli.",
     "why": "", "region": "MIDDLE EAST", "status": "CONFIRMED", "source": "F1", "paint": paint_hadjar},
    {"num": 13, "head": "Marchand 3:52.23, Douglass 22.65: WRs fall",
     "deck": "Marchand 3:52.23 WR; Douglass 22.65 WR twice in one day.",
     "why": "", "region": "GLOBAL", "status": "CONFIRMED", "source": "Reuters", "paint": paint_swim},
]

ALSO_ON = [
    (14, "F-16 down near Hormuz, pilot rescued"),
    (15, "Saudi coalition hits Houthis; Farasan pier struck"),
    (16, "Guterres: Hormuz can reopen if US accepts 3.75% cap"),
    (17, "Araghchi: Iran ready for new war or diplomacy; NPT rethink"),
    (18, "Gaza storm floods 12 camps; 103,000 tents hit since Nov"),
    (19, "France to halve Russian tourist visas by 2027"),
    (20, "Belgium PM calls coalition budget talks for Monday"),
    (21, "AfD seeks first-ever state premier in Saxony-Anhalt"),
    (22, "Kremlin: Europeans must clarify position first"),
    (23, 'MI6 chief warns of "catastrophic" AI risks'),
    (24, "Thailand presses Myanmar on joint river tests"),
    (25, "Semeru erupts again, ash 1,000 m"),
    (26, "South Sudan voter registration closes: 2,862,400"),
    (27, "Warrap drought: 736,000 face acute food insecurity"),
    (28, "NZ recount confirms Labour in Wairarapa"),
    (29, "Forrester wins 400 m medley, Oceania record 4:22.36"),
    (30, "Inter fight back from 4-1 down to draw 4-4 at Frosinone"),
    (31, "Man Utd fans block team bus, 95-min delay; United win 3-1"),
    (32, "Sudan drone strike kills 25 at wedding party"),
    (33, "Uganda bus-taxi crash kills 10 in Kassanda"),
]

UTC_EVENTS = [
    ("03:59", "Tianwen-2 sample"),
    ("04:37", "NZ recount"),
    ("08:08", "AfD premier push"),
    ("09:55", "MI6 warning"),
    ("13:05", "Bitcoin $41,399"),
    ("13:56", "Swimming WRs"),
    ("16:35", "Man Utd kick-off"),
    ("17:00", "Frosinone 4-4"),
]

NUMBERS = [
    ("33", "STORIES"),
    ("11", "REGIONS"),
    ("12", "KILLED IN UKRAINE"),
    ("5", "TANKERS CLAIMED"),
    ("26", "DEAD IN FUJIAN"),
    ("$41,541", "BITCOIN LOW"),
]

MAP_DOTS = [
    (1, 50.45, 30.52), (2, 26.57, 56.27), (3, 28.85, 62.10), (4, 31.13, -97.78),
    (6, 9.03, 38.75), (7, 13.45, -16.58), (8, 27.33, 120.20), (10, 10.48, -66.88),
    (11, 9.93, 8.89), (12, 24.47, 54.61), (13, 39.99, 116.39), (18, 31.50, 34.47),
    (19, 48.86, 2.35), (26, 4.85, 31.58), (28, -41.20, 175.50),
]

REGION_INDEX = [
    ("E. Europe", 2), ("Middle East", 6), ("S. Asia", 1), ("N. America", 1),
    ("Global", 4), ("Africa", 7), ("E. Asia", 2), ("SE Asia", 2),
    ("S. America", 1), ("W. Europe", 5), ("Oceania", 2),
]


# --- card renderers -------------------------------------------------------


def draw_tags(draw, x, y, story, size=9):
    """Region chip + status chip; returns x just after the chips."""
    x += tag_chip(draw, x, y, story["region"], REGION_COLORS[story["region"]], size=size)
    x += 4
    x += tag_chip(draw, x, y, story["status"], STATUS_COLORS[story["status"]], size=size)
    return x


def draw_source_fit(draw, x_after_chips, y, source, x_right, size=9):
    """Right-aligned source that never overlaps the chips: shrink, then trim."""
    avail = x_right - x_after_chips - 6
    if avail < 20:
        return
    s = size
    fnt = font(SANS, s)
    while s > 7 and draw.textlength(source, font=fnt) > avail:
        s -= 1
        fnt = font(SANS, s)
    tw = draw.textlength(source, font=fnt)
    if tw > avail:
        while len(source) > 4 and draw.textlength(source + "…", font=fnt) > avail:
            source = source[:-1]
        source = source + "…"
        tw = draw.textlength(source, font=fnt)
    draw.text((x_right - tw, y + 2), source, font=fnt, fill=GREY)


def draw_source(draw, x_right, y, source, size=9):
    fnt = font(SANS, size)
    tw = draw.textlength(source, font=fnt)
    draw.text((x_right - tw, y + 2), source, font=fnt, fill=GREY)


def hero_card(img, x, y, w, h, story):
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + w, y + h], fill=CREAM, outline=INK, width=1)
    img_h = 92
    layer, ld, pos = clipped_panel(img, x + 1, y + 1, w - 2, img_h)
    story["paint"](ld, w - 2, img_h)
    paste_layer(img, layer, pos)
    d.rectangle([x, y + img_h, x + w, y + img_h + 2], fill=INK)
    if story.get("ribbon"):
        tag_chip(d, x + w - 118, y + 6, story["ribbon"], RED, size=10)
    number_badge(d, x + 16, y + img_h + 14, story["num"], r=12)
    tx = x + 34
    fnt, head_lines = headline_lines(d, story["head"], SERIF_B, 18, w - 44)
    ty = y + img_h + 8
    for line in head_lines:
        d.text((tx, ty), line, font=fnt, fill=INK)
        ty += fnt.size + 3
    deck_f = font(SANS, 12)
    ty = draw_wrapped(d, x + 8, ty + 2, story["deck"], deck_f, INK, w - 16, leading=15)
    if story["why"]:
        wy = y + h - 48
        d.rectangle([x + 6, wy, x + w - 6, y + h - 20], fill=PAPER_DARK)
        draw_wrapped(d, x + 10, wy + 3, "WHY IT MATTERS: " + story["why"],
                     font(SANS, 10), (60, 50, 30), w - 20, leading=12)
        ty = y + h - 18
    else:
        ty = y + h - 18
    x_end = draw_tags(d, x + 8, ty, story, size=9)
    draw_source_fit(d, x_end, ty, story["source"], x + w - 8, size=9)


def mini_card(img, x, y, w, h, story, img_h):
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + w, y + h], fill=CREAM, outline=INK, width=1)
    layer, ld, pos = clipped_panel(img, x + 1, y + 1, w - 2, img_h)
    story["paint"](ld, w - 2, img_h)
    paste_layer(img, layer, pos)
    d.rectangle([x, y + img_h, x + w, y + img_h + 2], fill=INK)
    number_badge(d, x + 14, y + img_h + 12, story["num"], r=10)
    tx = x + 30
    fnt, head_lines = headline_lines(d, story["head"], SERIF_B, 14, w - 36)
    ty = y + img_h + 6
    for line in head_lines:
        d.text((tx, ty), line, font=fnt, fill=INK)
        ty += fnt.size + 3
    deck_f = font(SANS, 10)
    ty = draw_wrapped(d, x + 7, ty + 1, story["deck"], deck_f, INK, w - 14, leading=13)
    ty = y + h - 17
    x_end = draw_tags(d, x + 7, ty, story, size=8)
    draw_source_fit(d, x_end, ty, story["source"], x + w - 7, size=8)


# --- page sections ---------------------------------------------------------
from land import LAND  # Natural Earth 110m polygons (lon, lat), already in repo

Y_MASTHEAD = 8
Y_UTC = 78
Y_NUMBERS = 128
Y_HEROES = 176
H_HEROES = 220
Y_MEDIUM = 400
H_MEDIUM = 156
Y_SMALL = 560
H_SMALL = 144
Y_BOTTOM = 708
H_BOTTOM = 246
Y_DATECHECK = 958
Y_FOOTER = 990


def five_columns(x0, total_w, n=5, gap=8):
    """Column x positions; the last column absorbs rounding remainder."""
    col = (total_w - gap * (n - 1)) // n
    xs = [x0 + i * (col + gap) for i in range(n)]
    widths = [col] * n
    widths[-1] = x0 + total_w - xs[-1]
    return xs, widths


def draw_masthead(img):
    d = ImageDraw.Draw(img)
    kicker = font(SANS_B, 13)
    text = "T H E   W O R L D   I N   O N E   D A Y"
    tw = d.textlength(text, font=kicker)
    d.text(((W - tw) / 2, Y_MASTHEAD), text, font=kicker, fill=NAVY)
    # Tracked masthead: glyph-by-glyph with 4px air, ink box 26..68 so the
    # letters stay clear of the rules at y=70 (the old 46pt single call
    # ran the glyph box down across them and let serifs touch).
    draw_tracked(d, "SATURDAY, 5 DECEMBER 2026", SERIF_B, 42, W - 2 * MARGIN,
                 W / 2, Y_MASTHEAD + 18, 68, INK, tracking=4)
    d.line([MARGIN, 70, W - MARGIN, 70], fill=INK, width=2)
    d.line([MARGIN, 73, W - MARGIN, 73], fill=INK, width=1)


def draw_utc_strip(img):
    """Eight time-stamped events as clean columns: time above, label below."""
    d = ImageDraw.Draw(img)
    d.rectangle([MARGIN, Y_UTC, W - MARGIN, Y_UTC + 46], outline=INK, width=1)
    lab = font(SANS_B, 10)
    d.text((MARGIN + 6, Y_UTC + 3), "THE DAY IN UTC", font=lab, fill=NAVY)
    right = font(SANS, 9)
    rt = "ALL TIMES UTC"
    d.text((W - MARGIN - 6 - d.textlength(rt, font=right), Y_UTC + 4), rt, font=right, fill=GREY)
    slot = (W - 2 * MARGIN) / len(UTC_EVENTS)
    for i, (t, label) in enumerate(UTC_EVENTS):
        cx = MARGIN + slot * i + slot / 2
        if i:
            d.line([MARGIN + slot * i, Y_UTC + 17, MARGIN + slot * i, Y_UTC + 42],
                   fill=(200, 192, 172), width=1)
        tf = font(SANS_B, 10)
        tw = d.textlength(t, font=tf)
        d.text((cx - tw / 2, Y_UTC + 16), t, font=tf, fill=RED)
        lf = shrink_to_fit(d, label, SANS, 9, slot - 8)
        lw = d.textlength(label, font=lf)
        d.text((cx - lw / 2, Y_UTC + 29), label, font=lf, fill=INK)


def draw_numbers_strip(img):
    d = ImageDraw.Draw(img)
    d.rectangle([MARGIN, Y_NUMBERS, W - MARGIN, Y_NUMBERS + 44], fill=NAVY)
    cell = (W - 2 * MARGIN) / len(NUMBERS)
    for i, (big, label) in enumerate(NUMBERS):
        cx = MARGIN + cell * i + cell / 2
        bf = shrink_to_fit(d, big, SERIF_B, 26, cell - 12)
        bw = d.textlength(big, font=bf)
        d.text((cx - bw / 2, Y_NUMBERS + 4), big, font=bf, fill=CREAM)
        lf = font(SANS_B, 10)
        lw = d.textlength(label, font=lf)
        d.text((cx - lw / 2, Y_NUMBERS + 29), label, font=lf, fill=(255, 210, 90))
        if i:
            d.line([MARGIN + cell * i, Y_NUMBERS + 6, MARGIN + cell * i, Y_NUMBERS + 38],
                   fill=NAVY_LIGHT, width=1)


def draw_map_panel(img):
    d = ImageDraw.Draw(img)
    x0, y0 = MARGIN, Y_BOTTOM
    w, h = 330, H_BOTTOM
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=CREAM, outline=INK, width=1)
    title = font(SANS_B, 12)
    d.text((x0 + 8, y0 + 5), "WHERE IT HAPPENED", font=title, fill=NAVY)
    mx, my, mw, mh = x0 + 6, y0 + 24, w - 12, 140
    d.rectangle([mx, my, mx + mw, my + mh], fill=(206, 222, 230), outline=INK, width=1)
    lat_top, lat_bot = 84.0, -58.0

    def proj(lon, lat):
        px = mx + (lon + 180.0) / 360.0 * mw
        py = my + (lat_top - lat) / (lat_top - lat_bot) * mh
        return px, py

    # graticule
    for lon in range(-150, 181, 30):
        px, _ = proj(lon, 0)
        d.line([px, my, px, my + mh], fill=(172, 186, 196), width=1)
    for lat in (-30, 0, 30, 60):
        _, py = proj(0, lat)
        d.line([mx, py, mx + mw, py], fill=(172, 186, 196), width=1)
    # land (Antarctica skipped: no island strip below the continents --
    # its polygons project past lat -58, spilling tan land over the
    # region index under the map box)
    for poly in LAND:
        if all(lat < -60 for _, lat in poly):
            continue
        pts = [proj(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=(198, 184, 142), outline=(150, 134, 96))
    # ocean labels
    of = font(SANS_B, 7)
    for label, lon, lat in [("ATLANTIC", -28, -25), ("PACIFIC", -150, -5), ("INDIAN", 80, -28)]:
        px, py = proj(lon, lat)
        tw = d.textlength(label, font=of)
        d.text((px - tw / 2, py - 4), label, font=of, fill=(110, 140, 165))
    # compass rose, bottom left of the map (open ocean)
    cx, cy = mx + 14, my + mh - 14
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=(90, 100, 110), width=1)
    d.polygon([(cx, cy - 8), (cx + 3, cy), (cx, cy + 8), (cx - 3, cy)], fill=(90, 100, 110))
    d.text((cx - 3, cy - 16), "N", font=font(SANS_B, 8), fill=(90, 100, 110))
    # dots
    for num, lat, lon in MAP_DOTS:
        px, py = proj(lon, lat)
        number_badge(d, px, py, num, r=8, bg=RED)
    # region index below the map
    iy = my + mh + 6
    idx_title = font(SANS_B, 10)
    d.text((x0 + 8, iy), "REGION INDEX", font=idx_title, fill=NAVY)
    iy += 14
    col_w = (w - 16) // 2
    for i, (name, count) in enumerate(REGION_INDEX):
        cx = x0 + 8 + (i // 6) * col_w
        cy = iy + (i % 6) * 10
        fnt = font(SANS, 9)
        d.text((cx, cy), f"{name} {count}", font=fnt, fill=INK)


def draw_also_on(img):
    d = ImageDraw.Draw(img)
    x0 = MARGIN + 330 + 8
    y0 = Y_BOTTOM
    w = W - MARGIN - x0
    h = H_BOTTOM
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=CREAM, outline=INK, width=1)
    title = font(SANS_B, 12)
    d.text((x0 + 8, y0 + 5), "ALSO ON 5 DECEMBER", font=title, fill=NAVY)
    col_w = (w - 16) // 2
    row_h = 22
    top = y0 + 24
    for i, (num, text) in enumerate(ALSO_ON):
        col = i // 10
        row = i % 10
        cx = x0 + 8 + col * col_w
        cy = top + row * row_h
        nf = font(SANS_B, 10)
        d.text((cx, cy), f"{num}.", font=nf, fill=RED)
        tf = shrink_to_fit(d, text, SANS, 10, col_w - 26)
        lines = wrap_text(d, text, tf, col_w - 26)
        ly = cy
        for line in lines[:2]:
            d.text((cx + 24, ly), line, font=tf, fill=INK)
            ly += 11


def draw_datecheck(img):
    d = ImageDraw.Draw(img)
    text = ("DATE CHECK — Left out: Bolton sentenced (4 Dec) · Yoon sentence cut (4 Dec) · "
            "Nvidia SEC filing (4 Dec) · TSMC Arizona fab (4 Dec) · EU €1.79B Ukraine (4 Dec) · "
            "Gaza meningitis (4 Dec) · Spain election (29 Nov) · NZ Hamilton East recount (6 Dec) · "
            "Cognition $3B raise (3 Dec) · Platini sues FIFA (4 Dec).")
    d.rectangle([MARGIN, Y_DATECHECK, W - MARGIN, Y_DATECHECK + 28], fill=PAPER_DARK)
    draw_wrapped(d, MARGIN + 8, Y_DATECHECK + 3, text, font(SANS, 10), (60, 50, 30),
                 W - 2 * MARGIN - 16, leading=12)


def draw_footer(img):
    d = ImageDraw.Draw(img)
    d.line([MARGIN, Y_FOOTER - 2, W - MARGIN, Y_FOOTER - 2], fill=INK, width=1)
    text = ("Every story happened or was first reported on Saturday 5 December 2026. Sources: Reuters, "
            "AFP, AP, Xinhua, CNSA, Africa CDC, The Guardian, France 24, Formula 1, FIA, ISW, Finnhub, "
            "NEC South Sudan, Electoral Commission NZ, Straits Times.")
    draw_wrapped(d, MARGIN + 8, Y_FOOTER + 2, text, font(SANS, 10), GREY,
                 W - 2 * MARGIN - 16, leading=12)


def build():
    img = Image.new("RGB", (W, H), PAPER)
    draw_masthead(img)
    draw_utc_strip(img)
    draw_numbers_strip(img)
    # heroes: 3 columns
    hx = [MARGIN, MARGIN + 334, MARGIN + 668]
    for i, story in enumerate(SCENES[:3]):
        hero_card(img, hx[i], Y_HEROES, 328, H_HEROES, story)
    # medium: 5 columns
    xs, widths = five_columns(MARGIN, W - 2 * MARGIN)
    for i, story in enumerate(SCENES[3:8]):
        mini_card(img, xs[i], Y_MEDIUM, widths[i], H_MEDIUM, story, 56)
    # small: 5 columns
    for i, story in enumerate(SCENES[8:13]):
        mini_card(img, xs[i], Y_SMALL, widths[i], H_SMALL, story, 48)
    draw_map_panel(img)
    draw_also_on(img)
    draw_datecheck(img)
    draw_footer(img)
    img.save(OUT, format="PNG")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
