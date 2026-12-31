"""Opposites with Happy Bear — one engine for the toddler opposites series (owner 31.12.2026: after Big and Small,
"make the other opposite pairs").

Pairs:  big/small · tall/short · long/short · one/many · full/empty · up/down · fast/slow
Every round shows the same thing twice, once for each word. The voice asks ("Which tree is tall?"), waits with a
ticking clock, an arrow points to the answer, the picture bounces and its label appears. About one round in four the
arrow first points to the wrong one and the voice corrects it. Labels look like their word (TALL letters are tall,
LONG letters are long, "empty" is hollow…). All drawing is cairo code; the big/small, one/many, up/down and fast/slow
pairs reuse the coloring pictures (bigsmall.draw_pic).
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
from .bigsmall import NAMES, _bbox, draw_pic, pool

W, H, FPS = C.W, C.H, C.FPS
FLOOR = 880
OUT = C.OUTLINE
COL = C.COLORS


def _shape(ctx, path, col, lw=11):
    ctx.save(); ctx.new_path(); path(ctx)
    ctx.set_source_rgb(*col); ctx.fill_preserve()
    ctx.set_source_rgb(*OUT); ctx.set_line_width(lw); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    ctx.restore()


def _rr(x, y, w, h, r=14):
    def f(ctx):
        C._rrect(ctx, x, y, w, h, min(r, w / 2, h / 2))
    return f


def _circ(x, y, r):
    def f(ctx):
        ctx.new_sub_path(); ctx.arc(x, y, r, 0, 2 * math.pi)
    return f


def _ell(x, y, rx, ry, a=0.0):
    return lambda ctx: C._ellipse(ctx, x, y, rx, ry, a)


def _poly(pts):
    return lambda ctx: C._poly(ctx, pts)


def _eyes(ctx, pts, r, t):
    o = F.blink_amount(t, 9)
    for x, y in pts:
        F.eye(ctx, x, y, r, (0, 0), o)


# ================================================================ pair definitions

class Pair:
    key = ""
    a, b = "", ""                       # the two words; side "a" / "b"
    rounds = 16
    music = "march"

    def items(self) -> list[str]: ...
    def spoken(self, item) -> tuple[str, str]: ...
    def draw(self, ctx, item, side, slot, t, var) -> tuple[float, float]:
        """Draw `item` for word side ("a"|"b") in slot 0/1; return the point the arrow tip goes to."""
    def label_pos(self, side, slot, anchor, t) -> tuple[float, float]: ...

    # spoken templates (overridden by one/many)
    def q(self, s, pl, w): return f"Which {s} is {w}?"
    def ans(self, s, pl, w): return f"This one! This {s} is {w}!"
    def other(self, s, pl, w): return f"And this {s} is {w}!"
    def wrong(self, s, pl, w): return f"No, no! This {s} is {w}!"
    def intro(self, s, pl): return f"Look! Two {pl}!"

    def label(self, R, ctx, side, x, y, a):
        if side == "a":
            R.text(ctx, self.a.upper(), x, y, 150 * (0.5 + 0.5 * a), (1.0, 0.45, 0.2))
        else:
            R.text(ctx, self.b, x, y, 80 * (0.5 + 0.5 * a), (0.35, 0.75, 0.3))


SLOT_X = (560, 1370)


class BigSmall(Pair):
    key, a, b = "big", "big", "small"

    def __init__(self):
        self.pics = pool(); self.bb = {k: _bbox(p) for k, p in self.pics.items()}

    def items(self): return list(self.pics)
    def spoken(self, item): return NAMES[item]

    def draw(self, ctx, item, side, slot, t, var):
        h = 600 if side == "a" else 210
        draw_pic(ctx, self.pics[item], self.bb[item], SLOT_X[slot], FLOOR, h, t)
        return SLOT_X[slot], FLOOR - h - 30

    def label_pos(self, side, slot, anchor, t):
        return SLOT_X[slot], FLOOR + (175 if side == "a" else 125)


class TallShort(Pair):
    key, a, b = "tall", "tall", "short"
    rounds = 14
    ITEMS = {"tree": ("tree", "trees"), "tower": ("tower", "towers"), "sunflower": ("sunflower", "sunflowers"),
             "building": ("building", "buildings"), "giraffe": ("giraffe", "giraffes"),
             "icecream": ("ice cream", "ice creams"), "candle": ("candle", "candles")}

    def items(self): return list(self.ITEMS)
    def spoken(self, item): return self.ITEMS[item]

    def draw(self, ctx, item, side, slot, t, var):
        x, f = SLOT_X[slot], FLOOR
        tall = side == "a"
        sway = 3 * math.sin(t * 1.5 + slot)
        if item == "tree":
            trunk = 430 if tall else 90
            _shape(ctx, _rr(x - 30, f - trunk - 20, 60, trunk + 20, 10), COL["brown"])
            cy = f - trunk - 90
            for dx, dy, r in ((-75, 20, 85), (75, 20, 85), (0, -45, 105), (0, 40, 90)):
                _shape(ctx, _circ(x + dx + sway, cy + dy, r), COL["green"])
            top = cy - 150
        elif item == "tower":
            n = 6 if tall else 2
            cols = [COL[c] for c in ("red", "yellow", "blue", "green", "orange", "purple")]
            for i in range(n):
                _shape(ctx, _rr(x - 55 + (sway if i == n - 1 else 0) * 0.5, f - (i + 1) * 100, 110, 100, 12), cols[(i + var) % 6])
            top = f - n * 100
        elif item == "sunflower":
            stem = 470 if tall else 110
            _shape(ctx, _rr(x - 14, f - stem, 28, stem, 8), COL["green"])
            _shape(ctx, _ell(x + 55, f - stem * 0.45, 60, 24, -0.5), COL["green"])
            cy = f - stem - 70
            for k in range(12):
                a = k * math.pi / 6
                _shape(ctx, _ell(x + 95 * math.cos(a) + sway, cy + 95 * math.sin(a), 48, 22, a), COL["yellow"], 8)
            _shape(ctx, _circ(x + sway, cy, 66), COL["brown"])
            F.face(ctx, x + sway, cy + 4, 55, t=t, seed=4)
            top = cy - 150
        elif item == "building":
            n = 6 if tall else 2
            _shape(ctx, _rr(x - 130, f - n * 95 - 20, 260, n * 95 + 20, 10), COL["orange"] if var % 2 else COL["pink"])
            for i in range(n):
                for dx in (-70, 30):
                    _shape(ctx, _rr(x + dx, f - (i + 1) * 95 + 15, 45, 55, 8), COL["blue"], 7)
            _shape(ctx, _rr(x - 150, f - n * 95 - 45, 300, 32, 10), COL["red"])
            top = f - n * 95 - 45
        elif item == "giraffe":
            neck = 400 if tall else 70
            for dx in (-95, -45, 45, 95):
                _shape(ctx, _rr(x + dx - 14, f - 160, 28, 160, 10), COL["yellow"], 9)
            _shape(ctx, _ell(x, f - 190, 150, 75), COL["yellow"])
            nx = x + 95
            _shape(ctx, _rr(nx - 26, f - 210 - neck, 52, neck + 40, 20), COL["yellow"])
            hy = f - 230 - neck
            _shape(ctx, _ell(nx + 30 + sway, hy, 70, 42, 0.15), COL["yellow"])
            for sx in (-20, 20):
                _shape(ctx, _rr(nx + sx + 10 + sway, hy - 75, 10, 40, 4), COL["brown"], 6)
            ctx.save(); ctx.set_source_rgb(*COL["brown"])
            for px, py in ((x - 60, f - 200), (x + 10, f - 170), (x - 10, f - 225), (x + 60, f - 205)):
                C._ellipse(ctx, px, py, 18, 13); ctx.fill()
            for k in range(int(neck / 70)):
                C._ellipse(ctx, nx - 5 + (k % 2) * 10, f - 240 - k * 70, 12, 10); ctx.fill()
            ctx.restore()
            _eyes(ctx, [(nx + 45 + sway, hy - 8)], 14, t)
            top = hy - 80
        elif item == "icecream":
            n = 4 if tall else 1
            _shape(ctx, _poly([(x - 70, f - 230), (x + 70, f - 230), (x, f)]), COL["orange"])
            cols = [COL[c] for c in ("pink", "brown", "yellow", "green", "purple")]
            for i in range(n):
                _shape(ctx, _circ(x + (sway if i == n - 1 else 0), f - 260 - i * 110, 78), cols[(i + var) % 5])
            F.face(ctx, x, f - 255, 55, t=t, seed=6)
            top = f - 260 - (n - 1) * 110 - 85
        else:                                    # candle
            hgt = 480 if tall else 120
            _shape(ctx, _rr(x - 45, f - hgt, 90, hgt, 12), COL["blue"] if var % 2 else COL["red"])
            fl = 1 + 0.08 * math.sin(t * 9 + slot)
            _shape(ctx, lambda c: (c.move_to(x, f - hgt - 120 * fl), c.curve_to(x + 50, f - hgt - 50, x + 35, f - hgt - 5, x, f - hgt - 5),
                                   c.curve_to(x - 35, f - hgt - 5, x - 50, f - hgt - 50, x, f - hgt - 120 * fl)), COL["orange"], 8)
            _shape(ctx, _ell(x, f - hgt - 35, 16, 26), COL["yellow"], 5)
            top = f - hgt - 130
        return x, top - 20

    def label_pos(self, side, slot, anchor, t):
        return SLOT_X[slot], FLOOR + (175 if side == "a" else 125)

    def label(self, R, ctx, side, x, y, a):           # TALL letters are tall, short letters are squashed
        ctx.save(); ctx.translate(x, y)
        if side == "a":
            ctx.scale(0.8, 1.35 * (0.5 + 0.5 * a)); R.text(ctx, "TALL", 0, 0, 120, (1.0, 0.45, 0.2))
        else:
            ctx.scale(1.2, 0.65 * (0.5 + 0.5 * a)); R.text(ctx, "short", 0, 0, 130, (0.35, 0.75, 0.3))
        ctx.restore()


class LongShort(Pair):
    """Two rows that start at the same left edge, so the length is easy to compare."""
    key, a, b = "long", "long", "short"
    rounds = 14
    ITEMS = {"snake": ("snake", "snakes"), "train": ("train", "trains"), "caterpillar": ("caterpillar", "caterpillars"),
             "pencil": ("pencil", "pencils"), "dog": ("dog", "dogs"), "worm": ("worm", "worms"), "crayon": ("crayon", "crayons")}
    ROW = (470, 860)
    X0 = 170

    def items(self): return list(self.ITEMS)
    def spoken(self, item): return self.ITEMS[item]

    def draw(self, ctx, item, side, slot, t, var):
        f = self.ROW[slot]
        L = 1250 if side == "a" else 380
        x0 = self.X0
        if item in ("snake", "worm"):
            col = COL["green"] if item == "snake" else COL["pink"]
            if item == "snake" and var % 2:
                col = COL["yellow"]
            th = 34 if item == "snake" else 26
            pts = []
            n = int(L / 12)
            for i in range(n + 1):
                xx = x0 + L * i / n
                pts.append((xx, f - 70 + 30 * math.sin(xx / 70.0 - t * 3.0)))
            up = [(x, y - th) for x, y in pts]; dn = [(x, y + th * (1 - 0.6 * (1 - i / n) ** 4)) for i, (x, y) in enumerate(pts)]
            up = [(x, y + th * 0.6 * (1 - i / n) ** 4) for i, (x, y) in enumerate(up)]
            _shape(ctx, _poly(up + dn[::-1]), col)
            hx, hy = pts[-1]
            _shape(ctx, _ell(hx + 10, hy, th * 1.6, th * 1.3), col)
            _eyes(ctx, [(hx + 5, hy - th * 0.6), (hx + 30, hy - th * 0.6)], th * 0.42, t)
            return hx + 10, hy - th * 2.4
        if item == "train":
            n = 4 if side == "a" else 0
            x = x0
            cols = [COL[c] for c in ("red", "yellow", "blue", "orange", "purple")]
            for i in range(n):
                _shape(ctx, _rr(x, f - 150, 230, 110, 14), cols[(i + var) % 5])
                for dx in (50, 180):
                    _shape(ctx, _circ(x + dx, f - 30, 30), COL["brown"], 8)
                x += 250
            _shape(ctx, _rr(x, f - 160, 200, 120, 14), COL["green"])
            _shape(ctx, _rr(x + 120, f - 250, 80, 100, 12), COL["green"])
            _shape(ctx, _rr(x + 30, f - 220, 40, 70, 8), COL["green"])
            for dx in (50, 160):
                _shape(ctx, _circ(x + dx, f - 30, 34), COL["red"], 8)
            return x + 120, f - 280
        if item == "caterpillar":
            n = 9 if side == "a" else 3
            r = 62
            for i in range(n):
                xx = x0 + 60 + i * (r * 2.0 - 2)
                yy = f - r - 10 - 18 * abs(math.sin(t * 3.0 - i * 0.6))
                _shape(ctx, _circ(xx, yy, r), COL["green"] if i % 2 else COL["yellow"] if var % 2 else COL["green"])
            hx, hy = x0 + 60 + n * (r * 2.0 - 2), f - r - 30
            _shape(ctx, _circ(hx, hy, r * 1.05), COL["red"])
            F.face(ctx, hx, hy, r * 0.9, t=t, seed=7)
            return hx, hy - r - 30
        if item in ("pencil", "crayon"):
            body = (L - 140) if item == "pencil" else (L - 120)
            yb = f - 130
            col = COL["yellow"] if item == "pencil" else [COL[c] for c in ("blue", "purple", "red", "green")][var % 4]
            if item == "pencil":
                _shape(ctx, _rr(x0, yb, 60, 90, 10), COL["pink"])
            _shape(ctx, _rr(x0 + (55 if item == "pencil" else 0), yb, body, 90, 8 if item == "pencil" else 26), col)
            tip = x0 + (55 if item == "pencil" else 0) + body
            _shape(ctx, _poly([(tip, yb), (tip + 110, yb + 45), (tip, yb + 90)]), (0.98, 0.84, 0.62) if item == "pencil" else col)
            if item == "pencil":
                _shape(ctx, _poly([(tip + 75, yb + 31), (tip + 110, yb + 45), (tip + 75, yb + 59)]), OUT, 3)
            return tip + 40, yb - 30
        # dog (a long dachshund vs a short puppy)
        body = L - 250
        _shape(ctx, _rr(x0 + 40, f - 210, body, 120, 60), COL["brown"])
        for dx in (80, 150, body - 40, body + 20):
            _shape(ctx, _rr(x0 + dx, f - 120, 34, 120, 12), COL["brown"], 9)
        _shape(ctx, _ell(x0 + 30, f - 200, 50, 18, 0.6), COL["brown"], 9)
        hx = x0 + 40 + body + 70
        _shape(ctx, _circ(hx, f - 230, 78), COL["brown"])
        _shape(ctx, _ell(hx - 40, f - 210, 30, 60, 0.3), (0.45, 0.27, 0.15), 8)
        F.face(ctx, hx + 10, f - 225, 62, t=t, seed=8)
        return hx, f - 330

    def label_pos(self, side, slot, anchor, t):
        return (1720 if side == "a" else 840), self.ROW[slot] - 40

    def label(self, R, ctx, side, x, y, a):                # LONG letters are stretched, short ones squeezed
        ctx.save(); ctx.translate(x, y)
        if side == "a":
            ctx.scale(1.5 * (0.5 + 0.5 * a), 0.8); R.text(ctx, "LONG", 0, 0, 110, (1.0, 0.45, 0.2))
        else:
            ctx.scale(0.6 * (0.5 + 0.5 * a), 1.0); R.text(ctx, "short", 0, 0, 100, (0.35, 0.75, 0.3))
        ctx.restore()


class OneMany(Pair):
    key, a, b = "one", "one", "many"

    def __init__(self):
        self.pics = pool(); self.bb = {k: _bbox(p) for k, p in self.pics.items()}

    def items(self): return [k for k in self.pics if k not in ("barn", "house", "sun")]
    def spoken(self, item): return NAMES[item]
    def q(self, s, pl, w): return f"Where is one {s}?" if w == "one" else f"Where are many {pl}?"
    def ans(self, s, pl, w): return f"Here! One {s}!" if w == "one" else f"Here! Many, many {pl}!"
    def other(self, s, pl, w): return f"And here is one {s}!" if w == "one" else f"And here are many {pl}!"
    def wrong(self, s, pl, w): return f"No, no! That's one {s}!" if w == "one" else f"No, no! Those are many {pl}!"
    def intro(self, s, pl): return f"Look! {pl.capitalize()}!"

    def draw(self, ctx, item, side, slot, t, var):
        x = SLOT_X[slot]
        if side == "a":
            draw_pic(ctx, self.pics[item], self.bb[item], x, FLOOR - 40, 360, t)
            return x, FLOOR - 440
        pos = [(-210, 0), (-70, 0), (70, 0), (210, 0), (-140, -185), (0, -185), (140, -185), (-70, -370), (70, -370)]
        for i, (dx, dy) in enumerate(pos):
            hop = 14 * max(0.0, math.sin(t * 4.0 + i * 0.9))
            draw_pic(ctx, self.pics[item], self.bb[item], x + dx, FLOOR - 40 + dy - hop, 165, t)
        return x, FLOOR - 600

    def label_pos(self, side, slot, anchor, t):
        return SLOT_X[slot], FLOOR + 140

    def label(self, R, ctx, side, x, y, a):
        if side == "a":
            R.text(ctx, "ONE", x, y, 130 * (0.5 + 0.5 * a), (1.0, 0.45, 0.2))
        else:
            R.text(ctx, "MANY", x, y, 130 * (0.5 + 0.5 * a), (0.3, 0.55, 0.95))


class FullEmpty(Pair):
    key, a, b = "full", "full", "empty"
    rounds = 12
    ITEMS = {"glass": ("glass", "glasses"), "jar": ("cookie jar", "cookie jars"), "basket": ("basket", "baskets"),
             "bucket": ("bucket", "buckets"), "fishbowl": ("fish bowl", "fish bowls"), "box": ("toy box", "toy boxes")}

    def items(self): return list(self.ITEMS)
    def spoken(self, item): return self.ITEMS[item]

    def draw(self, ctx, item, side, slot, t, var):
        x, f = SLOT_X[slot], FLOOR
        full = side == "a"
        glass = (0.86, 0.94, 1.0)
        if item == "glass":
            pth = _poly([(x - 120, f - 470), (x + 120, f - 470), (x + 90, f), (x - 90, f)])
            _shape(ctx, pth, glass)
            if full:
                lvl = f - 420 + 6 * math.sin(t * 3 + slot)
                ctx.save(); pth(ctx); ctx.clip()
                ctx.set_source_rgb(*COL["orange"]); ctx.rectangle(x - 130, lvl, 260, f - lvl); ctx.fill(); ctx.restore()
                pth(ctx); ctx.set_source_rgb(*OUT); ctx.set_line_width(11); ctx.stroke()
            return x, f - 500
        if item == "fishbowl":
            pth = lambda c: (c.new_sub_path(), c.arc(x, f - 230, 230, -math.pi * 0.28, math.pi * 1.28), c.close_path())
            _shape(ctx, pth, glass)
            if full:
                ctx.save(); pth(ctx); ctx.clip()
                ctx.set_source_rgb(*COL["blue"]); ctx.rectangle(x - 240, f - 360 + 5 * math.sin(t * 2), 480, 400); ctx.fill(); ctx.restore()
                fx = x + 90 * math.sin(t * 0.9 + var)
                d = 1 if math.cos(t * 0.9 + var) > 0 else -1
                _shape(ctx, _ell(fx, f - 200, 60, 38), COL["orange"], 8)
                _shape(ctx, _poly([(fx - d * 55, f - 200), (fx - d * 100, f - 235), (fx - d * 100, f - 165)]), COL["orange"], 8)
                _eyes(ctx, [(fx + d * 28, f - 210)], 11, t)
                pth(ctx); ctx.set_source_rgb(*OUT); ctx.set_line_width(11); ctx.stroke()
            return x, f - 500
        if item == "jar":
            pth = _rr(x - 150, f - 400, 300, 400, 50)
            _shape(ctx, pth, glass)
            _shape(ctx, _rr(x - 120, f - 450, 240, 60, 14), COL["red"])
            if full:
                for i, (dx, dy) in enumerate([(-80, -70), (10, -60), (90, -80), (-50, -170), (50, -175), (-90, -265), (0, -270), (85, -260), (-30, -350), (60, -345)]):
                    _shape(ctx, _circ(x + dx, f + dy, 48), COL["brown"], 7)
                    ctx.save(); ctx.set_source_rgb(0.3, 0.17, 0.08)
                    for ex, ey in ((-15, -10), (12, 8), (5, -20)):
                        C._ellipse(ctx, x + dx + ex, f + dy + ey, 7, 5); ctx.fill()
                    ctx.restore()
                pth(ctx); ctx.set_source_rgb(*OUT); ctx.set_line_width(11); ctx.stroke()
            return x, f - 480
        if item == "basket":
            if full:
                for i, (dx, dy) in enumerate([(-130, -270), (-45, -290), (45, -285), (130, -270), (-85, -350), (0, -365), (85, -350)]):
                    _shape(ctx, _circ(x + dx, f + dy, 58), COL["red"], 8)
                    _shape(ctx, _ell(x + dx + 12, f + dy - 62, 18, 9, -0.4), COL["green"], 5)
            _shape(ctx, _poly([(x - 230, f - 270), (x + 230, f - 270), (x + 180, f), (x - 180, f)]), COL["brown"])
            ctx.save(); ctx.set_source_rgb(*OUT); ctx.set_line_width(6)
            for k in range(1, 4):
                yy = f - 270 + k * 67; ctx.move_to(x - 225 + k * 12, yy); ctx.line_to(x + 225 - k * 12, yy)
            ctx.stroke(); ctx.restore()
            return x, f - (450 if full else 300)
        if item == "bucket":
            pth = _poly([(x - 170, f - 380), (x + 170, f - 380), (x + 130, f), (x - 130, f)])
            _shape(ctx, pth, COL["yellow"] if var % 2 else COL["pink"])
            if full:
                _shape(ctx, _ell(x, f - 380, 165, 32), COL["blue"], 9)
            else:
                _shape(ctx, _ell(x, f - 380, 165, 32), (0.95, 0.85, 0.6) if var % 2 else (0.95, 0.75, 0.82), 9)
            ctx.save(); ctx.set_source_rgb(*OUT); ctx.set_line_width(10)
            ctx.arc(x, f - 380, 175, math.pi, 2 * math.pi); ctx.stroke(); ctx.restore()
            return x, f - 580
        # toy box
        if full:
            for i, (dx, dy, c) in enumerate([(-120, -330, "red"), (-20, -360, "blue"), (90, -335, "green"), (40, -420, "yellow"), (-80, -415, "purple")]):
                _shape(ctx, _circ(x + dx, f + dy, 62), COL[c], 8)
        _shape(ctx, _rr(x - 230, f - 300, 460, 300, 18), COL["orange"] if var % 2 else COL["blue"])
        _shape(ctx, _rr(x - 60, f - 200, 120, 60, 12), COL["yellow"], 8)
        return x, f - (510 if full else 330)

    def label_pos(self, side, slot, anchor, t):
        return SLOT_X[slot], FLOOR + 150

    def label(self, R, ctx, side, x, y, a):
        if side == "a":
            R.text(ctx, "FULL", x, y, 140 * (0.5 + 0.5 * a), (1.0, 0.45, 0.2))
        else:                                                   # hollow letters: "empty" is empty inside
            ctx.save()
            ctx.select_font_face(C.FONT_FACE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(140 * (0.5 + 0.5 * a))
            e = ctx.text_extents("EMPTY")
            ctx.move_to(x - e.width / 2 - e.x_bearing, y); ctx.text_path("EMPTY")
            ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve()
            ctx.set_source_rgb(*OUT); ctx.set_line_width(7); ctx.stroke()
            ctx.restore()


class UpDown(Pair):
    key, a, b = "up", "up", "down"

    def __init__(self):
        self.pics = pool(); self.bb = {k: _bbox(p) for k, p in self.pics.items()}

    def items(self): return [k for k in self.pics if k not in ("barn", "house")]
    def spoken(self, item): return NAMES[item]

    def draw(self, ctx, item, side, slot, t, var):
        x = SLOT_X[slot]
        if side == "a":
            bob = 18 * math.sin(t * 1.8)
            for dx, dy, r in ((-90, 0, 50), (0, -20, 65), (90, 0, 50), (0, 25, 50)):
                _shape(ctx, _circ(x + dx, 520 + dy + bob, r), (1, 1, 1), 8)
            draw_pic(ctx, self.pics[item], self.bb[item], x, 480 + bob, 280, t)
            return x, 170 + bob
        ctx.save(); ctx.set_source_rgba(0, 0, 0, 0.12); C._ellipse(ctx, x, FLOOR + 8, 150, 18); ctx.fill(); ctx.restore()
        draw_pic(ctx, self.pics[item], self.bb[item], x, FLOOR, 280, t)
        return x, FLOOR - 310

    def label_pos(self, side, slot, anchor, t):
        return (SLOT_X[slot] + (330 if slot == 0 else -330), 260) if side == "a" else (SLOT_X[slot], FLOOR + 150)

    def label(self, R, ctx, side, x, y, a):
        if side == "a":
            R.text(ctx, "UP", x, y - 20 * a, 150 * (0.5 + 0.5 * a), (1.0, 0.45, 0.2))
        else:
            R.text(ctx, "down", x, y + 10 * a, 110 * (0.5 + 0.5 * a), (0.35, 0.75, 0.3))


class FastSlow(Pair):
    """Two lanes; both copies drive/run left to right and wrap round — one zooms, one crawls."""
    key, a, b = "fast", "fast", "slow"
    LANE = (500, 880)
    V = {"a": 430.0, "b": 95.0}       # fast object off screen only ~10 % of the time

    def __init__(self):
        self.pics = pool(); self.bb = {k: _bbox(p) for k, p in self.pics.items()}
        self.t0 = 0.0

    def items(self): return [k for k in self.pics if k not in ("barn", "house", "sun", "sunflower", "apple", "strawberry",
                                                               "banana", "carrot", "pumpkin", "eggplant")]
    def spoken(self, item): return NAMES[item]

    def _x(self, side, t):
        span = W + 300
        return (300 + self.V[side] * (t - self.t0)) % span - 150

    def draw(self, ctx, item, side, slot, t, var):
        x = self._x(side, t)
        f = self.LANE[slot]
        hop = 10 * abs(math.sin(t * (14 if side == "a" else 3)))
        if side == "a":
            ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.8); ctx.set_line_width(10); ctx.set_line_cap(1)
            for k in range(3):
                yy = f - 60 - k * 70
                ctx.move_to(x - 200 - k * 25, yy); ctx.line_to(x - 330 - k * 25, yy)
            ctx.stroke(); ctx.restore()
        draw_pic(ctx, self.pics[item], self.bb[item], x, f - hop, 250, t)
        return x, f - 280

    def label_pos(self, side, slot, anchor, t):
        return anchor[0], self.LANE[slot] + (120 if slot == 1 else 110)

    def label(self, R, ctx, side, x, y, a):
        x = min(max(x, 160), W - 160)
        if side == "a":
            ctx.save(); ctx.translate(x, y); ctx.transform(cairo.Matrix(1, 0, -0.35, 1, 0, 0))
            R.text(ctx, "FAST", 0, 0, 120 * (0.5 + 0.5 * a), (1.0, 0.45, 0.2)); ctx.restore()
        else:
            R.text(ctx, "slow", x, y, 100 * (0.5 + 0.5 * a), (0.35, 0.75, 0.3))


class OpenClosed(Pair):
    key, a, b = "open", "open", "closed"
    rounds = 12
    ITEMS = {"door": ("door", "doors"), "box": ("box", "boxes"), "book": ("book", "books"),
             "umbrella": ("umbrella", "umbrellas"), "window": ("window", "windows"), "eyes": ("bear", "bears")}

    def items(self): return list(self.ITEMS)
    def spoken(self, item): return self.ITEMS[item]
    def q(self, s, pl, w): return f"Which {s} has open eyes?" if s == "bear" and w == "open" else (
        f"Which {s} has closed eyes?" if s == "bear" else f"Which {s} is {w}?")
    def ans(self, s, pl, w): return f"This one! Eyes {w}!" if s == "bear" else f"This one! This {s} is {w}!"
    def other(self, s, pl, w): return f"And these eyes are {w}!" if s == "bear" else f"And this {s} is {w}!"
    def wrong(self, s, pl, w): return f"No, no! These eyes are {w}!" if s == "bear" else f"No, no! This {s} is {w}!"

    def draw(self, ctx, item, side, slot, t, var):
        x, f = SLOT_X[slot], FLOOR
        op = side == "a"
        if item == "door":
            _shape(ctx, _rr(x - 200, f - 520, 400, 520, 10), COL["yellow"] if var % 2 else COL["pink"])
            _shape(ctx, _rr(x - 130, f - 430, 260, 430, 10), (0.25, 0.2, 0.3) if op else COL["brown"])
            if op:
                _shape(ctx, _poly([(x - 130, f - 430), (x - 230, f - 470), (x - 230, f + 30), (x - 130, f)]), COL["brown"])
                _shape(ctx, _circ(x - 210, f - 210, 12), COL["yellow"], 6)
            else:
                _shape(ctx, _circ(x + 90, f - 210, 16), COL["yellow"], 6)
            _shape(ctx, _poly([(x - 240, f - 520), (x, f - 660), (x + 240, f - 520)]), COL["red"])
            return x, f - 680
        if item == "box":
            c = COL["blue"] if var % 2 else COL["orange"]
            if op:
                _shape(ctx, _poly([(x - 170, f - 300), (x + 170, f - 300), (x + 130, f - 360), (x - 130, f - 360)]), (0.3, 0.22, 0.2))
                _shape(ctx, _poly([(x - 170, f - 300), (x - 170, f - 560), (x - 130, f - 600), (x - 130, f - 360)]), c)
                for k, cc in enumerate(("red", "yellow", "green")):
                    _shape(ctx, _circ(x - 60 + k * 60, f - 330 - 12 * math.sin(t * 3 + k), 38), COL[cc], 7)
            else:
                _shape(ctx, _poly([(x - 185, f - 300), (x + 185, f - 300), (x + 185, f - 340), (x - 185, f - 340)]), c)
            _shape(ctx, _rr(x - 170, f - 300, 340, 300, 10), c)
            _shape(ctx, _rr(x - 25, f - 300, 50, 300, 4), COL["red"], 7)
            return x, f - (620 if op else 370)
        if item == "book":
            if op:
                _shape(ctx, _poly([(x - 300, f - 260), (x, f - 230), (x + 300, f - 260), (x + 300, f - 20), (x, f), (x - 300, f - 20)]), COL["red"])
                _shape(ctx, _poly([(x - 280, f - 270), (x - 5, f - 245), (x - 5, f - 25), (x - 280, f - 45)]), (1, 1, 1), 8)
                _shape(ctx, _poly([(x + 280, f - 270), (x + 5, f - 245), (x + 5, f - 25), (x + 280, f - 45)]), (1, 1, 1), 8)
                ctx.save(); ctx.set_source_rgb(0.6, 0.6, 0.7); ctx.set_line_width(6)
                for k in range(4):
                    yy = f - 215 + k * 40
                    ctx.move_to(x - 240, yy - 5); ctx.line_to(x - 40, yy + 10); ctx.move_to(x + 40, yy + 10); ctx.line_to(x + 240, yy - 5)
                ctx.stroke(); ctx.restore()
                return x, f - 300
            _shape(ctx, _rr(x - 170, f - 90, 340, 90, 12), COL["red"])
            _shape(ctx, _rr(x - 150, f - 70, 300, 50, 6), (1, 1, 1), 6)
            _shape(ctx, _rr(x - 170, f - 110, 340, 40, 12), COL["red"])
            return x, f - 140
        if item == "umbrella":
            c = COL["purple"] if var % 2 else COL["blue"]
            _shape(ctx, _rr(x - 8, f - 520, 16, 470, 6), COL["brown"], 7)
            ctx.save(); ctx.set_source_rgb(*OUT); ctx.set_line_width(14); ctx.arc_negative(x - 40, f - 50, 40, 0, math.pi); ctx.stroke(); ctx.restore()
            if op:
                ctx2 = lambda c_: (c_.move_to(x - 300, f - 440), c_.curve_to(x - 260, f - 720, x + 260, f - 720, x + 300, f - 440),
                                   c_.curve_to(x + 250, f - 470, x + 200, f - 470, x + 150, f - 440),
                                   c_.curve_to(x + 100, f - 470, x + 50, f - 470, x, f - 440),
                                   c_.curve_to(x - 50, f - 470, x - 100, f - 470, x - 150, f - 440),
                                   c_.curve_to(x - 200, f - 470, x - 250, f - 470, x - 300, f - 440))
                _shape(ctx, ctx2, c)
                return x, f - 680
            _shape(ctx, lambda c_: (c_.move_to(x, f - 600), c_.curve_to(x + 60, f - 500, x + 50, f - 330, x + 15, f - 250),
                                    c_.line_to(x - 15, f - 250), c_.curve_to(x - 50, f - 330, x - 60, f - 500, x, f - 600)), c)
            return x, f - 620
        if item == "window":
            _shape(ctx, _rr(x - 190, f - 560, 380, 380, 12), COL["brown"])
            _shape(ctx, _rr(x - 160, f - 530, 320, 320, 8), (0.65, 0.85, 1.0))
            ctx.save(); C._rrect(ctx, x - 160, f - 530, 320, 320, 8); ctx.clip()
            _shape(ctx, _circ(x + 70, f - 450, 45), COL["yellow"], 7)
            ctx.restore()
            if op:
                _shape(ctx, _poly([(x - 160, f - 530), (x - 280, f - 560), (x - 280, f - 180), (x - 160, f - 210)]), COL["green"])
                _shape(ctx, _poly([(x + 160, f - 530), (x + 280, f - 560), (x + 280, f - 180), (x + 160, f - 210)]), COL["green"])
            else:
                _shape(ctx, _rr(x - 160, f - 530, 160, 320, 4), COL["green"])
                _shape(ctx, _rr(x, f - 530, 160, 320, 4), COL["green"])
            _shape(ctx, _rr(x - 210, f - 190, 420, 30, 8), COL["brown"], 8)
            return x, f - 590
        # bear eyes
        y = f - 260
        for dx in (-150, 150):
            _shape(ctx, _circ(x + dx, y - 160, 70), COL["brown"])
        _shape(ctx, _circ(x, y, 230), COL["brown"])
        _shape(ctx, _ell(x, y + 70, 100, 75), (1, 1, 1))
        ctx.save(); ctx.set_source_rgb(*OUT); C._ellipse(ctx, x, y + 40, 32, 22); ctx.fill(); ctx.restore()
        for dx in (-85, 85):
            if op:
                F.eye(ctx, x + dx, y - 50, 34, (0, 0), F.blink_amount(t, 3))
            else:
                F.sleepy_eye(ctx, x + dx, y - 50, 34)
        return x, y - 260

    def label_pos(self, side, slot, anchor, t):
        return SLOT_X[slot], FLOOR + 150

    def label(self, R, ctx, side, x, y, a):
        if side == "a":
            R.text(ctx, "OPEN", x, y, 140 * (0.5 + 0.5 * a), (1.0, 0.45, 0.2))
        else:
            R.text(ctx, "closed", x, y, 110 * (0.5 + 0.5 * a), (0.4, 0.4, 0.75))


class InOut(Pair):
    key, a, b = "in", "in", "out"

    def __init__(self):
        self.pics = pool(); self.bb = {k: _bbox(p) for k, p in self.pics.items()}

    def items(self): return [k for k in self.pics if k in (
        "pig", "chick", "cow", "duck", "frog", "crab", "octopus", "turtle", "bear", "apple", "banana", "strawberry",
        "pumpkin", "fish", "starfish", "ladybug", "carrot", "jellyfish")]
    def spoken(self, item): return NAMES[item]
    def q(self, s, pl, w): return f"Which {s} is in the box?" if w == "in" else f"Which {s} is out of the box?"
    def ans(self, s, pl, w): return f"This one! The {s} is in the box!" if w == "in" else f"This one! The {s} is out of the box!"
    def other(self, s, pl, w): return f"And this {s} is in the box!" if w == "in" else f"And this {s} is out of the box!"
    def wrong(self, s, pl, w): return f"No, no! This {s} is in the box!" if w == "in" else f"No, no! This {s} is out of the box!"

    def _box_back(self, ctx, x, c):
        _shape(ctx, _poly([(x - 190, FLOOR - 280), (x + 190, FLOOR - 280), (x + 150, FLOOR - 340), (x - 150, FLOOR - 340)]), (0.32, 0.24, 0.2))

    def _box_front(self, ctx, x, c):
        _shape(ctx, _rr(x - 190, FLOOR - 280, 380, 280, 12), c)
        _shape(ctx, _poly([(x - 190, FLOOR - 280), (x - 250, FLOOR - 380), (x - 150, FLOOR - 340)]), c, 9)
        _shape(ctx, _poly([(x + 190, FLOOR - 280), (x + 250, FLOOR - 380), (x + 150, FLOOR - 340)]), c, 9)

    def draw(self, ctx, item, side, slot, t, var):
        x = SLOT_X[slot]
        c = COL["orange"] if var % 2 else (0.85, 0.65, 0.42)
        pic, bb = self.pics[item], self.bb[item]
        self._box_back(ctx, x, c)
        if side == "a":
            peek = 10 * math.sin(t * 2.2)
            draw_pic(ctx, pic, bb, x, FLOOR - 190 + peek, 300, t)
            self._box_front(ctx, x, c)
            return x, FLOOR - 520 + peek
        self._box_front(ctx, x, c)
        ox = x + (300 if slot == 1 else 300)
        hop = 12 * abs(math.sin(t * 2.5))
        draw_pic(ctx, pic, bb, ox, FLOOR - hop, 230, t)
        return ox, FLOOR - 260 - hop

    def label_pos(self, side, slot, anchor, t):
        return (SLOT_X[slot], FLOOR + 150) if side == "a" else (anchor[0], FLOOR + 150)

    def label(self, R, ctx, side, x, y, a):
        if side == "a":
            R.text(ctx, "IN", x, y, 150 * (0.5 + 0.5 * a), (1.0, 0.45, 0.2))
        else:
            R.text(ctx, "OUT", x, y, 130 * (0.5 + 0.5 * a), (0.3, 0.55, 0.95))


class HotCold(Pair):
    """Different things on each side: (hot thing, cold thing). spoken() returns (hot name, cold name)."""
    key, a, b = "hot", "hot", "cold"
    rounds = 12
    ITEMS = {"fire_ice": ("fire", "ice cube"), "sun_snow": ("sun", "snowflake"), "soup_icecream": ("soup", "ice cream"),
             "tea_snowman": ("teapot", "snowman"), "cocoa_lolly": ("cocoa", "ice lolly")}

    def items(self): return list(self.ITEMS)
    def spoken(self, item): return self.ITEMS[item]
    def intro(self, s, pl): return f"Look! The {s} and the {pl}!"
    def q(self, s, pl, w): return f"Which one is {w}?"
    def ans(self, s, pl, w): return f"This one! The {s if w == 'hot' else pl} is {w}!"
    def other(self, s, pl, w): return f"And the {s if w == 'hot' else pl} is {w}!"
    def wrong(self, s, pl, w): return f"No, no! The {s if w == 'hot' else pl} is {w}!"

    def _steam(self, ctx, x, y, t):
        ctx.save(); ctx.set_source_rgba(0.62, 0.68, 0.80, 0.9); ctx.set_line_width(14); ctx.set_line_cap(1)
        for k in range(3):
            xx = x - 60 + k * 60
            ph = t * 2 + k
            ctx.move_to(xx, y)
            ctx.curve_to(xx + 25 * math.sin(ph), y - 50, xx - 25 * math.sin(ph), y - 100, xx + 15 * math.sin(ph), y - 150)
        ctx.stroke()
        ctx.set_source_rgba(*OUT, 0.35); ctx.set_line_width(3)
        ctx.restore()

    def draw(self, ctx, item, side, slot, t, var):
        x, f = SLOT_X[slot], FLOOR
        hot = side == "a"
        if item == "fire_ice":
            if hot:
                for a_ in (-0.4, 0.4):
                    _shape(ctx, _rr(x - 170, f - 60, 340, 55, 25), COL["brown"])
                fl = 1 + 0.1 * math.sin(t * 8)
                _shape(ctx, lambda c: (c.move_to(x, f - 60 - 330 * fl), c.curve_to(x + 190, f - 250, x + 150, f - 60, x, f - 60),
                                       c.curve_to(x - 150, f - 60, x - 190, f - 250, x, f - 60 - 330 * fl)), COL["orange"])
                _shape(ctx, lambda c: (c.move_to(x, f - 60 - 190 / fl), c.curve_to(x + 90, f - 150, x + 70, f - 70, x, f - 70),
                                       c.curve_to(x - 70, f - 70, x - 90, f - 150, x, f - 60 - 190 / fl)), COL["yellow"], 8)
                return x, f - 420
            _shape(ctx, _rr(x - 150, f - 300, 300, 290, 40), (0.75, 0.9, 1.0))
            _shape(ctx, _rr(x - 110, f - 260, 90, 50, 20), (0.95, 0.99, 1.0), 0.1)
            F.face(ctx, x, f - 150, 90, t=t, seed=12, smile=0.6)
            return x, f - 340
        if item == "sun_snow":
            if hot:
                for k in range(12):
                    a_ = k * math.pi / 6 + t * 0.4
                    _shape(ctx, _poly([(x + 170 * math.cos(a_ - 0.13), f - 300 + 170 * math.sin(a_ - 0.13)),
                                       (x + 250 * math.cos(a_), f - 300 + 250 * math.sin(a_)),
                                       (x + 170 * math.cos(a_ + 0.13), f - 300 + 170 * math.sin(a_ + 0.13))]), COL["orange"], 8)
                _shape(ctx, _circ(x, f - 300, 160), COL["yellow"])
                F.face(ctx, x, f - 295, 120, t=t, seed=13)
                return x, f - 560
            ctx.save(); ctx.translate(x, f - 280); ctx.rotate(t * 0.3)
            for k in range(6):
                ctx.save(); ctx.rotate(k * math.pi / 3)
                _shape(ctx, _rr(-18, -230, 36, 230, 14), (0.82, 0.93, 1.0), 8)
                for d in (-1, 1):
                    _shape(ctx, _poly([(0, -150), (d * 70, -200), (d * 80, -185), (0, -120)]), (0.82, 0.93, 1.0), 7)
                ctx.restore()
            _shape(ctx, _circ(0, 0, 50), (0.82, 0.93, 1.0), 8)
            ctx.restore()
            return x, f - 530
        if item == "soup_icecream":
            if hot:
                _shape(ctx, lambda c: (c.move_to(x - 250, f - 230), c.curve_to(x - 230, f + 10, x + 230, f + 10, x + 250, f - 230), c.close_path()),
                       COL["red"])
                _shape(ctx, _ell(x, f - 230, 250, 40), COL["orange"])
                self._steam(ctx, x, f - 290, t)
                return x, f - 460
            _shape(ctx, _poly([(x - 90, f - 260), (x + 90, f - 260), (x, f)]), COL["orange"])
            for k, cc in enumerate(("pink", "brown")):
                _shape(ctx, _circ(x, f - 300 - k * 120, 95), COL[cc])
            F.face(ctx, x, f - 295, 70, t=t, seed=14, smile=0.6)
            return x, f - 530
        if item == "tea_snowman":
            if hot:
                _shape(ctx, _ell(x + 200, f - 250, 90, 30, -0.7), COL["pink"])
                _shape(ctx, _ell(x, f - 190, 200, 180), COL["pink"])
                _shape(ctx, lambda c: (c.new_sub_path(), c.arc(x - 210, f - 200, 70, math.pi * 0.5, math.pi * 1.5)), COL["pink"])
                _shape(ctx, _ell(x, f - 360, 110, 30), COL["red"])
                _shape(ctx, _circ(x, f - 400, 26), COL["red"], 8)
                F.face(ctx, x, f - 190, 110, t=t, seed=15)
                self._steam(ctx, x + 250, f - 300, t)
                return x + 120, f - 470
            for k, r in enumerate((160, 120, 85)):
                yy = f - 160 - (0, 250, 440)[k]
                _shape(ctx, _circ(x, yy, r), (1, 1, 1))
            _shape(ctx, _poly([(x - 10, f - 595), (x + 90, f - 585), (x - 10, f - 575)]), COL["orange"], 7)
            _shape(ctx, _rr(x - 75, f - 700, 150, 30, 8), COL["blue"], 8)
            _shape(ctx, _rr(x - 50, f - 790, 100, 95, 10), COL["blue"], 8)
            _eyes(ctx, [(x - 35, f - 620), (x + 35, f - 620)], 16, t)
            return x, f - 810
        # cocoa / ice lolly
        if hot:
            _shape(ctx, _rr(x - 150, f - 330, 300, 330, 40), COL["purple"] if var % 2 else COL["red"])
            ctx.save(); ctx.set_source_rgb(*OUT); ctx.set_line_width(22); ctx.arc(x + 160, f - 170, 70, -math.pi / 2, math.pi / 2); ctx.stroke(); ctx.restore()
            _shape(ctx, _ell(x, f - 330, 150, 30), COL["brown"])
            F.face(ctx, x, f - 170, 95, t=t, seed=16)
            self._steam(ctx, x, f - 380, t)
            return x, f - 560
        _shape(ctx, _rr(x - 20, f - 200, 40, 200, 12), (0.96, 0.85, 0.6), 8)
        _shape(ctx, _rr(x - 110, f - 560, 220, 380, 100), COL["pink"] if var % 2 else COL["blue"])
        F.face(ctx, x, f - 390, 85, t=t, seed=17, smile=0.6)
        return x, f - 590

    def label_pos(self, side, slot, anchor, t):
        return SLOT_X[slot], FLOOR + 150

    def label(self, R, ctx, side, x, y, a):
        if side == "a":
            R.text(ctx, "HOT", x, y, 150 * (0.5 + 0.5 * a), (0.95, 0.25, 0.15))
        else:
            R.text(ctx, "COLD", x, y, 130 * (0.5 + 0.5 * a), (0.55, 0.82, 1.0))


PAIRS = {p.key: p for p in (BigSmall, TallShort, LongShort, OneMany, FullEmpty, UpDown, FastSlow, OpenClosed, InOut, HotCold)}


# ================================================================ script & timeline

def _key(text: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in text.lower())[:40] + "_" + hashlib.md5(text.encode()).hexdigest()[:6]


PRAISE = ["Great job!", "Yes!", "Well done!", "Super!", "You got it!"]


@dataclass
class Round:
    item: str
    a_slot: int
    ask_a: bool
    mistake: bool
    var: int
    t_in: float = 0.0
    t_out: float = 0.0
    labels: list = field(default_factory=list)
    bounces: list = field(default_factory=list)
    pointer: list = field(default_factory=list)


@dataclass
class Plan:
    pair: Pair
    rounds: list
    voice: list = field(default_factory=list)
    sfx: list = field(default_factory=list)
    total: float = 0.0
    t_finale: float = 0.0


def intro_line(p): return f"Hi friends! Let's play {p.a} and {p.b} with Happy Bear!"
def outro_line(p): return f"{p.a.capitalize()} and {p.b}! You did it! See you next time!"


def choose(pair: Pair, rnd: random.Random) -> list[Round]:
    items = pair.items(); rnd.shuffle(items)
    n = min(pair.rounds, 16)
    seq = (items * (n // len(items) + 1))[:n]
    mis = set(rnd.sample(range(2, n), max(2, n // 4)))
    out, ask_a = [], rnd.random() < 0.5
    for i, it in enumerate(seq):
        out.append(Round(it, rnd.randrange(2), ask_a, i in mis, rnd.randrange(10)))
        ask_a = (not ask_a) if rnd.random() < 0.7 else ask_a
    return out


def script(pair: Pair, rounds) -> dict:
    L = {}

    def add(x):
        L[_key(x)] = x
    for x in (intro_line(pair), outro_line(pair), f"{pair.a.capitalize()}!", f"{pair.b.capitalize()}!", "This one?", *PRAISE):
        add(x)
    for r in rounds:
        s, pl = pair.spoken(r.item)
        add(pair.intro(s, pl))
        for w in (pair.a, pair.b):
            add(pair.q(s, pl, w)); add(pair.ans(s, pl, w)); add(pair.other(s, pl, w)); add(pair.wrong(s, pl, w))
    return L


def build(pair: Pair, rounds, dur, rnd) -> Plan:
    P = Plan(pair, rounds)
    t = 0.6

    def say(text, gap=0.25):
        nonlocal t
        k = _key(text); P.voice.append((k, t)); t += dur[k] + gap

    say(intro_line(pair), 0.8)
    for r in rounds:
        s, pl = pair.spoken(r.item)
        A, B = ("a", "b") if r.ask_a else ("b", "a")
        wA = pair.a if A == "a" else pair.b
        wB = pair.b if A == "a" else pair.a
        r.t_in = t
        P.sfx.append(("whoosh", t)); t += 1.0
        say(pair.intro(s, pl), 0.3)
        say(pair.q(s, pl, wA), 0.1)
        P.sfx.append(("tick", t)); t += 2.6
        if r.mistake:
            r.pointer.append((t, t + 0.6, None, B)); t += 0.6
            say("This one?", 0.1)
            P.sfx.append(("boing", t)); r.labels.append((t, B)); r.bounces.append((t, B))
            say(pair.wrong(s, pl, wB), 0.2)
            r.pointer.append((t, t + 0.6, B, A)); t += 0.6
        else:
            r.pointer.append((t, t + 0.6, None, A)); t += 0.6
        P.sfx.append(("tada", t)); r.labels.append((t, A)); r.bounces.append((t, A))
        say(pair.ans(s, pl, wA), 0.3)
        if not r.mistake:
            r.pointer.append((t, t + 0.6, A, B)); t += 0.6
            r.labels.append((t, B)); r.bounces.append((t, B)); P.sfx.append(("dip", t))
            say(pair.other(s, pl, wB), 0.3)
        r.bounces.append((t, "a")); P.sfx.append(("boing", t)); say(f"{pair.a.capitalize()}!", 0.15)
        r.bounces.append((t, "b")); P.sfx.append(("dip", t)); say(f"{pair.b.capitalize()}!", 0.2)
        if rnd.random() < 0.6:
            say(rnd.choice(PRAISE), 0.2)
        t += 0.6
        r.t_out = t
    P.t_finale = t
    P.sfx.append(("whoosh", t)); t += 1.0
    say(outro_line(pair), 0.6)
    t += 2.0
    P.total = t
    return P


# ================================================================ rendering

def _ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


BG = {"big": ((0.99, 0.90, 0.72), (1.0, 0.96, 0.86)), "tall": ((0.80, 0.90, 1.0), (0.93, 0.97, 1.0)),
      "long": ((0.95, 0.88, 1.0), (0.99, 0.96, 1.0)), "one": ((1.0, 0.88, 0.90), (1.0, 0.96, 0.96)),
      "full": ((0.86, 0.97, 0.90), (0.95, 1.0, 0.96)), "up": ((0.70, 0.86, 1.0), (0.90, 0.96, 1.0)),
      "fast": ((1.0, 0.93, 0.75), (1.0, 0.98, 0.90)), "open": ((0.92, 0.88, 1.0), (0.98, 0.96, 1.0)),
      "in": ((1.0, 0.92, 0.80), (1.0, 0.97, 0.92)), "hot": ((0.85, 0.92, 1.0), (1.0, 0.92, 0.85))}


class Renderer:
    def __init__(self, P: Plan):
        self.P = P

    def text(self, ctx, txt, x, y, size, col):
        ctx.save()
        ctx.select_font_face(C.FONT_FACE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(max(size, 1))
        e = ctx.text_extents(txt)
        ctx.move_to(x - e.width / 2 - e.x_bearing, y)
        ctx.text_path(txt)
        ctx.set_source_rgb(*OUT); ctx.set_line_width(size * 0.09); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve(); ctx.set_source_rgb(*col); ctx.fill()
        ctx.restore()

    def _bg(self, ctx, t):
        top, bot = BG.get(self.P.pair.key, BG["big"])
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
        ctx.set_source(g); ctx.paint()
        ctx.set_source_rgba(1, 1, 1, 0.45)
        for k in range(24):
            x = (k * 397 + t * 10) % (W + 100) - 50
            y = (k * 211) % (FLOOR - 60)
            ctx.new_sub_path(); ctx.arc(x, y, 14 + (k % 3) * 8, 0, 2 * math.pi)
        ctx.fill()
        if isinstance(self.P.pair, (LongShort, FastSlow)):
            rows = self.P.pair.ROW if isinstance(self.P.pair, LongShort) else self.P.pair.LANE
            for f in rows:
                ctx.set_source_rgb(0.55, 0.80, 0.45) if isinstance(self.P.pair, LongShort) else ctx.set_source_rgb(0.62, 0.62, 0.68)
                ctx.rectangle(0, f, W, 26); ctx.fill()
                if isinstance(self.P.pair, FastSlow):
                    ctx.set_source_rgb(1, 1, 1)
                    for k in range(12):
                        ctx.rectangle(k * 170 + 30, f + 10, 80, 6)
                    ctx.fill()
            ctx.set_source_rgb(0.55, 0.80, 0.45); ctx.rectangle(0, rows[-1] + 26, W, H); ctx.fill()
        else:
            ctx.set_source_rgb(0.55, 0.80, 0.45); ctx.rectangle(0, FLOOR, W, H - FLOOR); ctx.fill()
            ctx.set_source_rgb(0.47, 0.72, 0.38); ctx.rectangle(0, FLOOR, W, 10); ctx.fill()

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
        if P.rounds and t < P.rounds[0].t_in:
            self._title(ctx, t)
        elif t >= P.t_finale:
            self._title(ctx, t, finale=True)
        else:
            r = next((r for r in P.rounds if t < r.t_out), P.rounds[-1])
            self._round(ctx, r, t)
        buf = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4)
        return buf[:, :, [2, 1, 0]].copy()

    def _title(self, ctx, t, finale=False):
        p = self.P.pair
        t0 = self.P.t_finale if finale else 0.6
        a = _ease((t - t0) / 0.6)
        p.label(self, ctx, "a", W * 0.36, 560, a)
        self.text(ctx, "and", W * 0.52, 520, 80, (0.3, 0.55, 0.95))
        p.label(self, ctx, "b", W * 0.68, 560, _ease((t - t0 - 0.5) / 0.6))
        if isinstance(p, (LongShort, FastSlow)):
            pass

    def _round(self, ctx, r, t):
        p = self.P.pair
        u_in = _ease((t - r.t_in) / 0.7)
        u_out = _ease((t - (r.t_out - 0.5)) / 0.5)
        slide = (1 - u_in) * 1400 - u_out * 1700
        if isinstance(p, FastSlow) and abs(r.t_in - p.t0) > 1e-6:
            p.t0 = r.t_in
        anchors = {}
        for side in ("a", "b"):
            slot = r.a_slot if side == "a" else 1 - r.a_slot
            bnc = self._bounce(r.bounces, side, t)
            ctx.save()
            ctx.translate(slide, -bnc * 40)
            anchors[side] = p.draw(ctx, r.item, side, slot, t, r.var)
            ctx.restore()
            lab = [lt for lt, w in r.labels if w == side and lt <= t]
            if lab:
                lx, ly = p.label_pos(side, slot, anchors[side], t)
                ctx.save(); ctx.translate(slide, 0)
                p.label(self, ctx, side, lx, ly, _ease((t - lab[0]) / 0.35))
                ctx.restore()
        self._pointer(ctx, r, t, anchors, slide)

    def _pointer(self, ctx, r, t, anchors, slide):
        if not r.pointer or t < r.pointer[0][0]:
            return
        X = dict(anchors); X[None] = (W / 2, 240.0)
        x, y = X[None]
        for t0, t1, a, b in r.pointer:
            if t >= t0:
                u = _ease((t - t0) / (t1 - t0))
                x = X[a][0] + (X[b][0] - X[a][0]) * u
                y = X[a][1] + (X[b][1] - X[a][1]) * u
        y = max(y, 160) - 16 * abs(math.sin(t * 4.0))
        ctx.save(); ctx.translate(x + slide, y)
        ctx.move_to(0, 0); ctx.line_to(-55, -70); ctx.line_to(-22, -70); ctx.line_to(-22, -150)
        ctx.line_to(22, -150); ctx.line_to(22, -70); ctx.line_to(55, -70); ctx.close_path()
        ctx.set_source_rgb(*OUT); ctx.set_line_width(12); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
        ctx.set_source_rgb(1.0, 0.36, 0.42); ctx.fill()
        ctx.restore()
