"""Number Train — an original code-drawn counting train for Happy Bear Kids.

A friendly steam engine driven by Happy Bear pulls ten wagons; wagon N gets N fruit friends.
Story: All aboard → load wagons 1..10 (fruits drop in, counted aloud) → departure → ride through the hills
→ the train passes by and we count the wagons → stop, everybody dances, bye-bye.

Everything is drawn with pycairo (no copied characters): own engine design, own colours, own music (sensory.music).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import cairo
import numpy as np

from .characters import CHARACTERS
from .characters.letter import LetterFriend
from .characters.png_character import PngCharacter
from .easing import dance_pose
from .render import compose
from .style import over, to_array

W, H, FPS = 1920, 1080, 30
RECOUNT_STEP = 2      # beats per number when counting together (30.12.2026 owner: counting was too fast)

TRACK_Y = 880                      # rail top on screen (constant for every zoom)
ENG_L, WW, GAP = 780, 860, 48      # engine length, wagon length, coupling gap (train units = px at zoom 1)
WAGON_H = 190                      # wagon body height
# owner 8.12: one friend is the biggest, ten the smallest - all must fit in the wagon and be well visible
SEAT_R = [0, 180, 150, 118, 100, 90, 82, 74, 68, 63, 58]
# the driver: bigger, seen down to the waist through a tall cab window
CAB_TOP, DRIVER_R, DRIVER_Y, DRIVER_DX = 420, 250, 155, 0.30
CAB_WIN = lambda xl, base, s: (xl + 25 * s, base - 395 * s, 250 * s, 215 * s)

FRUITS = {   # character -> (singular, plural)
    "berry": ("strawberry", "strawberries"), "blueberry": ("blueberry", "blueberries"),
    "apple": ("apple", "apples"), "banana": ("banana", "bananas"), "lemon": ("lemon", "lemons"),
    "orange": ("orange", "oranges"), "pear": ("pear", "pears"), "plum": ("plum", "plums"),
    "tomato": ("tomato", "tomatoes"), "carrot": ("carrot", "carrots"), "pumpkin": ("pumpkin", "pumpkins"),
}
NUM_WORDS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
WAGON_COLORS = [(0.93, 0.25, 0.25), (1.0, 0.58, 0.12), (0.98, 0.82, 0.15), (0.30, 0.78, 0.30), (0.15, 0.70, 0.90),
                (0.25, 0.42, 0.95), (0.62, 0.35, 0.92), (0.95, 0.42, 0.72), (0.20, 0.72, 0.62), (0.85, 0.50, 0.25)]
ENGINE = dict(body=(0.16, 0.48, 0.92), trim=(0.98, 0.80, 0.20), cab=(0.90, 0.22, 0.26), dark=(0.10, 0.12, 0.22))


def wagon_center(k: int) -> float:
    """Train-frame x of wagon k's centre (k = 1..10); the engine front is x = 0, the train runs to +x."""
    right = -ENG_L - GAP - (k - 1) * (WW + GAP)
    return right - WW / 2


TRAIN_CENTER = (wagon_center(10) - WW / 2) / 2


def ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def bounce_in(u: float) -> float:
    """0 → 1 with a small overshoot-bounce (a fruit landing in the wagon)."""
    u = min(1.0, max(0.0, u))
    if u < 0.7:
        return (u / 0.7) ** 2
    v = (u - 0.7) / 0.3
    return 1 - 0.12 * math.sin(math.pi * v)


# ─────────────────────────────── timeline ───────────────────────────────────
@dataclass
class Cue:
    beat: float
    key: str                      # voice line key (see lines())
    vol: float = 1.5


@dataclass
class Plan:
    fruits: list[str]                          # fruit character for wagons 1..10
    beat_s: float
    segs: list[tuple] = field(default_factory=list)   # (name, start_beat, end_beat, data)
    cues: list[Cue] = field(default_factory=list)
    whistles: list[float] = field(default_factory=list)
    pops: dict = field(default_factory=dict)  # (k, i) -> beat when fruit i lands in wagon k
    labels: list[tuple] = field(default_factory=list)  # (start, end, text, rgb)
    total_beats: float = 0.0
    # generic cargo trains (Alphabet Train ...): number of wagons, what rides in wagon k, the text on its side,
    # and the voice key said when wagon k passes by. Empty = the Number Train (wagon k carries k fruits).
    n: int = 10
    cargo: dict = field(default_factory=dict)        # k -> [character key, ...]
    wagon_text: dict = field(default_factory=dict)   # k -> "Aa"
    pass_key: dict = field(default_factory=dict)     # k -> voice key


def lines(fruits: list[str]) -> dict[str, str]:
    d = {"aboard": "All aboard the Number Train!", "choo": "Choo choo!", "go": "Here we go!",
         "together": "Let's count together!", "wagons": "Let's count the wagons!",
         "yay": "Hooray! We counted to ten!", "bye": "Bye bye, Number Train!"}
    for i, w in enumerate(NUM_WORDS, start=1):
        d[f"n{i}"] = w.capitalize() + "!"
        d[f"wagon{i}"] = f"Wagon number {w}!"
    for k, f in enumerate(fruits, start=1):
        s, p = FRUITS[f]
        d[f"total_{k}_{f}"] = f"One {s}!" if k == 1 else f"{NUM_WORDS[k - 1].capitalize()} {p}!"
    return d


def build_plan(seed: int, beat_s: float) -> Plan:
    rnd = random.Random(seed)
    fruits = rnd.sample(sorted(FRUITS), 10)
    P = Plan(fruits, beat_s)
    b = 0.0
    # 1. intro at the station
    P.segs.append(("intro", b, b + 16, {}))
    P.whistles.append(b + 1)
    P.cues += [Cue(b + 4, "aboard"), Cue(b + 10, "choo")]
    b += 16
    # 2. load the wagons
    for k in range(1, 11):
        f = fruits[k - 1]
        start = b
        P.segs.append(("pan", b, b + 4, {"k": k}))
        b += 4
        P.cues.append(Cue(b, f"wagon{k}"))
        P.labels.append((b, b + 2, f"WAGON {k}", WAGON_COLORS[k - 1]))
        b += 3                                  # "Wagon number seven!" must finish before "One!"
        for i in range(k):                      # one fruit every 2 beats, counted aloud as it lands
            P.pops[(k, i)] = b + 1
            P.cues.append(Cue(b + 1, f"n{i + 1}"))
            b += 2
        b += 1
        P.cues.append(Cue(b, f"total_{k}_{f}"))
        P.labels.append((b, b + 3, str(k), WAGON_COLORS[k - 1]))
        b += 3.5
        if k >= 2:                              # count again, faster, every fruit hops on its number
            P.cues.append(Cue(b, "together", 1.3))
            b += 4                              # let "Let's count together!" finish before "One!"
            for i in range(k):
                P.cues.append(Cue(b + RECOUNT_STEP * i, f"n{i + 1}"))
            P.segs.append(("recount", b, b + RECOUNT_STEP * k, {"k": k}))
            b += RECOUNT_STEP * k
        b += 3                                  # a little dance
        P.segs.append(("wagon", start + 4, b, {"k": k}))
    return journey(P, b)


def journey(P: Plan, b: float, pass_beats_extra: float = 0) -> Plan:
    """Departure, ride, pass-by and finale - shared by every cargo train."""
    # 3. departure: zoom out, start rolling
    P.segs.append(("depart", b, b + 8, {}))
    P.whistles.append(b + 0.5)
    P.cues.append(Cue(b + 2, "go"))
    b += 8
    # 4. ride through the hills
    P.segs.append(("ride", b, b + 56, {}))
    for x in (8, 30):
        P.cues.append(Cue(b + x, "choo"))
    P.whistles.append(b + 44)
    b += 56
    # 5. pass-by: count the wagons as they roll past
    pb = PASS_BEATS_PER_WAGON * P.n + 24
    P.segs.append(("passby", b, b + pb, {}))
    P.cues.append(Cue(b + 1, "wagons"))
    b += pb
    # 6. stop, dance, bye
    P.segs.append(("finale", b, b + 34, {}))
    P.cues += [Cue(b + 9, "yay"), Cue(b + 22, "bye")]
    P.whistles += [b + 18, b + 30]
    b += 34
    P.total_beats = b
    return P


# ───────────────────────────── camera / motion ──────────────────────────────
PASS_BEATS_PER_WAGON = 4


def state(P: Plan, beat: float) -> dict:
    """camera centre (train-frame x), zoom, train position on the ground, speed (for wheels and steam)."""
    bs = P.beat_s
    seg = next((s for s in P.segs if s[0] in ("intro", "pan", "wagon", "depart", "ride", "passby", "finale")
                and s[1] <= beat < s[2]), P.segs[-1])
    name, b0, b1, d = seg
    u = (beat - b0) / max(1e-6, b1 - b0)
    engine_x = -ENG_L / 2 + 80
    if name == "intro":
        return dict(cam=engine_x, zoom=1.0, ground=0.0, speed=0.0, seg=name)
    if name == "wagon":
        return dict(cam=wagon_center(d["k"]), zoom=1.0, ground=0.0, speed=0.0, seg=name)
    if name == "pan":
        k = d["k"]
        prev = engine_x if k == 1 else wagon_center(k - 1)
        return dict(cam=prev + (wagon_center(k) - prev) * ease(u), zoom=1.0, ground=0.0, speed=0.0, seg=name)
    # after loading: wagon 10 on screen until the departure
    v_ride = 1500.0                                       # ground px per second at full speed (train units)
    if name == "depart":
        cam = wagon_center(P.n) + (wagon_center(max(1, P.n - 3)) - wagon_center(P.n)) * ease(u)
        zoom = 1.0 + (0.42 - 1.0) * ease(u)
        t = (beat - b0) * bs
        T = (b1 - b0) * bs
        ground = 0.5 * v_ride / T * t * t                 # constant acceleration to v_ride
        return dict(cam=cam, zoom=zoom, ground=ground, speed=v_ride * t / T, seg=name)
    dep = next(s for s in P.segs if s[0] == "depart")
    g_dep = 0.5 * v_ride * (dep[2] - dep[1]) * bs
    if name == "ride":
        t = (beat - b0) * bs
        cam = wagon_center(max(1, P.n - 3)) + (-ENG_L / 2 - wagon_center(max(1, P.n - 3))) * ease(u)   # glide to the engine
        return dict(cam=cam, zoom=0.42, ground=g_dep + v_ride * t, speed=v_ride, seg=name)
    if name == "passby":
        zoom = 0.5
        v = (WW + GAP) / (PASS_BEATS_PER_WAGON * bs)
        t = (beat - b0) * bs
        ground = v * t
        # fixed ground camera: engine front enters from the left edge at t = 0
        oc = (W / 2 + 120) / zoom
        return dict(cam=oc - ground, zoom=zoom, ground=ground, speed=v, seg=name, v=v, oc=oc)
    # finale: decelerate to a stop with the whole train in view
    T = 8 * bs
    t = min((beat - b0) * bs, T)
    v0 = 700.0
    ground = v0 * t - 0.5 * v0 / T * t * t
    cam = wagon_center(P.n) + (-ENG_L / 2 - wagon_center(P.n)) * ease(u)     # pan past every wagon to the engine
    return dict(cam=cam, zoom=0.42, ground=ground, speed=max(0.0, v0 * (1 - t / T)), seg=name)


def passby_beat(P: Plan, k: int) -> float:
    """Beat at which wagon k's centre crosses the screen centre during the pass-by."""
    seg = next(s for s in P.segs if s[0] == "passby")
    zoom = 0.5
    v = (WW + GAP) / (PASS_BEATS_PER_WAGON * P.beat_s)
    oc = (W / 2 + 120) / zoom
    # screen centre: cam = oc - ground == wagon_center(k)  →  ground = oc - wagon_center(k)
    return seg[1] + (oc - wagon_center(k)) / v / P.beat_s


def finalize(P: Plan):
    """Cues that depend on the motion (count the wagons as their centres pass)."""
    for k in range(1, P.n + 1):
        pb = passby_beat(P, k)
        P.cues.append(Cue(pb, P.pass_key.get(k, f"n{k}")))
        P.labels.append((pb - 0.6, pb + 1.6, P.wagon_text.get(k, str(k)), WAGON_COLORS[(k - 1) % 10]))
    P.cues.sort(key=lambda c: c.beat)


# ───────────────────────────── scenery ──────────────────────────────────────
def _hills(seed: int, length: int, base: float, amp: float, n: int):
    rnd = np.random.default_rng(seed)
    xs = np.arange(length)
    y = np.full(length, base, np.float64)
    for _ in range(n):
        f = rnd.uniform(0.6, 2.2) * 2 * np.pi / length * rnd.integers(2, 7)
        y += amp * rnd.uniform(0.3, 1.0) * np.sin(f * xs + rnd.uniform(0, 6.28))
    return y


class Scenery:
    """Pre-rendered sky + two hill layers as long horizontal strips, scrolled with parallax."""
    def __init__(self, seed: int):
        self.L = 8192
        yy = np.linspace(0, 1, H)[:, None]
        top, bot = np.array([0.36, 0.66, 0.98]), np.array([0.80, 0.93, 1.0])
        self.sky = (top * (1 - yy[..., None]) + bot * yy[..., None]) * np.ones((1, W, 1))
        self.far = self._strip(_hills(seed, self.L, 640, 60, 3), (0.55, 0.78, 0.55), (0.48, 0.70, 0.50))
        self.near = self._strip(_hills(seed + 1, self.L, 760, 45, 4), (0.36, 0.72, 0.30), (0.28, 0.62, 0.25))
        rnd = random.Random(seed)
        self.trees = [(rnd.uniform(0, self.L), rnd.uniform(0.8, 1.3), rnd.random()) for _ in range(70)]
        self.clouds = [(rnd.uniform(0, self.L), rnd.uniform(70, 300), rnd.uniform(0.7, 1.4)) for _ in range(14)]

    def _strip(self, y, c_top, c_bot):
        a = np.zeros((H, self.L, 4), np.float32)
        rows = np.arange(H)[:, None]
        mask = rows >= y[None, :]
        depth = np.clip((rows - y[None, :]) / 220.0, 0, 1)
        col = np.array(c_top)[None, None, :] * (1 - depth[..., None]) + np.array(c_bot)[None, None, :] * depth[..., None]
        a[..., :3] = col * mask[..., None]
        a[..., 3] = mask
        return a

    def frame(self, offset: float, zoom: float) -> np.ndarray:
        out = np.concatenate([self.sky.astype(np.float32), np.ones((H, W, 1), np.float32)], axis=2)
        for strip, f in ((self.far, 0.08), (self.near, 0.22)):
            o = int(offset * f * zoom) % self.L
            idx = (np.arange(W) + o) % self.L
            out = over(out, strip[:, idx])
        return out


def draw_clouds_trees(ctx, sc: Scenery, offset: float, zoom: float):
    for x, y, s in sc.clouds:
        X = (x - offset * 0.04 * zoom) % (sc.L) - 400
        if -300 < X < W + 300:
            ctx.set_source_rgba(1, 1, 1, 0.92)
            for dx, dy, r in ((0, 0, 48), (50, -18, 58), (105, 0, 46), (52, 14, 50)):
                ctx.arc(X + dx * s, y + dy * s, r * s, 0, 2 * math.pi)
                ctx.fill()
    for x, s, kind in sc.trees:                              # trees on the near hills
        X = (x - offset * 0.35 * zoom) % sc.L - 300
        if -200 < X < W + 200:
            base = 800 - 10 * s
            ctx.set_source_rgb(0.45, 0.30, 0.18)
            ctx.rectangle(X - 8 * s, base - 50 * s, 16 * s, 55 * s)
            ctx.fill()
            g = (0.18, 0.55 + 0.15 * kind, 0.22)
            ctx.set_source_rgb(*g)
            for dx, dy, r in ((0, -80, 42), (-28, -58, 32), (28, -58, 32)):
                ctx.arc(X + dx * s, base + dy * s, r * s, 0, 2 * math.pi)
                ctx.fill()


def draw_track(ctx, offset: float, zoom: float):
    ctx.set_source_rgb(0.55, 0.45, 0.35)                     # ballast bed
    ctx.rectangle(0, TRACK_Y + 4, W, H - TRACK_Y)
    ctx.fill()
    ctx.set_source_rgb(0.42, 0.30, 0.20)                     # sleepers
    step = 70 * zoom
    o = (offset * zoom) % step
    x = -o
    while x < W + step:
        ctx.rectangle(x, TRACK_Y + 6, 34 * zoom, 18 + 8 * zoom)
        ctx.fill()
        x += step
    ctx.set_source_rgb(0.62, 0.64, 0.70)                     # rail
    ctx.rectangle(0, TRACK_Y, W, 7 + 5 * zoom)
    ctx.fill()
    ctx.set_source_rgb(0.30, 0.62, 0.26)                     # grass in front of the track
    ctx.rectangle(0, TRACK_Y + 30 + 10 * zoom, W, H)
    ctx.fill()


# ───────────────────────────── the train ────────────────────────────────────
def _rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def _shade(ctx, x, y, w, h, color, r=18):
    _rrect(ctx, x, y, w, h, r)
    g = cairo.LinearGradient(x, y, x, y + h)
    g.add_color_stop_rgb(0, *[min(1, c * 1.18 + 0.06) for c in color])
    g.add_color_stop_rgb(0.55, *color)
    g.add_color_stop_rgb(1, *[c * 0.72 for c in color])
    ctx.set_source(g)
    ctx.fill()


def _wheel(ctx, x, y, r, angle, color=(0.12, 0.12, 0.18)):
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source_rgb(*color)
    ctx.fill()
    ctx.arc(x, y, r * 0.72, 0, 2 * math.pi)
    ctx.set_source_rgb(0.85, 0.15, 0.20)
    ctx.fill()
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(max(1.5, r * 0.10))
    for i in range(4):
        a = angle + i * math.pi / 2
        ctx.move_to(x, y)
        ctx.line_to(x + math.cos(a) * r * 0.68, y + math.sin(a) * r * 0.68)
    ctx.stroke()
    ctx.arc(x, y, r * 0.2, 0, 2 * math.pi)
    ctx.set_source_rgb(0.98, 0.80, 0.2)
    ctx.fill()


def draw_wagon(ctx, X, s, k, wheel_angle, front: bool, glow: float = 0.0, text: str | None = None):
    """X = screen x of the wagon centre, s = zoom. front=False draws the inside/back, True the front wall."""
    c = WAGON_COLORS[(k - 1) % 10]
    w, h = WW * s, WAGON_H * s
    x0, top = X - w / 2, TRACK_Y - 46 * s - h
    if not front:
        _shade(ctx, x0 + 10 * s, top - 14 * s, w - 20 * s, 40 * s, tuple(v * 0.55 for v in c), 10 * s)
        return
    if glow > 0:
        ctx.set_source_rgba(1, 1, 0.7, 0.55 * glow)
        _rrect(ctx, x0 - 16 * s, top - 16 * s, w + 32 * s, h + 32 * s, 30 * s)
        ctx.fill()
    _shade(ctx, x0, top, w, h, c, 22 * s)
    ctx.set_source_rgba(1, 1, 1, 0.35)                       # rim highlight
    _rrect(ctx, x0 + 12 * s, top + 10 * s, w - 24 * s, 14 * s, 7 * s)
    ctx.fill()
    # the number (or the letters) on a white disc / pill
    txt = text or str(k)
    R = 68 * s
    if len(txt) > 1 and text:
        _rrect(ctx, X - 110 * s, top + h * 0.56 - R, 220 * s, 2 * R, R)
    else:
        ctx.arc(X, top + h * 0.56, R, 0, 2 * math.pi)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(96 * s if len(txt) < 2 or text else 78 * s)
    e = ctx.text_extents(txt)
    ctx.move_to(X - e.width / 2 - e.x_bearing, top + h * 0.56 - e.height / 2 - e.y_bearing)
    ctx.set_source_rgb(*[v * 0.8 for v in c])
    ctx.show_text(txt)
    # chassis, wheels, coupling
    ctx.set_source_rgb(*ENGINE["dark"])
    ctx.rectangle(x0 + 20 * s, top + h - 4 * s, w - 40 * s, 22 * s)
    ctx.fill()
    ctx.rectangle(x0 - GAP * s / 2 - 4 * s, top + h - 2 * s, GAP * s + w + 8 * s, 10 * s)
    ctx.fill()
    for wx in (x0 + w * 0.2, x0 + w * 0.8):
        _wheel(ctx, wx, TRACK_Y - 30 * s, 32 * s, wheel_angle)


def draw_engine(ctx, X0, s, wheel_angle, t):
    """X0 = screen x of the engine front (the train runs to the right)."""
    d = ENGINE
    xl = X0 - ENG_L * s
    base = TRACK_Y - 46 * s
    # boiler (long rounded body) and front cap
    _shade(ctx, xl + 300 * s, base - 230 * s, 450 * s, 190 * s, d["body"], 90 * s)
    ctx.arc(X0 - 30 * s, base - 135 * s, 95 * s, 0, 2 * math.pi)
    ctx.set_source_rgb(*[v * 0.85 for v in d["body"]])
    ctx.fill()
    for bx in (xl + 420 * s, xl + 560 * s):                  # gold bands
        ctx.set_source_rgb(*d["trim"])
        ctx.rectangle(bx, base - 228 * s, 18 * s, 186 * s)
        ctx.fill()
    # chimney with a flared top + dome
    ctx.set_source_rgb(*d["dark"])
    ctx.move_to(X0 - 150 * s, base - 225 * s)
    ctx.line_to(X0 - 162 * s, base - 330 * s)
    ctx.line_to(X0 - 92 * s, base - 330 * s)
    ctx.line_to(X0 - 104 * s, base - 225 * s)
    ctx.close_path()
    ctx.fill()
    _rrect(ctx, X0 - 176 * s, base - 352 * s, 98 * s, 30 * s, 10 * s)
    ctx.fill()
    ctx.arc(xl + 470 * s, base - 232 * s, 40 * s, math.pi, 2 * math.pi)
    ctx.set_source_rgb(*d["trim"])
    ctx.fill()
    # headlamp
    ctx.arc(X0 - 30 * s, base - 160 * s, 30 * s, 0, 2 * math.pi)
    ctx.set_source_rgb(1, 0.96, 0.6)
    ctx.fill()
    # cab with an open window (Happy Bear, drawn before this layer, shows through it)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    _rrect(ctx, xl, base - CAB_TOP * s, 300 * s, (CAB_TOP - 40) * s, 24 * s)
    _rrect(ctx, *CAB_WIN(xl, base, s), 22 * s)
    g = cairo.LinearGradient(0, base - CAB_TOP * s, 0, base - 40 * s)
    g.add_color_stop_rgb(0, *[min(1, c * 1.18 + 0.06) for c in d["cab"]])
    g.add_color_stop_rgb(1, *[c * 0.72 for c in d["cab"]])
    ctx.set_source(g)
    ctx.fill()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    ctx.set_source_rgb(*d["dark"])                           # roof
    _rrect(ctx, xl - 20 * s, base - (CAB_TOP + 32) * s, 340 * s, 44 * s, 18 * s)
    ctx.fill()
    # cow-catcher
    ctx.set_source_rgb(*d["trim"])
    ctx.move_to(X0 - 40 * s, base - 30 * s)
    ctx.line_to(X0 + 60 * s, base + 30 * s)
    ctx.line_to(X0 - 40 * s, base + 30 * s)
    ctx.close_path()
    ctx.fill()
    # chassis + wheels
    ctx.set_source_rgb(*d["dark"])
    ctx.rectangle(xl, base - 44 * s, ENG_L * s - 40 * s, 30 * s)
    ctx.fill()
    for wx, r in ((xl + 150 * s, 44), (xl + 330 * s, 56), (xl + 490 * s, 56), (X0 - 120 * s, 40)):
        _wheel(ctx, wx, TRACK_Y - r * s + 6 * s, r * s, wheel_angle)
    # connecting rod
    a = wheel_angle
    ctx.set_source_rgb(0.85, 0.85, 0.9)
    ctx.set_line_width(10 * s)
    ctx.move_to(xl + 330 * s + math.cos(a) * 30 * s, TRACK_Y - 50 * s + math.sin(a) * 30 * s)
    ctx.line_to(xl + 490 * s + math.cos(a) * 30 * s, TRACK_Y - 50 * s + math.sin(a) * 30 * s)
    ctx.stroke()
    return (xl + 150 * s, base - 255 * s)                    # where the driver sits


def draw_steam(ctx, X0, s, t, speed):
    """Puffs from the chimney, drifting back faster when the train runs."""
    cx, cy = X0 - 127 * s, TRACK_Y - 46 * s - 360 * s
    rate = 2.0 + speed / 300.0
    for i in range(10):
        ph = (t * rate / 4 + i / 10) % 1.0
        x = cx - ph * (120 + speed * 0.5) * s * 2.2
        y = cy - ph * 220 * s
        r = (20 + 60 * ph) * s
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.75 * (1 - ph))
        ctx.fill()


def cargo_character(key: str, seed: int = 1):
    """'letter:A' -> LetterFriend, 'png:<path>' -> sprite, otherwise a sensory character by name."""
    if key.startswith("letter:"):
        return LetterFriend(key[7:], seed=seed)
    if key.startswith("png:"):
        ch = PngCharacter(seed=seed)
        ch.png_path = key[4:]
        return ch
    return CHARACTERS[key](seed=seed)


# ───────────────────────────── frame ────────────────────────────────────────
class Renderer:
    def __init__(self, P: Plan, bmap: dict, seed: int):
        self.P, self.bmap = P, bmap
        self.sc = Scenery(seed)
        self.fr = {f: CHARACTERS[f](seed=i + 3) for i, f in enumerate(P.fruits) if f in CHARACTERS}
        self.cargo = {k: [cargo_character(c, seed=k * 7 + j) for j, c in enumerate(cs)] for k, cs in P.cargo.items()}
        self.bear = CHARACTERS["bear"](seed=1)
        self.dist = 0.0

    def count(self, k):
        return len(self.P.cargo[k]) if self.P.cargo else k

    def fruit_slots(self, k):
        """Seat positions (train-frame dx from wagon centre, dy, radius) for k fruits: two rows of up to 5."""
        k = self.count(k)
        r = SEAT_R[k]
        front = k if k <= 3 else (k + 1) // 2           # 1-3 in one row, 4-10 in two rows (bigger row in front)
        back = k - front
        out = []
        step = 2.1 * r                                  # neighbours almost touch: fewer friends -> bigger friends
        for row, n, dy in ((0, front, 0.0), (1, back, -0.95 * r)):
            for i in range(n):
                dx = (i - (n - 1) / 2) * step + (step / 2 if row and n == front else 0)   # back row sits in the gaps
                out.append((dx, dy, r, row))
        return out

    def frame(self, t: float) -> np.ndarray:
        P = self.P
        beat = t / P.beat_s
        st = state(P, beat)
        s, cam, ground = st["zoom"], st["cam"], st["ground"]
        X = lambda px: W / 2 + s * (px - cam)                # train-frame x -> screen
        offset = ground + cam                               # scenery scroll
        wheel_angle = ground / 40.0
        canvas = self.sc.frame(offset, s)

        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        draw_clouds_trees(ctx, self.sc, offset, s)
        draw_track(ctx, offset, s)
        for k in range(1, P.n + 1):
            xc = X(wagon_center(k))
            if -WW * s < xc < W + WW * s:
                draw_wagon(ctx, xc, s, k, wheel_angle, front=False)
        X0b = X(0)
        xl = X0b - ENG_L * s                                 # cab interior behind the driver
        ctx.set_source_rgb(0.98, 0.90, 0.72)
        _rrect(ctx, *CAB_WIN(xl, TRACK_Y - 46 * s, s), 22 * s)
        ctx.fill()
        canvas = over(canvas, to_array(surf))

        items, bear_pos = [], None
        front = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        fctx = cairo.Context(front)
        X0 = X(0)
        if -200 < X0 < W + ENG_L * s + 200:
            draw_steam(fctx, X0, s, t, st["speed"])
        # fruits inside the wagons
        b_i, ph = self._beat(t)
        for k in range(1, P.n + 1):
            xc = X(wagon_center(k))
            if not (-WW * s < xc < W + WW * s):
                continue
            seat_y = TRACK_Y - 46 * s - WAGON_H * s - 0.6 * SEAT_R[self.count(k)] * s   # ~80% of the front row above the wall
            recount = next((sg for sg in P.segs if sg[0] == "recount" and sg[3]["k"] == k
                            and sg[1] <= beat < sg[2]), None)
            wagon_items = []
            for i, (dx, dy, r, row) in enumerate(self.fruit_slots(k)):
                ch = self.cargo[k][i] if P.cargo else self.fr[P.fruits[k - 1]]
                land = P.pops.get((k, i), -1)
                if beat < land - 1:
                    continue
                u = bounce_in((beat - (land - 1)) / 1.0)
                y = seat_y + dy * s - (1 - u) * 900 * s
                pose = dance_pose(b_i, ph, "bounce" if (i + k) % 2 else "sway", 0.55)
                pose["dx"] *= s
                pose["dy"] *= s
                if recount and int((beat - recount[1]) / RECOUNT_STEP) == i:      # the fruit being counted jumps high
                    pose["dy"] -= 60 * s
                    pose["happy"] = True
                if beat < land:
                    pose = {"sx": 1, "sy": 1, "dy": 0, "dx": 0, "smile": 1.2, "look": (0, 0.6)}
                rr = r * (1.25 if isinstance(ch, PngCharacter) else 1.0)   # sprites have transparent margins
                wagon_items.append((row, (ch, xc + dx * s, y, rr * s, pose)))
            items.extend(it for _, it in sorted(wagon_items, key=lambda w: -w[0]))   # back row first, front row over it
        # the driver
        if -ENG_L * s - 200 < X0 < W + 400:
            xl0 = X(0) - ENG_L * s
            wx, wy, ww, wh = CAB_WIN(xl0, TRACK_Y - 46 * s, s)
            # the sprite's head is left of its centre: shift right so the face sits in the window, show it down to the chest
            dpos = (wx + ww / 2 + DRIVER_DX * DRIVER_R * s, TRACK_Y - 46 * s - DRIVER_Y * s)
            pose = dance_pose(b_i, ph, "sway", 0.4)
            pose["dx"] *= s
            pose["dy"] *= s
            drv = compose([(self.bear, dpos[0], dpos[1], DRIVER_R * s, pose)], W, H, t, rgba=True)
            mask = np.zeros((H, W, 1), np.float32)                 # only what the cab window shows
            y0, y1 = max(0, int(wy)), min(H, int(wy + wh))
            x0_, x1_ = max(0, int(wx)), min(W, int(wx + ww))
            if y1 > y0 and x1_ > x0_:
                mask[y0:y1, x0_:x1_] = 1.0
                canvas = over(canvas, drv * mask)
        if items:
            canvas = over(canvas, compose(items, W, H, t, rgba=True))
        # front walls + engine over the fruits' lower halves
        if -200 < X0 < W + ENG_L * s + 200:
            draw_engine(fctx, X0, s, wheel_angle, t)
        for k in range(1, P.n + 1):
            xc = X(wagon_center(k))
            if -WW * s < xc < W + WW * s:
                glow = 0.0
                for (a, b, txt, _) in P.labels:
                    if txt == P.wagon_text.get(k, str(k)) and a <= beat <= b:
                        glow = max(glow, math.sin(math.pi * (beat - a) / (b - a)))
                draw_wagon(fctx, xc, s, k, wheel_angle, front=True, glow=glow, text=P.wagon_text.get(k))
        self._labels(fctx, beat)
        canvas = over(canvas, to_array(front))
        # fade in / out
        fade = min(1.0, t / 0.8, (P.total_beats * P.beat_s - t) / 1.2)
        rgb = np.clip(canvas[..., :3] * max(0.0, fade), 0, 1)
        return (rgb * 255).astype(np.uint8)

    def _beat(self, t):
        from .render import beatmap_phase
        return beatmap_phase(self.bmap, t)

    def _labels(self, ctx, beat):
        for a, b, txt, c in self.P.labels:
            if not (a <= beat <= b):
                continue
            u = (beat - a) / (b - a)
            alpha = min(1.0, u * 6, (1 - u) * 6)
            pop = 1 + 0.25 * math.exp(-u * 8)
            size = (260 if txt.isdigit() or len(txt) <= 2 else 130) * pop
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(size)
            e = ctx.text_extents(txt)
            x, y = W / 2 - e.width / 2 - e.x_bearing, 70 - e.y_bearing
            ctx.move_to(x, y)
            ctx.text_path(txt)
            ctx.set_source_rgba(1, 1, 1, alpha)
            ctx.set_line_width(22)
            ctx.stroke_preserve()
            ctx.set_source_rgba(*c, alpha)
            ctx.fill()
