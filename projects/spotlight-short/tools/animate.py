"""Own animated explainer scenes for the spotlight-effect short (character-based) (pycairo, 1080x1920, 30 fps).

  python3 projects/spotlight-short/tools/animate.py                 # all scenes
  python3 projects/spotlight-short/tools/animate.py 4 10            # only these scene ids
  python3 projects/spotlight-short/tools/animate.py --still 10 0.5  # one PNG at 50 % of scene 10

Same rules as projects/traffic-short: frame-exact scene lengths from shotlist.json, beats timed to the
spoken words (work/voice/subtitle_words.srt), light look, key content above y=1250 (subtitles below).
Bars of the T-shirt experiment use the exact values of Gilovich, Medvec & Savitsky (2000); the shirt motif is a generic cartoon, not a real person.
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
FILM = "STERNENFALL"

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

# ---------- shared objects ----------
def phone(ctx, cx, cy, w=520, h=1000, screen=CARD, alpha=1.0):
    """Phone frame; returns the screen rectangle (x, y, w, h)."""
    x, y = cx - w / 2, cy - h / 2
    rrect(ctx, x + 8, y + 16, w, h, 70); fill(ctx, (0, 0, 0, 0.14), alpha)
    rrect(ctx, x, y, w, h, 70); fill(ctx, INK, alpha)
    sx, sy, sw, sh = x + 22, y + 22, w - 44, h - 44
    rrect(ctx, sx, sy, sw, sh, 52); fill(ctx, screen, alpha)
    rrect(ctx, cx - 60, y + 36, 120, 30, 15); fill(ctx, INK, alpha)
    return sx, sy, sw, sh

THUMBS = [(PURPLE, ORANGE, FILM), (hexc("#F97316"), hexc("#FDBA74"), "Katzen"), (TEAL, hexc("#99F6E4"), "Rezepte"),
          (BLUE, hexc("#93C5FD"), "Fußball"), (PINK, hexc("#F9A8D4"), "Musik"), (hexc("#65A30D"), hexc("#BEF264"), "Reisen")]

def thumb(ctx, x, y, w, h, kind, label=None, alpha=1.0, glow=0.0, dim=0.0):
    c1, c2, name = THUMBS[kind]
    if glow > 0:
        rrect(ctx, x - 10, y - 10, w + 20, h + 20, 34); fill(ctx, YELLOW, glow)
    pat = cairo.LinearGradient(x, y, x + w, y + h)
    pat.add_color_stop_rgba(0, *c1[:3], alpha); pat.add_color_stop_rgba(1, *c2[:3], alpha)
    rrect(ctx, x, y, w, h, 26); ctx.set_source(pat); ctx.fill()
    if kind == 0:  # film: stars + title
        for i, (px, py, r) in enumerate(((0.2, 0.25, 7), (0.75, 0.2, 5), (0.6, 0.4, 4), (0.3, 0.55, 5), (0.85, 0.6, 6))):
            dot(ctx, x + w * px, y + h * py, r * w / 300, CARD, alpha * 0.9)
        text(ctx, name, x + w / 2, y + h * 0.72, w * 0.105, CARD, alpha=alpha)
    else:
        text(ctx, name, x + w / 2, y + h * 0.5, w * 0.12, CARD, alpha=alpha)
    # play icon
    px, py, s = x + w / 2, y + h * 0.42 if kind == 0 else y + h * 0.28, w * 0.07
    ctx.new_path(); ctx.move_to(px - s * 0.6, py - s); ctx.line_to(px + s, py); ctx.line_to(px - s * 0.6, py + s); ctx.close_path(); fill(ctx, CARD, alpha * 0.85)
    if label:
        text(ctx, label, x + 24, y + h - 34, w * 0.07, CARD, align="left", alpha=alpha)
    if dim > 0:
        rrect(ctx, x, y, w, h, 26); fill(ctx, (0.95, 0.96, 0.98, 1), dim * 0.75)

def app_header(ctx, sx, sy, sw, alpha=1.0):
    text(ctx, "Für dich", sx + sw / 2, sy + 90, 40, INK, alpha=alpha)
    line(ctx, sx + sw / 2 - 50, sy + 125, sx + sw / 2 + 50, sy + 125, INK, 6, a=alpha)

def mic_icon(ctx, x, y, s=1.0, c=INK, a=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    rrect(ctx, -34, -90, 68, 120, 34); fill(ctx, c, a)
    ctx.new_path(); ctx.arc(0, -10, 62, 0, math.pi); ctx.set_line_width(12); ctx.set_source_rgba(*c[:3], a); ctx.stroke()
    line(ctx, 0, 52, 0, 92, c, 12, a=a); line(ctx, -36, 94, 36, 94, c, 12, a=a)
    ctx.restore()

def person(ctx, x, y, s=1.0, c=INK, a=1.0):
    dot(ctx, x, y - 34 * s, 22 * s, c, a)
    ctx.new_path(); ctx.arc(x, y + 30 * s, 40 * s, math.pi, 2 * math.pi); ctx.close_path(); fill(ctx, c, a)

def server(ctx, x, y, s=1.0, c=INK, a=1.0):
    for i in range(3):
        rrect(ctx, x - 90 * s, y - 75 * s + i * 52 * s, 180 * s, 44 * s, 12 * s); fill(ctx, c, a)
        dot(ctx, x + 55 * s, y - 53 * s + i * 52 * s, 7 * s, GREEN, a)

def eye(ctx, x, y, s=1.0, c=INK, a=1.0, open_=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s * max(0.08, open_))
    ctx.new_path(); ctx.move_to(-120, 0); ctx.curve_to(-60, -80, 60, -80, 120, 0); ctx.curve_to(60, 80, -60, 80, -120, 0); ctx.close_path()
    fill(ctx, CARD, a); ctx.new_path(); ctx.move_to(-120, 0); ctx.curve_to(-60, -80, 60, -80, 120, 0); ctx.curve_to(60, 80, -60, 80, -120, 0); ctx.close_path()
    ctx.set_line_width(10); ctx.set_source_rgba(*c[:3], a); ctx.stroke()
    dot(ctx, 0, 0, 40, BLUE, a); dot(ctx, 0, 0, 18, INK, a)
    ctx.restore()

def stopwatch(ctx, x, y, r, frac, c=BLUE, a=1.0):
    dot(ctx, x, y, r, CARD, a); ring(ctx, x, y, r, INK, 10, a)
    rrect(ctx, x - 16, y - r - 30, 32, 22, 6); fill(ctx, INK, a)
    ctx.new_path(); ctx.move_to(x, y); ctx.arc(x, y, r - 14, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac); ctx.close_path(); fill(ctx, c, a * 0.85)

def ticket(ctx, x, y, s=1.0, a=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    rrect(ctx, -110, -60, 220, 120, 18); fill(ctx, ORANGE, a)
    line(ctx, 40, -50, 40, 50, CARD, 4, dash=[8, 8], a=a)
    text(ctx, "TICKET", -30, -8, 34, CARD, alpha=a); text(ctx, FILM, -30, 30, 16, CARD, alpha=a)
    ctx.restore()

# ---------- spotlight scenes: characters ----------
SKIN = [hexc("#F1C27D"), hexc("#E0AC69"), hexc("#C68642"), hexc("#FFDBAC"), hexc("#8D5524")]
HAIR = [hexc("#2D1B12"), hexc("#6B3E26"), hexc("#111827"), hexc("#B7791F"), hexc("#4B5563")]
SHIRTS = [BLUE, PINK, TEAL, ORANGE, PURPLE, GREEN]
HERO_SHIRT = hexc("#F43F5E")
FLOOR_Y = 1060

def figure(ctx, x, y, s=1.0, shirt=BLUE, skin=None, hair=None, tilt=0.0, arm_l=0.3, arm_r=-0.3,
           leg_l=0.0, leg_r=0.0, look=(0.0, 0.0), mouth=0.0, blush=0.0, sweat=0.0, alpha=1.0, shirt_print=False, seated=False):
    """Flat front-facing character standing on (x, y) = feet. mouth: -1 frown .. +1 smile; look: pupil offset."""
    skin = skin or SKIN[0]; hair = hair or HAIR[0]
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rotate(tilt)
    # legs
    if not seated:
        for side, ang in ((-1, leg_l), (1, leg_r)):
            ctx.save(); ctx.translate(side * 22, -150); ctx.rotate(ang)
            rrect(ctx, -15, 0, 30, 150, 15); fill(ctx, hexc("#334155"), alpha)
            rrect(ctx, -20, 132, 44, 22, 11); fill(ctx, INK, alpha)
            ctx.restore()
    # arms
    for side, ang in ((-1, arm_l), (1, arm_r)):
        ctx.save(); ctx.translate(side * 52, -300); ctx.rotate(ang * side)
        rrect(ctx, -13, 0, 26, 130, 13); fill(ctx, skin, alpha)
        ctx.restore()
    # body / shirt
    rrect(ctx, -60, -320, 120, 185, 40); fill(ctx, shirt, alpha)
    if shirt_print:
        dot(ctx, 0, -240, 34, CARD, alpha)
        dot(ctx, 0, -246, 22, hexc("#FDBA74"), alpha)        # generic cartoon singer face
        ctx.new_path(); ctx.arc(0, -262, 24, math.pi, 2 * math.pi); ctx.close_path(); fill(ctx, hexc("#B45309"), alpha)
        dot(ctx, -7, -248, 3, INK, alpha); dot(ctx, 7, -248, 3, INK, alpha)
        rrect(ctx, -10, -236, 20, 6, 3); fill(ctx, RED, alpha)
    # head
    dot(ctx, 0, -380, 56, skin, alpha)
    ctx.new_path(); ctx.arc(0, -392, 58, math.pi * 1.02, math.pi * 1.98); ctx.close_path(); fill(ctx, hair, alpha)
    ex, ey = look
    for side in (-1, 1):
        dot(ctx, side * 20, -378, 10, CARD, alpha)
        dot(ctx, side * 20 + ex * 5, -378 + ey * 5, 5.5, INK, alpha)
    if blush > 0:
        for side in (-1, 1):
            dot(ctx, side * 34, -356, 12, hexc("#FB7185"), alpha * blush * 0.7)
    ctx.new_path()
    if mouth >= 0:
        ctx.arc(0, -352 - 6 * mouth, 16, 0.15 * math.pi, 0.85 * math.pi)
    else:
        ctx.arc(0, -338, 14, 1.2 * math.pi, 1.8 * math.pi)
    ctx.set_line_width(5); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgba(*INK[:3], alpha); ctx.stroke()
    if sweat > 0:
        ctx.new_path(); ctx.move_to(62, -420); ctx.curve_to(52, -398, 56, -386, 66, -386); ctx.curve_to(76, -386, 80, -398, 62, -420)
        fill(ctx, hexc("#7DD3FC"), alpha * sweat)
    ctx.restore()

def floor(ctx, col=hexc("#E2E8F0")):
    rrect(ctx, -20, FLOOR_Y, W + 40, 260, 0); fill(ctx, col)

def bubble(ctx, x, y, w, h, k=1.0, tail_to=None, color=CARD):
    if k <= 0.01:
        return
    ctx.save(); ctx.translate(x, y); ctx.scale(max(k, 0.01), max(k, 0.01))
    rrect(ctx, -w / 2 + 4, -h / 2 + 8, w, h, 30); fill(ctx, (0, 0, 0, 0.1))
    rrect(ctx, -w / 2, -h / 2, w, h, 30); fill(ctx, color)
    ctx.restore()
    if tail_to:
        tx, ty = tail_to
        for j, r in enumerate((14, 9)):
            dot(ctx, x + (tx - x) * (0.55 + 0.25 * j), y + h / 2 * k + (ty - y - h / 2) * (0.45 + 0.3 * j), r * k, color)

def icon_phone(ctx, x, y, s=1.0):
    rrect(ctx, x - 22 * s, y - 38 * s, 44 * s, 76 * s, 9 * s); fill(ctx, INK)
    rrect(ctx, x - 17 * s, y - 31 * s, 34 * s, 60 * s, 6 * s); fill(ctx, BLUE)

def icon_chat(ctx, x, y, s=1.0):
    rrect(ctx, x - 40 * s, y - 26 * s, 56 * s, 38 * s, 12 * s); fill(ctx, TEAL)
    rrect(ctx, x - 12 * s, y - 6 * s, 52 * s, 36 * s, 12 * s); fill(ctx, PINK)

def icon_cloud(ctx, x, y, s=1.0, c=hexc("#94A3B8")):
    for dx, dy, r in ((-20, 6, 20), (0, -6, 26), (22, 6, 20)):
        dot(ctx, x + dx * s, y + dy * s, r * s, c)
    text(ctx, "!", x, y + 2 * s, 26 * s, CARD)

def icon_music(ctx, x, y, s=1.0):
    dot(ctx, x - 14 * s, y + 18 * s, 12 * s, PURPLE); dot(ctx, x + 18 * s, y + 10 * s, 12 * s, PURPLE)
    line(ctx, x - 4 * s, y + 18 * s, x - 4 * s, y - 24 * s, PURPLE, 6 * s); line(ctx, x + 28 * s, y + 10 * s, x + 28 * s, y - 32 * s, PURPLE, 6 * s)
    line(ctx, x - 4 * s, y - 24 * s, x + 28 * s, y - 32 * s, PURPLE, 8 * s)

def spotlight_cone(ctx, x, top, bottom, w_bottom, a=1.0):
    ctx.new_path(); ctx.move_to(x - 30, top); ctx.line_to(x + 30, top); ctx.line_to(x + w_bottom / 2, bottom); ctx.line_to(x - w_bottom / 2, bottom); ctx.close_path()
    pat = cairo.LinearGradient(0, top, 0, bottom)
    pat.add_color_stop_rgba(0, 1, 0.92, 0.45, 0.85 * a); pat.add_color_stop_rgba(1, 1, 0.92, 0.45, 0.35 * a)
    ctx.set_source(pat); ctx.fill()
    ctx.new_path(); ctx.save(); ctx.translate(x, bottom); ctx.scale(1, 0.18); ctx.arc(0, 0, w_bottom / 2, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(1, 0.9, 0.4, 0.45 * a); ctx.fill()
    rrect(ctx, x - 50, top - 40, 100, 50, 14); fill(ctx, INK, a)

def crowd(ctx, xs, look_at=None, t=0.0, busy=None, s=0.9, alpha=1.0):
    """Bystanders at FLOOR_Y. look_at: x to look towards; busy: list of icons for thought bubbles."""
    for i, x in enumerate(xs):
        lx = 0.0 if look_at is None else clamp((look_at - x) / 300, -1, 1)
        figure(ctx, x, FLOOR_Y + 10, s, SHIRTS[i % len(SHIRTS)], SKIN[(i + 1) % 5], HAIR[(i + 2) % 5],
               look=(lx, 0.3 if look_at is None else 0.0), arm_l=0.25, arm_r=-0.25 if not (busy and busy[i] == "phone") else -1.1, alpha=alpha)
        if busy and busy[i] == "phone":
            icon_phone(ctx, x + 40 * s, FLOOR_Y - 270 * s, 0.8 * s)

def hero_walk(ctx, x, t, tilt=0.0, mouth=0.3, blush=0.0, sweat=0.0, look=(0.0, 0.0), print_=False, arms=None, s=1.0):
    sw = math.sin(t * 9) * 0.35
    al, ar = (arms if arms else (0.3 - sw * 0.6, -0.3 - sw * 0.6))
    figure(ctx, x, FLOOR_Y + 10, s, HERO_SHIRT, SKIN[3], HAIR[1], tilt=tilt, arm_l=al, arm_r=ar,
           leg_l=sw if tilt == 0 else -0.5, leg_r=-sw if tilt == 0 else 0.6, mouth=mouth, blush=blush, sweat=sweat, look=look, shirt_print=print_)

def s_trip(ctx, t, T, shot):
    bg(ctx, hexc("#FEF6E4")); floor(ctx)
    crowd(ctx, [140, 940], t=t)
    trip = T * 0.55
    x = 300 + 260 * clamp(t / T)
    k = prog(t, trip - 0.15, trip + 0.15) - prog(t, trip + 0.35, T)
    # small stone that causes the trip
    rrect(ctx, 520, FLOOR_Y - 8, 40, 18, 9); fill(ctx, hexc("#94A3B8"))
    hero_walk(ctx, x, t, tilt=0.45 * k, mouth=0.3 - 1.3 * k, arms=((1.6 * k + 0.3), (-1.6 * k - 0.3)) if k > 0.05 else None)
    if k > 0.3:
        text(ctx, "!", x + 120, FLOOR_Y - 470, 90, RED, alpha=k)

def s_all_eyes(ctx, t, T, shot):
    # the hero's subjective view: spotlight, everyone staring
    bg(ctx, hexc("#1F2937")); floor(ctx, hexc("#374151"))
    a = prog(t, 0.0, 0.3)
    spotlight_cone(ctx, 540, 120, FLOOR_Y + 20, 520, a)
    xs = [110, 280, 800, 970]
    for i, x in enumerate(xs):
        figure(ctx, x, FLOOR_Y + 10, 0.85, mix(SHIRTS[i], INK, 0.5), SKIN[(i + 1) % 5], HAIR[(i + 2) % 5],
               look=(clamp((540 - x) / 200, -1, 1), 0), mouth=-0.2)
    hero_walk(ctx, 540, 0, mouth=-0.8, blush=prog(t, 0.2, 0.8), sweat=prog(t, 0.4, 1.0), look=(0, 0.6), arms=(0.2, -0.2))
    for i in range(6):  # big staring eyes in the background
        ang = -math.pi * (0.15 + 0.7 * i / 5)
        ex, ey = 540 + 420 * math.cos(ang), 560 + 330 * math.sin(ang)
        eye(ctx, ex, ey, 0.38, open_=prog(t, 0.1 + i * 0.06, 0.4 + i * 0.06))
    chip(ctx, "Alle haben's gesehen!", 540, 1180, 44, RED, CARD, alpha=prog(t, 0.3, 0.6))

def s_reality(ctx, t, T, shot):
    # same scene from the others' perspective: bright, everyone busy
    bg(ctx, hexc("#FEF6E4")); floor(ctx)
    xs = [130, 330, 750, 950]
    busy = ["phone", "chat", "music", "worry"]
    for i, x in enumerate(xs):
        figure(ctx, x, FLOOR_Y + 10, 0.85, SHIRTS[i], SKIN[(i + 1) % 5], HAIR[(i + 2) % 5],
               look=(0.3 if i % 2 else -0.3, 0.6), arm_r=-1.1 if busy[i] == "phone" else -0.25)
        if busy[i] == "phone":
            icon_phone(ctx, x + 36, FLOOR_Y - 230, 0.7)
        k = pop(t, 0.15 + i * 0.12)
        bx, by = x + (40 if i < 2 else -40), 520 - (i % 2) * 90
        bubble(ctx, bx, by, 150, 110, k, tail_to=(x, FLOOR_Y - 360))
        if k > 0.3:
            {"phone": icon_phone, "chat": icon_chat, "music": icon_music, "worry": icon_cloud}[busy[i]](ctx, bx, by, 0.9)
    hero_walk(ctx, 540, 0, mouth=0.0, look=(0, 0.4), arms=(0.2, -0.2), s=0.9)
    chip(ctx, "Perspektive der anderen", 540, 180, 44, CARD, INK, alpha=prog(t, 0.0, 0.3))

def s_term(ctx, t, T, shot):
    bg(ctx, hexc("#FEF3C7"))
    k = pop(t, 0.05, 0.4)
    spotlight_cone(ctx, 540, 160, 1000, 560, prog(t, 0, 0.3))
    hero_walk(ctx, 540, 0, mouth=-0.2, look=(0, 0), arms=(0.2, -0.2))
    ctx.save(); ctx.translate(540, 1170); ctx.scale(max(k, 0.01), max(k, 0.01))
    chip(ctx, "Spotlight-Effekt", 0, 0, 64, INK, YELLOW)
    ctx.restore()

def s_spotlight(ctx, t, T, shot):
    bg(ctx, hexc("#1F2937")); floor(ctx, hexc("#374151"))
    sweep = math.sin(t * 1.5) * 30
    spotlight_cone(ctx, 540 + sweep, 120, FLOOR_Y + 20, 520)
    hero_walk(ctx, 540 + sweep, 0, mouth=-0.5, blush=0.6, look=(0, 0), arms=(0.25, -0.25))
    ts = wt(shot, "scheinwerferlicht", 0.6)
    for i in range(10):  # dust in the light
        ph = (t * 0.3 + i / 10) % 1
        dot(ctx, 440 + (i * 37) % 200 + sweep, 200 + ph * 800, 4, (1, 1, 0.8, 1), 0.6 * (1 - ph))
    chip(ctx, "gefühlt", 540, 1170, 44, YELLOW, INK, alpha=prog(t, ts - 0.2, ts + 0.2))

def s_shirt_on(ctx, t, T, shot):
    bg(ctx, BG_LILAC); floor(ctx, hexc("#E9E3FF"))
    k = prog(t, 0.2, T * 0.7)
    # shirt falls onto the hero
    hero_walk(ctx, 540, 0, mouth=-0.6 * k, blush=k, look=(0, 0.6), print_=k > 0.6, arms=(0.3 + 1.2 * (1 - k), -0.3 - 1.2 * (1 - k)))
    if k < 0.6:
        y = 200 + 500 * (k / 0.6)
        rrect(ctx, 470, y, 140, 160, 30); fill(ctx, HERO_SHIRT)
        dot(ctx, 540, y + 70, 34, CARD); dot(ctx, 540, y + 64, 22, hexc("#FDBA74"))
    chip(ctx, "peinliches T-Shirt", 540, 180, 44, CARD, INK, alpha=prog(t, 0.1, 0.4))
    chip(ctx, "Studie: Cornell University", 540, 1180, 36, CARD, MUTED, alpha=prog(t, 0.3, 0.6))

def room(ctx, observers=4, look_at=None, busy=False, t=0.0):
    bg(ctx, hexc("#F1F5F9"))
    rrect(ctx, 820, 330, 170, 700, 10); fill(ctx, hexc("#CBD5E1"))   # door
    dot(ctx, 845, 700, 10, INK)
    floor(ctx)
    for i in range(observers):
        x = 140 + i * 165
        lx = 0.0 if look_at is None else clamp((look_at - x) / 250, -1, 1)
        figure(ctx, x, 960, 0.75, SHIRTS[i], SKIN[(i + 2) % 5], HAIR[i % 5], look=(lx, 0.6 if look_at is None else 0.0), seated=True)
    rrect(ctx, 60, 860, 680, 40, 12); fill(ctx, hexc("#A16207"))       # table
    rrect(ctx, 90, 900, 24, 160, 6); fill(ctx, hexc("#854D0E")); rrect(ctx, 686, 900, 24, 160, 6); fill(ctx, hexc("#854D0E"))
    for i in range(observers):
        rrect(ctx, 115 + i * 165, 838, 60, 22, 4); fill(ctx, CARD)    # questionnaires

def s_room(ctx, t, T, shot):
    k = prog(t, 0.0, T * 0.6)
    look = None if t < T * 0.45 else 900 - 120 * k
    room(ctx, look_at=look, t=t)
    hero_walk(ctx, 1010 - 120 * k, t, mouth=-0.5, blush=0.8, look=(-1, 0), print_=True, s=0.85)

def bars(ctx, items, k, y0=980, h=560, labels=True):
    """items: (label, value 0..100, color, show_value)"""
    n = len(items); bw = 240; gap = 80
    x0 = 540 - (n * bw + (n - 1) * gap) / 2
    line(ctx, x0 - 40, y0, x0 + n * bw + (n - 1) * gap + 40, y0, INK, 5)
    for i, (lab, v, c, a) in enumerate(items):
        if a <= 0:
            continue
        x = x0 + i * (bw + gap)
        hh = h * v / 60 * k * a
        rrect(ctx, x, y0 - hh, bw, hh, 22); fill(ctx, c, a)
        text(ctx, f"{round(v * k * a)} %", x + bw / 2, y0 - hh - 50, 64, c, alpha=a)
        text(ctx, lab, x + bw / 2, y0 + 55, 38, INK, alpha=a)

def s_estimate(ctx, t, T, shot):
    bg(ctx, BG_GREY)
    figure(ctx, 160, 520, 0.55, HERO_SHIRT, SKIN[3], HAIR[1], mouth=-0.4, blush=0.6, shirt_print=True, look=(1, -0.3))
    bubble(ctx, 360, 230, 300, 120, pop(t, 0.1), tail_to=(200, 300))
    if t > 0.25:
        text(ctx, "Wie viele…?", 360, 230, 40, INK)
    t46 = wt(shot, "46", 0.35)
    bars(ctx, [("geschätzt", 46, HERO_SHIRT, prog(t, t46 - 0.3, t46 + 0.1))], prog(t, t46 - 0.3, t46 + 0.6))
    chip(ctx, "… können sagen, wer auf dem Shirt ist", 540, 1130, 34, CARD, INK, alpha=prog(t, T * 0.5, T * 0.8))

def s_actual(ctx, t, T, shot):
    bg(ctx, BG_GREY)
    t23 = wt(shot, "23", 0.3)
    k2 = prog(t, t23 - 0.2, t23 + 0.6)
    bars(ctx, [("geschätzt", 46, HERO_SHIRT, 1.0), ("tatsächlich", 23, BLUE, prog(t, t23 - 0.3, t23 + 0.1))], 1.0)
    if k2 > 0:
        # re-draw the actual bar growing
        pass
    th = wt(shot, "halb", 0.75)
    chip(ctx, "nur halb so viele", 540, 1170, 48, YELLOW, INK, alpha=prog(t, th - 0.2, th + 0.2))
    text(ctx, "Gilovich, Medvec & Savitsky (2000)", 540, 300, 30, MUTED, bold=False)

def s_inside(ctx, t, T, shot):
    bg(ctx, hexc("#FFF1F2"))
    tr = wt(shot, "riesig", 0.4)
    k = prog(t, tr - 0.2, tr + 0.4)
    # the hero's inner view: a giant moment, pounding heart
    s = 0.8 + 0.5 * k
    figure(ctx, 540, 1050, s, HERO_SHIRT, SKIN[3], HAIR[1], mouth=-0.8, blush=1.0, sweat=k, shirt_print=True)
    beat = 1 + 0.12 * abs(math.sin(t * 7))
    ctx.save(); ctx.translate(820, 360); ctx.scale(beat, beat)
    ctx.new_path(); ctx.move_to(0, 40); ctx.curve_to(-90, -20, -50, -90, 0, -45); ctx.curve_to(50, -90, 90, -20, 0, 40); fill(ctx, RED)
    ctx.restore()
    for j in range(3):
        waves(ctx, 820, 350, t + j * 0.2, RED, 70, 160, 0.8, 1, 5)
    chip(ctx, "von innen erlebt", 540, 1180, 44, RED, CARD, alpha=prog(t, wt(shot, "innen", 0.8) - 0.2, wt(shot, "innen", 0.8) + 0.2))

def scale_axis(ctx, y, lo=0, hi=60):
    x0, x1 = 140, 940
    line(ctx, x0, y, x1, y, INK, 6)
    for v in range(lo, hi + 1, 10):
        x = x0 + (x1 - x0) * (v - lo) / (hi - lo)
        line(ctx, x, y - 14, x, y + 14, INK, 4)
        text(ctx, f"{v} %", x, y + 50, 28, MUTED, bold=False)
    return lambda v: x0 + (x1 - x0) * (v - lo) / (hi - lo)

def anchor_icon(ctx, x, y, s=1.0, c=INK, a=1.0):
    ring(ctx, x, y - 70 * s, 16 * s, c, 8 * s, a)
    line(ctx, x, y - 54 * s, x, y + 30 * s, c, 10 * s, a=a)
    line(ctx, x - 30 * s, y - 30 * s, x + 30 * s, y - 30 * s, c, 8 * s, a=a)
    ctx.new_path(); ctx.arc(x, y - 10 * s, 50 * s, 0.2 * math.pi, 0.8 * math.pi); ctx.set_line_width(10 * s); ctx.set_source_rgba(*c[:3], a); ctx.stroke()

def s_anchor(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    card(ctx, 70, 300, 940, 760, 50)
    X = scale_axis(ctx, 820)
    ta = wt(shot, "ausgangspunkt", 0.35)
    k = prog(t, ta - 0.2, ta + 0.3)
    anchor_icon(ctx, X(58), 700, 1.1, HERO_SHIRT, a=k)
    chip(ctx, "eigenes Gefühl", X(52), 470, 40, HERO_SHIRT, CARD, alpha=k)
    to = wt(shot, "andere", 0.8)
    figure(ctx, 230, 760, 0.4, SHIRTS[2], SKIN[1], HAIR[2], alpha=prog(t, to - 0.3, to + 0.1), look=(1, 0))
    chip(ctx, "Sicht der anderen?", 300, 420, 36, CARD, INK, alpha=prog(t, to - 0.3, to + 0.1))

def s_adjust(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    card(ctx, 70, 300, 940, 760, 50)
    X = scale_axis(ctx, 820)
    tk = wt(shot, "korrigiert", 0.55)
    k = prog(t, tk - 0.1, tk + 0.8)
    pos = 58 - 12 * k                      # from the anchor down to 46 % ...
    # true value marker
    line(ctx, X(23), 600, X(23), 800, BLUE, 8, dash=[14, 10])
    chip(ctx, "tatsächlich 23 %", X(23), 560, 34, BLUE, CARD)
    anchor_icon(ctx, X(58), 700, 1.1, HERO_SHIRT, a=0.35)
    arrow(ctx, X(58), 760, X(pos), 760, HERO_SHIRT, 10, 30, 1.0 if k > 0.02 else 0.0)
    dot(ctx, X(pos), 820, 24, HERO_SHIRT)
    chip(ctx, f"Schätzung {round(pos)} %", X(pos), 900, 38, HERO_SHIRT, CARD)
    tn = wt(shot, "genug", 0.9)
    chip(ctx, "nicht genug korrigiert", 540, 1000 - 20, 44, YELLOW, INK, alpha=prog(t, tn - 0.3, tn + 0.1))

def clock(ctx, x, y, r, frac, a=1.0):
    dot(ctx, x, y, r, CARD, a); ring(ctx, x, y, r, INK, 8, a)
    ctx.new_path(); ctx.move_to(x, y); ctx.arc(x, y, r - 10, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac); ctx.close_path(); fill(ctx, PURPLE, 0.6 * a)
    line(ctx, x, y, x + (r - 20) * math.cos(-math.pi / 2 + 2 * math.pi * frac), y + (r - 20) * math.sin(-math.pi / 2 + 2 * math.pi * frac), INK, 8, a=a)

def s_delay(ctx, t, T, shot):
    bg(ctx, BG_LILAC); floor(ctx, hexc("#E9E3FF"))
    t15 = wt(shot, "15", 0.45)
    k = prog(t, t15 - 0.2, T * 0.95)
    clock(ctx, 790, 420, 130, 0.25 * k)
    text(ctx, f"{round(15 * k)} min", 790, 620, 54, PURPLE)
    calm = k
    hero_walk(ctx, 330, 0, mouth=-0.6 + 0.9 * calm, blush=1 - calm, sweat=0, look=(0.5, 0), print_=True, arms=(0.3, -0.3))
    chip(ctx, "gewöhnt sich ans Shirt", 540, 1180, 40, CARD, INK, alpha=prog(t, T * 0.5, T * 0.8))

def s_delay_result(ctx, t, T, shot):
    bg(ctx, BG_GREY)
    t37, t51 = wt(shot, "37", 0.3), wt(shot, "51", 0.6)
    bars(ctx, [("sofort", 51, HERO_SHIRT, prog(t, t51 - 0.3, t51 + 0.1)), ("nach 15 min", 37, PURPLE, prog(t, t37 - 0.3, t37 + 0.1))], 1.0)
    chip(ctx, "geschätzt", 540, 260, 40, CARD, INK)
    text(ctx, "Gilovich et al. (2000), Studie 5", 540, 1170, 30, MUTED, bold=False)

def s_others(ctx, t, T, shot):
    bg(ctx, hexc("#FEF6E4")); floor(ctx)
    items = [("gespräch", "chat", 200), ("handy", "phone", 540), ("sorgen", "worry", 880)]
    for i, (w, ic, x) in enumerate(items):
        tw = wt(shot, w, 0.4 + 0.2 * i)
        k = pop(t, tw - 0.25)
        figure(ctx, x, FLOOR_Y + 10, 0.9, SHIRTS[i + 1], SKIN[(i + 2) % 5], HAIR[(i + 1) % 5], look=(0, 0.6),
               arm_r=-1.1 if ic == "phone" else -0.25, mouth=0.2 if ic != "worry" else -0.3)
        if ic == "phone":
            icon_phone(ctx, x + 40, FLOOR_Y - 250, 0.8)
        bubble(ctx, x, 480, 220, 160, k, tail_to=(x, FLOOR_Y - 380))
        if k > 0.3:
            {"phone": icon_phone, "chat": icon_chat, "worry": icon_cloud}[ic](ctx, x, 480, 1.2)
    chip(ctx, "im eigenen Kopf", 540, 200, 46, CARD, INK, alpha=prog(t, wt(shot, "eigenen", 0.3) - 0.2, wt(shot, "eigenen", 0.3) + 0.2))

def s_some_notice(ctx, t, T, shot):
    room(ctx, look_at=None)
    # one of four observers did notice
    k = pop(t, 0.2)
    x = 140 + 165
    bubble(ctx, x, 470, 160, 130, k, tail_to=(x, 640))
    if k > 0.3:
        dot(ctx, x, 470, 34, HERO_SHIRT); dot(ctx, x, 464, 22, hexc("#FDBA74"))
    chip(ctx, "fast jeder Vierte", 540, 1180, 44, BLUE, CARD, alpha=prog(t, 0.3, 0.7))

def meter(ctx, y, label, val, c, a=1.0):
    text(ctx, label, 140, y - 60, 36, INK, align="left", alpha=a)
    rrect(ctx, 140, y - 20, 800, 40, 20); fill(ctx, BG_GREY, a)
    rrect(ctx, 140, y - 20, 800 * val, 40, 20); fill(ctx, c, a)
    text(ctx, "mild", 140, y + 55, 28, MUTED, align="left", bold=False, alpha=a); text(ctx, "hart", 940, y + 55, 28, MUTED, align="right", bold=False, alpha=a)

def s_milder(ctx, t, T, shot):
    bg(ctx, BG_MINT)
    card(ctx, 70, 300, 940, 760, 50)
    tm = wt(shot, "milder", 0.55)
    meter(ctx, 520, "Was du erwartest", 0.8 * prog(t, 0.05, 0.5), RED)
    meter(ctx, 800, "Wie andere urteilen", 0.35 * prog(t, tm - 0.2, tm + 0.4), GREEN, a=prog(t, tm - 0.3, tm))
    text(ctx, "meist milder (Savitsky, Epley & Gilovich, 2001)", 540, 1000, 28, MUTED, bold=False, alpha=prog(t, tm, tm + 0.4))

def s_calm(ctx, t, T, shot):
    bg(ctx, hexc("#FEF6E4")); floor(ctx)
    dim = prog(t, 0.1, T * 0.7)
    spotlight_cone(ctx, 540, 120, FLOOR_Y + 20, 520, 1 - dim)
    breath = 1 + 0.03 * math.sin(t * 3)
    figure(ctx, 540, FLOOR_Y + 10, breath, HERO_SHIRT, SKIN[3], HAIR[1], mouth=-0.3 + 1.2 * dim, blush=1 - dim, look=(0, 0))
    crowd(ctx, [150, 930], t=t)
    chip(ctx, "durchatmen", 540, 1180, 44, GREEN, CARD, alpha=prog(t, T * 0.4, T * 0.8))

def s_own_center(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    k = prog(t, 0.0, 0.5)
    for r in (420, 320, 220):
        ring(ctx, 540, 700, r * k, mix(BLUE, CARD, r / 600), 10)
    figure(ctx, 540, 900, 0.8, HERO_SHIRT, SKIN[3], HAIR[1], mouth=0.6, look=(0, 0))
    chip(ctx, "deine Welt", 540, 230, 46, BLUE, CARD, alpha=k)

def s_many_centers(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    z = prog(t, 0.0, T * 0.6)
    s = 0.8 - 0.42 * z
    pos = [(540, 900), (220, 640), (860, 640), (300, 1100), (780, 1100), (540, 520)]
    for i, (px, py) in enumerate(pos):
        a = 1.0 if i == 0 else z
        x = 540 + (px - 540) * z; y = 900 + (py - 900) * z
        for r in (150, 100):
            ring(ctx, x, y - 170 * s, r * (s / 0.38) * 0.38 * (1 if i else 1 + (1 - z)), mix(SHIRTS[i % 6] if i else BLUE, CARD, 0.5), 7, a)
        figure(ctx, x, y, s, HERO_SHIRT if i == 0 else SHIRTS[i % 6], SKIN[(i + 3) % 5], HAIR[(i + 1) % 5], mouth=0.6, alpha=a)
    chip(ctx, "jeder ist der Mittelpunkt seiner eigenen Welt", 540, 230, 34, CARD, INK, alpha=prog(t, T * 0.4, T * 0.8))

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
