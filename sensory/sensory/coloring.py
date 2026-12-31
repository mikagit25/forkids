"""Coloring game with Happy Bear — a code-drawn "game play" video for toddlers (own pictures, voice, music).

A paint brush plays a colouring game on screen: the voice asks "What colour is the apple?", waits (ticking clock),
answers "Red!", the brush dips into the red pot and the colour spreads from the brush tip. Once per picture the
brush makes a silly mistake ("A blue apple? Apples are red!") and fixes it. A finished picture comes alive.

Everything is drawn with pycairo; timing comes from the spoken lines (sensory.voice, Kokoro af_heart).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import cairo
import numpy as np

from . import face as F

W, H, FPS = 1920, 1080, 30
PAPER = (70, 70, 1340, 940)            # x, y, w, h of the drawing paper
PIC_SCALE = 1.12                        # picture space 1000x800 -> paper
OUTLINE = (0.13, 0.11, 0.20)
FONT_FACE = "Noto Sans Display Condensed Black"   # = assets BebasNeue-Regular.ttf as installed in fontconfig

COLORS = {
    "red": (0.93, 0.20, 0.22), "orange": (1.0, 0.56, 0.10), "yellow": (1.0, 0.84, 0.12),
    "green": (0.27, 0.76, 0.27), "blue": (0.16, 0.56, 0.95), "purple": (0.60, 0.33, 0.86),
    "pink": (1.0, 0.55, 0.72), "brown": (0.58, 0.36, 0.20),
}
PALETTE = list(COLORS)
POT_X = 1610
POT_Y0, POT_DY = 150, 112


def pot_pos(c: str) -> tuple[float, float]:
    i = PALETTE.index(c)
    return POT_X + (95 if i % 2 else 0), POT_Y0 + i * POT_DY


def pic_to_screen(x, y):
    px, py, pw, ph = PAPER
    s = PIC_SCALE
    return px + pw / 2 + (x - 500) * s, py + ph / 2 + (y - 400) * s + 10


# ---------------------------------------------------------------- picture shapes (picture space 1000 x 800)

def _ellipse(ctx, cx, cy, rx, ry, a=0.0):
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(a); ctx.scale(rx, ry)
    ctx.new_sub_path(); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()


def _poly(ctx, pts):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def _rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def apple_body(ctx):
    ctx.move_to(500, 270)
    ctx.curve_to(380, 190, 220, 270, 240, 460); ctx.curve_to(260, 660, 420, 730, 500, 685)
    ctx.curve_to(580, 730, 740, 660, 760, 460); ctx.curve_to(780, 270, 620, 190, 500, 270); ctx.close_path()


def apple_stem(ctx):
    _poly(ctx, [(488, 280), (478, 150), (506, 140), (518, 278)])


def apple_leaf(ctx):
    ctx.move_to(515, 205); ctx.curve_to(560, 120, 650, 110, 700, 135); ctx.curve_to(660, 215, 580, 235, 515, 205)
    ctx.close_path()


def sun_body(ctx):
    ctx.new_sub_path(); ctx.arc(360, 330, 150, 0, 2 * math.pi)


def sun_rays(ctx):
    for k in range(10):
        a = k * 2 * math.pi / 10 + 0.15
        c, s = math.cos(a), math.sin(a)
        p = lambda r, da: (360 + r * math.cos(a + da), 330 + r * math.sin(a + da))   # noqa: E731
        _poly(ctx, [p(170, -0.16), p(255, 0), p(170, 0.16)])


def cloud(ctx):
    for cx, cy, r in ((600, 560, 95), (700, 510, 115), (810, 560, 90), (700, 600, 100), (560, 610, 70), (850, 615, 65)):
        ctx.new_sub_path(); ctx.arc(cx, cy, r, 0, 2 * math.pi)


def fish_body(ctx):
    _ellipse(ctx, 520, 400, 240, 155)


def fish_tail(ctx):
    ctx.move_to(300, 400); ctx.curve_to(220, 330, 170, 260, 120, 250); ctx.curve_to(150, 330, 150, 470, 120, 550)
    ctx.curve_to(170, 540, 220, 470, 300, 400); ctx.close_path()


def fish_fin(ctx):
    ctx.move_to(420, 262); ctx.curve_to(470, 150, 590, 140, 640, 260); ctx.close_path()


def bubbles(ctx):
    for cx, cy, r in ((820, 250, 38), (870, 160, 26), (800, 90, 18)):
        ctx.new_sub_path(); ctx.arc(cx, cy, r, 0, 2 * math.pi)


def seaweed(ctx):
    for x0 in (170, 260, 860):
        ctx.move_to(x0 - 22, 760)
        for k in range(4):
            y = 760 - (k + 1) * 55
            ctx.curve_to(x0 - 50, y + 35, x0 + 20, y + 20, x0 - 15 + (k % 2) * 25, y)
        ctx.line_to(x0 + 18, 540)
        for k in range(4):
            y = 540 + (k + 1) * 55
            ctx.curve_to(x0 + 45, y - 35, x0 - 5, y - 20, x0 + 22 - (k % 2) * 10, y)
        ctx.close_path()


def house_walls(ctx):
    ctx.rectangle(300, 380, 400, 320)


def house_roof(ctx):
    _poly(ctx, [(250, 395), (500, 165), (750, 395)])


def house_door(ctx):
    _rrect(ctx, 445, 530, 110, 170, 18)


def house_window(ctx):
    ctx.rectangle(585, 450, 85, 85); ctx.rectangle(330, 450, 85, 85)


def grass(ctx):
    ctx.move_to(80, 760); ctx.line_to(80, 705)
    for k in range(18):
        x = 80 + k * 46.7
        ctx.line_to(x + 23, 680 if k % 2 else 690); ctx.line_to(x + 46.7, 705)
    ctx.line_to(920, 760); ctx.close_path()


def balloon(cx, cy):
    def f(ctx):
        _ellipse(ctx, cx, cy, 88, 115)
        _poly(ctx, [(cx - 16, cy + 125), (cx, cy + 110), (cx + 16, cy + 125)])
    return f


BALLOONS = [(215, 300), (405, 240), (595, 300), (785, 250)]


def bear_head(ctx):
    ctx.new_sub_path(); ctx.arc(320, 215, 85, 0, 2 * math.pi)
    ctx.new_sub_path(); ctx.arc(680, 215, 85, 0, 2 * math.pi)
    _ellipse(ctx, 500, 400, 235, 215)


def bear_ears(ctx):
    ctx.new_sub_path(); ctx.arc(322, 218, 45, 0, 2 * math.pi)
    ctx.new_sub_path(); ctx.arc(678, 218, 45, 0, 2 * math.pi)


def bear_bow(ctx):
    _poly(ctx, [(500, 650), (390, 600), (390, 720)])
    _poly(ctx, [(500, 650), (610, 600), (610, 720)])
    ctx.new_sub_path(); ctx.arc(500, 652, 32, 0, 2 * math.pi)


def rainbow_band(k):
    def f(ctx):
        r1, r2 = 440 - k * 44, 396 - k * 44
        ctx.new_sub_path(); ctx.arc(500, 700, r1, math.pi, 2 * math.pi); ctx.arc_negative(500, 700, r2, 2 * math.pi, math.pi)
        ctx.close_path()
    return f


def rainbow_clouds(ctx):
    for cx in (110, 890):
        for dx, dy, r in ((-60, 10, 55), (0, -20, 70), (60, 10, 55), (0, 35, 55)):
            ctx.new_sub_path(); ctx.arc(cx + dx, 690 + dy, r, 0, 2 * math.pi)


# ---------------------------------------------------------------- the game script

@dataclass
class Region:
    rid: str
    color: str
    path: callable
    tap: tuple            # where the brush touches (picture space)
    ask: str | None = None        # question line (None = quick: "And the stem... brown!")
    quick: str | None = None


@dataclass
class Picture:
    name: str
    intro: str
    regions: list
    mistake: tuple | None          # (region id, wrong colour, line)
    reveal: str
    face: tuple | None = None      # (x, y, size) picture space, drawn on top once coloured
    extra: callable | None = None  # fixed details (strings, bear face) drawn above fills


def _bear_face(ctx, t, alive):
    ctx.save()
    _ellipse(ctx, 500, 455, 100, 75); ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve()
    ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(7); ctx.stroke()
    _ellipse(ctx, 500, 425, 34, 24); ctx.set_source_rgb(*OUTLINE); ctx.fill()
    ctx.move_to(500, 450); ctx.line_to(500, 470)
    ctx.move_to(468, 478); ctx.curve_to(485, 500, 515, 500, 532, 478); ctx.set_line_width(7); ctx.stroke()
    o = F.blink_amount(t, 7) if alive else 1.0
    for x in (420, 580):
        F.eye(ctx, x, 345, 30, (0, 0), o)
    ctx.restore()


def _strings(ctx, t, alive):
    ctx.save(); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(5)
    for i, (cx, cy) in enumerate(BALLOONS):
        sway = 12 * math.sin(t * 2 + i) if alive else 0
        ctx.move_to(cx, cy + 125); ctx.curve_to(cx - 30 + sway, cy + 260, cx + 30, cy + 330, 520 + (i - 1.5) * 25, 760)
        ctx.stroke()
    ctx.restore()


def pictures(rnd: random.Random, theme: str = "classic") -> list[Picture]:
    if theme != "classic":                                   # series sets (coloring_sets.py), rainbow finale stays
        from .coloring_sets import THEMES
        P = THEMES[theme][1]()
        first, rest = P[:1], P[1:]
        rnd.shuffle(rest)
        return first + rest + [_rainbow()]
    P = [
        Picture("apple", "What's this? It's an apple!", [
            Region("body", "red", apple_body, (420, 520), ask="What colour is the apple?"),
            Region("leaf", "green", apple_leaf, (610, 165), ask="And the leaf? What colour is the leaf?"),
            Region("stem", "brown", apple_stem, (497, 210), quick="And the stem... brown!"),
        ], ("body", "blue", "Oops! A blue apple? No, no, no! Apples are red!"), "Wow! Look at our apple!", face=(500, 470, 150)),
        Picture("sun", "Look! A sun and a little cloud!", [
            Region("sun", "yellow", sun_body, (360, 330), ask="What colour is the sun?"),
            Region("rays", "orange", sun_rays, (360, 120), ask="And the sun rays? Let's make them orange!"),
            Region("cloud", "blue", cloud, (700, 560), ask="What colour should the cloud be?"),
        ], ("sun", "purple", "Oh! A purple sun? Silly brush! The sun is yellow!"), "Hooray! A happy sunny day!", face=(360, 335, 140)),
        Picture("fish", "Splash! Here comes a fish!", [
            Region("body", "orange", fish_body, (560, 430), ask="What colour is the fish?"),
            Region("tail", "purple", fish_tail, (190, 400), ask="And the tail? Purple!"),
            Region("fin", "yellow", fish_fin, (530, 220), quick="The fin... yellow!"),
            Region("weed", "green", seaweed, (170, 650), ask="What colour is the seaweed?"),
            Region("bubbles", "blue", bubbles, (820, 250), quick="And the bubbles... blue!"),
        ], ("weed", "pink", "Hmm, pink seaweed? No! Seaweed is green!"), "Wow! The fish is swimming!", face=(640, 390, 110)),
        Picture("house", "Knock, knock! It's a little house!", [
            Region("walls", "yellow", house_walls, (380, 640), ask="What colour are the walls?"),
            Region("roof", "red", house_roof, (500, 310), ask="And the roof?"),
            Region("door", "brown", house_door, (500, 620), quick="The door... brown!"),
            Region("window", "blue", house_window, (627, 492), quick="The windows... blue!"),
            Region("grass", "green", grass, (300, 730), ask="What colour is the grass?"),
        ], ("roof", "green", "A green roof? Hmm... Let's make it red!"), "What a cosy little house!"),
        Picture("balloons", "Balloons! Let's color the balloons!", [
            Region(f"b{i}", c, balloon(*BALLOONS[i]), (BALLOONS[i][0] - 30, BALLOONS[i][1] - 30),
                   ask=q) for i, (c, q) in enumerate([("red", "This balloon... which colour? Red!"),
                                                    ("blue", "Next balloon... Blue!"),
                                                    ("green", "This one... Green!"),
                                                    ("yellow", "And the last balloon... Yellow!")])
        ], ("b1", "brown", "A brown balloon? Oh no! Let's make it blue!"), "Pop, pop! Look at all the balloons!", extra=_strings),
        Picture("bear", "Who's this? It's Happy Bear!", [
            Region("head", "brown", bear_head, (330, 520), ask="What colour is Happy Bear?"),
            Region("ears", "pink", bear_ears, (322, 218), ask="And inside the ears? Pink!"),
            Region("bow", "red", bear_bow, (430, 660), ask="What colour is the bow tie?"),
        ], ("bow", "green", "A green bow tie? Hmm... Happy Bear likes red!"), "Hello, Happy Bear! You look great!", extra=_bear_face),
    ]
    first = P[:1]
    rest = P[1:]
    rnd.shuffle(rest)
    return first + rest + [_rainbow()]


def _rainbow():
    return Picture("rainbow", "And now... a rainbow! Let's say the colours together!", [
        Region(f"r{k}", c, rainbow_band(k), (500 - (418 - k * 44), 640), quick=f"{c.capitalize()}!")
        for k, c in enumerate(["red", "orange", "yellow", "green", "blue", "purple"])
    ], None, "Red, orange, yellow, green, blue, purple! A beautiful rainbow!", extra=lambda ctx, t, a: _rb_clouds(ctx))


def _rb_clouds(ctx):
    ctx.save()
    rainbow_clouds(ctx)
    ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(14); ctx.stroke_preserve()
    ctx.set_source_rgb(1, 1, 1); ctx.fill()
    ctx.restore()


PRAISE = {"p1": "Great job!", "p2": "Beautiful!", "p3": "Yay!", "p4": "Well done!", "p5": "So pretty!"}
INTRO = "Hi friends! It's coloring time with Happy Bear! Let's color the pictures together!"
OUTRO = "We colored everything! You are a super artist! See you next time!"


def lines(pics) -> dict[str, str]:
    L = {"intro": INTRO, "outro": OUTRO, **PRAISE}
    for c in COLORS:
        L[f"c_{c}"] = f"{c.capitalize()}!"
    L["hmm"] = "Hmm... this one?"
    for p in pics:
        L[f"{p.name}_intro"] = p.intro
        L[f"{p.name}_reveal"] = p.reveal
        if p.mistake:
            L[f"{p.name}_oops"] = p.mistake[2]
        for r in p.regions:
            if r.ask:
                L[f"{p.name}_{r.rid}_q"] = r.ask
            if r.quick:
                L[f"{p.name}_{r.rid}_k"] = r.quick
    return L


def _slug(s: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in s.lower())[:40]


# ---------------------------------------------------------------- timeline

@dataclass
class Fill:
    pic: int
    rid: str
    color: str
    t0: float
    t1: float
    at: tuple


@dataclass
class Plan:
    pics: list
    fills: list = field(default_factory=list)
    brush: list = field(default_factory=list)          # (t0, t1, from_xy, to_xy, tip_colour)
    words: list = field(default_factory=list)          # (t0, t1, colour)
    pic_spans: list = field(default_factory=list)      # (t_in, t_alive, t_out)
    voice: list = field(default_factory=list)          # (key, t)
    sfx: list = field(default_factory=list)            # (kind, t)
    stars: list = field(default_factory=list)          # times a star is earned
    total: float = 0.0


def build(pics, dur: dict[str, float], rnd: random.Random) -> Plan:
    P = Plan(pics)
    t = 0.6
    home = (1450, 980)
    pos = home
    tip = None

    def say(key, gap=0.25):
        nonlocal t
        P.voice.append((key, t))
        t += dur[key] + gap

    def move(to, d=0.7):
        nonlocal t, pos
        P.brush.append((t, t + d, pos, to, tip))
        pos = to
        t += d

    def dip(c):
        nonlocal tip, t
        move(pot_pos(c), 0.65)
        P.sfx.append(("dip", t))
        tip = c
        P.brush.append((t, t + 0.35, pos, pos, tip))
        t += 0.35

    def paint(pi, r, c, d=1.1):
        nonlocal t
        x, y = pic_to_screen(*r.tap)
        move((x, y), 0.75)
        P.sfx.append(("swish", t))
        P.fills.append(Fill(pi, r.rid, c, t, t + d, r.tap))
        P.brush.append((t, t + d, (x, y), (x, y), c))
        t += d + 0.15

    say("intro", 0.6)
    for pi, p in enumerate(pics):
        t_in = t
        P.sfx.append(("whoosh", t))
        t += 0.9
        say(f"{p.name}_intro", 0.4)
        oops = p.mistake[0] if p.mistake else None
        for r in p.regions:
            if r.rid == oops:
                say(f"{p.name}_{r.rid}_q" if r.ask else f"{p.name}_{r.rid}_k", 0.2) if r.ask else None
                say("hmm", 0.1)
                dip(p.mistake[1]); paint(pi, r, p.mistake[1])
                P.sfx.append(("boing", t))
                say(f"{p.name}_oops", 0.3)
                P.words.append((t, t + 1.6, r.color))
                say(f"c_{r.color}", 0.2)
                dip(r.color); paint(pi, r, r.color)
            elif r.ask:
                say(f"{p.name}_{r.rid}_q", 0.15)
                think = 2.6
                P.sfx.append(("tick", t))
                P.brush.append((t, t + think, pos, pos, tip))   # brush waits (it bobs in the renderer)
                t += think
                P.words.append((t, t + 1.6, r.color))
                say(f"c_{r.color}", 0.15)
                dip(r.color); paint(pi, r, r.color)
            else:
                P.words.append((t + 0.2, t + 1.6, r.color))
                say(f"{p.name}_{r.rid}_k", 0.1)
                dip(r.color); paint(pi, r, r.color, 0.8)
            if r.ask and rnd.random() < 0.55:
                say(rnd.choice(list(PRAISE)), 0.15)
        move(home, 0.8)
        t_alive = t
        P.sfx.append(("tada", t))
        P.stars.append(t)
        say(f"{p.name}_reveal", 0.4)
        t += 2.4                         # the picture dances a little
        P.pic_spans.append((t_in, t_alive, t))
    say("outro", 0.5)
    t += 1.5
    P.total = t
    return P


# ---------------------------------------------------------------- rendering

def _ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def _shade(c, f):
    return tuple(min(1.0, max(0.0, x * f)) for x in c)


class Renderer:
    def __init__(self, P: Plan, font_path: str):
        self.P = P
        self.font = font_path

    def _pic_index(self, t):
        for i, (a, al, b) in enumerate(self.P.pic_spans):
            if t < b:
                return i, a, al, b
        i = len(self.P.pic_spans) - 1
        return (i, *self.P.pic_spans[i]) if i >= 0 else (0, 0, 0, 0)

    def frame(self, t: float) -> np.ndarray:
        P = self.P
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        ctx = cairo.Context(surf)
        self._background(ctx, t)
        pi, t_in, t_alive, t_out = self._pic_index(t)
        # paper slides in from the right at t_in, out to the left at t_out (last 0.5 s)
        slide = 0.0
        if t < t_in:
            slide = 2000
        elif t < t_in + 0.7:
            slide = (1 - _ease((t - t_in) / 0.7)) * 1500
        elif t > t_out - 0.5 and pi < len(P.pic_spans) - 1:
            slide = -_ease((t - (t_out - 0.5)) / 0.5) * 1600
        ctx.save(); ctx.translate(slide, 0)
        self._paper(ctx, t, pi, t_alive)
        ctx.restore()
        if P.pic_spans and t < P.pic_spans[0][0] + 0.7:          # intro title
            self._title(ctx, t, P.pic_spans[0][0])
        self._palette(ctx, t)
        self._word(ctx, t)
        self._stars(ctx, t)
        self._brush(ctx, t)
        buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
        return buf[:, :, [2, 1, 0]].copy()

    def _title(self, ctx, t, t_end):
        a = min(1, t / 0.6) * (1 - _ease((t - (t_end - 0.2)) / 0.8)) if t > t_end - 0.2 else min(1, t / 0.6)
        ctx.save()
        ctx.select_font_face(FONT_FACE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for k, (txt, size, y) in enumerate((("COLORING TIME!", 210, 470), ("WITH HAPPY BEAR", 110, 610))):
            ctx.set_font_size(size * (1 + 0.03 * math.sin(t * 4 + k)))
            e = ctx.text_extents(txt)
            x = 760 - e.width / 2 - e.x_bearing
            ctx.move_to(x, y); ctx.text_path(txt)
            ctx.set_source_rgba(1, 1, 1, a); ctx.set_line_width(26); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
            g = cairo.LinearGradient(x, 0, x + e.width, 0)
            for i, c in enumerate(["red", "orange", "yellow", "green", "blue", "purple"]):
                g.add_color_stop_rgba(i / 5, *COLORS[c], a)
            ctx.set_source(g); ctx.fill_preserve()
            ctx.set_source_rgba(*OUTLINE, a); ctx.set_line_width(5); ctx.stroke()
        ctx.restore()
        for k in range(6):                          # paint drops bouncing under the title
            c = PALETTE[k]
            x = 470 + k * 115
            y = 760 - 40 * abs(math.sin(t * 3 + k * 0.6))
            ctx.set_source_rgba(*COLORS[c], a); ctx.arc(x, y, 34, 0, 2 * math.pi); ctx.fill_preserve()
            ctx.set_source_rgba(*OUTLINE, a); ctx.set_line_width(5); ctx.stroke()

    def _background(self, ctx, t):
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, 0.55, 0.82, 0.98); g.add_color_stop_rgb(1, 0.78, 0.92, 1.0)
        ctx.set_source(g); ctx.paint()
        ctx.set_source_rgba(1, 1, 1, 0.35)          # soft polka dots
        for k in range(26):
            x = (k * 397 + t * 12) % (W + 100) - 50
            y = (k * 233) % H
            ctx.new_sub_path(); ctx.arc(x, y, 14 + (k % 3) * 8, 0, 2 * math.pi)
        ctx.fill()

    def _paper(self, ctx, t, pi, t_alive):
        P = self.P
        px, py, pw, ph = PAPER
        ctx.set_source_rgba(0, 0, 0, 0.16); _rrect(ctx, px + 10, py + 14, pw, ph, 36); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); _rrect(ctx, px, py, pw, ph, 36); ctx.fill()
        pic = P.pics[pi]
        alive = t >= t_alive
        bob = 0.0
        sc = 1.0
        if alive:
            u = t - t_alive
            bob = -18 * abs(math.sin(u * 3.2)) * math.exp(-u * 0.35)
            sc = 1 + 0.03 * math.sin(u * 6.4) * math.exp(-u * 0.5)
        ctx.save()
        cx, cy = pic_to_screen(500, 400)
        ctx.translate(cx, cy + bob); ctx.scale(PIC_SCALE * sc, PIC_SCALE * sc); ctx.translate(-500, -400)
        fills = [f for f in P.fills if f.pic == pi and f.t0 <= t]
        for r in pic.regions:
            ctx.save()
            r.path(ctx)
            ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(16); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke_preserve()
            ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve()
            ctx.clip()
            for f in [f for f in fills if f.rid == r.rid]:
                u = _ease((t - f.t0) / (f.t1 - f.t0))
                col = COLORS[f.color]
                ctx.new_path()
                rad = 30 + u * 900
                g = cairo.RadialGradient(f.at[0], f.at[1], 0, f.at[0], f.at[1], rad)
                g.add_color_stop_rgb(0, *_shade(col, 1.08)); g.add_color_stop_rgb(1, *col)
                ctx.set_source(g)
                ctx.arc(f.at[0], f.at[1], rad, 0, 2 * math.pi); ctx.fill()
                if u >= 1:                                    # gentle gloss once filled
                    ctx.set_source_rgba(1, 1, 1, 0.16)
                    ctx.arc(f.at[0] - 40, f.at[1] - 60, 90, 0, 2 * math.pi); ctx.fill()
            ctx.restore()
        for r in pic.regions:                                  # crisp outer outlines on top (union only, no inner circles)
            ctx.save()
            ctx.push_group()
            r.path(ctx)
            ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(14); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke_preserve()
            ctx.set_operator(cairo.OPERATOR_CLEAR); ctx.fill()
            ctx.pop_group_to_source(); ctx.paint()
            ctx.restore()
        if pic.extra:
            pic.extra(ctx, t, alive)
        if pic.face and any(f.pic == pi and f.t1 <= t for f in fills):
            x, y, s = pic.face
            F.face(ctx, x, y, s, t=t if alive else 0.0, seed=3, smile=1.2 if alive else 0.8, happy=alive and (t * 1.3) % 3 < 0.8)
        ctx.restore()
        if alive:                                              # sparkles
            u = t - t_alive
            rnd = random.Random(pi)
            for k in range(14):
                a = rnd.uniform(0, 2 * math.pi)
                d = 200 + u * 260 + rnd.uniform(0, 120)
                x, y = cx + math.cos(a) * d, cy + math.sin(a) * d * 0.7
                al = max(0, 1 - u / 2.2)
                self._star(ctx, x, y, 22, (1, 0.85, 0.2), al, u * 2 + k)

    def _star(self, ctx, x, y, r, col, alpha, rot=0.0):
        ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
        for k in range(10):
            rr = r if k % 2 == 0 else r * 0.45
            a = k * math.pi / 5 - math.pi / 2
            (ctx.move_to if k == 0 else ctx.line_to)(rr * math.cos(a), rr * math.sin(a))
        ctx.close_path()
        ctx.set_source_rgba(*col, alpha); ctx.fill_preserve()
        ctx.set_source_rgba(0.6, 0.35, 0.0, alpha); ctx.set_line_width(3); ctx.stroke()
        ctx.restore()

    def _palette(self, ctx, t):
        x0 = POT_X - 75
        ctx.set_source_rgba(1, 1, 1, 0.55); _rrect(ctx, x0, 80, 300, 930, 40); ctx.fill()
        active = self._active_pot(t)
        for c in PALETTE:
            x, y = pot_pos(c)
            pulse = 1 + (0.12 * abs(math.sin(t * 6)) if c == active else 0)
            r = 46 * pulse
            ctx.set_source_rgba(0, 0, 0, 0.18); ctx.arc(x + 4, y + 6, r, 0, 2 * math.pi); ctx.fill()
            g = cairo.RadialGradient(x - r * 0.3, y - r * 0.35, r * 0.1, x, y, r)
            g.add_color_stop_rgb(0, *_shade(COLORS[c], 1.25)); g.add_color_stop_rgb(1, *COLORS[c])
            ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill_preserve()
            ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(5); ctx.stroke()
            ctx.set_source_rgba(1, 1, 1, 0.55); _ellipse(ctx, x - r * 0.35, y - r * 0.4, r * 0.28, r * 0.16, -0.5); ctx.fill()

    def _active_pot(self, t):
        for a, b, fr, to, tip in self.P.brush:
            if a <= t < b + 0.4 and fr == to and to in [pot_pos(c) for c in PALETTE]:
                return tip
        return None

    def _word(self, ctx, t):
        for a, b, c in self.P.words:
            if a <= t < b:
                u = (t - a) / (b - a)
                s = _ease(min(1, u * 5)) * (1 - _ease(max(0, (u - 0.8) / 0.2)))
                ctx.save()
                ctx.select_font_face(FONT_FACE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(150 * (0.6 + 0.4 * s))
                txt = c.upper()
                e = ctx.text_extents(txt)
                x = PAPER[0] + PAPER[2] / 2 - e.width / 2 - e.x_bearing
                y = 215
                ctx.move_to(x, y); ctx.text_path(txt)
                ctx.set_source_rgba(1, 1, 1, s); ctx.set_line_width(22); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                ctx.stroke_preserve()
                ctx.set_source_rgba(*COLORS[c], s); ctx.fill_preserve()
                ctx.set_source_rgba(*OUTLINE, s); ctx.set_line_width(4); ctx.stroke()
                ctx.restore()

    def _stars(self, ctx, t):
        n = sum(1 for s in self.P.stars if s <= t)
        for k in range(len(self.P.stars)):
            got = k < n
            self._star(ctx, 130 + k * 64, 50, 26, (1, 0.84, 0.15) if got else (1, 1, 1), 1.0 if got else 0.55)

    def _brush(self, ctx, t):
        P = self.P
        seg = None
        for s in P.brush:
            if s[0] <= t:
                seg = s
            else:
                break
        if seg is None:
            x, y, tip = 1450, 980, None
        else:
            a, b, fr, to, tip = seg
            u = _ease((t - a) / max(b - a, 1e-6)) if t < b else 1.0
            x = fr[0] + (to[0] - fr[0]) * u
            y = fr[1] + (to[1] - fr[1]) * u - math.sin(math.pi * u) * 80 * (fr != to)
            if fr == to:                                   # waiting / painting: small bob or scrubbing
                painting = any(f.t0 <= t < f.t1 for f in P.fills)
                if painting:
                    x += 22 * math.sin(t * 22); y += 10 * math.cos(t * 17)
                else:
                    y += 10 * math.sin(t * 4)
        ctx.save(); ctx.translate(x, y); ctx.scale(1.45, 1.45); ctx.rotate(-0.65)
        ctx.set_source_rgba(0, 0, 0, 0.2); _rrect(ctx, -10, -10, 34, 260, 14); ctx.fill()
        ctx.set_source_rgb(0.85, 0.55, 0.25); _rrect(ctx, -14, 70, 28, 220, 14); ctx.fill_preserve()   # handle
        ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(4); ctx.stroke()
        ctx.set_source_rgb(0.78, 0.80, 0.86); ctx.rectangle(-16, 30, 32, 44); ctx.fill_preserve()     # ferrule
        ctx.set_source_rgb(*OUTLINE); ctx.stroke()
        col = COLORS[tip] if tip else (0.96, 0.92, 0.82)
        ctx.move_to(-16, 32); ctx.curve_to(-22, 0, -8, -30, 0, -42); ctx.curve_to(8, -30, 22, 0, 16, 32); ctx.close_path()
        ctx.set_source_rgb(*col); ctx.fill_preserve(); ctx.set_source_rgb(*OUTLINE); ctx.stroke()
        ctx.restore()


# ---------------------------------------------------------------- sound effects (code-made)

def sfx(kind: str, sr=44100) -> np.ndarray:
    rng = np.random.default_rng(len(kind))
    if kind == "tick":                       # clock ticking for the thinking pause (2.6 s)
        out = np.zeros(int(sr * 2.6), np.float32)
        for k in range(5):
            n = int(sr * 0.05); tt = np.arange(n) / sr
            f = 1800 if k % 2 == 0 else 1400
            out[int(k * 0.5 * sr):int(k * 0.5 * sr) + n] += (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 90) * 0.5).astype(np.float32)
        return out
    if kind == "dip":
        tt = np.arange(int(sr * 0.25)) / sr
        return (np.sin(2 * np.pi * (300 + 500 * tt) * tt) * np.exp(-tt * 14) * 0.5).astype(np.float32)
    if kind == "swish":
        n = int(sr * 0.9); tt = np.arange(n) / sr
        noise = rng.standard_normal(n)
        k = np.ones(40) / 40
        s = np.convolve(noise, k, "same") * np.sin(np.pi * tt / 0.9) * 0.6
        return s.astype(np.float32)
    if kind == "whoosh":
        n = int(sr * 0.7); tt = np.arange(n) / sr
        s = np.convolve(rng.standard_normal(n), np.ones(80) / 80, "same") * np.sin(np.pi * tt / 0.7) * 0.9
        return s.astype(np.float32)
    if kind == "boing":
        tt = np.arange(int(sr * 0.6)) / sr
        f = 220 + 140 * np.sin(2 * np.pi * 9 * tt) * np.exp(-tt * 4)
        return (np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 4) * 0.55).astype(np.float32)
    if kind == "tada":
        out = np.zeros(int(sr * 1.4), np.float32)
        for i, f in enumerate((523.25, 659.25, 783.99, 1046.5)):
            tt = np.arange(int(sr * (1.4 - i * 0.12))) / sr
            seg = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3) * 0.25
            a = int(i * 0.12 * sr)
            n = min(len(seg), len(out) - a)
            out[a:a + n] += seg[:n].astype(np.float32)
        return out
    raise ValueError(kind)
