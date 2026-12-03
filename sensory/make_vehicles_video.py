"""Helper Trucks — vehicles for toddlers (Happy Bear Kids EN): code-drawn trucks driven by our fruit friends.

Each truck drives in, says hello with its own sound, does its job (ladder + water, flashing lights, bin lift,
ice-cream cones, scoop, spinning drum…) and drives away; at the end all of them parade past.

    cd /opt/kids_channel/sensory
    python3 make_vehicles_video.py --preview 5,20,40      # stills -> output/pilots/vehicles_preview/
    python3 make_vehicles_video.py --queue-dir ../output/pilots
"""
from __future__ import annotations

import argparse
import datetime
import math
import multiprocessing as mp
import random
import subprocess
import sys
from pathlib import Path

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sensory"))
from sensory import music as M                                   # noqa: E402
from sensory import voice as V                                   # noqa: E402
from sensory.characters import CHARACTERS                        # noqa: E402
from sensory.easing import dance_pose                            # noqa: E402
from sensory.render import compose, beatmap_phase                # noqa: E402
from sensory.style import over, to_array                         # noqa: E402

W, H, FPS = 1920, 1080, 30
ROAD_Y = 900
FONT = ROOT / "assets" / "fonts" / "BebasNeue-Regular.ttf"
GENRE = "march"
IN_B, ACT_B, OUT_B = 6, 28, 6          # beats: drive in, do the job, drive away

# kind: (name, colour, length, body height, driver fruit, line for the job, sound)
TRUCKS = {
    "fire":      ("fire truck", (0.90, 0.16, 0.16), 980, 250, "tomato", "The fire truck sprays water! Whoosh!", "siren2"),
    "ambulance": ("ambulance", (0.96, 0.96, 0.98), 860, 280, "berry", "The ambulance flashes its lights! Nee naw!", "wail"),
    "police":    ("police car", (0.18, 0.36, 0.88), 760, 215, "blueberry", "The police car's lights go blink, blink, blink!", "siren2"),
    "bus":       ("school bus", (1.00, 0.80, 0.10), 1060, 290, "banana", "The school bus picks up friends! Hop on!", "horn"),
    "garbage":   ("garbage truck", (0.20, 0.66, 0.32), 960, 270, "pear", "The garbage truck lifts the bin! Clank!", "clank"),
    "icecream":  ("ice cream truck", (1.00, 0.62, 0.80), 880, 280, "plum", "Ice cream! Yummy, yummy!", "jingle"),
    "tractor":   ("tractor", (0.20, 0.62, 0.22), 640, 220, "carrot", "The tractor goes chug, chug, chug!", "chug"),
    "digger":    ("digger", (1.00, 0.74, 0.10), 820, 210, "lemon", "The digger scoops the sand! Scoop!", "whirr"),
    "mixer":     ("cement mixer", (1.00, 0.50, 0.12), 940, 240, "orange", "The cement mixer spins round and round!", "rumble"),
    "tow":       ("tow truck", (0.25, 0.70, 0.90), 860, 220, "apple", "The tow truck lifts the hook! Up it goes!", "horn"),
}


def plan(seed):
    rnd = random.Random(seed)
    order = list(TRUCKS)
    rnd.shuffle(order)
    b = 8.0
    segs = []
    for k in order:
        segs.append((k, b))
        b += IN_B + ACT_B + OUT_B + 2
    parade = b
    total_beats = parade + 40
    return order, segs, parade, total_beats


# ─────────────────────────────── drawing ────────────────────────────────────
def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def shade(ctx, color, y0, y1):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *[min(1, c * 1.15 + 0.08) for c in color])
    g.add_color_stop_rgb(0.6, *color)
    g.add_color_stop_rgb(1, *[c * 0.7 for c in color])
    ctx.set_source(g)


def wheel(ctx, x, y, r, ang):
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source_rgb(0.10, 0.10, 0.14)
    ctx.fill()
    ctx.arc(x, y, r * 0.55, 0, 2 * math.pi)
    ctx.set_source_rgb(0.80, 0.82, 0.88)
    ctx.fill()
    ctx.set_source_rgb(0.45, 0.47, 0.55)
    for i in range(5):
        a = ang + i * 2 * math.pi / 5
        ctx.arc(x + math.cos(a) * r * 0.32, y + math.sin(a) * r * 0.32, r * 0.08, 0, 2 * math.pi)
        ctx.fill()


def geometry(kind, X):
    """Truck facing right, front bumper at screen x = X. Returns key rectangles."""
    name, col, L, Hb, *_ = TRUCKS[kind]
    x0 = X - L
    base = ROAD_Y - 52
    cab_w = 250 if kind not in ("police", "bus", "ambulance", "icecream") else 0
    g = dict(x0=x0, X=X, base=base, top=base - Hb, L=L, col=col)
    if kind == "tractor":
        g["win"] = (X - 330, base - Hb - 120, 170, 130)
        g["wheels"] = [(X - 420, 118), (X - 90, 62)]
    elif kind == "digger":
        g["win"] = (X - 330, base - Hb - 30, 160, 120)
        g["wheels"] = [(x0 + 120, 50), (x0 + 260, 50), (x0 + 400, 50), (x0 + 540, 50), (X - 150, 50)]
    elif cab_w:
        g["win"] = (X - 200, base - Hb + 30, 140, 110)
        g["wheels"] = [(x0 + 150, 58), (x0 + 300, 58), (X - 150, 58)]
    else:
        g["win"] = (X - 210, base - Hb + 35, 160, 105)
        g["wheels"] = [(x0 + 170, 56), (X - 170, 56)]
    g["cab_w"] = cab_w
    return g


def draw_truck_back(ctx, kind, g):
    x, y, w, h = g["win"]
    ctx.set_source_rgb(0.80, 0.92, 1.0)
    rrect(ctx, x, y, w, h, 20)
    ctx.fill()
    if kind == "bus":                                       # passenger windows (friends sit there)
        for i in range(5):
            rrect(ctx, g["x0"] + 60 + i * 150, g["top"] + 35, 120, 100, 16)
            ctx.fill()


def draw_truck(ctx, kind, g, t, act, ang):
    """Body with window holes, then the job-specific parts. act = 0..1 progress of the job (or -1)."""
    col, x0, X, base, top, L = g["col"], g["x0"], g["X"], g["base"], g["top"], g["L"]
    wx, wy, ww, wh = g["win"]
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    if kind == "tractor":
        rrect(ctx, X - 360, base - g["top"] + top - 140 + 0, 230, 150 + 0, 18)   # cab frame
        ctx.new_path()
        rrect(ctx, X - 360, top - 140, 230, 170, 18)
        rrect(ctx, wx, wy, ww, wh, 16)
        shade(ctx, col, top - 140, top + 30)
        ctx.fill()
        rrect(ctx, x0 + 60, top + 20, L - 60, base - top - 20, 26)         # hood/body
        shade(ctx, col, top, base)
        ctx.fill()
        ctx.set_source_rgb(0.2, 0.2, 0.25)                                 # exhaust pipe
        ctx.rectangle(X - 120, top - 70, 22, 90)
        ctx.fill()
    else:
        body_top = top
        rrect(ctx, x0, body_top, L, base - body_top, 28)
        rrect(ctx, wx, wy, ww, wh, 20)
        if kind == "bus":
            for i in range(5):
                rrect(ctx, x0 + 60 + i * 150, top + 35, 120, 100, 16)
        shade(ctx, col, top, base)
        ctx.fill()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    # stripes / decorations
    if kind == "ambulance":
        ctx.set_source_rgb(0.9, 0.15, 0.15)
        ctx.rectangle(x0 + 10, base - 110, L - 20, 26)
        ctx.fill()
        cx, cy = x0 + L * 0.38, top + 100                                  # red cross
        ctx.rectangle(cx - 16, cy - 50, 32, 100)
        ctx.rectangle(cx - 50, cy - 16, 100, 32)
        ctx.fill()
    if kind == "police":
        ctx.set_source_rgb(1, 1, 1)
        ctx.rectangle(x0 + 10, base - 62, L - 20, 26)
        ctx.fill()
    if kind == "bus":
        ctx.set_source_rgb(0.1, 0.1, 0.12)
        ctx.rectangle(x0 + 10, base - 70, L - 20, 14)
        ctx.fill()
    if kind == "icecream":                                     # a big cone sign on the roof
        ctx.set_source_rgb(0.85, 0.6, 0.3)
        ctx.move_to(x0 + L * 0.42 - 40, top - 10)
        ctx.line_to(x0 + L * 0.42 + 40, top - 10)
        ctx.line_to(x0 + L * 0.42, top + 60)
        ctx.close_path()
        ctx.fill()
        for i, c in enumerate(((1, 0.75, 0.85), (0.75, 0.95, 0.8), (1, 0.95, 0.7))):
            ctx.arc(x0 + L * 0.42 - 25 + 25 * i, top - 40 - 22 * (i % 2), 34, 0, 2 * math.pi)
            ctx.set_source_rgb(*c)
            ctx.fill()
    # lights on the roof
    if kind in ("fire", "ambulance", "police"):
        on = act >= 0 and int(t * 6) % 2 == 0
        for i, c in enumerate(((1, 0.15, 0.15), (0.2, 0.45, 1.0))):
            lit = on if i == 0 else (act >= 0 and not on)
            lx = X - 230 + i * 70
            rrect(ctx, lx, top - 34, 60, 34, 10)
            ctx.set_source_rgb(*[min(1, v + (0.35 if lit else -0.1)) for v in c])
            ctx.fill()
            if lit:
                g_ = cairo.RadialGradient(lx + 30, top - 18, 5, lx + 30, top - 18, 150)
                g_.add_color_stop_rgba(0, *c, 0.6)
                g_.add_color_stop_rgba(1, *c, 0)
                ctx.set_source(g_)
                ctx.arc(lx + 30, top - 18, 150, 0, 2 * math.pi)
                ctx.fill()
    # headlight + bumper
    ctx.set_source_rgb(1, 0.95, 0.6)
    ctx.arc(X - 18, base - 60, 16, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgb(0.25, 0.25, 0.3)
    rrect(ctx, X - 40, base - 22, 52, 22, 8)
    ctx.fill()
    rrect(ctx, x0 - 10, base - 22, 52, 22, 8)
    ctx.fill()
    for wxp, r in g["wheels"]:
        wheel(ctx, wxp, ROAD_Y - r, r, ang)
    _job(ctx, kind, g, t, act)


def _job(ctx, kind, g, t, act):
    x0, X, top, base, L = g["x0"], g["X"], g["top"], g["base"], g["L"]
    a = max(0.0, act)
    if kind == "fire":
        lift = min(1.0, a * 3) if act >= 0 else 0.0
        ang = -math.radians(5 + 28 * lift)
        px, py = x0 + 120, top - 10
        ctx.save()
        ctx.translate(px, py)
        ctx.rotate(ang)
        ctx.set_source_rgb(0.85, 0.85, 0.9)
        ctx.rectangle(0, -14, 620, 12)
        ctx.rectangle(0, 8, 620, 12)
        ctx.fill()
        for i in range(12):
            ctx.rectangle(20 + i * 50, -6, 8, 18)
        ctx.fill()
        tip = (620, 0)
        ctx.restore()
        if 0.3 < a < 0.95:                                       # water arc from the ladder tip
            tx = px + math.cos(ang) * 620
            ty = py + math.sin(ang) * 620
            for i in range(40):
                u = (i / 40 + t * 1.5) % 1.0
                x = tx + u * 520
                y = ty - 80 * math.sin(math.pi * u * 0.8) + 300 * u * u
                ctx.arc(x, y, 15 + 12 * u, 0, 2 * math.pi)
                ctx.set_source_rgba(0.30, 0.65, 1.0, 0.95 * (1 - u * 0.4))
                ctx.fill()
    elif kind == "garbage":
        u = math.sin(math.pi * min(1.0, a * 1.6)) if act >= 0 else 0.0  # bin goes up and back down
        bx, by = x0 - 120 + 60 * u, base - 140 - 260 * u
        ctx.save()
        ctx.translate(bx + 50, by + 60)
        ctx.rotate(-2.2 * u)
        rrect(ctx, -50, -60, 100, 120, 10)
        ctx.set_source_rgb(0.15, 0.45, 0.85)
        ctx.fill()
        ctx.restore()
        if 0.25 < a < 0.6:
            for i in range(6):
                ctx.arc(x0 + 30 + 20 * i, top + 10 + 40 * ((t * 3 + i * 0.3) % 1), 12, 0, 2 * math.pi)
                ctx.set_source_rgb(0.5 + 0.08 * i, 0.4, 0.3)
                ctx.fill()
    elif kind == "icecream" and act >= 0:
        for i in range(5):                                       # cones pop up and float
            u = (a * 2.5 - i * 0.25)
            if u <= 0:
                continue
            cx = x0 + 120 + i * 140
            cy = top - 40 - 120 * min(1, u) - 12 * math.sin(t * 3 + i)
            ctx.set_source_rgb(0.85, 0.6, 0.3)
            ctx.move_to(cx - 40, cy)
            ctx.line_to(cx + 40, cy)
            ctx.line_to(cx, cy + 105)
            ctx.close_path()
            ctx.fill()
            ctx.arc(cx, cy - 14, 48, 0, 2 * math.pi)
            ctx.set_source_rgb(*((1, 0.7, 0.8), (0.7, 0.9, 0.75), (1, 0.95, 0.75), (0.8, 0.7, 1), (1, 0.8, 0.6))[i])
            ctx.fill()
    elif kind == "digger":
        u = 0.5 + 0.5 * math.sin(2 * math.pi * a * 3 - math.pi / 2) if act >= 0 else 0.3
        sx, sy = X - 120, top - 10
        a1 = -math.radians(35 + 30 * u)
        ex, ey = sx + math.cos(a1) * 300, sy + math.sin(a1) * 300
        a2 = math.radians(40 + 70 * u)
        bx, by = ex + math.cos(a2) * 260, ey + math.sin(a2) * 260
        ctx.set_source_rgb(*[c * 0.85 for c in g["col"]])
        ctx.set_line_width(44)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(sx, sy)
        ctx.line_to(ex, ey)
        ctx.line_to(bx, by)
        ctx.stroke()
        ctx.set_source_rgb(0.3, 0.3, 0.35)
        ctx.arc(bx + 20, by + 20, 55, -0.3, math.pi * 0.9)
        ctx.close_path()
        ctx.fill()
        ctx.set_source_rgb(0.85, 0.7, 0.45)                       # sand pile in front
        ctx.arc(X + 330, ROAD_Y, 150, math.pi, 2 * math.pi)
        ctx.fill()
    elif kind == "mixer":
        cx, cy = x0 + 340, top - 50
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(1.0, 0.62)
        ctx.arc(0, 0, 260, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgb(0.85, 0.85, 0.88)
        ctx.fill()
        rot = (t * 2.0 if act >= 0 else t * 0.5)
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(1.0, 0.62)
        ctx.arc(0, 0, 255, 0, 2 * math.pi)
        ctx.restore()
        ctx.clip()
        ctx.set_source_rgb(1.0, 0.5, 0.12)
        ctx.set_line_width(24)
        for i in range(3):
            ph = (rot + i / 3) % 1.0
            x = cx - 240 + 480 * ph
            ctx.move_to(x - 60, cy - 140)
            ctx.line_to(x + 60, cy + 140)
        ctx.stroke()
        ctx.reset_clip()
    elif kind == "tow":
        u = min(1.0, a * 2) if act >= 0 else 0.0
        bx, by = x0 + 40, top - 30
        ex, ey = bx - 160, by - 120 * u - 40
        ctx.set_source_rgb(0.3, 0.3, 0.35)
        ctx.set_line_width(26)
        ctx.move_to(bx + 120, top)
        ctx.line_to(ex, ey)
        ctx.stroke()
        ctx.set_line_width(5)
        ctx.move_to(ex, ey)
        ctx.line_to(ex, ey + 150 - 60 * u)
        ctx.stroke()
        ctx.arc(ex, ey + 165 - 60 * u, 18, 0, math.pi)
        ctx.stroke()
    elif kind == "tractor" and act >= 0:
        for i in range(6):                                        # exhaust puffs
            ph = (t * 1.2 + i / 6) % 1.0
            ctx.arc(X - 110 - 140 * ph, top - 80 - 160 * ph, 16 + 34 * ph, 0, 2 * math.pi)
            ctx.set_source_rgba(0.9, 0.9, 0.92, 0.7 * (1 - ph))
            ctx.fill()


class Scene:
    def __init__(self, seed):
        rnd = random.Random(seed)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        c = cairo.Context(s)
        g = cairo.LinearGradient(0, 0, 0, ROAD_Y)
        g.add_color_stop_rgb(0, 0.40, 0.70, 1.0)
        g.add_color_stop_rgb(1, 0.82, 0.93, 1.0)
        c.set_source(g)
        c.paint()
        x = -40
        while x < W:                                              # a friendly town skyline
            bw, bh = rnd.uniform(140, 240), rnd.uniform(220, 470)
            col = rnd.choice(((0.98, 0.78, 0.65), (0.75, 0.85, 0.98), (0.98, 0.90, 0.62), (0.80, 0.93, 0.78),
                              (0.95, 0.75, 0.85)))
            c.set_source_rgb(*col)
            rrect(c, x, ROAD_Y - 120 - bh, bw, bh + 40, 14)
            c.fill()
            c.set_source_rgb(1, 1, 1)
            for wy in range(int(ROAD_Y - 90 - bh), int(ROAD_Y - 160), 70):
                for wx in range(int(x + 22), int(x + bw - 40), 52):
                    rrect(c, wx, wy, 30, 38, 6)
                    c.fill()
            x += bw + rnd.uniform(10, 40)
        for i in range(8):                                        # trees
            tx = 90 + i * 250 + rnd.uniform(-30, 30)
            c.set_source_rgb(0.45, 0.30, 0.18)
            c.rectangle(tx - 8, ROAD_Y - 150, 16, 60)
            c.fill()
            c.set_source_rgb(0.25, 0.65, 0.30)
            c.arc(tx, ROAD_Y - 175, 46, 0, 2 * math.pi)
            c.fill()
        c.set_source_rgb(0.78, 0.78, 0.80)                        # pavement
        c.rectangle(0, ROAD_Y - 90, W, 40)
        c.fill()
        c.set_source_rgb(0.30, 0.31, 0.35)                        # road
        c.rectangle(0, ROAD_Y - 50, W, H)
        c.fill()
        c.set_source_rgb(1, 1, 1)
        for x in range(0, W, 160):
            c.rectangle(x, ROAD_Y + 70, 90, 12)
            c.fill()
        c.set_source_rgb(0.35, 0.72, 0.32)
        c.rectangle(0, ROAD_Y + 140, W, H)
        c.fill()
        self.bg = to_array(s)
        self.clouds = [(rnd.uniform(0, W), rnd.uniform(60, 280), rnd.uniform(0.7, 1.3)) for _ in range(6)]


def truck_x(beat, start):
    """Screen x of the front bumper: in from the left, stop at the centre, out to the right."""
    L = 1100
    stop = W / 2 + 480
    b = beat - start
    if b < IN_B:
        u = b / IN_B
        return -L + (stop + L) * (1 - (1 - u) ** 2), (1 - u)
    if b < IN_B + ACT_B:
        return stop, 0.0
    u = (b - IN_B - ACT_B) / OUT_B
    return stop + (W + L + 200 - stop) * u * u, u


class Renderer:
    def __init__(self, seed, bmap):
        self.seed, self.bmap = seed, bmap
        self.order, self.segs, self.parade, self.total_beats = plan(seed)
        self.sc = Scene(seed)
        self.drivers = {k: CHARACTERS[TRUCKS[k][4]](seed=i + 2) for i, k in enumerate(TRUCKS)}
        self.friends = [CHARACTERS[n](seed=20 + i) for i, n in enumerate(("cat", "dog", "rabbit", "panda", "koala"))]

    def frame(self, t):
        bs = self.bmap["beat_s"]
        beat = t / bs
        canvas = self.sc.bg.copy()
        trucks = []                                               # (kind, X, act, travelled)
        for k, start in self.segs:
            if start <= beat < start + IN_B + ACT_B + OUT_B:
                X, _ = truck_x(beat, start)
                b = beat - start
                act = (b - IN_B) / ACT_B if IN_B <= b < IN_B + ACT_B else -1
                trucks.append((k, X, act, X))
        if beat >= self.parade:                                   # everyone drives past in a row
            pb = beat - self.parade
            v = 260.0 / bs / 2
            for i, k in enumerate(self.order):
                X = -300 + v * pb * bs - i * 1150
                if -1200 < X < W + 1200:
                    trucks.append((k, X, -1, X))
        back = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        bc = cairo.Context(back)
        for x, y, s in self.sc.clouds:
            X = (x + t * 12) % (W + 400) - 200
            bc.set_source_rgba(1, 1, 1, 0.95)
            for dx, dy, r in ((0, 0, 44), (46, -16, 52), (96, 0, 42)):
                bc.arc(X + dx * s, y + dy * s, r * s, 0, 2 * math.pi)
                bc.fill()
        geos = []
        for k, X, act, trav in trucks:
            g = geometry(k, X)
            geos.append((k, g, act, trav))
            draw_truck_back(bc, k, g)
        canvas = over(canvas, to_array(back))
        items = []
        bi, ph = beatmap_phase(self.bmap, t)
        for k, g, act, trav in geos:
            x, y, w, h = g["win"]
            pose = dance_pose(bi, ph, "sway", 0.35)
            items.append((self.drivers[k], x + w / 2, y + h * 0.62, 58, pose))
            if k == "bus" and act >= 0:                           # friends hop on, one by one
                n = min(5, int(act * 7))
                for i in range(n):
                    p2 = dance_pose(bi + i, ph, "bounce", 0.3)
                    items.append((self.friends[i], g["x0"] + 120 + i * 150, g["top"] + 105, 46, p2))
        if items:
            canvas = over(canvas, compose(items, W, H, t, rgba=True))
        front = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        fc = cairo.Context(front)
        for k, g, act, trav in geos:
            draw_truck(fc, k, g, t, act, trav / 60.0)
        # name of the truck while it works
        for k, start in self.segs:
            b = beat - start
            if IN_B <= b < IN_B + ACT_B:
                u = (b - IN_B) / ACT_B
                alpha = min(1.0, u * 8, (1 - u) * 8)
                txt = TRUCKS[k][0].upper()
                fc.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                fc.set_font_size(110)
                e = fc.text_extents(txt)
                fc.move_to(W / 2 - e.width / 2 - e.x_bearing, 150)
                fc.text_path(txt)
                fc.set_source_rgba(1, 1, 1, alpha)
                fc.set_line_width(20)
                fc.stroke_preserve()
                fc.set_source_rgba(*TRUCKS[k][1], alpha) if k != "ambulance" else fc.set_source_rgba(0.9, 0.15, 0.15, alpha)
                fc.fill()
        canvas = over(canvas, to_array(front))
        total = self.total_beats * bs
        fade = min(1.0, t / 0.8, (total - t) / 1.5)
        return (np.clip(canvas[..., :3] * max(0, fade), 0, 1) * 255).astype(np.uint8)


# ─────────────────────────────── sound ──────────────────────────────────────
def sfx(kind, path: Path, sr=44100):
    import soundfile as sf
    rng = np.random.default_rng(3)
    if kind == "siren2":                                          # hi-lo two tone, 4 cycles
        t = np.arange(int(sr * 3.2)) / sr
        f = np.where((t * 1.25) % 1 < 0.5, 740, 554)
        ph = np.cumsum(2 * np.pi * f / sr)
        s = np.sign(np.sin(ph)) * 0.25 + np.sin(ph) * 0.5
    elif kind == "wail":
        t = np.arange(int(sr * 3.0)) / sr
        f = 700 + 350 * np.sin(2 * np.pi * 0.5 * t)
        s = np.sin(np.cumsum(2 * np.pi * f / sr))
    elif kind == "horn":
        t = np.arange(int(sr * 0.9)) / sr
        gate = ((t < 0.25) | ((t > 0.4) & (t < 0.75))).astype(float)
        s = (np.sign(np.sin(2 * np.pi * 392 * t)) * 0.3 + np.sin(2 * np.pi * 494 * t) * 0.5) * gate
    elif kind == "clank":
        t = np.arange(int(sr * 0.8)) / sr
        s = rng.standard_normal(len(t)) * np.exp(-t * 9) + np.sin(2 * np.pi * 180 * t) * np.exp(-t * 6)
    elif kind == "jingle":
        notes = [72, 76, 79, 84, 79, 76, 77, 74, 72]
        s = np.concatenate([M.musicbox(M.hz(n), 0.28, 0.9) for n in notes])
        t = np.arange(len(s)) / sr
    elif kind == "chug":
        t = np.arange(int(sr * 2.4)) / sr
        s = rng.standard_normal(len(t)) * (np.exp(-((t * 4) % 1) * 12)) * 0.6
    elif kind == "whirr":
        t = np.arange(int(sr * 2.0)) / sr
        f = 120 + 80 * t
        s = np.sign(np.sin(np.cumsum(2 * np.pi * f / sr))) * 0.3 * np.minimum(1, (2 - t) * 3)
    else:                                                         # rumble
        t = np.arange(int(sr * 2.4)) / sr
        s = np.sin(2 * np.pi * 70 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t)) + 0.2 * rng.standard_normal(len(t))
    env = np.minimum(1, np.arange(len(s)) / (0.02 * sr)) * np.minimum(1, (len(s) - np.arange(len(s))) / (0.08 * sr))
    s = s * env
    sf.write(str(path), (s / (np.abs(s).max() + 1e-9) * 0.5).astype(np.float32), sr)


def _render(args):
    seed, bmap, a, b, out = args
    R = Renderer(seed, bmap)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(R.frame(f / FPS).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--queue-dir", default=str(ROOT / "output" / "pilots"))
    ap.add_argument("--preview", default=None)
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else int(datetime.datetime.now().timestamp()) % 100000
    q = Path(a.queue_dir)
    work = q / f"_vehicles_work_{seed}"
    work.mkdir(parents=True, exist_ok=True)
    order, segs, parade, total_beats = plan(seed)
    song = M.plan(GENRE, seed, 60)
    music = work / "music.wav"
    bmap = M.render(M.plan(GENRE, seed, total_beats * 60.0 / song.bpm + 4), music)
    total = total_beats * bmap["beat_s"]
    print(f"{len(order)} trucks, {total / 60:.1f} min, {bmap['bpm']:.0f} BPM: {order}")
    if a.preview:
        R = Renderer(seed, bmap)
        d = ROOT / "output" / "pilots" / "vehicles_preview"
        d.mkdir(parents=True, exist_ok=True)
        for s in a.preview.split(","):
            Image.fromarray(R.frame(float(s))).save(d / f"t{float(s):06.1f}.jpg", quality=85)
        for k, st in segs:
            print(f"   {k:10} {st * bmap['beat_s']:6.1f}s")
        return
    stem = f"sensory_vehicles_{GENRE}_{datetime.date.today():%Y%m%d}_{seed}"
    lines = {"intro": "Let's meet the helper trucks!", "parade": "Here they all come! Beep beep!",
             "bye": "Bye bye, trucks! See you next time!"}
    for k, (name, *_rest) in TRUCKS.items():
        lines[f"hello_{k}"] = f"Here comes the {name}!"
        lines[f"job_{k}"] = TRUCKS[k][5]
        lines[f"bye_{k}"] = f"Bye bye, {name}!"
    files = V.ensure(lines, "vehicles")
    bs = bmap["beat_s"]
    cues = [(files["intro"], 1.0 * bs, 1.4)]
    for k, st in segs:
        s_ = work / f"sfx_{TRUCKS[k][6]}.wav"
        if not s_.exists():
            sfx(TRUCKS[k][6], s_)
        cues += [(files[f"hello_{k}"], (st + 1) * bs, 1.5), (s_, (st + IN_B + 1) * bs, 0.8),
                 (files[f"job_{k}"], (st + IN_B + 6) * bs, 1.5), (s_, (st + IN_B + 14) * bs, 0.7),
                 (files[f"hello_{k}"].with_name(f"hello_{k}.wav"), (st + IN_B + 18) * bs, 0.0),
                 (files[f"bye_{k}"], (st + IN_B + ACT_B - 1) * bs, 1.5)]
    cues = [c for c in cues if c[2] > 0]
    cues += [(files["parade"], (parade + 2) * bs, 1.5), (files["bye"], (total_beats - 10) * bs, 1.5)]
    mixwav = work / "mix.wav"
    V.mix(music, cues, total, mixwav, music_vol=0.42)
    n = int(total * FPS)
    cuts = [n * i // a.procs for i in range(a.procs + 1)]
    parts = [work / f"p{i}.mp4" for i in range(a.procs)]
    with mp.Pool(a.procs) as pool:
        pool.map(_render, [(seed, bmap, cuts[i], cuts[i + 1], parts[i]) for i in range(a.procs)])
    (work / "l.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    vid = work / "v.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "l.txt"),
                    "-c", "copy", str(vid)], check=True)
    mp4 = q / f"{stem}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(vid), "-i", str(mixwav), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(mp4)], check=True)
    R = Renderer(seed, bmap)
    k0, st0 = segs[0]
    img = Image.fromarray(R.frame((st0 + IN_B + 10) * bs)).resize((1280, 720))
    dr = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT), 120)
    txt = "HELPER TRUCKS!"
    tw = dr.textlength(txt, font=font)
    for dx in range(-6, 7, 3):
        for dy in range(-6, 7, 3):
            dr.text(((1280 - tw) / 2 + dx, 580 + dy), txt, font=font, fill=(30, 30, 60))
    dr.text(((1280 - tw) / 2, 580), txt, font=font, fill=(255, 225, 60))
    img.save(q / f"thumb_{stem}.png", "PNG", optimize=True)
    names = [TRUCKS[k][0] for k in order]
    desc = f"""🚒 Beep beep! Meet the Helper Trucks! Our fruit friends drive {len(order)} busy vehicles through a happy little town: {", ".join(names)}. Each truck drives in, says hello with its own sound and shows its job — then drives away, and at the end all of them parade past together!

What your little one will see and hear:
• The fire truck raises its ladder and sprays water
• The ambulance and the police car flash their lights (nee naw!)
• The school bus picks up animal friends, the garbage truck lifts the bin
• The ice cream truck plays a jingle, the digger scoops sand, the cement mixer spins round and round
• A friendly voice names every truck and what it does — great for first words

How to watch together:
• Say the truck's name before the voice does
• Make the sounds: beep beep, nee naw, chug chug!
• Ask: what colour is the fire truck?

🎵 Original music and sound effects synthesized by Happy Bear Kids — every sound made in code, © 2026.
🎨 Original trucks, town and characters by Happy Bear Kids. Voice: synthetic (Kokoro TTS).

Subscribe for counting, colours, trains and bedtime videos every week! 🐻💛

#trucksforkids #firetruck #vehiclesfortoddlers #kidsvideo #toddlerlearning #firstwords #happybearkids #schoolbus #digger #beepbeep"""
    import yaml
    meta = {"title": f"Helper Trucks for Toddlers 🚒 Fire Truck, School Bus, Digger & More • Learn Vehicles • {round(total / 60)} Minutes"[:100],
            "description": desc,
            "tags": ["trucks for kids", "vehicles for toddlers", "fire truck", "school bus", "digger", "garbage truck",
                     "ice cream truck", "police car", "ambulance", "learn vehicles", "first words", "happy bear kids",
                     "kids cars", "toddler learning"],
            "video_type": "sensory_vehicles", "language": "en", "is_short": False, "status": "public", "made_for_kids": True,
            "ai_generated": False, "music_source": "procedural", "voice": "Kokoro af_heart (synthetic)", "seed": seed,
            "duration_sec": int(total)}
    (q / f"meta_{stem}.yaml").write_text(yaml.dump(meta, allow_unicode=True, sort_keys=False))
    print(f"✅ {mp4}  {total / 60:.1f} min")


if __name__ == "__main__":
    main()
