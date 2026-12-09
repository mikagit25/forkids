"""LetterFriend — a big glossy extruded 3D capital letter with a little face (Alphabet Train). Drawn in code."""
from __future__ import annotations

import cairo

from .base import Character

PALETTE = [(0.95, 0.27, 0.30), (1.0, 0.60, 0.12), (0.98, 0.80, 0.12), (0.30, 0.78, 0.32), (0.16, 0.68, 0.92),
           (0.30, 0.42, 0.95), (0.62, 0.36, 0.92), (0.95, 0.42, 0.72), (0.18, 0.72, 0.62)]


# face spot per letter (x, y, size in r): on solid ink, never inside a hole (A, B, O, Q ...)
FACE = {"A": (0.0, 0.42, 0.42), "B": (-0.05, 0.02, 0.40), "C": (-0.62, 0.0, 0.40), "D": (-0.52, 0.0, 0.40),
        "G": (-0.62, -0.05, 0.40), "O": (0.0, 0.70, 0.38), "P": (-0.48, 0.25, 0.42), "Q": (0.0, 0.70, 0.38),
        "R": (-0.48, 0.25, 0.42), "U": (0.0, 0.66, 0.40), "V": (0.0, 0.40, 0.40), "W": (0.0, 0.0, 0.40),
        "Y": (0.0, 0.10, 0.45), "J": (0.15, 0.10, 0.45), "I": (0.0, 0.10, 0.40), "L": (-0.4, 0.10, 0.42),
        "E": (-0.35, 0.02, 0.42), "F": (-0.35, 0.02, 0.42), "K": (-0.3, 0.05, 0.45), "M": (0.0, 0.0, 0.45),
        "N": (0.0, 0.0, 0.45), "H": (0.0, 0.05, 0.45), "S": (0.0, 0.0, 0.45), "T": (0.0, -0.45, 0.45)}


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
        """Extruded 3D letter: white rim around the whole block, a deep side (stacked offset copies, darker toward
        the back), a gradient front face, bevel light on the upper-left edge, gloss streak and a soft hot spot."""
        c = self.color
        dark = [v * 0.42 for v in c]
        side = [v * 0.62 for v in c]
        depth, steps = r * 0.26, 14
        dx, dy = depth * 0.55, depth                     # extrusion goes down and a bit to the right
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        # white sticker rim around front + extrusion
        for i in range(0, steps + 1, 2):
            ctx.save(); ctx.translate(dx * i / steps, dy * i / steps)
            self._path(ctx, r); ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(r * 0.24); ctx.stroke(); ctx.restore()
        # side walls: back to front, darker at the back
        for i in range(steps, 0, -1):
            t = i / steps
            ctx.save(); ctx.translate(dx * t, dy * t)
            self._path(ctx, r)
            ctx.set_source_rgb(*[d + (s_ - d) * (1 - t) for d, s_ in zip(dark, side)])
            ctx.fill_preserve(); ctx.set_line_width(r * 0.02); ctx.stroke(); ctx.restore()
        # front face
        self._path(ctx, r)
        g = cairo.LinearGradient(-r * 0.6, -r, r * 0.4, r)
        g.add_color_stop_rgb(0, *[min(1, v * 1.12 + 0.18) for v in c])
        g.add_color_stop_rgb(0.55, *c)
        g.add_color_stop_rgb(1, *[v * 0.80 for v in c])
        ctx.set_source(g)
        ctx.fill_preserve()
        ctx.save(); ctx.clip()
        # bevel: light along the upper-left edge, shade along the lower-right edge (shifted strokes clipped inside)
        for (ox, oy, col, a) in ((r * 0.05, r * 0.07, (1, 1, 1), 0.55), (-r * 0.05, -r * 0.07, dark, 0.45)):
            ctx.save(); ctx.translate(ox, oy); self._path(ctx, r); ctx.restore()
            ctx.set_source_rgba(*col, a); ctx.set_line_width(r * 0.10); ctx.stroke()
        # gloss: diagonal streak + hot spot
        ctx.save(); ctx.rotate(-0.5)
        lg = cairo.LinearGradient(0, -r * 0.95, 0, -r * 0.45)
        lg.add_color_stop_rgba(0, 1, 1, 1, 0.0); lg.add_color_stop_rgba(0.5, 1, 1, 1, 0.42); lg.add_color_stop_rgba(1, 1, 1, 1, 0.0)
        ctx.rectangle(-r * 2, -r * 0.95, r * 4, r * 0.5); ctx.set_source(lg); ctx.fill(); ctx.restore()
        rg = cairo.RadialGradient(-r * 0.35, -r * 0.55, 0, -r * 0.35, -r * 0.55, r * 0.45)
        rg.add_color_stop_rgba(0, 1, 1, 1, 0.55); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(rg); ctx.paint()
        ctx.restore()
        self._path(ctx, r)
        ctx.set_source_rgb(*[v * 0.50 for v in c]); ctx.set_line_width(r * 0.035); ctx.stroke()
        ctx.new_path()

    def face_pos(self, r):
        fx, fy, fs = FACE.get(self.letter, (0.0, 0.10, 0.55))
        return fx * r, fy * r, fs * r
