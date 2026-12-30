"""MIDI (compiled with LilyPond from the score blocks of Wikipedia articles, see *.ly) → sensory/melodies_trad.py.

Melody → (semitones above the tonic, beats); chords: per bar (or half bar in 4/4) the triad among I, ii, IV, V, vi
that covers most of the melody's note-time (strong beat counts double); the last chord is always I, the one before V.
    python3 build_trad.py
"""
from pathlib import Path
import mido

HERE = Path(__file__).resolve().parent
# key: (file, title, origin, tonic pitch class, beats per bar, harmony beats, pickup beats[, "drone"])
# country: shown in chapters / titles of "Lullabies of the World"
SPEC = {
    "suo_gan": ("suo_gan.midi", "Suo Gân", "traditional Welsh lullaby (printed c. 1800)", 2, 4, 2, 0),
    "sternlein": ("sternlein.midi", "Weißt du, wie viel Sternlein stehen (Do You Know How Many Stars)",
                  "German folk melody, first printed 1837", 5, 3, 3, 1),
    "guter_mond": ("guter_mond.midi", "Guter Mond (Gentle Moon)", "German folk song, c. 1800", 5, 4, 2, 1),
    "schlaf": ("schlaf_kindlein.midi", "Schlaf, Kindlein, schlaf (Sleep, Baby, Sleep)",
               "German folk lullaby, tune printed 1781", 5, 2, 2, 0),
    "au_clair": ("au_clair.midi", "Au clair de la lune", "French folk song, 18th century", 0, 4, 4, 0),
    "edo": ("edo.midi", "Edo Komoriuta (Edo Lullaby)", "Japanese traditional, Edo period", 4, 4, 4, 0, "drone"),
    "hine": ("hine.midi", "Hine e Hine", "Māori lullaby by Fanny Rose Howie, 1907", 7, 4, 2, 0),
    "dodo": ("dodo.midi", "Dodo, l'enfant do", "French traditional lullaby", 0, 4, 2, 0),
    "fais_dodo": ("fais_dodo.midi", "Fais dodo", "French traditional lullaby", 2, 3, 3, 1.5),
    "lulajze": ("lulajze.midi", "Lulajże, Jezuniu", "Polish traditional, 17th century", 5, 3, 3, 0),
    "prinzchen": ("prinzchen.midi", "Schlafe, mein Prinzchen (Sleep, My Little Prince)", "Bernhard Flies, 1796", 2, 3, 3, 0),
    "schaefchen": ("schaefchen.midi", "Wer hat die schönsten Schäfchen (Who Has the Prettiest Lambs)",
                   "German, melody J. F. Reichardt (d. 1814)", 5, 4, 2, 1),
    "dumpa": ("dumpa.midi", "Es wird scho glei dumpa (Night Is Falling)", "Austrian folk tune, words 1884", 8, 3, 3, 1),
    "rockabye": ("rockabye.midi", "Rock-a-bye Baby", "American, Effie Crockett, 1870s", 0, 3, 3, 0),
    "skye": ("skye.midi", "The Skye Boat Song", "Scottish air, published 1884", 7, 3, 3, 0),
    # 30.12.2026, transcribed by hand from scans Chrome found (Herman 1882, Botsford/Curtis 1920)
    "norway": ("norway.midi", "Ro, ro til Baltanskjær (Row to Baltanrock)", "Norwegian folk cradle-song, printed 1882", 4, 2, 2, 0),
    "sweden": ("sweden.midi", "Rö, rö, barnen (Hush, Hush, Baby Mine)", "Swedish folk cradle-song, printed 1882", 7, 4, 2, 0, "minor"),
    "china_snail": ("china_snail.midi", "Snail, Snail, Come Out", "Chinese baby-song, printed 1882", 2, 2, 2, 0, "drone"),
    "russia": ("russia.midi", "Spi, mladenets moi prekrasny (Cossack Lullaby)", "Russian, words M. Lermontov 1838, tune printed 1882", 7, 4, 2, 0, "minor"),
    "zulu": ("zulu.midi", "O tula, mntwana (Hush Thee, Baby)", "Zulu lullaby, recorded by Natalie Curtis, 1920", 4, 3, 3, 0.5),
    # 30.12.2026 from digital scores Chrome listed (Wikipedia score blocks) + abcnotation (old printed collections)
    "ukraine": ("ukraine.midi", "Oi khodyt son kolo vikon (The Dream Passes by the Windows)", "Ukrainian folk lullaby", 4, 3, 3, 0, "minor"),
    "czech": ("czech.midi", "Hajej, nynej (The Rocking Carol)", "Czech traditional", 5, 2, 2, 0),
    "basque": ("basque.midi", "Loa loa txuntxurun berde", "Basque traditional lullaby (Azkue collection)", 11, 4, 2, 0, "minor"),
    "ole": ("ole.midi", "Ole Lukøje (Little Ole with the Umbrella)", "Danish, melody Ole Jacobsen (1849-1921)", 5, 3, 3, 1.5),
    "solen": ("solen.midi", "Solen er så rød, mor (The Sun Is So Red, Mother)", "Danish, melody Carl Nielsen, 1915", 5, 3, 3, 0),
    "bunting": ("bunting.midi", "Bye, Baby Bunting", "English nursery rhyme, 1784", 0, 3, 3, 0),
    "oneill346": ("oneill346.midi", "An Irish Lullaby", "Irish air, O'Neill's Music of Ireland, 1903", 7, 2, 2, 0.5),
    "oneill233": ("oneill233.midi", "A Lullaby (Irish air)", "Irish air, O'Neill's Music of Ireland, 1903", 2, 3, 3, 0),
    "petrie": ("petrie.midi", "Ancient Lullaby", "Irish, George Petrie Collection, 1855", 3, 3, 3, 0.5),
    "nanita": ("nanita.midi", "A la nanita nana", "Spanish, melody José Ramón Gomis, 1904", 2, 3, 3, 0, "drone"),
    "highland_baloo": ("highland_baloo.midi", "The Highland Baloo", "Scottish, Hamilton's Universal Tune-Book, 1846", 5, 3, 3, 0),
}
COUNTRY = {"suo_gan": "Wales", "sternlein": "Germany", "guter_mond": "Germany", "schlaf": "Germany", "au_clair": "France",
           "edo": "Japan", "hine": "New Zealand (Māori)", "dodo": "France", "fais_dodo": "France", "lulajze": "Poland",
           "prinzchen": "Germany", "schaefchen": "Germany", "dumpa": "Austria", "rockabye": "USA", "skye": "Scotland",
           "norway": "Norway", "sweden": "Sweden", "china_snail": "China", "russia": "Russia", "zulu": "South Africa (Zulu)",
           "ukraine": "Ukraine", "czech": "Czech Republic", "basque": "Basque Country", "ole": "Denmark", "solen": "Denmark",
           "bunting": "England", "oneill346": "Ireland", "oneill233": "Ireland", "petrie": "Ireland", "highland_baloo": "Scotland", "nanita": "Spain"}
CH = {"I": (0, 4, 7), "ii": (2, 5, 9), "IV": (5, 9, 0), "V": (7, 11, 2), "vi": (9, 0, 4)}
CH_MINOR = {"i": (0, 3, 7), "iv": (5, 8, 0), "V": (7, 11, 2), "VI": (8, 0, 3), "III": (3, 7, 10), "VII": (10, 2, 5)}


def notes(path):
    mf = mido.MidiFile(str(path))
    tpb = mf.ticks_per_beat
    ev, t = [], 0
    on = {}
    for msg in mido.merge_tracks(mf.tracks):
        t += msg.time
        if msg.type == "note_on" and msg.velocity > 0:
            on[msg.note] = t
        elif msg.type in ("note_off", "note_on") and msg.note in on:
            ev.append((on.pop(msg.note), t, msg.note))
    ev.sort()
    out, cur = [], 0
    for s, e, n in ev:
        if s > cur:
            out.append((None, (s - cur) / tpb))
        out.append((n, (e - s) / tpb)); cur = e
    return out


def harmonize(mel, tonic_pc, bpb, hb, pickup, minor=False):
    chords = CH_MINOR if minor else CH
    tonic = "i" if minor else "I"
    total = sum(b for _, b in mel)
    nwin = int(round((total - pickup) / hb))
    seq, t = [], 0.0
    for n, b in mel:
        seq.append((t, b, None if n is None else (n - tonic_pc) % 12)); t += b
    out = []
    for w in range(nwin):
        w0, w1 = pickup + w * hb, pickup + (w + 1) * hb
        score = {}
        for c, pcs in chords.items():
            s = 0.0
            for t0, b, pc in seq:
                ov = max(0.0, min(t0 + b, w1) - max(t0, w0))
                if ov and pc is not None and pc in pcs:
                    s += ov * (2 if abs(t0 - w0) < 1e-6 else 1)
            score[c] = s + (0.3 if c in ("I", "i", "V") else 0.15 if c in ("IV", "iv") else 0)     # prefer the main chords
        out.append(max(score, key=score.get))
    if out:
        out[-1] = tonic
        if len(out) > 1 and out[-2] not in ("V", "IV", "iv"):
            out[-2] = "V"
    return out


lines = ['"""Traditional lullabies from Wikipedia score blocks, compiled with LilyPond (pd_trad/*.ly) — generated by',
         'pd_trad/build_trad.py, do not edit by hand. Same format as melodies.TUNES (C major, semitones above C)."""', "",
         "TRAD = {"]
for key, (f, title, origin, tpc, bpb, hb, pickup, *mode) in SPEC.items():
    raw = notes(HERE / f)
    pitched = [n for n, _ in raw if n is not None]
    tonic = max(p for p in range(36, 90) if p % 12 == tpc and p <= min(pitched) + 5)   # tonic at/below the low notes
    mel = [(None if n is None else n - tonic, round(b, 4)) for n, b in raw]
    while mel and mel[-1][0] is None:
        mel.pop()
    while mel and mel[0][0] is None:               # leading rests (abc2midi pickups)
        mel.pop(0)
    harm = harmonize([(None if n is None else n + tonic, b) for n, b in mel], tonic % 12, bpb, hb, pickup,
                     minor=bool(mode and mode[0] == "minor"))
    if mode and mode[0] == "drone":                     # modal tune (Japanese scale): soft tonic + fifth drone, no triads
        harm = ["D"] * len(harm)
    beats = sum(b for _, b in mel)
    lines.append(f"    {key!r}: dict(title={title!r}, origin={origin!r}, country={COUNTRY[key]!r}, beats_per_bar={bpb}, harmony_beats={hb}, pickup={pickup},")
    lines.append(f"        melody={mel!r},")
    lines.append(f"        harmony={harm!r}),")
    print(f"{key:11} {beats:5.1f} beats, range {min(n for n,_ in mel if n is not None)}..{max(n for n,_ in mel if n is not None)}, chords {' '.join(harm)}")
lines.append("}")
(HERE.parent / "melodies_trad.py").write_text("\n".join(lines) + "\n")
