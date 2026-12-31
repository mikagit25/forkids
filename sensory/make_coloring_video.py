"""Coloring Game with Happy Bear — toddler "game play" video for Happy Bear Kids EN (code-drawn, own pictures,
own music, Kokoro voice). See sensory/sensory/coloring.py.

    cd /opt/kids_channel/sensory
    python3 make_coloring_video.py --preview 3,20,40,60            # stills -> output/pilots/coloring_preview/
    python3 make_coloring_video.py --queue-dir ../output/pilots     # full pilot render (run via history_channel/heavy.sh)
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

from sensory import coloring as C                                # noqa: E402
from sensory import music as M                                   # noqa: E402
from sensory import voice as V                                   # noqa: E402

FONT = ROOT / "assets" / "fonts" / "BebasNeue-Regular.ttf"
GENRE = "march"
THEME = "classic"          # set from --theme (forked render workers inherit it)


def setup(seed: int, estimate=False):
    rnd = random.Random(seed)
    pics = C.pictures(rnd, THEME)
    L = C.lines(pics)
    if estimate:              # preview without TTS: ~2.6 words/s
        files, dur = {}, {k: 0.4 + len(v.split()) / 2.6 for k, v in L.items()}
    else:
        files = V.ensure(L, "coloring")
        dur = {k: V.duration(p) for k, p in files.items()}
    P = C.build(pics, dur, random.Random(seed + 1))
    return P, files


def _render_range(args):
    seed, a, b, out = args
    P, _ = setup(seed)
    R = C.Renderer(P, str(FONT))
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
    R = C.Renderer(P, str(FONT))
    t = P.pic_spans[0][1] + 0.4                     # first picture, just coloured, alive
    img = Image.fromarray(R.frame(t)).resize((1280, 720), Image.LANCZOS)
    dr = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT), 120)
    text = "COLORING TIME!"
    tw = dr.textlength(text, font=font)
    x, y = (900 - tw) / 2 + 40, 560
    for dx in range(-6, 7, 3):
        for dy in range(-6, 7, 3):
            dr.text((x + dx, y + dy), text, font=font, fill=(40, 20, 80))
    dr.text((x, y), text, font=font, fill=(255, 230, 60))
    img.save(path, "PNG", optimize=True)


DESC = """🎨 It's coloring time with Happy Bear! A friendly paint brush plays a coloring game, and your little one helps: "What colour is the apple?" — think, say it out loud… "Red!" — and the colour splashes onto the picture.

In this video we color {pics}, and finish with a big rainbow: red, orange, yellow, green, blue, purple!

What your toddler will see and hear:
• A simple question for every part of the picture, then a short pause with a ticking clock — time to answer!
• The colour name said out loud and shown in big coloured letters
• The brush dipping into the paint pot and the colour spreading across the picture
• Silly mistakes to giggle at — "A blue apple? No, no, no! Apples are red!" — and fixing them together
• Every finished picture comes alive and earns a star

How to watch together:
• Pause and ask your child before the answer comes: "What colour is the sun?"
• Point at the paint pots and name the colours
• Afterwards, color the same pictures on paper with crayons

Why it helps: naming colours on familiar objects (red apple, yellow sun, green grass) links the colour word to the real world. The question-pause-answer rhythm invites toddlers to answer out loud, which builds early vocabulary and confidence.

🎵 Original music composed and synthesized by Happy Bear Kids — every note made in code, © 2026.
🎨 Original pictures and animation by Happy Bear Kids. Voice: synthetic (Kokoro TTS).

Subscribe for counting, colours, coloring games, lullabies and dance videos every week! 🐻💛

#coloringforkids #learncolors #coloringgame #colorsfortoddlers #toddlerlearning #preschool #happybearkids #kidsvideo #colours #educationalvideo"""


TITLES = {   # no duration in titles (owner 27.12.2026)
    "fruits": "Coloring Game with Happy Bear 🎨 Fruits & Veggies • Learn Colors for Toddlers • Banana & Strawberry",
    "farm": "Coloring Game with Happy Bear 🎨 Farm Animals • Learn Colors for Toddlers • Pig, Duck & Cow",
    "sea": "Coloring Game with Happy Bear 🎨 Under the Sea • Learn Colors for Toddlers • Crab, Whale & Octopus",
    "vehicles": "Coloring Game with Happy Bear 🎨 Things That Go • Learn Colors for Toddlers • Bus & Fire Truck",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--queue-dir", default=str(ROOT / "output" / "pilots"))
    ap.add_argument("--preview", default=None, help="comma separated seconds: render stills only")
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--no-voice", action="store_true", help="preview only: estimate line lengths, no TTS")
    ap.add_argument("--theme", default="classic", help="classic | " + " | ".join(__import__("sensory.coloring_sets", fromlist=["x"]).THEMES))
    a = ap.parse_args()
    global THEME
    THEME = a.theme
    seed = a.seed if a.seed is not None else int(datetime.datetime.now().timestamp()) % 100000
    P, files = setup(seed, estimate=a.no_voice and bool(a.preview))
    print(f"plan: {P.total / 60:.1f} min, pictures {[p.name for p in P.pics]}")
    if a.preview:
        R = C.Renderer(P, str(FONT))
        d = ROOT / "output" / "pilots" / "coloring_preview"
        d.mkdir(parents=True, exist_ok=True)
        for sec in a.preview.split(","):
            Image.fromarray(R.frame(float(sec))).save(d / f"t{float(sec):06.1f}.jpg", quality=85)
        for i, (t0, al, t1) in enumerate(P.pic_spans):
            print(f"   {P.pics[i].name:9} {t0:6.1f}s  alive {al:6.1f}s  out {t1:6.1f}s")
        print(f"stills -> {d}")
        return
    q = Path(a.queue_dir)
    q.mkdir(parents=True, exist_ok=True)
    work = q / f"_coloring_work_{seed}"
    work.mkdir(exist_ok=True)
    stem = f"sensory_coloring_{'' if THEME == 'classic' else THEME + '_'}{datetime.date.today():%Y%m%d}_{seed}"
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
    names = [p.name for p in P.pics if p.name != "rainbow"]
    nice = {"apple": "a red apple", "sun": "a sunny day", "fish": "a little fish", "house": "a house",
            "balloons": "balloons", "bear": "Happy Bear himself", "banana": "a yellow banana", "strawberry": "a strawberry",
            "carrot": "a crunchy carrot", "grapes": "grapes", "pumpkin": "a big pumpkin", "watermelon": "a watermelon slice",
            "cherries": "two cherries", "eggplant": "an eggplant",
            "pig": "a pink pig", "chick": "a little chick", "cow": "a brown cow", "duck": "a duck in the pond",
            "ladybug": "a ladybug", "frog": "a green frog", "barn": "a big red barn", "sunflower": "a sunflower",
            "crab": "a red crab", "octopus": "an octopus", "whale": "a blue whale", "starfish": "a starfish",
            "turtle": "a sea turtle", "jellyfish": "a jellyfish", "submarine": "a yellow submarine", "boat": "a sailing boat",
            "bus": "a school bus", "firetruck": "a fire truck", "police": "a police car", "train": "a little train",
            "tractor": "a tractor", "plane": "an airplane", "hotair": "a hot air balloon", "rocket": "a rocket"}
    pics = ", ".join(nice[n] for n in names[:-1]) + " and " + nice[names[-1]]
    import yaml
    meta = {
        "title": TITLES.get(THEME, "Coloring Game with Happy Bear 🎨 Learn Colors for Toddlers • Apple, Balloons & Rainbow"),
        "description": DESC.format(pics=pics),
        "tags": ["coloring for kids", "learn colors", "coloring game", "colors for toddlers", "colours for kids",
                 "toddler learning", "preschool", "learn colours", "rainbow colors", "happy bear kids", "kids coloring",
                 "educational video", "color names", "baby learning"],
        "video_type": "sensory_coloring", "theme": THEME, "language": "en", "is_short": False, "status": "public",
        "made_for_kids": True, "ai_generated": False, "music_source": "procedural",
        "voice": "Kokoro af_heart (synthetic)", "seed": seed, "genre": GENRE, "duration_sec": int(P.total),
    }
    while len(meta["title"]) > 95 and " • " in meta["title"]:     # YouTube limit 100 (emoji may count double): drop the last part
        meta["title"] = meta["title"].rsplit(" • ", 1)[0]
    (q / f"meta_{stem}.yaml").write_text(yaml.dump(meta, allow_unicode=True, sort_keys=False))
    print(f"✅ {mp4}\n   {meta['title']} ({len(meta['title'])} chars, {len(meta['description'].split())} words)")


if __name__ == "__main__":
    main()
