"""Number Planes 1-10 — counting video for Happy Bear Kids EN (code-drawn, own characters + music + Kokoro voice).

    cd /opt/kids_channel/sensory
    python3 make_planes_video.py --preview 5,40,120,200,260     # stills (seconds) -> output/pilots/train_preview/
    python3 make_planes_video.py --queue-dir ../output/pilots    # full pilot render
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
from sensory import planes as T                                # noqa: E402
from sensory import voice as V                                   # noqa: E402

FONT = ROOT / "assets" / "fonts" / "BebasNeue-Regular.ttf"
GENRE = "bounce"


def whistle(path: Path, sr=44100):
    """A little propeller plane passing: a buzzing engine note that swells and fades (code-made)."""
    t = np.arange(int(sr * 1.6)) / sr
    env = np.sin(np.pi * np.clip(t / 1.6, 0, 1)) ** 1.5
    f = 110 + 25 * np.tanh((t - 0.8) * 3)                      # small pitch drop as it passes
    ph = 2 * np.pi * np.cumsum(f) / sr
    buzz = sum(np.sin(ph * h) / h for h in range(1, 9))         # saw-like engine
    sig = env * buzz * (0.75 + 0.25 * np.sin(2 * np.pi * 22 * t))
    sig = (sig / np.abs(sig).max() * 0.45).astype(np.float32)
    import soundfile as sf
    sf.write(str(path), sig, sr)


def setup(seed: int, work: Path):
    """Music + plan. The plan length is in beats; music is planned long enough, then trimmed."""
    bpm_guess = 104.0
    song = M.plan(GENRE, seed, 60.0)
    beat_s = 60.0 / song.bpm
    P = T.build_plan(seed, beat_s)
    T.finalize(P)
    total = P.total_beats * beat_s
    wav = work / f"train_{seed}_music.wav"
    bmap = M.render(M.plan(GENRE, seed, total + 4), wav)
    P.beat_s = bmap["beat_s"]
    return P, bmap, wav, P.total_beats * P.beat_s


def _render_range(args):
    seed, bmap, a, b, out = args
    P = T.build_plan(seed, bmap["beat_s"])
    T.finalize(P)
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
    files = V.ensure(T.lines(P.fruits), "planes")
    wh = work / "whistle.wav"
    whistle(wh)
    cues = [(files[c.key], c.beat * P.beat_s, c.vol) for c in P.cues]
    cues += [(wh, b * P.beat_s, 0.9) for b in P.whistles]
    V.mix(music_wav, cues, total, out, music_vol=0.45)


def thumbnail(path: Path, P, seed: int):
    R = T.Renderer(P, {"beats": [i * P.beat_s for i in range(4000)], "beat_s": P.beat_s}, seed)
    # a frame from the departure-ish moment with the engine and the first wagons, zoomed in
    # car 5 fully loaded, fruits dancing
    t = (next(s for s in P.segs if s[0] == "leave" and s[3]["k"] == 5)[1] - 1.5) * P.beat_s
    img = Image.fromarray(R.frame(t)).resize((1280, 720), Image.LANCZOS)
    dr = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT), 130)
    text = "NUMBER PLANES 1-10"
    tw = dr.textlength(text, font=font)
    x, y = (1280 - tw) / 2, 560
    for dx in range(-6, 7, 3):
        for dy in range(-6, 7, 3):
            dr.text((x + dx, y + dy), text, font=font, fill=(40, 20, 80))
    dr.text((x, y), text, font=font, fill=(255, 230, 60))
    img.save(path, "PNG", optimize=True)


DESC = """✈️ Zoom zoom! Here come the Number Planes! Ten colourful little planes fly in one by one — a propeller plane, a seaplane with floats, a stunt plane with a star — and every plane gets one more fruit friend in its open cabin: {seq}. Count from 1 to 10 together as the fruits hop aboard, then fly with the whole squadron over the green hills and count the planes again as they zoom past!

What your little one will see and hear:
• Planes number 1 to 10 — each with a big number on its side and the number shown on screen
• Fruits that hop into the planes one by one while a friendly voice counts out loud: one, two, three…
• "Let's count together!" — each plane is counted a second time, faster, with every fruit jumping on its number
• Spinning propellers, fluffy clouds and a happy, bouncy tune
• A squadron flight over the countryside and a counting fly-past of all ten planes
• Happy Bear waving hello and bye-bye from the airfield

How to watch together:
• Point at each fruit as it lands and say the number with the voice
• Spread your arms like wings and "fly" around the room when the planes zoom away
• Hold up your fingers for the plane number

Why it helps: counting real groups of objects (one apple, two bananas, three lemons…) builds number sense — the link between a number word, the written digit and how many things there are. Repetition with a beat makes it easy to remember.

🎵 Original music composed and synthesized by Happy Bear Kids — every note made in code, © 2026.
🎨 Original characters, planes and animation by Happy Bear Kids. Voice: synthetic (Kokoro TTS).

Subscribe for counting, colours, lullabies and dance videos every week! 🐻💛

#numberplanes #countingforkids #learntocount #1to10 #airplanesforkids #toddlerlearning #babysensory #preschool #happybearkids #kidsmusic #educationalvideo"""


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
            if s_[0] in ("intro", "depart", "ride", "passby", "finale") or (s_[0] == "arrive" and s_[3]["k"] in (1, 5, 10)):
                print(f"   {s_[0]:8} {s_[1] * P.beat_s:6.1f}s – {s_[2] * P.beat_s:6.1f}s")
        return

    stem = f"sensory_planes_{GENRE}_{datetime.date.today():%Y%m%d}_{seed}"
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
        "title": f"Counting Planes 1 to 10 ✈️ Count {_trio} • Toddler Counting • {round(total / 60)} Minutes"[:100],
        "description": DESC.format(seq=seq),
        "tags": ["counting planes", "number planes", "counting for kids", "learn to count", "1 to 10", "airplanes for kids", "airplane videos for toddlers",
                 "toddler learning", "preschool numbers", "counting fruits", "baby sensory", "happy bear kids",
                 "planes for toddlers", "numbers for toddlers", "educational video"],
        "video_type": "sensory_planes", "language": "en", "is_short": False, "status": "public",
        "made_for_kids": True, "ai_generated": False, "music_source": "procedural",
        "voice": "Kokoro af_heart (synthetic)", "seed": seed, "genre": GENRE, "duration_sec": int(total),
    }
    (q / f"meta_{stem}.yaml").write_text(yaml.dump(meta, allow_unicode=True, sort_keys=False))
    print(f"✅ {mp4}\n   {meta['title']}  ({len(meta['description'].split())} words); fruits {names}")


if __name__ == "__main__":
    main()
