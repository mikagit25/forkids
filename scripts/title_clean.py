"""Owner 27.12.2026: no video length in titles on any channel (kids, Sacred Drift, Calm Classics) - YouTube shows it.
strip_duration() removes '• 4 Minutes', '| 1 Hour', '— 3 Hours', '| 25 min Classical…' and translated forms."""
import re

_NUM = r"(?:\d+(?:[.,]\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|forty-five|fifty|sixty|half an?|an?)"
_UNIT = (r"(?:hours?|hrs?|h|minutes?|mins?|min|seconds?|secs?|"
         r"horas?|minutos?|minuti|ore|segundos?|heures?|minutes|stunden?|minuten|std|jam|menit|detik|"
         r"ساعة|ساعات|دقيقة|دقائق)")
_DUR = rf"{_NUM}\s*\+?\s*{_UNIT}(?![a-z])(?:\s*(?:and\s+|و\s*)?(?:{_NUM}\s*{_UNIT}(?![a-z]))?)?"
_SEP = r"[•|—–\-·:]"


def strip_duration(title: str) -> str:
    t = title or ""
    # separator + duration (+ optional 'long'/'of') before the end, another separator or a hashtag
    t = re.sub(rf"\s*{_SEP}\s*{_DUR}(?:\s+(?:long|of\s+\w+))?\s*(?={_SEP}|#|$)", " ", t, flags=re.I)
    # duration at the very start of a segment: '| 25 min Classical for Babies' -> '| Classical for Babies'
    t = re.sub(rf"(?:(?<=^)|(?<={_SEP}\s)){_DUR}\s+", "", t, flags=re.I)
    # duration right before a separator without one of its own: 'Autumn Forest 🍂 4h 4min | Classical'
    t = re.sub(rf"\s*(?<![\w#]){_DUR}(?=\s*{_SEP})", " ", t, flags=re.I)
    # duration at the very end without a separator: 'Meditación 🔮 3min'
    t = re.sub(rf"\s+{_DUR}\s*$", "", t, flags=re.I)
    t = re.sub(r"\s{2,}", " ", t)
    t = re.sub(rf"(\s*{_SEP}\s*){{2,}}", lambda m: " " + m.group(0).strip()[0] + " ", t)
    return re.sub(rf"[\s•|—–\-·:]+$", "", t).strip()


if __name__ == "__main__":
    for s in ["Number Carousel 1 to 10 🎠 Count Fruits with Happy Bear • Toddler Counting • 4 Minutes",
              "Cosmic Space Meditation Music ✨ • 1 Hour", "Deep Space Ambient — Sleep & Meditation Music 🌌 | 1 Hour",
              "Reiki & Healing Energy ✨ — 59 Minutes", "Chopin — Nocturne | 25 min Classical for Babies",
              "Sacred Drift Sleep #4: Dark Screen Deep Sleep Music 😴 • 10 Hours", "528 Hz Solfeggio • 3 Hours",
              "Count 1 to 10 with Bear & Frog 🔢 Sensory Counting for Babies & Toddlers • 4 Minutos",
              "Bach — Inventions | Piano for Study & Focus • 1 Hour", "Glacier Ice Cave — Arctic Dawn 🎵 Ambient Sounds #Shorts",
              "Name | 12 Min | Happy Bear Kids", "Wagner: Tannhäuser | Classical Music for Focus • 1.5 Hours"]:
        print(strip_duration(s))
