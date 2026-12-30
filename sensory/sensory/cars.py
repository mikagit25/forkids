"""Number Cars — original code-drawn counting cars for Happy Bear Kids (same engine as the Number Train).

Ten toy cars of different kinds (pickup, convertible, jeep, little van) drive up one by one; car N stops in front of us,
N fruit friends hop into its open back and are counted aloud, then it beeps and drives off to join the others.
Then the whole convoy drives through the hills, rolls past while we count the cars, stops - Happy Bear waves bye-bye.
Everything is drawn with pycairo: own vehicle designs, own colours, own music (sensory.music).
"""
from __future__ import annotations

import math
import random

import cairo
import numpy as np

from .characters import CHARACTERS
from .easing import dance_pose
from .render import compose
from .style import over, to_array
from .train import (FRUITS, NUM_WORDS, SEAT_R, WAGON_COLORS, Cue, Plan, Scenery, _rrect, _wheel, bounce_in,
                    draw_clouds_trees, ease)

W, H, FPS = 1920, 1080, 30
RECOUNT_STEP = 2      # beats per number when counting together (30.12.2026 owner: counting was too fast)

ROAD_Y = 900                      # where the wheels touch the road (screen, every zoom)
CL = 1400                         # car length (world px at zoom 1)
SP = 1800                         # spacing of cars in the convoy
BED_X0, BED_X1 = -680, 80         # open back (relative to the car centre)
WALL = 236                        # bed wall top above the road
PASS_BEATS = 4
KINDS = ("pickup", "sport", "jeep", "van")


def lines(fruits: list[str]) -> dict[str, str]:
    d = {"hello": "Beep beep! Here come the Number Cars!", "beep": "Beep beep!", "go": "Let's go!",
         "vroom": "Vroom vroom!", "together": "Let's count together!", "cars": "Let's count the cars!",
         "yay": "Hooray! We counted to ten!", "bye": "Bye bye, Number Cars!"}
    for i, w in enumerate(NUM_WORDS, start=1):
        d[f"n{i}"] = w.capitalize() + "!"
        d[f"car{i}"] = f"Car number {w}!"
    for k, f in enumerate(fruits, start=1):
        s, p = FRUITS[f]
        d[f"total_{k}_{f}"] = f"One {s}!" if k == 1 else f"{NUM_WORDS[k - 1].capitalize()} {p}!"
    return d


def build_plan(seed: int, beat_s: float, label: str = "CAR", kinds_list=None) -> Plan:
    rnd = random.Random(seed)
    fruits = rnd.sample(sorted(FRUITS), 10)
    P = Plan(fruits, beat_s)
    KL = kinds_list or KINDS
    kinds = [KL[(i + rnd.randrange(len(KL))) % len(KL)] for i in range(10)]
    for i in range(1, 10):                     # never the same kind twice in a row
        if kinds[i] == kinds[i - 1]:
            kinds[i] = KL[(KL.index(kinds[i]) + 1) % len(KL)]
    P.kinds = kinds
    b = 0.0
    P.segs.append(("intro", b, b + 14, {}))
    P.cues += [Cue(b + 3, "hello")]
    P.whistles.append(b + 1)
    b += 14
    for k in range(1, 11):
        f = fruits[k - 1]
        P.segs.append(("arrive", b, b + 4, {"k": k}))
        b += 4
        P.whistles.append(b - 0.5)                       # beep as it stops
        P.cues.append(Cue(b + 0.5, f"car{k}"))
        P.labels.append((b, b + 2.5, f"{label} {k}", WAGON_COLORS[k - 1]))
        b += 3                                  # "Car number seven!" must finish before "One!"
        for i in range(k):
            P.pops[(k, i)] = b + 1
            P.cues.append(Cue(b + 1, f"n{i + 1}"))
            b += 2
        b += 1
        P.cues.append(Cue(b, f"total_{k}_{f}"))
        P.labels.append((b, b + 3, str(k), WAGON_COLORS[k - 1]))
        b += 3.5
        if k >= 2:
            P.cues.append(Cue(b, "together", 1.3))
            b += 4                              # let "Let's count together!" finish before "One!"
            for i in range(k):
                P.cues.append(Cue(b + RECOUNT_STEP * i, f"n{i + 1}"))
            P.segs.append(("recount", b, b + RECOUNT_STEP * k, {"k": k}))
            b += RECOUNT_STEP * k
        b += 2
        if k < 10:
            P.segs.append(("leave", b, b + 4, {"k": k}))
            P.whistles.append(b + 0.2)
            b += 4
    # convoy
    P.segs.append(("depart", b, b + 8, {}))
    P.cues.append(Cue(b + 2, "go"))
    P.whistles.append(b + 0.5)
    b += 8
    P.segs.append(("ride", b, b + 48, {}))
    for x in (6, 26):
        P.cues.append(Cue(b + x, "vroom"))
    P.whistles.append(b + 40)
    b += 48
    pb = PASS_BEATS * 10 + 11          # was +26: ~8 s of empty road before the finale (pilot review 12.12)
    P.segs.append(("passby", b, b + pb, {}))
    P.cues.append(Cue(b + 1, "cars"))
    b += pb
    P.segs.append(("finale", b, b + 32, {}))
    P.cues += [Cue(b + 9, "yay"), Cue(b + 21, "bye")]
    P.whistles += [b + 17, b + 28]
    b += 32
    P.total_beats = b
    return P


# ───────────────────────────── motion ───────────────────────────────────────
def _seg(P, beat, names):
    return next((s for s in P.segs if s[0] in names and s[1] <= beat < s[2]), None)


V_RIDE = 1500.0


def convoy_ground(P, beat):
    """Distance the convoy has driven since the departure (world px) and its speed."""
    bs = P.beat_s
    dep = next(s for s in P.segs if s[0] == "depart")
    if beat < dep[1]:
        return 0.0, 0.0
    T = (dep[2] - dep[1]) * bs
    t = (beat - dep[1]) * bs
    if t <= T:
        return 0.5 * V_RIDE / T * t * t, V_RIDE * t / T
    g = 0.5 * V_RIDE * T
    ride = next(s for s in P.segs if s[0] == "ride")
    pas = next(s for s in P.segs if s[0] == "passby")
    if beat < ride[2]:
        return g + V_RIDE * (beat - ride[1]) * bs, V_RIDE
    g += V_RIDE * (ride[2] - ride[1]) * bs
    v = SP / (PASS_BEATS * bs)
    if beat < pas[2]:
        return g + v * (beat - pas[1]) * bs, v
    g += v * (pas[2] - pas[1]) * bs
    fin = next(s for s in P.segs if s[0] == "finale")
    Tf, v0 = 8 * bs, 700.0
    t = min((beat - fin[1]) * bs, Tf)
    return g + v0 * t - 0.5 * v0 / Tf * t * t, max(0.0, v0 * (1 - t / Tf))


def spot(P, k):
    return (P.n - k) * SP                 # where car k waits for the convoy (car 10 stays at 0)


def car_x(P, k, beat):
    """World x of car k's centre, or None when it is not on the road yet."""
    arr = next(s for s in P.segs if s[0] == "arrive" and s[3]["k"] == k)
    if beat < arr[1]:
        return None
    if beat < arr[2]:
        u = (beat - arr[1]) / (arr[2] - arr[1])
        return -2600 * (1 - u) ** 2          # decelerates to a stop at 0
    lv = next((s for s in P.segs if s[0] == "leave" and s[3]["k"] == k), None)
    if lv and beat >= lv[1]:
        u = min(1.0, (beat - lv[1]) / (lv[2] - lv[1]))
        return spot(P, k) * u * u + convoy_ground(P, beat)[0]
    return convoy_ground(P, beat)[0] + (spot(P, k) if lv is None else 0.0)


def camera(P, beat):
    bs = P.beat_s
    name, b0, b1, d = next((s for s in P.segs if s[0] in ("intro", "arrive", "load", "leave", "depart", "ride",
                                                          "passby", "finale") and s[1] <= beat < s[2]),
                           ("load", 0, 1, {}))
    u = (beat - b0) / max(1e-6, b1 - b0)
    g, _ = convoy_ground(P, beat)
    head = g + spot(P, 1)
    if name == "depart":
        return g + spot(P, 7) * ease(u), 1.0 + (0.42 - 1.0) * ease(u)
    if name == "ride":
        return g + spot(P, 7) + (head - g - spot(P, 7) + 200) * ease(u), 0.42
    if name == "passby":
        zoom = 0.5
        pas = b0
        g0, _ = convoy_ground(P, pas)
        # fixed camera: car 1's front enters from the left edge when the pass-by starts
        return g0 + spot(P, 1) + CL / 2 + W / 2 / zoom, zoom
    if name == "finale":
        return g + (head - g) * ease(min(1.0, u * 1.3)), 0.42
    return 0.0, 1.0


def passby_beat(P, k):
    seg = next(s for s in P.segs if s[0] == "passby")
    zoom = 0.5
    g0, v = convoy_ground(P, seg[1] + 1e-6)
    v = SP / (PASS_BEATS * P.beat_s)
    cam = g0 + spot(P, 1) + CL / 2 + W / 2 / zoom
    # car k (bed centre) crosses the screen centre: g + spot(k) + bed_c = cam
    bed_c = (BED_X0 + BED_X1) / 2
    return seg[1] + (cam - g0 - spot(P, k) - bed_c) / v / P.beat_s


def finalize(P: Plan):
    for k in range(1, P.n + 1):
        pb = passby_beat(P, k)
        P.cues.append(Cue(pb, f"n{k}"))
        P.labels.append((pb - 0.6, pb + 1.6, str(k), WAGON_COLORS[k - 1]))
    P.cues.sort(key=lambda c: c.beat)


# ───────────────────────────── drawing ──────────────────────────────────────
def draw_road(ctx, offset, zoom):
    top = ROAD_Y - 50 * zoom
    ctx.set_source_rgb(0.80, 0.78, 0.72)                     # pavement behind
    ctx.rectangle(0, top - 16 * zoom, W, 16 * zoom)
    ctx.fill()
    g = cairo.LinearGradient(0, top, 0, ROAD_Y + 90 * zoom)
    g.add_color_stop_rgb(0, 0.36, 0.37, 0.42)
    g.add_color_stop_rgb(1, 0.26, 0.27, 0.31)
    ctx.set_source(g)
    ctx.rectangle(0, top, W, ROAD_Y + 90 * zoom - top)
    ctx.fill()
    ctx.set_source_rgb(1, 1, 1)                              # dashed centre line
    step = 260 * zoom
    o = (offset * zoom) % step
    x = -o
    while x < W + step:
        _rrect(ctx, x, ROAD_Y + 18 * zoom, 130 * zoom, 12 * zoom, 5 * zoom)
        ctx.fill()
        x += step
    y = ROAD_Y + 90 * zoom                                   # kerb + grass in front
    ctx.set_source_rgb(0.92, 0.92, 0.90)
    ctx.rectangle(0, y, W, 14 * zoom)
    ctx.fill()
    ctx.set_source_rgb(0.30, 0.62, 0.26)
    ctx.rectangle(0, y + 14 * zoom, W, H)
    ctx.fill()


def _grad(ctx, y0, y1, c):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *[min(1, v * 1.2 + 0.08) for v in c])
    g.add_color_stop_rgb(0.5, *c)
    g.add_color_stop_rgb(1, *[v * 0.70 for v in c])
    return g


def draw_bed_back(ctx, X, s, k):
    c = WAGON_COLORS[k - 1]
    _rrect(ctx, X + (BED_X0 + 14) * s, ROAD_Y - (WALL + 16) * s, (BED_X1 - BED_X0 - 10) * s, 44 * s, 10 * s)
    ctx.set_source_rgb(*[v * 0.55 for v in c])
    ctx.fill()


def draw_car(ctx, X, s, k, kind, angle, glow=0.0):
    """X = screen x of the car centre; the car faces right. Drawn over the fruits (the bed wall hides their bottoms)."""
    c = WAGON_COLORS[k - 1]
    R = ROAD_Y
    wr = {"jeep": 84, "sport": 60, "van": 66, "pickup": 72}[kind]
    hood = {"jeep": 290, "sport": 215, "van": 300, "pickup": 265}[kind]
    roof = {"jeep": 470, "sport": 0, "van": 500, "pickup": 455}[kind]
    wall = WALL - (18 if kind == "sport" else 0)
    bottom = R - 38 * s
    x0, x1 = X - CL / 2 * s, X + CL / 2 * s
    if glow > 0:
        ctx.set_source_rgba(1, 1, 0.7, 0.5 * glow)
        _rrect(ctx, x0 - 20 * s, R - (wall + 20) * s, CL * s + 40 * s, (wall - 10) * s, 40 * s)
        ctx.fill()
    # cab (behind the body line)
    cab0, cab1 = X + (BED_X1 + 30) * s, X + (BED_X1 + 330) * s
    if roof:
        ctx.new_path()
        if kind == "van":
            ctx.move_to(cab0, R - hood * s)
            ctx.line_to(cab0, R - (roof - 40) * s)
            ctx.curve_to(cab0, R - roof * s, cab0, R - roof * s, cab0 + 60 * s, R - roof * s)
            ctx.line_to(cab1 + 20 * s, R - roof * s)
            ctx.curve_to(cab1 + 160 * s, R - roof * s, cab1 + 190 * s, R - (hood + 60) * s, cab1 + 200 * s, R - hood * s)
        elif kind == "jeep":
            ctx.move_to(cab0, R - hood * s)
            ctx.line_to(cab0, R - roof * s)
            ctx.line_to(cab1 + 30 * s, R - roof * s)
            ctx.line_to(cab1 + 50 * s, R - hood * s)
        else:
            ctx.move_to(cab0, R - hood * s)
            ctx.line_to(cab0, R - (roof - 30) * s)
            ctx.curve_to(cab0, R - roof * s, cab0, R - roof * s, cab0 + 40 * s, R - roof * s)
            ctx.line_to(cab1 - 30 * s, R - roof * s)
            ctx.line_to(cab1 + 90 * s, R - (hood + 10) * s)
        ctx.close_path()
        ctx.set_source(_grad(ctx, R - roof * s, R - hood * s, c))
        ctx.fill()
        # windows
        wy0, wy1 = R - (roof - 28) * s, R - (hood + 22) * s
        ctx.new_path()
        if kind == "jeep":
            _rrect(ctx, cab0 + 26 * s, wy0, cab1 - cab0 - 10 * s, wy1 - wy0, 12 * s)
        elif kind == "van":
            _rrect(ctx, cab0 + 30 * s, wy0, 150 * s, wy1 - wy0, 16 * s)
            ctx.move_to(cab0 + 200 * s, wy0)
            ctx.line_to(cab1 + 40 * s, wy0)
            ctx.curve_to(cab1 + 120 * s, wy0, cab1 + 150 * s, wy1 - 30 * s, cab1 + 160 * s, wy1)
            ctx.line_to(cab0 + 200 * s, wy1)
            ctx.close_path()
        else:
            ctx.move_to(cab0 + 28 * s, wy0)
            ctx.line_to(cab1 - 40 * s, wy0)
            ctx.line_to(cab1 + 55 * s, wy1)
            ctx.line_to(cab0 + 28 * s, wy1)
            ctx.close_path()
        g = cairo.LinearGradient(cab0, wy0, cab1, wy1)
        g.add_color_stop_rgb(0, 0.62, 0.86, 1.0)
        g.add_color_stop_rgb(1, 0.38, 0.66, 0.92)
        ctx.set_source(g)
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.55)                       # glass glint
        ctx.move_to(cab0 + 60 * s, wy1 - 10 * s)
        ctx.line_to(cab0 + 110 * s, wy0 + 10 * s)
        ctx.line_to(cab0 + 140 * s, wy0 + 10 * s)
        ctx.line_to(cab0 + 90 * s, wy1 - 10 * s)
        ctx.close_path()
        ctx.fill()
    else:                                                       # convertible: windscreen frame + seat back
        ctx.set_source_rgba(0.62, 0.86, 1.0, 0.75)
        ctx.move_to(cab0 + 170 * s, R - hood * s)
        ctx.line_to(cab0 + 120 * s, R - (hood + 120) * s)
        ctx.line_to(cab0 + 150 * s, R - (hood + 120) * s)
        ctx.line_to(cab0 + 210 * s, R - hood * s)
        ctx.close_path()
        ctx.fill()
        ctx.set_source_rgb(0.15, 0.15, 0.2)
        _rrect(ctx, cab0 - 10 * s, R - (hood + 70) * s, 70 * s, 90 * s, 20 * s)
        ctx.fill()
        ctx.arc(cab0 + 120 * s, R - (hood + 30) * s, 34 * s, 0, 2 * math.pi)   # steering wheel
        ctx.set_line_width(10 * s)
        ctx.stroke()
    # main body: bed walls + hood, one rounded slab
    ctx.new_path()
    rr = 34 * s
    ctx.move_to(x0 + rr, R - wall * s)
    ctx.line_to(X + BED_X1 * s + 30 * s, R - wall * s)
    ctx.line_to(X + BED_X1 * s + 30 * s, R - hood * s)
    nose = 120 if kind != "jeep" else 40
    ctx.line_to(x1 - nose * s, R - hood * s)
    ctx.curve_to(x1 - 20 * s, R - hood * s, x1, R - (hood - 40) * s, x1, R - (hood - 110) * s)
    ctx.line_to(x1, bottom - rr)
    ctx.arc(x1 - rr, bottom - rr, rr, 0, math.pi / 2)
    ctx.line_to(x0 + rr, bottom)
    ctx.arc(x0 + rr, bottom - rr, rr, math.pi / 2, math.pi)
    ctx.line_to(x0, R - wall * s + rr)
    ctx.arc(x0 + rr, R - wall * s + rr, rr, math.pi, 3 * math.pi / 2)
    ctx.close_path()
    ctx.set_source(_grad(ctx, R - hood * s, bottom, c))
    ctx.fill()
    # rim highlight on the bed wall + side stripe
    ctx.set_source_rgba(1, 1, 1, 0.38)
    _rrect(ctx, x0 + 18 * s, R - (wall - 10) * s, (BED_X1 - BED_X0) * s, 14 * s, 7 * s)
    ctx.fill()
    stripe = (1, 1, 1) if kind == "sport" else tuple(v * 0.75 for v in c)
    ctx.set_source_rgba(*stripe, 0.85 if kind == "sport" else 0.6)
    ctx.rectangle(x0 + 10 * s, R - 108 * s, CL * s - 20 * s, (22 if kind == "sport" else 12) * s)
    ctx.fill()
    # door line + handle
    ctx.set_source_rgba(*[v * 0.55 for v in c], 0.9)
    ctx.set_line_width(5 * s)
    ctx.move_to(cab0 + 6 * s, R - (hood - 6) * s)
    ctx.line_to(cab0 + 6 * s, bottom - 30 * s)
    ctx.stroke()
    _rrect(ctx, cab1 - 70 * s, R - (hood - 26) * s, 60 * s, 14 * s, 7 * s)
    ctx.set_source_rgb(0.85, 0.86, 0.9)
    ctx.fill()
    # lights, bumpers
    ctx.set_source_rgb(1, 0.95, 0.55)
    ctx.arc(x1 - 34 * s, R - (hood - 60) * s, 26 * s, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.8)
    ctx.arc(x1 - 40 * s, R - (hood - 54) * s, 9 * s, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgb(0.95, 0.15, 0.15)
    _rrect(ctx, x0 - 6 * s, R - (wall - 40) * s, 22 * s, 50 * s, 8 * s)
    ctx.fill()
    ctx.set_source_rgb(0.80, 0.82, 0.88)
    _rrect(ctx, x1 - 70 * s, bottom - 30 * s, 100 * s, 34 * s, 14 * s)
    ctx.fill()
    _rrect(ctx, x0 - 30 * s, bottom - 30 * s, 100 * s, 34 * s, 14 * s)
    ctx.fill()
    if kind == "jeep":                                        # spare wheel on the back
        _wheel(ctx, x0 - 30 * s, R - 160 * s, 62 * s, 0.3, (0.12, 0.12, 0.18))
    # number disc on the bed wall
    bx, by = (cab0 + cab1) / 2 + 10 * s, R - (hood * 0.5 + 18) * s        # racing number on the door
    Rr = 66 * s
    ctx.arc(bx, by, Rr, 0, 2 * math.pi)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    txt = str(k)
    ctx.set_font_size((96 if k < 10 else 80) * s)
    e = ctx.text_extents(txt)
    ctx.move_to(bx - e.width / 2 - e.x_bearing, by - e.height / 2 - e.y_bearing)
    ctx.set_source_rgb(*[v * 0.8 for v in c])
    ctx.show_text(txt)
    # wheel arches + wheels
    for wx in (X - 430 * s, X + 430 * s):
        ctx.new_path()
        ctx.arc(wx, R - wr * s, (wr + 14) * s, math.pi, 2 * math.pi)
        ctx.set_source_rgb(*[v * 0.45 for v in c])
        ctx.fill()
        _wheel(ctx, wx, R - wr * s, wr * s, angle)


def draw_puffs(ctx, X, s, t, speed):
    if speed < 30:
        return
    cx, cy = X - CL / 2 * s - 20 * s, ROAD_Y - 60 * s
    for i in range(6):
        ph = (t * 1.6 + i / 6) % 1.0
        ctx.arc(cx - ph * 160 * s, cy - ph * 50 * s, (10 + 26 * ph) * s, 0, 2 * math.pi)
        ctx.set_source_rgba(0.9, 0.9, 0.92, 0.6 * (1 - ph))
        ctx.fill()


# ───────────────────────────── frame ────────────────────────────────────────
class Renderer:
    BASE = ROAD_Y                                       # screen y of the vehicle baseline (every zoom)
    BEAR_INTRO = (W / 2, 845, 330)                      # on the pavement, waving hello
    BEAR_FINAL = (W - 290, 820, 300)                    # in front of the stopped convoy

    def __init__(self, P: Plan, bmap: dict, seed: int):
        self.P, self.bmap = P, bmap
        self.sc = Scenery(seed)
        self.fr = {f: CHARACTERS[f](seed=i + 3) for i, f in enumerate(P.fruits)}
        self.bear = CHARACTERS["bear"](seed=1)

    def fruit_slots(self, k):
        r = SEAT_R[k]
        front = k if k <= 3 else (k + 1) // 2
        back = k - front
        step = 2.1 * r
        out = []
        for row, n, dy in ((0, front, 0.0), (1, back, -0.95 * r)):
            for i in range(n):
                dx = (i - (n - 1) / 2) * step + (step / 2 if row and n == front else 0)
                out.append((dx, dy, r, row))
        return out

    def _beat(self, t):
        from .render import beatmap_phase
        return beatmap_phase(self.bmap, t)

    def frame(self, t: float) -> np.ndarray:
        P = self.P
        beat = t / P.beat_s
        cam, s = camera(P, beat)
        X = lambda wx: W / 2 + s * (wx - cam)
        _, cv = convoy_ground(P, beat)
        canvas = self.sc.frame(cam, s)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        self.backdrop(ctx, cam, s, t)
        cars = []
        for k in range(1, P.n + 1):
            wx = car_x(P, k, beat)
            if wx is None:
                continue
            xc = X(wx)
            if -CL * s < xc < W + CL * s:
                prev = car_x(P, k, beat - 0.1)
                speed = 0.0 if prev is None else abs(wx - prev) / (0.1 * P.beat_s)
                yo = self.yoff(k, t, speed) * s
                cars.append((k, xc, wx, speed, yo))
                ctx.save(); ctx.translate(0, yo); self.draw_back(ctx, xc, s, k); ctx.restore()
        canvas = over(canvas, to_array(surf))

        b_i, ph = self._beat(t)
        items = []
        for k, xc, wx, _, yo in cars:
            seat_y = self.BASE + yo - WALL * s - 0.6 * SEAT_R[k] * s
            bed_c = xc + (BED_X0 + BED_X1) / 2 * s
            recount = _seg(P, beat, ("recount",))
            recount = recount if recount and recount[3]["k"] == k else None
            wi = []
            for i, (dx, dy, r, row) in enumerate(self.fruit_slots(k)):
                land = P.pops.get((k, i), -1)
                if beat < land - 1:
                    continue
                u = bounce_in(beat - (land - 1))
                y = seat_y + dy * s - (1 - u) * 900 * s
                pose = dance_pose(b_i, ph, "bounce" if (i + k) % 2 else "sway", 0.55)
                pose["dx"] *= s
                pose["dy"] *= s
                if recount and int((beat - recount[1]) / RECOUNT_STEP) == i:
                    pose["dy"] -= 60 * s
                    pose["happy"] = True
                if beat < land:
                    pose = {"sx": 1, "sy": 1, "dy": 0, "dx": 0, "smile": 1.2, "look": (0, 0.6)}
                wi.append((row, (self.fr[P.fruits[k - 1]], bed_c + dx * s, y, r * s, pose)))
            items.extend(it for _, it in sorted(wi, key=lambda w: -w[0]))
        # Happy Bear on the pavement: intro and finale
        intro = next(sg for sg in P.segs if sg[0] == "intro")
        fin = next(sg for sg in P.segs if sg[0] == "finale")
        bear_u = None
        if beat < intro[2]:
            bear_u = min(1.0, beat / 2) * min(1.0, (intro[2] - beat) / 2)
        elif beat >= fin[1] + 6:
            bear_u = min(1.0, (beat - fin[1] - 6) / 2)
        if items:
            canvas = over(canvas, compose(items, W, H, t, rgba=True))
        front = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        fctx = cairo.Context(front)
        for k, xc, wx, speed, yo in cars:
            glow = 0.0
            for (a, b, txt, _) in P.labels:
                if (txt == str(k) or txt.endswith(f" {k}")) and a <= beat <= b:
                    glow = max(glow, math.sin(math.pi * (beat - a) / (b - a)))
            fctx.save(); fctx.translate(0, yo)
            self.draw_vehicle(fctx, xc, s, k, P.kinds[k - 1], wx, glow, speed, t)
            fctx.restore()
        canvas = over(canvas, to_array(front))
        if bear_u is not None and bear_u > 0:
            pose = dance_pose(b_i, ph, "sway" if beat < intro[2] else "bounce", 0.6)
            bx, by, br = self.BEAR_INTRO if beat < intro[2] else self.BEAR_FINAL
            by += (1 - bounce_in(bear_u)) * 800
            canvas = over(canvas, compose([(self.bear, bx, by, br, pose)], W, H, t, rgba=True))
        lab = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self._labels(cairo.Context(lab), beat)
        canvas = over(canvas, to_array(lab))
        fade = min(1.0, t / 0.8, (P.total_beats * P.beat_s - t) / 1.2)
        rgb = np.clip(canvas[..., :3] * max(0.0, fade), 0, 1)
        return (rgb * 255).astype(np.uint8)

    # hooks (the Number Planes override them)
    def backdrop(self, ctx, cam, s, t):
        draw_clouds_trees(ctx, self.sc, cam, s)
        draw_road(ctx, cam, s)

    def yoff(self, k, t, speed):
        return 0.0

    def draw_back(self, ctx, xc, s, k):
        draw_bed_back(ctx, xc, s, k)

    def draw_vehicle(self, ctx, xc, s, k, kind, wx, glow, speed, t):
        draw_puffs(ctx, xc, s, t, speed)
        draw_car(ctx, xc, s, k, kind, wx / 70.0, glow)

    def _labels(self, ctx, beat):
        for a, b, txt, c in self.P.labels:
            if not (a <= beat <= b):
                continue
            u = (beat - a) / (b - a)
            alpha = min(1.0, u * 6, (1 - u) * 6)
            pop = 1 + 0.25 * math.exp(-u * 8)
            size = (260 if len(txt) <= 2 else 150) * pop
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(size)
            e = ctx.text_extents(txt)
            x, y = W / 2 - e.width / 2 - e.x_bearing, 60 - e.y_bearing
            ctx.move_to(x, y)
            ctx.text_path(txt)
            ctx.set_source_rgba(1, 1, 1, alpha)
            ctx.set_line_width(22)
            ctx.stroke_preserve()
            ctx.set_source_rgba(*c, alpha)
            ctx.fill()
