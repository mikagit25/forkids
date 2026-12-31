"""Lullabies of the World — traditional lullabies from many countries, our own arrangement (melodies.py + melodies_trad.py),
over the crib-mobile night scene (sensory/mobile.py). Owner 30.12.2026: «колыбельные народов мира», 30+ min, variety.

    python3 make_world_lullabies.py --out output/pilots/world_lullabies [--audio world.wav] [--minutes 34] [--seed 11]
Each tune is played 3 times (new instrument + accompaniment each time); a small caption «Country · Title» fades in
for 9 s at the start of every lullaby. → <stem>.mp4, thumb_<stem>.png, meta_<stem>.yaml (made_for_kids: true).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import date
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensory.melodies import TUNES, render_medley            # noqa: E402
from sensory import mobile as MOB                             # noqa: E402
from sensory import nightscenes as NS                         # noqa: E402

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
WORLD = ["suo_gan", "edo", "au_clair", "hine", "lulajze", "skye", "prinzchen", "dumpa", "rockabye", "fais_dodo",
         "sternlein", "guter_mond", "schaefchen", "dodo", "schlaf", "brahms", "twinkle",
         "norway", "sweden", "china_snail", "russia", "zulu",
         "ukraine", "czech", "basque", "ole", "solen", "bunting", "oneill346", "petrie", "highland_baloo", "nanita"]
COUNTRY_EXTRA = {"brahms": "Germany", "twinkle": "France / England", "frere": "France", "mary": "USA", "london": "England",
                 "rowboat": "USA"}
CASTS = [["bear", "rabbit", "panda", "elephant", "owl"], ["koala", "lion", "penguin", "cat", "monkey"],
         ["dog", "fox", "frog", "tiger", "rabbit"]]


def country(k):
    return TUNES[k].get("country") or COUNTRY_EXTRA.get(k, "")


def thumb(path: Path, cast, seed):
    w, h = 1920, 1080
    N = NS.Night("sky", "pose", list(cast)[:5], seed, w, h)
    fr = Image.fromarray(N.frame(7.0)).resize((1280, 720))
    d = ImageDraw.Draw(fr)
    for text, size, y, col in (("LULLABIES", 118, 470, (255, 236, 140)), ("OF THE WORLD", 84, 590, (255, 255, 255))):
        f = ImageFont.truetype(FONT, size)
        tw = d.textlength(text, font=f); x = (1280 - tw) / 2
        for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 5), (4, 4), (-4, 4), (4, -4), (-4, -4)):
            d.text((x + dx, y + dy), text, font=f, fill=(25, 15, 60))
        d.text((x, y), text, font=f, fill=col)
    fr.save(path, "PNG", optimize=True)


def render_night(out: Path, wav: Path, songs, seed: int, fps=15, w=1280, h=720):
    """Owner 30.12.2026 (after the mobile pilot): no ring/threads, more variety. Each lullaby gets its own night clip
    (background x motion x cast), 1.5 s fade to dark between lullabies, caption «Country · Title» for 9 s."""
    import subprocess, tempfile
    from sensory.characters import FAMILIES
    rnd = random.Random(seed)
    combos = [(b, m) for m in ("orbit", "drift") for b in NS.BACKGROUNDS]
    rnd.shuffle(combos)
    combos += [(b, "sway") for b in NS.BACKGROUNDS[:2]]
    pool = [a for a in FAMILIES["animals"]]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
                               capture_output=True, text=True).stdout.strip())
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); clips = []
        n_clips = min(len(combos), max(4, len(songs)))
        for c in range(n_clips):
            bg, mo = combos[c]
            cast = rnd.sample(pool, 3 if mo == "sway" else 5)
            N = NS.Night(bg, mo, cast, seed * 10 + c, w, h)
            path = td / f"clip{c}.mp4"
            p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                                  "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                                  "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)
            for f in range(int(NS.LOOP * fps)):
                p.stdin.write(N.frame(f / fps).tobytes())
            p.stdin.close(); p.wait()
            clips.append(path); print(f"  clip {c + 1}/{n_clips}: {bg} / {mo} / {cast}", flush=True)
        bounds = [0.0] + [s for _, s, _ in songs[1:]] + [dur]
        segs = []
        for i, (k, s0, _) in enumerate(songs):
            a, b = bounds[i], bounds[i + 1]
            L = b - a
            cap = f"{country(k)}  ·  {TUNES[k]['title'].split(' (')[0]}".replace("\\", "").replace(":", "\\:").replace("'", "\u2019")
            st = (s0 - a) + 1.0
            al = f"if(lt(t,{st + 1:.2f}),(t-{st:.2f}),if(lt(t,{st + 8:.2f}),1,({st + 9:.2f}-t)))"
            vf = (f"fade=in:st=0:d=1.5,fade=out:st={max(0, L - 1.5):.2f}:d=1.5,"
                  f"drawtext=fontfile={MOB.FONT}:text='{cap}':fontsize=30:fontcolor=0xF4ECD8:x=(w-text_w)/2:y=h-80:"
                  f"alpha='{al}':enable='between(t,{st:.2f},{st + 9:.2f})'")
            seg = td / f"seg{i:03d}.mp4"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-stream_loop", "-1", "-i", str(clips[i % len(clips)]),
                            "-t", f"{L:.3f}", "-vf", vf, "-r", str(fps), "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                            "-pix_fmt", "yuv420p", str(seg)], check=True)
            segs.append(seg)
        lst = td / "list.txt"; lst.write_text("".join(f"file '{x}'\n" for x in segs))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(wav),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-af", f"afade=in:d=3,afade=out:st={max(0, dur - 6):.2f}:d=6", "-t", f"{dur:.2f}",
                        "-movflags", "+faststart", str(out)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--audio")
    ap.add_argument("--minutes", type=float, default=30)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--keep-audio", action="store_true", help="keep <stem>.wav/.json (for re-rendering the picture)")
    ap.add_argument("--scene", choices=["night", "mobile"], default="night")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(a.seed)
    stem = f"sensory_world_lullabies_{date.today():%Y%m%d}_{a.seed}"
    if a.audio:
        wav = Path(a.audio); info = json.loads(wav.with_suffix(".json").read_text())
    else:
        if a.seed == 11 and not a.audio:                    # default seed → a fresh one per run (rotation calls without --seed)
            a.seed = int(__import__("time").time()) % 100000
            rnd = random.Random(a.seed)
            stem = f"sensory_world_lullabies_{date.today():%Y%m%d}_{a.seed}"
        order = rnd.sample(WORLD, len(WORLD))    # every video its own order; as many different songs as fit
        wav = out / f"{stem}.wav"
        info = render_medley(order, wav, a.seed, bpm=rnd.choice([68, 70, 72]), repeats=3, target_min=a.minutes, fill=True)
    title2key = {v["title"]: k for k, v in TUNES.items()}
    songs = [(title2key[t], s, e) for t, s, e in info["songs"]]
    cast = CASTS[a.seed % len(CASTS)]
    if a.scene == "mobile":
        caps = [(s + 1.0, f"{country(k)}  ·  {TUNES[k]['title'].split(' (')[0]}") for k, s, e in songs]
        MOB.render_mobile(out / f"{stem}.mp4", str(wav), cast, a.seed, captions=caps)
    else:
        render_night(out / f"{stem}.mp4", wav, songs, a.seed)
    thumb(out / f"thumb_{stem}.png", cast, a.seed)
    minutes = info["duration"] / 60
    write_meta(out, stem, songs, minutes, a.seed)
    if not a.audio and not a.keep_audio:            # the 300 MB work wav must not stay in the publishing queue
        wav.unlink(missing_ok=True)
        wav.with_suffix(".json").unlink(missing_ok=True)


def write_meta(out: Path, stem: str, songs, minutes: float, seed: int):
    seen, uniq = set(), []
    for k, s, e in songs:
        if (k, s) not in seen:
            seen.add((k, s)); uniq.append((k, s))
    chapters = "\n".join(f"{int(s) // 60}:{int(s) % 60:02d} {country(k)} — {TUNES[k]['title']}" for k, s in
                         [(k, 0 if i == 0 else s) for i, (k, s) in enumerate(uniq)])
    lands = list(dict.fromkeys(country(k) for k, _ in uniq))
    origins = "\n".join(f"• {TUNES[k]['title']} — {TUNES[k].get('origin', 'traditional / public domain')}"
                        for k in dict.fromkeys(k for k, _ in uniq))
    # title from the countries really in this video (owner rule: titles must match the content); English-speaking
    # countries last so the title shows the variety
    common = {"England", "Scotland", "USA", "United States", "Ireland"}
    clean = list(dict.fromkeys(c.split(" (")[0] for c in lands if "/" not in c))
    pick = [c for c in clean if c not in common] + [c for c in clean if c in common]
    c1, c2, c3 = pick[:3]
    title = [f"Lullabies of the World 🌍🌙 Gentle Cradle Songs from {c1}, {c2}, {c3} & More for Babies",
             f"Sleepy Lullabies from {c1}, {c2} and {c3} 🌙 World Cradle Songs for Babies",
             f"Bedtime Around the World 🌍 Lullabies from {c1}, {c2} & {c3} for Babies & Toddlers",
             f"{c1}, {c2} & {c3} Lullabies 🌙 Calm Cradle Songs of the World for Baby Sleep"][seed % 4]
    ex = []
    for k in dict.fromkeys(k for k, _ in uniq):
        if country(k) in common:
            continue
        ex.append(f"{TUNES[k]['title'].split(' (')[0]} from {country(k)}")
        if len(ex) == 4:
            break
    examples = ", ".join(ex[:-1]) + " and " + ex[-1]
    desc = f"""🌍🌙 Lullabies from around the world for babies and toddlers: gentle cradle songs from {', '.join(lands[:-1])} and {lands[-1]}, played softly on music box, harp, celesta, kalimba, felt piano and flute while sleepy animal friends float and circle under the moon: in a starry sky, over the night sea, among fireflies and in softly falling snow.

For hundreds of years parents everywhere have sung their children to sleep. Each country has its own lullabies, and many of them are still sung today. In this video you will hear {examples}, and more. In this bedtime video every lullaby is played three times, each time with a different instrument and a softer accompaniment, and a small caption shows where it comes from. The picture stays dark, slow and calm, with nothing sudden or bright, so it can be part of a quiet bedtime routine.

Lullabies:
{chapters}

Where the melodies come from:
{origins}

How families use it:
• Dim the lights, lower the volume and let the music play while your little one falls asleep
• Hum along, or tell your child which country each lullaby comes from
• For naps, car rides and quiet time

All melodies are traditional or by composers who died long ago (public domain). The arrangements and the recording are our own: every note is synthesized in code by Happy Bear Kids, and every night scene is drawn in code too.

🎵 Original arrangements composed and synthesized by Happy Bear Kids — every note made in code, © 2026.
🎨 Original characters and animation by Happy Bear Kids.

Subscribe for more lullabies, counting songs and calm videos every week! 🐻💛

#lullaby #lullabiesforbabies #worldlullabies #babysleep #bedtimemusic #musicbox #happybearkids"""
    meta = {"title": title,
            "description": desc,
            "tags": (["lullabies of the world", "world lullabies", "lullaby", "lullabies for babies", "baby sleep music",
                      "cradle song", "bedtime music", "music box lullaby", "sleep music for babies", "night sky", "happy bear kids"]
                     + [TUNES[k]["title"].split(" (")[0].lower() for k in dict.fromkeys(k for k, _ in uniq)])[:40],
            "video_type": "sensory_world_lullabies", "seed": seed, "genre": "lullaby", "duration_sec": int(minutes * 60),
            "songs": [TUNES[k]["title"] for k, _ in uniq], "countries": lands,
            "music_note": "Public-domain / traditional melodies (Wikipedia score blocks compiled with LilyPond, see sensory/sensory/pd_trad); arrangement and recording synthesized in code",
            "language": "en", "is_short": False, "status": "public", "made_for_kids": True, "ai_generated": False,
            "music_source": "procedural"}
    assert len(desc.split()) >= 200, len(desc.split())
    (out / f"meta_{stem}.yaml").write_text(yaml.dump(meta, allow_unicode=True, sort_keys=False))
    print(out / f"{stem}.mp4", f"{minutes:.1f} min", len(uniq), "lullabies from", len(lands), "countries")
    print("  ", title)


if __name__ == "__main__":
    main()
