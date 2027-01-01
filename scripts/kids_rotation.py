#!/usr/bin/env python3
"""Happy Bear Kids EN — one daily generator instead of fixed weekdays (owner 31.12.2026: "many themes, alternate
them, not necessarily tied to days").

Target mix per 16 long videos (= 4 weeks at 4 slots/week), from the December analytics:
    sleep 5 · coloring 3 · colors 3 · counting 2 · opposites 2 · variety 1   (opposites added 31.12.2026;
    1.01.2027 owner "strong topics earlier": views/day Oct-Dec colors 106, lullabies 60, coloring 42, counting 34)
Every run looks at the stock of each category (unscheduled videos in output/queue + videos already uploaded ahead
in data/schedule_ahead.json with a future slot). If the useful stock is below STOCK_MAX it makes ONE video of the
category with the biggest shortfall (ties → order above), rotating sub-formats inside the category.
Publishing order is unchanged (publish_queue.py: random theme per slot, no same theme next to each other).

    python3 scripts/kids_rotation.py --dry-run      # show stock, shortfall and what would be made
    cron: 0 3 * * *  bash history_channel/heavy.sh kids-rotation python3 scripts/kids_rotation.py   #KIDS-ROTATION#
State: data/kids_rotation.json (history of runs, last sub-format per category, coloring themes used).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "output" / "queue"
SCHED = ROOT / "data" / "schedule_ahead.json"
STATE = ROOT / "data" / "kids_rotation.json"
SENS = ROOT / "sensory"
STOCK_MAX = 18                 # ≈ 4.5 weeks of useful videos (schedule_ahead keeps 4 weeks uploaded)

TARGET = {"sleep": 5, "coloring": 3, "colors": 3, "counting": 2, "opposites": 2, "variety": 1}
PATTERNS = {
    "sleep": ("sensory_sleep", "lullab", "world_lullabies"),
    "coloring": ("sensory_coloring",),
    "counting": ("sensory_train", "sensory_carousel", "sensory_planes", "sensory_cars_", "sensory_counting"),
    "colors": ("sensory_colors",),
    "opposites": ("sensory_opposites", "sensory_bigsmall"),
    "variety": ("sensory_stars", "sensory_sorting", "sensory_vehicles", "sensory_abctrain", "sensory_dance_bounce"),
}
SUBS = {
    "counting": ["make_train_video.py", "make_carousel_video.py", "make_planes_video.py"],
    "variety": ["make_stars_video.py", "make_sorting_video.py", "make_vehicles3d_video.py", "make_abc_train_video.py"],
}
COLORING_GAP_DAYS = 60         # a coloring theme is not repeated within two months


def category(name: str) -> str | None:
    for cat, pats in PATTERNS.items():
        if any(p in name for p in pats):
            return cat
    return None


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"history": [], "last_sub": {}, "coloring_used": {"classic": "2026-12-04", "fruits": "2026-12-31"},
            "world_lullabies": False}


def stock() -> dict:
    c = {k: 0 for k in TARGET}
    sched = json.loads(SCHED.read_text()).get("en", {}) if SCHED.exists() else {}
    now = dt.datetime.now(dt.timezone.utc)
    scheduled_files = set()
    for iso, v in sched.items():
        f = v.get("file", "")
        scheduled_files.add(f)
        try:
            when = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
        except ValueError:
            continue
        if when > now and (cat := category(f)):
            c[cat] += 1
    for p in QUEUE.glob("*.mp4"):
        if p.name in scheduled_files:
            continue
        m = QUEUE / f"meta_{p.stem}.yaml"
        try:
            if m.exists() and (yaml.safe_load(m.read_text()) or {}).get("is_short"):
                continue
        except Exception:
            pass
        if cat := category(p.name):
            c[cat] += 1
    return c


def coloring_theme(state) -> str | None:
    sys.path.insert(0, str(SENS))
    from sensory.coloring_sets import THEMES
    today = dt.date.today()
    used = state.get("coloring_used", {})
    free = [t for t in ["classic", *THEMES] if (today - dt.date.fromisoformat(used.get(t, "2000-01-01"))).days >= COLORING_GAP_DAYS]
    return min(free, key=lambda t: used.get(t, "2000-01-01")) if free else None


def opposites_pair(state) -> str:
    """Least recently made pair (pilots of 31.12.2026 count as made)."""
    sys.path.insert(0, str(SENS))
    from sensory.opposites import PAIRS
    used = state.setdefault("opposites_used", {k: "2026-12-31" for k in ("big", "tall", "long", "one", "full", "up", "fast", "open", "in", "hot")})
    return min(PAIRS, key=lambda k: used.get(k, "2000-01-01"))


def plan(state, st) -> list[tuple[str, list[str], str]]:
    """Candidates in order of shortfall: (category, command, sub-label)."""
    total = sum(st.values())
    order = sorted(TARGET, key=lambda k: -(TARGET[k] / 16 * (total + 1) - st[k]))
    out = []
    for cat in order:
        q = ["--queue-dir", str(QUEUE)]
        if cat == "sleep":
            if state.get("world_lullabies") and state["last_sub"].get("sleep") == "suno":
                out.append((cat, ["python3", "make_world_lullabies.py", "--out", str(QUEUE)], "world"))
            out.append((cat, ["python3", "-m", "sensory.episode", "--format", "sleep", "--minutes", "8", *q], "suno"))
            if state.get("world_lullabies"):
                out.append((cat, ["python3", "make_world_lullabies.py", "--out", str(QUEUE)], "world"))
        elif cat == "coloring":
            th = coloring_theme(state)
            if th:
                out.append((cat, ["python3", "make_coloring_video.py", "--theme", th, *q], th))
        elif cat == "opposites":
            pr = opposites_pair(state)
            out.append((cat, ["python3", "make_opposites_video.py", "--pair", pr, *q], pr))
        elif cat == "colors":
            out.append((cat, ["python3", "make_colors_video.py", *q], "colors"))
        else:
            subs = SUBS[cat]
            last = state["last_sub"].get(cat)
            i = (subs.index(last) + 1) % len(subs) if last in subs else 0
            for s in subs[i:] + subs[:i]:
                out.append((cat, ["python3", s, *q], s))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="make one video even if the stock is full")
    a = ap.parse_args()
    state = load_state()
    st = stock()
    # 1.01.2027: an overstocked category (7 opposites) must not block the others - count at most 1.5x its share
    total = sum(min(v, math.ceil(TARGET[k] / 16 * STOCK_MAX * 1.5)) for k, v in st.items())
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%F %T")
    print(f"[{stamp}] stock {st} total {total}/{STOCK_MAX}")
    if total >= STOCK_MAX and not a.force:
        print("   stock full — nothing to make")
        return
    cands = plan(state, st)
    if a.dry_run:
        for cat, cmd, sub in cands:
            print(f"   would try: {cat:9} {sub:28} {' '.join(cmd[:4])}")
        return
    tried = set()
    for cat, cmd, sub in cands:
        if cat in tried and cat != "sleep" and cat not in SUBS:
            continue
        print(f"   making {cat} / {sub}", flush=True)
        r = subprocess.run(cmd, cwd=SENS)
        if r.returncode == 0:
            state["history"].append({"date": dt.date.today().isoformat(), "cat": cat, "sub": sub})
            state["history"] = state["history"][-200:]
            state["last_sub"][cat] = sub
            if cat == "coloring":
                state.setdefault("coloring_used", {})[sub] = dt.date.today().isoformat()
            if cat == "opposites":
                state.setdefault("opposites_used", {})[sub] = dt.date.today().isoformat()
            STATE.write_text(json.dumps(state, indent=1))
            print(f"   done: {cat} / {sub}")
            return
        print(f"   failed ({r.returncode}): {cat} / {sub} — trying the next candidate")
        tried.add(cat)
        if cat in SUBS:            # one sub-format failed: don't burn the whole category in one night
            continue
    print("   nothing could be made")
    sys.exit(1)


if __name__ == "__main__":
    main()
