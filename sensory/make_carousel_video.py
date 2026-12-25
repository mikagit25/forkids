"""Number Carousel 1-10 — counting video for Happy Bear Kids EN (code-drawn, own characters + music + Kokoro voice).

    cd /opt/kids_channel/sensory
    python3 make_carousel_video.py --preview 5,40,120,200,260     # stills (seconds) -> output/pilots/train_preview/
    python3 make_carousel_video.py --queue-dir ../output/pilots    # full pilot render
"""
from __future__ import annotations

import argparse
import datetime
import multiprocessing as mp
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sensory"))

from sensory import music as M                                   # noqa: E402
from sensory import carousel as T                                # noqa: E402
from sensory import voice as V                                   # noqa: E402

FONT = ROOT / "assets" / "fonts" / "BebasNeue-Regular.ttf"
GENRE = "bounce"


def whistle(path: Path, sr=44100):
    """Carousel bell: two bright strikes (code-made)."""
    t = np.arange(int(sr * 1.6)) / sr
    sig = np.zeros_like(t)
    for t0 in (0.0, 0.32):
        tt = np.clip(t - t0, 0, None)
        env = (t >= t0) * np.exp(-tt * 3.2)
        sig += env * sum(a * np.sin(2 * np.pi * f * tt) for f, a in ((1568, 0.5), (3136, 0.22), (4704, 0.1), (2093, 0.25)))
    sig = (sig / np.abs(sig).max() * 0.55).astype(np.float32)
    import soundfile as sf
    sf.write(str(path), sig, sr)

def setup(seed: int, work: Path):
    """Music + plan. The plan length is in beats; music is planned long enough, then trimmed."""
    bpm_guess = 104.0
    song = M.plan(GENRE, seed, 60.0)
    beat_s = 60.0 / song.bpm
    P = T.build_plan(seed, beat_s)
    total = P.total_beats * beat_s
    wav = work / f"train_{seed}_music.wav"
    bmap = M.render(M.plan(GENRE, seed, total + 4), wav)
    P.beat_s = bmap["beat_s"]
    return P, bmap, wav, P.total_beats * P.beat_s


def _render_range(args):
    seed, bmap, a, b, out = args
    P = T.build_plan(seed, bmap["beat_s"])
    R = T.Renderer(P, bmap, seed)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{T.W}x{T.H}",
           "-r", str(T.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(R.frame(f / T.FPS).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")
    return out


def render_video(seed, bmap, total, out: Path, work: Path, procs=2):
    n = int(total * T.FPS)
    cuts = [n * i // procs for i in range(procs + 1)]
    parts = [work / f"part{i}.mp4" for i in range(procs)]
    def done(p, nframes):                       # a part finished in an earlier run (same seed) is reused
        if not p.exists():
            return False
        r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                            "stream=nb_read_packets", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
        return r.stdout.strip().isdigit() and int(r.stdout.strip()) == nframes
    todo = [(seed, bmap, cuts[i], cuts[i + 1], parts[i]) for i in range(procs) if not done(parts[i], cuts[i + 1] - cuts[i])]
    if todo:
        with mp.Pool(len(todo)) as pool:
            pool.map(_render_range, todo)
    lst = work / "parts.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(out)], check=True)


def audio(P, music_wav: Path, total: float, out: Path, work: Path):
    files = V.ensure(T.lines(P.fruits), "carousel")
    wh = work / "whistle.wav"
    whistle(wh)
    cues = [(files[c.key], c.beat * P.beat_s, c.vol) for c in P.cues]
    cues += [(wh, b * P.beat_s, 0.9) for b in P.whistles]
    V.mix(music_wav, cues, total, out, music_vol=0.45)


def thumbnail(path: Path, P, seed: int):
    R = T.Renderer(P, {"beats": [i * P.beat_s for i in range(4000)], "beat_s": P.beat_s}, seed)
    # a frame from the departure-ish moment with the engine and the first wagons, zoomed in
    t = (next(s for s in P.segs if s[0] == "count")[1] + 8.3) * P.beat_s
    img = Image.fromarray(R.frame(t)).resize((1280, 720), Image.LANCZOS)
    dr = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT), 130)
    text = "NUMBER CAROUSEL 1-10"
    tw = dr.textlength(text, font=font)
    x, y = (1280 - tw) / 2, 560
    for dx in range(-6, 7, 3):
        for dy in range(-6, 7, 3):
            dr.text((x + dx, y + dy), text, font=font, fill=(40, 20, 80))
    dr.text((x, y), text, font=font, fill=(255, 230, 60))
    img.save(path, "PNG", optimize=True)


DESC = """🎠 Hop on the Number Carousel! Ten colourful teacup seats go round and round, and every seat gets one more fruit friend: {seq}. Count from 1 to 10 together as the fruits hop into their seats, then watch the carousel spin to the music and count the seats again as they come round to the front!

What your little one will see and hear:
• Seats number 1 to 10 — each with a big number on the cup and the number shown on screen
• Fruits that hop into the seats one by one while a friendly voice counts out loud: one, two, three…
• "Let's count together!" — each seat is counted a second time, faster, with every fruit jumping on its number
• A spinning carousel with a striped roof, twinkling lights and a happy, bouncy tune
• Happy Bear, the carousel keeper, dancing along

How to watch together:
• Point at each fruit as it lands and say the number with the voice
• Hold up your fingers for the seat number
• Spin around with your hands up when the carousel spins — "Wheee!"

Why it helps: counting real groups of objects (one pumpkin, two carrots, three lemons…) builds number sense — the link between a number word, the written digit and how many things there are. Repetition with a beat makes it easy to remember.

🎵 Original music composed and synthesized by Happy Bear Kids — every note made in code, © 2026.
🎨 Original characters, carousel and animation by Happy Bear Kids. Voice: synthetic (Kokoro TTS).

Subscribe for counting, colours, lullabies and dance videos every week! 🐻💛

#numbercarousel #countingforkids #learntocount #1to10 #merrygoround #toddlerlearning #babysensory #preschool #happybearkids #kidsmusic #educationalvideo"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--queue-dir", default=str(ROOT / "output" / "pilots"))
    ap.add_argument("--preview", default=None, help="comma separated seconds: render stills only")
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else int(datetime.datetime.now().timestamp()) % 100000
    q = Path(a.queue_dir).resolve()          # absolute: the ffmpeg concat list resolves paths from its own folder
    q.mkdir(parents=True, exist_ok=True)
    work = q / f"_train_work_{seed}"
    work.mkdir(exist_ok=True)

    P, bmap, music_wav, total = setup(seed, work)
    print(f"plan: {P.total_beats:.0f} beats, {bmap['bpm']:.0f} BPM, {total / 60:.1f} min; fruits: {P.fruits}")
    if a.preview:
        R = T.Renderer(P, bmap, seed)
        d = ROOT / "output" / "pilots" / "train_preview"
        d.mkdir(parents=True, exist_ok=True)
        for sec in a.preview.split(","):
            Image.fromarray(R.frame(float(sec))).save(d / f"t{float(sec):06.1f}.jpg", quality=85)
        print(f"stills -> {d}")
        for s_ in P.segs:
            if s_[0] in ("intro", "depart", "ride", "passby", "finale"):
                print(f"   {s_[0]:8} {s_[1] * P.beat_s:6.1f}s – {s_[2] * P.beat_s:6.1f}s")
        return

    stem = f"sensory_carousel_{GENRE}_{datetime.date.today():%Y%m%d}_{seed}"
    silent = work / "video.mp4"
    print(f"🎬 rendering {total:.0f}s with {a.procs} processes …")
    render_video(seed, bmap, total, silent, work, a.procs)
    mixed = work / "mix.wav"
    audio(P, music_wav, total, mixed, work)
    mp4 = q / f"{stem}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(silent), "-i", str(mixed), "-map", "0:v:0",
                    "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(mp4)], check=True)
    thumbnail(q / f"thumb_{stem}.png", P, seed)
    names = [T.FRUITS[f][1] for f in P.fruits]
    seq = ", ".join(f"{i} {T.FRUITS[f][0] if i == 1 else T.FRUITS[f][1]}" for i, f in enumerate(P.fruits, start=1))
    # 25.12.2026: name the fruits really shown, so the weekly rotation never repeats a title
    _u = list(dict.fromkeys(n.replace("_", " ").title() for n in names))
    _trio = (f"{_u[0]}, {_u[1]} & {_u[2]}" if len(_u) >= 3 else " & ".join(_u)) or "Fruits"
    import yaml
    meta = {
        "title": f"Number Carousel 1 to 10 🎠 Count {_trio} • Toddler Counting • {round(total / 60)} Minutes"[:100],
        "description": DESC.format(seq=seq),
        "tags": ["number carousel", "counting for kids", "learn to count", "1 to 10", "merry go round", "carousel for kids",
                 "toddler learning", "preschool numbers", "counting fruits", "baby sensory", "happy bear kids",
                 "kids carousel video", "numbers for toddlers", "educational video"],
        "video_type": "sensory_carousel", "language": "en", "is_short": False, "status": "public",
        "made_for_kids": True, "ai_generated": False, "music_source": "procedural",
        "voice": "Kokoro af_heart (synthetic)", "seed": seed, "genre": GENRE, "duration_sec": int(total),
    }
    (q / f"meta_{stem}.yaml").write_text(yaml.dump(meta, allow_unicode=True, sort_keys=False))
    print(f"✅ {mp4}\n   {meta['title']}  ({len(meta['description'].split())} words); fruits {names}")


if __name__ == "__main__":
    main()
