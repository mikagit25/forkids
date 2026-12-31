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


THEMES = {"fruits": ("Fruits & Veggies", fruits)}
