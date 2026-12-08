"""LetterFriend — a big glossy capital letter with a little face (Alphabet Train). Drawn in code."""
from __future__ import annotations

import cairo

from .base import Character

PALETTE = [(0.95, 0.27, 0.30), (1.0, 0.60, 0.12), (0.98, 0.80, 0.12), (0.30, 0.78, 0.32), (0.16, 0.68, 0.92),
           (0.30, 0.42, 0.95), (0.62, 0.36, 0.92), (0.95, 0.42, 0.72), (0.18, 0.72, 0.62)]


class LetterFriend(Character):
    def __init__(self, letter: str, seed: int = 1):
        super().__init__(seed)
        self.letter = letter.upper()
        self.color = PALETTE[(ord(self.letter) - 65) % len(PALETTE)]
        self.glow_color = self.color

    def _path(self, ctx, r):
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(r * 2.5)
        e = ctx.text_extents(self.letter)
        k = min(1.0, 2.0 * r / max(e.width, 1))        # wide letters (M, W) shrink to fit the seat
        ctx.set_font_size(r * 2.5 * k)
        e = ctx.text_extents(self.letter)
        ctx.move_to(-e.width / 2 - e.x_bearing, -e.height / 2 - e.y_bearing)
        ctx.text_path(self.letter)

    def body(self, ctx, r):
        c = self.color
        self._path(ctx, r)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_source_rgb(1, 1, 1)                      # white sticker rim
        ctx.set_line_width(r * 0.22)
        ctx.stroke_preserve()
        g = cairo.LinearGradient(0, -r, 0, r)
        g.add_color_stop_rgb(0, *[min(1, v * 1.15 + 0.12) for v in c])
        g.add_color_stop_rgb(1, *[v * 0.72 for v in c])
        ctx.set_source(g)
        ctx.fill_preserve()
        ctx.set_source_rgb(*[v * 0.55 for v in c])
        ctx.set_line_width(r * 0.05)
        ctx.stroke()
        ctx.new_path()

    def face_pos(self, r):
        return 0.0, r * 0.10, r * 0.55
