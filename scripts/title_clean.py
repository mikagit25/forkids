"""Owner 27.12.2026: no video length in titles on any channel (kids, Sacred Drift, Calm Classics) - YouTube shows it.
strip_duration() removes '• 4 Minutes', '| 1 Hour', '— 3 Hours', '| 25 min Classical…' and translated forms."""
import re

_NUM = r"(?:\d+(?:[.,]\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|forty-five|fifty|sixty|half an?|an?)"
_UNIT = (r"(?:hours?|hrs?|h|minutes?|mins?|min|seconds?|secs?|s|"
         r"horas?|minutos?|minuti|ore|segundos?|heures?|minutes|stunden?|minuten|std|jam|menit|detik|"
         r"ora|час(?:а|ов)?|ч|минут[аы]?|мин|секунд[аы]?|сек|с|"
         r"時間|分|秒|시간|분|초|小时|小時|分钟|分鐘|"
         r"ساعة|ساعات|ساعتان|ساعتين|دقيقة|دقائق|ثانية|ثوان)")
_DUR = rf"{_NUM}\s*\+?\s*{_UNIT}(?![a-zа-яё])(?:\s*(?:(?:and|e|y|et|und|и|dan|ve|i)\s+|و\s*)?{_NUM}\s*{_UNIT}(?![a-zа-яё]))?"
_SEP = r"[•|—–\-·:]"
# Arabic 'one hour' / 'two hours' without digits
_AR_WORDS = r"(?:ساعة واحدة|ساعتان|ساعتين|دقيقة واحدة|ساعة|دقيقة)"
# channel name (and its machine translations) as a separate last segment: '... | Sacred Drift', '... | Священный дрейф #shorts'
_CHANNEL = (r"(?:Sacred Drift|Happy Bear Kids|هابي بير كيدز|Urso Feliz para Crianças|Священный дрейф|Священный дрифт|Священный покой|神圣漂流|神圣漂移|神聖な漂流|神聖な流れ|성스러운 드리프트|신성한 드라이브|신성한 드리프트|"
            r"Sacro Drift|Drift Sacro|Drift Sagrado|Sagrado Drift|Deriva Sagrada|Flujo sagrado|Som Sagrado|Heilige Drift|Heiliger Drift|"
            r"Heilige Entspannung|Drift sacré|Dérive sacrée|Glissement Sacré|Harmonie sacrée|Drift Suci|"
            r"الانجراف المقدس|انجراف مقدس|انحراف مقدس|انحلال مقدس|انحناء مقدس|تدفق مقدس)")


def strip_channel(title: str) -> str:
    """'Cosmic Meditation 🌌 | Sacred Drift' -> 'Cosmic Meditation 🌌'; keeps 'Sacred Drift Sleep #3: ...' (series name)."""
    return re.sub(rf"\s*[|•—–\-]\s*{_CHANNEL}\s*(?=#|$|[•|]\s*\d{{4}}-\d\d-\d\d)", " ", title or "", flags=re.I).strip()


def strip_duration(title: str) -> str:
    t = re.sub(rf"\s*{_SEP}\s*{_AR_WORDS}\s*(?={_SEP}|#|$)", " ", title or "")
    # separator + duration (+ optional 'long'/'of') before the end, another separator or a hashtag
    t = re.sub(rf"\s*{_SEP}\s*{_DUR}(?:\s+(?:long|of\s+\w+))?\s*(?={_SEP}|#|$)", " ", t, flags=re.I)
    # duration at the very start of a segment: '| 25 min Classical for Babies' -> '| Classical for Babies'
    t = re.sub(rf"(?:(?<=^)|(?<={_SEP}\s)){_DUR}\s+", "", t, flags=re.I)
    # duration right before a separator without one of its own: 'Autumn Forest 🍂 4h 4min | Classical'
    t = re.sub(rf"\s*(?<![\w#]){_DUR}(?=\s*{_SEP})", " ", t, flags=re.I)
    # 29.12: a spelled-out length in the middle of a phrase: 'Sleepy Train 🌙 2 hours Sleep Video' (digits + full unit only)
    t = re.sub(r"(?<=\s)\d+(?:[.,]\d+)?\s*(?:hours?|hrs|minutes?|mins?|horas?|minutos?|heures?|stunden?|minuten|jam|menit|"
               r"ore|ora|minuti|час(?:а|ов)?|минут[аы]?)(?![a-zа-яё])\s+", "", t, flags=re.I)
    # '(25 min)', '25 Min. animation', '| 25 min, animation' (French translations)
    t = re.sub(rf"\s*\(\s*{_DUR}\s*\)", "", t, flags=re.I)
    t = re.sub(r"(?<=\s)\d+\s*min\.?,?\s+(?=\w)", "", t, flags=re.I)
    # duration at the very end without a separator: 'Meditación 🔮 3min'
    t = re.sub(rf"\s+{_DUR}\s*$", "", t, flags=re.I)
    # 29.12: a preposition left hanging where the length was: 'Animación infantil de 25 min |' -> 'Animación infantil |'
    if t != (title or ""):
        t = re.sub(rf"\s+(?:de|of|von|du|di|da|do|des)\s*(?={_SEP}|#|$)", " ", t, flags=re.I)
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
