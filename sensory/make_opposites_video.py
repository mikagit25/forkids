"""Opposites with Happy Bear — toddler game videos for Happy Bear Kids EN, one pair per episode (code-drawn pictures,
own music, Kokoro voice). See sensory/sensory/opposites.py.

    cd /opt/kids_channel/sensory
    python3 make_opposites_video.py --pair tall --no-voice --preview 5,20,40   # stills -> output/pilots/opposites_preview/
    python3 make_opposites_video.py --pair tall --queue-dir ../output/pilots/opposites   # full video (via heavy.sh)
Pairs: big tall long one full up fast
"""
from __future__ import annotations

import argparse
import datetime
import multiprocessing as mp
import random
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sensory"))

from sensory import opposites as B                               # noqa: E402
from sensory import voice as V                                   # noqa: E402
import make_coloring_video as MC                                 # noqa: E402  (audio mixer: music + voice + sfx)

FONT = ROOT / "assets" / "fonts" / "BebasNeue-Regular.ttf"
PAIR = "big"


def setup(seed: int, estimate=False):
    rnd = random.Random(seed)
    pair = B.PAIRS[PAIR]()
    rounds = B.choose(pair, rnd)
    L = B.script(pair, rounds)
    if estimate:
        files, dur = {}, {k: 0.4 + len(v.split()) / 2.4 for k, v in L.items()}
    else:
        files = V.ensure(L, "opposites")
        dur = {k: V.duration(p) for k, p in files.items()}
    P = B.build(pair, rounds, dur, random.Random(seed + 1))
    return P, files


def _render_range(args):
    seed, a, b, out = args
    P, _ = setup(seed)
    R = B.Renderer(P)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{B.W}x{B.H}",
           "-r", str(B.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(R.frame(f / B.FPS).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")
    return out


def render_video(seed, total, out: Path, work: Path, procs=2):
    n = int(total * B.FPS)
    cuts = [n * i // procs for i in range(procs + 1)]
    parts = [work / f"part{i}.mp4" for i in range(procs)]
    with mp.Pool(procs) as pool:
        pool.map(_render_range, [(seed, cuts[i], cuts[i + 1], parts[i]) for i in range(procs)])
    lst = work / "parts.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)],
                   check=True)


def thumbnail(path: Path, P):
    R = B.Renderer(P)
    r = P.rounds[0]
    im = Image.fromarray(R.frame(r.t_out - 1.0)).resize((1280, 720))
    d = ImageDraw.Draw(im)
    a, b = P.pair.a.upper(), P.pair.b
    for text, size, x, y, col in ((a, 170, 50, 10, (255, 115, 50)), (f"and {b}", 80, 60, 185, (90, 190, 75))):
        f = ImageFont.truetype(str(FONT), size)
        for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 5), (4, 4), (-4, 4), (4, -4), (-4, -4)):
            d.text((x + dx, y + dy), text, font=f, fill=(35, 28, 50))
        d.text((x, y), text, font=f, fill=col)
    im.save(path, "PNG", optimize=True)


DESC = """{A} or {b}? Play a fun learning game with Happy Bear! 🐻 Two pictures side by side, one {a} and one {b}. Happy Bear asks a question, waits a moment so your little one can point and answer, and then shows the answer with a label that looks like its word. Sometimes the pointer gets it wrong, and toddlers love to shout "No!" and fix it.

In this video: {pics}.

What children practise:
• The words {a} and {b} (opposites)
• Looking, comparing and pointing
• Answering a question during the pause
• Names of animals, fruits, vehicles and everyday things

Tips for parents:
• Pause the video and ask your child to point at the {a} one, then the {b} one
• Look for {a} and {b} things at home and say the words together
• Show the words with your hands and body — children remember opposites best when they move

Calm, clear pace for toddlers and preschoolers (2–5 years). Every word is spoken slowly and shown on screen.

🎨 Original pictures and animation by Happy Bear Kids. Voice: synthetic (Kokoro TTS). 🎵 Original music made in code by Happy Bear Kids.

Subscribe for counting, colours, coloring games, opposites, lullabies and dance videos every week! 🐻💛

#{tag} #opposites #toddlerlearning #preschool #learningvideo #happybearkids #kidsvideo #educationalvideo #toddlers #sizes"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--pair", default="big", choices=list(B.PAIRS))
    ap.add_argument("--queue-dir", default=str(ROOT / "output" / "pilots" / "opposites"))
    ap.add_argument("--preview", default=None)
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--no-voice", action="store_true")
    a = ap.parse_args()
    global PAIR
    PAIR = a.pair
    seed = a.seed if a.seed is not None else int(datetime.datetime.now().timestamp()) % 100000
    P, files = setup(seed, estimate=a.no_voice and bool(a.preview))
    print(f"plan: {P.total / 60:.1f} min, rounds {[r.item for r in P.rounds]}")
    if a.preview:
        R = B.Renderer(P)
        d = ROOT / "output" / "pilots" / "opposites_preview"
        d.mkdir(parents=True, exist_ok=True)
        for sec in a.preview.split(","):
            Image.fromarray(R.frame(float(sec))).save(d / f"t{float(sec):06.1f}.jpg", quality=85)
        for r in P.rounds:
            print(f"   {r.item:10} in {r.t_in:6.1f}  out {r.t_out:6.1f}  {'a' if r.ask_a else 'b'}{'  (mistake)' if r.mistake else ''}")
        return
    q = Path(a.queue_dir); q.mkdir(parents=True, exist_ok=True)
    work = q / f"_opposites_{PAIR}_work_{seed}"; work.mkdir(exist_ok=True)
    stem = f"sensory_opposites_{PAIR}_{datetime.date.today():%Y%m%d}_{seed}"
    silent = work / "video.mp4"
    print(f"🎬 rendering {P.total:.0f}s with {a.procs} processes …", flush=True)
    if not (silent.exists() and silent.stat().st_size > 1_000_000):
        render_video(seed, P.total, silent, work, a.procs)
    mixed = work / "mix.wav"
    MC.audio(P, files, seed, mixed, work)
    mp4 = q / f"{stem}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(silent), "-i", str(mixed), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(mp4)], check=True)
    thumbnail(q / f"thumb_{stem}.png", P)
    seen = []
    for r in P.rounds:
        pl = P.pair.spoken(r.item)[1]
        if pl not in seen:
            seen.append(pl)
    pics = ", ".join(seen[:-1]) + " and " + seen[-1]
    first = [x.title() for x in seen[:3]]
    A, b = P.pair.a.capitalize(), P.pair.b
    import yaml
    meta = {
        "title": f"{A} and {b.capitalize()} with Happy Bear 🐻 Learn Opposites for Toddlers • {first[0]}, {first[1]} & {first[2]}",
        "description": DESC.format(pics=pics, A=A, a=P.pair.a, b=b, tag=f"{P.pair.a}and{b}"),
        "tags": [f"{P.pair.a} and {b}", "opposites for kids", "learn opposites", f"{P.pair.a} and {b} for toddlers", "toddler learning",
                 "preschool learning", "sizes for kids", "happy bear kids", "learning game", "educational video",
                 "kids learning video", "baby learning", "early learning", "toddler game"],
        "video_type": "sensory_opposites", "pair": PAIR, "language": "en", "is_short": False, "status": "public",
        "made_for_kids": True, "ai_generated": False, "music_source": "procedural",
        "voice": "Kokoro af_heart (synthetic)", "seed": seed, "duration_sec": int(P.total),
    }
    while len(meta["title"]) > 95 and " • " in meta["title"]:     # YouTube limit 100 (emoji may count double): drop the last part
        meta["title"] = meta["title"].rsplit(" • ", 1)[0]
    (q / f"meta_{stem}.yaml").write_text(yaml.dump(meta, allow_unicode=True, sort_keys=False))
    print(f"✅ {mp4}\n   {meta['title']} ({len(meta['title'])} chars, {len(meta['description'].split())} words)")


if __name__ == "__main__":
    main()
