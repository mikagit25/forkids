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
    img, st, cl = MOB._bg(w, h, seed)
    P = {"bg": img, "stars": st, "clouds": cl, "cast": cast, "chars": {}, "kern": {}}
    fr = Image.fromarray(MOB.frame(7.0, w, h, P)).resize((1280, 720))
    d = ImageDraw.Draw(fr)
    for text, size, y, col in (("LULLABIES", 118, 470, (255, 236, 140)), ("OF THE WORLD", 84, 590, (255, 255, 255))):
        f = ImageFont.truetype(FONT, size)
        tw = d.textlength(text, font=f); x = (1280 - tw) / 2
        for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 5), (4, 4), (-4, 4), (4, -4), (-4, -4)):
            d.text((x + dx, y + dy), text, font=f, fill=(25, 15, 60))
        d.text((x, y), text, font=f, fill=col)
    fr.save(path, "PNG", optimize=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--audio")
    ap.add_argument("--minutes", type=float, default=34)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(a.seed)
    stem = f"sensory_world_lullabies_{date.today():%Y%m%d}_{a.seed}"
    if a.audio:
        wav = Path(a.audio); info = json.loads(wav.with_suffix(".json").read_text())
    else:
        order = WORLD[:]; rnd.shuffle(order)
        wav = out / f"{stem}.wav"
        info = render_medley(order, wav, a.seed, bpm=rnd.choice([68, 70, 72]), repeats=3, target_min=a.minutes)
    title2key = {v["title"]: k for k, v in TUNES.items()}
    songs = [(title2key[t], s, e) for t, s, e in info["songs"]]
    caps = [(s + 1.0, f"{country(k)}  ·  {TUNES[k]['title'].split(' (')[0]}") for k, s, e in songs]
    cast = CASTS[a.seed % len(CASTS)]
    MOB.render_mobile(out / f"{stem}.mp4", str(wav), cast, a.seed, captions=caps)
    thumb(out / f"thumb_{stem}.png", cast, a.seed)
    minutes = info["duration"] / 60
    seen, uniq = set(), []
    for k, s, e in songs:
        if (k, s) not in seen:
            seen.add((k, s)); uniq.append((k, s))
    chapters = "\n".join(f"{int(s) // 60}:{int(s) % 60:02d} {country(k)} — {TUNES[k]['title']}" for k, s in
                         [(k, 0 if i == 0 else s) for i, (k, s) in enumerate(uniq)])
    lands = list(dict.fromkeys(country(k) for k, _ in uniq))
    origins = "\n".join(f"• {TUNES[k]['title']} — {TUNES[k].get('origin', 'traditional / public domain')}"
                        for k in dict.fromkeys(k for k, _ in uniq))
    desc = f"""🌍🌙 Lullabies from around the world for babies and toddlers: gentle cradle songs from {', '.join(lands[:-1])} and {lands[-1]}, played softly on music box, harp, celesta, kalimba, felt piano and flute while a little animal mobile turns slowly under the moon.

For hundreds of years parents everywhere have sung their children to sleep. Each country has its own lullabies, and many of them are still sung today: a Welsh mother's Suo Gân, the Japanese Edo Komoriuta, the French Au clair de la lune, the Māori Hine e Hine. In this bedtime video every lullaby is played three times, each time with a different instrument and a softer accompaniment, and a small caption shows where it comes from. The picture stays dark, slow and calm, with nothing sudden or bright, so it can be part of a quiet bedtime routine.

Lullabies:
{chapters}

Where the melodies come from:
{origins}

How families use it:
• Dim the lights, lower the volume and let the music play while your little one falls asleep
• Hum along, or tell your child which country each lullaby comes from
• For naps, car rides and quiet time

All melodies are traditional or by composers who died long ago (public domain). The arrangements and the recording are our own: every note is synthesized in code by Happy Bear Kids, and the mobile is drawn in code too.

🎵 Original arrangements composed and synthesized by Happy Bear Kids — every note made in code, © 2026.
🎨 Original characters and animation by Happy Bear Kids.

Subscribe for more lullabies, counting songs and calm videos every week! 🐻💛

#lullaby #lullabiesforbabies #worldlullabies #babysleep #bedtimemusic #musicbox #happybearkids"""
    meta = {"title": "Lullabies of the World 🌍🌙 Gentle Cradle Songs from Japan, Wales, France & More for Babies",
            "description": desc,
            "tags": ["lullabies of the world", "world lullabies", "lullaby", "lullabies for babies", "baby sleep music",
                     "cradle song", "bedtime music", "music box lullaby", "suo gan", "edo komoriuta", "au clair de la lune",
                     "hine e hine", "skye boat song", "rock a bye baby", "brahms lullaby", "sleep music for babies",
                     "crib mobile", "happy bear kids"],
            "video_type": "sensory_world_lullabies", "seed": a.seed, "genre": "lullaby", "duration_sec": int(minutes * 60),
            "songs": [TUNES[k]["title"] for k, _ in uniq], "countries": lands,
            "music_note": "Public-domain / traditional melodies (Wikipedia score blocks compiled with LilyPond, see sensory/sensory/pd_trad); arrangement and recording synthesized in code",
            "language": "en", "is_short": False, "status": "public", "made_for_kids": True, "ai_generated": False,
            "music_source": "procedural"}
    assert len(desc.split()) >= 200, len(desc.split())
    (out / f"meta_{stem}.yaml").write_text(yaml.dump(meta, allow_unicode=True, sort_keys=False))
    print(out / f"{stem}.mp4", f"{minutes:.1f} min", len(uniq), "lullabies from", len(lands), "countries")


if __name__ == "__main__":
    main()
