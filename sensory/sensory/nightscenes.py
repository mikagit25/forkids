"""Night scenes for lullaby videos (owner 30.12.2026: more variety; no mobile ring/threads — animals just float and circle).

Backgrounds:  sky (moon + stars + clouds) · sea (moon path on gentle waves) · meadow (hills + fireflies) · snow (falling snow)
Motions:      orbit (a slow ring in depth, far = small) · drift (float slowly across the screen) · sway (three friends bob in place)
Every period divides LOOP, so each (background, motion, cast) clip is a seamless loop; make_world_lullabies.py puts one clip
under every lullaby and fades between them.
"""
from __future__ import annotations

import math
import random

import numpy as np

from .characters import CHARACTERS
from .render import compose

LOOP = 120.0
BACKGROUNDS = ["sky", "sea", "meadow", "snow"]
MOTIONS = ["orbit", "drift", "sway"]


def _grad(h, w, top, bot):
    y = np.linspace(0, 1, h)[:, None, None]
    return np.broadcast_to(np.array(top, np.float32) * (1 - y) + np.array(bot, np.float32) * y, (h, w, 3)).copy()


def _disc(img, cx, cy, r, col, halo=3.0, halo_amt=55):
    h, w = img.shape[:2]
    R = int(r * halo * 2.6); x0, x1, y0, y1 = max(0, int(cx - R)), min(w, int(cx + R)), max(0, int(cy - R)), min(h, int(cy + R))
    yy, xx = np.mgrid[y0:y1, x0:x1]; d = np.hypot(xx - cx, yy - cy)
    img[y0:y1, x0:x1] += (np.exp(-((d / (r * halo)) ** 2)) * halo_amt)[..., None] * np.array([0.9, 0.9, 1.0], np.float32)
    a = np.clip((r - d) / 1.5, 0, 1)[..., None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + a * np.array(col, np.float32)


class Night:
    def __init__(self, bg: str, motion: str, cast: list[str], seed: int, w=1280, h=720):
        self.bg, self.motion, self.cast, self.w, self.h = bg, motion, cast, w, h
        rnd = random.Random(seed)
        self.rnd = rnd
        k = h / 720
        if bg == "sea":
            base = _grad(h, w, (8, 12, 38), (22, 30, 70)); self.horizon = int(h * 0.62)
            base[self.horizon:] = _grad(h - self.horizon, w, (14, 24, 60), (6, 10, 30))
            self.moon = (w * 0.72, h * 0.22, 34 * k)
            yy, xx = np.mgrid[self.horizon:h, 0:w]
            self.path = np.zeros((h, w, 3), np.float32)
            self.path[self.horizon:] = (np.exp(-((xx - w * 0.72) / (40 + (yy - self.horizon) * 0.5)) ** 2) * 70)[..., None] * \
                np.array([0.9, 0.85, 0.6], np.float32) * np.exp(-(yy - self.horizon) / (h * 0.5))[..., None]
            base[self.horizon:self.horizon + 2] += 25                     # faint horizon line
        elif bg == "meadow":
            base = _grad(h, w, (10, 14, 36), (30, 34, 66)); self.moon = (w * 0.18, h * 0.2, 28 * k)
        elif bg == "snow":
            base = _grad(h, w, (20, 24, 52), (52, 58, 96)); self.moon = (w * 0.8, h * 0.18, 26 * k)
        else:
            base = _grad(h, w, (10, 14, 40), (28, 30, 70)); self.moon = (w * 0.84, h * 0.3, 32 * k)
        _disc(base, *self.moon, (250, 240, 205))
        n_st = 30 if bg in ("snow",) else 70
        top = self.horizon if bg == "sea" else int(h * 0.75)
        self.stars = [(rnd.uniform(0, w), rnd.uniform(0, top * 0.95), rnd.uniform(1.6, 2.8) * k, rnd.choice((6.0, 8.0, 12.0, 20.0)),
                       rnd.uniform(0, 6.28)) for _ in range(n_st)]
        if bg == "meadow":                                    # two layers of rolling hills
            xs = np.arange(w)
            for layer, (yb, amp, col) in enumerate(((0.72, 0.05, (18, 34, 30)), (0.82, 0.04, (10, 22, 20)))):
                ph = rnd.uniform(0, 6.28)
                ytop = (h * yb + h * amp * np.sin(xs / w * 2 * math.pi * (1.2 + layer * 0.7) + ph)).astype(int)
                for x in range(w):
                    base[ytop[x]:, x] = col
            self.flies = [(rnd.uniform(0, w), rnd.uniform(h * 0.55, h * 0.95), rnd.choice((10.0, 12.0, 15.0, 20.0)),
                           rnd.uniform(0, 6.28), rnd.uniform(30, 70) * k) for _ in range(26)]
        if bg == "snow":                                      # snowy hills + flakes
            xs = np.arange(w); ytop = (h * 0.8 + h * 0.04 * np.sin(xs / w * 5 + 1.0)).astype(int)
            for x in range(w):
                base[ytop[x]:, x] = (190, 200, 225)
            self.flakes = [(rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(3.0, 6.0) * k, rnd.choice((1, 2, 3)),
                            rnd.uniform(0, 6.28)) for _ in range(140)]
        self.base = base
        self.kern = {}
        self.chars = {n: CHARACTERS[n](seed=i + 1) for i, n in enumerate(cast)}
        # owner 31.12.2026: bigger animals that blink and do small things. Every animal has its own schedule
        # inside one LOOP (seamless): blinks every 3-7 s (some double, some slow and sleepy), and every 14-26 s
        # a little action — a hop, a stretch or a nod.
        self.blinks, self.acts = [], []
        for i in range(len(cast)):
            r2 = random.Random(seed * 101 + i * 7 + 3)
            bl, t = [], r2.uniform(0.5, 4.0)
            while t < LOOP - 2.5:
                kind = r2.choices(["one", "double", "slow"], [8, 1, 1])[0]
                bl.append((t, kind)); t += r2.uniform(3.0, 7.0) + (1.5 if kind == "slow" else 0)
            ac, t = [], r2.uniform(4.0, 14.0)
            while t < LOOP - 3.0:
                ac.append((t, r2.choice(["hop", "stretch", "nod"]))); t += r2.uniform(14.0, 26.0)
            self.blinks.append(bl); self.acts.append(ac)

    def _glow(self, img, x, y, r, col, b):
        R = int(r * 4); x0, y0 = int(x) - R, int(y) - R
        if x0 < 0 or y0 < 0 or x0 + 2 * R >= self.w or y0 + 2 * R >= self.h:
            return
        g = self.kern.get((R, r))
        if g is None:
            yy, xx = np.mgrid[-R:R, -R:R]; g = self.kern.setdefault((R, r), np.exp(-(xx ** 2 + yy ** 2) / (2 * r * r)))
        img[y0:y0 + 2 * R, x0:x0 + 2 * R] += g[..., None] * np.array(col, np.float32) * b

    def background(self, t):
        img = self.base.copy()
        for x, y, r, p, ph in self.stars:
            self._glow(img, x, y, r, (255, 245, 215), 0.45 + 0.35 * (0.5 + 0.5 * math.sin(2 * math.pi * t / p + ph)))
        if self.bg == "sea":                                  # moon path: shimmering strokes on the water
            mx = self.moon[0]
            img += self.path * (0.85 + 0.15 * math.sin(2 * math.pi * t / 6.0))
            for i in range(14):                                # a few soft glints drifting on the water
                gx = mx + (i - 7) * 14 + 30 * math.sin(2 * math.pi * t / 12.0 + i * 1.3)
                gy = self.horizon + 20 + i * (self.h - self.horizon - 30) / 14
                self._glow(img, gx, gy, 3.0, (255, 245, 200), 0.5 + 0.5 * math.sin(2 * math.pi * t / 4.0 + i))
        if self.bg == "meadow":
            for x, y, p, ph, amp in self.flies:
                fx = x + amp * math.sin(2 * math.pi * t / (p * 2) + ph); fy = y + amp * 0.5 * math.sin(2 * math.pi * t / p + ph)
                self._glow(img, fx, fy, 4.5, (220, 255, 140), 0.55 + 0.45 * (0.5 + 0.5 * math.sin(2 * math.pi * t / p * 2 + ph)))
        if self.bg == "snow":
            for x, y, r, k, ph in self.flakes:
                fy = (y + t / LOOP * k * (self.h + 40)) % (self.h + 40) - 20
                fx = x + 18 * math.sin(2 * math.pi * t / 10.0 + ph)
                self._glow(img, fx, fy, r * 0.5, (255, 255, 255), 0.85)
        return img

    @staticmethod
    def _lid(u, close, hold, open_):
        if u < 0 or u > close + hold + open_:
            return 0.0
        if u < close:
            return u / close
        if u < close + hold:
            return 1.0
        return 1.0 - (u - close - hold) / open_

    def life(self, i, t, r):
        """Pose extras for animal i at time t: blink, breathing and the small actions."""
        tl = t % LOOP
        b = 0.0
        for t0, kind in self.blinks[i]:
            u = tl - t0
            if -0.1 < u < 2.0:
                if kind == "slow":
                    b = max(b, self._lid(u, 0.5, 0.7, 0.5))
                else:
                    b = max(b, self._lid(u, 0.09, 0.06, 0.12))
                    if kind == "double":
                        b = max(b, self._lid(u - 0.4, 0.09, 0.06, 0.12))
        br = 0.018 * math.sin(2 * math.pi * tl / 4.0 + i * 1.3)       # slow breathing
        sx, sy, dy, dtilt = 1 + br, 1 - br * 0.6, 0.0, 0.0
        for t0, kind in self.acts[i]:
            dur = {"hop": 0.9, "stretch": 1.8, "nod": 1.6}[kind]
            u = (tl - t0) / dur
            if 0 <= u <= 1:
                e = math.sin(math.pi * u)
                if kind == "hop":
                    dy -= 0.22 * r * e; sy *= 1 + 0.05 * e; sx *= 1 - 0.03 * e
                elif kind == "stretch":
                    sy *= 1 + 0.08 * e; sx *= 1 - 0.04 * e
                else:
                    dtilt += 9 * math.sin(2 * math.pi * u) * e
        return {"blink": b, "sx": sx, "sy": sy, "dy": dy, "_dtilt": dtilt}

    def _pose(self, i, t, r, tilt, smile):
        p = self.life(i, t, r)
        p["tilt"] = tilt + p.pop("_dtilt"); p["sleepy"] = True; p["smile"] = smile
        return p

    def items(self, t):
        w, h, n = self.w, self.h, len(self.cast)
        k = h / 720
        out = []
        if self.motion == "orbit":
            for i, name in enumerate(self.cast):
                a = 2 * math.pi * (t / 60.0 + i / n)                 # one turn per minute
                depth = (1 + math.sin(a)) / 2
                x = w / 2 + w * 0.34 * math.cos(a)
                y = h * 0.6 + h * 0.13 * depth + 10 * k * math.sin(2 * math.pi * t / 8.0 + i)
                r = 125 * k * (0.62 + 0.5 * depth)
                out.append((depth, (self.chars[name], x, y + 0.75 * r, r, self._pose(i, t, r, 5 * math.sin(2 * math.pi * t / 12.0 + i), 0.35))))
        elif self.motion == "drift":
            for i, name in enumerate(self.cast):
                laps = 1 if i % 2 else 2                              # 1 or 2 crossings per LOOP (seamless)
                span = w + 300 * k
                x = (i / n * span + t / LOOP * laps * span) % span - 150 * k
                y = h * (0.3 + 0.45 * ((i * 0.37) % 1)) + 22 * k * math.sin(2 * math.pi * t / 15.0 + i * 1.7)
                depth = 0.35 + 0.65 * ((i * 0.53) % 1)
                r = 115 * k * (0.7 + 0.5 * depth)
                out.append((depth, (self.chars[name], x, y + 0.75 * r, r, self._pose(i, t, r, 7 * math.sin(2 * math.pi * t / 20.0 + i), 0.35))))
        elif self.motion == "pose":                                   # thumbnail: a gentle arc in the upper half, text goes below
            for i, name in enumerate(self.cast):
                off = i - (n - 1) / 2
                x = w / 2 + off * w * 0.155
                y = h * (0.25 + 0.05 * off * off)
                r = 82 * k
                out.append((0.5, (self.chars[name], x, y + 0.75 * r, r, {"tilt": 4 * off, "sleepy": True, "smile": 0.4})))
        else:                                                         # sway: three friends side by side
            for i, name in enumerate(self.cast[:3]):
                x = w * (0.25 + 0.25 * i) + 20 * k * math.sin(2 * math.pi * t / 24.0 + i)
                y = h * 0.55 + 26 * k * math.sin(2 * math.pi * t / (8.0 + 4 * i) + i * 1.7)
                r = 165 * k
                out.append((0.5 + 0.1 * i, (self.chars[name], x, y + 0.75 * r, r, self._pose(i, t, r, 6 * math.sin(2 * math.pi * t / 15.0 + i), 0.3))))
        out.sort(key=lambda d: d[0])
        return [it for _, it in out]

    def frame(self, t):
        rgba = compose(self.items(t), self.w, self.h, t, rgba=True, glow=False)
        out = rgba[..., :3] * 255 + self.background(t) * (1 - rgba[..., 3:4])
        return np.clip(out * 0.9, 0, 255).astype(np.uint8)
