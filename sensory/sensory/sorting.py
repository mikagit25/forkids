"""Sort by Colour with Happy Bear — toddler "game play" video (own drawings, voice, music), sister of coloring.py.

A thing pops up in the middle (apple, banana, broccoli…), the voice asks "What colour is the banana?", a clock ticks,
"Yellow!", and a little hand carries it into the yellow basket. Once a round the hand makes a silly mistake and the
thing jumps back out. Two rounds (red/yellow/green, then blue/orange/purple), and at the end we count everything.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import cairo
import numpy as np

from . import face as F
from .coloring import COLORS, OUTLINE, FONT_FACE, _ease, _ellipse, _rrect, _shade, sfx  # noqa: F401

W, H, FPS = 1920, 1080, 30
CENTER = (960, 430)
BASKET_Y = 880

# thing -> (colour, drawing function name, article)
THINGS = {
    "apple": ("red", "apple"), "strawberry": ("red", "strawberry"), "cherries": ("red", "cherries"),
    "banana": ("yellow", "banana"), "lemon": ("yellow", "lemon"), "duck": ("yellow", "duck"),
    "pear": ("green", "pear"), "broccoli": ("green", "broccoli"), "frog": ("green", "frog"),
    "blueberry": ("blue", "berry"), "ball": ("blue", "ball"), "fish": ("blue", "fish"),
    "orange": ("orange", "orange"), "carrot": ("orange", "carrot"), "pumpkin": ("orange", "pumpkin"),
    "grapes": ("purple", "grapes"), "plum": ("purple", "plum"), "eggplant": ("purple", "eggplant"),
}
ROUNDS = [["red", "yellow", "green"], ["blue", "orange", "purple"]]


def basket_x(i):
    return 520 + i * 440


# ---------------------------------------------------------------- drawings (centred at 0,0, size ~ radius 110)

def _glossy(ctx, col):
    ctx.set_source_rgb(*col); ctx.fill_preserve()
    ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(7); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()


def _shine(ctx, x, y, rx, ry):
    ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.45); _ellipse(ctx, x, y, rx, ry, -0.5); ctx.fill(); ctx.restore()


def draw_thing(ctx, kind, t, happy=False):
    c = COLORS
    k = kind
    if k == "apple":
        ctx.move_to(0, -70); ctx.curve_to(-60, -115, -130, -60, -115, 15); ctx.curve_to(-100, 100, -30, 120, 0, 100)
        ctx.curve_to(30, 120, 100, 100, 115, 15); ctx.curve_to(130, -60, 60, -115, 0, -70); ctx.close_path(); _glossy(ctx, c["red"])
        ctx.move_to(-5, -70); ctx.line_to(5, -125); ctx.set_line_width(12); ctx.stroke()
        ctx.move_to(8, -105); ctx.curve_to(40, -150, 80, -140, 95, -125); ctx.curve_to(70, -95, 35, -90, 8, -105); _glossy(ctx, c["green"])
        _shine(ctx, -55, -30, 25, 14); fy = 10
    elif k == "strawberry":
        ctx.move_to(0, 120); ctx.curve_to(-90, 60, -120, -20, -95, -60); ctx.curve_to(-60, -95, 60, -95, 95, -60)
        ctx.curve_to(120, -20, 90, 60, 0, 120); ctx.close_path(); _glossy(ctx, c["red"])
        ctx.set_source_rgb(1, 0.9, 0.5)
        for i in range(14):
            a, r = i * 2.4, 25 + (i * 37) % 60
            ctx.arc(r * math.cos(a) * 0.9, 10 + r * math.sin(a) * 0.8, 5, 0, 2 * math.pi); ctx.fill()
        for a in range(5):
            ang = -math.pi / 2 + (a - 2) * 0.5
            ctx.move_to(0, -75); ctx.line_to(60 * math.cos(ang), -75 + 40 * math.sin(ang)); ctx.line_to(20 * math.cos(ang + 0.3), -70)
            ctx.close_path(); _glossy(ctx, c["green"])
        fy = 5
    elif k == "cherries":
        for dx in (-50, 50):
            ctx.move_to(dx, 20); ctx.curve_to(dx * 0.6, -60, 0, -100, 10, -130); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(9); ctx.stroke()
        for dx in (-50, 50):
            ctx.new_sub_path(); ctx.arc(dx, 50, 62, 0, 2 * math.pi); _glossy(ctx, c["red"]); _shine(ctx, dx - 25, 25, 15, 9)
        fy = 50
        F.face(ctx, -50, 55, 55, t=t, seed=5, smile=1.0, happy=happy); F.face(ctx, 50, 55, 55, t=t + 1.3, seed=6, smile=1.0, happy=happy)
        return
    elif k == "banana":
        ctx.move_to(-120, -40); ctx.curve_to(-90, 90, 90, 110, 130, -10); ctx.curve_to(80, 50, -40, 50, -95, -55); ctx.close_path()
        _glossy(ctx, c["yellow"]); ctx.rectangle(-130, -62, 26, 26); _glossy(ctx, c["brown"]); fy = 25
    elif k == "lemon":
        ctx.move_to(-130, 0); ctx.curve_to(-110, -100, 110, -100, 130, 0); ctx.curve_to(110, 100, -110, 100, -130, 0)
        ctx.close_path(); _glossy(ctx, c["yellow"]); _shine(ctx, -50, -40, 30, 12); fy = 0
    elif k == "duck":
        _ellipse(ctx, 10, 40, 120, 75); _glossy(ctx, c["yellow"])
        ctx.new_sub_path(); ctx.arc(-50, -50, 65, 0, 2 * math.pi); _glossy(ctx, c["yellow"])
        ctx.move_to(-110, -45); ctx.line_to(-160, -30); ctx.line_to(-110, -20); ctx.close_path(); _glossy(ctx, c["orange"])
        F.eye(ctx, -60, -65, 14, (0, 0), F.blink_amount(t, 9)); return
    elif k == "pear":
        ctx.move_to(0, -110); ctx.curve_to(-40, -110, -50, -50, -60, -20); ctx.curve_to(-130, 30, -110, 120, 0, 120)
        ctx.curve_to(110, 120, 130, 30, 60, -20); ctx.curve_to(50, -50, 40, -110, 0, -110); ctx.close_path(); _glossy(ctx, c["green"])
        ctx.move_to(0, -110); ctx.line_to(10, -140); ctx.set_line_width(10); ctx.stroke(); _shine(ctx, -50, 20, 22, 14); fy = 40
    elif k == "broccoli":
        ctx.move_to(-35, 0); ctx.line_to(-25, 120); ctx.line_to(25, 120); ctx.line_to(35, 0); ctx.close_path()
        _glossy(ctx, _shade(c["green"], 1.25))
        for cx, cy, r in ((-60, -30, 55), (0, -70, 65), (60, -30, 55), (-20, -10, 50), (30, -5, 50)):
            ctx.new_sub_path(); ctx.arc(cx, cy, r, 0, 2 * math.pi)
        _glossy(ctx, c["green"]); fy = -30
    elif k == "frog":
        _ellipse(ctx, 0, 30, 125, 85); _glossy(ctx, c["green"])
        for dx in (-55, 55):
            ctx.new_sub_path(); ctx.arc(dx, -55, 40, 0, 2 * math.pi); _glossy(ctx, c["green"])
            F.eye(ctx, dx, -58, 22, (0, 0), F.blink_amount(t, 4))
        ctx.move_to(-50, 50); ctx.curve_to(-20, 80, 20, 80, 50, 50); ctx.set_line_width(7); ctx.set_source_rgb(*OUTLINE); ctx.stroke()
        return
    elif k == "berry":
        ctx.new_sub_path(); ctx.arc(0, 10, 110, 0, 2 * math.pi); _glossy(ctx, c["blue"])
        for a in range(5):
            ang = a * 2 * math.pi / 5 - math.pi / 2
            ctx.move_to(0, -95); ctx.line_to(28 * math.cos(ang), -95 + 28 * math.sin(ang))
        ctx.set_line_width(7); ctx.stroke(); _shine(ctx, -45, -25, 25, 14); fy = 15
    elif k == "ball":
        ctx.new_sub_path(); ctx.arc(0, 0, 115, 0, 2 * math.pi); _glossy(ctx, c["blue"])
        ctx.save(); ctx.arc(0, 0, 115, 0, 2 * math.pi); ctx.clip()
        ctx.rectangle(-130, -20, 260, 40); ctx.set_source_rgb(1, 1, 1); ctx.fill(); ctx.restore()
        ctx.arc(0, 0, 115, 0, 2 * math.pi); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(7); ctx.stroke()
        _shine(ctx, -50, -55, 25, 14); return
    elif k == "fish":
        _ellipse(ctx, 10, 0, 115, 75); _glossy(ctx, c["blue"])
        ctx.move_to(-95, 0); ctx.line_to(-160, -60); ctx.line_to(-160, 60); ctx.close_path(); _glossy(ctx, c["blue"])
        F.eye(ctx, 60, -15, 18, (0, 0), F.blink_amount(t, 2)); return
    elif k == "orange":
        ctx.new_sub_path(); ctx.arc(0, 10, 112, 0, 2 * math.pi); _glossy(ctx, c["orange"])
        ctx.move_to(5, -100); ctx.curve_to(40, -140, 80, -130, 90, -115); ctx.curve_to(60, -95, 30, -95, 5, -100); _glossy(ctx, c["green"])
        _shine(ctx, -45, -30, 25, 14); fy = 15
    elif k == "carrot":
        ctx.move_to(-55, -70); ctx.curve_to(-50, 0, -20, 90, 0, 130); ctx.curve_to(20, 90, 50, 0, 55, -70); ctx.close_path()
        _glossy(ctx, c["orange"])
        for dx in (-25, 0, 25):
            ctx.move_to(dx * 0.6, -70); ctx.curve_to(dx * 2, -120, dx * 2.5, -150, dx * 1.5, -160); ctx.curve_to(dx, -130, 0, -100, dx * 0.6 + 5, -70)
            _glossy(ctx, c["green"])
        fy = -15
    elif k == "pumpkin":
        for dx, rx in ((-60, 70), (60, 70), (0, 75)):
            _ellipse(ctx, dx, 20, rx, 95); _glossy(ctx, c["orange"])
        ctx.rectangle(-12, -100, 24, 35); _glossy(ctx, c["green"]); fy = 25
    elif k == "grapes":
        for i, (dx, dy) in enumerate(((-60, -50), (0, -55), (60, -50), (-30, 0), (30, 0), (-60, 45), (0, 50), (60, 45), (-25, 95), (25, 95))):
            ctx.new_sub_path(); ctx.arc(dx, dy, 34, 0, 2 * math.pi); _glossy(ctx, c["purple"])
        ctx.move_to(0, -88); ctx.curve_to(30, -120, 60, -120, 85, -110); ctx.curve_to(60, -85, 25, -85, 0, -88); _glossy(ctx, c["green"])
        return
    elif k == "plum":
        _ellipse(ctx, 0, 10, 105, 115); _glossy(ctx, c["purple"])
        ctx.move_to(0, -105); ctx.curve_to(10, -40, -10, 40, 0, 120); ctx.set_source_rgba(*OUTLINE, 0.5); ctx.set_line_width(5); ctx.stroke()
        _shine(ctx, -45, -35, 22, 14); fy = 15
    elif k == "eggplant":
        ctx.move_to(-20, -80); ctx.curve_to(-120, -20, -110, 130, 20, 120); ctx.curve_to(130, 110, 110, -10, 40, -80)
        ctx.close_path(); _glossy(ctx, c["purple"])
        ctx.move_to(-45, -85); ctx.curve_to(-10, -60, 30, -60, 60, -85); ctx.line_to(10, -140); ctx.close_path(); _glossy(ctx, c["green"])
        fy = 30
    else:
        return
    F.face(ctx, 0, fy, 80, t=t, seed=len(k), smile=1.2 if happy else 0.9, happy=happy)


# ---------------------------------------------------------------- script

def pick_rounds(rnd):
    out = []
    for colours in ROUNDS:
        items = []
        for c in colours:
            pool = [k for k, (col, _) in THINGS.items() if col == c]
            rnd.shuffle(pool)
            items += [(k, c) for k in pool[:3]]
        rnd.shuffle(items)
        out.append((colours, items))
    return out


INTRO = "Hi friends! It's sorting time with Happy Bear! Let's put everything in the right basket!"
OUTRO = "We sorted everything! You are a super sorter! Bye bye!"
PRAISE = {"p1": "In it goes!", "p2": "Great job!", "p3": "Yay!", "p4": "Well done!"}


def nice(k):
    return {"cherries": "the cherries", "grapes": "the grapes"}.get(k, f"the {k}")


def lines(rounds) -> dict[str, str]:
    L = {"intro": INTRO, "outro": OUTRO, **PRAISE, "oops": "Oops! That's not the right basket!",
         "r1": "Look! A red basket, a yellow basket and a green basket!", "r2": "New baskets! Blue, orange and purple!",
         "count": "Let's count what we sorted!", "hmm": "Hmm... this basket?"}
    for c in COLORS:
        L[f"c_{c}"] = f"{c.capitalize()}!"
        L[f"b_{c}"] = f"The {c} basket!"
    words = ["One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve",
             "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen"]
    for i, w in enumerate(words, start=1):
        L[f"n{i}"] = w + "!"
    L["total"] = "Eighteen things! Hooray!"
    for _, items in rounds:
        for k, c in items:
            L[f"q_{k}"] = f"What colour is {nice(k)}?"
    return L


@dataclass
class Move:
    kind: str
    colour: str
    t_in: float          # pops up in the centre
    t_go: float          # starts flying to a basket
    t_land: float
    basket: int
    wrong: int | None = None   # first flight to a wrong basket, bounce back, then right
    t_back: float = 0.0
    t_go2: float = 0.0
    t_land2: float = 0.0


@dataclass
class Plan:
    rounds: list
    moves: list = field(default_factory=list)
    round_spans: list = field(default_factory=list)
    voice: list = field(default_factory=list)
    sfx: list = field(default_factory=list)
    words: list = field(default_factory=list)
    count_t: list = field(default_factory=list)       # (t, round, basket, index) counting at the end
    total: float = 0.0


def build(rounds, dur, rnd) -> Plan:
    P = Plan(rounds)
    t = 0.5

    def say(k, gap=0.2):
        nonlocal t
        P.voice.append((k, t)); t += dur[k] + gap

    say("intro", 0.5)
    for ri, (colours, items) in enumerate(rounds):
        t0 = t
        P.sfx.append(("whoosh", t)); t += 0.8
        say(f"r{ri + 1}", 0.4)
        oops_at = rnd.randrange(1, len(items))
        for n, (k, c) in enumerate(items):
            b = colours.index(c)
            m = Move(k, c, t, 0, 0, b)
            P.sfx.append(("dip", t)); t += 0.7
            say(f"q_{k}", 0.1)
            P.sfx.append(("tick", t)); t += 2.6
            P.words.append((t, t + 1.5, c)); say(f"c_{c}", 0.1)
            if n == oops_at:
                m.wrong = (b + 1 + rnd.randrange(2)) % 3
                say("hmm", 0.0)
                m.t_go = t; m.t_land = t + 1.0; t += 1.0
                P.sfx.append(("boing", t)); m.t_back = t + 0.8; say("oops", 0.1)
                t = max(t, m.t_back)
                say(f"b_{c}", 0.0)
                m.t_go2 = t; m.t_land2 = t + 1.0; t += 1.0
            else:
                m.t_go = t; m.t_land = t + 1.0; t += 1.0
            P.sfx.append(("swish", t - 0.3))
            say(rnd.choice(list(PRAISE)), 0.25)
            P.moves.append(m)
        P.sfx.append(("tada", t)); t += 1.8
        P.round_spans.append((t0, t))
    # finale: all six baskets, count the twelve things
    tf = t
    say("count", 0.3)
    i = 0
    for ri, (colours, items) in enumerate(rounds):
        for b in range(3):
            for _ in range(3):
                i += 1
                P.count_t.append((t, ri, b, i)); say(f"n{i}", 0.25)
    P.sfx.append(("tada", t)); say("total", 0.4)
    say("outro", 0.6)
    P.round_spans.append((tf, t + 1))
    P.total = t + 1.0
    return P


# ---------------------------------------------------------------- render

class Renderer:
    def __init__(self, P: Plan):
        self.P = P

    def frame(self, t: float) -> np.ndarray:
        P = self.P
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        ctx = cairo.Context(surf)
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, 0.98, 0.93, 0.78); g.add_color_stop_rgb(1, 0.95, 0.82, 0.62)
        ctx.set_source(g); ctx.paint()
        ctx.set_source_rgb(0.78, 0.6, 0.42); ctx.rectangle(0, 960, W, 120); ctx.fill()     # table
        ri = next((i for i, (a, b) in enumerate(P.round_spans) if t < b), len(P.round_spans) - 1)
        if P.voice and t < P.voice[1][1] - 0.3:
            self._title(ctx, t)
        if ri < len(P.rounds):
            self._round(ctx, t, ri)
        else:
            self._finale(ctx, t)
        self._word(ctx, t)
        buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
        return buf[:, :, [2, 1, 0]].copy()

    def _title(self, ctx, t):
        ctx.save()
        ctx.select_font_face(FONT_FACE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for txt, size, y in (("SORTING TIME!", 200, 420), ("WITH HAPPY BEAR", 100, 560)):
            ctx.new_path(); ctx.set_font_size(size); e = ctx.text_extents(txt); x = W / 2 - e.width / 2 - e.x_bearing
            ctx.move_to(x, y); ctx.text_path(txt)
            ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(24); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
            gr = cairo.LinearGradient(x, 0, x + e.width, 0)
            for i, c in enumerate(["red", "orange", "yellow", "green", "blue", "purple"]):
                gr.add_color_stop_rgb(i / 5, *COLORS[c])
            ctx.set_source(gr); ctx.fill_preserve(); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(5); ctx.stroke()
        ctx.restore()

    def _basket(self, ctx, x, colour, contents, t, bounce=0.0):
        y = BASKET_Y - bounce
        col = COLORS[colour]
        # things inside (peeking out)
        for j, k in enumerate(contents):
            ctx.save(); ctx.translate(x + (j - (len(contents) - 1) / 2) * 105, y - 125 - (j % 2) * 18); ctx.scale(0.52, 0.52)
            draw_thing(ctx, k, t, happy=True); ctx.restore()
        ctx.move_to(x - 190, y - 70); ctx.line_to(x + 190, y - 70); ctx.line_to(x + 150, y + 90); ctx.line_to(x - 150, y + 90); ctx.close_path()
        ctx.set_source_rgb(*col); ctx.fill_preserve(); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(8); ctx.stroke()
        ctx.save()                                         # weave
        ctx.move_to(x - 190, y - 70); ctx.line_to(x + 190, y - 70); ctx.line_to(x + 150, y + 90); ctx.line_to(x - 150, y + 90); ctx.close_path(); ctx.clip()
        ctx.set_source_rgba(*_shade(col, 0.75), 0.8); ctx.set_line_width(6)
        for yy in range(int(y - 40), int(y + 90), 30):
            ctx.move_to(x - 200, yy); ctx.line_to(x + 200, yy)
        ctx.stroke(); ctx.restore()
        _rrect(ctx, x - 205, y - 92, 410, 30, 15); ctx.set_source_rgb(*_shade(col, 1.15)); ctx.fill_preserve()
        ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(7); ctx.stroke()

    def _pos(self, m: Move, t):
        """(x, y, scale) of the moving thing, or None if it is in a basket already."""
        cx, cy = CENTER
        def fly(a, b, ta, tb, s0, s1):
            u = _ease((t - ta) / (tb - ta))
            x = a[0] + (b[0] - a[0]) * u; y = a[1] + (b[1] - a[1]) * u - math.sin(math.pi * u) * 180
            return x, y, s0 + (s1 - s0) * u
        if t < m.t_in:
            return None
        if t < m.t_in + 0.5:
            u = (t - m.t_in) / 0.5
            return cx, cy, max(0.01, math.sin(u * math.pi / 2) * 1.5)
        if t < m.t_go:
            return cx, cy + 12 * math.sin(t * 4), 1.35 + 0.04 * math.sin(t * 6)
        target = (basket_x(m.wrong if m.wrong is not None else m.basket), BASKET_Y - 130)
        if t < m.t_land:
            return fly((cx, cy), target, m.t_go, m.t_land, 1.35, 0.6)
        if m.wrong is not None:
            if t < m.t_back:                                   # bounces out of the wrong basket
                u = (t - m.t_land) / (m.t_back - m.t_land)
                return target[0], target[1] - 260 * math.sin(math.pi * min(u, 1) * 0.5), 0.6 + 0.4 * u
            if t < m.t_go2:
                return target[0], target[1] - 260 + 10 * math.sin(t * 5), 1.0
            if t < m.t_land2:
                return fly((target[0], target[1] - 260), (basket_x(m.basket), BASKET_Y - 130), m.t_go2, m.t_land2, 1.0, 0.6)
        return None

    def _hand(self, ctx, x, y):
        ctx.save(); ctx.translate(x + 30, y + 150); ctx.rotate(-0.25)
        _ellipse(ctx, 0, 0, 38, 44); ctx.set_source_rgb(1, 0.84, 0.7); ctx.fill_preserve(); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(5); ctx.stroke()
        _rrect(ctx, -10, -85, 22, 60, 11); ctx.set_source_rgb(1, 0.84, 0.7); ctx.fill_preserve(); ctx.set_source_rgb(*OUTLINE); ctx.stroke()
        ctx.restore()

    def _round(self, ctx, t, ri):
        P = self.P
        colours, items = P.rounds[ri]
        moves = [m for m in P.moves if any(m.kind == k for k, _ in items)]
        for b in range(3):
            inside = [m.kind for m in moves if m.basket == b and t >= (m.t_land2 if m.wrong is not None else m.t_land)]
            bounce = 0.0
            for m in moves:
                tl = m.t_land2 if m.wrong is not None else m.t_land
                if m.basket == b and 0 <= t - tl < 0.4:
                    bounce = 25 * math.sin((t - tl) / 0.4 * math.pi)
                if m.wrong == b and 0 <= t - m.t_land < 0.4:
                    bounce = -20 * math.sin((t - m.t_land) / 0.4 * math.pi)
            self._basket(ctx, basket_x(b), colours[b], inside, t, bounce)
        for m in moves:
            p = self._pos(m, t)
            if p:
                x, y, s = p
                ctx.save(); ctx.translate(x, y); ctx.scale(s, s); draw_thing(ctx, m.kind, t); ctx.restore()
                flying = m.t_go <= t < m.t_land or (m.wrong is not None and m.t_go2 <= t < m.t_land2)
                if flying:
                    self._hand(ctx, x, y)

    def _finale(self, ctx, t):
        P = self.P
        cur = max([c for c in P.count_t if c[0] <= t], default=None, key=lambda c: c[0])
        for ri, (colours, items) in enumerate(P.rounds):
            for b in range(3):
                x = 330 + (ri * 3 + b) * 252
                inside = [k for k, c in items if c == colours[b]]
                ctx.save(); ctx.translate(x, 740); ctx.scale(0.58, 0.58); ctx.translate(0, -BASKET_Y)
                hit = cur and cur[1] == ri and cur[2] == b and t - cur[0] < 0.5
                self._basket(ctx, 0, colours[b], inside, t, 30 * math.sin((t - cur[0]) / 0.5 * math.pi) if hit else 0)
                ctx.restore()
        if cur:
            n = cur[3]
            ctx.save(); ctx.select_font_face(FONT_FACE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(320); txt = str(n); e = ctx.text_extents(txt)
            ctx.move_to(W / 2 - e.width / 2 - e.x_bearing, 400); ctx.text_path(txt)
            ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(28); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
            ctx.set_source_rgb(*COLORS[["red", "orange", "yellow", "green", "blue", "purple"][(n - 1) % 6]]); ctx.fill_preserve()
            ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(6); ctx.stroke(); ctx.restore()

    def _word(self, ctx, t):
        for a, b, c in self.P.words:
            if a <= t < b:
                u = (t - a) / (b - a)
                s = _ease(min(1, u * 5)) * (1 - _ease(max(0, (u - 0.8) / 0.2)))
                ctx.save(); ctx.select_font_face(FONT_FACE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(150 * (0.6 + 0.4 * s)); txt = c.upper(); e = ctx.text_extents(txt)
                ctx.move_to(W / 2 - e.width / 2 - e.x_bearing, 180); ctx.text_path(txt)
                ctx.set_source_rgba(1, 1, 1, s); ctx.set_line_width(22); ctx.stroke_preserve()
                ctx.set_source_rgba(*COLORS[c], s); ctx.fill_preserve(); ctx.set_source_rgba(*OUTLINE, s); ctx.set_line_width(4); ctx.stroke()
                ctx.restore()
