#!/usr/bin/env python3
"""Missing A-Z object sprites for the Alphabet Train, same 3D style as assets/sprites_new (Together FLUX + rembg).
    python3 scripts/generate_abc_sprites.py [--force]
"""
import io, sys
from pathlib import Path
from PIL import Image
from rembg import remove
sys.path.insert(0, str(Path(__file__).resolve().parent))
import urllib.parse, urllib.request
TOKEN = (Path(__file__).resolve().parent.parent / "credentials" / "pollinations_token.txt").read_text().strip()
def flux_generate(prompt, key=None, seed=7):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
           + f"?width=1024&height=1024&nologo=true&model=flux&seed={seed}")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": "HappyBearKids/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.read()
    except Exception as e:
        print("   ", str(e)[:120]); return None
def load_key(): return None

OUT = Path(__file__).resolve().parent.parent / "assets" / "sprites_new" / "abc"
S = "single cute 3D Pixar-style {}, big round eyes, happy smile, soft studio light, centered, plain white background, no text, no letters"
O = "single cute glossy 3D Pixar-style {}, bright colors, soft studio light, centered, plain white background, no text, no letters"
PROMPTS = {
    "horse": S.format("brown baby horse (pony) with a fluffy mane"),
    "ice_cream": O.format("ice cream cone with two scoops, strawberry and vanilla, sprinkles"),
    "jellyfish": S.format("pink jellyfish with wavy tentacles"),
    "nest": O.format("bird nest made of twigs with three blue eggs"),
    "queen": S.format("cartoon queen character, golden crown, purple dress, child-friendly"),
    "violin": O.format("wooden violin with a bow"),
    "xylophone": O.format("toy xylophone with rainbow colored bars and two mallets"),
    "yoyo": O.format("red toy yo-yo with a string"),
    "zebra": S.format("baby zebra with black and white stripes"),
}
key = load_key()
OUT.mkdir(parents=True, exist_ok=True)
for name, p in PROMPTS.items():
    dst = OUT / f"{name}_3d.png"
    if dst.exists() and "--force" not in sys.argv:
        continue
    raw = flux_generate(p, key)
    if not raw:
        print("FAIL", name); continue
    img = Image.open(io.BytesIO(remove(raw))).convert("RGBA")
    bb = img.getbbox()
    if bb:
        img = img.crop(bb)
    side = max(img.size); sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(img, ((side - img.width) // 2, (side - img.height) // 2)); sq = sq.resize((1024, 1024), Image.LANCZOS)
    sq.save(dst); print("ok", name)
