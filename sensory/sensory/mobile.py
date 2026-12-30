"""Crib mobile — a sleep scene for lullaby videos (owner 30.12.2026: more variety in lullaby visuals).

A soft wooden ring turns slowly at the top of a night nursery window; sleepy animals hang from it on threads, the far ones
smaller and dimmer, the near ones bigger; each sways a little on its own thread. Moon, stars and slow clouds behind.
Like sleep.py the picture is a seamless loop (every period divides LOOP) rendered once at 15 fps and repeated under the
full-length music; song captions (country · title) are burnt in afterwards with ffmpeg drawtext at the song start times.
"""
from __future__ import annotations

import math
import random
import subprocess
import tempfile
from pathlib import Path

import cairo
import numpy as np

from .characters import CHARACTERS
from .render import compose
from .style import surface, to_array

LOOP = 240.0
REV = 80.0                      # one turn of the mobile per 80 s (divides 240)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _bg(w, h, seed):
    """Static night sky: deep blue gradient, moon with halo, stars (twinkle added per frame)."""
    rnd = random.Random(seed)
    y = np.linspace(0, 1, h)[:, None, None]
    top, bot = np.array([10, 14, 40], np.float32), np.array([28, 30, 70], np.float32)
    img = np.broadcast_to(top * (1 - y) + bot * y, (h, w, 3)).copy()
    mx, my, mr = w * 0.88, h * 0.36, h * 0.07
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - mx, yy - my)
    img += (np.exp(-((d / (mr * 3.2)) ** 2)) * 60)[..., None] * np.array([0.9, 0.9, 1.0], np.float32)
    disc = np.clip((mr - d) / 2.0, 0, 1)[..., None]
    img = img * (1 - disc) + disc * np.array([250, 240, 200], np.float32)
    stars = [(rnd.uniform(0, w), rnd.uniform(0, h * 0.9), rnd.uniform(2.2, 4.0), rnd.choice((6.0, 8.0, 12.0, 16.0)),
              rnd.uniform(0, 6.28)) for _ in range(70)]
    stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > mr * 2.5]
    clouds = [(rnd.uniform(0, w), rnd.uniform(h * 0.08, h * 0.45), rnd.uniform(160, 300), rnd.choice((1, 2, 3))) for _ in range(4)]
    return img, stars, clouds


def _sky(P, t, w, h):
    img = P["bg"].copy()
    for x, y, r, p, ph in P["stars"]:
        b = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(2 * math.pi * t / p + ph))
        R = int(r * 4); x0, y0 = int(x) - R, int(y) - R
        if x0 < 0 or y0 < 0 or x0 + 2 * R >= w or y0 + 2 * R >= h:
            continue
        g = P["kern"].get(R)
        if g is None:
            yy, xx = np.mgrid[-R:R, -R:R]; g = P["kern"].setdefault(R, np.exp(-(xx ** 2 + yy ** 2) / (2 * r * r)))
        img[y0:y0 + 2 * R, x0:x0 + 2 * R] += g[..., None] * np.array([255, 245, 215], np.float32) * 0.7 * b
    # clouds drift across once per loop (k laps), soft and dim
    for x, y, cw, k in P["clouds"]:
        cx = (x + t / LOOP * k * (w + 2 * cw)) % (w + 2 * cw) - cw
        x0, x1 = int(max(0, cx - cw)), int(min(w, cx + cw)); y0, y1 = int(max(0, y - cw * 0.35)), int(min(h, y + cw * 0.35))
        if x1 <= x0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        a = np.exp(-(((xx - cx) / cw) ** 2 + ((yy - y) / (cw * 0.3)) ** 2) * 2.2) * 0.22
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a[..., None]) + a[..., None] * np.array([120, 125, 170], np.float32)
    return img


def frame(t, w, h, P):
    k = h / 1080
    cx, ring_y, rx, ry = w / 2, 250 * k, 600 * k, 150 * k
    th = 2 * math.pi * t / REV
    sky = _sky(P, t, w, h)
    # threads + ring (cairo, on top of the sky)
    s, ctx = surface(w, h)
    ctx.set_line_width(2.2 * k)
    hang = []
    n = len(P["cast"])
    for i, name in enumerate(P["cast"]):
        a = th + 2 * math.pi * i / n
        depth = (1 + math.sin(a)) / 2                         # 1 = in front
        sway = 14 * k * math.sin(2 * math.pi * t / (12.0 if i % 2 else 16.0) + i)
        x = cx + rx * math.cos(a)
        top = ring_y + ry * math.sin(a)
        L = 300 * k
        y = top + L + 10 * k * math.sin(2 * math.pi * t / 20.0 + i * 1.3)
        hang.append((depth, i, name, x + sway, y, x, top))
    hang.sort()
    # back half of the ring, then threads
    ctx.set_source_rgba(0.85, 0.70, 0.45, 0.85)
    ctx.save(); ctx.translate(cx, ring_y); ctx.scale(rx, ry); ctx.arc(0, 0, 1, math.pi, 2 * math.pi); ctx.restore(); ctx.stroke()
    for depth, i, name, x, y, x0, top in hang:
        ctx.set_source_rgba(0.95, 0.9, 0.8, 0.5 + 0.3 * depth)
        ctx.move_to(x0, top); ctx.line_to(x, y - 1.4 * 125 * k * (0.75 + 0.35 * depth)); ctx.stroke()
    # hub cord to the ceiling
    ctx.set_source_rgba(0.95, 0.9, 0.8, 0.7); ctx.move_to(cx, 0); ctx.line_to(cx, ring_y - 4 * k); ctx.stroke()
    lines = to_array(s)
    s2, c2 = surface(w, h)                                  # front half of the ring: drawn between far and near animals
    c2.set_line_width(7 * k); c2.set_source_rgba(0.85, 0.66, 0.40, 1.0)
    c2.save(); c2.translate(cx, ring_y); c2.scale(rx, ry); c2.arc(0, 0, 1, 0, math.pi); c2.restore(); c2.stroke()
    front = to_array(s2)
    far, near = [], []
    for depth, i, name, x, y, x0, top in hang:
        ch = P["chars"].setdefault(name, CHARACTERS[name](seed=i + 1))
        r = 125 * k * (0.75 + 0.35 * depth)
        tilt = 5 * math.sin(2 * math.pi * t / (12.0 if i % 2 else 16.0) + i)
        (near if depth >= 0.5 else far).append((ch, x, y, r, {"tilt": tilt, "sleepy": True, "smile": 0.35}))
    out = sky * (1 - lines[..., 3:4]) + lines[..., :3] * 255
    for layer in (compose(far, w, h, t, rgba=True), front, compose(near, w, h, t, rgba=True)):
        out = layer[..., :3] * 255 + out * (1 - layer[..., 3:4])
    return np.clip(out * 0.88, 0, 255).astype(np.uint8)


def render_mobile(out: Path, audio: str, cast: list[str], seed: int, captions=(), fps=15, w=1920, h=1080):
    """captions: [(start_s, text)] — shown 9 s from each song start, fading in/out, small, bottom centre."""
    img, stars, clouds = _bg(w, h, seed)
    P = {"bg": img, "stars": stars, "clouds": clouds, "cast": cast, "chars": {}, "kern": {}}
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio],
                               capture_output=True, text=True).stdout.strip())
    with tempfile.TemporaryDirectory() as td:
        loop = Path(td) / "loop.mp4"
        p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                              "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                              "-pix_fmt", "yuv420p", str(loop)], stdin=subprocess.PIPE)
        for f in range(int(min(LOOP, dur) * fps)):
            p.stdin.write(frame(f / fps, w, h, P).tobytes())
        p.stdin.close()
        if p.wait():
            raise RuntimeError("ffmpeg failed")
        vf = []
        for st, text in captions:
            esc = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")
            a = f"if(lt(t,{st + 1:.2f}),(t-{st:.2f}),if(lt(t,{st + 8:.2f}),1,({st + 9:.2f}-t)))"
            vf.append(f"drawtext=fontfile={FONT}:text='{esc}':fontsize=40:fontcolor=0xF4ECD8:x=(w-text_w)/2:y=h-110:"
                      f"alpha='{a}':enable='between(t,{st:.2f},{st + 9:.2f})'")
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-stream_loop", "-1", "-i", str(loop), "-i", audio,
               "-map", "0:v", "-map", "1:a"]
        if vf:
            script = Path(td) / "vf.txt"; script.write_text(",".join(vf))
            cmd += ["-filter_script:v", str(script), "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p"]
        else:
            cmd += ["-c:v", "copy"]
        cmd += ["-c:a", "aac", "-b:a", "192k", "-af", f"afade=in:d=3,afade=out:st={max(0, dur - 6):.2f}:d=6",
                "-t", f"{dur:.2f}", "-movflags", "+faststart", str(out)]
        subprocess.run(cmd, check=True)
