"""Dance stage (owner 30.12.2026: dance videos needed more variety; dark animals vanished on pure black).

Layers drawn around the dancers, all pure functions of t (parallel-safe):
  back(t)     dim coloured bokeh lights drifting slowly, pulsing a little on the beat (background stays calm and dark)
  glow(items) a soft spotlight behind every dancer + a glowing floor pad under the feet, in the dancer's own colour
  front(t)    confetti burst at the start of every dance number; sparkles (four-point stars) on every bar downbeat
Particles are >= 16 px and fully opaque while visible (channel visual rules 3).
"""
from __future__ import annotations

import math
import random

import cairo
import numpy as np

from .style import surface, to_array

PALETTE = [(1.0, 0.45, 0.55), (1.0, 0.8, 0.3), (0.45, 0.85, 1.0), (0.6, 0.95, 0.5), (0.85, 0.55, 1.0), (1.0, 0.6, 0.3)]


class Stage:
    def __init__(self, scenes, bmap, seed, w=1920, h=1080):
        self.scenes, self.bmap, self.w, self.h = scenes, bmap, w, h
        rnd = random.Random(seed * 7 + 3)
        self.bokeh = [(rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(25, 70), rnd.choice(PALETTE),
                       rnd.uniform(40, 90), rnd.uniform(0, 6.28)) for _ in range(26)]
        self.conf = []
        for k, sc in enumerate(scenes):
            r = random.Random(seed * 1000 + k)
            self.conf.append([(r.uniform(0, w), r.uniform(-300, -20), r.uniform(-60, 60), r.uniform(260, 420),
                               r.uniform(0, 6.28), r.uniform(-6, 6), r.choice(PALETTE), r.uniform(16, 24)) for _ in range(70)])

    def _beat(self, t):
        beats = self.bmap["beats"]
        import bisect
        i = max(0, bisect.bisect_right(beats, t) - 1)
        return i, (t - beats[i]) / max(1e-6, self.bmap["beat_s"])

    def back(self, t, energy=1.0) -> np.ndarray:
        s, ctx = surface(self.w // 2, self.h // 2)
        ctx.scale(0.5, 0.5)
        b, ph = self._beat(t)
        pulse = 1 + 0.12 * math.exp(-ph * 5) * energy
        for x, y, r, c, period, p0 in self.bokeh:
            xx = (x + 25 * math.sin(2 * math.pi * t / period + p0)) % self.w
            yy = y + 18 * math.cos(2 * math.pi * t / (period * 1.3) + p0)
            rr = r * pulse
            g = cairo.RadialGradient(xx, yy, 0, xx, yy, rr)
            g.add_color_stop_rgba(0, c[0] * 0.30, c[1] * 0.30, c[2] * 0.30, 0.9)
            g.add_color_stop_rgba(1, c[0] * 0.12, c[1] * 0.12, c[2] * 0.12, 0.0)
            ctx.set_source(g); ctx.arc(xx, yy, rr, 0, 2 * math.pi); ctx.fill()
        a = to_array(s)
        return np.repeat(np.repeat(a, 2, 0), 2, 1)[: self.h, : self.w]

    def glow(self, items) -> np.ndarray:
        """Drawn at half resolution (it is soft anyway) and upscaled 2x."""
        from .characters.png_character import PngCharacter
        s, ctx = surface(self.w // 2, self.h // 2)
        ctx.scale(0.5, 0.5)
        for ch, x, y, r, pose in items:
            png = isinstance(ch, PngCharacter)
            cx, cy = x + pose.get("dx", 0), y + pose.get("dy", 0) - (0.75 * r if png else 0)
            col = ch.glow_color
            g = cairo.RadialGradient(cx, cy, r * 0.2, cx, cy, r * 1.7)          # spotlight behind the body
            g.add_color_stop_rgba(0, *col, 0.30); g.add_color_stop_rgba(1, *col, 0.0)
            ctx.set_source(g); ctx.arc(cx, cy, r * 1.7, 0, 2 * math.pi); ctx.fill()
            fy = y + (0.5 * r if png else 0.98 * r)                              # floor pad (stays on the floor when jumping)
            ctx.save(); ctx.translate(x, fy); ctx.scale(r * 0.95, r * 0.2)
            g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
            g.add_color_stop_rgba(0, *col, 0.55); g.add_color_stop_rgba(1, *col, 0.0)
            ctx.set_source(g); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        a = to_array(s)
        return np.repeat(np.repeat(a, 2, 0), 2, 1)[: self.h, : self.w]

    def front(self, t, items) -> np.ndarray | None:
        sc_i = next((k for k, sc in enumerate(self.scenes) if sc.start <= t < sc.end), None)
        b, ph = self._beat(t)
        draw_conf = sc_i is not None and t - self.scenes[sc_i].start < 3.2
        draw_spark = b % 4 == 0 and ph < 0.9 and items
        if not (draw_conf or draw_spark):
            return None
        s, ctx = surface(self.w, self.h)
        if draw_conf:
            dt = t - self.scenes[sc_i].start
            for x, y0, vx, vy, a0, va, c, size in self.conf[sc_i]:
                x1, y1 = x + vx * dt + 30 * math.sin(dt * 3 + a0), y0 + vy * dt
                if y1 > self.h + 30:
                    continue
                ctx.save(); ctx.translate(x1, y1); ctx.rotate(a0 + va * dt)
                ctx.scale(1, abs(math.cos(dt * 4 + a0)) * 0.8 + 0.2)              # flutter
                ctx.rectangle(-size / 2, -size * 0.3, size, size * 0.6); ctx.set_source_rgb(*c); ctx.fill(); ctx.restore()
        if draw_spark:
            r = random.Random(b)
            a = 1 - ph / 0.9
            for _ in range(6):
                ch, x, y, rr, pose = r.choice(items)
                sx, sy = x + r.uniform(-1.3, 1.3) * rr, y - r.uniform(0.2, 1.8) * rr
                size = r.uniform(18, 34) * (0.6 + 0.6 * math.sin(math.pi * min(1.0, ph / 0.9)))
                ctx.save(); ctx.translate(sx, sy); ctx.rotate(ph * 1.5)
                ctx.move_to(0, -size)
                for k in range(4):
                    ang = k * math.pi / 2
                    ctx.line_to(size * 0.22 * math.cos(ang + math.pi / 4) * 1.4, size * 0.22 * math.sin(ang + math.pi / 4) * 1.4)
                    ctx.line_to(size * math.cos(ang + math.pi / 2), size * math.sin(ang + math.pi / 2))
                ctx.close_path(); ctx.set_source_rgba(1, 0.97, 0.75, max(0.55, a)); ctx.fill(); ctx.restore()
        return to_array(s)
