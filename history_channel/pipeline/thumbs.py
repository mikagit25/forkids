"""Thumbnail styles besides the classic one in publish.thumbnail (28.12.2026, CTR 2.6 % was the bottleneck).

Competitor study (top videos on our topics): colour or colourised photos, one large subject or face, 2-4 words that ADD
to the title instead of repeating it, one bright accent (red bar / arrow). No AI-generated people or events: only real
archive photos, crop/zoom and DDColor colourisation (allowed by the channel rules).

episode.yaml:
  thumbnail:
    style: color | hook | split        # classic = old template (default)
    image: <manifest id>               # main photo; split: also image2
    crop: [x0, y0, x1, y1]             # fractions; tight crops on the subject work best
    hook: "ONE CHOLERA PUMP"           # 2-4 words, not the title
    small: "LONDON 1854"               # optional second line
    arrow: [x, y]                      # hook style: red arrow pointing at this point (fractions of the 1280x720 frame)
    colorize: true                     # color style default true; hook/split default false
    text: top | left                   # top: hook above (people at the bottom stay visible); left: portrait layout (color style)
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from .render import font

W, H = 1280, 720
YELLOW = (255, 214, 64)
WHITE = (250, 248, 242)
RED = (205, 38, 32)
INK = (10, 10, 12)


def _load(ep_dir: Path, item: dict, crop, colorize: bool) -> Image.Image:
    path = ep_dir / item["file"]
    if colorize:
        try:
            from .vision import colorize as ddcolor, is_grayscale
            import cv2
            if is_grayscale(cv2.imread(str(path))):
                c = ddcolor(path)
                if c:
                    path = c
        except Exception as e:                       # model missing: fall back to a warm toned print
            print(f"   ! colorize failed ({e}); toned print instead")
    im = Image.open(path).convert("RGB")
    if crop:
        x0, y0, x1, y1 = crop
        im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    return im


def _grade(im: Image.Image, color: bool) -> Image.Image:
    im = ImageOps.autocontrast(im, cutoff=1.0)
    if color:
        im = ImageEnhance.Color(im).enhance(1.35)
        im = ImageEnhance.Contrast(im).enhance(1.15)
    else:
        g = ImageEnhance.Contrast(ImageOps.grayscale(im)).enhance(1.4)
        im = ImageOps.colorize(g, (14, 12, 10), (245, 236, 220))   # warm, deep blacks (not flat grey)
    return im


def _vignette(im: Image.Image, strength=0.55) -> Image.Image:
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([-W * 0.15, -H * 0.25, W * 1.15, H * 1.25], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(160))
    dark = Image.new("RGB", (W, H), INK)
    return Image.composite(im, Image.blend(im, dark, strength), m)


def _bottom_shade(im: Image.Image, h0=0.45, top=False) -> Image.Image:
    g = Image.new("L", (1, H))
    for y in range(H):
        yy = (H - 1 - y) if top else y              # top: text sits at the top, shade from above
        t = max(0.0, (yy / H - h0) / (1 - h0))
        g.putpixel((0, y), int(225 * t ** 1.2))
    return Image.composite(Image.new("RGB", (W, H), INK), im, g.resize((W, H)))


def _fit_text(d, text, max_w, size, weight=700):
    f = font("Oswald.ttf", size, weight)
    while size > 70 and d.textlength(text, font=f) > max_w:
        size -= 6
        f = font("Oswald.ttf", size, weight)
    return f


def _hook_block(im, hook: str, small: str | None, color=YELLOW, y_bottom=H - 60, accent=True, top=False):
    d = ImageDraw.Draw(im)
    lines = hook.upper().split("\n") if "\n" in hook else _two_lines(hook.upper())
    fb = _fit_text(d, max(lines, key=len), int(W * 0.62), 150)   # leave the right side of the photo free
    lh = int(fb.size * 1.02)
    y = 30 if top else y_bottom - lh * len(lines) - (96 if small else 0)
    for ln in lines:
        d.text((58, y), ln, font=fb, fill=color, stroke_width=6, stroke_fill=INK)
        y += lh
    if small:
        fs = font("Oswald.ttf", 58, 600)
        tw = d.textlength(small.upper(), font=fs)
        if accent:
            d.rectangle([52, y + 34, 52 + tw + 24, y + 102], fill=RED)
        d.text((64, y + 32), small.upper(), font=fs, fill=WHITE)


def _two_lines(s: str):
    w = s.split()
    if len(w) <= 2 or len(s) <= 14:
        return [s]
    best = min(range(1, len(w)), key=lambda k: abs(len(" ".join(w[:k])) - len(" ".join(w[k:]))))
    return [" ".join(w[:best]), " ".join(w[best:])]


def _arrow(im, xy):
    d = ImageDraw.Draw(im)
    x, y = xy[0] * W, xy[1] * H
    sx, sy = x - 210, y - 150                      # from upper-left towards the point
    if x < W * 0.35:
        sx = x + 210
    d.line([(sx, sy), (x, y)], fill=RED, width=22)
    import math
    a = math.atan2(y - sy, x - sx)
    for s in (-0.5, 0.5):
        d.line([(x, y), (x - 70 * math.cos(a + s), y - 70 * math.sin(a + s))], fill=RED, width=22)
    d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=RED)


def render(ep_dir: Path, episode: dict, man: dict, out: Path) -> Path:
    cfg = episode["thumbnail"]
    style = cfg["style"]
    used = {i["id"]: i for v in man["scenes"].values() for i in v if i.get("use")}
    hero = used[cfg["image"]]
    hook = cfg.get("hook") or episode["title"].split(":")[0]
    small = cfg.get("small_hook", cfg.get("small"))    # small_hook: label for new styles (small = classic subtitle)
    top = cfg.get("text") == "top"                  # keep faces / people at the bottom visible
    if style == "color" and cfg.get("text") == "left":        # portraits: photo on the right, text panel on the left
        ph = _grade(_load(ep_dir, hero, cfg.get("crop"), cfg.get("colorize", True)), True)
        pw = int(W * 0.62)
        ph = ImageOps.fit(ph, (pw, H), Image.LANCZOS, centering=tuple(cfg.get("center", (0.5, 0.35))))
        im = Image.new("RGB", (W, H), INK)
        im.paste(ph, (W - pw, 0))
        g = Image.new("L", (W, 1))
        for x in range(W):
            t = (x - (W - pw)) / (pw * 0.35)
            g.putpixel((x, 0), 0 if t <= 0 else min(255, int(255 * t)))
        im = Image.composite(im, Image.new("RGB", (W, H), INK), g.resize((W, H)))
        d = ImageDraw.Draw(im)
        lines = hook.upper().split("\n") if "\n" in hook else _two_lines(hook.upper())
        fb = _fit_text(d, max(lines, key=len), int(W * 0.40), 150)
        lh = int(fb.size * 1.02)
        y = (H - lh * len(lines) - (100 if small else 0)) // 2
        for ln in lines:
            d.text((54, y), ln, font=fb, fill=YELLOW, stroke_width=5, stroke_fill=INK)
            y += lh
        if small:
            fs = font("Oswald.ttf", 54, 600)
            tw = d.textlength(small.upper(), font=fs)
            d.rectangle([48, y + 30, 48 + tw + 24, y + 94], fill=RED)
            d.text((60, y + 28), small.upper(), font=fs, fill=WHITE)
    elif style == "color":
        im = _grade(_load(ep_dir, hero, cfg.get("crop"), cfg.get("colorize", True)), True)
        im = ImageOps.fit(im, (W, H), Image.LANCZOS, centering=tuple(cfg.get("center", (0.5, 0.4))))
        im = _bottom_shade(_vignette(im, 0.45), 0.42, top)
        _hook_block(im, hook, small, top=top)
    elif style == "hook":
        col = cfg.get("colorize", False)
        im = _grade(_load(ep_dir, hero, cfg.get("crop"), col), col)
        im = ImageOps.fit(im, (W, H), Image.LANCZOS, centering=tuple(cfg.get("center", (0.5, 0.45))))
        im = _bottom_shade(_vignette(im, 0.5), 0.40, top)
        if cfg.get("arrow"):
            _arrow(im, cfg["arrow"])
        _hook_block(im, hook, small, color=WHITE if col else YELLOW, top=top)
    elif style == "split":
        b = used[cfg["image2"]]
        col = cfg.get("colorize", False)
        hw = int(W * 0.56)                       # each photo fills its own half, faces stay whole
        a_im = Image.new("RGB", (W, H), INK)
        a_im.paste(ImageOps.fit(_grade(_load(ep_dir, hero, cfg.get("crop"), col), col), (hw, H), Image.LANCZOS,
                                centering=tuple(cfg.get("center", (0.5, 0.3)))), (0, 0))
        b_im = Image.new("RGB", (W, H), INK)
        b_im.paste(ImageOps.fit(_grade(_load(ep_dir, b, cfg.get("crop2"), col), col), (hw, H), Image.LANCZOS,
                                centering=tuple(cfg.get("center2", (0.5, 0.3)))), (W - hw, 0))
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(W * 0.56, 0), (W, 0), (W, H), (W * 0.44, H)], fill=255)
        im = Image.composite(b_im, a_im, m)
        ImageDraw.Draw(im).line([(W * 0.56, 0), (W * 0.44, H)], fill=YELLOW, width=12)
        im = _bottom_shade(im, 0.5, top)
        _hook_block(im, hook, small, top=top)
    else:
        raise ValueError(f"unknown thumbnail style {style}")
    im.save(out, "JPEG", quality=92)
    print(f"thumbnail ({style}): {out}")
    return out
