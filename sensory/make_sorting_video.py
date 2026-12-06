"""Sort by Colour with Happy Bear — toddler "game play" video for Happy Bear Kids EN (code-drawn, own pictures,
own music, Kokoro voice). See sensory/sensory/sorting.py.

    cd /opt/kids_channel/sensory
    python3 make_sorting_video.py --preview 3,20,40,60            # stills -> output/pilots/sorting_preview/
    python3 make_sorting_video.py --queue-dir ../output/pilots     # full pilot render (run via history_channel/heavy.sh)
"""
from __future__ import annotations

import argparse
import datetime
import multiprocessing as mp
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sensory"))

from sensory import sorting as C                                # noqa: E402
from sensory import music as M                                   # noqa: E402
from sensory import voice as V                                   # noqa: E402

FONT = ROOT / "assets" / "fonts" / "BebasNeue-Regular.ttf"
GENRE = "march"


def setup(seed: int, estimate=False):
    rnd = random.Random(seed)
    pics = C.pick_rounds(rnd)
    L = C.lines(pics)
    if estimate:              # preview without TTS: ~2.6 words/s
        files, dur = {}, {k: 0.4 + len(v.split()) / 2.6 for k, v in L.items()}
    else:
        files = V.ensure(L, "sorting")
        dur = {k: V.duration(p) for k, p in files.items()}
    P = C.build(pics, dur, random.Random(seed + 1))
    return P, files


def _render_range(args):
    seed, a, b, out = args
    P, _ = setup(seed)
    R = C.Renderer(P)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{C.W}x{C.H}",
           "-r", str(C.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(R.frame(f / C.FPS).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")
    return out


def render_video(seed, total, out: Path, work: Path, procs=2):
    n = int(total * C.FPS)
    cuts = [n * i // procs for i in range(procs + 1)]
    parts = [work / f"part{i}.mp4" for i in range(procs)]
    with mp.Pool(procs) as pool:
        pool.map(_render_range, [(seed, cuts[i], cuts[i + 1], parts[i]) for i in range(procs)])
    lst = work / "parts.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)],
                   check=True)


def audio(P, files, seed, out: Path, work: Path):
    import soundfile as sf
    music = work / "music.wav"
    M.render(M.plan(GENRE, seed, P.total + 4), music)
    fx = {}
    for kind in {k for k, _ in P.sfx}:
        fx[kind] = work / f"fx_{kind}.wav"
        sf.write(str(fx[kind]), C.sfx(kind), 44100)
    cues = [(files[k], t, 1.0) for k, t in P.voice]
    cues += [(fx[k], t, 0.55 if k in ("swish", "whoosh") else 0.8) for k, t in P.sfx]
    V.mix(music, cues, P.total, out, music_vol=0.28)


def thumbnail(path: Path, P, seed):
    R = C.Renderer(P)
    t = P.moves[2].t_go + 0.5                       # a thing flying into its basket
    img = Image.fromarray(R.frame(t)).resize((1280, 720), Image.LANCZOS)
    dr = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT), 120)
    text = "SORT BY COLOUR!"
    tw = dr.textlength(text, font=font)
    x, y = (900 - tw) / 2 + 40, 560
    for dx in range(-6, 7, 3):
        for dy in range(-6, 7, 3):
            dr.text((x + dx, y + dy), text, font=font, fill=(40, 20, 80))
    dr.text((x, y), text, font=font, fill=(255, 230, 60))
    img.save(path, "PNG", optimize=True)


DESC = """🧺 It's sorting time with Happy Bear! Apples, bananas, broccoli, blueberries, carrots, grapes and more pop up one by one — and your little one helps: "What colour is the banana?" — think, say it out loud… "Yellow!" — and a little hand carries it into the yellow basket.

Round one: red, yellow and green baskets. Round two: blue, orange and purple. At the end we count everything we sorted, all the way to eighteen!

What your toddler will see and hear:
• A friendly question for every fruit, vegetable and toy, then a short pause with a ticking clock — time to answer!
• The colour name said out loud and shown in big coloured letters
• Things flying into the right basket, and baskets that bounce with joy
• A silly mistake each round — the thing jumps right back out of the wrong basket — and fixing it together
• Counting from one to eighteen at the end

How to watch together:
• Pause before the answer and ask your child: "What colour is it?"
• Point at the basket where it should go
• Afterwards, sort real toys or fruit at home into coloured bowls

Why it helps: sorting by colour is one of the first thinking games for toddlers. It builds colour words, matching, attention and early maths (same and different, counting groups).

🎵 Original music composed and synthesized by Happy Bear Kids — every note made in code, © 2026.
🎨 Original drawings and animation by Happy Bear Kids. Voice: synthetic (Kokoro TTS).

Subscribe for counting, colours, coloring and sorting games, lullabies and dance videos every week! 🐻💛

#sortingforkids #learncolors #colorsfortoddlers #sortinggame #toddlerlearning #preschool #happybearkids #kidsvideo #colours #educationalvideo"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--queue-dir", default=str(ROOT / "output" / "pilots"))
    ap.add_argument("--preview", default=None, help="comma separated seconds: render stills only")
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--no-voice", action="store_true", help="preview only: estimate line lengths, no TTS")
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else int(datetime.datetime.now().timestamp()) % 100000
    P, files = setup(seed, estimate=a.no_voice and bool(a.preview))
    print(f"plan: {P.total / 60:.1f} min, rounds {[[k for k, _ in it] for _, it in P.rounds]}")
    if a.preview:
        R = C.Renderer(P)
        d = ROOT / "output" / "pilots" / "sorting_preview"
        d.mkdir(parents=True, exist_ok=True)
        for sec in a.preview.split(","):
            Image.fromarray(R.frame(float(sec))).save(d / f"t{float(sec):06.1f}.jpg", quality=85)
        for i, (t0, t1) in enumerate(P.round_spans):
            print(f"   part {i}: {t0:6.1f}s – {t1:6.1f}s")
        print(f"stills -> {d}")
        return
    q = Path(a.queue_dir)
    q.mkdir(parents=True, exist_ok=True)
    work = q / f"_sorting_work_{seed}"
    work.mkdir(exist_ok=True)
    stem = f"sensory_sorting_{datetime.date.today():%Y%m%d}_{seed}"
    silent = work / "video.mp4"
    print(f"🎬 rendering {P.total:.0f}s with {a.procs} processes …")
    if silent.exists() and silent.stat().st_size > 1_000_000:
        print("   reusing rendered video from the work dir")
    else:
        render_video(seed, P.total, silent, work, a.procs)
    mixed = work / "mix.wav"
    audio(P, files, seed, mixed, work)
    mp4 = q / f"{stem}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(silent), "-i", str(mixed), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(mp4)], check=True)
    thumbnail(q / f"thumb_{stem}.png", P, seed)
    import yaml
    meta = {
        "title": f"Sort by Colour with Happy Bear 🧺 Learn Colors for Toddlers • Fruits, Veggies & Toys • {round(P.total / 60)} Minutes",
        "description": DESC,
        "tags": ["sorting for kids", "learn colors", "sorting game", "colors for toddlers", "colours for kids",
                 "toddler learning", "preschool", "learn colours", "color sorting", "happy bear kids", "counting to 18",
                 "educational video", "color names", "baby learning"],
        "video_type": "sensory_sorting", "language": "en", "is_short": False, "status": "public",
        "made_for_kids": True, "ai_generated": False, "music_source": "procedural",
        "voice": "Kokoro af_heart (synthetic)", "seed": seed, "genre": GENRE, "duration_sec": int(P.total),
    }
    (q / f"meta_{stem}.yaml").write_text(yaml.dump(meta, allow_unicode=True, sort_keys=False))
    print(f"✅ {mp4}\n   {meta['title']} ({len(meta['title'])} chars, {len(meta['description'].split())} words)")


if __name__ == "__main__":
    main()
