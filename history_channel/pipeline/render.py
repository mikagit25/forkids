"""Step 3: assemble the video.

- Archive photos move with 2.5D parallax: a depth map (Depth Anything V2 Small) shifts near and far
  parts of the *same* pixels at different speeds. Nothing is painted in. Falls back to Ken Burns if
  the depth model is not installed.
- Shots marked `colorize` show the authentic black-and-white photo first, then dissolve to a
  colorized version; the on-screen credit then says "Digitally colorized".
- Quote cards show a primary-source quote while the narrator reads it.
- Chapter cards, title card, end card, on-screen source credit for every photo.
- Subtitles (SRT), YouTube chapters and a timeline of which photo appears when (for the description).
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import zlib
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from . import vision
from .tts import SR

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
GOLD = (201, 164, 92)
XF = 0.8          # cross-dissolve seconds
CARD = 3.2        # chapter card seconds
TITLE = 4.5       # title card seconds (after the cold open)
WARN = 4.0        # viewer-discretion card before the cold open (episode.yaml `content_warning: true`)
ENDCARD = 12.0    # end screen seconds (YouTube end-screen elements need 5-20s)
MAX_SHOT = 13.0   # longest time one photo stays on screen


# ------------------------------------------------------------------ text helpers
def font(name, size, weight=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if weight:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def draw_tracked(d: ImageDraw.ImageDraw, xy, text, f, fill, tracking=0, anchor_center=True):
    """Letter-spaced text (PIL has no tracking)."""
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor_center:
        x -= total / 2
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=f, fill=fill)
        x += w + tracking
    return total


def wrap(d, text, f, max_w):
    """Greedy wrap to find the line count, then rebalance two-line titles (no orphans)."""
    words, lines, cur = str(text).split(), [], ""   # a bare year (date: 1900) arrives as int
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) == 2:
        best = min(range(1, len(words)), key=lambda k: max(d.textlength(" ".join(words[:k]), font=f),
                                                             d.textlength(" ".join(words[k:]), font=f)))
        lines = [" ".join(words[:best]), " ".join(words[best:])]
    return lines


# ------------------------------------------------------------------ photo canvases (4K, so motion stays sharp at 1080p)
def load_rgb(path: Path, autocontrast=True) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    if autocontrast:
        im = ImageOps.autocontrast(im, cutoff=0.4)   # old scans are often washed out
    return np.array(im)


def layout(w, h, CW, CH):
    a = w / h
    if 1.42 <= a <= 2.3:                              # wide: fill the frame
        s = max(CW / w, CH / h)
        nw, nh = round(w * s), round(h * s)
        return {"fill": True, "nw": nw, "nh": nh, "ox": int((nw - CW) * 0.5), "oy": int((nh - CH) * 0.42)}
    s = min(CW * 0.92 / w, CH * 0.90 / h)             # otherwise: framed print on a blurred copy
    nw, nh = round(w * s), round(h * s)
    return {"fill": False, "nw": nw, "nh": nh, "x": (CW - nw) // 2, "y": (CH - nh) // 2}


def highlighted(rgb: np.ndarray, box) -> np.ndarray:
    """The page with the quoted passage marked: everything else dimmed, the lines tinted warm and outlined.
    box = [x0, y0, x1, y1] as fractions of the image (same convention as crop)."""
    h, w = rgb.shape[:2]
    x0, y0, x1, y1 = (int(round(v * s)) for v, s in zip(box, (w, h, w, h)))
    pad = max(2, int(0.006 * max(w, h)))
    x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad)
    out = (rgb.astype(np.float32) * 0.42)
    reg = rgb[y0:y1, x0:x1].astype(np.float32)
    tint = np.array([255, 236, 170], np.float32) / 255.0      # warm marker over paper; ink stays dark
    out[y0:y1, x0:x1] = np.clip(reg * (0.55 + 0.45 * tint) + 22 * tint, 0, 255)
    t = max(2, int(0.0025 * max(w, h)))
    out = out.astype(np.uint8)
    cv2.rectangle(out, (x0, y0), (x1 - 1, y1 - 1), (232, 178, 60), t)
    return out


def photo_canvas(rgb: np.ndarray, L, CW, CH) -> np.ndarray:
    if L["fill"]:
        r = cv2.resize(rgb, (L["nw"], L["nh"]), interpolation=cv2.INTER_CUBIC)
        return np.ascontiguousarray(r[L["oy"]:L["oy"] + CH, L["ox"]:L["ox"] + CW])
    bg = cv2.resize(rgb, (CW // 8, CH // 8), interpolation=cv2.INTER_AREA)
    bg = cv2.GaussianBlur(bg, (0, 0), 6)
    bg = (cv2.resize(bg, (CW, CH), interpolation=cv2.INTER_LINEAR) * 0.38).astype(np.float32)
    x, y, nw, nh = L["x"], L["y"], L["nw"], L["nh"]
    pad = max(6, nw // 160)
    # soft shadow
    sh = np.zeros((CH, CW), np.float32)
    sh[y - pad + 40:y + nh + pad + 40, x - pad + 20:x + nw + pad + 20] = 0.65
    sh = cv2.GaussianBlur(sh, (0, 0), 28)
    bg *= (1 - sh)[..., None]
    bg[y - pad:y + nh + pad, x - pad:x + nw + pad] = (232, 226, 212)   # paper-like border
    bg[y:y + nh, x:x + nw] = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA if nw < rgb.shape[1] else cv2.INTER_CUBIC)
    return bg.clip(0, 255).astype(np.uint8)


TEXT_SOURCES = ("newspaper", "texashistory", "paperspast", "chronam")


def reading(it: dict | None, w: int, h: int) -> str:
    """Newspaper clippings are 'read' (owner 13.12): tall columns scroll top -> bottom, larger than a photo;
    wide banners get a closer look that drifts left -> right. `read: false` in episode.yaml turns it off,
    `read: true` turns it on for any scan (e.g. a magazine page)."""
    if not it or it.get("read") is False or not (it.get("read") or it.get("source") in TEXT_SOURCES):
        return ""
    return "scroll" if h / w >= 0.7 else "sweep"


def scroll_canvas(rgb: np.ndarray, CW, CH) -> np.ndarray:
    """The clipping at ~84% of the frame width on a tall blurred backdrop; the camera slides down it."""
    h, w = rgb.shape[:2]
    tw = min(CW * 0.84, max(CW * 0.55, w * 5 * CW / 3840))   # small scans: not wider than ~5x their pixels
    if h * tw / w > 3.2 * CH:
        tw = 3.2 * CH * w / h
    nw, nh = int(tw), int(h * tw / w)
    m = int(CH * 0.07)
    TH = max(CH, nh + 2 * m)
    bg = cv2.resize(rgb, (CW // 8, max(1, TH // 8)), interpolation=cv2.INTER_AREA)
    bg = (cv2.resize(cv2.GaussianBlur(bg, (0, 0), 6), (CW, TH), interpolation=cv2.INTER_LINEAR) * 0.38).astype(np.float32)
    x, y = (CW - nw) // 2, (TH - nh) // 2
    pad = max(6, nw // 160)
    sh = np.zeros((TH, CW), np.float32)
    sh[y - pad + 40:y + nh + pad + 40, x - pad + 20:x + nw + pad + 20] = 0.65
    bg *= (1 - cv2.GaussianBlur(sh, (0, 0), 28))[..., None]
    bg[y - pad:y + nh + pad, x - pad:x + nw + pad] = (232, 226, 212)
    bg[y:y + nh, x:x + nw] = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA if nw < w else cv2.INTER_CUBIC)
    return bg.clip(0, 255).astype(np.uint8)


def depth_canvas(d: np.ndarray, L, CW, CH) -> np.ndarray:
    if L["fill"]:
        r = cv2.resize(d, (L["nw"], L["nh"]), interpolation=cv2.INTER_LINEAR)
        return np.ascontiguousarray(r[L["oy"]:L["oy"] + CH, L["ox"]:L["ox"] + CW])
    x, y, nw, nh = L["x"], L["y"], L["nw"], L["nh"]
    inner = 0.25 + 0.75 * cv2.resize(d, (nw, nh), interpolation=cv2.INTER_LINEAR)
    c = np.full((CH, CW), 0.15, np.float32)
    c[y:y + nh, x:x + nw] = float(np.median(inner))   # the print moves as one flat plane...
    c = cv2.GaussianBlur(c, (0, 0), 20)
    m = np.zeros((CH, CW), np.float32)
    m[y + 60:y + nh - 60, x + 60:x + nw - 60] = 1
    m = cv2.GaussianBlur(m, (0, 0), 30)                # ...with depth inside, feathered to its edges
    full = c.copy()
    full[y:y + nh, x:x + nw] = inner
    return (m * full + (1 - m) * c).astype(np.float32)


def quote_canvas(W, H, text, source):
    """Aged-paper card with the quote, for primary-source citations."""
    rng = np.random.default_rng(zlib.crc32(text.encode()))
    paper = np.empty((H, W, 3), np.float32)
    paper[:] = (226, 214, 188)
    n = cv2.resize(rng.normal(0, 1, (H // 16, W // 16)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    n2 = rng.normal(0, 1, (H, W)).astype(np.float32)
    paper += (n * 9 + n2 * 4)[..., None]
    y, x = np.ogrid[-1:1:H * 1j, -1:1:W * 1j]
    paper *= (1 - 0.35 * np.clip(np.sqrt(x * x * 0.8 + y * y) - 0.45, 0, 1))[..., None]
    im = Image.fromarray(paper.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    s = W / 3840
    ink = (43, 33, 24)
    qf = font("EBGaramond-Italic.ttf", int(150 * s), 500)
    lines = []
    for para in text.split("\n"):
        lines += wrap(d, para, qf, W * 0.66) if len(para) > 30 else [para]
    lh = qf.size * 1.28
    y0 = H / 2 - lh * len(lines) / 2 - 60 * s
    mf = font("PlayfairDisplay.ttf", int(420 * s), 700)
    d.text((W * 0.13, y0 - 330 * s), "“", font=mf, fill=(176, 138, 70))
    for i, ln in enumerate(lines):
        w = d.textlength(ln, font=qf)
        d.text(((W - w) / 2, y0 + i * lh), ln, font=qf, fill=ink)
    sf_ = font("Oswald.ttf", int(64 * s), 500)
    yy = y0 + lh * len(lines) + 90 * s
    d.line([(W / 2 - 90 * s, yy - 30 * s), (W / 2 + 90 * s, yy - 30 * s)], fill=(140, 110, 60), width=max(2, int(4 * s)))
    draw_tracked(d, (W / 2, yy), source.upper(), sf_, (95, 72, 45), tracking=int(9 * s))
    return np.array(im)


def card_canvas(bg_rgb: np.ndarray | None, W, H, kicker, title, sub=None, big=False):
    if bg_rgb is not None:
        g = cv2.cvtColor(bg_rgb, cv2.COLOR_RGB2GRAY)
        g = cv2.resize(g, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
        g = cv2.resize(cv2.GaussianBlur(g, (0, 0), 5), (W, H))
        bg = Image.fromarray((np.stack([g] * 3, -1) * 0.26).astype(np.uint8))
    else:
        bg = Image.new("RGB", (W, H), (14, 13, 12))
    d = ImageDraw.Draw(bg)
    s = W / 3840
    tf = font("PlayfairDisplay.ttf", int((190 if big else 170) * s), 600)
    lines = wrap(d, title, tf, W * 0.78)
    lh = tf.size * 1.12
    y = H * 0.5 - lh * len(lines) / 2
    if kicker:
        kf = font("Oswald.ttf", int(62 * s), 500)
        draw_tracked(d, (W / 2, y - 150 * s), kicker.upper(), kf, GOLD, tracking=int(14 * s))
    for ln in lines:
        w = d.textlength(ln, font=tf)
        d.text(((W - w) / 2, y), ln, font=tf, fill=(244, 240, 230))
        y += lh
    d.line([(W / 2 - 110 * s, y + 75 * s), (W / 2 + 110 * s, y + 75 * s)], fill=GOLD, width=max(2, int(5 * s)))
    if sub:
        sf_ = font("EBGaramond-Italic.ttf", int(84 * s), 400)
        for i, ln in enumerate(wrap(d, sub, sf_, W * 0.7)):
            w = d.textlength(ln, font=sf_)
            d.text(((W - w) / 2, y + 125 * s + i * sf_.size * 1.2), ln, font=sf_, fill=(205, 198, 184))
    return np.array(bg)


def credit_overlay(text: str, w: int, h: int) -> np.ndarray:
    """Small fixed caption, bottom-left. Returns BGRA uint8 strip."""
    s = h / 1080
    f = font("SourceSans3.ttf", int(28 * s), 500)
    im = Image.new("RGBA", (w, int(70 * s)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    text = text if len(text) <= 110 else text[:107] + "…"
    for dx, dy in ((2, 2), (1, 1)):
        d.text((int(44 * s) + dx, int(24 * s) + dy), text, font=f, fill=(0, 0, 0, 170))
    d.text((int(44 * s), int(24 * s)), text, font=f, fill=(236, 232, 222, 215))
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA)


SOURCE_NAMES = {"commons": "Wikimedia Commons", "loc": "Library of Congress", "wellcome": "Wellcome Collection",
                "met": "The Metropolitan Museum of Art", "aic": "Art Institute of Chicago", "cleveland": "Cleveland Museum of Art",
                "smithsonian": "Smithsonian", "europeana": "Europeana"}


def credit_line(it: dict) -> str:
    if it["source"] in ("loc", "europeana", "smithsonian"):
        return it["credit"] + (" · " + it["license"] if it["source"] != "loc" else "")
    if it["source"] == "newspaper":
        return it["credit"]
    if it["source"] in ("met", "aic", "cleveland"):
        return f"{SOURCE_NAMES[it['source']]} · Open Access (CC0)"
    lic = re.sub(r"\s+", " ", it.get("license", "")).strip()
    if it["source"] == "commons":
        who = it.get("credit", "")
        who = "" if (not who or "unknown" in who.lower() or len(who) > 50) else who + " · "
        return f"{who}Wikimedia Commons · {lic}"
    return f"{SOURCE_NAMES.get(it['source'], it['source'])} · {lic}"


# ------------------------------------------------------------------ timeline
@dataclass
class Shot:
    start: float
    end: float
    kind: str                 # photo | card | quote | stat
    item: dict | None = None  # manifest entry for photos
    card: dict | None = None
    quote: dict | None = None
    colorize: bool = False
    detail: bool = False      # second look at a photo: tight crop on its most detailed region
    seed: int = 0
    credit: str = ""
    focus: tuple | None = None
    canvas: np.ndarray | None = field(default=None, repr=False)
    color: np.ndarray | None = field(default=None, repr=False)
    depth: np.ndarray | None = field(default=None, repr=False)
    full_bleed: bool = True
    read: str = ""            # "scroll" | "sweep" for newspaper clippings (see reading())
    hl: tuple | None = None   # highlight: [x0, y0, x1, y1] of the image - those lines light up like a marker


def _seed(s: str) -> int:
    return zlib.crc32(s.encode()) & 0xffff


SHOT_TARGET = 6.5   # seconds per photo in normal scenes
SHOT_MIN = 4.0
SHOT_MAX = 10.0
MONTAGE_SHOT = 2.6  # cold-open montage cut length


def _photo_shots(t0, t1, state, n):
    """Fill [t0, t1] with the scene's photos, each shown ONCE, in script order.

    No automatic close-ups and no repeats (user review 16.11: auto "most detailed region" crops showed
    rafters, a headless king, a side table). A close-up exists only if episode.yaml asks for it with
    `detail: [x, y, zoom]`; it is queued right after its wide shot as its own entry.
    `n` comes from _allocate (photos spread over the gaps between cards/maps by their length).
    """
    dur = t1 - t0
    if dur <= 0.05 or n <= 0:
        return []
    out = []
    for k in range(n):
        if state["queue"]:
            it, det = state["queue"].pop(0)
        else:   # nothing left at all: keep the last picture (flagged above, render will stop)
            it, det = state["last_item"]
        a, b = t0 + k * dur / n, t0 + (k + 1) * dur / n
        hl = it.get("highlight") if (det is not None or not it.get("detail")) else None
        out.append(Shot(a, b, "photo", item=it, colorize=bool(it.get("colorize")) and det is None and not hl,
                        detail=det is not None, focus=tuple(det) if det else None, hl=tuple(hl) if hl else None,
                        credit=credit_line(it), seed=(_seed(it["id"]) + (7 if det else 0)) & 0xffff))
        state["last_item"] = (it, det)
    return out


def _allocate(gaps, avail, target, lo, hi):
    """How many photos go into each gap. Wants ~dur/target each; with fewer photos than wanted they are
    spread by gap length (largest remainder). Returns (counts, shortfall) - shortfall > 0 means some
    photo would stay longer than `hi` seconds."""
    want = [max(1, min(round(d / target), int(d // lo) or 1)) if d > 0.05 else 0 for d in gaps]
    if sum(want) <= avail:
        # every hand-picked photo should be seen: use the spare ones too, as long as no shot gets shorter than `lo`
        while sum(want) < avail:
            i = max(range(len(gaps)), key=lambda k: gaps[k] / (want[k] + 1) if gaps[k] > 0.05 else -1)
            if gaps[i] <= 0.05 or gaps[i] / (want[i] + 1) < lo:
                break
            want[i] += 1
        return want, 0
    tot = sum(d for d in gaps if d > 0.05) or 1
    raw = [avail * d / tot if d > 0.05 else 0 for d in gaps]
    cnt = [max(1, int(r)) if d > 0.05 else 0 for r, d in zip(raw, gaps)]
    for i in sorted(range(len(gaps)), key=lambda i: -(raw[i] - int(raw[i]))):
        if sum(cnt) >= avail:
            break
        if gaps[i] > 0.05:
            cnt[i] += 1
    need = sum(int(np.ceil(d / hi)) for d in gaps if d > 0.05)
    return cnt, max(0, need - avail)


def _framing(scene: dict) -> dict:
    """Hand-set framing from episode.yaml, keyed by image ref: frame / zoom / pan / detail."""
    out = {}
    for q in (scene.get("images") or []) or []:
        ref = q.get("file")
        if ref and any(k in q for k in ("frame", "zoom", "pan", "detail", "teaser", "read", "highlight")):
            out[ref] = {k: q[k] for k in ("frame", "zoom", "pan", "detail", "teaser", "read", "highlight") if k in q}
    return out


def _attach_framing(it: dict, framing: dict) -> dict:
    """Manifest ids look like commons:N while the script says curid:N -> match by ref, then by number."""
    for ref, fr in framing.items():
        if ref in (it.get("ref"), it.get("query")) or ref.split(":")[-1] == str(it["id"]).split(":")[-1]:
            return {**it, **fr}
    return it


def _queue(items):
    """Wide shot of every photo, plus its explicit close-up(s) right after it."""
    q = []
    for it in items:
        q.append((it, None))
        dets = it.get("detail")
        if dets:
            dets = [dets] if isinstance(dets[0], (int, float)) else dets
            for d in dets:
                q.append((it, (float(d[0]), float(d[1]), float(d[2]) if len(d) > 2 else 1.8)))
    return q


def _overlay_intervals(scene, timings, dur, timed_photos=()):
    """Quote, stat and map cards (and photos with `match`) are timed to the sentence containing `match`."""
    items = [("photo", it) for it in timed_photos]
    if scene.get("quote"):
        items.append(("quote", scene["quote"]))
    for c in scene.get("cards", []) or []:
        items.append(("stat", c))
    for c in scene.get("maps", []) or []:
        items.append(("map", c))
    out = []
    sents = timings["sentences"]
    for kind, c in items:
        key = (c.get("match") or c.get("text", "")[:25]).lower()
        hit = next((i for i, s in enumerate(sents) if key in s["text"].lower()), None)
        if hit is None:
            print(f"   ! {kind} card in '{scene['id']}': no sentence contains '{key}', skipped")
            continue
        last = min(hit + int(c.get("sentences", 1)) - 1, len(sents) - 1)
        a, b = max(0.0, sents[hit]["start"] - 0.35), min(dur, sents[last]["end"] + 0.6)
        if kind == "stat":
            b = min(b, a + 6.0)
        if kind == "map":
            b = max(b, a + 7.0)       # a route needs time to draw and to be read
        if kind == "photo":
            b = min(max(b, a + 5.0), a + 9.0)
        out.append((a, b, kind, c))
    # quotes, stat cards and maps win over photos with `match` (a photo that loses goes back into the flow)
    kept = []
    for it in sorted(out, key=lambda x: (x[2] == "photo", x[0])):
        if all(it[1] <= o[0] or it[0] >= o[1] for o in kept):
            kept.append(it)
        elif it[2] != "photo":
            print(f"   ! {it[2]} card in '{scene['id']}' overlaps another card, skipped: {str(it[3].get('match'))[:40]}")
    out = sorted(kept, key=lambda x: x[0])
    merged = []
    for a, b, k, c in out:   # drop overlaps, snap tiny gaps to the card
        if merged and a < merged[-1][1]:
            continue
        if merged and a - merged[-1][1] < 2.0:
            a = merged[-1][1]
        merged.append([a, b, k, c])
    for m in merged:
        if m[0] < 2.5:
            m[0] = 0.0
        if dur - m[1] < 2.5:
            m[1] = dur
    return merged


def build_timeline(episode: dict, manifest: dict, timings: dict):
    shots, audio_marks, chapters = [], [], []
    shortfalls = build_timeline.shortfalls = []   # (scene, seconds, photos, photos wanted) -> render refuses
    t = 0.0
    used = {sc["id"]: [i for i in manifest["scenes"].get(sc["id"], []) if i["use"]] for sc in episode["scenes"]}
    if episode.get("content_warning"):     # owner 5.12.2026: archive truth incl. images of death -> warn first
        shots.append(Shot(0.0, WARN, "card", card={"bg": None, "kicker": "", "title": "Viewer discretion advised",
                                                   "sub": "This film contains historical images of death and injury."}))
        t = WARN
    for idx, scene in enumerate(episode["scenes"]):
        sid = scene["id"]
        imgs = used[sid]
        if not imgs:
            raise SystemExit(f"scene '{sid}' has no images selected in manifest.json")
        if scene.get("chapter"):
            m = re.match(r"^([IVXLC]+)\.\s*(.+)$", scene["chapter"])
            kicker, title = (f"Chapter {m.group(1)}", m.group(2)) if m else ("", scene["chapter"])
            if re.fullmatch(r"(?i)(chapter|part)\s*[0-9IVXLC]+\.?", title.strip()):   # owner 13.12: card = number + name
                raise SystemExit(f"scene '{sid}': chapter '{scene['chapter']}' has no name; use 'I. <Name>'")
            chapters.append((t, title))
            shots.append(Shot(t, t + CARD, "card", card={"bg": imgs[0]["file"], "kicker": kicker, "title": title,
                                                         "sub": scene.get("date")}, seed=_seed(sid)))
            t += CARD
        elif idx == 0:
            chapters.append((0.0, episode.get("intro_chapter", "Intro")))   # RULES.md: chapters named by content
        dur = timings[sid]["duration"]
        audio_marks.append((t, sid))

        montage = bool(scene.get("montage"))
        framing = _framing(scene)
        pool = [_attach_framing(i, framing) for i in imgs]
        if montage:   # cold open: this scene's photos plus the strongest photo of every later chapter
            for later in episode["scenes"][idx + 1:]:
                lu = [_attach_framing(i, _framing(later)) for i in used[later["id"]]]   # `teaser: true` picks it
                lu = [i for i in lu if i.get("teaser")][:1] or lu[:1]
                for it in (lu if (later.get("chapter") or later.get("title")) else []):   # old episodes use `title`
                    if it["id"] not in {x["id"] for x in pool}:
                        pool.append({**it, "match": None})   # a teaser is not tied to a sentence of the cold open
        timed = [it for it in pool if it.get("match")]
        overlays = _overlay_intervals(scene, timings[sid], dur, timed)
        # a matched photo whose sentence collides with another card/photo is not lost: it goes back into the
        # regular flow, in its script order
        shown = {id(c) for _, _, k, c in overlays if k == "photo"}
        pool = [it for it in pool if not it.get("match") or id(it) not in shown] or list(timed)
        state = {"queue": _queue(pool)}
        edges = [0.0] + [x for a, b, _, _ in overlays for x in (a, b)] + [dur]
        gaps = [max(0.0, edges[2 * i + 1] - edges[2 * i]) for i in range(len(overlays) + 1)]
        target, lo, hi = (MONTAGE_SHOT, 2.0, 4.0) if montage else (SHOT_TARGET, SHOT_MIN, SHOT_MAX)
        counts, short = _allocate(gaps, len(state["queue"]), target, lo, hi)
        if short:
            shortfalls.append((sid, round(sum(gaps), 1), len(state["queue"]),
                               sum(max(1, round(g / target)) for g in gaps if g > 0.05)))
        for i in range(len(overlays) + 1):
            shots += _photo_shots(t + edges[2 * i], t + edges[2 * i + 1], state, counts[i])
            if i == len(overlays):
                break
            a, b, kind, c = overlays[i]
            if kind == "photo":
                shots.append(Shot(t + a, t + b, "photo", item=c, colorize=bool(c.get("colorize")), credit=credit_line(c),
                                  seed=_seed(c["id"])))
            else:
                shots.append(Shot(t + a, t + b, kind, quote={**c, "bg": imgs[0]["file"]}, seed=_seed(c.get("text", "") + kind)))
        left = [it["ref"] for it, _ in state["queue"] if it.get("ref")]
        if left and not montage:
            print(f"   ! {sid}: {len(left)} photo(s) do not fit (shots would be < {lo}s): {', '.join(left)}")
        t += dur
        if idx == 0:
            shots.append(Shot(t, t + TITLE, "card", card={"bg": imgs[0]["file"], "kicker": "", "title": episode["title"],
                                                          "sub": episode.get("subtitle"), "big": True}))
            t += TITLE
    last_imgs = used[episode["scenes"][-1]["id"]]
    shots.append(Shot(t, t + ENDCARD, "card", card={"bg": last_imgs[0]["file"], "kicker": episode.get("channel", ""),
                                                    "title": "Thanks for watching", "sub": "More stories from the archives"}))
    t += ENDCARD
    return shots, audio_marks, chapters, t


# ------------------------------------------------------------------ motion
def smooth(p):
    return p * p * (3 - 2 * p)


def motion(shot: Shot, p: float, CW, CH):
    rnd = random.Random(shot.seed)
    zin = True
    if shot.kind != "photo":
        z0, z1, (ax, ay), (bx, by) = 1.0, 1.035, (0.5, 0.5), (0.5, 0.5)
    elif shot.detail:
        # explicit close-up only: detail: [x, y, zoom] in episode.yaml (fractions of the frame)
        fx0, fy0, zbase = shot.focus
        z0, z1 = zbase, zbase * 1.07
        ax, ay, bx, by = fx0, fy0, fx0, fy0
    else:
        it = shot.item or {}
        if shot.read == "sweep" and not it.get("pan") and not it.get("zoom"):
            e = smooth(p) * 0.6 + p * 0.4                       # near-constant speed, like reading a line
            z = 1.24 + 0.04 * e
            hw, hh = CW / (2 * z), CH / (2 * z)
            fx, fy = 0.30 + 0.40 * e, 0.40 + 0.12 * e
            return z, float(np.clip(fx * CW, hw, CW - hw)), float(np.clip(fy * CH, hh, CH - hh)), True
        fx, fy = (it.get("frame") or (0.5, 0.5))[:2]          # point of interest (default: centre)
        zmax = 1.10 if shot.full_bleed else 1.05
        zoom = it.get("zoom")
        if isinstance(zoom, (list, tuple)):
            z0, z1 = float(zoom[0]), float(zoom[1])
        elif zoom == "out":
            z0, z1 = zmax, 1.0
        elif zoom == "none":
            z0, z1 = 1.02, 1.02
        elif zoom == "in":
            z0, z1 = 1.0, zmax
        else:
            z0, z1 = (1.0, zmax) if rnd.random() < 0.6 else (zmax, 1.0)
        zin = z1 >= z0
        if it.get("pan"):
            (ax, ay), (bx, by) = it["pan"]
        else:
            # whole photo stays in view: the camera only drifts a little toward the point of interest
            ax, ay = 0.5 + (fx - 0.5) * 0.3, 0.5 + (fy - 0.5) * 0.3
            bx, by = fx, fy
            if not zin:
                ax, ay, bx, by = bx, by, ax, ay
    e = smooth(p)
    z = z0 + (z1 - z0) * e
    fx, fy = ax + (bx - ax) * e, ay + (by - ay) * e
    hw, hh = CW / (2 * z), CH / (2 * z)
    return z, float(np.clip(fx * CW, hw, CW - hw)), float(np.clip(fy * CH, hh, CH - hh)), zin


def stat_canvas(bg_rgb, W, H, big, text):
    """Big number card, e.g. '675,000' / 'Americans died'."""
    if bg_rgb is not None:
        g = cv2.cvtColor(bg_rgb, cv2.COLOR_RGB2GRAY)
        g = cv2.resize(cv2.GaussianBlur(cv2.resize(g, (W // 6, H // 6)), (0, 0), 5), (W, H))
        im = Image.fromarray((np.stack([g] * 3, -1) * 0.22).astype(np.uint8))
    else:
        im = Image.new("RGB", (W, H), (14, 13, 12))
    d = ImageDraw.Draw(im)
    s = W / 3840
    bf = font("PlayfairDisplay.ttf", int(540 * s), 700)
    w = d.textlength(big, font=bf)
    while w > W * 0.85:
        bf = font("PlayfairDisplay.ttf", int(bf.size * 0.9), 700)
        w = d.textlength(big, font=bf)
    y = H * 0.30
    d.text(((W - w) / 2, y), big, font=bf, fill=GOLD)
    tf = font("EBGaramond-Italic.ttf", int(110 * s), 500)
    for i, ln in enumerate(wrap(d, text, tf, W * 0.7)):
        lw = d.textlength(ln, font=tf)
        d.text(((W - lw) / 2, y + bf.size * 1.25 + i * tf.size * 1.25), ln, font=tf, fill=(236, 230, 216))
    return np.array(im)


class Renderer:
    def __init__(self, ep_dir: Path, W, H, CW, CH, parallax: bool):
        self.ep_dir, self.W, self.H, self.CW, self.CH = ep_dir, W, H, CW, CH
        self.parallax = parallax
        self.X, self.Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
        self.Xc, self.Yc = self.X - W / 2, self.Y - H / 2
        self.cache = {}

    def prepare(self, sh: Shot):
        if sh.canvas is not None:
            return
        W, H, CW, CH = self.W, self.H, self.CW, self.CH
        if sh.kind == "photo":
            f = sh.item["file"]
            path = self.ep_dir / f
            if not sh.read and not sh.detail:
                sh.read = reading(sh.item, *Image.open(path).size)
            if sh.read == "scroll":
                key = ("r", f)
                if key not in self.cache:
                    self.cache[key] = cv2.cvtColor(scroll_canvas(load_rgb(path), CW, CH), cv2.COLOR_RGB2BGR)
                sh.canvas, sh.depth, sh.color, sh.full_bleed, sh.colorize = self.cache[key], None, None, False, False
                return
            key = ("p", f)
            if key not in self.cache:
                rgb = load_rgb(path)
                L = layout(rgb.shape[1], rgb.shape[0], CW, CH)
                canvas = cv2.cvtColor(photo_canvas(rgb, L, CW, CH), cv2.COLOR_RGB2BGR)
                depth = None
                if self.parallax:
                    d = vision.depth(path)
                    if d is not None:
                        depth = depth_canvas(d, L, CW, CH)
                color = None
                if sh.colorize:
                    cp = vision.colorize(path) if vision.is_grayscale(cv2.imread(str(path))) else None
                    if cp is not None:
                        color = cv2.cvtColor(photo_canvas(load_rgb(cp), L, CW, CH), cv2.COLOR_RGB2BGR)
                    else:
                        print(f"   ! colorize skipped for {f} (model missing or photo already in colour)")
                self.cache[key] = (canvas, depth, color, L["fill"])
                while len(self.cache) > 5:
                    self.cache.pop(next(iter(self.cache)))
            sh.canvas, sh.depth, sh.color, sh.full_bleed = self.cache[key]
            if sh.color is None:
                sh.colorize = False
            if sh.hl:
                hk = ("h", f, sh.hl)
                if hk not in self.cache:
                    rgb = load_rgb(path)
                    L = layout(rgb.shape[1], rgb.shape[0], CW, CH)
                    self.cache[hk] = cv2.cvtColor(photo_canvas(highlighted(rgb, sh.hl), L, CW, CH), cv2.COLOR_RGB2BGR)
                sh.color = self.cache[hk]
        elif sh.kind == "quote":
            sh.canvas = cv2.cvtColor(quote_canvas(CW, CH, sh.quote["text"], sh.quote.get("source", "")), cv2.COLOR_RGB2BGR)
        elif sh.kind == "map":
            from .maps import MapShot
            sh.canvas = MapShot(sh.quote, W, H)     # drawn directly at output size
        elif sh.kind == "stat":
            bg = load_rgb(self.ep_dir / sh.quote["bg"]) if sh.quote.get("bg") else None
            sh.canvas = cv2.cvtColor(stat_canvas(bg, CW, CH, str(sh.quote["big"]), sh.quote.get("text", "")),
                                     cv2.COLOR_RGB2BGR)
        else:
            c = sh.card
            bg = load_rgb(self.ep_dir / c["bg"]) if c.get("bg") else None
            sh.canvas = cv2.cvtColor(card_canvas(bg, CW, CH, c.get("kicker"), c["title"], c.get("sub"), c.get("big", False)),
                                     cv2.COLOR_RGB2BGR)

    def color_mix(self, sh: Shot, t: float) -> float:
        """0 = authentic original, 1 = colorized. Original holds for ~45% of the shot first."""
        if sh.hl and sh.color is not None:     # marker highlight: page first, then the quoted lines light up
            return float(smooth(np.clip((t - sh.start - 1.2) / 1.0, 0, 1)))
        if not sh.colorize:
            return 0.0
        d = sh.end - sh.start
        a = sh.start + max(2.5, 0.42 * d)
        return float(smooth(np.clip((t - a) / 2.2, 0, 1)))

    def frame(self, sh: Shot, t: float) -> np.ndarray:
        W, H, CW, CH = self.W, self.H, self.CW, self.CH
        span = (sh.end - sh.start) + XF
        p = float(np.clip((t - sh.start + XF / 2) / span, 0, 1))
        if sh.kind == "map":
            return sh.canvas.frame(float(np.clip((t - sh.start) / max(sh.end - sh.start, 0.1), 0, 1)))
        if sh.read == "scroll":                                  # slide down the column while it is read out
            TH = sh.canvas.shape[0]
            e = smooth(p) * 0.35 + p * 0.65
            z, cx, cy, zin = 1.0, CW / 2, CH / 2 + e * (TH - CH), True
        else:
            z, cx, cy, zin = motion(sh, p, CW, CH)
        s = z * W / CW
        M = np.float32([[s, 0, W / 2 - s * cx], [0, s, H / 2 - s * cy]])
        f = cv2.warpAffine(sh.canvas, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        c = self.color_mix(sh, t)
        if c > 0:
            fc = cv2.warpAffine(sh.color, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            f = cv2.addWeighted(f, 1 - c, fc, c, 0)
        if sh.depth is not None:
            d = cv2.warpAffine(sh.depth, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            rnd = random.Random(sh.seed * 7 + 1)
            ang = rnd.uniform(0, 2 * np.pi)
            amp = (0.022 if sh.full_bleed else 0.012) * W     # total lateral parallax travel, in pixels
            e = smooth(p) - 0.5
            k = d - 0.4                                        # focus plane: far things drift back, near things forward
            sx, sy = float(amp * e * np.cos(ang)), float(amp * e * 0.6 * np.sin(ang))
            dolly = (0.035 if zin else -0.035) * e             # depth-dependent zoom = the "3D push-in"
            mx = (self.X - sx * k - self.Xc * (dolly * k)).astype(np.float32, copy=False)
            my = (self.Y - sy * k - self.Yc * (dolly * k)).astype(np.float32, copy=False)
            f = cv2.remap(f, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return f


class FilmLook:
    """Subtle old-film texture on archive photos: grain, a faint flicker, now and then a dust speck."""

    def __init__(self, W, H, seed=3):
        rng = np.random.default_rng(seed)
        self.grain = [rng.normal(0, 1, (H, W)).astype(np.float32) for _ in range(6)]
        self.grain = [cv2.GaussianBlur(g, (0, 0), 0.7)[..., None] for g in self.grain]
        self.rng = np.random.default_rng(seed + 1)
        self.W, self.H = W, H
        self.flick = rng.normal(0, 0.012, 100000).astype(np.float32)

    def apply(self, frame, fi, alpha=1.0):
        f = frame.astype(np.float32)
        f *= 1 + self.flick[fi % len(self.flick)] * alpha
        f += self.grain[fi % len(self.grain)] * (5.5 * alpha)
        if self.rng.random() < 0.035 * alpha:           # ~1 speck a second, one frame each
            x, y = int(self.rng.uniform(0, self.W)), int(self.rng.uniform(0, self.H))
            r = int(self.rng.uniform(1, 3.5) * self.W / 1920)
            col = 235 if self.rng.random() < 0.5 else 25
            cv2.circle(f, (x, y), max(1, r), (col, col, col), -1, cv2.LINE_AA)
        return np.clip(f, 0, 255).astype(np.uint8)


def vignette(W, H):
    y, x = np.ogrid[-1:1:H * 1j, -1:1:W * 1j]
    r = np.sqrt((x * 0.85) ** 2 + y ** 2)
    m = 1 - 0.42 * np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6
    return (m * 256).astype(np.uint16)[..., None]


# ------------------------------------------------------------------ audio, subtitles, chapters
def music_track(episode, total, chapters):
    m = episode.get("music")
    if not m:
        return None
    if isinstance(m, str):
        a, msr = sf.read(m, dtype="float32", always_2d=True)
        a = a.mean(axis=1)
        if msr != SR:
            x = np.linspace(0, len(a), int(len(a) * SR / msr), endpoint=False)
            a = np.interp(x, np.arange(len(a)), a).astype(np.float32)
        return np.tile(a, int(np.ceil(total * SR / len(a))))[: int(total * SR)]
    if m.get("generate"):
        from .music import underscore
        print("   synthesizing underscore...")
        hits = [c[0] for c in chapters if c[0] > 1]
        return underscore(total, seed=int(m.get("seed", 1)), mood=m.get("mood", "somber"), hits=hits)
    return None


def build_audio(ep_dir, audio_marks, total, music):
    out = np.zeros(int(total * SR) + SR, np.float32)
    for t0, sid in audio_marks:
        a, _ = sf.read(ep_dir / "audio" / f"{sid}.wav", dtype="float32")
        i = int(t0 * SR)
        out[i:i + len(a)] += a
    if music is not None:
        m = np.zeros_like(out)
        m[: len(music)] = music[: len(out)]
        k = int(0.4 * SR)
        env = np.convolve(np.abs(out), np.ones(k) / k, mode="same")
        gain = np.where(env > 0.01, 0.075, 0.22).astype(np.float32)   # duck under the voice, rise on cards
        gain = np.convolve(gain, np.ones(2 * k) / (2 * k), mode="same")
        out += m * gain
    peak = np.max(np.abs(out)) or 1
    out *= min(1.0, 0.89 / peak)
    path = ep_dir / "build" / "mix.wav"
    sf.write(path, out, SR)
    return path


def fmt_srt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(audio_marks, timings, path):
    cues = []
    for t0, sid in audio_marks:
        for s in timings[sid]["sentences"]:
            words = s["text"].split()
            n = max(1, -(-len(s["text"]) // 84))  # cues of <= ~84 chars (2 lines of 42), evenly sized
            per = len(s["text"]) / n
            parts, cur = [], []
            for w in words:
                cur.append(w)
                if len(parts) < n - 1 and len(" ".join(cur)) >= per:
                    parts.append(" ".join(cur))
                    cur = []
            if cur:
                parts.append(" ".join(cur))
            total_chars = sum(len(p) for p in parts)
            a = t0 + s["start"]
            for ptxt in parts:
                d = (s["end"] - s["start"]) * len(ptxt) / total_chars
                cues.append((a, a + d, ptxt))
                a += d
    with open(path, "w") as f:
        for i, (a, b, txt) in enumerate(cues, 1):
            f.write(f"{i}\n{fmt_srt(a)} --> {fmt_srt(b)}\n{txt}\n\n")


def fmt_ts(t):
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


# ------------------------------------------------------------------ main
def check_coverage(allow_short=False):
    """Stop before a long render if some scene would hold one photo too long or repeat it."""
    sf_ = build_timeline.shortfalls
    if not sf_:
        return
    print("\n   !! not enough photos (no repeats allowed, max %.0f s per photo):" % SHOT_MAX)
    for sid, sec, n, want in sf_:
        print(f"      {sid:20s} {sec:6.1f} s   has {n:2d}   needs ~{want:2d}  (+{max(want - n, 1)})")
    if not allow_short:
        raise SystemExit("   add photos to episode.yaml (or pass --allow-short for a draft)")


def render(ep_dir: Path, episode: dict, preview: bool = False, parallax: bool = True, allow_short: bool = False):
    miss_f = ep_dir / "missing.json"
    if not preview and miss_f.exists() and json.loads(miss_f.read_text()):
        miss = json.loads(miss_f.read_text())
        raise SystemExit(f"render refused: {len(miss)} hand-picked photos not downloaded yet ({', '.join(m[1] for m in miss[:5])}...)."
                         " One render per episode (RULES.md): get them (loc_exchange/inbox) and run fetch again.")
    manifest = json.loads((ep_dir / "manifest.json").read_text())
    timings = json.loads((ep_dir / "audio" / "timings.json").read_text())
    build = ep_dir / "build"
    build.mkdir(exist_ok=True)
    W, H, FPS = (960, 540, 24) if preview else (1920, 1080, 30)
    CW, CH = (1920, 1080) if preview else (3840, 2160)
    if parallax and not vision.depth_available():
        print("   depth model not installed -> plain Ken Burns (run setup to download it)")
        parallax = False

    shots, audio_marks, chapters, total = build_timeline(episode, manifest, timings)
    check_coverage(allow_short)
    music = music_track(episode, total, chapters)
    mix = build_audio(ep_dir, audio_marks, total, music)
    write_srt(audio_marks, timings, build / "subtitles.en.srt")
    (build / "chapters.txt").write_text("\n".join(f"{fmt_ts(a)} {b}" for a, b in chapters))
    (build / "timeline.json").write_text(json.dumps(
        [{"start": round(s.start, 2), "end": round(s.end, 2), "kind": s.kind,
          "id": s.item["id"] if s.item else None, "colorized": s.colorize, "detail": s.focus if s.detail else None}
         for s in shots],
        indent=1))

    out = build / (f"{episode['slug']}_preview.mp4" if preview else f"{episode['slug']}.mp4")
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(mix),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24" if preview else "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out)],
        stdin=subprocess.PIPE)

    R = Renderer(ep_dir, W, H, CW, CH, parallax)
    film = FilmLook(W, H) if episode.get("film_look", True) else None
    vig = vignette(W, H)
    credits = {}

    def credit_img(text):
        if text not in credits:
            credits[text] = credit_overlay(text, W, H)
        return credits[text]

    def overlay(frame, ov, a):
        if a <= 0.01:
            return
        al = (ov[..., 3:4].astype(np.float32) / 255) * a
        roi = frame[H - ov.shape[0]:H]
        roi[:] = (roi * (1 - al) + ov[..., :3] * al).astype(np.uint8)

    nframes = int(total * FPS)
    cur = 0
    for fi in range(nframes):
        t = fi / FPS
        while cur < len(shots) - 1 and t >= shots[cur].end:
            shots[cur].canvas = shots[cur].depth = shots[cur].color = None
            cur += 1
        sh = shots[cur]
        R.prepare(sh)
        frame = R.frame(sh, t)
        a_cur = 1.0
        nxt = shots[cur + 1] if cur + 1 < len(shots) else None
        if nxt and t > sh.end - XF / 2:
            R.prepare(nxt)
            w = smooth(float(np.clip((t - (sh.end - XF / 2)) / XF, 0, 1)))
            frame = cv2.addWeighted(frame, 1 - w, R.frame(nxt, t), w, 0)
            a_cur = 1 - w
        frame = ((frame.astype(np.uint16) * vig) >> 8).astype(np.uint8)
        if film is not None and sh.kind == "photo":
            frame = film.apply(frame, fi, a_cur)
        for s_, a_ in ((sh, a_cur), (nxt, 1 - a_cur)):
            if s_ is None or s_.kind != "photo" or a_ <= 0.02:
                continue
            fin = float(np.clip(min(t - s_.start - 0.6, s_.end - t - 0.2) / 0.6, 0, 1)) * a_
            c = R.color_mix(s_, t)
            overlay(frame, credit_img(s_.credit), fin * (1 - c))
            if c > 0 and s_.hl:
                overlay(frame, credit_img(s_.credit), fin * c)
            elif c > 0:
                overlay(frame, credit_img(s_.credit + " · Digitally colorized"), fin * c)
        fade = min(1.0, t / 0.8, (total - t) / 1.5)
        if fade < 1:
            frame = (frame * max(fade, 0)).astype(np.uint8)
        ff.stdin.write(frame.tobytes())
        if fi % (FPS * 30) == 0:
            print(f"   render {t / 60:5.1f} / {total / 60:.1f} min", flush=True)
    ff.stdin.close()
    ff.wait()
    print(f"video: {out}  ({total / 60:.1f} min)")
    return out, chapters, total
