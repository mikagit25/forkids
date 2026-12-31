"""Picture sets for the coloring game (owner 31.12.2026: the coloring pilot gathers views → make it a series).

Each theme = 8 code-drawn pictures (picture space 1000 x 800) in the same Region/Picture format as coloring.py.
Every object has one clear, real colour so the question "What colour is the banana?" has one right answer;
the silly-mistake colour is always clearly wrong.
"""
from __future__ import annotations

import math

from .coloring import OUTLINE, Picture, Region, _ellipse, _poly


def _circ(ctx, cx, cy, r):
    ctx.new_sub_path(); ctx.arc(cx, cy, r, 0, 2 * math.pi)


def _seeds(pts, col=OUTLINE, rx=9, ry=15):
    def f(ctx, t, alive):
        ctx.save(); ctx.set_source_rgb(*col)
        for x, y, a in pts:
            _ellipse(ctx, x, y, rx, ry, a); ctx.fill()
        ctx.restore()
    return f


def _strokes(segs, w=7):
    def f(ctx, t, alive):
        ctx.save(); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(w); ctx.set_line_cap(1)
        for (x0, y0), (x1, y1) in segs:
            ctx.move_to(x0, y0); ctx.line_to(x1, y1)
        ctx.stroke(); ctx.restore()
    return f


# ---------------------------------------------------------------- fruits & veggies

def banana_body(ctx):
    ctx.move_to(250, 235)
    ctx.curve_to(240, 560, 600, 720, 830, 470)
    ctx.curve_to(845, 445, 830, 420, 800, 432)
    ctx.curve_to(600, 585, 340, 520, 320, 235)
    ctx.close_path()


def banana_stem(ctx):
    _poly(ctx, [(252, 228), (318, 228), (308, 160), (258, 158)])


def straw_body(ctx):
    ctx.move_to(500, 260)
    ctx.curve_to(700, 210, 820, 340, 760, 480); ctx.curve_to(700, 620, 560, 720, 500, 745)
    ctx.curve_to(440, 720, 300, 620, 240, 480); ctx.curve_to(180, 340, 300, 210, 500, 260)
    ctx.close_path()


def straw_leaves(ctx):
    pts = []
    for k in range(12):
        a = math.pi + k * math.pi / 11
        r = 165 if k % 2 == 0 else 55
        pts.append((500 + r * math.cos(a), 262 + 0.55 * r * math.sin(a) + (25 if k % 2 == 0 else 0)))
    _poly(ctx, pts)
    _poly(ctx, [(488, 215), (478, 120), (508, 112), (516, 215)])


STRAW_SEEDS = [(x, y, 0.2 * (x - 500) / 200) for x, y in
               ((380, 380), (500, 360), (620, 380), (330, 480), (440, 470), (560, 470), (670, 480),
                (400, 570), (500, 580), (600, 570), (460, 660), (540, 660))]


def carrot_body(ctx):
    ctx.move_to(380, 290); ctx.curve_to(450, 255, 580, 255, 640, 295)
    ctx.curve_to(620, 440, 545, 630, 480, 750); ctx.curve_to(445, 620, 400, 450, 380, 290)
    ctx.close_path()


def carrot_top(ctx):
    _ellipse(ctx, 440, 160, 38, 95, -0.45)
    _ellipse(ctx, 510, 135, 40, 100, 0.0)
    _ellipse(ctx, 580, 160, 38, 95, 0.45)


GRAPES = [(500 + (i - (3 - row) / 2) * 112, 310 + row * 100) for row in range(4) for i in range(4 - row)]


def grapes_body(ctx):
    for x, y in GRAPES:
        _circ(ctx, x, y, 62)


def grapes_stem(ctx):
    _poly(ctx, [(488, 246), (472, 150), (502, 144), (516, 246)])


def grapes_leaf(ctx):
    _ellipse(ctx, 640, 170, 95, 46, -0.3)


def pumpkin_body(ctx):
    _ellipse(ctx, 360, 490, 135, 170)
    _ellipse(ctx, 640, 490, 135, 170)
    _ellipse(ctx, 500, 480, 150, 190)


def pumpkin_stem(ctx):
    _poly(ctx, [(472, 300), (482, 190), (532, 180), (530, 300)])


def pumpkin_leaf(ctx):
    _ellipse(ctx, 640, 235, 75, 36, -0.35)


def melon_rind(ctx):
    ctx.new_sub_path()
    ctx.arc(500, 300, 370, 0, math.pi); ctx.arc_negative(500, 300, 312, math.pi, 0); ctx.close_path()


def melon_flesh(ctx):
    ctx.new_sub_path(); ctx.arc(500, 300, 312, 0, math.pi); ctx.close_path()


MELON_SEEDS = [(x, y, 0.35 * (x - 500) / 200) for x, y in
               ((330, 380), (420, 440), (500, 470), (580, 440), (670, 380), (380, 520), (500, 560), (620, 520))]


def cherry_fruit(ctx):
    _circ(ctx, 380, 530, 112)
    _circ(ctx, 625, 550, 112)


def cherry_stems(ctx):
    _poly(ctx, [(372, 420), (500, 168), (528, 168), (402, 420)])
    _poly(ctx, [(612, 440), (514, 172), (542, 166), (642, 440)])


def cherry_leaf(ctx):
    _ellipse(ctx, 650, 150, 90, 42, -0.25)


def eggplant_body(ctx):
    ctx.move_to(470, 300); ctx.curve_to(330, 330, 250, 560, 330, 690)
    ctx.curve_to(400, 785, 625, 765, 685, 640); ctx.curve_to(745, 520, 640, 330, 560, 300)
    ctx.close_path()


def eggplant_cap(ctx):
    _poly(ctx, [(400, 315), (465, 262), (492, 215), (490, 130), (522, 126), (526, 215), (555, 262), (625, 315),
                (560, 335), (515, 310), (470, 340)])


def fruits() -> list[Picture]:
    return [
        Picture("banana", "Look! It's a banana!", [
            Region("body", "yellow", banana_body, (430, 560), ask="What colour is the banana?"),
            Region("stem", "brown", banana_stem, (285, 195), quick="And the stem... brown!"),
        ], ("body", "blue", "Oops! A blue banana? No, no! Bananas are yellow!"), "Yummy! A yellow banana!",
            face=(520, 560, 95)),
        Picture("strawberry", "Mmm! A strawberry!", [
            Region("body", "red", straw_body, (500, 520), ask="What colour is the strawberry?"),
            Region("leaves", "green", straw_leaves, (380, 270), ask="And the leaves on top?"),
        ], ("body", "purple", "A purple strawberry? Silly brush! Strawberries are red!"), "So sweet! A red strawberry!",
            face=(500, 500, 120), extra=_seeds(STRAW_SEEDS, (1.0, 0.92, 0.55))),
        Picture("carrot", "Crunch, crunch! A carrot!", [
            Region("body", "orange", carrot_body, (500, 420), ask="What colour is the carrot?"),
            Region("top", "green", carrot_top, (510, 120), ask="And the leaves? What colour?"),
        ], ("body", "pink", "Hmm, a pink carrot? No! Carrots are orange!"), "Crunchy! An orange carrot!",
            face=(510, 390, 95), extra=_strokes([((420, 470), (455, 465)), ((560, 540), (525, 535)), ((450, 620), (478, 618))])),
        Picture("grapes", "Here are some grapes!", [
            Region("grapes", "purple", grapes_body, (500, 420), ask="What colour are the grapes?"),
            Region("stem", "brown", grapes_stem, (494, 200), quick="The stem... brown!"),
            Region("leaf", "green", grapes_leaf, (640, 170), ask="And the leaf?"),
        ], ("grapes", "orange", "Orange grapes? Oh no! These grapes are purple!"), "Wow! Purple grapes!"),
        Picture("pumpkin", "A big round pumpkin!", [
            Region("body", "orange", pumpkin_body, (500, 520), ask="What colour is the pumpkin?"),
            Region("stem", "brown", pumpkin_stem, (505, 240), quick="The stem... brown!"),
            Region("leaf", "green", pumpkin_leaf, (640, 235), quick="And the leaf... green!"),
        ], ("body", "blue", "A blue pumpkin? Hmm... Pumpkins are orange!"), "What a big orange pumpkin!",
            face=(500, 500, 130), extra=_strokes([((360, 360), (380, 620)), ((640, 360), (620, 620))], 6)),
        Picture("watermelon", "Look! A slice of watermelon!", [
            Region("flesh", "red", melon_flesh, (500, 420), ask="What colour is inside the watermelon?"),
            Region("rind", "green", melon_rind, (500, 640), ask="And the outside? What colour?"),
        ], ("flesh", "blue", "Blue watermelon? Silly brush! It's red inside!"), "Juicy! A watermelon slice!",
            face=(500, 400, 100), extra=_seeds(MELON_SEEDS)),
        Picture("cherries", "Two little cherries!", [
            Region("fruit", "red", cherry_fruit, (380, 540), ask="What colour are the cherries?"),
            Region("stems", "brown", cherry_stems, (470, 260), quick="The stems... brown!"),
            Region("leaf", "green", cherry_leaf, (650, 150), quick="And the leaf... green!"),
        ], ("fruit", "yellow", "Yellow cherries? No, no! These cherries are red!"), "Two happy red cherries!",
            face=(380, 535, 90)),
        Picture("eggplant", "What's this? An eggplant!", [
            Region("body", "purple", eggplant_body, (480, 560), ask="What colour is the eggplant?"),
            Region("cap", "green", eggplant_cap, (510, 290), ask="And the little cap on top?"),
        ], ("body", "yellow", "A yellow eggplant? Hmm... Eggplants are purple!"), "Hooray! A purple eggplant!",
            face=(490, 560, 110)),
    ]


# ---------------------------------------------------------------- shared extras

def _eyes(pts, r=26):
    """Eyes without a mouth (beaks/snouts), they blink once the picture is alive."""
    from . import face as F

    def f(ctx, t, alive):
        o = F.blink_amount(t, 11) if alive else 1.0
        for x, y in pts:
            F.eye(ctx, x, y, r, (0, 0), o)
    return f


def _wheels(ws):
    def f(ctx, t, alive):
        ctx.save()
        for x, y, r in ws:
            a = t * 3 if alive else 0.0
            _circ(ctx, x, y, r); ctx.set_source_rgb(0.20, 0.19, 0.24); ctx.fill()
            _circ(ctx, x, y, r * 0.45); ctx.set_source_rgb(0.82, 0.82, 0.86); ctx.fill()
            ctx.set_source_rgb(0.45, 0.45, 0.5); ctx.set_line_width(5)
            for k in range(3):
                b = a + k * 2 * math.pi / 3
                ctx.move_to(x, y); ctx.line_to(x + r * 0.42 * math.cos(b), y + r * 0.42 * math.sin(b))
            ctx.stroke()
        ctx.restore()
    return f


def _chain(*fs):
    def f(ctx, t, alive):
        for g in fs:
            g(ctx, t, alive)
    return f


def _white(paths):
    """Fixed white details with an outline (windows, eyes of vehicles)."""
    def f(ctx, t, alive):
        ctx.save()
        for pth in paths:
            pth(ctx)
        ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(10); ctx.stroke_preserve()
        ctx.set_source_rgb(0.93, 0.97, 1.0); ctx.fill()
        ctx.restore()
    return f


def _rect(x, y, w, h, r=18):
    from .coloring import _rrect

    def f(ctx):
        _rrect(ctx, x, y, w, h, r)
    return f


def _ground(y=700, h=70):
    return lambda ctx: _rect(70, y, 860, h, 30)(ctx)


def _water(y=600):
    def f(ctx):
        ctx.move_to(70, y)
        for k in range(8):
            x = 70 + k * 107.5
            ctx.curve_to(x + 27, y - 28, x + 80, y - 28, x + 107.5, y)
        ctx.line_to(930, 770); ctx.line_to(70, 770); ctx.close_path()
    return f


# ---------------------------------------------------------------- farm

def pig_body(ctx):
    _ellipse(ctx, 540, 470, 230, 150)
    _circ(ctx, 300, 390, 135)
    _poly(ctx, [(215, 300), (205, 200), (290, 262)]); _poly(ctx, [(330, 258), (395, 190), (400, 290)])
    for x in (400, 470, 600, 670):
        _rect(x - 28, 560, 56, 140, 20)(ctx)


def pig_snout(ctx):
    _ellipse(ctx, 300, 455, 58, 40)


def pig_tail(ctx, t, alive):
    ctx.save(); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(10)
    ctx.move_to(768, 440); ctx.curve_to(830, 400, 850, 470, 810, 470); ctx.curve_to(780, 470, 800, 420, 840, 420); ctx.stroke()
    for x in (282, 318):
        _ellipse(ctx, x, 455, 9, 14); ctx.fill()
    ctx.restore()


def chick_body(ctx):
    _circ(ctx, 500, 430, 210)
    _ellipse(ctx, 690, 470, 70, 50, -0.5)


def chick_beak(ctx):
    _poly(ctx, [(455, 450), (545, 450), (500, 515)])


def chick_feet(ctx):
    for x in (420, 580):
        _poly(ctx, [(x - 15, 632), (x + 15, 632), (x + 15, 680), (x + 60, 710), (x - 60, 710), (x - 15, 680)])


def cow_body(ctx):
    _ellipse(ctx, 560, 440, 250, 140)
    _ellipse(ctx, 290, 350, 110, 125)
    _ellipse(ctx, 175, 285, 55, 28, 0.4); _ellipse(ctx, 405, 285, 55, 28, -0.4)
    for x in (390, 470, 640, 720):
        _rect(x - 28, 520, 56, 160, 20)(ctx)


def cow_udder(ctx):
    _ellipse(ctx, 560, 585, 55, 35)


def duck_body(ctx):
    _ellipse(ctx, 560, 470, 230, 130)
    _ellipse(ctx, 410, 400, 70, 95)
    _circ(ctx, 370, 300, 100)
    ctx.move_to(770, 430); ctx.line_to(840, 360); ctx.line_to(790, 480); ctx.close_path()


def duck_beak(ctx):
    _ellipse(ctx, 255, 315, 62, 26, 0.1)


def ladybug_leaf(ctx):
    _ellipse(ctx, 500, 460, 400, 240, -0.08)


def ladybug_body(ctx):
    _circ(ctx, 500, 480, 175)


def ladybug_extra(ctx, t, alive):
    from . import face as F
    ctx.save(); ctx.set_source_rgb(*OUTLINE)
    ctx.new_sub_path(); ctx.arc(500, 320, 85, math.pi, 2 * math.pi); ctx.close_path(); ctx.fill()
    ctx.set_line_width(9); ctx.move_to(500, 320); ctx.line_to(500, 650); ctx.stroke()
    for x, y, r in ((420, 420, 32), (585, 410, 28), (410, 540, 30), (590, 545, 34), (500, 600, 0)):
        if r:
            _circ(ctx, x, y, r); ctx.fill()
    ctx.move_to(470, 245); ctx.curve_to(450, 200, 420, 190, 400, 200); ctx.move_to(530, 245); ctx.curve_to(550, 200, 580, 190, 600, 200)
    ctx.set_line_width(7); ctx.stroke()
    o = F.blink_amount(t, 5) if alive else 1.0
    for x in (468, 532):
        F.eye(ctx, x, 290, 20, (0, 0), o)
    ctx.restore()


def frog_pond(ctx):
    _ellipse(ctx, 500, 690, 400, 75)


def frog_body(ctx):
    _ellipse(ctx, 500, 500, 240, 165)
    _circ(ctx, 395, 335, 70); _circ(ctx, 605, 335, 70)
    _ellipse(ctx, 330, 640, 90, 35); _ellipse(ctx, 670, 640, 90, 35)


def frog_face(ctx, t, alive):
    from . import face as F
    o = F.blink_amount(t, 4) if alive else 1.0
    for x in (395, 605):
        F.eye(ctx, x, 330, 36, (0, 0), o)
    ctx.save(); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(9); ctx.set_line_cap(1)
    ctx.move_to(400, 470); ctx.curve_to(450, 530, 550, 530, 600, 470); ctx.stroke(); ctx.restore()


def barn_walls(ctx):
    ctx.rectangle(270, 360, 460, 330)


def barn_roof(ctx):
    _poly(ctx, [(230, 375), (500, 175), (770, 375)])


def barn_door(ctx):
    ctx.rectangle(420, 500, 160, 190)


def barn_extra(ctx, t, alive):
    ctx.save(); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(9)
    ctx.move_to(420, 500); ctx.line_to(580, 690); ctx.move_to(580, 500); ctx.line_to(420, 690); ctx.stroke(); ctx.restore()


def sunflower_petals(ctx):
    for k in range(12):
        a = k * math.pi / 6
        _ellipse(ctx, 500 + 140 * math.cos(a), 300 + 140 * math.sin(a), 70, 34, a)


def sunflower_center(ctx):
    _circ(ctx, 500, 300, 100)


def sunflower_stem(ctx):
    _poly(ctx, [(488, 440), (512, 440), (516, 760), (484, 760)])
    _ellipse(ctx, 590, 610, 90, 36, -0.5); _ellipse(ctx, 410, 660, 90, 36, 0.5)


def farm() -> list[Picture]:
    return [
        Picture("pig", "Oink, oink! It's a little pig!", [
            Region("mud", "brown", lambda c: _ellipse(c, 540, 715, 360, 45), (760, 720), quick="The mud... brown!"),
            Region("pig", "pink", pig_body, (560, 450), ask="What colour is the pig?"),
            Region("snout", "pink", pig_snout, (300, 455), quick="And the nose... pink!"),
        ], ("pig", "green", "A green pig? Oh no! Pigs are pink!"), "Oink! A happy pink pig!",
            face=(300, 360, 85), extra=pig_tail),
        Picture("chick", "Peep, peep! A little chick!", [
            Region("body", "yellow", chick_body, (500, 470), ask="What colour is the chick?"),
            Region("beak", "orange", chick_beak, (500, 470), ask="And the beak?"),
            Region("feet", "orange", chick_feet, (420, 690), quick="The feet... orange!"),
        ], ("body", "blue", "A blue chick? Silly brush! Chicks are yellow!"), "Peep! A fluffy yellow chick!",
            extra=_eyes([(430, 380), (570, 380)], 30)),
        Picture("cow", "Moo! Here's a cow!", [
            Region("grass", "green", _ground(680, 80), (820, 720), quick="The grass... green!"),
            Region("cow", "brown", cow_body, (580, 430), ask="What colour is this cow?"),
            Region("udder", "pink", cow_udder, (560, 585), quick="And here... pink!"),
        ], ("cow", "blue", "A blue cow? Hmm... This cow is brown!"), "Moo! A lovely brown cow!", face=(290, 345, 90)),
        Picture("duck", "Quack, quack! A duck in the pond!", [
            Region("water", "blue", _water(560), (800, 690), ask="What colour is the water?"),
            Region("duck", "yellow", duck_body, (560, 470), ask="And the duck?"),
            Region("beak", "orange", duck_beak, (255, 315), quick="The beak... orange!"),
        ], ("duck", "purple", "A purple duck? No, no! Our duck is yellow!"), "Quack! Swim, little duck!",
            extra=_eyes([(380, 280)], 26)),
        Picture("ladybug", "Look! A ladybug on a leaf!", [
            Region("leaf", "green", ladybug_leaf, (230, 470), ask="What colour is the leaf?"),
            Region("body", "red", ladybug_body, (500, 480), ask="And the ladybug?"),
        ], ("body", "blue", "A blue ladybug? Oh no! Ladybugs are red!"), "Hello, little red ladybug!", extra=ladybug_extra),
        Picture("frog", "Ribbit! A frog by the pond!", [
            Region("pond", "blue", frog_pond, (780, 700), quick="The water... blue!"),
            Region("frog", "green", frog_body, (500, 520), ask="What colour is the frog?"),
        ], ("frog", "pink", "A pink frog? Silly brush! Frogs are green!"), "Ribbit! Jump, little frog!", extra=frog_face),
        Picture("barn", "Here is the big red barn!", [
            Region("grass", "green", _ground(690, 70), (820, 725), quick="The grass... green!"),
            Region("walls", "red", barn_walls, (340, 600), ask="What colour is the barn?"),
            Region("roof", "brown", barn_roof, (500, 300), ask="And the roof?"),
            Region("door", "yellow", barn_door, (500, 560), quick="The door... yellow!"),
        ], ("walls", "purple", "A purple barn? Hmm... The barn is red!"), "What a big red barn!", extra=barn_extra),
        Picture("sunflower", "A tall sunflower!", [
            Region("stem", "green", sunflower_stem, (500, 600), quick="The stem and leaves... green!"),
            Region("petals", "yellow", sunflower_petals, (640, 300), ask="What colour are the petals?"),
            Region("center", "brown", sunflower_center, (500, 300), ask="And the middle?"),
        ], ("petals", "blue", "Blue petals? Oh no! Sunflowers are yellow!"), "A happy yellow sunflower!", face=(500, 305, 85)),
    ]


# ---------------------------------------------------------------- under the sea

def sand(ctx):
    _rect(70, 690, 860, 80, 30)(ctx)


def crab_body(ctx):
    _ellipse(ctx, 500, 480, 210, 135)
    for sx in (-1, 1):
        _circ(ctx, 500 + sx * 260, 300, 75)
        _poly(ctx, [(500 + sx * 190, 420), (500 + sx * 245, 360), (500 + sx * 275, 375), (500 + sx * 215, 450)])
        for k in range(3):
            y = 520 + k * 45
            _poly(ctx, [(500 + sx * 190, y), (500 + sx * 300, y + 50), (500 + sx * 290, y + 70), (500 + sx * 180, y + 28)])


def crab_extra(ctx, t, alive):
    ctx.save(); ctx.set_source_rgb(*OUTLINE)
    for sx in (-1, 1):                                     # claw notch
        _poly(ctx, [(500 + sx * 260, 300), (500 + sx * 330, 255), (500 + sx * 330, 290)]); ctx.fill()
    ctx.restore()


def _tube(ctx, p0, p1, p2, p3, w0, w1, n=40):
    """A tapering tube along a cubic Bezier, as one filled polygon (tentacles)."""
    def bz(t):
        u = 1 - t
        return (u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1])
    L, R = [], []
    for i in range(n + 1):
        t = i / n
        x, y = bz(t); x2, y2 = bz(min(1, t + 0.01)) if t < 1 else bz(t)
        if t >= 1:
            x0, y0 = bz(0.99); dx, dy = x - x0, y - y0
        else:
            dx, dy = x2 - x, y2 - y
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d
        w = w0 + (w1 - w0) * t
        L.append((x + nx * w, y + ny * w)); R.append((x - nx * w, y - ny * w))
    pts = L + R[::-1]
    area = sum(pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1] for i in range(len(pts)))
    _poly(ctx, pts if area < 0 else pts[::-1])          # same winding as arcs, so overlaps never cancel to holes
    _circ(ctx, *bz(1.0), w1)


def octo_body(ctx):
    for k in range(6):
        f = (k - 2.5) / 2.5
        x0 = 500 + f * 130
        _tube(ctx, (x0, 400), (x0 + f * 60, 520), (x0 + f * 200 - 40 * f, 560), (x0 + f * 230, 690 - 40 * abs(f)), 34, 15)
    _ellipse(ctx, 500, 320, 190, 170)


def octo_bubbles(ctx):
    for cx, cy, r in ((800, 230, 40), (850, 140, 28), (780, 80, 18), (180, 200, 30)):
        _circ(ctx, cx, cy, r)


def whale_body(ctx):
    ctx.move_to(180, 450)
    ctx.curve_to(180, 270, 420, 230, 560, 300)
    ctx.curve_to(660, 350, 700, 420, 760, 400)
    ctx.curve_to(780, 330, 820, 300, 880, 290); ctx.curve_to(860, 360, 850, 400, 880, 470)
    ctx.curve_to(820, 470, 790, 450, 760, 440)
    ctx.curve_to(700, 560, 520, 590, 380, 580)
    ctx.curve_to(240, 570, 180, 520, 180, 450); ctx.close_path()


def whale_spout(ctx):
    for cx, cy, r in ((330, 170, 30), (290, 120, 24), (370, 120, 24), (330, 90, 20)):
        _circ(ctx, cx, cy, r)
    _poly(ctx, [(320, 245), (340, 245), (335, 195), (325, 195)])


def star_body(ctx):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = 290 if k % 2 == 0 else 120
        pts.append((500 + r * math.cos(a), 420 + r * math.sin(a)))
    _poly(ctx, pts)


def turtle_body(ctx):
    _circ(ctx, 760, 430, 85)
    for x, y in ((330, 570), (650, 570), (300, 450)):
        _ellipse(ctx, x, y, 70, 45, 0.3 if x > 500 else -0.3)
    _poly(ctx, [(240, 470), (180, 500), (250, 510)])


def turtle_shell(ctx):
    ctx.new_sub_path(); ctx.arc(490, 520, 250, math.pi, 2 * math.pi); ctx.close_path()


def turtle_extra(ctx, t, alive):
    ctx.save(); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(8)
    _poly(ctx, [(420, 380), (560, 380), (600, 470), (380, 470)]); ctx.stroke()
    for (a, b) in (((420, 380), (360, 310)), ((560, 380), (620, 310)), ((380, 470), (290, 480)), ((600, 470), (690, 480))):
        ctx.move_to(*a); ctx.line_to(*b)
    ctx.stroke(); ctx.restore()
    _eyes([(790, 405)], 22)(ctx, t, alive)


def jelly_body(ctx):
    ctx.new_sub_path(); ctx.arc(500, 380, 220, math.pi, 2 * math.pi)
    ctx.curve_to(700, 430, 300, 430, 280, 380); ctx.close_path()
    for k in range(5):
        x0 = 350 + k * 75
        ctx.move_to(x0 - 14, 415)
        ctx.curve_to(x0 - 50, 500, x0 + 40, 580, x0 - 10, 700)
        ctx.curve_to(x0 + 22, 600, x0 - 20, 500, x0 + 14, 415); ctx.close_path()


def sub_body(ctx):
    _ellipse(ctx, 500, 450, 300, 150)
    _rect(420, 230, 150, 110, 30)(ctx)
    _poly(ctx, [(470, 230), (470, 150), (520, 150), (520, 170), (495, 170), (495, 230)])
    _poly(ctx, [(800, 450), (870, 380), (870, 520)])


def sub_windows(ctx):
    for x in (360, 500, 640):
        _circ(ctx, x, 450, 48)


def boat_hull(ctx):
    _poly(ctx, [(220, 520), (780, 520), (700, 640), (300, 640)])


def boat_sail(ctx):
    _poly(ctx, [(520, 160), (520, 490), (760, 490)])
    _poly(ctx, [(490, 220), (490, 490), (300, 490)])


def boat_extra(ctx, t, alive):
    ctx.save(); ctx.set_source_rgb(*OUTLINE); ctx.rectangle(497, 150, 16, 375); ctx.fill(); ctx.restore()


def sea() -> list[Picture]:
    return [
        Picture("crab", "Snip, snap! A little crab!", [
            Region("sand", "yellow", sand, (820, 730), quick="The sand... yellow!"),
            Region("crab", "red", crab_body, (500, 480), ask="What colour is the crab?"),
        ], ("crab", "green", "A green crab? Hmm... This crab is red!"), "Snip, snap! A red crab!",
            face=(500, 480, 110), extra=crab_extra),
        Picture("octopus", "Wiggle, wiggle! An octopus!", [
            Region("octopus", "purple", octo_body, (500, 330), ask="Let's color the octopus. Which colour? Purple!"),
            Region("bubbles", "blue", octo_bubbles, (800, 230), quick="And the bubbles... blue!"),
        ], ("octopus", "brown", "A brown octopus? Oh no! Let's make it purple!"), "Wiggle! A purple octopus!",
            face=(500, 330, 130)),
        Picture("whale", "Splash! A big whale!", [
            Region("whale", "blue", whale_body, (420, 420), ask="What colour is the whale?"),
            Region("spout", "blue", whale_spout, (330, 150), quick="And the water... blue!"),
        ], ("whale", "orange", "An orange whale? Silly brush! The whale is blue!"), "Splash! A big blue whale!",
            extra=_eyes([(300, 400)], 26)),
        Picture("starfish", "Look! A starfish on the sand!", [
            Region("sand", "yellow", sand, (820, 730), quick="The sand... yellow!"),
            Region("star", "orange", star_body, (500, 420), ask="What colour is the starfish?"),
        ], ("star", "green", "A green starfish? No, no! Our starfish is orange!"), "Hello, orange starfish!",
            face=(500, 430, 100)),
        Picture("turtle", "Here comes a sea turtle!", [
            Region("body", "green", turtle_body, (760, 430), ask="What colour is the turtle's head and feet?"),
            Region("shell", "brown", turtle_shell, (490, 420), ask="And the shell?"),
        ], ("shell", "pink", "A pink shell? Hmm... The shell is brown!"), "Swim, swim, little turtle!", extra=turtle_extra),
        Picture("jellyfish", "A wobbly jellyfish!", [
            Region("jelly", "pink", jelly_body, (500, 300), ask="Let's make the jellyfish pink! What colour? Pink!"),
        ], ("jelly", "brown", "A brown jellyfish? Oh no! Let's make it pink!"), "Wobble, wobble! A pink jellyfish!",
            face=(500, 320, 110)),
        Picture("submarine", "Beep beep! A yellow submarine!", [
            Region("body", "yellow", sub_body, (500, 520), ask="What colour is the submarine?"),
            Region("windows", "blue", sub_windows, (500, 450), quick="The windows... blue!"),
        ], ("body", "pink", "A pink submarine? Silly brush! It's a yellow submarine!"), "Down we go! Bubble, bubble!"),
        Picture("boat", "A little boat on the sea!", [
            Region("water", "blue", _water(620), (820, 700), ask="What colour is the sea?"),
            Region("hull", "brown", boat_hull, (500, 580), ask="And the boat?"),
            Region("sails", "red", boat_sail, (620, 400), quick="The sails... red!"),
        ], ("water", "pink", "A pink sea? Oh no! The sea is blue!"), "Sail away, little boat!", extra=boat_extra),
    ]


# ---------------------------------------------------------------- vehicles

def bus_body(ctx):
    _rect(130, 300, 740, 300, 40)(ctx)


def bus_windows(ctx):
    for x in (170, 300, 430, 560):
        _rect(x, 340, 105, 100, 16)(ctx)
    _rect(700, 340, 130, 170, 16)(ctx)


def truck_body(ctx):
    _rect(120, 330, 520, 260, 24)(ctx)
    _rect(640, 380, 240, 210, 30)(ctx)


def truck_ladder(ctx):
    _rect(140, 270, 470, 30, 10)(ctx)
    for x in (180, 260, 340, 420, 500, 580):
        ctx.rectangle(x, 240, 18, 90)


def truck_windows(ctx):
    _rect(690, 410, 140, 90, 14)(ctx)


def truck_light(ctx):
    _rect(700, 345, 70, 35, 12)(ctx)


def police_body(ctx):
    _rect(130, 400, 740, 180, 50)(ctx)
    ctx.move_to(290, 410); ctx.curve_to(330, 270, 420, 260, 500, 260); ctx.curve_to(600, 260, 680, 270, 720, 410); ctx.close_path()


def police_light(ctx):
    _rect(450, 210, 100, 45, 14)(ctx)


def police_windows(ctx):
    ctx.move_to(330, 400); ctx.curve_to(360, 310, 420, 300, 490, 300); ctx.line_to(490, 400); ctx.close_path()
    ctx.move_to(520, 400); ctx.line_to(520, 300); ctx.curve_to(590, 300, 650, 310, 680, 400); ctx.close_path()


def train_body(ctx):
    _rect(160, 360, 450, 230, 30)(ctx)
    _rect(600, 250, 240, 340, 26)(ctx)
    _rect(240, 250, 80, 120, 14)(ctx)


def train_roof(ctx):
    _rect(580, 215, 280, 45, 16)(ctx)


def train_wheels(ctx):
    for x, r in ((260, 70), (440, 70), (700, 85)):
        _circ(ctx, x, 620, r)


def tractor_body(ctx):
    _rect(170, 380, 400, 160, 24)(ctx)
    _rect(520, 230, 230, 310, 24)(ctx)
    ctx.rectangle(250, 280, 40, 110)


def tractor_hubs(ctx):
    _circ(ctx, 650, 600, 70); _circ(ctx, 270, 620, 48)


def plane_body(ctx):
    ctx.move_to(150, 420); ctx.curve_to(150, 360, 220, 340, 300, 340); ctx.line_to(760, 340)
    ctx.curve_to(820, 340, 870, 380, 880, 420); ctx.curve_to(870, 460, 820, 490, 760, 490); ctx.line_to(300, 490)
    ctx.curve_to(220, 490, 150, 470, 150, 420); ctx.close_path()
    _poly(ctx, [(200, 350), (150, 190), (240, 190), (320, 345)])


def plane_wings(ctx):
    _poly(ctx, [(420, 430), (600, 430), (480, 680), (380, 680)])
    _poly(ctx, [(440, 350), (580, 350), (500, 200), (420, 200)])


def plane_windows(ctx):
    for x in (380, 460, 540, 620, 700):
        _circ(ctx, x, 400, 22)


def _hw(y):
    if y <= 340:
        return 250 * math.sqrt(max(0.0, 1 - ((y - 290) / 250) ** 2))
    h340 = 250 * math.sqrt(1 - (50 / 250) ** 2)
    return h340 + (70 - h340) * (y - 340) / 220


def balloon_env(k):
    fs = [-1, -0.45, 0, 0.45, 1]

    def f(ctx):
        ys = [40 + i * 4 for i in range(131)]
        pts = [(500 + fs[k] * _hw(y), y) for y in ys] + [(500 + fs[k + 1] * _hw(y), y) for y in reversed(ys)]
        _poly(ctx, pts)
    return f


def balloon_basket(ctx):
    _rect(430, 600, 140, 110, 16)(ctx)


def balloon_extra(ctx, t, alive):
    ctx.save(); ctx.set_source_rgb(*OUTLINE); ctx.set_line_width(7)
    for a, b in (((432, 555), (445, 600)), ((568, 555), (555, 600))):
        ctx.move_to(*a); ctx.line_to(*b)
    ctx.stroke(); ctx.restore()


def rocket_body(ctx):
    ctx.move_to(500, 90); ctx.curve_to(620, 200, 630, 360, 600, 560); ctx.line_to(400, 560)
    ctx.curve_to(370, 360, 380, 200, 500, 90); ctx.close_path()
    _poly(ctx, [(410, 430), (310, 560), (330, 640), (400, 560)]); _poly(ctx, [(590, 430), (690, 560), (670, 640), (600, 560)])


def rocket_window(ctx):
    _circ(ctx, 500, 290, 60)


def rocket_flame(ctx):
    ctx.move_to(420, 575); ctx.curve_to(420, 660, 470, 700, 500, 760); ctx.curve_to(530, 700, 580, 660, 580, 575); ctx.close_path()


def vehicles() -> list[Picture]:
    return [
        Picture("bus", "Beep, beep! The school bus!", [
            Region("bus", "yellow", bus_body, (300, 520), ask="What colour is the school bus?"),
            Region("windows", "blue", bus_windows, (480, 390), quick="The windows... blue!"),
        ], ("bus", "purple", "A purple school bus? Oh no! The school bus is yellow!"), "Beep, beep! Off to school!",
            extra=_wheels([(270, 610, 70), (720, 610, 70)])),
        Picture("firetruck", "Nee-naw! A fire truck!", [
            Region("truck", "red", truck_body, (380, 480), ask="What colour is the fire truck?"),
            Region("ladder", "yellow", truck_ladder, (380, 285), quick="The ladder... yellow!"),
            Region("window", "blue", truck_windows, (760, 455), quick="The window... blue!"),
            Region("light", "blue", truck_light, (735, 362), quick="And the light... blue!"),
        ], ("truck", "pink", "A pink fire truck? Silly brush! Fire trucks are red!"), "Nee-naw! Here comes the fire truck!",
            extra=_wheels([(250, 600, 72), (520, 600, 72), (770, 600, 72)])),
        Picture("police", "Look! A police car!", [
            Region("car", "blue", police_body, (300, 500), ask="What colour is the police car?"),
            Region("light", "red", police_light, (500, 232), quick="The light... red!"),
        ], ("car", "brown", "A brown police car? Hmm... Our police car is blue!"), "Wee-woo! The police car!",
            extra=_chain(_white([police_windows]), _wheels([(290, 590, 68), (710, 590, 68)]))),
        Picture("train", "Choo-choo! A little train!", [
            Region("train", "green", train_body, (400, 470), ask="What colour is the train?"),
            Region("roof", "red", train_roof, (720, 237), quick="The roof... red!"),
            Region("wheels", "red", train_wheels, (440, 620), ask="And the wheels?"),
        ], ("train", "orange", "An orange train? No, no! Our train is green!"), "Choo-choo! All aboard!",
            extra=_white([_rect(650, 300, 140, 110, 16)])),
        Picture("tractor", "Brum, brum! A tractor!", [
            Region("tractor", "green", tractor_body, (380, 460), ask="What colour is the tractor?"),
            Region("hubs", "yellow", tractor_hubs, (650, 600), quick="The wheels... yellow!"),
        ], ("tractor", "pink", "A pink tractor? Silly brush! The tractor is green!"), "Brum, brum! Off to the field!",
            extra=_chain(_white([_rect(565, 270, 140, 110, 14)]),
                         lambda c, t, a: (c.save(), c.set_source_rgb(0.2, 0.19, 0.24), c.set_line_width(36),
                                          c.arc(650, 600, 112, 0, 2 * math.pi), c.stroke(), c.new_sub_path(),
                                          c.arc(270, 620, 78, 0, 2 * math.pi), c.set_line_width(30), c.stroke(), c.restore()))),
        Picture("plane", "Zoom! An airplane in the sky!", [
            Region("plane", "red", plane_body, (300, 420), ask="Let's color the airplane. Which colour? Red!"),
            Region("wings", "blue", plane_wings, (480, 600), quick="The wings... blue!"),
            Region("windows", "yellow", plane_windows, (540, 400), quick="The windows... yellow!"),
        ], ("plane", "brown", "A brown airplane? Hmm... Let's make it red!"), "Zoom! Fly, little airplane!"),
        Picture("hotair", "Up, up, up! A hot air balloon!", [
            *[Region(f"s{k}", c, balloon_env(k), (500 + [-0.72, -0.22, 0.22, 0.72][k] * 230, 300), quick=f"{c.capitalize()}!")
              for k, c in enumerate(["red", "yellow", "blue", "red"])],
            Region("basket", "brown", balloon_basket, (500, 650), ask="And the basket? What colour?"),
        ], ("basket", "pink", "A pink basket? Oh no! Baskets are brown!"), "Up, up, and away!", extra=balloon_extra),
        Picture("rocket", "Three, two, one... A rocket!", [
            Region("rocket", "red", rocket_body, (500, 450), ask="Let's color the rocket. Which colour? Red!"),
            Region("window", "blue", rocket_window, (500, 290), quick="The window... blue!"),
            Region("flame", "orange", rocket_flame, (500, 650), ask="And the fire? What colour?"),
        ], ("flame", "green", "Green fire? Silly brush! Fire is orange!"), "Blast off! Zoom to the stars!"),
    ]


THEMES = {"fruits": ("Fruits & Veggies", fruits), "farm": ("Farm Animals", farm), "sea": ("Under the Sea", sea),
          "vehicles": ("Things That Go", vehicles)}
