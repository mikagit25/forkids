"""Alphabet Train — the Number Train engine carrying letters: wagon k holds a big LetterFriend and a thing that starts
with that letter (A - apple, B - balloon ...). Original code-drawn train + own 3D sprites, own music, Kokoro voice."""
from __future__ import annotations

from pathlib import Path

from .train import Cue, Plan, WAGON_COLORS, journey

SPR = Path(__file__).resolve().parents[2] / "assets" / "sprites_new"
# letter -> (spoken letter name, word, sprite relative to assets/sprites_new or None if we have none yet)
WORDS = {
    "A": ("Ay", "apple", "fruits/apple_3d.png"), "B": ("Bee", "balloon", "objects/balloon_3d.png"),
    "C": ("See", "cat", "animals/cat_3d.png"), "D": ("Dee", "dog", "animals/dog_3d.png"),
    "E": ("Ee", "elephant", "animals/elephant_3d.png"), "F": ("Eff", "frog", "animals/frog_3d.png"),
    "G": ("Jee", "grapes", "fruits/grapes_3d.png"), "H": ("Aitch", "horse", "abc/horse_3d.png"),
    "I": ("Eye", "ice cream", "abc/ice_cream_3d.png"), "J": ("Jay", "jellyfish", "abc/jellyfish_3d.png"),
    "K": ("Kay", "koala", "animals/koala_3d.png"), "L": ("Ell", "lion", "animals/lion_3d.png"),
    "M": ("Em", "monkey", "animals/monkey_3d.png"), "N": ("En", "nest", "abc/nest_3d.png"),
    "O": ("Oh", "owl", "animals/owl_3d.png"), "P": ("Pee", "penguin", "animals/penguin_3d.png"),
    "Q": ("Cue", "queen", "abc/queen_3d.png"), "R": ("Ar", "rabbit", "animals/rabbit_3d.png"),
    "S": ("Ess", "sun", "objects/sun_3d.png"), "T": ("Tee", "tiger", "animals/tiger_3d.png"),
    "U": ("You", "unicorn", "animals/unicorn_3d.png"), "V": ("Vee", "violin", "abc/violin_3d.png"),
    "W": ("Double you", "whale", "animals/blue_whale_3d.png"), "X": ("Ex", "xylophone", "abc/xylophone_3d.png"),
    "Y": ("Why", "yo-yo", "abc/yoyo_3d.png"), "Z": ("Zee", "zebra", "abc/zebra_3d.png"),
}


def sprite(letter: str) -> str | None:
    p = SPR / WORDS[letter][2]
    return str(p) if p.exists() else None


def lines(letters: list[str]) -> dict[str, str]:
    d = {"aboard": "All aboard the Alphabet Train!", "choo": "Choo choo!", "go": "Here we go!",
         "wagons": "Let's say the letters!", "yay": "Hooray! We know our letters!", "bye": "Bye bye, Alphabet Train!"}
    for L in letters:
        name, word, _ = WORDS[L]
        d[f"L{L}"] = f"{name}!"
        d[f"for{L}"] = f"{name} is for {word}!" if sprite(L) else f"{name}!"
        d[f"rep{L}"] = f"{name}, {name}, {word}!" if sprite(L) else f"{name}, {name}!"
    return d


def build_plan(seed: int, beat_s: float, letters: str = "ABCDEFGHIJKLMNOPQRSTUVWXYZ") -> Plan:
    letters = list(letters)
    P = Plan(letters, beat_s)
    P.n = len(letters)
    b = 0.0
    P.segs.append(("intro", b, b + 16, {}))
    P.whistles.append(b + 1)
    P.cues += [Cue(b + 4, "aboard"), Cue(b + 10, "choo")]
    b += 16
    for k, L in enumerate(letters, start=1):
        col = WAGON_COLORS[(k - 1) % 10]
        cargo = [f"letter:{L}"] + ([f"png:{sprite(L)}"] if sprite(L) else [])
        P.cargo[k] = cargo
        P.wagon_text[k] = f"{L}{L.lower()}"
        P.pass_key[k] = f"L{L}"
        start = b
        P.segs.append(("pan", b, b + 3, {"k": k}))
        b += 3
        P.pops[(k, 0)] = b + 1                       # the letter jumps in
        P.cues.append(Cue(b + 1, f"L{L}"))
        P.labels.append((b + 1, b + 4, f"{L}{L.lower()}", col))
        b += 3
        if len(cargo) > 1:                           # ... then its friend
            P.pops[(k, 1)] = b + 1
            P.cues.append(Cue(b + 1, f"for{L}"))
            P.labels.append((b + 1, b + 5, WORDS[L][1].upper(), col))
            b += 5
        P.cues.append(Cue(b, f"rep{L}", 1.3))
        P.segs.append(("recount", b, b + len(cargo), {"k": k}))
        b += 4
        P.segs.append(("wagon", start + 3, b, {"k": k}))
    return journey(P, b)
