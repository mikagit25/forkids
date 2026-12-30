"""PngCharacter — renders an existing 3D PNG sprite as a sensory character.

The sprite already has a drawn face, so the animated face overlay is skipped.
Motion (bounce, tilt, squash) still works through the base draw() transform stack.
"""
from __future__ import annotations

import math
from pathlib import Path

import cairo
import numpy as np
from PIL import Image

from .base import Character
from ..style import hex2rgb


def _rim_if_dark(arr: np.ndarray) -> np.ndarray:
    """Dark sprites (penguin, crow…) vanish on the black/starry backgrounds (owner 30.12.2026):
    bake a soft pale-moonlight outline around them. Bright sprites are returned unchanged."""
    from scipy.ndimage import binary_dilation, binary_erosion, gaussian_filter
    a = arr[..., 3] > 127
    if not a.any():
        return arr
    rgb = arr[..., :3].astype(np.float32) / 255
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    edge = a & ~binary_erosion(a, iterations=max(3, arr.shape[0] // 60))
    if (lum[a] < 0.35).mean() < 0.28:              # measured: penguin 0.30, panda 0.53, crow 0.74; monkey 0.25, fox 0.23
        return arr
    w = max(4, arr.shape[0] // 80)
    ring = binary_dilation(a, iterations=w) & ~a
    soft = gaussian_filter(ring.astype(np.float32), w * 0.35)
    soft = np.clip(soft * 1.6, 0, 1) * (~a)
    out = arr.astype(np.float32)
    rim = np.array([200, 222, 255], np.float32)     # pale moonlight blue
    al = out[..., 3:4] / 255
    ra = soft[..., None] * 0.9
    new_a = al + ra * (1 - al)
    out[..., :3] = np.where(new_a > 0, (out[..., :3] * al + rim * ra * (1 - al)) / np.maximum(new_a, 1e-6), 0)
    out[..., 3:4] = new_a * 255
    # light inner edge so the dark body itself reads (thin, inside the outline)
    inner = edge & (lum < 0.35)
    k = gaussian_filter(inner.astype(np.float32), 1.5)[..., None] * 0.45
    out[..., :3] = out[..., :3] * (1 - k) + rim * k
    return np.clip(out, 0, 255).astype(np.uint8)


class PngCharacter(Character):
    """Base for characters drawn from a pre-made PNG sprite."""
    png_path: str = ""
    color = hex2rgb("#ffffff")
    glow_color = hex2rgb("#ffffff")

    def __init__(self, seed: int = 1):
        super().__init__(seed)
        self._surface: cairo.ImageSurface | None = None

    def _load(self):
        if self._surface is not None:
            return
        img = Image.open(self.png_path).convert("RGBA")
        arr = _rim_if_dark(np.array(img, dtype=np.uint8))
        # Cairo ARGB32 (little-endian: B G R A in memory)
        argb = np.empty_like(arr)
        a = arr[:, :, 3].astype(np.float32) / 255.0
        argb[:, :, 0] = (arr[:, :, 2] * a).astype(np.uint8)   # B premult
        argb[:, :, 1] = (arr[:, :, 1] * a).astype(np.uint8)   # G premult
        argb[:, :, 2] = (arr[:, :, 0] * a).astype(np.uint8)   # R premult
        argb[:, :, 3] = arr[:, :, 3]                           # A
        h, w = arr.shape[:2]
        buf = bytearray(argb.tobytes())
        self._surface = cairo.ImageSurface.create_for_data(
            buf, cairo.FORMAT_ARGB32, w, h, w * 4
        )
        self._surf_w = w
        self._surf_h = h

    def body(self, ctx: cairo.Context, r: float):
        self._load()
        if self._surface is None:
            return
        iw, ih = self._surf_w, self._surf_h
        scale = 2 * r / max(iw, ih)
        ctx.save()
        ctx.translate(-iw * scale / 2, -ih * scale / 2 - r * 0.5)
        ctx.scale(scale, scale)
        ctx.set_source_surface(self._surface, 0, 0)
        ctx.paint()
        ctx.restore()

    def face_pos(self, r):
        # Push face far off-screen — PNG sprites have their own drawn face
        return 0.0, -r * 999, 0.0

    def draw(self, ctx, cx, cy, r, t=0.0, sx=1.0, sy=1.0, tilt=0.0, look=(0.0, 0.0),
             smile=1.0, happy=False, sleepy=False):
        """Override: skip face overlay entirely for PNG sprites."""
        ctx.save()
        ctx.translate(cx, cy + r)
        ctx.rotate(math.radians(tilt))
        ctx.scale(sx, sy)
        ctx.translate(0, -r)
        self.body(ctx, r)
        self.decorate(ctx, r)
        ctx.restore()


# ---------------------------------------------------------------------------
# Animal characters — one class per sprite
# ---------------------------------------------------------------------------

_SPRITES = Path(__file__).resolve().parents[3] / "assets" / "sprites_new" / "animals"


def _make(name: str, color: str, glow: str):
    return type(name.capitalize(), (PngCharacter,), {
        "png_path": str(_SPRITES / f"{name}_3d.png"),
        "color":      hex2rgb(color),
        "glow_color": hex2rgb(glow),
    })


Bear      = _make("bear",       "#8B5E3C", "#D4956A")
Cat       = _make("cat",        "#F4A460", "#FFD580")
Dog       = _make("dog",        "#C8A87A", "#EDD9A3")
Elephant  = _make("elephant",   "#9E9EA0", "#C8C8D0")
Fox       = _make("fox",        "#D2691E", "#FF8C42")
Frog      = _make("frog",       "#4CAF50", "#8BC34A")
Koala     = _make("koala",      "#9E9690", "#C8C0BC")
Lion      = _make("lion",       "#DAA520", "#FFD700")
Monkey    = _make("monkey",     "#8B4513", "#CD853F")
Owl       = _make("owl",        "#8B7355", "#D2B48C")
Panda     = _make("panda",      "#E8E8E8", "#FFFFFF")
Penguin   = _make("penguin",    "#2C3E50", "#A9CCE3")     # brighter halo: dark body on dark backgrounds
Rabbit    = _make("rabbit",     "#F5F5F5", "#FFDEE9")
Tiger     = _make("tiger",      "#FF8C00", "#FFB347")

# Ocean characters (from objects/ sprites)
_OBJ = Path(__file__).resolve().parents[3] / "assets" / "sprites_new" / "objects"


def _make_obj(name: str, file: str, color: str, glow: str):
    return type(name, (PngCharacter,), {
        "png_path": str(_OBJ / file),
        "color":      hex2rgb(color),
        "glow_color": hex2rgb(glow),
    })


Octopus  = _make_obj("Octopus",  "octopus_3d.png",    "#9B59B6", "#D7BDE2")
Butterfly = _make_obj("Butterfly", "butterfly_3d.png", "#3498DB", "#AED6F1")
BlueWhale = _make("blue_whale", "#1A5276", "#2E86C1")  # from animals/
