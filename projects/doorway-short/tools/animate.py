"""Own animated explainer scenes for the doorway-effect short (character-based) (pycairo, 1080x1920, 30 fps).

  python3 projects/doorway-short/tools/animate.py                 # all scenes
  python3 projects/doorway-short/tools/animate.py 4 10            # only these scene ids
  python3 projects/doorway-short/tools/animate.py --still 10 0.5  # one PNG at 50 % of scene 10

Same rules as projects/traffic-short: frame-exact scene lengths from shotlist.json, beats timed to the
spoken words (work/voice/subtitle_words.srt), light look, key content above y=1250 (subtitles below).
One apartment world (living room | doorway | kitchen) with a camera; the hero is a generic cartoon character.
The result bars of the experiment are schematic (no numbers), the study names are shown as sources.
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import cairo

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = 1080, 1920, 30
SHOTS = json.loads((ROOT / "shotlist.json").read_text(encoding="utf-8"))

def hexc(h, a=1.0):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)

INK = hexc("#1F2937"); MUTED = hexc("#6B7280"); LINE = hexc("#CBD5E1"); CARD = hexc("#FFFFFF")
BLUE = hexc("#2F6FED"); GREEN = hexc("#22B573"); ORANGE = hexc("#F59E0B"); RED = hexc("#E5484D")
PURPLE = hexc("#7C3AED"); PINK = hexc("#EC4899"); YELLOW = hexc("#FFD23F"); TEAL = hexc("#14B8A6")
BG_BLUE = hexc("#EAF1FF"); BG_WARM = hexc("#FFF4E6"); BG_MINT = hexc("#E9F8F1"); BG_GREY = hexc("#F1F5F9"); BG_LILAC = hexc("#F3EEFF")

# ---------- helpers ----------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease(x):
    x = clamp(x); return x * x * (3 - 2 * x)

def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3

def prog(t, t0, t1):
    return ease((t - t0) / max(1e-6, t1 - t0))

def pop(t, t0, d=0.35):
    """0 -> overshoot -> 1, for things appearing."""
    x = clamp((t - t0) / d)
    return 0 if x <= 0 else 1 + 0.18 * math.sin(x * math.pi) * (1 - x) * 3 if x < 1 else 1.0

def mix(c1, c2, k):
    return tuple(a + (b - a) * k for a, b in zip(c1, c2))

def bg(ctx, c):
    ctx.set_source_rgba(*c); ctx.paint()

def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()

def fill(ctx, c, a=1.0):
    ctx.set_source_rgba(*c[:3], c[3] * a); ctx.fill()

def text(ctx, s, x, y, size, color=INK, align="center", bold=True, alpha=1.0):
    ctx.new_path()
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    ext = ctx.text_extents(s)
    dx = {"center": -ext.x_advance / 2, "left": 0, "right": -ext.x_advance}[align]
    ctx.move_to(x + dx, y + size * 0.36); ctx.set_source_rgba(*color[:3], color[3] * alpha); ctx.show_text(s)
    ctx.new_path()
    return ext.x_advance

def text_w(ctx, s, size, bold=True):
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size); return ctx.text_extents(s).x_advance

def chip(ctx, s, x, y, size, bgc=CARD, fg=INK, alpha=1.0, scale=1.0):
    if alpha <= 0.01 or scale <= 0.01:
        return
    ctx.save(); ctx.translate(x, y); ctx.scale(scale, scale)
    w = text_w(ctx, s, size) + size * 1.1; h = size * 1.7
    rrect(ctx, -w / 2 + 4, -h / 2 + 8, w, h, h / 2); fill(ctx, (0, 0, 0, 0.12), alpha)
    rrect(ctx, -w / 2, -h / 2, w, h, h / 2); fill(ctx, bgc, alpha)
    text(ctx, s, 0, 0, size, fg, alpha=alpha)
    ctx.restore()

def card(ctx, x, y, w, h, r=36, alpha=1.0, color=CARD):
    rrect(ctx, x + 6, y + 12, w, h, r); fill(ctx, (0, 0, 0, 0.10), alpha)
    rrect(ctx, x, y, w, h, r); fill(ctx, color, alpha)

def dot(ctx, x, y, r, c, a=1.0):
    ctx.new_path(); ctx.arc(x, y, max(0.1, r), 0, 2 * math.pi); fill(ctx, c, a)

def ring(ctx, x, y, r, c, width=5, a=1.0):
    ctx.new_path(); ctx.arc(x, y, max(0.1, r), 0, 2 * math.pi); ctx.set_line_width(width); ctx.set_source_rgba(*c[:3], c[3] * a); ctx.stroke()

def waves(ctx, x, y, t, c=BLUE, r0=20, r1=140, period=1.0, n=3, width=6):
    for k in range(n):
        ph = ((t / period) + k / n) % 1.0
        ring(ctx, x, y, r0 + (r1 - r0) * ph, c, width, 0.85 * (1 - ph))

def line(ctx, x0, y0, x1, y1, c=INK, width=6, dash=None, a=1.0):
    ctx.new_path(); ctx.move_to(x0, y0); ctx.line_to(x1, y1)
    if dash: ctx.set_dash(dash)
    ctx.set_line_width(width); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgba(*c[:3], c[3] * a); ctx.stroke()
    ctx.set_dash([])

def arrow(ctx, x0, y0, x1, y1, c=INK, width=8, head=26, k=1.0, a=1.0):
    if k <= 0.02:
        return
    x1, y1 = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
    ang = math.atan2(y1 - y0, x1 - x0)
    line(ctx, x0, y0, x1 - math.cos(ang) * head * 0.6, y1 - math.sin(ang) * head * 0.6, c, width, a=a)
    ctx.new_path(); ctx.move_to(x1, y1)
    ctx.line_to(x1 - head * math.cos(ang - 0.45), y1 - head * math.sin(ang - 0.45))
    ctx.line_to(x1 - head * math.cos(ang + 0.45), y1 - head * math.sin(ang + 0.45))
    ctx.close_path(); fill(ctx, c, a)

def check(ctx, x, y, s, c=GREEN, a=1.0):
    dot(ctx, x, y, s, c, a)
    ctx.new_path(); ctx.move_to(x - s * 0.45, y); ctx.line_to(x - s * 0.1, y + s * 0.35); ctx.line_to(x + s * 0.5, y - s * 0.35)
    ctx.set_line_width(s * 0.22); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgba(1, 1, 1, a); ctx.stroke()

def cross(ctx, x, y, s, c=RED, a=1.0, disc=True):
    if disc:
        dot(ctx, x, y, s, c, a)
    col = (1, 1, 1, a) if disc else (c[0], c[1], c[2], a)
    k = s * 0.42
    ctx.new_path(); ctx.move_to(x - k, y - k); ctx.line_to(x + k, y + k); ctx.move_to(x + k, y - k); ctx.line_to(x - k, y + k)
    ctx.set_line_width(s * 0.22 if disc else s * 0.18); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgba(*col); ctx.stroke()

# ---------- word timing ----------
def _srt():
    out = []
    for blk in (ROOT / "work/voice/subtitle_words.srt").read_text(encoding="utf-8").strip().split("\n\n"):
        l = blk.split("\n"); a, b = l[1].split(" --> ")
        f = lambda x: sum(int(p) * m for p, m in zip(re.findall(r"\d+", x)[:3], (3600, 60, 1))) + int(re.findall(r"\d+", x)[3]) / 1000
        out.append((re.sub(r"[^a-zäöüß0-9]", "", l[2].lower()), f(a)))
    return out

WORDS = _srt()

def wt(shot, word, frac):
    """Start of `word` within the scene, or frac * duration if not found."""
    key = re.sub(r"[^a-zäöüß0-9]", "", word.lower())
    for w, s in WORDS:
        if w.startswith(key) and shot["start"] - 0.05 <= s < shot["end"]:
            return s - shot["start"]
    return frac * (shot["end"] - shot["start"])

def wabs(word, after=0.0):
    """Absolute start of the first `word` after `after` seconds."""
    key = re.sub(r"[^a-zäöüß0-9]", "", word.lower())
    return next(s for w, s in WORDS if w.startswith(key) and s >= after)

# ---------- characters ----------
SKIN = [hexc("#F1C27D"), hexc("#E0AC69"), hexc("#C68642"), hexc("#FFDBAC"), hexc("#8D5524")]
HAIR = [hexc("#2D1B12"), hexc("#6B3E26"), hexc("#111827"), hexc("#B7791F"), hexc("#4B5563")]
HERO_SHIRT = hexc("#2F6FED"); HERO_SKIN = SKIN[1]; HERO_HAIR = HAIR[2]
FLOOR_Y = 1100
WATER = hexc("#38BDF8")

def figure(ctx, x, y, s=1.0, shirt=HERO_SHIRT, skin=HERO_SKIN, hair=HERO_HAIR, tilt=0.0, arm_l=0.3, arm_r=-0.3,
           leg_l=0.0, leg_r=0.0, look=(0.0, 0.0), mouth=0.3, brows=0.0, eyes_closed=False, alpha=1.0, legs=True, carry=None):
    """Flat front-facing character standing on (x, y) = feet. mouth -1 frown .. +1 smile; brows > 0 puzzled.
    carry: 'box' or 'glass' held in front of the body."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rotate(tilt)
    if legs:
        for side, ang in ((-1, leg_l), (1, leg_r)):
            ctx.save(); ctx.translate(side * 22, -150); ctx.rotate(ang)
            rrect(ctx, -15, 0, 30, 150, 15); fill(ctx, hexc("#334155"), alpha)
            rrect(ctx, -20, 132, 44, 22, 11); fill(ctx, INK, alpha)
            ctx.restore()
    if carry:
        arm_l, arm_r = -0.55, 0.55
    for side, ang in ((-1, arm_l), (1, arm_r)):
        ctx.save(); ctx.translate(side * 52, -300); ctx.rotate(ang * side)
        rrect(ctx, -13, 0, 26, 130, 13); fill(ctx, skin, alpha)
        ctx.restore()
    rrect(ctx, -60, -320, 120, 185, 40); fill(ctx, shirt, alpha)
    if carry == "box":
        rrect(ctx, -95, -260, 190, 120, 10); fill(ctx, hexc("#C8A27A"), alpha)
        rrect(ctx, -100, -268, 200, 26, 8); fill(ctx, hexc("#A47E58"), alpha)
    elif carry == "glass":
        icon_glass(ctx, 0, -215, 0.75, 0.0, alpha)
    dot(ctx, 0, -380, 56, skin, alpha)
    ctx.new_path(); ctx.arc(0, -392, 58, math.pi * 1.02, math.pi * 1.98); ctx.close_path(); fill(ctx, hair, alpha)
    ex, ey = look
    for side in (-1, 1):
        if eyes_closed:
            ctx.new_path(); ctx.arc(side * 20, -380, 9, 0.15 * math.pi, 0.85 * math.pi)
            ctx.set_line_width(4); ctx.set_source_rgba(*INK[:3], alpha); ctx.stroke()
        else:
            dot(ctx, side * 20, -378, 10, CARD, alpha)
            dot(ctx, side * 20 + ex * 5, -378 + ey * 5, 5.5, INK, alpha)
        if brows:
            line(ctx, side * 20 - 11, -400 - (side * 6 * brows), side * 20 + 11, -400 + (side * 6 * brows) - 4 * brows, INK, 4, a=alpha)
    ctx.new_path()
    if mouth >= 0:
        ctx.arc(0, -352 - 6 * mouth, 16, 0.15 * math.pi, 0.85 * math.pi)
    else:
        ctx.arc(0, -338, 14, 1.2 * math.pi, 1.8 * math.pi)
    ctx.set_line_width(5); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgba(*INK[:3], alpha); ctx.stroke()
    ctx.restore()

def walker(ctx, x, t, moving=True, **kw):
    sw = math.sin(t * 11) * 0.38 if moving else 0.0
    kw.setdefault("arm_l", 0.3 - sw * 0.6); kw.setdefault("arm_r", -0.3 - sw * 0.6)
    y = kw.pop("y", FLOOR_Y + 10) - (abs(math.sin(t * 11)) * 8 if moving else 0)
    figure(ctx, x, y, kw.pop("s", 1.0), leg_l=sw, leg_r=-sw, **kw)

def head_top(x, s=1.0, y=FLOOR_Y + 10):
    return y - 440 * s

def icon_glass(ctx, x, y, s=1.0, level=0.8, a=1.0, glow=0.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    if glow > 0:
        dot(ctx, 0, 0, 110, YELLOW, 0.45 * glow * a)
    def shape():
        ctx.new_path(); ctx.move_to(-46, -62); ctx.line_to(46, -62); ctx.line_to(36, 62); ctx.line_to(-36, 62); ctx.close_path()
    shape(); fill(ctx, (0.85, 0.95, 1.0, 1), 0.65 * a)
    if level > 0:
        top = 62 - 124 * level
        ctx.save(); shape(); ctx.clip()
        rrect(ctx, -60, top, 120, 140, 0); fill(ctx, WATER, a)
        ctx.restore()
    shape(); ctx.set_line_width(7); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_source_rgba(*INK[:3], a); ctx.stroke()
    line(ctx, -26, -44, -20, 30, CARD, 6, a=0.8 * a)
    ctx.restore()

def thought(ctx, x, y, k, tail_to, content=None, w=230, h=190, color=CARD):
    """Thought bubble with round puffs; content(ctx, x, y) drawn inside."""
    if k <= 0.01:
        return
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k)
    for dx, dy, r in ((-w * 0.3, 0, h * 0.42), (w * 0.3, 0, h * 0.42), (0, -h * 0.18, h * 0.5), (0, h * 0.16, h * 0.42)):
        dot(ctx, dx + 4, dy + 8, r, (0, 0, 0, 1), 0.08)
    for dx, dy, r in ((-w * 0.3, 0, h * 0.42), (w * 0.3, 0, h * 0.42), (0, -h * 0.18, h * 0.5), (0, h * 0.16, h * 0.42)):
        dot(ctx, dx, dy, r, color)
    ctx.restore()
    tx, ty = tail_to
    for j, r in enumerate((16, 10)):
        f = 0.45 + 0.28 * j
        dot(ctx, x + (tx - x) * f, y + (ty - y) * f, r * k, color)
    if content and k > 0.4:
        ctx.save(); ctx.translate(x, y); ctx.scale(k, k); content(ctx, 0, 0); ctx.restore()

def burst(ctx, x, y, t, n=10, r1=200, c=CARD):
    """Bubble popping into fragments; t from 0 to 1."""
    if not 0 < t < 1:
        return
    for i in range(n):
        ang = 2 * math.pi * i / n + 0.3
        d = 40 + r1 * ease_out(t)
        dot(ctx, x + d * math.cos(ang), y + d * math.sin(ang), 20 * (1 - t), c, 1 - t)
        dot(ctx, x + d * math.cos(ang), y + d * math.sin(ang), 20 * (1 - t), LINE, 0.4 * (1 - t))

def question(ctx, x, y, k, size=150, c=PURPLE):
    if k <= 0.01:
        return
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k); ctx.rotate(0.12 * math.sin(k * 6))
    text(ctx, "?", 0, 0, size, c)
    ctx.restore()

# ---------- apartment (world coordinates, side view) ----------
DOOR_X = 1350          # centre of the doorway between living room and kitchen
SOFA_X = 470
TABLE_X = 800
LIVING_WALL = hexc("#FFE9D2"); KITCHEN_WALL = hexc("#DDF5EA")

CAM_BASE, CAM_CY = 1.32, 880      # apartment scenes: close enough that the hero fills the frame

def cam(ctx, cx, z=1.0, cy=CAM_CY):
    ctx.translate(540, CAM_CY); ctx.scale(z * CAM_BASE, z * CAM_BASE); ctx.translate(-cx, -cy)

def apartment(ctx, t=0.0, door_glow=0.0, boundary=0.0, kitchen_light=1.0, glass_glow=0.0, glass=True, stone=False, delete_btn=0.0):
    # walls
    rrect(ctx, -900, -400, DOOR_X - 40 + 900, FLOOR_Y + 400, 0); fill(ctx, LIVING_WALL)
    rrect(ctx, DOOR_X + 40, -400, 2200, FLOOR_Y + 400, 0); fill(ctx, mix(hexc("#C9D6D0"), KITCHEN_WALL, kitchen_light))
    # living room: picture, lamp, plant, sofa, side table with the empty glass
    rrect(ctx, 300, 360, 300, 200, 14); fill(ctx, hexc("#A16207"))
    rrect(ctx, 316, 376, 268, 168, 8); fill(ctx, hexc("#BAE6FD"))
    ctx.new_path(); ctx.move_to(316, 544); ctx.line_to(420, 440); ctx.line_to(500, 510); ctx.line_to(540, 470); ctx.line_to(584, 544); ctx.close_path(); fill(ctx, hexc("#4ADE80"))
    dot(ctx, 530, 420, 22, YELLOW)
    line(ctx, 90, 560, 90, FLOOR_Y, INK, 8); rrect(ctx, 50, FLOOR_Y - 14, 80, 14, 7); fill(ctx, INK)
    ctx.new_path(); ctx.move_to(40, 560); ctx.line_to(140, 560); ctx.line_to(120, 470); ctx.line_to(60, 470); ctx.close_path(); fill(ctx, ORANGE)
    rrect(ctx, 1080, FLOOR_Y - 90, 90, 90, 16); fill(ctx, hexc("#B45309"))
    for k, (dx, dy) in enumerate(((-40, -170), (0, -210), (40, -165), (-20, -130), (25, -125))):
        ctx.save(); ctx.translate(1125 + dx, FLOOR_Y - 90 + dy * 0.6); ctx.rotate(dx / 80)
        ctx.new_path(); ctx.save(); ctx.scale(0.45, 1); ctx.arc(0, 0, 60, 0, 2 * math.pi); ctx.restore(); fill(ctx, GREEN if k % 2 else hexc("#16A34A"))
        ctx.restore()
    sofa_back(ctx)
    # side table
    rrect(ctx, TABLE_X - 70, 900, 140, 18, 8); fill(ctx, hexc("#92400E"))
    rrect(ctx, TABLE_X - 8, 918, 16, FLOOR_Y - 918, 6); fill(ctx, hexc("#78350F"))
    if glass:
        icon_glass(ctx, TABLE_X, 840, 0.55, 0.0, glow=glass_glow)
    # kitchen: window, cabinets, counter with sink, fridge
    kx = DOOR_X + 40
    rrect(ctx, kx + 250, 330, 280, 230, 16); fill(ctx, CARD)
    rrect(ctx, kx + 264, 344, 252, 202, 10); fill(ctx, hexc("#7DD3FC"))
    line(ctx, kx + 390, 344, kx + 390, 546, CARD, 10); line(ctx, kx + 264, 445, kx + 516, 445, CARD, 10)
    for i in range(3):
        rrect(ctx, kx + 620 + i * 130, 300, 120, 200, 10); fill(ctx, hexc("#FDBA74"))
        dot(ctx, kx + 680 + i * 130, 470, 7, INK)
    for i in range(10):     # backsplash tiles
        for j in range(2):
            rrect(ctx, kx + 160 + i * 88, 760 + j * 60, 82, 54, 6); fill(ctx, CARD, 0.55)
    rrect(ctx, kx + 150, 880, 880, 40, 10); fill(ctx, hexc("#64748B"))
    rrect(ctx, kx + 170, 920, 840, FLOOR_Y - 920, 0); fill(ctx, hexc("#F59E0B"))
    for i in range(4):
        rrect(ctx, kx + 185 + i * 208, 945, 190, 130, 10); fill(ctx, hexc("#FBBF24"))
        rrect(ctx, kx + 260 + i * 208, 960, 40, 10, 5); fill(ctx, INK)
    # tap
    line(ctx, kx + 420, 880, kx + 420, 800, hexc("#94A3B8"), 14); line(ctx, kx + 420, 800, kx + 470, 800, hexc("#94A3B8"), 14)
    rrect(ctx, kx + 1080, 420, 230, FLOOR_Y - 420, 26); fill(ctx, hexc("#E2E8F0"))
    line(ctx, kx + 1080, 640, kx + 1310, 640, hexc("#94A3B8"), 6)
    line(ctx, kx + 1110, 500, kx + 1110, 590, INK, 10); line(ctx, kx + 1110, 690, kx + 1110, 800, INK, 10)
    # floors
    rrect(ctx, -900, FLOOR_Y, DOOR_X + 900, 900, 0); fill(ctx, hexc("#E7C59A"))
    for i in range(-10, 16):
        line(ctx, i * 140, FLOOR_Y, i * 140 - 60, FLOOR_Y + 800, hexc("#D6AE7E"), 4)
    rrect(ctx, DOOR_X, FLOOR_Y, 2400, 900, 0); fill(ctx, hexc("#E2E8F0"))
    for i in range(14):
        for j in range(6):
            if (i + j) % 2:
                ctx.new_path(); ctx.rectangle(DOOR_X + i * 120, FLOOR_Y + j * 110, 120, 110); fill(ctx, hexc("#CBD5E1"))
    # partition wall with the doorway
    rrect(ctx, DOOR_X - 40, -400, 80, 920, 0); fill(ctx, hexc("#E5D3C0"))
    if door_glow > 0:
        rrect(ctx, DOOR_X - 105, 465, 210, FLOOR_Y - 465, 18); fill(ctx, YELLOW, 0.35 * door_glow)
    rrect(ctx, DOOR_X - 85, 490, 170, 34, 6); fill(ctx, hexc("#92400E"))
    rrect(ctx, DOOR_X - 85, 490, 26, FLOOR_Y - 490, 6); fill(ctx, hexc("#92400E"))
    rrect(ctx, DOOR_X + 59, 490, 26, FLOOR_Y - 490, 6); fill(ctx, hexc("#92400E"))
    # open door leaf on the kitchen side
    ctx.new_path(); ctx.move_to(DOOR_X + 85, 524); ctx.line_to(DOOR_X + 190, 470); ctx.line_to(DOOR_X + 190, FLOOR_Y + 40); ctx.line_to(DOOR_X + 85, FLOOR_Y); ctx.close_path()
    fill(ctx, hexc("#B45309"))
    dot(ctx, DOOR_X + 170, 800, 9, YELLOW)
    if door_glow > 0:
        for w_, a_ in ((16, 0.9), (34, 0.3)):
            rrect(ctx, DOOR_X - 85, 490, 170, FLOOR_Y - 490, 8); ctx.set_line_width(w_); ctx.set_source_rgba(*YELLOW[:3], a_ * door_glow); ctx.stroke()
    if boundary > 0:
        boundary_line(ctx, DOOR_X, 260, FLOOR_Y + 120, boundary, t)
    if stone:
        ctx.new_path(); ctx.save(); ctx.translate(DOOR_X, FLOOR_Y - 6); ctx.scale(1.6, 0.8); ctx.arc(0, 0, 26, math.pi, 2 * math.pi); ctx.restore(); fill(ctx, hexc("#94A3B8"))
    if delete_btn > 0:
        pass

def sofa_back(ctx):
    rrect(ctx, SOFA_X - 230, 730, 460, 230, 50); fill(ctx, hexc("#7C3AED"))
    for i in range(2):
        rrect(ctx, SOFA_X - 205 + i * 210, 760, 200, 160, 36); fill(ctx, hexc("#8B5CF6"))

def sofa_front(ctx):
    rrect(ctx, SOFA_X - 250, 920, 500, 110, 36); fill(ctx, hexc("#6D28D9"))
    rrect(ctx, SOFA_X - 275, 820, 70, 220, 30); fill(ctx, hexc("#5B21B6"))
    rrect(ctx, SOFA_X + 205, 820, 70, 220, 30); fill(ctx, hexc("#5B21B6"))
    rrect(ctx, SOFA_X - 230, 1030, 26, 70, 8); fill(ctx, INK); rrect(ctx, SOFA_X + 204, 1030, 26, 70, 8); fill(ctx, INK)

def boundary_line(ctx, x, y0, y1, k, t):
    """Glowing yellow event boundary."""
    yk = y0 + (y1 - y0) * k
    for w_, a_ in ((40, 0.18), (22, 0.35), (9, 1.0)):
        line(ctx, x, y0, x, yk, YELLOW, w_, a=a_)
    for i in range(6):
        ph = (t * 0.8 + i / 6) % 1
        if y0 + (y1 - y0) * ph < yk:
            dot(ctx, x + 22 * math.sin(i * 2.1 + t * 3), y0 + (y1 - y0) * ph, 6, YELLOW, 0.9 * (1 - ph))

# ---------- the hook story (scenes 1-3, absolute time) ----------
T_STAND0, T_STAND1 = 0.12, 0.42
T_CROSS = wabs("vergessen") + 0.02     # the hero passes the doorway as "vergessen" is spoken
X_STOP = 1720

def hero_x(ta):
    if ta < T_STAND1:
        return SOFA_X
    if ta < T_CROSS:
        return SOFA_X + (DOOR_X - SOFA_X) * ((ta - T_STAND1) / (T_CROSS - T_STAND1))
    v = (DOOR_X - SOFA_X) / (T_CROSS - T_STAND1)
    d = X_STOP - DOOR_X; t_need = 2 * d / v           # decelerate to a stop
    u = clamp((ta - T_CROSS) / t_need)
    return DOOR_X + d * (1 - (1 - u) ** 2)

def draw_hook(ctx, ta, extra_cam=None, door_glow=0.0, chip_fn=None):
    hx = hero_x(ta)
    cx = clamp(hx + 60, 560, 2000)
    z = 1.0
    if extra_cam:
        cx, z = extra_cam(cx)
    bg(ctx, LIVING_WALL)
    ctx.save(); cam(ctx, cx, z)
    apartment(ctx, ta, door_glow=door_glow)
    stand = prog(ta, T_STAND0, T_STAND1)
    if stand < 1:
        y = 1040 + (FLOOR_Y + 10 - 1040) * stand
        figure(ctx, hx, y, 1.0, legs=stand > 0.5, look=(1, 0) if stand > 0 else (0.6, -0.4), mouth=0.4, arm_l=0.2, arm_r=-0.2)
        if stand < 0.5:
            for side in (-1, 1):
                rrect(ctx, hx + side * 22 - 15, 960, 30, 140, 15); fill(ctx, hexc("#334155"))
            sofa_front(ctx)
    else:
        moving = ta < T_CROSS + 0.55
        dazed = prog(ta, T_CROSS + 0.05, T_CROSS + 0.5)
        lk = (1, 0) if ta < T_CROSS + 0.5 else (math.sin((ta - T_CROSS) * 4), -0.2)
        walker(ctx, hx, ta, moving=moving, look=lk, mouth=0.4 - 0.9 * dazed, brows=dazed)
    # thought bubble with the intention: a glass of water; it pops in the doorway
    ht = head_top(hx)
    k = pop(ta, 0.0, 0.25) if ta < T_CROSS else 0.0
    bx, by = hx + 170, ht - 120
    thought(ctx, bx, by, k, (hx + 40, ht + 20), lambda c, x, y: icon_glass(c, x, y, 0.95, 0.8))
    burst(ctx, DOOR_X + 170, by, (ta - T_CROSS) / 0.45)
    question(ctx, hx + 120, ht - 60, pop(ta, T_CROSS + 0.35, 0.4))
    ctx.restore()
    if chip_fn:
        chip_fn(ctx)

def s_walk_to_kitchen(ctx, t, T, shot):
    draw_hook(ctx, shot["start"] + t)

def s_forgot(ctx, t, T, shot):
    ta = shot["start"] + t
    tw = wt(shot, "wolltest", 0.8)
    draw_hook(ctx, ta, chip_fn=lambda c: chip(c, "Was wollte ich hier?", 540, 260, 50, CARD, INK, scale=pop(t, tw - 0.5, 0.35)))

def s_door_blame(ctx, t, T, shot):
    ta = shot["start"] + t
    ttur = wt(shot, "tür", 0.8)
    z = prog(t, 0.0, ttur)
    def camf(cx):
        return cx + (DOOR_X + 120 - cx) * z, 1.0 + 0.25 * z
    glow = prog(t, ttur - 0.3, ttur + 0.1) * (0.75 + 0.25 * math.sin(t * 8))
    draw_hook(ctx, ta, extra_cam=camf, door_glow=glow,
              chip_fn=lambda c: chip(c, "Schuld: die Tür?", 540, 230, 56, RED, CARD, scale=pop(t, ttur - 0.1, 0.35)))

def s_term(ctx, t, T, shot):
    bg(ctx, LIVING_WALL)
    ctx.save(); cam(ctx, DOOR_X, 1.0 + 0.05 * prog(t, 0, T))
    apartment(ctx, t, door_glow=0.8 + 0.2 * math.sin(t * 6))
    figure(ctx, DOOR_X, FLOOR_Y + 10, 1.0, look=(0, -0.3), mouth=-0.3, brows=1.0)
    question(ctx, DOOR_X + 140, 600, 1.0, 120)
    ctx.restore()
    td = wt(shot, "doorway", 0.5)
    chip(ctx, "Doorway-Effekt", 540, 250, 76, INK, YELLOW, scale=pop(t, td - 0.15, 0.4))
    chip(ctx, "doorway = Türdurchgang", 540, 390, 38, CARD, INK, alpha=prog(t, td + 0.5, td + 0.8))

# ---------- brain and memory segments ----------
def brain(ctx, x, y, s=1.0, a=1.0, c=hexc("#F9A8D4")):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    for dx, dy, r in ((-70, -20, 80), (0, -55, 85), (70, -20, 80), (-40, 40, 70), (45, 40, 70)):
        dot(ctx, dx, dy, r, c, a)
    for pts in (((-110, -20), (-60, -60), (-20, -10)), ((10, -90), (30, -30), (90, -50)), ((-70, 50), (-20, 20), (20, 70)), ((40, 10), (90, 30), (110, -10))):
        ctx.new_path(); ctx.move_to(*pts[0]); ctx.curve_to(*pts[1], *pts[1], *pts[2])
        ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgba(*hexc("#DB2777")[:3], 0.6 * a); ctx.stroke()
    line(ctx, 0, -130, 0, 100, hexc("#DB2777"), 6, a=0.35 * a)
    ctx.restore()

def mini_scene(ctx, x, y, w, h, kind, a=1.0):
    """Tiny thumbnails of the story: 0 sofa, 1 doorway, 2 kitchen, 3 hallway."""
    ctx.save(); rrect(ctx, x, y, w, h, 18); ctx.clip()
    col = [LIVING_WALL, hexc("#FCE7C8"), KITCHEN_WALL, hexc("#E0E7FF")][kind]
    rrect(ctx, x, y, w, h, 0); fill(ctx, col, a)
    rrect(ctx, x, y + h * 0.78, w, h * 0.22, 0); fill(ctx, hexc("#E7C59A") if kind != 2 else hexc("#CBD5E1"), a)
    s = h / 900
    if kind == 0:
        rrect(ctx, x + w * 0.15, y + h * 0.48, w * 0.7, h * 0.3, 14 * s * 3); fill(ctx, hexc("#7C3AED"), a)
        figure(ctx, x + w * 0.5, y + h * 0.72, s * 1.3, legs=False, alpha=a, mouth=0.4)
    elif kind == 1:
        rrect(ctx, x + w * 0.38, y + h * 0.18, w * 0.24, h * 0.6, 6); fill(ctx, hexc("#92400E"), a)
        rrect(ctx, x + w * 0.42, y + h * 0.22, w * 0.16, h * 0.56, 4); fill(ctx, hexc("#FDE68A"), a)
        figure(ctx, x + w * 0.5, y + h * 0.8, s * 1.3, alpha=a)
    elif kind == 2:
        rrect(ctx, x + w * 0.65, y + h * 0.2, w * 0.22, h * 0.58, 10); fill(ctx, hexc("#E2E8F0"), a)
        rrect(ctx, x + w * 0.05, y + h * 0.55, w * 0.55, h * 0.23, 6); fill(ctx, hexc("#F59E0B"), a)
        figure(ctx, x + w * 0.4, y + h * 0.82, s * 1.3, alpha=a, brows=1.0, mouth=-0.3)
    else:
        figure(ctx, x + w * 0.5, y + h * 0.8, s * 1.3, alpha=a)
    ctx.restore()

def filmstrip(ctx, y, h, offset, a=1.0, n=7):
    fw = h * 0.9
    rrect(ctx, -40, y, W + 80, h + 70, 0); fill(ctx, INK, a)
    for i in range(-1, n + 1):
        x = -offset % (fw + 40) + i * (fw + 40) - fw
        mini_scene(ctx, x, y + 35, fw, h, i % 4 if i % 4 != 3 else 1, a)
    for i in range(30):
        xx = (-offset * 1.0) % 60 + i * 60 - 60
        rrect(ctx, xx, y + 8, 30, 18, 4); fill(ctx, CARD, 0.8 * a)
        rrect(ctx, xx, y + h + 44, 30, 18, 4); fill(ctx, CARD, 0.8 * a)

def s_film(ctx, t, T, shot):
    bg(ctx, hexc("#FDF2F8"))
    brain(ctx, 540, 330, 1.6 + 0.04 * math.sin(t * 4))
    te = wt(shot, "endlosfilm", 0.7)
    speed = 260 * (1 - 0.8 * prog(t, te + 0.2, T))
    filmstrip(ctx, 680, 360, t * speed + 60 * t * t)
    arrow(ctx, 540, 545, 540, 665, hexc("#DB2777"), 10, 30, prog(t, 0.1, 0.5))
    chip(ctx, "Endlosfilm?", 540, 1210, 58, CARD, INK, scale=pop(t, te - 0.2, 0.35))
    kx = prog(t, te + 0.35, te + 0.7)
    if kx > 0:
        line(ctx, 160, 640, 160 + 760 * kx, 640 + 500 * kx, RED, 24)
        if kx > 0.5:
            line(ctx, 920, 640, 920 - 760 * (kx - 0.5) * 2, 640 + 500 * (kx - 0.5) * 2, RED, 24)

EPI = [(0, "Folge 1", "Sofa"), (1, "Folge 2", "Tür"), (2, "Folge 3", "Küche")]

def episodes(ctx, t, k_split, y=480, w=320, h=540, hi=None, dim=None, a=1.0):
    """Story split into separate episodes; returns card x positions."""
    gap = 8 + 22 * k_split
    total = 3 * w + 2 * gap
    xs = []
    for i, (kind, lab, sub) in enumerate(EPI):
        x = 540 - total / 2 + i * (w + gap)
        xs.append(x)
        al = a * (0.35 if dim and i in dim else 1.0)
        card(ctx, x, y, w, h, 26, al)
        mini_scene(ctx, x + 14, y + 14, w - 28, h - 120, kind, al)
        text(ctx, lab, x + w / 2, y + h - 78, 36, MUTED, alpha=al)
        text(ctx, sub, x + w / 2, y + h - 34, 46, INK, alpha=al)
        if hi is not None and i == hi:
            rrect(ctx, x - 8, y - 8, w + 16, h + 16, 32); ctx.set_line_width(10); ctx.set_source_rgba(*YELLOW[:3], a); ctx.stroke()
    return xs

def s_episodes(ctx, t, T, shot):
    bg(ctx, hexc("#FDF2F8"))
    brain(ctx, 540, 250, 1.0)
    k = prog(t, 0.1, 0.9)
    ts = wt(shot, "serie", 0.75)
    episodes(ctx, t, k, y=480 + 30 * (1 - k))
    # key term: the highlighted subtitle below shows it, no second label
    # series UI: play button and episode bar
    a = prog(t, ts - 0.2, ts + 0.2)
    if a > 0:
        rrect(ctx, 290, 1190, 500, 16, 8); fill(ctx, LINE, a); rrect(ctx, 290, 1190, 500 * prog(t, ts, T), 16, 8); fill(ctx, RED, a)

def s_boundary(ctx, t, T, shot):
    bg(ctx, hexc("#FDF2F8"))
    tz = wt(shot, "endet", 0.3)
    z = prog(t, 0.0, tz + 0.3)
    gx = 540 - 160 - 15        # gap between episode 1 and 2
    ctx.save(); ctx.translate(540, 750); ctx.scale(1 + 0.3 * z, 1 + 0.3 * z); ctx.translate(-(540 + (gx - 540) * z), -750)
    xs = episodes(ctx, t, 1.0)
    tag = prog(t, tz - 0.1, tz + 0.2)
    if tag > 0:
        chip(ctx, "ENDE", xs[0] + 160, 560, 40, INK, CARD, alpha=tag)
    te = wt(shot, "ereignisgrenze", 0.7)
    bx = xs[0] + 320 + 15
    boundary_line(ctx, bx, 420, 1060, prog(t, te - 0.4, te + 0.1), t)
    ctx.restore()
    chip(ctx, "Ereignisgrenze", 540, 230, 60, YELLOW, INK, scale=pop(t, te - 0.1, 0.35))

def s_door_boundary(ctx, t, T, shot):
    tr = wt(shot, "raum", 0.6); ts_ = wt(shot, "situation", 0.85)
    hx = 1050 + (1720 - 1050) * prog(t, 0.2, ts_)
    bg(ctx, LIVING_WALL)
    ctx.save(); cam(ctx, 1300 + 200 * prog(t, 0.2, ts_), 0.85)
    apartment(ctx, t, boundary=prog(t, 0.1, 0.9), kitchen_light=0.4 + 0.6 * prog(t, tr - 0.5, tr))
    walker(ctx, hx, t, moving=t < ts_, look=(1, 0), mouth=0.3)
    ctx.restore()
    chip(ctx, "Grenze", 540, 200, 48, YELLOW, INK, scale=pop(t, wt(shot, "grenze", 0.3) - 0.1, 0.35))
    chip(ctx, "neuer Raum", 760, 340, 46, CARD, INK, scale=pop(t, tr - 0.2, 0.35))
    chip(ctx, "neue Situation", 760, 450, 46, TEAL, CARD, scale=pop(t, ts_ - 0.2, 0.35))

# ---------- situation models ----------
def model_card(ctx, x, y, w, h, title, col, items, k_items, a=1.0, s=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    card(ctx, -w / 2, -h / 2, w, h, 30, a)
    rrect(ctx, -w / 2, -h / 2, w, 80, 30); fill(ctx, col, a)
    rrect(ctx, -w / 2, -h / 2 + 50, w, 30, 0); fill(ctx, col, a)
    text(ctx, title, 0, -h / 2 + 40, 44, CARD, alpha=a)
    for i, (fn, lab) in enumerate(items):
        kk = clamp(k_items * len(items) - i)
        if kk <= 0:
            continue
        yy = -h / 2 + 150 + i * 110
        ctx.save(); ctx.translate(-w / 2 + 80, yy); ctx.scale(pop(kk, 0.0, 0.6), pop(kk, 0.0, 0.6)); fn(ctx); ctx.restore()
        text(ctx, lab, -w / 2 + 140, yy, 42, INK, align="left", alpha=a * kk)
    ctx.restore()

def ic_sofa(ctx):
    rrect(ctx, -40, -24, 80, 40, 12); fill(ctx, hexc("#7C3AED")); rrect(ctx, -46, -6, 92, 26, 10); fill(ctx, hexc("#6D28D9"))
def ic_tv(ctx):
    rrect(ctx, -40, -30, 80, 52, 8); fill(ctx, INK); rrect(ctx, -32, -22, 64, 36, 4); fill(ctx, hexc("#60A5FA"))
def ic_glass(ctx):
    icon_glass(ctx, 0, 0, 0.42, 0.8)
def ic_fridge(ctx):
    rrect(ctx, -26, -40, 52, 80, 10); fill(ctx, hexc("#CBD5E1")); line(ctx, -26, -6, 26, -6, MUTED, 4)
def ic_stove(ctx):
    rrect(ctx, -40, -28, 80, 56, 8); fill(ctx, INK); dot(ctx, -18, -6, 11, RED); dot(ctx, 18, -6, 11, ORANGE)
def ic_tap(ctx):
    line(ctx, -14, 30, -14, -24, hexc("#94A3B8"), 12); line(ctx, -14, -24, 22, -24, hexc("#94A3B8"), 12); dot(ctx, 22, 0, 7, WATER)

def head_outline(ctx, cx, cy, r, a=1.0):
    dot(ctx, cx, cy, r, CARD, 0.75 * a)
    ring(ctx, cx, cy, r, INK, 10, a)
    ctx.new_path(); ctx.arc(cx, cy - 20, r + 6, math.pi * 1.05, math.pi * 1.95); ctx.set_line_width(40); ctx.set_source_rgba(*HERO_HAIR[:3], a); ctx.stroke()

def s_new_model(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    head_outline(ctx, 540, 640, 470)
    tn = wt(shot, "situationsmodell", 0.35); tl = wt(shot, "lage", 0.8)
    out = prog(t, 0.0, tn)
    model_card(ctx, 540 - 310 * out, 640 + 60 * out, 520, 520, "Wohnzimmer", PURPLE,
               [(ic_sofa, "Sofa"), (ic_tv, "Fernseher"), (ic_glass, "Wasser holen")], 1.0, a=1 - 0.65 * out, s=1 - 0.48 * out)
    kin = prog(t, tn - 0.3, tn + 0.3)
    if kin > 0:
        model_card(ctx, 650 + 200 * (1 - kin), 640, 500, 520, "Küche", TEAL,
                   [(ic_fridge, "Kühlschrank"), (ic_stove, "Herd"), (ic_tap, "Spüle")], prog(t, tn, tl + 0.3), a=kin)
    # key term: the highlighted subtitle below shows it, no second label
    # gears: fast adjustment
    ge = prog(t, tl - 0.8, tl - 0.4)
    for gx, gy, r, d in ((870, 230, 50, 1), (950, 300, 34, -1)):
        if ge > 0:
            ctx.save(); ctx.translate(gx, gy); ctx.rotate(d * t * 4)
            for i in range(8):
                ctx.save(); ctx.rotate(i * math.pi / 4); rrect(ctx, -9, -r - 14, 18, 22, 4); fill(ctx, MUTED, ge); ctx.restore()
            dot(ctx, 0, 0, r, MUTED, ge); dot(ctx, 0, 0, r * 0.35, BG_BLUE, ge)
            ctx.restore()

def trash(ctx, x, y, s=1.0, a=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.new_path(); ctx.move_to(-90, -110); ctx.line_to(90, -110); ctx.line_to(70, 110); ctx.line_to(-70, 110); ctx.close_path(); fill(ctx, hexc("#94A3B8"), a)
    rrect(ctx, -110, -140, 220, 34, 12); fill(ctx, hexc("#64748B"), a)
    rrect(ctx, -30, -160, 60, 24, 8); fill(ctx, hexc("#64748B"), a)
    for dx in (-40, 0, 40):
        line(ctx, dx, -80, dx * 0.8, 80, hexc("#64748B"), 10, a=a)
    ctx.restore()

def intent_bubble(ctx, x, y, k=1.0, s=1.0):
    thought(ctx, x, y, k * s, (x - 80 * s, y + 170 * s), lambda c, xx, yy: icon_glass(c, xx, yy, 0.95, 0.8))

def s_not_deleted(ctx, t, T, shot):
    bg(ctx, BG_MINT)
    tn = wt(shot, "nicht", 0.6); tg = wt(shot, "gelöscht", 0.8)
    trash(ctx, 540, 960, 1.3)
    # the intention drops towards the bin, then bounces back before falling in
    fall = prog(t, 0.0, tn)
    back = ease_out(clamp((t - tn) / 0.6))
    y = 380 + 330 * fall - 260 * back
    intent_bubble(ctx, 540, y, 1.0, 1.5)
    if t > tn:
        cross(ctx, 540, 960, 110 * pop(t, tn, 0.3), RED)
    # key term: the highlighted subtitle below shows it, no second label

def fog(ctx, x, y, w, h, k, t):
    if k <= 0:
        return
    for i in range(7):
        fx = x + (i * 53 + t * 30) % w; fy = y + h * (0.2 + 0.6 * ((i * 37) % 10) / 10)
        dot(ctx, fx, fy, 70, CARD, 0.45 * k)

def s_old_episode(ctx, t, T, shot):
    bg(ctx, hexc("#FDF2F8"))
    ta = wt(shot, "alten", 0.3); tr = wt(shot, "schwerer", 0.65)
    xs = episodes(ctx, t, 1.0, y=520, hi=2, dim=[0] if t > ta else None)
    k = pop(t, ta - 0.1, 0.35)
    thought(ctx, xs[0] + 160, 420, 0.6 * k, (xs[0] + 160, 520), lambda c, x, y: icon_glass(c, x, y, 0.95, 0.8))
    fog(ctx, xs[0], 520, 320, 540, prog(t, tr - 0.4, tr + 0.4), t)
    # the hero in the kitchen episode reaches back: a long, wobbly dashed path
    kr = prog(t, tr - 0.3, tr + 0.6)
    if kr > 0:
        ctx.new_path(); x0, y0 = xs[2] + 130, 515; x1, y1 = xs[0] + 230, 420
        steps = 40
        for i in range(int(steps * kr) + 1):
            u = i / steps; xx = x0 + (x1 - x0) * u; yy = y0 - 260 * math.sin(math.pi * u) + 12 * math.sin(u * 25 + t * 6)
            ctx.move_to(xx, yy) if i == 0 else ctx.line_to(xx, yy)
        ctx.set_dash([18, 16]); ctx.set_line_width(9); ctx.set_source_rgba(*PURPLE[:3], 1); ctx.stroke(); ctx.set_dash([])
    text(ctx, "alter Abschnitt", xs[0] + 160, 1100, 36, MUTED, alpha=prog(t, ta, ta + 0.3))
    text(ctx, "jetzt", xs[2] + 160, 1100, 36, INK, alpha=prog(t, ta, ta + 0.3))
    # key term: the highlighted subtitle below shows it, no second label

# ---------- the experiment ----------
def clipboard(ctx, x, y, s=1.0, k=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    rrect(ctx, -170, -220, 340, 440, 26); fill(ctx, hexc("#B45309"))
    rrect(ctx, -145, -185, 290, 385, 14); fill(ctx, CARD)
    rrect(ctx, -60, -240, 120, 50, 14); fill(ctx, hexc("#94A3B8"))
    for i in range(4):
        kk = clamp(k * 4 - i)
        line(ctx, -80, -110 + i * 80, -80 + 190 * kk, -110 + i * 80, LINE, 14)
        if kk >= 1:
            check(ctx, -115, -110 + i * 80, 18)
    ctx.restore()

def s_radvansky(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    tn = wt(shot, "gabriel", 0.3); tg = wt(shot, "getestet", 0.8)
    clipboard(ctx, 540, 600, 1.1, prog(t, tg - 0.3, T))
    # magnifier over the clipboard
    mx, my = 700 - 80 * math.sin(t * 2), 520 + 40 * math.cos(t * 2)
    ring(ctx, mx, my, 70, INK, 14); line(ctx, mx + 50, my + 50, mx + 120, my + 120, INK, 22)
    chip(ctx, "Gabriel Radvansky", 540, 230, 54, INK, CARD, scale=pop(t, tn - 0.1, 0.35))
    chip(ctx, "Psychologe, University of Notre Dame", 540, 340, 32, CARD, INK, alpha=prog(t, tn + 0.3, tn + 0.6))
    chip(ctx, "Test", 540, 1110, 56, YELLOW, INK, scale=pop(t, tg - 0.1, 0.35))

def table(ctx, x, y, s=1.0, a=1.0):
    rrect(ctx, x - 70 * s, y - 120 * s, 140 * s, 16 * s, 6 * s); fill(ctx, hexc("#92400E"), a)
    rrect(ctx, x - 60 * s, y - 104 * s, 12 * s, 104 * s, 4 * s); fill(ctx, hexc("#78350F"), a)
    rrect(ctx, x + 48 * s, y - 104 * s, 12 * s, 104 * s, 4 * s); fill(ctx, hexc("#78350F"), a)

def lab_panel(ctx, y0, title, door, t, k_show, k_walk, mark=None):
    """One room setup of the experiment: table A -> table B over the same distance, with or without a door."""
    if k_show <= 0.01:
        return
    a = k_show
    h = 470; fy = y0 + h - 70
    card(ctx, 50, y0, 980, h, 34, a)
    ctx.save(); rrect(ctx, 50, y0, 980, h, 34); ctx.clip()
    rrect(ctx, 50, fy, 980, 80, 0); fill(ctx, hexc("#E7C59A"), a)
    if door:
        rrect(ctx, 50, y0, 490 - 30, fy - y0, 0); fill(ctx, LIVING_WALL, a)
        rrect(ctx, 570, y0, 460, fy - y0, 0); fill(ctx, KITCHEN_WALL, a)
        rrect(ctx, 510, y0, 60, 120, 0); fill(ctx, hexc("#E5D3C0"), a)
        rrect(ctx, 500, y0 + 110, 80, 18, 4); fill(ctx, hexc("#92400E"), a)
        rrect(ctx, 500, y0 + 110, 14, fy - y0 - 110, 4); fill(ctx, hexc("#92400E"), a)
        rrect(ctx, 566, y0 + 110, 14, fy - y0 - 110, 4); fill(ctx, hexc("#92400E"), a)
    else:
        rrect(ctx, 50, y0, 980, fy - y0, 0); fill(ctx, LIVING_WALL, a)
    ctx.restore()
    table(ctx, 180, fy, 1.0, a); table(ctx, 900, fy, 1.0, a)
    text(ctx, "A", 180, fy - 160, 38, MUTED, alpha=a); text(ctx, "B", 900, fy - 160, 38, MUTED, alpha=a)
    x = 240 + (840 - 240) * k_walk
    walker(ctx, x, t, moving=0.01 < k_walk < 0.99, s=0.62, y=fy + 6, carry="box", look=(1, 0), alpha=a)
    chip(ctx, title, 540, y0 + 50, 38, INK if not door else ORANGE, CARD, alpha=a)
    # same distance marker
    arrow(ctx, 240, fy + 40, 840, fy + 40, MUTED, 6, 20, 1.0, a=0.8 * a)
    if mark:
        mark()

def s_experiment(ctx, t, T, shot):
    bg(ctx, BG_GREY)
    t1 = wt(shot, "selben", 0.5); t2 = wt(shot, "durch", 0.8)
    k0 = prog(t, 0.0, 0.4)
    lab_panel(ctx, 140, "im selben Raum", False, t, 1.0 if t > t1 - 0.4 else k0, prog(t, max(0.3, t1 - 0.4), t2))
    lab_panel(ctx, 660, "durch eine Tür", True, t, prog(t, t2 - 0.5, t2 - 0.1), prog(t, t2 - 0.1, T - 0.1))
    if t < t1 - 0.4:
        chip(ctx, "Kiste mit Gegenständen", 540, 1180, 38, CARD, INK, alpha=prog(t, 0.2, 0.5))

def s_result(ctx, t, T, shot):
    bg(ctx, BG_GREY)
    tm = wt(shot, "fehler", 0.3); tg = wt(shot, "gleich", 0.8)
    card(ctx, 70, 170, 940, 720, 40)
    text(ctx, "Fehler beim Erinnern", 540, 235, 44, INK)
    y0 = 790
    line(ctx, 160, y0, 920, y0, INK, 5)
    hs = (190, 360)
    for i, (lab, c, hh) in enumerate((("selber Raum", BLUE, hs[0]), ("durch Tür", ORANGE, hs[1]))):
        k = prog(t, 0.1, 0.6) if i == 0 else prog(t, tm - 0.4, tm + 0.2)
        x = 250 + i * 340
        rrect(ctx, x, y0 - hh * k, 240, hh * k, 22); fill(ctx, c)
        text(ctx, lab, x + 120, y0 + 45, 36, INK)
    chip(ctx, "mehr Fehler", 710, 380, 42, YELLOW, INK, scale=pop(t, tm - 0.1, 0.35))
    text(ctx, "schematisch · Radvansky, Krawietz & Tamplin (2011)", 540, 940, 28, MUTED, bold=False)
    # same distance: two equal paths
    k = prog(t, tg - 0.4, tg + 0.1)
    if k > 0:
        for j, c in enumerate((BLUE, ORANGE)):
            yy = 1010 + j * 80
            arrow(ctx, 220, yy, 220 + 600 * k, yy, c, 12, 30)
        text(ctx, "=", 900, 1050, 90, INK, alpha=k)
        chip(ctx, "gleich langer Weg", 540, 1200, 46, CARD, INK, alpha=k)

def s_imagined(ctx, t, T, shot):
    bg(ctx, BG_LILAC)
    rrect(ctx, -20, FLOOR_Y, W + 40, 300, 0); fill(ctx, hexc("#E9E3FF"))
    tv = wt(shot, "vorgestellte", 0.6)
    # the hero on a chair, eyes closed, imagining a walk through a door
    rrect(ctx, 240, 820, 200, 40, 12); fill(ctx, hexc("#A16207")); rrect(ctx, 250, 860, 20, 240, 6); fill(ctx, hexc("#854D0E")); rrect(ctx, 410, 860, 20, 240, 6); fill(ctx, hexc("#854D0E"))
    rrect(ctx, 400, 560, 30, 290, 10); fill(ctx, hexc("#A16207"))
    figure(ctx, 330, 960, 0.85, legs=False, eyes_closed=True, mouth=0.2, arm_l=0.1, arm_r=-0.1)
    for side in (-1, 1):
        rrect(ctx, 330 + side * 20 - 13, 850, 26, 250, 13); fill(ctx, hexc("#334155"))
    k = pop(t, 0.1, 0.4)
    def dream(c, x, y):
        # dotted imaginary door with a tiny walker
        c.save(); c.translate(x, y)
        rrect(c, -70, -150, 140, 260, 10); c.set_dash([16, 12]); c.set_line_width(10); c.set_source_rgba(*PURPLE[:3], 1); c.stroke(); c.set_dash([])
        u = (t * 0.45) % 1.0
        figure(c, -200 + 400 * u, 110, 0.38, alpha=0.9, look=(1, 0))
        c.restore()
    c = ctx
    thought(ctx, 700, 520, k, (400, 560), dream, w=560, h=480)
    # key term: the highlighted subtitle below shows it, no second label
    text(ctx, "Lawrence & Peterson (2016)", 540, 200, 30, MUTED, bold=False, alpha=prog(t, 0.6, 1.0))

# ---------- the replication ----------
TILES = [("VR", "virtuelle Räume"), ("VR + Merkaufgabe", "mit Gedächtnislast"), ("Video", "nur zuschauen"), ("echter Flur", "selbst gehen")]

def tiles(ctx, t, k_show, k_verdict, hi=0.0):
    for i, (title, sub) in enumerate(TILES):
        kk = clamp(k_show * 4 - i)
        if kk <= 0:
            continue
        x = 90 + (i % 2) * 470; y = 380 + (i // 2) * 380
        ctx.save(); ctx.translate(x + 210, y + 160); s = pop(kk, 0.0, 0.6); ctx.scale(s, s); ctx.translate(-x - 210, -y - 160)
        card(ctx, x, y, 420, 330, 30)
        if i == 1 and hi > 0:
            rrect(ctx, x - 8, y - 8, 436, 346, 36); ctx.set_line_width(12); ctx.set_source_rgba(*YELLOW[:3], hi); ctx.stroke()
        text(ctx, f"Exp. {i + 1}", x + 210, y + 50, 32, MUTED)
        text(ctx, title, x + 210, y + 108, 46 if len(title) < 12 else 36, INK)
        text(ctx, sub, x + 210, y + 158, 32, MUTED, bold=False)
        if i == 1 and hi > 0:
            text(ctx, "mehr Verwechslungen", x + 210, y + 262, 34, ORANGE, alpha=hi)
        elif k_verdict > 0:
            text(ctx, "kein klarer Effekt", x + 210, y + 262, 36, MUTED, alpha=k_verdict)
            line(ctx, x + 160, y + 212, x + 260, y + 212, MUTED, 8, a=k_verdict)
        ctx.restore()

def s_replication(ctx, t, T, shot):
    bg(ctx, hexc("#FFF7ED"))
    ta = wt(shot, "aber", 0.05); tv = wt(shot, "vier", 0.5); tn = wt(shot, "zuverlässig", 0.85)
    k = pop(t, ta, 0.3)
    chip(ctx, "Aber:", 540, 170, 64, RED, CARD, scale=k)
    chip(ctx, "neuere Studie (McFadyen et al., 2021)", 540, 290, 34, CARD, INK, alpha=prog(t, ta + 0.3, ta + 0.7))
    tiles(ctx, t, prog(t, tv - 0.5, tv + 0.4), prog(t, tn - 0.3, tn + 0.2))
    # key term: the highlighted subtitle below shows it, no second label

def s_load(ctx, t, T, shot):
    bg(ctx, hexc("#FFF7ED"))
    tg = wt(shot, "gedächtnisbelastung", 0.5)
    chip(ctx, "neuere Studie (McFadyen et al., 2021)", 540, 290, 34, CARD, INK)
    hi = prog(t, tg - 0.4, tg)
    tiles(ctx, t, 1.0, 1.0, hi=hi)
    # key term: the highlighted subtitle below shows it, no second label
    # backpack of things to remember on tile 2
    if hi > 0:
        bx, by = 975, 365
        kb = max(0.01, pop(t, tg - 0.3, 0.35)); ctx.save(); ctx.translate(bx, by); ctx.scale(kb, kb)
        rrect(ctx, -46, -40, 92, 100, 20); fill(ctx, PURPLE)
        text(ctx, "7 3 9", 0, 10, 26, CARD)
        ctx.restore()

def s_stumbling_block(ctx, t, T, shot):
    tk = wt(shot, "kein", 0.25); ts_ = wt(shot, "stolperstein", 0.7)
    bg(ctx, LIVING_WALL)
    walk0 = ts_ - 0.6
    hx = 1120 + (1600 - 1120) * clamp((t - walk0) / (T - 0.1 - walk0))
    trip = clamp(1 - abs(hx - DOOR_X) / 90)
    ctx.save(); cam(ctx, DOOR_X + 40 + 60 * prog(t, walk0, T), 1.0)
    apartment(ctx, t, stone=True)
    # the hero trips over the threshold, wobbles, but the intention bubble stays (it only shakes)
    walker(ctx, hx, t, moving=walk0 < t < T - 0.1, tilt=0.2 * trip, look=(1, 0.3), mouth=0.3 - 0.9 * trip)
    ht = head_top(hx)
    thought(ctx, hx + 170 + 16 * trip * math.sin(t * 30), ht - 120, 1.0, (hx + 40, ht + 20), lambda c, x, y: icon_glass(c, x, y, 0.95, 0.8))
    ctx.restore()
    # first: the door is no delete button
    fade = 1 - prog(t, walk0 - 0.15, walk0 + 0.15)
    kb = pop(t, 0.05, 0.35)
    if kb > 0 and fade > 0:
        card(ctx, 190, 200, 700, 620, 50, fade)
        ctx.save(); ctx.translate(540, 470); ctx.scale(kb, kb)
        dot(ctx, 0, 16, 170, hexc("#991B1B"), fade); dot(ctx, 0, 0, 170, RED, fade)
        text(ctx, "LÖSCHEN", 0, 0, 58, CARD, alpha=fade)
        ctx.restore()
        if t > tk:
            cross(ctx, 540, 470, 210 * pop(t, tk, 0.3), INK, fade, disc=False)
        text(ctx, "kein Löschknopf", 540, 735, 52, INK, alpha=fade * prog(t, tk, tk + 0.25))
    chip(ctx, "eher ein Stolperstein", 540, 200, 52, YELLOW, INK, scale=pop(t, ts_ - 0.15, 0.35))

def s_go_back(ctx, t, T, shot):
    tn = wt(shot, "nichts", 0.85)
    bg(ctx, LIVING_WALL)
    hx = 1720 + (900 - 1720) * prog(t, 0.0, tn - 0.3)
    ctx.save(); cam(ctx, clamp(hx - 60, 560, 2000), 1.0)
    apartment(ctx, t)
    moving = t < tn - 0.3
    walker(ctx, hx, t, moving=moving, look=(-1, 0) if moving else (math.sin(t * 4), -0.2), mouth=-0.3, brows=1.0)
    question(ctx, hx - 110, head_top(hx) - 50, 1.0 if t < tn else 1 + 0.15 * pop(t, tn, 0.3), 130)
    ctx.restore()
    chip(ctx, "zurückgehen?", 540, 220, 52, CARD, INK, scale=pop(t, 0.05, 0.35))
    chip(ctx, "brachte nichts", 540, 340, 48, RED, CARD, scale=pop(t, tn - 0.1, 0.35))
    text(ctx, "Radvansky, Krawietz & Tamplin (2011)", 540, 420, 28, MUTED, bold=False, alpha=prog(t, tn, tn + 0.3))

def s_cue(ctx, t, T, shot):
    th = wt(shot, "hinweis", 0.3); tg = wt(shot, "glas", 0.85)
    bg(ctx, LIVING_WALL)
    z = prog(t, 0.0, tg)
    ctx.save(); cam(ctx, 900 - 40 * z, 1.0 + 0.3 * z)
    apartment(ctx, t, glass_glow=prog(t, th - 0.2, th + 0.3) * (0.8 + 0.2 * math.sin(t * 7)))
    figure(ctx, 980, FLOOR_Y + 10, 1.0, look=(-1, 0.6), mouth=-0.1, brows=1 - prog(t, tg, tg + 0.4))
    ctx.restore()
    chip(ctx, "Hinweis", 540, 230, 56, YELLOW, INK, scale=pop(t, th - 0.1, 0.35))
    chip(ctx, "das leere Glas", 540, 350, 44, CARD, INK, scale=pop(t, tg - 0.3, 0.35))

def s_remember(ctx, t, T, shot):
    ta = wt(shot, "ach", 0.05); tw = wt(shot, "wasser", 0.5)
    bg(ctx, LIVING_WALL)
    zback = prog(t, 0.0, 0.5)
    ctx.save(); cam(ctx, 860 - 40 * zback + 140 * prog(t, tw + 0.3, T), 1.3 - 0.3 * zback)
    took = t > ta + 0.25
    apartment(ctx, t, glass=not took)
    hx = 980 - 60 * prog(t, ta, ta + 0.25) + 220 * prog(t, tw + 0.35, T)
    lit = prog(t, ta, ta + 0.3)
    if took:
        walker(ctx, hx, t, moving=t > tw + 0.35, carry="glass", look=(1, 0) if t > tw else (0, -0.3), mouth=0.2 + 0.8 * lit)
    else:
        figure(ctx, hx, FLOOR_Y + 10, 1.0, look=(-1, 0.6), mouth=0.2 + 0.8 * lit, arm_l=0.3 + 1.0 * lit)
    ht = head_top(hx)
    # the same thought bubble as at the start pops back: loop to the beginning
    thought(ctx, hx + 170, ht - 120, pop(t, ta + 0.05, 0.35), (hx + 40, ht + 20), lambda c, x, y: icon_glass(c, x, y, 0.95, 0.8))
    ctx.restore()
    chip(ctx, "Ach ja!", 540, 230, 64, YELLOW, INK, scale=pop(t, ta, 0.35))

SCENES = {k[2:]: v for k, v in globals().items() if k.startswith("s_") and callable(v)}

def frames_of(shot):
    return round(shot["end"] * FPS) - round(shot["start"] * FPS)

def render_frame(shot, t, T):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    SCENES[shot["visual"].split(":", 1)[1]](cairo.Context(surf), t, T, shot)
    return surf

def render(shot):
    n = frames_of(shot); T = n / FPS
    out = ROOT / "work" / "clips" / f"scene_{shot['id']:02d}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-frames:v", str(n), "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                           "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for i in range(n):
        ff.stdin.write(bytes(render_frame(shot, i / FPS, T).get_data()))
    ff.stdin.close(); ff.wait()
    print(f"scene {shot['id']:>2}: {shot['visual']:<22} {n} frames ({T:.2f} s)")

if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--still":
        shot = next(s for s in SHOTS if s["id"] == int(args[1]))
        T = frames_of(shot) / FPS
        dst = ROOT / "work" / f"still_{shot['id']:02d}.png"
        render_frame(shot, float(args[2]) * T, T).write_to_png(str(dst)); print(dst)
    else:
        for s in SHOTS:
            if s["visual"].startswith("anim:") and (not args or str(s["id"]) in args):
                render(s)
