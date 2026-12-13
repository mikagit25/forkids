"""Vehicles for toddlers with real 3D toy models (owner 13.12.2026: code-drawn trucks rejected).

Kenney Car Kit (CC0) models are rendered once in Blender as side-view sprite loops (wheels spin, 12 frames):
    bash sensory/blender/render_all.sh        -> assets/3d/sprites/<model>/f00..f11.png
This script composites them: each vehicle drives in, stops, bounces to the beat, flashes its lights / honks,
the voice names it, then it drives away; at the end all of them parade past.

    cd /opt/kids_channel/sensory
    python3 make_vehicles3d_video.py --preview 5,20,40       # stills -> output/pilots/vehicles3d_preview/
    python3 make_vehicles3d_video.py --queue-dir ../output/pilots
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

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sensory"))
from sensory import music as M                                   # noqa: E402
from sensory import voice as V                                   # noqa: E402
import make_vehicles_video as old                                # noqa: E402  (town backdrop, sound effects)

W, H, FPS = 1920, 1080, 30
ROAD_Y = old.ROAD_Y
SPR = ROOT / "assets" / "3d" / "sprites"
FONT = ROOT / "assets" / "fonts" / "BebasNeue-Regular.ttf"
GENRE = "march"
IN_B, ACT_B, OUT_B = 6, 24, 6
LEN_PX = 820                                                     # on-screen length of a normal car

# key: (model, name, text colour, length factor, voice line for its moment, sound, flashing lights)
VEH = {
    "fire":      ("firetruck", "fire truck", (230, 40, 40), 1.25, "The fire truck turns on its lights! Nee naw!", "siren2", True),
    "ambulance": ("ambulance", "ambulance", (230, 40, 40), 1.1, "The ambulance flashes its lights! Nee naw!", "wail", True),
    "police":    ("police", "police car", (40, 90, 220), 1.0, "The police car's lights go blink, blink, blink!", "siren2", True),
    "garbage":   ("garbage-truck", "garbage truck", (40, 160, 70), 1.2, "The garbage truck goes clank, clank!", "clank", False),
    "tractor":   ("tractor", "tractor", (40, 150, 50), 0.85, "The tractor goes chug, chug, chug!", "chug", False),
    "digger":    ("tractor-shovel", "digger", (240, 180, 20), 1.0, "The digger is ready to dig! Whirr!", "whirr", False),
    "delivery":  ("delivery", "delivery truck", (240, 120, 30), 1.15, "The delivery truck brings a parcel! Beep beep!", "horn", False),
    "taxi":      ("taxi", "taxi", (240, 190, 20), 1.0, "The taxi honks its horn! Beep beep!", "horn", False),
    "van":       ("van", "van", (40, 90, 220), 1.05, "The blue van rumbles along! Vroom!", "rumble", False),
    "race":      ("race", "race car", (220, 40, 40), 0.95, "The race car goes zoom, zoom, zoom!", "whirr", False),
}


def plan(seed):
    rnd = random.Random(seed)
    order = list(VEH)
    rnd.shuffle(order)
    b, segs = 8.0, []
    for k in order:
        segs.append((k, b))
        b += IN_B + ACT_B + OUT_B + 2
    return order, segs, b, b + 40


def load_sprites():
    """Crop every loop to its alpha box, mirror so the car faces right (drives left -> right), scale to size."""
    out = {}
    for k, (model, _n, _c, f, *_r) in VEH.items():
        frames = [Image.open(SPR / model / f"f{i:02d}.png").convert("RGBA") for i in range(12)]
        box = None
        for im in frames:
            b = im.getchannel("A").getbbox()
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        fr = [im.crop(box) for im in frames]
        # Kenney side render: the cab is on the left -> mirror to face right
        fr = [im.transpose(Image.FLIP_LEFT_RIGHT) for im in fr]
        w = int(LEN_PX * f)
        h = int(fr[0].height * w / fr[0].width)
        fr = [im.resize((w, h), Image.LANCZOS) for im in fr]
        arr = [np.asarray(im).astype(np.float32) / 255 for im in fr]
        # lights mask: saturated blue / red pixels in the upper part (beacons) for the flashing effect
        a0 = arr[0]
        r, g, bl, al = a0[..., 0], a0[..., 1], a0[..., 2], a0[..., 3]
        upper = np.zeros_like(al)
        upper[: int(h * 0.45)] = 1
        beacon = (((bl > 0.7) & (r < 0.55)) | ((r > 0.8) & (g < 0.35) & (bl < 0.4))) & (al > 0.5) & (upper > 0)
        out[k] = {"frames": arr, "w": w, "h": h, "beacon": beacon.astype(np.float32)}
    return out


def veh_x(beat, start, w):
    """Left edge: in from the left, stop centred, out to the right (ease out / ease in)."""
    stop = W / 2 - w / 2
    b = beat - start
    if b < IN_B:
        u = b / IN_B
        return -w - 60 + (stop + w + 60) * (1 - (1 - u) ** 2), 1 - u
    if b < IN_B + ACT_B:
        return stop, 0.0
    u = (b - IN_B - ACT_B) / OUT_B
    return stop + (W + 60 - stop) * u * u, u


def paste(canvas, img, x, y):
    """Alpha-composite float RGBA img onto float RGB canvas at (x, y) (top-left), clipped."""
    h, w = img.shape[:2]
    x0, y0 = int(round(x)), int(round(y))
    ax0, ay0 = max(0, -x0), max(0, -y0)
    bx0, by0 = max(0, x0), max(0, y0)
    bx1, by1 = min(W, x0 + w), min(H, y0 + h)
    if bx1 <= bx0 or by1 <= by0:
        return
    sub = img[ay0:ay0 + by1 - by0, ax0:ax0 + bx1 - bx0]
    a = sub[..., 3:4]
    canvas[by0:by1, bx0:bx1] = canvas[by0:by1, bx0:bx1] * (1 - a) + sub[..., :3] * a


class Renderer:
    def __init__(self, seed, bmap):
        self.seed, self.bmap = seed, bmap
        self.order, self.segs, self.parade, self.total_beats = plan(seed)
        self.sc = old.Scene(seed)
        self.bg = self.sc.bg[..., :3].copy()
        self.spr = load_sprites()
        self.font = ImageFont.truetype(str(FONT), 130)

    def draw_vehicle(self, canvas, k, x, t, moving, beat, flash):
        s = self.spr[k]
        speed = 1.0 if moving else 0.0
        fi = int(t * 18 * speed) % 12 if moving else 0
        img = s["frames"][fi]
        # bounce on the beat while parked; small bump while driving
        ph = beat % 1.0
        if moving:
            dy = -4 * abs(math.sin(t * 9))
            sq = 1.0
        else:
            dy = -14 * max(0.0, math.sin(math.pi * ph)) ** 2
            sq = 1.0 + 0.03 * math.cos(2 * math.pi * ph)
        if flash > 0:
            glow = s["beacon"][..., None] * flash
            img = img.copy()
            img[..., :3] = np.clip(img[..., :3] + glow * 0.9, 0, 1)
        h = s["h"]
        if abs(sq - 1) > 1e-3:
            nh = int(h * sq)
            pil = Image.fromarray((img * 255).astype(np.uint8)).resize((s["w"], nh), Image.BILINEAR)
            img = np.asarray(pil).astype(np.float32) / 255
            h = nh
        y = ROAD_Y + 110 - h + dy
        # soft shadow
        sh = np.zeros((40, s["w"], 4), np.float32)
        yy = np.linspace(-1, 1, 40)[:, None]
        xx = np.linspace(-1, 1, s["w"])[None, :]
        sh[..., 3] = np.clip(1 - (xx ** 2 + yy ** 2), 0, 1) * 0.35
        paste(canvas, sh, x, ROAD_Y + 110 - 22)
        paste(canvas, img, x, y)
        if flash > 0:                                             # halo around the beacons
            m = s["beacon"]
            if m.any():
                ys, xs = np.nonzero(m)
                cx, cy = x + xs.mean(), y + ys.mean()
                r = 90
                Y, X = np.ogrid[-r:r, -r:r]
                halo = np.zeros((2 * r, 2 * r, 4), np.float32)
                col = img[ys, xs, :3].mean(0)
                halo[..., :3] = np.clip(col * 1.3, 0, 1)
                halo[..., 3] = np.clip(1 - np.sqrt(X ** 2 + Y ** 2) / r, 0, 1) ** 2 * 0.55 * flash
                paste(canvas, halo, cx - r, cy - r)

    def frame(self, t):
        bs = self.bmap["beat_s"]
        beat = t / bs
        canvas = self.bg.copy()
        for x, y, s in self.sc.clouds:                            # drifting clouds
            X = (x + t * 12) % (W + 400) - 200
            for dx, dy, r in ((0, 0, 44), (46, -16, 52), (96, 0, 42)):
                cx, cy, rr = X + dx * s, y + dy * s, r * s
                y0, y1 = int(max(0, cy - rr)), int(min(H, cy + rr))
                x0, x1 = int(max(0, cx - rr)), int(min(W, cx + rr))
                if y1 > y0 and x1 > x0:
                    Y, Xg = np.ogrid[y0:y1, x0:x1]
                    m = ((Xg - cx) ** 2 + (Y - cy) ** 2) <= rr * rr
                    canvas[y0:y1, x0:x1][m] = canvas[y0:y1, x0:x1][m] * 0.05 + 0.95
        label = None
        for k, start in self.segs:
            b = beat - start
            if 0 <= b < IN_B + ACT_B + OUT_B:
                x, _ = veh_x(beat, start, self.spr[k]["w"])
                parked = IN_B <= b < IN_B + ACT_B
                flash = 0.0
                if parked and VEH[k][6]:
                    flash = 1.0 if (beat * 2) % 2 < 1 else 0.25
                self.draw_vehicle(canvas, k, x, t, not parked, beat, flash)
                if parked:
                    u = (b - IN_B) / ACT_B
                    label = (k, min(1.0, u * 8, (1 - u) * 8))
        if beat >= self.parade:
            pb = beat - self.parade
            v = 300.0
            xpos = -200 + v * pb * bs
            for i, k in enumerate(self.order):
                X = xpos - sum(self.spr[o]["w"] + 140 for o in self.order[:i + 1])
                if -1300 < X < W + 50:
                    self.draw_vehicle(canvas, k, X, t, True, beat, 0.6 if VEH[k][6] and (beat * 2) % 2 < 1 else 0)
        img = Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8))
        if label:
            k, al = label
            d = ImageDraw.Draw(img, "RGBA")
            txt = VEH[k][1].upper()
            tw = d.textlength(txt, font=self.font)
            a = int(255 * al)
            d.text(((W - tw) / 2, 70), txt, font=self.font, fill=(*VEH[k][2], a),
                   stroke_width=14, stroke_fill=(255, 255, 255, a))
        total = self.total_beats * bs
        fade = max(0.0, min(1.0, t / 0.8, (total - t) / 1.5))
        out = np.asarray(img).astype(np.float32) * fade
        return out.astype(np.uint8)


def _render(args):
    seed, bmap, a, b, out = args
    R = Renderer(seed, bmap)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(R.frame(f / FPS).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--queue-dir", default=str(ROOT / "output" / "pilots"))
    ap.add_argument("--preview", default=None)
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else int(datetime.datetime.now().timestamp()) % 100000
    q = Path(a.queue_dir)
    work = q / f"_vehicles3d_work_{seed}"
    work.mkdir(parents=True, exist_ok=True)
    order, segs, parade, total_beats = plan(seed)
    song = M.plan(GENRE, seed, 60)
    music = work / "music.wav"
    bmap = M.render(M.plan(GENRE, seed, total_beats * 60.0 / song.bpm + 4), music)
    total = total_beats * bmap["beat_s"]
    print(f"{len(order)} vehicles, {total / 60:.1f} min, {bmap['bpm']:.0f} BPM: {order}")
    if a.preview:
        R = Renderer(seed, bmap)
        d = ROOT / "output" / "pilots" / "vehicles3d_preview"
        d.mkdir(parents=True, exist_ok=True)
        for s in a.preview.split(","):
            Image.fromarray(R.frame(float(s))).save(d / f"t{float(s):06.1f}.jpg", quality=85)
        for k, st in segs:
            print(f"   {k:10} {st * bmap['beat_s']:6.1f}s")
        return
    stem = f"sensory_vehicles3d_{GENRE}_{datetime.date.today():%Y%m%d}_{seed}"
    lines = {"intro": "Let's meet the busy vehicles!", "parade": "Here they all come! Beep beep!",
             "bye": "Bye bye, everyone! See you next time!"}
    for k, v in VEH.items():
        lines[f"hello_{k}"] = f"Here comes the {v[1]}!"
        lines[f"job_{k}"] = v[4]
        lines[f"bye_{k}"] = f"Bye bye, {v[1]}!"
    files = V.ensure(lines, "vehicles3d")
    bs = bmap["beat_s"]
    cues = [(files["intro"], 1.0 * bs, 1.4)]
    for k, st in segs:
        s_ = work / f"sfx_{VEH[k][5]}.wav"
        if not s_.exists():
            old.sfx(VEH[k][5], s_)
        cues += [(files[f"hello_{k}"], (st + 1) * bs, 1.5), (s_, (st + IN_B + 1) * bs, 0.8),
                 (files[f"job_{k}"], (st + IN_B + 6) * bs, 1.5), (s_, (st + IN_B + 13) * bs, 0.7),
                 (files[f"bye_{k}"], (st + IN_B + ACT_B - 1) * bs, 1.5)]
    cues += [(files["parade"], (parade + 2) * bs, 1.5), (files["bye"], (total_beats - 10) * bs, 1.5)]
    mixwav = work / "mix.wav"
    V.mix(music, cues, total, mixwav, music_vol=0.42)
    n = int(total * FPS)
    cuts = [n * i // a.procs for i in range(a.procs + 1)]
    parts = [work / f"p{i}.mp4" for i in range(a.procs)]
    with mp.Pool(a.procs) as pool:
        pool.map(_render, [(seed, bmap, cuts[i], cuts[i + 1], parts[i]) for i in range(a.procs)])
    (work / "l.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    vid = work / "v.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "l.txt"),
                    "-c", "copy", str(vid)], check=True)
    mp4 = q / f"{stem}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(vid), "-i", str(mixwav), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(mp4)], check=True)
    R = Renderer(seed, bmap)
    k0, st0 = segs[0]
    img = Image.fromarray(R.frame((st0 + IN_B + 10) * bs)).resize((1280, 720))
    dr = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT), 120)
    txt = "BUSY VEHICLES!"
    tw = dr.textlength(txt, font=font)
    dr.text(((1280 - tw) / 2, 560), txt, font=font, fill=(255, 225, 60), stroke_width=8, stroke_fill=(30, 30, 60))
    img.save(q / f"thumb_{stem}.png", "PNG", optimize=True)
    names = [VEH[k][1] for k in order]
    desc = f"""🚒 Beep beep! Meet the busy vehicles! {len(order)} shiny toy vehicles drive through a happy little town: {", ".join(names)}. Each one drives in, stops to say hello with its own sound, bounces to the music and drives away — and at the end they all parade past together!

What your little one will see and hear:
• The fire truck, ambulance and police car flash their lights (nee naw!)
• The garbage truck, tractor, digger and van rumble and chug
• The taxi and the delivery truck honk their horns, the race car goes zoom
• A friendly voice names every vehicle — great for first words

How to watch together:
• Say the vehicle's name before the voice does
• Make the sounds: beep beep, nee naw, chug chug!
• Ask: what colour is the fire truck?

🎵 Original music and sound effects synthesized by Happy Bear Kids — every sound made in code, © 2026.
🚗 Vehicle models: Car Kit by Kenney (kenney.nl), CC0. Town and animation by Happy Bear Kids. Voice: synthetic (Kokoro TTS).

Subscribe for counting, colours, trains and bedtime videos every week! 🐻💛

#vehiclesfortoddlers #firetruck #trucksforkids #kidsvideo #toddlerlearning #firstwords #happybearkids #policecar #digger #beepbeep"""
    import yaml
    meta = {"title": f"Busy Vehicles 🚒 Fire Truck, Police Car, Digger & More • Vehicles for Toddlers • {round(total / 60)} Minutes",
            "description": desc,
            "tags": ["vehicles for toddlers", "fire truck", "police car", "ambulance", "digger", "garbage truck", "tractor",
                     "race car", "taxi", "trucks for kids", "learn vehicles", "first words", "happy bear kids", "toddler learning"],
            "video_type": "sensory_vehicles", "language": "en", "is_short": False, "status": "public", "made_for_kids": True,
            "ai_generated": False, "music_source": "procedural", "voice": "Kokoro af_heart (synthetic)", "seed": seed,
            "duration_sec": int(total)}
    (q / f"meta_{stem}.yaml").write_text(yaml.dump(meta, allow_unicode=True, sort_keys=False))
    print(f"✅ {mp4}  {total / 60:.1f} min")


if __name__ == "__main__":
    main()
