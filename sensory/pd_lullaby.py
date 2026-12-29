"""Classical / traditional lullabies from public-domain scores, arranged and performed in code (owner 29.12.2026:
"колыбельные — качество, а не количество"; Suno lullabies ran out).

The composer's own melody and harmony (Mutopia Project MIDI, Public Domain) are re-voiced for a baby bedtime sound:
melody on music box / celesta / flute / vibraphone, accompaniment on harp / soft piano / strings, slower than written,
soft dynamics; every round a new instrument pair and key, so the track never loops the same sound. FluidSynth +
FluidR3_GM (MIT) → our own performance (no existing recording, no Content ID owner).

    python3 pd_lullaby.py --set schubert_brahms --minutes 7 --out x.mp3      # one 6-8 min lullaby video
    python3 pd_lullaby.py --set medley --minutes 30 --out x.mp3              # all lullabies
    python3 pd_lullaby.py --list
Source MIDIs: sensory/pd_scores/*.mid (downloaded from mutopiaproject.org, see SOURCES.txt there).
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import tempfile
from pathlib import Path

import mido

ROOT = Path(__file__).resolve().parent.parent
MIDI_DIR = Path(__file__).resolve().parent / "pd_scores"
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"

# key: (file, melody tracks, title, composer + year, licence, slow factor)
TUNES = {
    "schubert": ("schubert_wiegen_lied.mid", [1], "Wiegenlied (Cradle Song), D. 498", "Franz Schubert, 1816", "Public Domain", 1.25),
    "brahms": ("LullabyBrahms-C.mid", [1], "Wiegenlied (Lullaby), Op. 49 No. 4", "Johannes Brahms, 1868", "Public Domain", 1.3),
    "ries": ("ries-wiegenlied.mid", [1], "Wiegenlied (Cradle Song)", "Ferdinand Ries (1784-1838)", "Public Domain", 1.15),
    "faure": ("faure_dolly_berceuse.mid", [1], "Berceuse from Dolly Suite, Op. 56", "Gabriel Fauré, 1894", "Public Domain", 1.15),
}
SETS = {
    "schubert_brahms": ["schubert", "brahms"],
    "brahms_ries": ["brahms", "ries"],
    "faure_schubert": ["faure", "schubert"],
    "medley": ["brahms", "schubert", "ries", "faure"],
}
# (melody program, accompaniment program, melody velocity, accompaniment velocity) — GM numbers
PAIRS = [(10, 46, 72, 44),   # music box + harp
         (8, 0, 66, 34),     # celesta + soft piano
         (73, 46, 60, 40),   # flute + harp
         (11, 48, 64, 30),   # vibraphone + strings
         (10, 0, 70, 34),    # music box + soft piano
         (8, 46, 66, 42)]    # celesta + harp
KEYS = [0, -2, 3, -5, 2, -3]   # transpose per round (semitones)


def arrange(src: Path, melody: list[int], slow: float, pair: tuple, shift: int, dst: Path):
    """Copy the score: melody tracks -> pair[0], all other pitched tracks -> pair[1]; slower; soft velocities."""
    mid = mido.MidiFile(src)
    out = mido.MidiFile(ticks_per_beat=mid.ticks_per_beat)
    mprog, aprog, mvel, avel = pair
    used = {}
    for i, tr in enumerate(mid.tracks):
        new = mido.MidiTrack()
        is_mel = i in melody
        for msg in tr:
            if msg.type == "set_tempo":
                msg = msg.copy(tempo=int(msg.tempo * slow))
            elif msg.type == "program_change":
                msg = msg.copy(program=mprog if is_mel else aprog)
            elif msg.type in ("note_on", "note_off"):
                if msg.channel == 9:
                    msg = mido.MetaMessage("text", text="", time=msg.time)
                else:
                    n = min(108, max(21, msg.note + shift))
                    vel = msg.velocity
                    if msg.type == "note_on" and vel > 0:
                        vel = max(14, min(100, int((mvel if is_mel else avel) * (0.85 + 0.3 * vel / 127))))
                    msg = msg.copy(note=n, velocity=vel)
                    used[msg.channel] = mprog if is_mel else aprog
            elif msg.type == "control_change" and msg.control == 7:
                msg = msg.copy(value=100)
            new.append(msg)
        out.tracks.append(new)
    # make sure every channel starts with the right instrument
    head = mido.MidiTrack([mido.Message("program_change", channel=c, program=p, time=0) for c, p in used.items()])
    head += [mido.Message("control_change", channel=c, control=91, value=70, time=0) for c in used]   # reverb send
    out.tracks.insert(0, head)
    if not any(m.type == "set_tempo" for t in mid.tracks for m in t):
        out.tracks[0].insert(0, mido.MetaMessage("set_tempo", tempo=int(500000 * slow), time=0))
    out.save(dst)


def render_round(key: str, pair, shift, wav: Path, tmp: Path):
    f, mel, *_rest, slow = TUNES[key]
    mid = tmp / f"{wav.stem}.mid"
    arrange(MIDI_DIR / f, mel, slow, pair, shift, mid)
    raw = tmp / f"{wav.stem}_raw.wav"
    subprocess.run(["fluidsynth", "-ni", "-g", "0.6", "-r", "44100", "-R", "1", "-C", "0", "-F", str(raw), SF2, str(mid)],
                   check=True, capture_output=True)
    # cut the silent tail fluidsynth leaves after the last note (keeps the natural decay)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af",
                    "areverse,silenceremove=start_periods=1:start_threshold=-60dB:start_silence=1.2,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-60dB,loudnorm=I=-21:TP=-3:LRA=7", "-ar", "44100", str(wav)], check=True)


def duration(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def build(set_name: str, minutes: float, out: Path, seed: int = 1) -> list[dict]:
    rnd = random.Random(seed)
    order = SETS[set_name]
    pairs = PAIRS[:]
    rnd.shuffle(pairs)
    target = minutes * 60
    parts, total, k = [], 0.0, 0
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        while total < target - 20:
            key = order[k % len(order)]
            wav = tmp / f"r{k:03d}.wav"
            render_round(key, pairs[k % len(pairs)], KEYS[(k + seed) % len(KEYS)], wav, tmp)
            d = duration(wav)
            parts.append({"tune": key, "wav": str(wav), "sec": d})
            total += d + 1.5
            k += 1
        # join with 1.5 s of silence, gentle room reverb, warm low-pass, -20 LUFS, fades
        lst = tmp / "list.txt"
        sil = tmp / "sil.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "1.5", str(sil)], check=True)
        lst.write_text("".join(f"file '{p['wav']}'\nfile '{sil}'\n" for p in parts))
        fade = max(0.0, total - 8)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-af", f"aformat=channel_layouts=stereo,highpass=f=60,aecho=0.8:0.6:60|120:0.25|0.15,lowpass=f=9000,"
                               f"loudnorm=I=-20:TP=-2:LRA=9,afade=t=in:d=3,afade=t=out:st={fade:.1f}:d=8",
                        "-ar", "44100", "-b:a", "192k", str(out)], check=True)
    t, info = 0.0, []
    for p in parts:
        f, mel, title, comp, lic, slow = TUNES[p["tune"]]
        info.append({"start": round(t, 1), "tune": p["tune"], "title": title, "composer": comp, "licence": lic})
        t += p["sec"] + 1.5
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="schubert_brahms", choices=sorted(SETS))
    ap.add_argument("--minutes", type=float, default=7)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for k, v in TUNES.items():
            print(f"{k:9} {v[2]} — {v[3]} ({v[4]})")
        print("sets:", ", ".join(f"{k}={'+'.join(v)}" for k, v in SETS.items()))
        return
    info = build(a.set, a.minutes, a.out, a.seed)
    a.out.with_suffix(".json").write_text(json.dumps(info, indent=1))
    print(f"{a.out}  {duration(a.out) / 60:.1f} min, {len(info)} rounds")


if __name__ == "__main__":
    main()
