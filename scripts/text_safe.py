"""Keep only the characters a font can actually draw (owner 12.12.2026: emoji / ✦ at the end of titles came out
as empty rectangles on Sacred Drift thumbnails — the same bug as June 2026 on kids thumbnails).
    from text_safe import drawable
    draw.text(..., drawable(title, FONT_PATH), font=font)
Use it for EVERY text drawn with PIL/cairo/ffmpeg drawtext whose content may come from a video title."""
import re
from functools import lru_cache


@lru_cache(maxsize=32)
def _cmap(font_path: str) -> frozenset:
    from fontTools.ttLib import TTFont
    f = TTFont(font_path, lazy=True, fontNumber=0)
    cps = set()
    for t in f["cmap"].tables:
        cps.update(t.cmap.keys())
    return frozenset(cps)


def drawable(text: str, *font_paths: str) -> str:
    """Drop characters missing from ALL given fonts (emoji, ✦, variation selectors…), tidy spaces and dangling separators."""
    cps = frozenset().union(*(_cmap(p) for p in font_paths)) if font_paths else frozenset(range(0x250))
    out = "".join(ch for ch in text if ch in " \n" or (ord(ch) in cps and ord(ch) not in (0xFE0F, 0x200D)))
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\s+([|•·—–-])\s*$", "", out)        # separator left at the end after an emoji was removed
    out = re.sub(r"^\s*([|•·—–-])\s+", "", out)
    return out.strip()


if __name__ == "__main__":
    import sys
    F = "/usr/share/fonts/truetype/custom/BebasNeue-Regular.ttf"
    for s in ["Sacred Sound Healing 🔔", "✦ Deep Sleep Meditation ✦", "Deep Sleep & Rain 🌧️ — Night Session, Dec 7, 2026 • 1 Hour"]:
        print(repr(drawable(s, F)), repr(drawable(s, "/usr/share/fonts/truetype/custom/Montserrat-Bold.ttf")))
