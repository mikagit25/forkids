#!/usr/bin/env python3
"""Close see-through holes inside 3D sprites (background removal ate dark/white parts: penguin belly, unicorn body,
rabbit/koala patches — owner 31.12.2026 saw the night sky through the penguin). Keeps <name>_orig.png once.

Interior = silhouette (closed + filled) eroded by a margin; interior pixels with alpha < 230 get the colour of the
nearest solid pixel (smoothed), or shaded white for white animals (--white), and become opaque.
    python3 scripts/fix_sprite_holes.py assets/sprites_new/animals/rabbit_3d.png [--white] [--close 25] [--margin 10]
"""
import argparse
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd


def fix(path: Path, white=False, close=25, margin=10, pure=False):
    orig = path.with_name(path.stem + "_orig.png")
    if not orig.exists():
        shutil.copy(path, orig)
    a = np.array(Image.open(orig).convert("RGBA")).astype(np.float32)
    al = a[..., 3]
    sil = nd.binary_fill_holes(nd.binary_closing(al > 20, iterations=close))
    inner = nd.binary_erosion(sil, iterations=margin)
    hole = inner & (al < 230)
    valid = al >= 230
    idx = nd.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    near = a[..., :3][idx[0], idx[1]]
    if white:
        d = nd.distance_transform_edt(hole)
        k = np.clip(d / 40, 0, 1)[..., None] ** 0.7
        shade = np.array([0.80, 0.82, 0.88]) * 255 + (np.array([0.99, 0.99, 1.0]) * 255 - np.array([0.80, 0.82, 0.88]) * 255) * k
        lum = near.mean(axis=2, keepdims=True)
        sat = near.max(axis=2, keepdims=True) - near.min(axis=2, keepdims=True)
        near = shade if pure else np.where((sat > 60) & (lum > 60), near, shade)   # keep colourful neighbours, else white
    sm = np.stack([nd.gaussian_filter(near[..., c], 3) for c in range(3)], axis=2)
    f = al[..., None] / 255
    out = a.copy()
    m = hole[..., None]
    out[..., :3] = np.where(m, a[..., :3] * f + sm * (1 - f), a[..., :3])
    out[..., 3] = np.where(hole, 255, al)
    Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(path)
    return int(hole.sum())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--white", action="store_true")
    ap.add_argument("--close", type=int, default=25)
    ap.add_argument("--margin", type=int, default=10)
    ap.add_argument("--pure-white", action="store_true", help="with --white: every hole pixel shaded white")
    a = ap.parse_args()
    for f in a.files:
        print(f, fix(Path(f), a.white, a.close, a.margin, a.pure_white), "px fixed")
