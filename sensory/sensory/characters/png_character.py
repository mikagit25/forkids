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


# Eye boxes on the 1024 px sprites (cx, cy, w, h as fractions) for blinking — auto-detected dark pupils,
# bear/fox/panda marked by hand (31.12.2026). Lid colour is sampled from the fur just around each eye.
EYES = {
    "bear": [[0.32, 0.383, 0.035, 0.045], [0.458, 0.388, 0.05, 0.055]],
    "cat": [[0.336, 0.397, 0.146, 0.142], [0.635, 0.397, 0.146, 0.143]],
    "dog": [[0.389, 0.45, 0.056, 0.064], [0.557, 0.42, 0.068, 0.077]],
    "elephant": [[0.462, 0.416, 0.062, 0.058], [0.632, 0.4, 0.035, 0.043]],
    "fox": [[0.60, 0.42, 0.07, 0.09], [0.76, 0.41, 0.045, 0.08]],
    "frog": [[0.363, 0.215, 0.098, 0.091], [0.637, 0.23, 0.099, 0.092]],
    "koala": [[0.417, 0.387, 0.054, 0.061], [0.612, 0.367, 0.054, 0.062]],
    "lion": [[0.403, 0.398, 0.088, 0.076], [0.608, 0.413, 0.083, 0.072]],
    "monkey": [[0.38, 0.41, 0.086, 0.095], [0.598, 0.392, 0.101, 0.098]],
    "owl": [[0.37, 0.339, 0.101, 0.121], [0.595, 0.324, 0.154, 0.151]],
    "panda": [[0.368, 0.286, 0.08, 0.085], [0.596, 0.256, 0.075, 0.085]],
    "penguin": [[0.426, 0.287, 0.041, 0.046], [0.559, 0.291, 0.045, 0.052]],
    "rabbit": [[0.334, 0.451, 0.076, 0.08], [0.559, 0.445, 0.096, 0.082]],
    "tiger": [[0.377, 0.391, 0.113, 0.115], [0.641, 0.411, 0.113, 0.115]],
}
LID_COLOR = {"panda": (0.13, 0.13, 0.15), "owl": (0.95, 0.60, 0.32), "tiger": (0.93, 0.58, 0.24)}   # where the fur ring is two-coloured


class PngCharacter(Character):
    """Base for characters drawn from a pre-made PNG sprite."""
    png_path: str = ""
    color = hex2rgb("#ffffff")
    glow_color = hex2rgb("#ffffff")

    def __init__(self, seed: int = 1):
        super().__init__(seed)
        self._surface: cairo.ImageSurface | None = None
        self.blink = 0.0                       # 0 = open … 1 = closed (set per frame by the scene)
        self._lids = []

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
        key = Path(self.png_path).stem.replace("_3d", "")
        for cx, cy, ew, eh in EYES.get(key, []):
            ex, ey, rx, ry = cx * w, cy * h, ew * w * 0.62, eh * h * 0.62
            yy, xx = np.mgrid[0:h, 0:w]
            d = ((xx - ex) / rx) ** 2 + ((yy - ey) / ry) ** 2
            ring = (d > 1.6) & (d < 3.2) & (yy < ey) & (arr[:, :, 3] > 200)
            col = np.median(arr[ring][:, :3], axis=0) / 255 if ring.any() else np.array([0.5, 0.4, 0.3])
            self._lids.append((ex, ey, rx, ry, LID_COLOR.get(key, tuple(col))))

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
        if self.blink > 0.02:
            for ex, ey, rx, ry, col in self._lids:
                ctx.save()
                ctx.translate(ex, ey); ctx.scale(rx, ry)
                ctx.arc(0, 0, 1.0, 0, 2 * math.pi); ctx.restore()
                ctx.save(); ctx.clip()
                mid = ey + 0.15 * ry                          # lids meet a little below the centre
                up = ey - ry * 1.1 + (mid - (ey - ry * 1.1)) * self.blink
                lo = ey + ry * 1.1 - (ey + ry * 1.1 - mid) * self.blink
                g = cairo.LinearGradient(0, ey - ry, 0, up + 1)
                g.add_color_stop_rgb(0, *col)
                g.add_color_stop_rgb(1, *[c * 0.8 for c in col])  # soft shade at the lid edge
                ctx.set_source(g)
                ctx.rectangle(ex - rx * 1.1, ey - ry * 1.1, rx * 2.2, up - (ey - ry * 1.1)); ctx.fill()
                ctx.set_source_rgb(*col)
                ctx.rectangle(ex - rx * 1.1, lo, rx * 2.2, ey + ry * 1.1 - lo); ctx.fill()
                ctx.restore()
                if self.blink > 0.55:                          # closed: a gentle lash curve
                    ctx.save()
                    ctx.set_source_rgba(0.14, 0.09, 0.07, min(1.0, (self.blink - 0.55) * 3))
                    ctx.set_line_width(max(2.0, ry * 0.14))
                    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                    ctx.move_to(ex - rx * 0.92, mid - ry * 0.05)
                    ctx.curve_to(ex - rx * 0.45, mid + ry * 0.32, ex + rx * 0.45, mid + ry * 0.32, ex + rx * 0.92, mid - ry * 0.05)
                    ctx.stroke()
                    ctx.restore()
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
