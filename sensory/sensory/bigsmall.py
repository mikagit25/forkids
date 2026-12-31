"""Big and Small with Happy Bear — a toddler "game" video (owner 31.12.2026: the big/small lesson we started the channel
with, made new; plus similar topics for variety later: tall/short, long/short, many/few…).

Two copies of the same picture stand on the floor, one big and one small. The voice asks "Which pig is big?", waits
(ticking clock), an arrow points to the answer, the picture bounces and a label appears: a huge BIG and a tiny small.
About one round in four the arrow first points to the wrong one ("This one? No, no! This pig is small!").
The pictures are the code-drawn coloring pictures (coloring.py, coloring_sets.py), shown fully coloured.
Timing comes from the spoken lines (sensory.voice, Kokoro af_heart, 0.72).
"""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, field

import cairo
import numpy as np

from . import coloring as C
from . import face as F
from .coloring_sets import THEMES

W, H, FPS = C.W, C.H, C.FPS
FLOOR = 880
BIG_H, SMALL_H = 600, 210

# spoken name: (singular, plural)
NAMES = {
    "apple": ("apple", "apples"), "sun": ("sun", "suns"), "fish": ("fish", "fish"), "house": ("house", "houses"),
    "bear": ("bear", "bears"), "banana": ("banana", "bananas"), "strawberry": ("strawberry", "strawberries"),
    "carrot": ("carrot", "carrots"), "pumpkin": ("pumpkin", "pumpkins"), "eggplant": ("eggplant", "eggplants"),
    "pig": ("pig", "pigs"), "chick": ("chick", "chicks"), "cow": ("cow", "cows"), "duck": ("duck", "ducks"),
    "ladybug": ("ladybug", "ladybugs"), "frog": ("frog", "frogs"), "barn": ("barn", "barns"),
    "sunflower": ("sunflower", "sunflowers"), "crab": ("crab", "crabs"), "octopus": ("octopus", "octopuses"),
    "whale": ("whale", "whales"), "starfish": ("starfish", "starfish"), "turtle": ("turtle", "turtles"),
    "jellyfish": ("jellyfish", "jellyfish"), "submarine": ("submarine", "submarines"), "boat": ("boat", "boats"),
    "bus": ("bus", "buses"), "firetruck": ("fire truck", "fire trucks"), "police": ("police car", "police cars"),
    "train": ("train", "trains"), "tractor": ("tractor", "tractors"), "plane": ("airplane", "airplanes"),
    "hotair": ("balloon", "balloons"), "rocket": ("rocket", "rockets"),
}


def pool() -> dict:
    pics = {}
    for p in C.pictures(random.Random(0)):
        pics[p.name] = p
    for _, make in THEMES.values():
        for p in make():
            pics[p.name] = p
    return {k: v for k, v in pics.items() if k in NAMES}


GROUND = {"sand", "grass", "mud", "water", "pond"}     # scenery strips of the coloring pictures: not shown here


def _regions(pic):
    return [r for r in pic.regions if r.rid not in GROUND]


def _bbox(pic):
    s = cairo.ImageSurface(cairo.FORMAT_A8, 4, 4)
    ctx = cairo.Context(s)
    for r in _regions(pic):
        r.path(ctx)
    return ctx.path_extents()


def draw_pic(ctx, pic, bbox, cx, floor, height, t, alive=True):
    """Fully coloured picture, bottom on `floor`, fitted into a box `height` tall and 1.2 x height wide, centred on cx."""
    x0, y0, x1, y1 = bbox
    s = min(height / max(1.0, (y1 - y0)), 1.2 * height / max(1.0, (x1 - x0)))
    ctx.save()
    ctx.translate(cx, floor); ctx.scale(s, s); ctx.translate(-(x0 + x1) / 2, -y1)
    lw = 13 / max(s, 0.35) * min(1.0, s / 0.6 + 0.4)
    for r in _regions(pic):
        ctx.save()
        r.path(ctx)
        col = C.COLORS[r.color]
        ctx.set_source_rgb(*col); ctx.fill_preserve()
        ctx.clip()
        ex = ctx.clip_extents()
        g = cairo.RadialGradient(ex[0] + (ex[2] - ex[0]) * 0.35, ex[1] + (ex[3] - ex[1]) * 0.3, 0,
                                 ex[0] + (ex[2] - ex[0]) * 0.35, ex[1] + (ex[3] - ex[1]) * 0.3, max(ex[2] - ex[0], ex[3] - ex[1]) * 0.5)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.22); g.add_color_stop_rgba(1, 1, 1, 1, 0.0)
        ctx.set_source(g); ctx.paint()
        ctx.restore()
    for r in _regions(pic):
        ctx.save(); ctx.push_group()
        r.path(ctx)
        ctx.set_source_rgb(*C.OUTLINE); ctx.set_line_width(lw); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
        ctx.set_operator(cairo.OPERATOR_CLEAR); ctx.fill()
        ctx.pop_group_to_source(); ctx.paint(); ctx.restore()
    if pic.extra:
        pic.extra(ctx, t, alive)
    if pic.face:
        fx, fy, fs = pic.face
        F.face(ctx, fx, fy, fs, t=t, seed=3, smile=1.1)
    ctx.restore()


# ---------------------------------------------------------------- script

def _key(text: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in text.lower())[:40] + "_" + hashlib.md5(text.encode()).hexdigest()[:6]


INTRO = "Hi friends! Let's play big and small with Happy Bear!"
OUTRO = "Big and small! You did it! See you next time!"
PRAISE = ["Great job!", "Yes!", "Well done!", "Super!", "You got it!"]


@dataclass
class Round:
    name: str
    big_left: bool
    ask_big: bool
    mistake: bool
    t_in: float = 0.0
    t_out: float = 0.0
    labels: list = field(default_factory=list)     # (t, "big"|"small")
    bounces: list = field(default_factory=list)    # (t, "big"|"small")
    pointer: list = field(default_factory=list)    # (t0, t1, from_x, to_x, target_h)


@dataclass
class Plan:
    rounds: list
    voice: list = field(default_factory=list)      # (key, t)
    sfx: list = field(default_factory=list)
    lines: dict = field(default_factory=dict)
    total: float = 0.0
    t_title: float = 0.0
    t_finale: float = 0.0


def choose(rnd: random.Random, n=10) -> list[Round]:
    names = list(pool())
    rnd.shuffle(names)
    out, ask_big = [], rnd.random() < 0.5
    mis = set(rnd.sample(range(2, n), max(2, n // 4)))
    for i, nm in enumerate(names[:n]):
        out.append(Round(nm, rnd.random() < 0.5, ask_big, i in mis))
        ask_big = not ask_big if rnd.random() < 0.7 else ask_big
    return out


def script(rounds) -> dict[str, str]:
    L = {}

    def add(text):
        L[_key(text)] = text
    for x in (INTRO, OUTRO, "Big!", "Small!", "Big bear... and small bear! Bye bye!", "This one?", *PRAISE):
        add(x)
    for r in rounds:
        s, pl = NAMES[r.name]
        add(f"Look! Two {pl}!")
        add(f"Which {s} is big?"); add(f"Which {s} is small?")
        add(f"This one! This {s} is big!"); add(f"This one! This {s} is small!")
        add(f"And this {s} is small!"); add(f"And this {s} is big!")
        add(f"No, no! This {s} is small!"); add(f"No, no! This {s} is big!")
    return L


def build(rounds, dur: dict, rnd: random.Random) -> Plan:
    P = Plan(rounds)
    t = 0.6

    def say(text, gap=0.25):
        nonlocal t
        k = _key(text)
        P.voice.append((k, t))
        t += dur[k] + gap

    P.t_title = t
    say(INTRO, 0.8)
    for r in rounds:
        s, pl = NAMES[r.name]
        r.t_in = t
        P.sfx.append(("whoosh", t)); t += 1.0
        say(f"Look! Two {pl}!", 0.3)
        want, other = ("big", "small") if r.ask_big else ("small", "big")
        say(f"Which {s} is {want}?", 0.1)
        P.sfx.append(("tick", t)); t += 2.6
        if r.mistake:
            r.pointer.append((t, t + 0.6, None, other))
            t += 0.6
            say("This one?", 0.1)
            P.sfx.append(("boing", t))
            r.labels.append((t, other)); r.bounces.append((t, other))
            say(f"No, no! This {s} is {other}!", 0.2)
            r.pointer.append((t, t + 0.6, other, want)); t += 0.6
        else:
            r.pointer.append((t, t + 0.6, None, want)); t += 0.6
        P.sfx.append(("tada", t))
        r.labels.append((t, want)); r.bounces.append((t, want))
        say(f"This one! This {s} is {want}!", 0.3)
        if not r.mistake:
            r.pointer.append((t, t + 0.6, want, other)); t += 0.6
            r.labels.append((t, other)); r.bounces.append((t, other))
            P.sfx.append(("dip", t))
            say(f"And this {s} is {other}!", 0.3)
        r.bounces.append((t, "big")); P.sfx.append(("boing", t))
        say("Big!", 0.15)
        r.bounces.append((t, "small")); P.sfx.append(("dip", t))
        say("Small!", 0.2)
        if rnd.random() < 0.6:
            say(rnd.choice(PRAISE), 0.2)
        t += 0.6
        r.t_out = t
    P.t_finale = t
    P.sfx.append(("whoosh", t)); t += 1.0
    say("Big bear... and small bear! Bye bye!", 0.4)
    say(OUTRO, 0.6)
    t += 1.5
    P.total = t
    return P


# ---------------------------------------------------------------- rendering

def _ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


class Renderer:
    def __init__(self, P: Plan):
        self.P = P
        self.pics = pool()
        self.bbox = {k: _bbox(p) for k, p in self.pics.items()}

    def _bg(self, ctx, t):
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, 0.99, 0.90, 0.72); g.add_color_stop_rgb(1, 1.0, 0.96, 0.86)
        ctx.set_source(g); ctx.paint()
        ctx.set_source_rgba(1, 1, 1, 0.45)
        for k in range(24):
            x = (k * 397 + t * 10) % (W + 100) - 50
            y = (k * 211) % (FLOOR - 60)
            ctx.new_sub_path(); ctx.arc(x, y, 14 + (k % 3) * 8, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgb(0.55, 0.80, 0.45); ctx.rectangle(0, FLOOR, W, H - FLOOR); ctx.fill()
        ctx.set_source_rgb(0.47, 0.72, 0.38); ctx.rectangle(0, FLOOR, W, 10); ctx.fill()

    def _text(self, ctx, txt, x, y, size, col):
        ctx.select_font_face(C.FONT_FACE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size)
        e = ctx.text_extents(txt)
        ctx.move_to(x - e.width / 2 - e.x_bearing, y)
        ctx.text_path(txt)
        ctx.set_source_rgb(*C.OUTLINE); ctx.set_line_width(size * 0.09); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve(); ctx.set_source_rgb(*col); ctx.fill()

    def _bounce(self, events, which, t):
        b = 0.0
        for t0, w in events:
            if w == which and 0 <= t - t0 < 1.2:
                u = t - t0
                b = max(b, abs(math.sin(u * 7.5)) * math.exp(-u * 3.2))
        return b

    def frame(self, t: float) -> np.ndarray:
        P = self.P
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        ctx = cairo.Context(surf)
        self._bg(ctx, t)
        if P.rounds and t < P.rounds[0].t_in:                       # title card
            a = _ease((t - P.t_title) / 0.6)
            self._text(ctx, "BIG", W * 0.42, 600, 380 * (0.6 + 0.4 * a), (1.0, 0.45, 0.2))
            self._text(ctx, "and", W * 0.665, 470, 80, (0.3, 0.55, 0.95))
            self._text(ctx, "small", W * 0.68, 600, 120, (0.35, 0.75, 0.3))
        elif t >= P.t_finale:
            self._finale(ctx, t)
        else:
            r = next((r for r in P.rounds if t < r.t_out), P.rounds[-1])
            self._round(ctx, r, t)
        buf = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4)
        return buf[:, :, [2, 1, 0]].copy()

    def _xs(self, r):
        return (560, 1370) if r.big_left else (1370, 560)

    def _round(self, ctx, r, t):
        pic, bb = self.pics[r.name], self.bbox[r.name]
        xb, xs = self._xs(r)
        u_in = _ease((t - r.t_in) / 0.7)
        u_out = _ease((t - (r.t_out - 0.5)) / 0.5)
        slide = (1 - u_in) * 1400 - u_out * 1700
        for which, x, hgt, delay in (("big", xb, BIG_H, 0.0), ("small", xs, SMALL_H, 0.25)):
            pop = _ease((t - r.t_in - delay) / 0.5)
            b = self._bounce(r.bounces, which, t)
            sway = 6 * math.sin(t * 1.6 + (0 if which == "big" else 1.3))
            hh = hgt * (0.4 + 0.6 * pop) * (1 + 0.06 * b)
            ctx.save(); ctx.translate(x + slide, FLOOR - b * (60 if which == "big" else 40)); ctx.rotate(math.radians(sway * 0.3))
            draw_pic(ctx, pic, bb, 0, 0, hh, t, True)
            ctx.restore()
            lab = [lt for lt, w in r.labels if w == which and lt <= t]
            if lab:
                a = _ease((t - lab[0]) / 0.35)
                if which == "big":
                    self._text(ctx, "BIG", x + slide, FLOOR + 175, 170 * (0.5 + 0.5 * a), (1.0, 0.45, 0.2))
                else:
                    self._text(ctx, "small", x + slide, FLOOR + 125, 76 * (0.5 + 0.5 * a), (0.35, 0.75, 0.3))
        self._pointer(ctx, r, t, slide)

    def _pointer(self, ctx, r, t, slide):
        xb, xs = self._xs(r)
        X = {"big": xb, "small": xs, None: W / 2}
        top = {"big": FLOOR - BIG_H - 40, "small": FLOOR - SMALL_H - 40, None: 260}
        if not r.pointer or t < r.pointer[0][0]:
            return
        x, y = W / 2, 260.0
        for t0, t1, a, b in r.pointer:
            if t >= t0:
                u = _ease((t - t0) / (t1 - t0))
                x = X[a] + (X[b] - X[a]) * u
                y = top[a] + (top[b] - top[a]) * u
        y -= 18 * abs(math.sin(t * 4.0))
        x += slide
        ctx.save(); ctx.translate(x, y)
        ctx.move_to(0, 0); ctx.line_to(-55, -70); ctx.line_to(-22, -70); ctx.line_to(-22, -150)
        ctx.line_to(22, -150); ctx.line_to(22, -70); ctx.line_to(55, -70); ctx.close_path()
        ctx.set_source_rgb(*C.OUTLINE); ctx.set_line_width(12); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
        ctx.set_source_rgb(1.0, 0.36, 0.42); ctx.fill()
        ctx.restore()

    def _finale(self, ctx, t):
        bear, bb = self.pics["bear"], self.bbox["bear"]
        u = _ease((t - self.P.t_finale) / 0.8)
        for x, hgt, ph in ((700, BIG_H, 0.0), (1300, SMALL_H, 1.1)):
            b = abs(math.sin(t * 3.0 + ph)) * 0.6
            ctx.save(); ctx.translate(x + (1 - u) * 1400, FLOOR - b * 30)
            draw_pic(ctx, bear, bb, 0, 0, hgt * (1 + 0.03 * b), t, True)
            ctx.restore()
        self._text(ctx, "BIG", 700 + (1 - u) * 1400, FLOOR + 175, 170, (1.0, 0.45, 0.2))
        self._text(ctx, "small", 1300 + (1 - u) * 1400, FLOOR + 125, 76, (0.35, 0.75, 0.3))
