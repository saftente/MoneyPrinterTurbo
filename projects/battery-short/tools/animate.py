"""Own animated explainer scenes for the battery short (pycairo, 1080x1920, 30 fps).

  python3 projects/battery-short/tools/animate.py                 # all scenes
  python3 projects/battery-short/tools/animate.py 4 10            # only these scene ids
  python3 projects/battery-short/tools/animate.py --still 10 0.5  # one PNG at 50 % of scene 10

Same rules as projects/traffic-short: frame-exact scene lengths from shotlist.json, beats timed to the
spoken words (work/voice/subtitle_words.srt), light look, key content above y=1250 (subtitles below).
Charts are schematic illustrations of the explained principle, not measured data.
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

# ---------- battery scenes (inserted into animate.py by build step) ----------
def batt_color(p):
    return GREEN if p > 0.2 else (ORANGE if p > 0.1 else RED)

def battery(ctx, cx, cy, w, h, level, label=None, color=None, alpha=1.0, cap_scale=1.0):
    """Upright battery icon; level 0..1; capacity box can be shrunk (aging) with cap_scale."""
    x, y = cx - w / 2, cy - h / 2
    rrect(ctx, cx - w * 0.18, y - h * 0.06, w * 0.36, h * 0.08, 12); fill(ctx, INK, alpha)
    rrect(ctx, x, y, w, h, w * 0.16); fill(ctx, INK, alpha)
    pad = w * 0.08
    ix, iy, iw, ih = x + pad, y + pad, w - 2 * pad, h - 2 * pad
    rrect(ctx, ix, iy, iw, ih, w * 0.1); fill(ctx, CARD, alpha)
    if cap_scale < 1:
        lost = ih * (1 - cap_scale)
        rrect(ctx, ix, iy, iw, lost, w * 0.1); fill(ctx, hexc("#E5E7EB"), alpha)
        for k in range(6):
            line(ctx, ix + 10, iy + 10 + k * lost / 6, ix + iw - 10, iy + 10 + k * lost / 6 + 20, hexc("#CBD5E1"), 4, a=alpha)
        iy, ih = iy + lost, ih * cap_scale
    fh = ih * clamp(level)
    if fh > 1:
        rrect(ctx, ix, iy + ih - fh, iw, fh, w * 0.1); fill(ctx, color or batt_color(level), alpha)
    if label is not None:
        text(ctx, label, cx, cy + h / 2 + 70, w * 0.32, INK, alpha=alpha)

def axes(ctx, x0, y0, w, h, xl, yl, alpha=1.0):
    line(ctx, x0, y0, x0, y0 + h, INK, 5, a=alpha); line(ctx, x0, y0 + h, x0 + w, y0 + h, INK, 5, a=alpha)
    text(ctx, yl, x0 + 10, y0 - 30, 30, MUTED, align="left", bold=False, alpha=alpha)
    text(ctx, xl, x0 + w, y0 + h + 45, 30, MUTED, align="right", bold=False, alpha=alpha)

def ocv(q):
    """Schematic Li-ion voltage vs. state of charge q (1 = full): steeper at the top, gentle slope
    over the middle, steep drop near empty. Illustrative shape only."""
    return 3.3 + 0.75 * q + 0.15 * math.exp(-(1 - q) * 12) - 0.45 * math.exp(-q * 14)

def draw_curve(ctx, x0, y0, w, h, k=1.0, shift=0.0, color=BLUE, width=9, dash=None, alpha=1.0):
    ctx.new_path()
    n = 80
    for i in range(int(n * k) + 1):
        q = 1 - i / n
        v = ocv(q) - shift
        x = x0 + w * i / n
        y = y0 + h - h * (v - 2.7) / (4.3 - 2.7)
        (ctx.move_to if i == 0 else ctx.line_to)(x, y)
    if dash: ctx.set_dash(dash)
    ctx.set_line_width(width); ctx.set_source_rgba(*color[:3], color[3] * alpha); ctx.stroke(); ctx.set_dash([])

def s_hook_fast(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    lvl = 1.0 - 0.10 * prog(t, 0.15, T - 0.1)
    battery(ctx, 300, 640, 260, 520, lvl)
    text(ctx, f"{round(lvl * 100)} %", 300, 1000, 70)
    chip(ctx, "gefühlt: Minuten", 300, 1100, 34, BLUE, CARD)
    battery(ctx, 780, 640, 260, 520, 0.05)
    text(ctx, "5 %", 780, 1000, 70, RED)
    stopwatch(ctx, 300, 260, 70, (t * 1.5) % 1)

def s_hook_slow(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    battery(ctx, 300, 640, 260, 520, 0.90, alpha=0.45)
    text(ctx, "90 %", 300, 1000, 70, alpha=0.45)
    lvl = 0.05 - 0.01 * prog(t, T * 0.4, T)
    battery(ctx, 780, 640, 260, 520, lvl)
    text(ctx, f"{max(4, round(lvl * 100))} %", 780, 1000, 70, RED)
    chip(ctx, "gefühlt: ewig", 780, 1100, 34, RED, CARD)
    stopwatch(ctx, 780, 260, 70, (t * 0.12) % 1, RED)

def s_why(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    battery(ctx, 300, 640, 260, 520, 0.90, alpha=0.4); battery(ctx, 780, 640, 260, 520, 0.04, alpha=0.4)
    k = pop(t, 0.05)
    dot(ctx, 540, 640, 150 * k, PURPLE); text(ctx, "?", 540, 640, 200 * k, CARD)

def s_no_measure(ctx, t, T, shot):
    bg(ctx, BG_GREY)
    battery(ctx, 540, 600, 380, 700, 0.0)
    # unknown energy inside: drifting question marks
    for i in range(9):
        x = 430 + (i % 3) * 110; y = 380 + (i // 3) * 170 + 12 * math.sin(t * 2 + i)
        text(ctx, "?", x, y, 70, mix(LINE, PURPLE, 0.5 + 0.5 * math.sin(t * 3 + i)))
    k = prog(t, 0.3, 0.7)
    card(ctx, 160, 1020, 760, 150, 40, alpha=k)
    text(ctx, "Restenergie: nicht direkt messbar", 540, 1095, 38, INK, alpha=k)

def chip_ic(ctx, x, y, s=1.0, label="Akku-Chip", a=1.0, glow=0.0):
    if glow > 0:
        rrect(ctx, x - 130 * s, y - 100 * s, 260 * s, 200 * s, 34 * s); fill(ctx, YELLOW, glow * 0.6)
    for i in range(5):
        line(ctx, x - 90 * s + i * 45 * s, y - 95 * s, x - 90 * s + i * 45 * s, y + 95 * s, hexc("#9CA3AF"), 8 * s, a=a)
    rrect(ctx, x - 110 * s, y - 75 * s, 220 * s, 150 * s, 20 * s); fill(ctx, INK, a)
    text(ctx, label, x, y, 30 * s, CARD, alpha=a)

def s_chip(ctx, t, T, shot):
    bg(ctx, BG_MINT)
    battery(ctx, 260, 620, 240, 460, 0.62)
    chip_ic(ctx, 760, 620, 1.2, glow=0.5 + 0.5 * math.sin(t * 5))
    for j in range(3):
        ph = ((t * 1.2 + j / 3) % 1.0)
        dot(ctx, 400 + 220 * ph, 620, 12, BLUE, 1 - ph)
    k = pop(t, wt(shot, "schätzt", 0.6) - 0.1)
    chip(ctx, "schätzt", 760, 860, 50, YELLOW, INK, scale=k, alpha=min(1, k))

def s_count(ctx, t, T, shot):
    bg(ctx, BG_MINT)
    battery(ctx, 200, 560, 200, 400, 0.6)
    phone(ctx, 860, 560, 220, 420)
    # wire with flowing charge
    line(ctx, 300, 560, 750, 560, INK, 10)
    for j in range(8):
        ph = ((t * 1.1 + j / 8) % 1.0)
        dot(ctx, 300 + 450 * ph, 560, 11, BLUE)
    tz = wt(shot, "zählt", 0.1)
    kz = prog(t, tz - 0.1, tz + 0.2)
    n = int(1250 + 900 * max(0, t - tz))
    card(ctx, 330, 330, 400, 130, 30, alpha=kz)
    text(ctx, f"−{n:,} mAh".replace(",", "."), 530, 395, 48, BLUE, alpha=kz)
    text(ctx, "gezählt", 530, 300, 30, MUTED, bold=False, alpha=kz)
    ts = wt(shot, "spannung", 0.75)
    ks = prog(t, ts - 0.15, ts + 0.2)
    # voltmeter
    cx, cy, r = 530, 900, 150
    ctx.new_path(); ctx.arc(cx, cy, r, math.pi, 2 * math.pi); ctx.set_line_width(26); ctx.set_source_rgba(*hexc("#E5E7EB")[:3], ks); ctx.stroke()
    ang = math.pi + math.pi * (0.62 + 0.02 * math.sin(t * 6))
    line(ctx, cx, cy, cx + (r - 30) * math.cos(ang), cy + (r - 30) * math.sin(ang), INK, 10, a=ks)
    text(ctx, "3,8 V", cx, cy + 60, 50, INK, alpha=ks)
    text(ctx, "Spannung", cx, cy + 120, 30, MUTED, bold=False, alpha=ks)

CHART = (150, 330, 800, 560)  # x0, y0, w, h

def s_curve(ctx, t, T, shot):
    bg(ctx, BG_LILAC)
    card(ctx, 70, 230, 940, 820, 50)
    x0, y0, w, h = CHART
    axes(ctx, x0, y0, w, h, "Ladung: 100 % → 0 %", "Spannung")
    k = prog(t, 0.1, T * 0.8)
    draw_curve(ctx, x0, y0, w, h, k)
    m = prog(t, T * 0.55, T * 0.9)
    if m > 0:
        rrect(ctx, x0 + w * 0.15, y0 + 40, w * 0.62, h - 80, 24); fill(ctx, YELLOW, 0.25 * m)
        chip(ctx, "ändert sich nur wenig", x0 + w * 0.46, y0 + h - 70, 38, YELLOW, INK, alpha=m)

def s_sag(ctx, t, T, shot):
    bg(ctx, BG_LILAC)
    card(ctx, 70, 230, 940, 820, 50)
    x0, y0, w, h = CHART
    axes(ctx, x0, y0, w, h, "Ladung: 100 % → 0 %", "Spannung")
    draw_curve(ctx, x0, y0, w, h, 1.0, alpha=0.35)
    tk, tl = wt(shot, "kälte", 0.2), wt(shot, "last", 0.6)
    s = 0.12 * prog(t, tk, tk + 0.4) + 0.12 * prog(t, tl, tl + 0.4)
    draw_curve(ctx, x0, y0, w, h, 1.0, shift=s, color=RED, dash=[18, 12])
    chip(ctx, "❄ Kälte".replace("❄ ", ""), 300, 1110 - 20, 40, BLUE, CARD, alpha=prog(t, tk - 0.1, tk + 0.2))
    chip(ctx, "hohe Last", 760, 1090, 40, ORANGE, CARD, alpha=prog(t, tl - 0.1, tl + 0.2))
    # snowflake
    if t > tk - 0.1:
        a = prog(t, tk - 0.1, tk + 0.2)
        for j in range(3):
            ang = j * math.pi / 3 + t
            line(ctx, 300 - 40 * math.cos(ang), 1000 - 40 * math.sin(ang), 300 + 40 * math.cos(ang), 1000 + 40 * math.sin(ang), BLUE, 7, a=a)

def s_correct(ctx, t, T, shot):
    bg(ctx, BG_GREY)
    card(ctx, 110, 280, 860, 780, 50)
    text(ctx, "Schätzung des Chips", 540, 360, 40, MUTED, bold=False)
    tc = wt(shot, "nachkorrigieren", 0.75)
    est = 54 + 2 * math.sin(t * 7) * (1 - prog(t, tc - 0.2, tc))
    est = est - 7 * prog(t, tc - 0.1, tc + 0.3)
    band = 10 * (1 - prog(t, tc - 0.1, tc + 0.3)) + 2
    # scale bar
    x0, x1, y = 180, 900, 620
    rrect(ctx, x0, y - 20, x1 - x0, 40, 20); fill(ctx, BG_GREY)
    bx = x0 + (x1 - x0) * (est - band) / 100; bw = (x1 - x0) * 2 * band / 100
    rrect(ctx, bx, y - 34, bw, 68, 30); fill(ctx, YELLOW, 0.55)
    px = x0 + (x1 - x0) * est / 100
    dot(ctx, px, y, 30, BLUE)
    for v in (0, 50, 100):
        text(ctx, f"{v} %", x0 + (x1 - x0) * v / 100, y + 80, 30, MUTED, bold=False)
    text(ctx, f"{round(est)} %", 540, 830, 96, BLUE)
    if t > tc - 0.1:
        chip(ctx, "korrigiert", 540, 960, 44, ORANGE, CARD, alpha=prog(t, tc - 0.1, tc + 0.2))
    else:
        chip(ctx, "unsicher", 540, 960, 44, YELLOW, INK)

def s_uneven(ctx, t, T, shot):
    bg(ctx, BG_LILAC)
    card(ctx, 70, 230, 940, 820, 50)
    x0, y0, w, h = CHART
    axes(ctx, x0, y0, w, h, "Zeit", "Akkustand")
    k = prog(t, 0.05, T * 0.85)
    # actual energy: smooth, displayed: stepped/uneven (schematic)
    ctx.new_path(); ctx.move_to(x0, y0 + 20)
    ctx.line_to(x0 + w * k, y0 + 20 + (h - 40) * k)
    ctx.set_dash([16, 12]); ctx.set_line_width(7); ctx.set_source_rgba(*MUTED); ctx.stroke(); ctx.set_dash([])
    pts = [(0, 1.0), (0.12, 0.84), (0.3, 0.76), (0.42, 0.74), (0.52, 0.55), (0.7, 0.42), (0.78, 0.40), (0.86, 0.16), (1.0, 0.04)]
    ctx.new_path()
    for i, (px, py) in enumerate(pts):
        if px > k:
            pa = pts[i - 1]; f = (k - pa[0]) / (px - pa[0])
            ctx.line_to(x0 + w * k, y0 + 20 + (h - 40) * (1 - (pa[1] + (py - pa[1]) * f)))
            break
        (ctx.move_to if i == 0 else ctx.line_to)(x0 + w * px, y0 + 20 + (h - 40) * (1 - py))
    ctx.set_line_width(10); ctx.set_source_rgba(*BLUE); ctx.stroke()
    a = prog(t, 0.3, 0.7)
    chip(ctx, "angezeigt", 300, 1110 - 30, 38, BLUE, CARD, alpha=a)
    chip(ctx, "tatsächliche Energie", 720, 1080, 34, MUTED, CARD, alpha=a)
    for lab, tt in (("schneller", wt(shot, "schneller", 0.4)), ("langsamer", wt(shot, "langsamer", 0.75))):
        if t > tt - 0.1:
            chip(ctx, lab, 540, 300 if lab == "schneller" else 380, 40, YELLOW, INK, alpha=prog(t, tt - 0.1, tt + 0.2))

def s_aging(ctx, t, T, shot):
    bg(ctx, BG_GREY)
    k = prog(t, 0.2, 0.9)
    battery(ctx, 300, 620, 260, 520, 1.0, label="neu")
    battery(ctx, 780, 620, 260, 520, 1.0, label="alt", cap_scale=1 - 0.22 * k)
    text(ctx, "100 %", 300, 260, 60, GREEN); text(ctx, "100 %", 780, 260, 60, GREEN)
    te = wt(shot, "energie", 0.8)
    chip(ctx, "weniger Energie", 780, 1100, 42, ORANGE, CARD, alpha=prog(t, te - 0.4, te))

def s_not_longer(ctx, t, T, shot):
    bg(ctx, BG_MINT)
    card(ctx, 70, 380, 940, 520, 50)
    k = prog(t, 0.05, 0.6)
    for i in range(20):
        x = 120 + i * 42
        c = RED if i < 2 else (ORANGE if i < 4 else GREEN)
        rrect(ctx, x, 520, 34, 140, 8); fill(ctx, c, k)
    text(ctx, "0 %", 130, 710, 30, MUTED, bold=False); text(ctx, "100 %", 940, 710, 30, MUTED, bold=False)
    chip(ctx, "1 % = 1 %", 540, 800, 50, INK, CARD, alpha=prog(t, 0.4, 0.8))
    text(ctx, "nicht grundsätzlich länger", 540, 450, 40, INK, alpha=prog(t, 0.3, 0.7))

def usage_icons(ctx, sx, sy, sw, fade):
    labels = [("Videos", PINK), ("Spiele", PURPLE), ("Musik", TEAL), ("Feed", BLUE)]
    for i, (lab, c) in enumerate(labels):
        x = sx + 40 + (i % 2) * (sw / 2 - 20); y = sy + 200 + (i // 2) * 230
        rrect(ctx, x, y, sw / 2 - 60, 190, 30); fill(ctx, c, 1 - 0.75 * fade)
        text(ctx, lab, x + (sw / 2 - 60) / 2, y + 95, 34, CARD)

def s_behaviour(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    sx, sy, sw, sh = phone(ctx, 540, 680, 520, 960)
    lvl = 0.25 - 0.06 * prog(t, 0.0, T)
    usage_icons(ctx, sx, sy, sw, prog(t, T * 0.4, T))
    battery(ctx, sx + sw - 70, sy + 90, 46, 80, lvl)
    text(ctx, f"{round(lvl * 100)} %", sx + sw - 140, sy + 90, 34, batt_color(lvl), align="right")

def s_study(ctx, t, T, shot):
    bg(ctx, BG_LILAC)
    for i in range(18):
        r, c = divmod(i, 6)
        person(ctx, 150 + c * 156, 300 + r * 150, 0.85, mix(INK, PURPLE, (i % 3) / 3), a=prog(t, i * 0.03, 0.3 + i * 0.03))
    chip(ctx, "über 2.000 Nutzer", 540, 170, 44, CARD, INK, alpha=prog(t, 0.1, 0.4))
    t20 = wt(shot, "20", 0.45)
    k = prog(t, t20 - 0.2, t20 + 0.2)
    battery(ctx, 300, 960, 150, 260, 0.2)
    text(ctx, "20 %", 300, 1150, 44, ORANGE, alpha=k)
    ta = wt(shot, "akkuangst", 0.6)
    chip(ctx, "Akku-Angst", 300, 790 - 30, 40, RED, CARD, alpha=prog(t, ta - 0.1, ta + 0.2))
    tv = wt(shot, "videos", 0.85)
    kv = prog(t, tv - 0.3, tv)
    pat = cairo.LinearGradient(610, 860, 910, 1080)
    pat.add_color_stop_rgb(0, *PINK[:3]); pat.add_color_stop_rgb(1, *ORANGE[:3])
    rrect(ctx, 610, 860, 300, 220, 26); ctx.set_source(pat); ctx.fill()
    ctx.new_path(); ctx.move_to(740, 920); ctx.line_to(800, 955); ctx.line_to(740, 990); ctx.close_path(); fill(ctx, CARD)
    text(ctx, "Videos", 760, 1040, 34, CARD)
    if kv > 0:
        cross(ctx, 760, 970, 70 * kv, RED)

def toggle(ctx, x, y, on, c=GREEN):
    rrect(ctx, x - 50, y - 30, 100, 60, 30); fill(ctx, mix(hexc("#C9CED6"), c, on))
    dot(ctx, x - 22 + 44 * on, y, 24, CARD)

def s_saver(ctx, t, T, shot):
    bg(ctx, BG_GREY)
    sx, sy, sw, sh = phone(ctx, 540, 680, 600, 1060, screen=hexc("#F7F8FA"))
    ts = wt(shot, "energiesparmodus", 0.1)
    on = prog(t, ts, ts + 0.3)
    rrect(ctx, sx + 30, sy + 110, sw - 60, 110, 26); fill(ctx, CARD)
    text(ctx, "Energiesparmodus", sx + 60, sy + 165, 34, INK, align="left")
    toggle(ctx, sx + sw - 100, sy + 165, on, ORANGE)
    rows = [("Helligkeit", wt(shot, "dimmt", 0.3)), ("Hintergrund-Aktual.", wt(shot, "hintergrundaktualisierungen", 0.55)), ("5G", wt(shot, "5g", 0.85))]
    for i, (lab, t0) in enumerate(rows):
        y = sy + 290 + i * 170
        rrect(ctx, sx + 30, y, sw - 60, 140, 26); fill(ctx, CARD)
        k = prog(t, t0 - 0.1, t0 + 0.3)
        text(ctx, lab, sx + 60, y + 50, 32, INK, align="left")
        if i == 0:
            rrect(ctx, sx + 60, y + 90, sw - 180, 14, 7); fill(ctx, LINE)
            rrect(ctx, sx + 60, y + 90, (sw - 180) * (0.85 - 0.45 * k), 14, 7); fill(ctx, BLUE)
            dot(ctx, sx + 60 + (sw - 180) * (0.85 - 0.45 * k), y + 97, 18, CARD); ring(ctx, sx + 60 + (sw - 180) * (0.85 - 0.45 * k), y + 97, 18, BLUE, 4)
        elif i == 1:
            toggle(ctx, sx + sw - 100, y + 70, 1 - k)
        else:
            text(ctx, "5G" if k < 0.5 else "4G", sx + sw - 100, y + 70, 44, BLUE if k < 0.5 else MUTED)
    # power meter
    p = 1 - 0.45 * prog(t, rows[0][1], rows[2][1] + 0.3)
    text(ctx, "Verbrauch", sx + 60, sy + sh - 150, 32, MUTED, align="left", bold=False)
    rrect(ctx, sx + 60, sy + sh - 110, sw - 120, 40, 20); fill(ctx, LINE)
    rrect(ctx, sx + 60, sy + sh - 110, (sw - 120) * p, 40, 20); fill(ctx, mix(GREEN, RED, p - 0.4))

def s_per_percent(ctx, t, T, shot):
    bg(ctx, BG_MINT)
    card(ctx, 90, 330, 900, 720, 50)
    k = prog(t, 0.2, T * 0.8)
    text(ctx, "Zeit pro Prozent", 540, 410, 40, MUTED, bold=False)
    for i, (lab, w, c) in enumerate((("normal", 300, BLUE), ("Sparmodus", 300 + 330 * k, GREEN))):
        y = 520 + i * 200
        text(ctx, lab, 140, y, 38, INK, align="left")
        rrect(ctx, 140, y + 40, w, 70, 35); fill(ctx, c)
    chip(ctx, "länger", 540, 960, 50, YELLOW, INK, alpha=prog(t, wt(shot, "länger", 0.8) - 0.2, wt(shot, "länger", 0.8) + 0.1))
    text(ctx, "schematisch", 860, 1010, 26, MUTED, bold=False)

def s_shutdown(ctx, t, T, shot):
    bg(ctx, hexc("#EEF6FF"))
    for i in range(26):  # snowfall
        x = (i * 137) % 1080; y = ((i * 251) + t * 180) % 1300
        dot(ctx, x, y, 6 + (i % 3) * 3, CARD); ring(ctx, x, y, 6 + (i % 3) * 3, hexc("#BFDBFE"), 2)
    tp = wt(shot, "plötzlich", 0.8)
    off = prog(t, tp - 0.05, tp + 0.15)
    sx, sy, sw, sh = phone(ctx, 540, 660, 480, 900, screen=mix(CARD, INK, off))
    if off < 0.5:
        battery(ctx, 540, 600, 140, 260, 0.08)
        text(ctx, "8 %", 540, 800, 60, RED)
    else:
        ring(ctx, 540, 640, 60, MUTED, 10)
        line(ctx, 540, 560, 540, 630, MUTED, 10)
    tk = wt(shot, "kälte", 0.3)
    chip(ctx, "Kälte", 330, 1180 - 30, 40, BLUE, CARD, alpha=prog(t, tk - 0.1, tk + 0.2))
    ta = wt(shot, "altem", 0.4)
    chip(ctx, "alter Akku", 750, 1150, 40, ORANGE, CARD, alpha=prog(t, ta - 0.1, ta + 0.2))

def s_makers(ctx, t, T, shot):
    bg(ctx, BG_GREY)
    for i, (lab, c, bend) in enumerate((("A", BLUE, 0.0), ("B", PURPLE, 0.25), ("C", TEAL, -0.2))):
        k = prog(t, 0.05 + i * 0.25, 0.45 + i * 0.25)
        x = 70 + i * 320
        card(ctx, x, 380, 300, 520, 34, alpha=k)
        text(ctx, f"Handy {lab}", x + 150, 440, 34, INK, alpha=k)
        ctx.new_path()
        for j in range(41):
            q = j / 40
            yv = q + bend * math.sin(q * math.pi)
            px, py = x + 30 + 240 * q, 820 - 300 * (1 - yv)
            (ctx.move_to if j == 0 else ctx.line_to)(px, py)
        ctx.set_line_width(8); ctx.set_source_rgba(*c[:3], k); ctx.stroke()
    chip(ctx, "je nach Hersteller", 540, 1020, 46, CARD, INK, alpha=prog(t, wt(shot, "hersteller", 0.7) - 0.3, wt(shot, "hersteller", 0.7)))

def s_question(ctx, t, T, shot):
    bg(ctx, BG_BLUE)
    sx, sy, sw, sh = phone(ctx, 540, 680, 520, 980)
    battery(ctx, 540, 520, 180, 320, 0.01)
    text(ctx, "1 %", 540, 740, 80, RED)
    for i, (s, f) in enumerate((("Bei mir hält er ewig!", 0.25), ("Meiner geht sofort aus …", 0.55))):
        k = pop(t, f * T)
        if k <= 0:
            continue
        y = sy + sh - 260 + i * 120
        ctx.save(); ctx.translate(sx + 40, y); ctx.scale(max(k, 0.01), max(k, 0.01))
        w = min(sw - 80, text_w(ctx, s, 30) + 60)
        rrect(ctx, 0, -42, w, 84, 28); fill(ctx, BG_GREY)
        text(ctx, s, 30, 0, 30, INK, align="left", bold=False)
        ctx.restore()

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
