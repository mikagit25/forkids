"""Count the Stars — a calm bedtime counting video for Happy Bear Kids EN (code-drawn, own music + soft voice).

Night sky; in every round ten stars light up one by one (soft chime, a whispered number), then gentle lines join
them into a picture (a heart, a little house, a boat…). A sleepy moon drifts across, fireflies float.
The voice counts in the first rounds and then falls silent — only chimes and the lullaby remain.

    cd /opt/kids_channel/sensory
    python3 make_stars_video.py --preview 10,60,200        # stills -> output/pilots/stars_preview/
    python3 make_stars_video.py --minutes 8 --queue-dir ../output/pilots
"""
from __future__ import annotations

import argparse
import datetime
import math
import multiprocessing as mp
import random
import subprocess
import sys
from pathlib import Path

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sensory"))
from sensory import music as M                                   # noqa: E402
from sensory import voice as V                                   # noqa: E402

W, H, FPS = 1920, 1080, 15
FONT = ROOT / "assets" / "fonts" / "BebasNeue-Regular.ttf"
STAR_EVERY = 4.0          # seconds between stars
ROUND_TAIL = 14.0         # picture shown, then fades
VOICE_ROUNDS = 4          # the voice counts only in the first rounds
NUMS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


def _shape(name):
    """10 points (0..1 box) + the order of the connecting line (closed or not)."""
    P = []
    if name == "heart":
        for i in range(10):
            a = math.pi / 2 + 2 * math.pi * i / 10
            x = 16 * math.sin(a) ** 3
            y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
            P.append((0.5 + x / 38, 0.45 - y / 38))
        return P, True
    if name == "star":
        for i in range(10):
            a = -math.pi / 2 + math.pi * i / 5
            r = 0.45 if i % 2 == 0 else 0.19
            P.append((0.5 + r * math.cos(a), 0.52 + r * math.sin(a)))
        return P, True
    if name == "circle":
        return [(0.5 + 0.4 * math.cos(2 * math.pi * i / 10), 0.5 + 0.4 * math.sin(2 * math.pi * i / 10)) for i in range(10)], True
    if name == "house":
        return [(0.2, 0.9), (0.2, 0.62), (0.2, 0.45), (0.35, 0.3), (0.5, 0.15), (0.65, 0.3), (0.8, 0.45),
                (0.8, 0.62), (0.8, 0.9), (0.5, 0.9)], True
    if name == "boat":
        return [(0.1, 0.62), (0.3, 0.62), (0.5, 0.62), (0.7, 0.62), (0.9, 0.62), (0.75, 0.85), (0.25, 0.85),
                (0.5, 0.15), (0.72, 0.5), (0.5, 0.5)], False
    if name == "kite":
        return [(0.5, 0.05), (0.62, 0.22), (0.74, 0.4), (0.62, 0.55), (0.5, 0.7), (0.38, 0.55), (0.26, 0.4),
                (0.38, 0.22), (0.55, 0.85), (0.45, 0.97)], True
    if name == "smile":
        P = [(0.5 + 0.42 * math.cos(math.pi * (0.15 + 0.7 * i / 7)), 0.42 + 0.42 * math.sin(math.pi * (0.15 + 0.7 * i / 7)))
             for i in range(8)]
        return P + [(0.33, 0.3), (0.67, 0.3)], False
    if name == "triangle":
        pts = [(0.5, 0.1), (0.9, 0.85), (0.1, 0.85)]
        out = []
        for a, b, n in ((pts[0], pts[1], 4), (pts[1], pts[2], 3), (pts[2], pts[0], 3)):
            for i in range(n):
                out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
        return out, True
    # wave
    return [(0.05 + 0.1 * i, 0.5 + 0.22 * math.sin(i * 0.9)) for i in range(10)], False


SHAPES = ["heart", "star", "house", "boat", "circle", "kite", "smile", "triangle", "wave"]
SHAPE_WORDS = {"heart": "a heart", "star": "a big star", "house": "a little house", "boat": "a little boat",
               "circle": "a circle", "kite": "a kite", "smile": "a smile", "triangle": "a triangle", "wave": "a wave"}


def plan(seed, minutes):
    rnd = random.Random(seed)
    order = SHAPES[:]
    rnd.shuffle(order)
    round_len = 10 * STAR_EVERY + ROUND_TAIL
    n = max(1, int(minutes * 60 // round_len))
    rounds = []
    for r in range(n):
        name = order[r % len(order)]
        pts, closed = _shape(name)
        size = rnd.uniform(520, 640)
        cx, cy = rnd.uniform(560, W - 560), rnd.uniform(380, 520)
        pts = [(cx + (x - 0.5) * size, cy + (y - 0.5) * size * 0.85) for x, y in pts]
        rounds.append(dict(name=name, pts=pts, closed=closed, t0=4.0 + r * round_len))
    return rounds, 4.0 + n * round_len + 6.0


class Sky:
    def __init__(self, seed):
        rnd = random.Random(seed)
        yy = np.linspace(0, 1, H)[:, None, None]
        top, bot = np.array([0.02, 0.03, 0.10]), np.array([0.08, 0.10, 0.26])
        self.bg = (top * (1 - yy) + bot * yy) * np.ones((1, W, 1))
        self.bgbytes = None
        self.dust = [(rnd.uniform(0, W), rnd.uniform(0, H * 0.85), rnd.uniform(0.8, 2.0), rnd.uniform(4, 12), rnd.uniform(0, 6.28))
                     for _ in range(140)]
        self.flies = [(rnd.uniform(0, W), rnd.uniform(H * 0.6, H * 0.95), rnd.uniform(0, 6.28), rnd.uniform(0.15, 0.35))
                      for _ in range(9)]
        a = np.zeros((H, W, 4), np.uint8)
        a[..., 0] = (self.bg[..., 2] * 255).astype(np.uint8)          # cairo BGRA
        a[..., 1] = (self.bg[..., 1] * 255).astype(np.uint8)
        a[..., 2] = (self.bg[..., 0] * 255).astype(np.uint8)
        a[..., 3] = 255
        self.bgbytes = a


def glow(ctx, x, y, r, rgb, alpha):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *rgb, alpha)
    g.add_color_stop_rgba(0.25, *rgb, alpha * 0.55)
    g.add_color_stop_rgba(1, *rgb, 0)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


def star_shape(ctx, x, y, r, rot):
    ctx.new_path()
    for i in range(10):
        a = rot - math.pi / 2 + math.pi * i / 5
        rr = r if i % 2 == 0 else r * 0.45
        (ctx.move_to if i == 0 else ctx.line_to)(x + rr * math.cos(a), y + rr * math.sin(a))
    ctx.close_path()


def moon(ctx, x, y, r):
    """A sleepy crescent moon with closed eyes (own drawing)."""
    glow(ctx, x, y, r * 2.2, (1.0, 0.95, 0.7), 0.25)
    ctx.push_group()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source_rgb(1.0, 0.93, 0.62)
    ctx.fill()
    ctx.set_operator(cairo.OPERATOR_DEST_OUT)
    ctx.arc(x + r * 0.5, y - r * 0.2, r * 0.82, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.pop_group_to_source()
    ctx.paint()
    ctx.set_source_rgb(0.45, 0.35, 0.15)
    ctx.set_line_width(r * 0.05)
    ctx.arc(x - r * 0.52, y - r * 0.12, r * 0.12, 0.15 * math.pi, 0.85 * math.pi)   # closed eye
    ctx.stroke()
    ctx.arc(x - r * 0.42, y + r * 0.32, r * 0.14, 0.1 * math.pi, 0.9 * math.pi)     # small smile
    ctx.stroke()
    ctx.set_source_rgba(1, 0.55, 0.55, 0.35)
    ctx.arc(x - r * 0.62, y + r * 0.12, r * 0.1, 0, 2 * math.pi)
    ctx.fill()


def frame(sky: Sky, rounds, total, t):
    buf = sky.bgbytes.copy()
    surf = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, W, H, W * 4)
    ctx = cairo.Context(surf)
    for x, y, r, p, ph in sky.dust:                        # far tiny stars, slow twinkle
        b = 0.35 + 0.25 * math.sin(2 * math.pi * t / p + ph)
        ctx.set_source_rgba(0.9, 0.9, 1.0, b)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()
    moon(ctx, 260 + (W - 520) * (t / total), 170 + 30 * math.sin(t / 40), 85)
    for rd in rounds:
        lt = t - rd["t0"]
        end = 10 * STAR_EVERY + ROUND_TAIL
        if lt < -1 or lt > end + 2:
            continue
        fade = min(1.0, (end + 2 - lt) / 4.0)
        pts = rd["pts"]
        n_on = int(lt // STAR_EVERY) + 1 if lt >= 0 else 0
        # lines join the stars after the tenth
        ln = (lt - 10 * STAR_EVERY) / 4.0
        if ln > 0:
            line = pts[:8] if rd["name"] == "smile" else pts
            seq = line + ([line[0]] if rd["closed"] else [])
            segs = len(seq) - 1
            k = min(segs, ln * segs)
            ctx.set_source_rgba(0.75, 0.85, 1.0, 0.55 * fade)
            ctx.set_line_width(5)
            ctx.move_to(*seq[0])
            for i in range(1, int(k) + 1):
                ctx.line_to(*seq[i])
            if k < segs:
                a, b = seq[int(k)], seq[int(k) + 1]
                f = k - int(k)
                ctx.line_to(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            ctx.stroke()
        for i, (x, y) in enumerate(pts[:min(10, n_on)]):
            age = lt - i * STAR_EVERY
            pop = 1 + 0.6 * math.exp(-age * 2.5)
            tw = 0.85 + 0.15 * math.sin(t * 1.3 + i)
            glow(ctx, x, y, 70 * pop, (1.0, 0.9, 0.55), 0.55 * fade * tw)
            star_shape(ctx, x, y, 30 * pop, 0.2 * math.sin(t * 0.5 + i))
            ctx.set_source_rgba(1.0, 0.92, 0.55, fade)
            ctx.fill()
            if age < 3.0:                                  # the number, softly, next to the new star
                ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(54)
                a_ = min(1.0, age * 3) * min(1.0, (3.0 - age) * 1.5) * 0.85
                ctx.set_source_rgba(1, 1, 1, a_)
                ctx.move_to(x + 32, y - 28)
                ctx.show_text(str(i + 1))
    for x, y, ph, sp in sky.flies:                         # fireflies near the bottom
        fx = (x + t * 18 * sp * 3) % W
        fy = y + 30 * math.sin(t * sp + ph)
        b = 0.5 + 0.5 * math.sin(t * 1.7 + ph)
        glow(ctx, fx, fy, 26, (0.75, 1.0, 0.45), 0.6 * b)
    # hills silhouette
    ctx.set_source_rgb(0.03, 0.05, 0.10)
    ctx.move_to(0, H)
    for x in range(0, W + 40, 40):
        ctx.line_to(x, H - 90 - 40 * math.sin(x / 260.0) - 20 * math.sin(x / 97.0))
    ctx.line_to(W, H)
    ctx.close_path()
    ctx.fill()
    surf.flush()
    a = np.ndarray((H, W, 4), np.uint8, buffer=buf)
    fade = min(1.0, t / 3.0, (total - t) / 5.0)
    rgb = a[..., [2, 1, 0]].astype(np.float32) * max(0.0, fade)
    return rgb.astype(np.uint8)


def _render(args):
    seed, minutes, a, b, out = args
    rounds, total = plan(seed, minutes)
    sky = Sky(seed)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-tune", "animation", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(frame(sky, rounds, total, f / FPS).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")


def chime(path: Path, note: float, sr=44100):
    import soundfile as sf
    t = np.arange(int(sr * 3.0)) / sr
    f = 440 * 2 ** ((note - 69) / 12)
    sig = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t * 3)) * np.exp(-t * 1.6)
    sig *= np.minimum(1, t / 0.005)
    sf.write(str(path), (sig / np.abs(sig).max() * 0.5).astype(np.float32), sr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--minutes", type=float, default=8.0)
    ap.add_argument("--queue-dir", default=str(ROOT / "output" / "pilots"))
    ap.add_argument("--preview", default=None)
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else int(datetime.datetime.now().timestamp()) % 100000
    rounds, total = plan(seed, a.minutes)
    if a.preview:
        d = ROOT / "output" / "pilots" / "stars_preview"
        d.mkdir(parents=True, exist_ok=True)
        sky = Sky(seed)
        for s in a.preview.split(","):
            Image.fromarray(frame(sky, rounds, total, float(s))).save(d / f"t{float(s):06.1f}.jpg", quality=85)
        print(f"{len(rounds)} rounds, {total / 60:.1f} min -> {d}")
        return
    q = Path(a.queue_dir)
    work = q / f"_stars_work_{seed}"
    work.mkdir(parents=True, exist_ok=True)
    stem = f"sensory_stars_lullaby_{datetime.date.today():%Y%m%d}_{seed}"
    # music
    music = work / "music.wav"
    M.render(M.plan("lullaby", seed, total + 2), music)
    # voice + chimes
    lines = {"intro": "Let's count the stars.", "night": "Goodnight, little stars. Goodnight."}
    for i, w in enumerate(NUMS, start=1):
        lines[f"n{i}"] = w.capitalize() + "."
    for s in SHAPES:
        lines[f"shape_{s}"] = f"Look. {SHAPE_WORDS[s].capitalize()}."
    files = V.ensure(lines, "stars")
    scale = [72, 74, 76, 79, 81, 84, 86, 88, 91, 93]          # C major pentatonic-ish, rising with the count
    chimes = []
    for i, n in enumerate(scale):
        c = work / f"chime{i}.wav"
        chime(c, n)
        chimes.append(c)
    cues = [(files["intro"], 1.5, 0.9)]
    for r, rd in enumerate(rounds):
        for i in range(10):
            t = rd["t0"] + i * STAR_EVERY
            cues.append((chimes[i], t, 0.55))
            if r < VOICE_ROUNDS:
                cues.append((files[f"n{i + 1}"], t + 0.4, 0.8 - 0.12 * r))
        if r < VOICE_ROUNDS:
            cues.append((files[f"shape_{rd['name']}"], rd["t0"] + 10 * STAR_EVERY + 2, 0.75 - 0.1 * r))
    cues.append((files["night"], total - 9, 0.6))
    mixwav = work / "mix.wav"
    V.mix(music, cues, total, mixwav, music_vol=0.6)
    # video
    n = int(total * FPS)
    cuts = [n * i // a.procs for i in range(a.procs + 1)]
    parts = [work / f"p{i}.mp4" for i in range(a.procs)]
    with mp.Pool(a.procs) as pool:
        pool.map(_render, [(seed, a.minutes, cuts[i], cuts[i + 1], parts[i]) for i in range(a.procs)])
    (work / "l.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    vid = work / "v.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "l.txt"),
                    "-c", "copy", str(vid)], check=True)
    mp4 = q / f"{stem}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(vid), "-i", str(mixwav), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(mp4)], check=True)
    # thumbnail: the first finished picture + title
    sky = Sky(seed)
    img = Image.fromarray(frame(sky, rounds, total, rounds[0]["t0"] + 10 * STAR_EVERY + 6)).resize((1280, 720))
    dr = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT), 120)
    txt = "COUNT THE STARS"
    tw = dr.textlength(txt, font=font)
    dr.text(((1280 - tw) / 2 + 4, 574), txt, font=font, fill=(10, 10, 40))
    dr.text(((1280 - tw) / 2, 570), txt, font=font, fill=(255, 232, 140))
    img.save(q / f"thumb_{stem}.png", "PNG", optimize=True)
    pics = ", ".join(SHAPE_WORDS[r["name"]] for r in rounds[:5])
    desc = f"""🌙 Count the stars before bed! In a calm night sky, ten stars light up one by one with a soft chime while a gentle voice counts — one, two, three… up to ten. Then the stars join into a picture: {pics} and more. A sleepy moon drifts across the sky and little fireflies glow above the hills.

The voice counts only in the first few rounds and then grows quiet, so only the soft chimes and a slow music-box lullaby remain — made to help babies and toddlers wind down at bedtime. The picture stays dark and slow, with nothing sudden or loud.

How to use it:
• Dim the lights and count the first stars together in a whisper
• Name the picture the stars make: a heart? a little house?
• Then let the music play quietly while your little one falls asleep

🎵 Original lullaby composed and synthesized by Happy Bear Kids — every note made in code, © 2026.
🎨 Original animation by Happy Bear Kids. Voice: synthetic (Kokoro TTS), soft and slow.

Subscribe for more bedtime videos, counting and colours every week! 🐻💛

#lullaby #countthestars #bedtime #babysleep #sleepmusic #toddlers #calm #nightsky #happybearkids #lullabiesforbabies"""
    import yaml
    meta = {"title": f"Count the Stars 🌙 Calm Bedtime Counting 1-10 with a Gentle Lullaby • {round(total / 60)} Minutes",
            "description": desc,
            "tags": ["count the stars", "bedtime video", "lullaby for babies", "baby sleep", "counting 1 to 10", "night sky",
                     "calm video for toddlers", "sleep music for kids", "happy bear kids", "twinkle stars", "bedtime counting"],
            "video_type": "sensory_stars", "language": "en", "is_short": False, "status": "public", "made_for_kids": True,
            "ai_generated": False, "music_source": "procedural", "voice": "Kokoro af_heart (synthetic)", "seed": seed,
            "duration_sec": int(total)}
    (q / f"meta_{stem}.yaml").write_text(yaml.dump(meta, allow_unicode=True, sort_keys=False))
    print(f"✅ {mp4}  {total / 60:.1f} min")


if __name__ == "__main__":
    main()
