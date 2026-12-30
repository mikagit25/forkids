"""Number Carousel — an original code-drawn merry-go-round for Happy Bear Kids.

Ten teacup seats go round; seat N gets N fruit friends (one is the biggest, ten the smallest - all fit the cup).
Story: hop on → the carousel turns seat 1..10 to the front, friends hop in and are counted → it spins with the music
→ the seats come round to the front one by one and we count them → it slows down, everybody dances, bye-bye.
Same timeline ideas as train.py; everything drawn with pycairo, own characters, own music (sensory.music).
"""
from __future__ import annotations

import math
import random

import cairo
import numpy as np

from .characters import CHARACTERS
from .easing import dance_pose
from .style import add_glow, over, to_array
from .train import FRUITS, NUM_WORDS, SEAT_R, WAGON_COLORS, Cue, Plan, bounce_in, ease

W, H, FPS = 1920, 1080, 30
RECOUNT_STEP = 2      # beats per number when counting together (30.12.2026 owner: counting was too fast)

N = 10
CX, PY = 960.0, 700.0              # carousel axis x, seat ring centre y (world = screen at zoom 1)
RX, RY = 790.0, 150.0              # seat ring ellipse (perspective)
CUP_W, CUP_H = 450.0, 135.0        # teacup at the front (scale 1)
FIT = CUP_W / 860.0                # train wagon -> cup: the same size-by-count rule (SEAT_R), scaled to the cup
CAN_Y, CAN_RX, CAN_RY, PEAK_Y = 250.0, 930.0, 115.0, 40.0   # canopy rim ellipse + roof peak
TURN_BEATS, SPIN_BEATS, COUNT_BEATS = 4, 44, 4               # SPIN = 40 * (1 rev + 1 seat): see theta()
OMEGA = 2 * math.pi / N / COUNT_BEATS                         # rad per beat while counting (one seat per 4 beats)


def seat_theta(k: int) -> float:
    """Carousel angle that brings seat k (1..N) to the front."""
    return -2 * math.pi * (k - 1) / N


# ─────────────────────────────── timeline ───────────────────────────────────
def lines(fruits: list[str]) -> dict[str, str]:
    d = {"aboard": "Hop on the Number Carousel!", "choo": "Round and round!", "go": "Here we go!", "whee": "Wheee!",
         "together": "Let's count together!", "wagons": "Let's count the seats!",
         "yay": "Hooray! We counted to ten!", "bye": "Bye bye, carousel!"}
    for i, w in enumerate(NUM_WORDS, start=1):
        d[f"n{i}"] = w.capitalize() + "!"
        d[f"wagon{i}"] = f"Seat number {w}!"
    for k, f in enumerate(fruits, start=1):
        s, p = FRUITS[f]
        d[f"total_{k}_{f}"] = f"One {s}!" if k == 1 else f"{NUM_WORDS[k - 1].capitalize()} {p}!"
    return d


def build_plan(seed: int, beat_s: float) -> Plan:
    rnd = random.Random(seed)
    fruits = rnd.sample(sorted(FRUITS), N)
    P = Plan(fruits, beat_s)
    b = 0.0
    P.segs.append(("intro", b, b + 16, {}))
    P.whistles.append(b + 1)
    P.cues += [Cue(b + 3, "aboard"), Cue(b + 10, "choo")]
    b += 16
    for k in range(1, N + 1):
        f = fruits[k - 1]
        start = b
        P.segs.append(("turn", b, b + TURN_BEATS, {"k": k}))
        b += TURN_BEATS
        P.cues.append(Cue(b, f"wagon{k}"))
        P.labels.append((b, b + 2, f"SEAT {k}", WAGON_COLORS[k - 1]))
        b += 2.5                                # "Seat number seven!" must finish before "One!"
        for i in range(k):
            P.pops[(k, i)] = b + 1
            P.cues.append(Cue(b + 1, f"n{i + 1}"))
            b += 2
        b += 1
        P.cues.append(Cue(b, f"total_{k}_{f}"))
        P.labels.append((b, b + 3, str(k), WAGON_COLORS[k - 1]))
        b += 3.5
        if k >= 2:
            P.cues.append(Cue(b, "together", 1.3))
            b += 4                              # let "Let's count together!" finish before "One!"
            for i in range(k):
                P.cues.append(Cue(b + RECOUNT_STEP * i, f"n{i + 1}"))
            P.segs.append(("recount", b, b + RECOUNT_STEP * k, {"k": k}))
            b += RECOUNT_STEP * k
        b += 3
        P.segs.append(("seat", start + TURN_BEATS, b, {"k": k}))
    # spin: one revolution + one seat, so seat 1 is in front again at the end, at counting speed
    P.segs.append(("spin", b, b + SPIN_BEATS, {}))
    P.whistles.append(b + 0.5)
    P.cues += [Cue(b + 2, "go"), Cue(b + 14, "whee"), Cue(b + 28, "choo"), Cue(b + SPIN_BEATS - 4, "wagons")]
    b += SPIN_BEATS
    P.segs.append(("count", b, b + COUNT_BEATS * N + 4, {}))
    for k in range(1, N + 1):
        pb = b + COUNT_BEATS * (k - 1)
        P.cues.append(Cue(pb, f"n{k}"))
        P.labels.append((pb - 0.6, pb + 1.8, str(k), WAGON_COLORS[k - 1]))
    b += COUNT_BEATS * N + 4
    P.segs.append(("finale", b, b + 30, {}))
    P.cues += [Cue(b + 6, "yay"), Cue(b + 20, "bye")]
    P.whistles += [b + 16]
    b += 30
    P.total_beats = b
    P.cues.sort(key=lambda c: c.beat)
    return P


def state(P: Plan, beat: float) -> dict:
    """carousel angle, camera zoom + focus, spin speed (rad/beat)."""
    seg = next((s for s in P.segs if s[0] in ("intro", "turn", "seat", "spin", "count", "finale")
                and s[1] <= beat < s[2]), P.segs[-1])
    name, b0, b1, d = seg
    u = min(1.0, max(0.0, (beat - b0) / max(1e-6, b1 - b0)))
    near = dict(zoom=1.45, fx=CX, fy=PY + RY - 90)           # close on the front seat
    far = dict(zoom=1.06, fx=CX, fy=H / 2 + 50)
    mix = lambda a, c, v: {k: a[k] + (c[k] - a[k]) * v for k in a}
    if name == "intro":
        return dict(theta=0.9 * (1 - ease(u)), speed=0.9 / 16, **mix(far, near, ease(max(0, u - 0.5) * 2)))
    if name == "turn":
        k = d["k"]
        a, c = seat_theta(k - 1) if k > 1 else seat_theta(1), seat_theta(k)
        return dict(theta=a + (c - a) * ease(u), speed=abs(c - a) / TURN_BEATS, **near)
    if name == "seat":
        return dict(theta=seat_theta(d["k"]), speed=0.0, **near)
    end_load = seat_theta(N)
    if name == "spin":
        delta = OMEGA * SPIN_BEATS                            # = 2pi * (1 + 1/N): f(u) = 2u^2 - u^3, f'(1) = 1
        th = end_load - delta * (2 * u * u - u ** 3)
        return dict(theta=th, speed=delta / SPIN_BEATS * (4 * u - 3 * u * u), **mix(near, far, ease(u * 3)))
    th0 = end_load - OMEGA * SPIN_BEATS                       # == seat_theta(1) - 2pi
    if name == "count":
        return dict(theta=th0 - OMEGA * (beat - b0), speed=OMEGA, **far)
    cnt = next(s for s in P.segs if s[0] == "count")
    th1 = th0 - OMEGA * (cnt[2] - cnt[1])
    T = 14.0
    x = min(beat - b0, T)
    return dict(theta=th1 - OMEGA * (x - x * x / (2 * T)), speed=OMEGA * max(0.0, 1 - x / T), **far)


# ─────────────────────────────── drawing ────────────────────────────────────
def _paint(canvas, x0, y0, w, h, fn):
    """Draw with cairo in screen coordinates inside a box and blend it onto the float canvas."""
    x0, y0, w, h = int(x0), int(y0), int(w) + 2, int(h) + 2
    cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, cx1 - cx0, cy1 - cy0)
    ctx = cairo.Context(surf)
    ctx.translate(-cx0, -cy0)
    fn(ctx)
    canvas[cy0:cy1, cx0:cx1] = over(canvas[cy0:cy1, cx0:cx1], to_array(surf))


def _chars(canvas, items, t):
    """compose() onto an existing canvas (same box logic as render.compose)."""
    for ch, cx, cy, r, pose in items:
        x, y = cx + pose.get("dx", 0), cy + pose.get("dy", 0)
        half = int(r * 1.9)
        x0, y0 = int(x) - half, int(y) - int(r * 2.0)
        bw, bh = half * 2, int(r * 3.9)
        cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x0 + bw, W), min(y0 + bh, H)
        if cx1 <= cx0 or cy1 <= cy0:
            continue
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, bw, bh)
        ctx = cairo.Context(s)
        ch.draw(ctx, x - x0, y - y0, r, t, pose.get("sx", 1), pose.get("sy", 1), pose.get("tilt", 0),
                pose.get("look", (0, 0)), pose.get("smile", 1.0), pose.get("happy", False), pose.get("sleepy", False))
        layer = to_array(s)
        layer = over(add_glow(layer, ch.glow_color, radius=r * 0.12, strength=0.6), layer)
        canvas[cy0:cy1, cx0:cx1] = over(canvas[cy0:cy1, cx0:cx1], layer[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0])


def background(seed: int) -> np.ndarray:
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.42, 0.68, 0.98)
    g.add_color_stop_rgb(0.62, 0.78, 0.90, 1.0)
    g.add_color_stop_rgb(0.63, 0.40, 0.76, 0.36)
    g.add_color_stop_rgb(1, 0.27, 0.62, 0.27)
    ctx.set_source(g)
    ctx.paint()
    rnd = random.Random(seed)
    for _ in range(7):                                        # clouds
        x, y, s = rnd.uniform(0, W), rnd.uniform(40, 300), rnd.uniform(0.6, 1.3)
        ctx.set_source_rgba(1, 1, 1, 0.92)
        for dx, dy, r in ((0, 0, 46), (50, -18, 58), (105, 0, 44), (52, 14, 50)):
            ctx.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi)
            ctx.fill()
    ctx.set_source_rgb(0.55, 0.82, 0.48)                     # far hills
    ctx.move_to(0, 680)
    for x in range(0, W + 40, 40):
        ctx.line_to(x, 660 - 40 * math.sin(x / 260 + seed) - 25 * math.sin(x / 97))
    ctx.line_to(W, H)
    ctx.line_to(0, H)
    ctx.fill()
    for i, x in enumerate(range(-40, W + 80, 150)):           # bunting on two strings
        for row, yb in ((0, 110), (1, 170)):
            col = WAGON_COLORS[(i + row * 3) % 10]
            ctx.set_source_rgb(*col)
            ctx.move_to(x, yb)
            ctx.line_to(x + 70, yb + 6)
            ctx.line_to(x + 35, yb + 70)
            ctx.close_path()
            ctx.fill()
    return to_array(surf)


class Renderer:
    def __init__(self, P: Plan, bmap: dict, seed: int):
        self.P, self.bmap = P, bmap
        self.bg = background(seed)
        self.fr = {f: CHARACTERS[f](seed=i + 3) for i, f in enumerate(P.fruits)}

    def _beat(self, t):
        from .render import beatmap_phase
        return beatmap_phase(self.bmap, t)

    def frame(self, t: float) -> np.ndarray:
        P = self.P
        beat = t / P.beat_s
        st = state(P, beat)
        z, fx, fy, th = st["zoom"], st["fx"], st["fy"], st["theta"]
        S = lambda x, y: ((x - fx) * z + W / 2, (y - fy) * z + H / 2)     # world -> screen
        canvas = self.bg.copy()
        b_i, ph = self._beat(t)
        spin = st["speed"] > 1e-4

        # platform (rotating stripes)
        def platform(ctx):
            px, py = S(CX, PY + 40)
            rx, ry = (RX + 170) * z, (RY + 70) * z
            ctx.save(); ctx.translate(px, py + 34 * z); ctx.scale(rx, ry); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
            ctx.set_source_rgb(0.55, 0.22, 0.30); ctx.fill()
            for i in range(20):
                a0 = th + i * 2 * math.pi / 20
                ctx.move_to(px, py)
                for j in range(9):
                    a = a0 + j / 8 * 2 * math.pi / 20
                    ctx.line_to(px + rx * math.sin(a), py + ry * math.cos(a))
                ctx.close_path()
                ctx.set_source_rgb(*((0.98, 0.84, 0.30) if i % 2 else (0.96, 0.45, 0.55)))
                ctx.fill()
        px_, py_ = S(CX, PY + 40)
        rxp, ryp = (RX + 175) * z, (RY + 110) * z
        _paint(canvas, px_ - rxp, py_ - ryp, 2 * rxp, 2 * ryp + 40 * z, platform)

        seats = []
        for k in range(1, N + 1):
            phi = th + 2 * math.pi * (k - 1) / N
            depth = (1 + math.cos(phi)) / 2
            bob = (26 * math.sin(phi * 3 + k) if spin else 0.0)
            seats.append((depth, k, phi, bob))
        seats.sort()
        col_drawn = False
        for depth, k, phi, bob in seats:
            if depth > 0.5 and not col_drawn:
                self._column(canvas, S, z, th)
                col_drawn = True
            self._seat(canvas, S, z, k, phi, depth, bob, beat, b_i, ph, t)
        if not col_drawn:
            self._column(canvas, S, z, th)
        self._canopy(canvas, S, z, th, b_i, ph)
        # (30.12.2026 owner) no Happy Bear on the platform: he covered seats 7-8 and vanished abruptly when the camera zoomed in
        _paint(canvas, 0, 0, W, 330, lambda ctx: self._labels(ctx, beat))
        fade = min(1.0, t / 0.8, (P.total_beats * P.beat_s - t) / 1.2)
        rgb = np.clip(canvas[..., :3] * max(0.0, fade), 0, 1)
        return (rgb * 255).astype(np.uint8)

    # ── parts ──
    def _column(self, canvas, S, z, th):
        def fn(ctx):
            x0, y0 = S(CX - 75, CAN_Y + 40)
            x1, y1 = S(CX + 75, PY + 40)
            g = cairo.LinearGradient(x0, 0, x1, 0)
            for p, c in ((0, (0.85, 0.65, 0.20)), (0.35, (1.0, 0.93, 0.60)), (1, (0.70, 0.48, 0.12))):
                g.add_color_stop_rgb(p, *c)
            ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
            ctx.set_source(g)
            ctx.fill()
            for i in range(4):                                # mirror panels
                yy = y0 + (y1 - y0) * (0.12 + 0.2 * i)
                ctx.set_source_rgba(0.75, 0.88, 1.0, 0.85)
                ctx.rectangle(x0 + 20 * z, yy, x1 - x0 - 40 * z, (y1 - y0) * 0.13)
                ctx.fill()
        a0, b0_ = S(CX - 80, CAN_Y + 30)
        a1, b1_ = S(CX + 80, PY + 50)
        _paint(canvas, a0, b0_, a1 - a0, b1_ - b0_, fn)

    def _seat(self, canvas, S, z, k, phi, depth, bob, beat, b_i, ph, t):
        P = self.P
        sc = (0.45 + 0.55 * depth) * z
        wx, wy = CX + RX * math.sin(phi), PY + RY * math.cos(phi) - bob
        x, y = S(wx, wy)                                      # cup bottom centre
        cw, chh = CUP_W * sc, CUP_H * sc
        top = y - chh
        col = WAGON_COLORS[k - 1]
        cx_, cy_ = S(wx, CAN_Y + CAN_RY * math.cos(phi) + 30)  # pole top (canopy rim)
        shade = 0.55 + 0.45 * depth

        def back(ctx):
            ctx.set_line_width(16 * sc)                       # golden pole
            ctx.set_source_rgb(0.95 * shade, 0.78 * shade, 0.25 * shade)
            ctx.move_to(x, cy_)
            ctx.line_to(x, top)
            ctx.stroke()
            ctx.save(); ctx.translate(x, top); ctx.scale(cw / 2, cw * 0.11); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
            ctx.set_source_rgb(*[v * 0.45 * shade for v in col])
            ctx.fill()
        _paint(canvas, x - cw, min(cy_, top) - 10, 2 * cw, abs(top - cy_) + chh + 60 * sc, back)

        # friends in the cup (same size-by-count rule as the train, scaled to the cup)
        items = []
        r0 = SEAT_R[k] * FIT * 1.25
        front = k if k <= 3 else (k + 1) // 2
        recount = next((sg for sg in P.segs if sg[0] == "recount" and sg[3]["k"] == k and sg[1] <= beat < sg[2]), None)
        slots = []
        for row, n, dy in ((0, front, 0.0), (1, k - front, -0.95 * r0)):
            for i in range(n):
                dx = (i - (n - 1) / 2) * 2.1 * r0 + (1.05 * r0 if row and n == front else 0)
                slots.append((row, dx, dy))
        ch = self.fr[P.fruits[k - 1]]
        for i, (row, dx, dy) in enumerate(slots):
            land = P.pops.get((k, i), -1)
            if beat < land - 1:
                continue
            u = bounce_in((beat - (land - 1)) / 1.0)
            r = r0 * sc
            yy = top - 0.6 * r + dy * sc - (1 - u) * 700 * z
            pose = dance_pose(b_i, ph, "bounce" if (i + k) % 2 else "sway", 0.45)
            pose["dx"] *= sc
            pose["dy"] *= sc
            if recount and int((beat - recount[1]) / RECOUNT_STEP) == i:
                pose["dy"] -= 50 * sc
                pose["happy"] = True
            if beat < land:
                pose = {"sx": 1, "sy": 1, "dy": 0, "dx": 0, "smile": 1.2, "look": (0, 0.6)}
            items.append((row, (ch, x + dx * sc, yy, r, pose)))
        _chars(canvas, [it for _, it in sorted(items, key=lambda w: -w[0])], t)

        glow = 0.0
        for (a, b, txt, _) in P.labels:
            if txt == str(k) and a <= beat <= b:
                glow = max(glow, math.sin(math.pi * (beat - a) / (b - a)))

        def front_wall(ctx):
            if glow > 0:
                ctx.set_source_rgba(1, 1, 0.7, 0.55 * glow)
                ctx.save(); ctx.translate(x, top + chh / 2); ctx.scale(cw * 0.62, chh * 0.9); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
                ctx.fill()
            # cup body: front half of the rim, sides narrowing to the base
            ctx.save(); ctx.translate(x, top); ctx.scale(cw / 2, cw * 0.11); ctx.arc(0, 0, 1, 0, math.pi); ctx.restore()
            ctx.curve_to(x - cw * 0.50, top + chh * 0.7, x - cw * 0.36, y, x - cw * 0.25, y)
            ctx.line_to(x + cw * 0.25, y)
            ctx.curve_to(x + cw * 0.36, y, x + cw * 0.50, top + chh * 0.7, x + cw / 2, top)
            ctx.close_path()
            g = cairo.LinearGradient(x - cw / 2, 0, x + cw / 2, 0)
            g.add_color_stop_rgb(0, *[v * 0.72 * shade for v in col])
            g.add_color_stop_rgb(0.4, *[min(1, (v * 1.12 + 0.08)) * shade for v in col])
            g.add_color_stop_rgb(1, *[v * 0.65 * shade for v in col])
            ctx.set_source(g)
            ctx.fill()
            ctx.set_source_rgba(1, 1, 1, 0.8 * shade)         # rim
            ctx.set_line_width(7 * sc)
            ctx.save(); ctx.translate(x, top); ctx.scale(cw / 2, cw * 0.11); ctx.arc(0, 0, 1, 0, math.pi); ctx.restore()
            ctx.stroke()
            R = 46 * sc                                       # number disc
            ctx.arc(x, top + chh * 0.55, R, 0, 2 * math.pi)
            ctx.set_source_rgb(shade, shade, shade)
            ctx.fill()
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size((64 if k < 10 else 50) * sc)
            e = ctx.text_extents(str(k))
            ctx.move_to(x - e.width / 2 - e.x_bearing, top + chh * 0.55 - e.height / 2 - e.y_bearing)
            ctx.set_source_rgb(*[v * 0.8 * shade for v in col])
            ctx.show_text(str(k))
        _paint(canvas, x - cw, top - cw * 0.2, 2 * cw, chh + cw * 0.4, front_wall)

    def _canopy(self, canvas, S, z, th, b_i, ph):
        def fn(ctx):
            px, py = S(CX, PEAK_Y)
            cx, cy = S(CX, CAN_Y)
            rx, ry = CAN_RX * z, CAN_RY * z
            segs = []
            n = 16
            for i in range(n):
                a0, a1 = th + i * 2 * math.pi / n, th + (i + 1) * 2 * math.pi / n
                segs.append(((math.cos(a0) + math.cos(a1)) / 2, i, a0, a1))
            for dep, i, a0, a1 in sorted(segs):              # roof wedges back to front
                ctx.move_to(px, py)
                for j in range(7):
                    a = a0 + (a1 - a0) * j / 6
                    ctx.line_to(cx + rx * math.sin(a), cy + ry * math.cos(a))
                ctx.close_path()
                c = (0.95, 0.30, 0.36) if i % 2 else (1.0, 0.97, 0.92)
                l = 0.75 + 0.25 * (dep + 1) / 2
                ctx.set_source_rgb(*[v * l for v in c])
                ctx.fill()
            # scalloped valance + bulbs on the front half
            for i in range(32):
                a = th + i * 2 * math.pi / 32
                if math.cos(a) < -0.05:
                    continue
                bx, by = cx + rx * math.sin(a), cy + ry * math.cos(a)
                rr = 34 * z * (0.6 + 0.4 * math.cos(a))
                ctx.arc(bx, by, rr, 0, math.pi)
                ctx.set_source_rgb(*WAGON_COLORS[i % 10])
                ctx.fill()
                on = (i + b_i) % 2 == 0
                ctx.arc(bx, by + rr * 0.55, 8 * z, 0, 2 * math.pi)
                ctx.set_source_rgba(1, 0.96, 0.6 if on else 0.85, 1.0 if on else 0.55)
                ctx.fill()
            ctx.set_source_rgb(0.95, 0.78, 0.25)               # flag on top
            ctx.set_line_width(8 * z)
            ctx.move_to(px, py)
            ctx.line_to(px, py - 70 * z)
            ctx.stroke()
            ctx.move_to(px, py - 70 * z)
            ctx.line_to(px + 60 * z, py - 55 * z + 8 * math.sin(ph * math.pi))
            ctx.line_to(px, py - 40 * z)
            ctx.close_path()
            ctx.set_source_rgb(0.95, 0.30, 0.36)
            ctx.fill()
        cx0, cy0 = S(CX, PEAK_Y - 90)
        _, cy1 = S(CX, CAN_Y + CAN_RY + 60)
        _paint(canvas, cx0 - (CAN_RX + 60) * z, cy0, 2 * (CAN_RX + 60) * z, cy1 - cy0, fn)

    def _labels(self, ctx, beat):
        for a, b, txt, c in self.P.labels:
            if not (a <= beat <= b):
                continue
            u = (beat - a) / (b - a)
            alpha = min(1.0, u * 6, (1 - u) * 6)
            pop = 1 + 0.25 * math.exp(-u * 8)
            size = (240 if len(txt) <= 2 else 120) * pop
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(size)
            e = ctx.text_extents(txt)
            ctx.move_to(W - 60 - e.width - e.x_bearing, 40 - e.y_bearing)
            ctx.text_path(txt)
            ctx.set_source_rgba(1, 1, 1, alpha)
            ctx.set_line_width(22)
            ctx.stroke_preserve()
            ctx.set_source_rgba(*c, alpha)
            ctx.fill()
