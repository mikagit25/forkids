"""Number Planes — the Number Cars engine in the sky (original code-drawn planes for Happy Bear Kids).

Ten little planes fly in one by one; plane N slows down in front of us, N fruit friends hop into its open cabin and
are counted aloud, then it zooms off. Then the whole squadron flies over the hills, passes by while we count the planes,
and Happy Bear waves bye-bye from the airfield. Own plane designs, own colours, own music.
"""
from __future__ import annotations

import math

import cairo
import numpy as np

from . import cars as C
from .cars import BED_X0, BED_X1, WALL, W, H, FPS, Renderer as CarRenderer, finalize, passby_beat  # noqa: F401
from .train import FRUITS, NUM_WORDS, WAGON_COLORS, _rrect, _wheel, _hills

KINDS = ("prop", "seaplane", "stunt")
BASE = 760                                  # fuselage bottom on screen


def lines(fruits: list[str]) -> dict[str, str]:
    d = C.lines(fruits)
    d.update({"hello": "Zoom zoom! Here come the Number Planes!", "beep": "Zoom!", "go": "Up, up and away!",
              "vroom": "Zoom zoom!", "cars": "Let's count the planes!", "bye": "Bye bye, Number Planes!"})
    for i, w in enumerate(NUM_WORDS, start=1):
        d[f"car{i}"] = f"Plane number {w}!"
    return d


def build_plan(seed: int, beat_s: float):
    return C.build_plan(seed, beat_s, label="PLANE", kinds_list=KINDS)


def _grad(y0, y1, c):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *[min(1, v * 1.2 + 0.1) for v in c])
    g.add_color_stop_rgb(0.45, *c)
    g.add_color_stop_rgb(1, *[v * 0.68 for v in c])
    return g


def draw_plane(ctx, X, s, k, kind, prop, glow=0.0, B=BASE):
    c = WAGON_COLORS[k - 1]
    dark = tuple(v * 0.5 for v in c)
    x = lambda v: X + v * s
    y = lambda v: B - v * s
    if glow > 0:                                              # soft halo (no box)
        ctx.save(); ctx.translate(x(-150), y(150)); ctx.scale(900 * s, 260 * s)
        g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        g.add_color_stop_rgba(0, 1, 1, 0.75, 0.5 * glow); g.add_color_stop_rgba(1, 1, 1, 0.75, 0)
        ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.set_source(g); ctx.fill(); ctx.restore()
    # tail fin (behind the body)
    ctx.new_path()
    ctx.move_to(x(-900), y(230))
    ctx.line_to(x(-950), y(470))
    ctx.curve_to(x(-940), y(495), x(-880), y(495), x(-860), y(470))
    ctx.line_to(x(-700), y(230))
    ctx.close_path()
    ctx.set_source(_grad(y(495), y(230), c))
    ctx.fill()
    if kind == "stunt":                                       # star on the fin
        ctx.save(); ctx.translate(x(-880), y(390)); ctx.scale(s, s)
        ctx.move_to(0, -38)
        for i in range(1, 10):
            r = 38 if i % 2 == 0 else 16
            a = -math.pi / 2 + i * math.pi / 5
            ctx.line_to(r * math.cos(a), r * math.sin(a))
        ctx.close_path(); ctx.set_source_rgb(1, 1, 1); ctx.fill(); ctx.restore()
    # landing gear / floats (under the body)
    ctx.set_source_rgb(0.25, 0.25, 0.3)
    ctx.set_line_width(12 * s)
    if kind == "seaplane":
        for sx in (-250, 200):
            ctx.move_to(x(sx), y(20)); ctx.line_to(x(sx - 30), y(-70)); ctx.stroke()
        ctx.new_path()
        ctx.move_to(x(-520), y(-70))
        ctx.line_to(x(330), y(-70))
        ctx.curve_to(x(420), y(-70), x(440), y(-110), x(420), y(-125))
        ctx.line_to(x(-500), y(-125))
        ctx.curve_to(x(-540), y(-125), x(-540), y(-70), x(-520), y(-70))
        ctx.close_path()
        ctx.set_source(_grad(y(-70), y(-125), (0.92, 0.92, 0.95)))
        ctx.fill()
    else:
        for sx in (-200, 240):
            ctx.move_to(x(sx), y(10)); ctx.line_to(x(sx), y(-60)); ctx.stroke()
            _wheel(ctx, x(sx), y(-70), 34 * s, prop * 0.05)
    # fuselage: open cabin rim at WALL, cockpit hump, round nose, tail cone
    ctx.new_path()
    ctx.move_to(x(-700), y(WALL))
    ctx.line_to(x(110), y(WALL))
    ctx.curve_to(x(150), y(WALL + 70), x(230), y(WALL + 95), x(300), y(WALL + 80))   # cockpit canopy line
    ctx.curve_to(x(420), y(WALL + 40), x(560), y(WALL - 10), x(620), y(170))          # nose top
    ctx.curve_to(x(660), y(120), x(650), y(40), x(600), y(15))                         # round nose
    ctx.curve_to(x(400), y(-5), x(-500), y(-5), x(-700), y(40))                        # belly
    ctx.curve_to(x(-820), y(80), x(-900), y(170), x(-920), y(215))                     # tail cone underside
    ctx.curve_to(x(-925), y(235), x(-880), y(WALL + 5), x(-700), y(WALL))
    ctx.close_path()
    ctx.set_source(_grad(y(WALL + 95), y(0), c))
    ctx.fill_preserve()
    ctx.set_source_rgba(*dark, 0.8)
    ctx.set_line_width(4 * s)
    ctx.stroke()
    # canopy glass
    ctx.new_path()
    ctx.move_to(x(130), y(WALL + 8))
    ctx.curve_to(x(160), y(WALL + 62), x(230), y(WALL + 82), x(290), y(WALL + 70))
    ctx.line_to(x(300), y(WALL + 8))
    ctx.close_path()
    g = cairo.LinearGradient(x(130), y(WALL + 80), x(300), y(WALL))
    g.add_color_stop_rgb(0, 0.70, 0.90, 1.0)
    g.add_color_stop_rgb(1, 0.38, 0.66, 0.92)
    ctx.set_source(g)
    ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.7)
    ctx.move_to(x(175), y(WALL + 20)); ctx.line_to(x(205), y(WALL + 62)); ctx.line_to(x(225), y(WALL + 64))
    ctx.line_to(x(195), y(WALL + 20)); ctx.close_path(); ctx.fill()
    # rim highlight + side stripe(s)
    ctx.set_source_rgba(1, 1, 1, 0.38)
    _rrect(ctx, x(-690), y(WALL - 8), (BED_X1 - BED_X0) * s, 14 * s, 7 * s)
    ctx.fill()
    stripe = (1, 1, 1) if kind == "stunt" else tuple(min(1, v * 1.25 + 0.15) for v in c)
    ctx.set_source_rgba(*stripe, 0.85)
    ctx.rectangle(x(-880), y(150), 1480 * s, 20 * s)
    ctx.fill()
    if kind == "stunt":
        ctx.rectangle(x(-860), y(118), 1440 * s, 10 * s)
        ctx.fill()
    # portholes along the cabin wall
    for px in range(-620, 60, 130):
        ctx.arc(x(px), y(95), 26 * s, 0, 2 * math.pi)
        ctx.set_source_rgb(0.95, 0.97, 1.0)
        ctx.fill_preserve()
        ctx.set_source_rgba(*dark, 0.8)
        ctx.set_line_width(5 * s)
        ctx.stroke()
    # tail plane (in front of the cone)
    ctx.new_path()
    ctx.save(); ctx.translate(x(-820), y(205)); ctx.scale(150 * s, 24 * s)
    ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.set_source(_grad(y(229), y(181), c))
    ctx.fill()
    # number disc behind the cockpit
    bx, by = x(430), y(120)
    ctx.arc(bx, by, 64 * s, 0, 2 * math.pi)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size((92 if k < 10 else 76) * s)
    e = ctx.text_extents(str(k))
    ctx.move_to(bx - e.width / 2 - e.x_bearing, by - e.height / 2 - e.y_bearing)
    ctx.set_source_rgb(*[v * 0.8 for v in c])
    ctx.show_text(str(k))
    # main wing (low, in front)
    ctx.new_path()
    _rrect(ctx, x(-420), y(78), 720 * s, 50 * s, 24 * s)
    ctx.set_source(_grad(y(78), y(28), tuple(min(1, v * 1.08) for v in c)))
    ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.45)
    _rrect(ctx, x(-400), y(74), 680 * s, 10 * s, 5 * s)
    ctx.fill()
    # propeller: spinning disc + blade
    hx, hy = x(668), y(95)
    ctx.save(); ctx.translate(hx, hy); ctx.scale(22 * s, 175 * s)
    ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(0.85, 0.88, 0.95, 0.35)
    ctx.fill()
    L = 175 * s * math.cos(prop)
    ctx.set_source_rgb(0.22, 0.22, 0.28)
    ctx.set_line_width(20 * s)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(hx, hy - L); ctx.line_to(hx, hy + L); ctx.stroke()
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.new_path()
    ctx.save(); ctx.translate(hx - 6 * s, hy); ctx.scale(34 * s, 40 * s)
    ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(0.98, 0.80, 0.2)
    ctx.fill()


def draw_wind(ctx, X, s, t, speed):
    """Speed lines behind the plane when it moves."""
    if speed < 30:
        return
    a = min(1.0, speed / 900)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, (dy, ln) in enumerate(((60, 260), (150, 340), (260, 220))):
        ph = (t * 2.2 + i * 0.37) % 1.0
        x0 = X - (960 + 80 * ph) * s
        ctx.set_source_rgba(1, 1, 1, 0.75 * a * (1 - ph))
        ctx.set_line_width(8 * s)
        ctx.move_to(x0, BASE - dy * s)
        ctx.line_to(x0 - ln * s, BASE - dy * s)
        ctx.stroke()
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)


class Renderer(CarRenderer):
    BASE = BASE
    BEAR_INTRO = (W / 2, 1050, 330)          # standing on the airfield
    BEAR_FINAL = (W - 290, 1060, 300)

    def __init__(self, P, bmap, seed):
        super().__init__(P, bmap, seed)
        sc = self.sc                         # sky scenery: ground far below, more clouds
        sc.far = sc._strip(_hills(seed, sc.L, 985, 22, 3), (0.55, 0.78, 0.55), (0.48, 0.70, 0.50))
        sc.near = sc._strip(_hills(seed + 1, sc.L, 1035, 14, 4), (0.36, 0.72, 0.30), (0.28, 0.62, 0.25))
        rnd = np.random.default_rng(seed)
        self.clouds = [(rnd.uniform(0, sc.L), rnd.uniform(60, 900), rnd.uniform(0.6, 1.6), rnd.uniform(0.15, 0.6))
                       for _ in range(34)]

    def backdrop(self, ctx, cam, s, t):
        L = self.sc.L
        for x0, y0, sz, par in sorted(self.clouds, key=lambda c: c[3]):
            X = (x0 - cam * par * s - t * 40 * par) % L - 400
            if -400 < X < W + 400:
                ctx.set_source_rgba(1, 1, 1, 0.55 + 0.4 * par)
                for dx, dy, r in ((0, 0, 48), (50, -18, 58), (105, 0, 46), (52, 14, 50)):
                    ctx.arc(X + dx * sz, y0 + dy * sz, r * sz, 0, 2 * math.pi)
                    ctx.fill()

    def yoff(self, k, t, speed):
        return 16 * math.sin(2 * math.pi * (t / 2.6 + k * 0.37))

    def draw_back(self, ctx, xc, s, k):
        c = WAGON_COLORS[k - 1]
        _rrect(ctx, xc + (BED_X0 + 14) * s, BASE - (WALL + 16) * s, (BED_X1 - BED_X0 - 10) * s, 44 * s, 10 * s)
        ctx.set_source_rgb(*[v * 0.55 for v in c])
        ctx.fill()

    def draw_vehicle(self, ctx, xc, s, k, kind, wx, glow, speed, t):
        draw_wind(ctx, xc, s, t, speed)
        draw_plane(ctx, xc, s, k, kind, t * 31.0 + k, glow)
